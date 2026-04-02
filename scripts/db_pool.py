# -*- coding: utf-8 -*-
"""SQLite数据库连接池模块"""
import sqlite3
import threading
from queue import Queue
import json
import os
import logging
from config_loader import get_config

logger = logging.getLogger(__name__)


class SQLiteConnectionPool:
    """SQLite连接池"""
    
    def __init__(self, db_path=None, max_connections=None):
        """
        初始化连接池
        
        Args:
            db_path: 数据库文件路径，如果为None则从配置读取
            max_connections: 最大连接数，如果为None则从配置读取
        """
        # 从配置读取参数
        if db_path is None:
            db_path = get_config('database.path', 'data/news.db')
        if max_connections is None:
            max_connections = get_config('database.max_connections', 20)
        
        self.db_path = db_path
        self.max_connections = max_connections
        self._pool = Queue(maxsize=max_connections)
        self._lock = threading.Lock()
        self._created = 0
        self._active_connections = 0
        
        # 从配置读取预创建连接数
        initial_connections = get_config('database.initial_connections', 5)
        initial_connections = min(initial_connections, max_connections)
        
        # 预创建连接
        for _ in range(initial_connections):
            self._create_connection()
        
        logger.info(f"数据库连接池初始化完成，路径: {db_path}, 最大连接数: {max_connections}")
    
    def _create_connection(self):
        """创建新数据库连接"""
        try:
            conn = sqlite3.connect(self.db_path, check_same_thread=False)
            conn.row_factory = sqlite3.Row
            # 启用外键约束
            conn.execute('PRAGMA foreign_keys = ON')
            # 设置WAL模式提高并发性能
            conn.execute('PRAGMA journal_mode = WAL')
            self._pool.put(conn)
            self._created += 1
            logger.debug(f"创建新数据库连接，当前连接数: {self._created}")
        except sqlite3.Error as e:
            logger.error(f"创建数据库连接失败: {e}")
            raise
    
    def get_connection(self):
        """从池中获取连接"""
        with self._lock:
            if self._pool.empty() and self._created < self.max_connections:
                self._create_connection()
        
        conn = self._pool.get()
        self._active_connections += 1
        
        # 检查连接是否有效
        try:
            conn.execute('SELECT 1')
        except sqlite3.Error:
            logger.warning("连接无效，重新创建")
            conn.close()
            conn = sqlite3.connect(self.db_path, check_same_thread=False)
            conn.row_factory = sqlite3.Row
            conn.execute('PRAGMA foreign_keys = ON')
            conn.execute('PRAGMA journal_mode = WAL')
        
        logger.debug(f"获取数据库连接，活跃连接数: {self._active_connections}")
        return conn
    
    def return_connection(self, conn):
        """归还连接到池中"""
        try:
            # 回滚未提交的事务
            conn.rollback()
            self._pool.put(conn)
            self._active_connections -= 1
            logger.debug(f"归还数据库连接，活跃连接数: {self._active_connections}")
        except sqlite3.Error as e:
            logger.error(f"归还连接时出错: {e}")
            conn.close()
            if self._created > 0:
                self._created -= 1
    
    def close_all(self):
        """关闭所有连接"""
        logger.info("关闭所有数据库连接")
        while not self._pool.empty():
            try:
                conn = self._pool.get_nowait()
                conn.close()
                self._created -= 1
            except:
                pass
        self._active_connections = 0
    
    def get_stats(self):
        """获取连接池统计信息"""
        return {
            'total_created': self._created,
            'active_connections': self._active_connections,
            'available_connections': self._pool.qsize(),
            'max_connections': self.max_connections
        }


# 全局连接池实例
_pool_instance = None


def get_connection_pool():
    """获取全局连接池实例（单例模式）"""
    global _pool_instance
    if _pool_instance is None:
        # 加载数据库路径
        BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        CONFIG_PATH = os.path.join(BASE_DIR, 'config', 'app_config.json')
        
        try:
            with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
                cfg = json.load(f)
            db_path = os.path.join(BASE_DIR, cfg['database']['path'])
        except Exception as e:
            logger.error(f"加载数据库配置失败: {e}")
            db_path = os.path.join(BASE_DIR, 'data', 'news.db')
        
        _pool_instance = SQLiteConnectionPool(db_path, max_connections=20)
    
    return _pool_instance


class DBConnection:
    """数据库连接上下文管理器"""
    
    def __init__(self, row_factory=True):
        """
        初始化数据库连接上下文
        
        Args:
            row_factory: 是否使用Row工厂（返回字典格式）
        """
        self.pool = get_connection_pool()
        self.conn = None
        self.row_factory = row_factory
    
    def __enter__(self):
        """进入上下文，获取连接"""
        self.conn = self.pool.get_connection()
        if self.row_factory:
            self.conn.row_factory = sqlite3.Row
        return self.conn
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """退出上下文，归还连接"""
        if self.conn:
            self.pool.return_connection(self.conn)
            self.conn = None


# 兼容旧API的包装函数
def get_db():
    """获取数据库连接（使用连接池，返回Row factory）"""
    return DBConnection(row_factory=True)


def get_db_dict():
    """获取数据库连接（使用连接池，返回原始连接）"""
    return DBConnection(row_factory=False)


def execute(query, params=()):
    """执行单条SQL（使用连接池）"""
    with DBConnection(row_factory=False) as conn:
        conn.execute(query, params)
        conn.commit()


def fetch_one(query, params=()):
    """查询单条记录（使用连接池）"""
    with DBConnection(row_factory=True) as conn:
        cursor = conn.execute(query, params)
        result = cursor.fetchone()
        return dict(result) if result else None


def fetch_all(query, params=()):
    """查询多条记录（使用连接池）"""
    with DBConnection(row_factory=True) as conn:
        cursor = conn.execute(query, params)
        results = cursor.fetchall()
        return [dict(r) for r in results]


def insert_and_get_id(query, params=()):
    """插入并返回新ID（使用连接池）"""
    with DBConnection(row_factory=False) as conn:
        cursor = conn.execute(query, params)
        conn.commit()
        return cursor.lastrowid


def get_pool_stats():
    """获取连接池统计信息"""
    pool = get_connection_pool()
    return pool.get_stats()