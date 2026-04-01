# -*- coding: utf-8 -*-
"""数据库操作辅助模块 - 提供统一的数据库连接和操作"""
import sqlite3
import os
import json

# 项目根目录
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_PATH = os.path.join(BASE_DIR, 'config', 'app_config.json')

# 加载配置获取数据库路径
def load_db_path():
    """从配置文件加载数据库路径"""
    try:
        with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
            cfg = json.load(f)
        return os.path.join(BASE_DIR, cfg['database']['path'])
    except:
        # 默认路径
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

def init_table(table_name, schema):
    """初始化表（如果不存在）"""
    conn = get_db_dict()
    conn.execute(f"CREATE TABLE IF NOT EXISTS {table_name} ({schema})")
    conn.commit()
    conn.close()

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

# ========== 初始化数据库表结构 ==========
def init_db_tables():
    """初始化所有数据库表"""
    conn = get_db_dict()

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

    # 微信提醒表
    conn.execute('''
        CREATE TABLE IF NOT EXISTS wechat_reminders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            content TEXT NOT NULL,
            required_time TEXT,
            template_id INTEGER,
            status INTEGER DEFAULT 0,
            send_time TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    # 提醒目标人员表
    conn.execute('''
        CREATE TABLE IF NOT EXISTS wechat_reminder_targets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            reminder_id INTEGER NOT NULL,
            target_name TEXT NOT NULL,
            status INTEGER DEFAULT 0,
            sent_at TEXT,
            FOREIGN KEY (reminder_id) REFERENCES wechat_reminders(id) ON DELETE CASCADE
        )
    ''')
    # 消息模板表
    conn.execute('''
        CREATE TABLE IF NOT EXISTS wechat_reminder_templates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            content_template TEXT NOT NULL
        )
    ''')

    conn.commit()
    conn.close()

# ========== 首页新闻查询 ==========
def fetch_homepage_news(limit=200):
    """获取首页新闻列表"""
    conn = get_db()
    rows = conn.execute('''
        SELECT id, province, region, title, publish_date, url, fetched_at
        FROM news
        ORDER BY fetched_at DESC
        LIMIT ?
    ''', (limit,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]

# ========== 抓取任务相关 ==========
def get_recent_news_count(minutes=5):
    """获取最近几分钟内抓取的新闻数量"""
    conn = get_db()
    cursor = conn.execute("SELECT COUNT(*) FROM news WHERE fetched_at > datetime('now', '-? minutes')", (minutes,))
    count = cursor.fetchone()[0]
    conn.close()
    return count

# ========== 督办提醒相关 ==========
def init_supervision_tables():
    """初始化督办提醒相关表（扁平化单表结构）"""
    conn = get_db_dict()

    # 删除旧表（如果存在）
    conn.execute('DROP TABLE IF EXISTS supervision_logs')
    conn.execute('DROP TABLE IF EXISTS supervision_assignments')
    conn.execute('DROP TABLE IF EXISTS supervision_departments')
    conn.execute('DROP TABLE IF EXISTS supervision_tasks')

    # 督办事项分配表（扁平化，每行一个事项-科室分配）
    conn.execute('''
        CREATE TABLE IF NOT EXISTS supervision_assignments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            task_code TEXT NOT NULL,
            task_name TEXT NOT NULL,
            dept_name TEXT NOT NULL,
            due_date DATE NOT NULL,
            status TEXT DEFAULT 'pending',
            reminder_date DATE,
            remark TEXT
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
            send_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            remark TEXT
        )
    ''')

    # 索引优化
    conn.execute('CREATE INDEX IF NOT EXISTS idx_assignments_due_date ON supervision_assignments(due_date)')
    conn.execute('CREATE INDEX IF NOT EXISTS idx_assignments_status ON supervision_assignments(status)')
    conn.execute('CREATE INDEX IF NOT EXISTS idx_assignments_dept_name ON supervision_assignments(dept_name)')

    conn.commit()
    conn.close()

# ========== 分配管理（扁平化表）==========
def add_assignment_v2(task_code, task_name, dept_name, due_date, status='pending', remark=''):
    """添加分配记录"""
    conn = get_db_dict()
    cursor = conn.execute(
        'INSERT INTO supervision_assignments (task_code, task_name, dept_name, due_date, status, remark) VALUES (?, ?, ?, ?, ?, ?)',
        (task_code, task_name, dept_name, due_date, status, remark)
    )
    conn.commit()
    new_id = cursor.lastrowid
    conn.close()
    return new_id

def get_all_assignments_v2():
    """获取所有分配记录"""
    conn = get_db()
    rows = conn.execute('SELECT * FROM supervision_assignments ORDER BY due_date ASC').fetchall()
    conn.close()
    return [dict(r) for r in rows]

def update_assignment_v2(assignment_id, due_date=None, status=None, remark=None):
    """更新分配记录"""
    conn = get_db_dict()
    if due_date:
        conn.execute('UPDATE supervision_assignments SET due_date = ? WHERE id = ?', (due_date, assignment_id))
    if status:
        conn.execute('UPDATE supervision_assignments SET status = ? WHERE id = ?', (status, assignment_id))
    if remark is not None:
        conn.execute('UPDATE supervision_assignments SET remark = ? WHERE id = ?', (remark, assignment_id))
    conn.commit()
    conn.close()

def delete_assignment_v2(assignment_id):
    """删除分配记录"""
    conn = get_db_dict()
    conn.execute('DELETE FROM supervision_logs WHERE assignment_id = ?', (assignment_id,))
    conn.execute('DELETE FROM supervision_assignments WHERE id = ?', (assignment_id,))
    conn.commit()
    conn.close()

# 今日提醒查询
def get_today_pending_assignments_v2():
    """获取今天需要提醒的分配记录（关联微信名）"""
    from datetime import date
    today = date.today()
    conn = get_db()
    rows = conn.execute('''
        SELECT a.id, a.task_code, a.task_name, a.dept_name, a.due_date, d.wechat_name
        FROM supervision_assignments a
        LEFT JOIN supervision_departments d ON a.dept_name = d.dept_name
        WHERE a.status = 'pending'
          AND a.due_date = ?
          AND (a.reminder_date IS NULL OR a.reminder_date != ?)
    ''', (today, today)).fetchall()
    conn.close()
    return [dict(r) for r in rows]

# 发送后更新状态
def mark_assignment_reminded_v2(assignment_id):
    """标记已提醒"""
    from datetime import date
    today = date.today()
    conn = get_db_dict()
    conn.execute('''
        UPDATE supervision_assignments
        SET reminder_date = ?, status = 'reminded'
        WHERE id = ?
    ''', (today, assignment_id))
    conn.execute('INSERT INTO supervision_logs (assignment_id, remark) VALUES (?, ?)', (assignment_id, '手动发送'))
    conn.commit()
    conn.close()

# 日志查询
def get_reminder_logs_v2():
    """获取发送日志"""
    conn = get_db()
    rows = conn.execute('''
        SELECT l.*, a.task_code, a.task_name, a.dept_name, a.due_date
        FROM supervision_logs l
        JOIN supervision_assignments a ON l.assignment_id = a.id
        ORDER BY l.send_time DESC
    ''').fetchall()
    conn.close()
    return [dict(r) for r in rows]

# ========== 科室管理 ==========
def add_department(dept_name, wechat_name):
    """添加科室"""
    conn = get_db_dict()
    cursor = conn.execute(
        'INSERT INTO supervision_departments (dept_name, wechat_name) VALUES (?, ?)',
        (dept_name, wechat_name)
    )
    conn.commit()
    new_id = cursor.lastrowid
    conn.close()
    return new_id

def get_all_departments():
    """获取所有科室"""
    conn = get_db()
    rows = conn.execute('SELECT * FROM supervision_departments ORDER BY dept_name').fetchall()
    conn.close()
    return [dict(r) for r in rows]

def update_department(dept_id, dept_name, wechat_name):
    """更新科室"""
    conn = get_db_dict()
    conn.execute('UPDATE supervision_departments SET dept_name = ?, wechat_name = ? WHERE id = ?',
                 (dept_name, wechat_name, dept_id))
    conn.commit()
    conn.close()

def delete_department(dept_id):
    """删除科室"""
    conn = get_db_dict()
    conn.execute('DELETE FROM supervision_departments WHERE id = ?', (dept_id,))
    conn.commit()
    conn.close()