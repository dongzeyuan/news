# -*- coding: utf-8 -*-
"""Flask Web 应用入口"""
import os
import re
import json
import threading
import time
import logging
import sys

# 配置日志 - 输出到文件
LOG_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'logs', 'supervision.log')
os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)

# 只输出到文件，不输出到控制台
root_logger = logging.getLogger()
root_logger.setLevel(logging.INFO)
root_logger.addHandler(logging.FileHandler(LOG_FILE, encoding='utf-8'))

# 禁用werkzeug的HTTP访问日志
logging.getLogger('werkzeug').setLevel(logging.WARNING)

# 添加scripts目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), 'scripts'))

from flask import Flask, render_template, jsonify, send_file, request
from db_helper import (
    fetch_homepage_news,
    get_recent_news_count,
    init_db_tables,
    init_supervision_tables
)

# 项目根目录
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE_DIR, 'scripts'))
LOG_FILE = os.path.join(BASE_DIR, 'web_fetch.log')

app = Flask(__name__)

# 任务状态存储
fetch_status = {
    'running': False,
    'message': '',
    'total_inserted': 0,
    'start_time': None,
    'end_time': None
}

# 固定的大区顺序
REGION_ORDER = ['华东地区', '西南地区', '华北地区', '华南地区', '华中地区', '东北地区', '西北地区']

def clean_date(date_str):
    """提取标准日期 YYYY-MM-DD"""
    if not date_str:
        return ''
    match = re.search(r'\d{4}[-.]\d{2}[-.]\d{2}', date_str)
    if match:
        return match.group().replace('.', '-')
    return ''

def run_fetch_task():
    """后台执行抓取任务"""
    global fetch_status
    fetch_status['running'] = True
    fetch_status['message'] = '正在初始化...'
    fetch_status['total_inserted'] = 0
    fetch_status['start_time'] = time.time()

    try:
        import run_fetcher
        run_fetcher.main()
        new_count = get_recent_news_count(5)
        fetch_status['total_inserted'] = new_count
        fetch_status['message'] = f'抓取完成，共新增 {new_count} 条新闻'
        logging.info(f"抓取任务完成，新增 {new_count} 条")
    except Exception as e:
        logging.exception("抓取任务异常")
        fetch_status['message'] = f'抓取失败: {str(e)}'
    finally:
        fetch_status['running'] = False
        fetch_status['end_time'] = time.time()

# ========== 页面路由 ==========
@app.route('/')
def index():
    rows = fetch_homepage_news(200)

    province_news = {}
    provinces_info = []
    for row in rows:
        item = row
        item['publish_date'] = clean_date(item.get('publish_date'))
        item['id'] = row['id']
        province = item['province']
        if province not in province_news:
            province_news[province] = []
            provinces_info.append({'name': province, 'region': item['region']})
        province_news[province].append(item)

    regions = {}
    for p in provinces_info:
        region = p['region']
        if region not in regions:
            regions[region] = []
        if p['name'] not in regions[region]:
            regions[region].append(p['name'])

    ordered_regions = {r: regions.get(r, []) for r in REGION_ORDER if r in regions}

    return render_template('index.html',
                           province_news=province_news,
                           regions=ordered_regions,
                           first_province=provinces_info[0]['name'] if provinces_info else None)

@app.route('/fetch', methods=['POST'])
def start_fetch():
    """启动抓取任务"""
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

@app.route('/favicon.svg')
def favicon():
    return send_file(os.path.join(os.path.dirname(__file__), 'sources', 'guizhou.svg'), mimetype='image/svg+xml')

# ========== 督办提醒页面 ==========
@app.route('/supervision')
def supervision_page():
    return render_template('supervision.html')

# ========== 配置管理 API ==========
@app.route('/api/config/<filename>', methods=['GET', 'POST'])
def config_api(filename):
    config_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'config')
    filepath = os.path.join(config_dir, filename)

    if request.method == 'GET':
        if os.path.exists(filepath):
            with open(filepath, 'r', encoding='utf-8') as f:
                return json.load(f)
        return jsonify({'error': 'File not found'}), 404
    else:
        try:
            data = request.get_data(as_text=True)
            json_data = json.loads(data)
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(json_data, f, ensure_ascii=False, indent=4)
            return jsonify({'status': 'ok'})
        except Exception as e:
            return jsonify({'error': str(e)}), 400

# ========== 注册蓝图 ==========
from api import topics_bp, todos_bp, tasks_bp, reminders_bp, supervision_bp

app.register_blueprint(topics_bp, url_prefix='')
app.register_blueprint(todos_bp, url_prefix='')
app.register_blueprint(tasks_bp, url_prefix='')
app.register_blueprint(reminders_bp, url_prefix='')
app.register_blueprint(supervision_bp, url_prefix='')

# 启动时初始化数据库
init_db_tables()
init_supervision_tables()

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)