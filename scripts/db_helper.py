#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""修复后的数据库助手模块"""
import os
import json
import re
from datetime import datetime
from enum import Enum

# 导入连接池模块
try:
    from db_pool import get_db, get_db_dict, execute, fetch_one, fetch_all, insert_and_get_id
except ImportError:
    # 回退到原始实现（兼容性）
    import sqlite3
    
    # 项目根目录
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    CONFIG_PATH = os.path.join(BASE_DIR, 'config', 'app_config.json')
    
    def load_db_path():
        """从配置文件加载数据库路径"""
        try:
            with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
                cfg = json.load(f)
            return os.path.join(BASE_DIR, cfg['database']['path'])
        except:
            return os.path.join(BASE_DIR, 'data', 'news.db')
    
    DB_PATH = load_db_path()
    
    def get_db():
        """获取数据库连接（返回 Row factory）"""
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        return conn
    
    def get_db_dict():
        """获取数据库连接（返回字典）"""
        conn = sqlite3.connect(DB_PATH)
        return conn
    
    def execute(query, params=()):
        """执行单条SQL"""
        conn = get_db_dict()
        conn.execute(query, params)
        conn.commit()
        conn.close()
    
    def fetch_one(query, params=()):
        """查询单条"""
        conn = get_db()
        result = conn.execute(query, params).fetchone()
        conn.close()
        return dict(result) if result else None
    
    def fetch_all(query, params=()):
        """查询多条"""
        conn = get_db()
        results = conn.execute(query, params).fetchall()
        conn.close()
        return [dict(r) for r in results]
    
    def insert_and_get_id(query, params=()):
        """插入并返回新ID"""
        conn = get_db_dict()
        cursor = conn.execute(query, params)
        conn.commit()
        new_id = cursor.lastrowid
        conn.close()
        return new_id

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
    from datetime import datetime, timedelta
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
    from datetime import date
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
    from datetime import date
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