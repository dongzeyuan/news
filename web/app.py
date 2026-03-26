import sqlite3
import os
import re
import json
import threading
import time
import logging
import sys
from flask import Flask, render_template, jsonify,send_file, request
from datetime import datetime
import io
from docx import Document
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from word_generator import generate_report

# 项目根目录
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE_DIR, 'scripts'))
DB_PATH = os.path.join(BASE_DIR, 'data', 'news.db')
CONFIG_PATH = os.path.join(BASE_DIR, 'config', 'provinces.json')
LOG_FILE = os.path.join(BASE_DIR, 'web_fetch.log')

app = Flask(__name__)

# 配置日志
logging.basicConfig(
    filename=LOG_FILE,
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

# 任务状态存储
fetch_status = {
    'running': False,
    'message': '',
    'total_inserted': 0,
    'start_time': None,
    'end_time': None
}

# 固定的大区顺序（按用户要求）
REGION_ORDER = ['华东地区', '西南地区', '华北地区', '华南地区', '华中地区', '东北地区', '西北地区']

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def clean_date(date_str):
    """提取标准日期 YYYY-MM-DD，支持 - 或 . 分隔符"""
    if not date_str:
        return ''
    # 匹配 2026-03-17 或 2026.03.17
    match = re.search(r'\d{4}[-.]\d{2}[-.]\d{2}', date_str)
    if match:
        # 统一替换为 -
        return match.group().replace('.', '-')
    return ''

def run_fetch_task():
    """后台执行抓取任务（独立线程）"""
    global fetch_status
    fetch_status['running'] = True
    fetch_status['message'] = '正在初始化...'
    fetch_status['total_inserted'] = 0
    fetch_status['start_time'] = time.time()

    try:
        import run_fetcher
        run_fetcher.main()
        # 统计最近5分钟内新增的新闻数量
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.execute("SELECT COUNT(*) FROM news WHERE fetched_at > datetime('now', '-5 minutes')")
        new_count = cursor.fetchone()[0]
        conn.close()
        fetch_status['total_inserted'] = new_count
        fetch_status['message'] = f'抓取完成，共新增 {new_count} 条新闻'
        logging.info(f"抓取任务完成，新增 {new_count} 条")
    except Exception as e:
        logging.exception("抓取任务异常")
        fetch_status['message'] = f'抓取失败: {str(e)}'
    finally:
        fetch_status['running'] = False
        fetch_status['end_time'] = time.time()

@app.route('/')
def index():
    conn = get_db()
    rows = conn.execute('''
        SELECT id, province, region, title, publish_date, url, fetched_at
        FROM news
        ORDER BY province, fetched_at DESC
    ''').fetchall()
    conn.close()

    # 按省份分组新闻
    province_news = {}
    provinces_info = []
    for row in rows:
        item = dict(row)
        item['publish_date'] = clean_date(item.get('publish_date'))
        item['id'] = row['id']   # 这一行现在能正确获取
        province = item['province']
        if province not in province_news:
            province_news[province] = []
            provinces_info.append({'name': province, 'region': item['region']})
        province_news[province].append(item)

    # 按地区分组省份导航（固定顺序）
    regions = {}
    for p in provinces_info:
        region = p['region']
        if region not in regions:
            regions[region] = []
        if p['name'] not in regions[region]:
            regions[region].append(p['name'])

    # 按固定顺序生成 regions 列表
    ordered_regions = {r: regions.get(r, []) for r in REGION_ORDER if r in regions}

    return render_template('index.html',
                           province_news=province_news,
                           regions=ordered_regions,
                           first_province=provinces_info[0]['name'] if provinces_info else None)

@app.route('/api/topics', methods=['GET', 'POST'])
def api_topics():
    if request.method == 'GET':
        conn = get_db()
        topics = conn.execute('SELECT * FROM report_topics ORDER BY created_at DESC').fetchall()
        conn.close()
        return jsonify([dict(t) for t in topics])
    else:
        data = request.json
        conn = get_db()
        cursor = conn.execute(
            'INSERT INTO report_topics (title, department, description) VALUES (?, ?, ?)',
            (data['title'], data['department'], data.get('description', ''))
        )
        conn.commit()
        new_id = cursor.lastrowid
        conn.close()
        return jsonify({'id': new_id}), 201

@app.route('/api/topics/<int:topic_id>/news', methods=['GET', 'POST', 'DELETE'])
def topic_news_handler(topic_id):
    conn = get_db()
    if request.method == 'GET':
        news = conn.execute('''
            SELECT n.id, n.title, n.url, n.province, n.publish_date
            FROM news n
            JOIN topic_news tn ON n.id = tn.news_id
            WHERE tn.topic_id = ?
            ORDER BY n.publish_date DESC
        ''', (topic_id,)).fetchall()
        conn.close()
        return jsonify([dict(n) for n in news])
    elif request.method == 'POST':
        data = request.json
        news_id = data.get('news_id')
        if not news_id:
            return jsonify({'error': 'news_id required'}), 400
        conn.execute('INSERT OR IGNORE INTO topic_news (topic_id, news_id) VALUES (?, ?)', (topic_id, news_id))
        conn.commit()
        conn.close()
        return jsonify({'status': 'ok'}), 200
    elif request.method == 'DELETE':
        data = request.json
        news_id = data.get('news_id')
        if not news_id:
            return jsonify({'error': 'news_id required'}), 400
        conn.execute('DELETE FROM topic_news WHERE topic_id=? AND news_id=?', (topic_id, news_id))
        conn.commit()
        conn.close()
        return jsonify({'status': 'ok'}), 200
    else:
        return jsonify({'error': 'Method not allowed'}), 405

@app.route('/fetch', methods=['POST'])
def start_fetch():
    """启动抓取任务（异步）"""
    if fetch_status['running']:
        return jsonify({'status': 'running', 'message': '已有抓取任务正在执行'}), 409
    thread = threading.Thread(target=run_fetch_task)
    thread.daemon = True
    thread.start()
    return jsonify({'status': 'started', 'message': '抓取任务已启动，请稍后查看结果'})

@app.route('/fetch_status')
def fetch_status_endpoint():
    """获取抓取任务状态"""
    return jsonify({
        'running': fetch_status['running'],
        'message': fetch_status['message'],
        'total_inserted': fetch_status['total_inserted'],
        'start_time': fetch_status['start_time'],
        'end_time': fetch_status['end_time']
    })

@app.route('/api/add_news_to_topic', methods=['POST'])
def add_news_to_topic():
    data = request.json
    news_id = data.get('news_id')
    title = data.get('title', '').strip()
    department = data.get('department', '').strip()
    description = data.get('description', '').strip()

    if not news_id or not title or not department:
        return jsonify({'error': '新闻ID、要点标题和报送科室不能为空'}), 400

    conn = get_db()
    # 检查要点是否已存在
    topic = conn.execute(
        'SELECT id FROM report_topics WHERE title = ?',
        (title,)
    ).fetchone()

    if topic:
        topic_id = topic['id']
    else:
        # 创建新要点
        cursor = conn.execute(
            'INSERT INTO report_topics (title, department, description) VALUES (?, ?, ?)',
            (title, department, description)
        )
        topic_id = cursor.lastrowid

    # 添加新闻到要点（避免重复）
    conn.execute(
        'INSERT OR IGNORE INTO topic_news (topic_id, news_id) VALUES (?, ?)',
        (topic_id, news_id)
    )
    conn.commit()
    conn.close()

    return jsonify({'status': 'ok', 'topic_id': topic_id}), 200

@app.route('/api/topics', methods=['GET', 'POST'])
def manage_topics():
    """获取所有报送要点 或 创建新要点"""
    if request.method == 'GET':
        conn = get_db()
        topics = conn.execute('SELECT * FROM report_topics ORDER BY created_at DESC').fetchall()
        conn.close()
        return jsonify([dict(t) for t in topics])
    else:
        data = request.json
        conn = get_db()
        cursor = conn.execute(
            'INSERT INTO report_topics (title, department, description) VALUES (?, ?, ?)',
            (data['title'], data['department'], data.get('description', ''))
        )
        conn.commit()
        new_id = cursor.lastrowid
        conn.close()
        return jsonify({'id': new_id}), 201

@app.route('/api/topics/<int:topic_id>', methods=['PUT', 'DELETE'])
def topic_detail(topic_id):
    conn = get_db()
    if request.method == 'PUT':
        data = request.json
        conn.execute(
            'UPDATE report_topics SET title=?, department=?, description=? WHERE id=?',
            (data['title'], data['department'], data.get('description', ''), topic_id)
        )
        conn.commit()
        return jsonify({'status': 'ok'})
    else:  # DELETE
        # 先删除关联的 topic_news
        conn.execute('DELETE FROM topic_news WHERE topic_id=?', (topic_id,))
        conn.execute('DELETE FROM report_topics WHERE id=?', (topic_id,))
        conn.commit()
        return jsonify({'status': 'ok'})

@app.route('/api/topics/<int:topic_id>/news', methods=['POST', 'DELETE'])
def topic_news(topic_id):
    """添加/移除新闻到要点"""
    conn = get_db()
    if request.method == 'POST':
        news_id = request.json['news_id']
        # 避免重复
        conn.execute('INSERT OR IGNORE INTO topic_news (topic_id, news_id) VALUES (?, ?)', (topic_id, news_id))
        conn.commit()
        return jsonify({'status': 'ok'})
    else:  # DELETE
        news_id = request.json['news_id']
        conn.execute('DELETE FROM topic_news WHERE topic_id=? AND news_id=?', (topic_id, news_id))
        conn.commit()
        return jsonify({'status': 'ok'})

@app.route('/api/export_word', methods=['POST'])
def export_word():
    data = request.json
    topic_ids = data.get('topic_ids', [])
    issue = data.get('issue', '')
    deadline = data.get('deadline', '3月26日（周三）')

    if not topic_ids:
        return "请选择至少一个报送要点", 400

    conn = get_db()
    placeholders = ','.join('?' for _ in topic_ids)
    topics = conn.execute(f'''
        SELECT * FROM report_topics WHERE id IN ({placeholders})
    ''', topic_ids).fetchall()

    topic_news_map = {}
    for topic in topics:
        news_list = conn.execute('''
            SELECT n.id, n.title, n.url, n.province, n.publish_date
            FROM news n
            JOIN topic_news tn ON n.id = tn.news_id
            WHERE tn.topic_id = ?
            ORDER BY n.publish_date DESC
        ''', (topic['id'],)).fetchall()
        topic_news_map[topic['id']] = news_list
    conn.close()

    file_stream = generate_report(topics, topic_news_map, issue, deadline)

    filename = f"政务信息报送要点提示_{issue}.docx"
    return send_file(file_stream, as_attachment=True, download_name=filename, mimetype='application/vnd.openxmlformats-officedocument.wordprocessingml.document')

@app.route('/api/topics/<int:topic_id>/news', methods=['GET'])
def get_topic_news(topic_id):
    conn = get_db()
    news = conn.execute('''
        SELECT n.id, n.title, n.url, n.province, n.publish_date
        FROM news n
        JOIN topic_news tn ON n.id = tn.news_id
        WHERE tn.topic_id = ?
        ORDER BY n.publish_date DESC
    ''', (topic_id,)).fetchall()
    conn.close()
    return jsonify([dict(n) for n in news])

@app.route('/topics')
def topics_page():
    return render_template('topics.html')

@app.route('/api/todos', methods=['GET', 'POST'])
def todos():
    conn = get_db()
    if request.method == 'GET':
        # 获取所有待办事项，按状态分组（待办在前，已办在后）且按创建时间倒序
        todos = conn.execute('''
            SELECT id, content, status, created_at
            FROM todos
            ORDER BY status ASC, created_at DESC
        ''').fetchall()
        conn.close()
        return jsonify([dict(t) for t in todos])
    else:
        # POST: 新建待办事项
        data = request.json
        content = data.get('content', '').strip()
        if not content:
            return jsonify({'error': '内容不能为空'}), 400
        cursor = conn.execute(
            'INSERT INTO todos (content) VALUES (?)',
            (content,)
        )
        conn.commit()
        new_id = cursor.lastrowid
        conn.close()
        return jsonify({'id': new_id, 'content': content, 'status': 0}), 201

@app.route('/api/todos/<int:todo_id>', methods=['PUT'])
def update_todo(todo_id):
    conn = get_db()
    data = request.json
    status = data.get('status')  # 0 或 1
    content = data.get('content', '').strip()
    
    if status is None and not content:
        return jsonify({'error': 'status or content required'}), 400
    
    if content:
        if status is not None:
            conn.execute(
                'UPDATE todos SET content = ?, status = ? WHERE id = ?',
                (content, status, todo_id)
            )
        else:
            conn.execute(
                'UPDATE todos SET content = ? WHERE id = ?',
                (content, todo_id)
            )
    else:
        conn.execute(
            'UPDATE todos SET status = ? WHERE id = ?',
            (status, todo_id)
        )
    conn.commit()
    conn.close()
    return jsonify({'status': 'ok'})

@app.route('/api/todos/<int:todo_id>', methods=['DELETE'])
def delete_todo(todo_id):
    conn = get_db()
    conn.execute('DELETE FROM todos WHERE id = ?', (todo_id,))
    conn.commit()
    conn.close()
    return jsonify({'status': 'ok'})

@app.route('/todo')
def todo_page():
    return render_template('todo.html')

# ========== 助手指令 API ==========
@app.route('/api/prompts', methods=['GET', 'POST'])
def prompts():
    conn = get_db()
    if request.method == 'GET':
        prompts = conn.execute('SELECT id, name, content, created_at FROM prompts ORDER BY id').fetchall()
        conn.close()
        return jsonify([dict(p) for p in prompts])
    else:
        data = request.json
        name = data.get('name', '').strip()
        content = data.get('content', '').strip()
        if not name or not content:
            return jsonify({'error': '指令名称和内容不能为空'}), 400
        cursor = conn.execute(
            'INSERT INTO prompts (name, content) VALUES (?, ?)',
            (name, content)
        )
        conn.commit()
        new_id = cursor.lastrowid
        conn.close()
        return jsonify({'id': new_id, 'name': name, 'content': content}), 201

@app.route('/api/prompts/<int:prompt_id>', methods=['PUT', 'DELETE'])
def prompt_detail(prompt_id):
    conn = get_db()
    if request.method == 'PUT':
        data = request.json
        name = data.get('name', '').strip()
        content = data.get('content', '').strip()
        if not name or not content:
            return jsonify({'error': '指令名称和内容不能为空'}), 400
        conn.execute(
            'UPDATE prompts SET name = ?, content = ? WHERE id = ?',
            (name, content, prompt_id)
        )
        conn.commit()
        conn.close()
        return jsonify({'status': 'ok'})
    else:
        conn.execute('DELETE FROM prompts WHERE id = ?', (prompt_id,))
        conn.commit()
        conn.close()
        return jsonify({'status': 'ok'})

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)