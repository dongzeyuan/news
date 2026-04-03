# -*- coding: utf-8 -*-
"""统一数据库模块（整合db_helper和db_pool功能）"""
import os
import json
import re
import sqlite3
import threading
from datetime import datetime, date, timedelta
from enum import Enum
from queue import Queue
import logging
from config_loader import get_config
from paths import PROJECT_ROOT, DATA_DIR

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
            db_path = os.path.join(PROJECT_ROOT, db_path)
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
        db_path = get_config('database.path', 'data/news.db')
        db_path = os.path.join(PROJECT_ROOT, db_path)
        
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


# ========== 状态枚举 ==========
class AssignmentStatus(Enum):
    """督办事项状态"""
    PENDING = 'pending'      # 待提醒
    REMINDED = 'reminded'     # 已提醒


class ScheduleStatus(Enum):
    """定时任务状态"""
    PENDING = 'pending'      # 待发送
    SENT = 'sent'             # 已发送


# ========== 通用工具函数 ==========
def init_table(table_name, schema):
    """初始化表（如果不存在）"""
    # 验证表名只包含字母、数字和下划线
    if not re.match(r'^[a-zA-Z_][a-zA-Z0-9_]*$', table_name):
        raise ValueError(f"Invalid table name: {table_name}")
    
    # 验证schema不包含危险字符
    dangerous_keywords = ['DROP', 'DELETE', 'INSERT', 'UPDATE', 'ALTER', 'EXEC', 'UNION']
    schema_upper = schema.upper()
    for keyword in dangerous_keywords:
        if keyword in schema_upper and f' {keyword} ' in f' {schema_upper} ':
            raise ValueError(f"Schema contains dangerous SQL keyword: {keyword}")
    
    with get_db_dict() as conn:
        conn.execute(f"CREATE TABLE IF NOT EXISTS {table_name} ({schema})")
        conn.commit()


# ========== 初始化数据库表结构 ==========
def init_db_tables():
    """初始化所有数据库表"""
    with get_db_dict() as conn:
        # 重点工作表
        conn.execute('''
            CREATE TABLE IF NOT EXISTS key_tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                progress TEXT,
                sort_order INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        # 任务节点表
        conn.execute('''
            CREATE TABLE IF NOT EXISTS task_nodes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_id INTEGER NOT NULL,
                node_date TEXT NOT NULL,
                description TEXT,
                progress TEXT,
                FOREIGN KEY (task_id) REFERENCES key_tasks(id) ON DELETE CASCADE
            )
        ''')
        # 任务标签表
        conn.execute('''
            CREATE TABLE IF NOT EXISTS task_tags (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                color TEXT DEFAULT '#3f51b5'
            )
        ''')
        # 任务-标签关联表
        conn.execute('''
            CREATE TABLE IF NOT EXISTS task_tag_relations (
                task_id INTEGER NOT NULL,
                tag_id INTEGER NOT NULL,
                PRIMARY KEY (task_id, tag_id),
                FOREIGN KEY (task_id) REFERENCES key_tasks(id) ON DELETE CASCADE,
                FOREIGN KEY (tag_id) REFERENCES task_tags(id) ON DELETE CASCADE
            )
        ''')

        # 检查并添加 progress 列
        try:
            conn.execute('ALTER TABLE task_nodes ADD COLUMN progress TEXT')
        except:
            pass

        # 添加索引
        conn.execute('CREATE INDEX IF NOT EXISTS idx_news_province ON news(province)')
        conn.execute('CREATE INDEX IF NOT EXISTS idx_news_fetched_at ON news(fetched_at)')
        conn.execute('CREATE INDEX IF NOT EXISTS idx_news_region ON news(region)')

        conn.commit()


# ========== 首页新闻查询 ==========
def fetch_homepage_news(limit=200):
    """获取首页新闻列表"""
    with get_db() as conn:
        rows = conn.execute('''
            SELECT id, province, region, title, publish_date, url, fetched_at
            FROM news
            ORDER BY fetched_at DESC
            LIMIT ?
        ''', (limit,)).fetchall()
        return [dict(r) for r in rows]


# ========== 抓取任务相关 ==========
def get_recent_news_count(minutes=5):
    """获取最近几分钟内抓取的新闻数量"""
    cutoff = (datetime.now() - timedelta(minutes=minutes)).strftime('%Y-%m-%d %H:%M:%S')
    with get_db() as conn:
        cursor = conn.execute("SELECT COUNT(*) FROM news WHERE fetched_at > ?", (cutoff,))
        count = cursor.fetchone()[0]
        return count


# ========== 督办提醒相关 ==========
def init_supervision_tables():
    """初始化督办提醒相关表"""
    with get_db_dict() as conn:
        # 督办事项分配表
        conn.execute('''
            CREATE TABLE IF NOT EXISTS supervision_assignments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_code TEXT NOT NULL,
                task_name TEXT NOT NULL,
                dept_name TEXT NOT NULL,
                due_date DATE NOT NULL,
                status TEXT DEFAULT 'pending',
                reminder_date DATE,
                remark TEXT,
                schedule_time TEXT,
                schedule_status TEXT DEFAULT 'pending'
            )
        ''')

        # 科室微信名映射表
        conn.execute('''
            CREATE TABLE IF NOT EXISTS supervision_departments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                dept_name TEXT UNIQUE NOT NULL,
                wechat_name TEXT NOT NULL
            )
        ''')

        # 提醒日志表
        conn.execute('''
            CREATE TABLE IF NOT EXISTS supervision_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                assignment_id INTEGER NOT NULL,
                send_time TEXT DEFAULT (datetime('now', 'localtime')),
                remark TEXT
            )
        ''')

        # 索引优化
        conn.execute('CREATE INDEX IF NOT EXISTS idx_assignments_due_date ON supervision_assignments(due_date)')
        conn.execute('CREATE INDEX IF NOT EXISTS idx_assignments_status ON supervision_assignments(status)')
        conn.execute('CREATE INDEX IF NOT EXISTS idx_assignments_dept_name ON supervision_assignments(dept_name)')

        conn.commit()


# ========== 分配管理 ==========
def create_assignment(task_code, task_name, dept_name, due_date, status='pending', remark=''):
    """创建分配记录"""
    with get_db_dict() as conn:
        cursor = conn.execute(
            'INSERT INTO supervision_assignments (task_code, task_name, dept_name, due_date, status, remark) VALUES (?, ?, ?, ?, ?, ?)',
            (task_code, task_name, dept_name, due_date, status, remark)
        )
        conn.commit()
        new_id = cursor.lastrowid
    
    return new_id


def list_assignments():
    """获取所有分配记录"""
    with get_db() as conn:
        rows = conn.execute('SELECT * FROM supervision_assignments ORDER BY due_date ASC').fetchall()
        return [dict(r) for r in rows]


def get_assignment_by_id(assignment_id):
    """根据ID获取分配记录"""
    with get_db() as conn:
        row = conn.execute('SELECT * FROM supervision_assignments WHERE id = ?', (assignment_id,)).fetchone()
        return dict(row) if row else None


def get_assignment_with_wechat(assignment_id):
    """根据ID获取分配记录（包含微信名）"""
    with get_db() as conn:
        row = conn.execute('''
            SELECT a.*, d.wechat_name
            FROM supervision_assignments a
            LEFT JOIN supervision_departments d ON a.dept_name = d.dept_name
            WHERE a.id = ?
        ''', (assignment_id,)).fetchone()
        return dict(row) if row else None


def update_assignment(assignment_id, **kwargs):
    """
    安全地更新分配记录

    Args:
        assignment_id: 分配记录ID
        **kwargs: 要更新的字段和值，支持以下字段：
            task_name: 事项名称
            dept_name: 科室名称
            due_date: 截止日期
            status: 状态
            remark: 备注
            schedule_time: 定时时间
            schedule_status: 定时状态
    """
    # 预定义允许更新的字段白名单
    allowed_fields = {
        'task_name', 'dept_name', 'due_date', 'status',
        'remark', 'schedule_time', 'schedule_status'
    }
    
    with get_db_dict() as conn:
        updates = []
        params = []
        
        # 只处理白名单中的字段
        for field, value in kwargs.items():
            if field in allowed_fields and value is not None:
                updates.append(f'{field} = ?')
                params.append(value)
        
        if updates:
            params.append(assignment_id)
            # 使用参数化查询，避免SQL注入
            query = f'UPDATE supervision_assignments SET {", ".join(updates)} WHERE id = ?'
            conn.execute(query, params)
        
        conn.commit()


def delete_assignment(assignment_id):
    """删除分配记录"""
    with get_db_dict() as conn:
        conn.execute('DELETE FROM supervision_logs WHERE assignment_id = ?', (assignment_id,))
        conn.execute('DELETE FROM supervision_assignments WHERE id = ?', (assignment_id,))
        conn.commit()


def get_pending_scheduled():
    """获取待发送的定时任务"""
    with get_db() as conn:
        now = datetime.now().strftime('%Y-%m-%d %H:%M')
        rows = conn.execute('''
            SELECT a.*, d.wechat_name
            FROM supervision_assignments a
            LEFT JOIN supervision_departments d ON a.dept_name = d.dept_name
            WHERE a.schedule_status = 'pending'
              AND a.schedule_time IS NOT NULL
              AND a.schedule_time <= ?
        ''', (now,)).fetchall()
        return [dict(r) for r in rows]


def get_due_today_assignments():
    """获取今日需要提醒的分配记录"""
    today = date.today()
    with get_db() as conn:
        rows = conn.execute('''
            SELECT a.id, a.task_code, a.task_name, a.dept_name, a.due_date, d.wechat_name
            FROM supervision_assignments a
            LEFT JOIN supervision_departments d ON a.dept_name = d.dept_name
            WHERE a.status = 'pending'
              AND a.due_date = ?
              AND (a.reminder_date IS NULL OR a.reminder_date != ?)
        ''', (today, today)).fetchall()
        return [dict(r) for r in rows]


def mark_as_reminded(assignment_id):
    """标记已提醒"""
    today = date.today()
    with get_db_dict() as conn:
        conn.execute('''
            UPDATE supervision_assignments
            SET reminder_date = ?, status = 'reminded'
            WHERE id = ?
        ''', (today, assignment_id))
        conn.execute('INSERT INTO supervision_logs (assignment_id, remark) VALUES (?, ?)', (assignment_id, '手动发送'))
        conn.commit()


def list_reminder_logs():
    """获取发送日志"""
    with get_db() as conn:
        rows = conn.execute('''
            SELECT l.*, a.task_code, a.task_name, a.dept_name, a.due_date
            FROM supervision_logs l
            JOIN supervision_assignments a ON l.assignment_id = a.id
            ORDER BY l.send_time DESC
        ''').fetchall()
        return [dict(r) for r in rows]


# ========== 科室管理 ==========
def create_department(dept_name, wechat_name):
    """创建科室"""
    with get_db_dict() as conn:
        cursor = conn.execute(
            'INSERT INTO supervision_departments (dept_name, wechat_name) VALUES (?, ?)',
            (dept_name, wechat_name)
        )
        conn.commit()
        new_id = cursor.lastrowid
    
    return new_id


def list_departments():
    """获取所有科室"""
    with get_db() as conn:
        rows = conn.execute('SELECT * FROM supervision_departments ORDER BY dept_name').fetchall()
        return [dict(r) for r in rows]


def update_department(dept_id, dept_name, wechat_name):
    """更新科室"""
    with get_db_dict() as conn:
        conn.execute('UPDATE supervision_departments SET dept_name = ?, wechat_name = ? WHERE id = ?',
                     (dept_name, wechat_name, dept_id))
        conn.commit()


def delete_department(dept_id):
    """删除科室"""
    with get_db_dict() as conn:
        conn.execute('DELETE FROM supervision_departments WHERE id = ?', (dept_id,))
        conn.commit()


# 导出所有函数
__all__ = [
    # 连接池相关
    'SQLiteConnectionPool', 'get_connection_pool', 'DBConnection',
    'get_db', 'get_db_dict', 'execute', 'fetch_one', 'fetch_all', 'insert_and_get_id', 'get_pool_stats',
    
    # 状态枚举
    'AssignmentStatus', 'ScheduleStatus',
    
    # 通用工具
    'init_table', 'init_db_tables', 'fetch_homepage_news', 'get_recent_news_count',
    
    # 督办提醒相关
    'init_supervision_tables', 'create_assignment', 'list_assignments', 'get_assignment_by_id',
    'get_assignment_with_wechat', 'update_assignment', 'delete_assignment', 'get_pending_scheduled',
    'get_due_today_assignments', 'mark_as_reminded', 'list_reminder_logs',
    'create_department', 'list_departments', 'update_department', 'delete_department'
]
