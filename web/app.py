# -*- coding: utf-8 -*-
"""Flask Web 应用入口"""
import os
import re
import json
import threading
import time
import sys

# 统一日志配置
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), 'scripts'))
from logging_config import setup_logging, get_logger
from config_loader import get_config

# 初始化日志系统
app_name = get_config('app.name', 'province_news')
log_level = get_config('logging.log_level', 'INFO')
console_output = get_config('logging.console_output', True)
setup_logging(app_name=f'{app_name}_web', log_level=log_level, console_output=console_output)
logger = get_logger(__name__)

# 加载调度配置
SCHEDULER_HOUR = get_config('scheduler.hour', 12)
SCHEDULER_MINUTE = get_config('scheduler.minute', 30)
CHECK_START = get_config('scheduler.check_window_start', 20)
CHECK_END = get_config('scheduler.check_window_end', 40)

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
sys.path.insert(0, os.path.join(BASE_DIR, 'web'))  # 添加web目录以便导入api模块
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
REGION_ORDER = get_config('web.region_order', ['华东地区', '西南地区', '华北地区', '华南地区', '华中地区', '东北地区', '西北地区'])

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
        recent_days = get_config('web.recent_news_days', 5)
        new_count = get_recent_news_count(recent_days)
        fetch_status['total_inserted'] = new_count
        fetch_status['message'] = f'抓取完成，共新增 {new_count} 条新闻'
        logger.info(f"抓取任务完成，新增 {new_count} 条")
    except Exception as e:
        logger.exception("抓取任务异常")
        fetch_status['message'] = f'抓取失败: {str(e)}'
    finally:
        fetch_status['running'] = False
        fetch_status['end_time'] = time.time()

# ========== 页面路由 ==========
@app.route('/')
def index():
    homepage_limit = get_config('web.homepage_news_limit', 200)
    rows = fetch_homepage_news(homepage_limit)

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
from api import topics_bp, todos_bp, tasks_bp, supervision_bp

app.register_blueprint(topics_bp, url_prefix='')
app.register_blueprint(todos_bp, url_prefix='')
app.register_blueprint(tasks_bp, url_prefix='')
app.register_blueprint(supervision_bp, url_prefix='')

# 启动时初始化数据库
init_db_tables()
init_supervision_tables()

# 启动定时任务调度器
def send_scheduled_reminders():
    """检查并发送已到期的定时提醒"""
    from db_helper import get_pending_scheduled, update_assignment, mark_as_reminded
    from wechat_helper import send_to_wechat, build_reminder_message

    assignments = get_pending_scheduled()
    if not assignments:
        return

    # 按科室分组发送
    groups = {}
    for a in assignments:
        key = a.get('wechat_name') or a['dept_name']
        if key not in groups:
            groups[key] = {'dept_name': a['dept_name'], 'assign_ids': [], 'tasks': [], 'remarks': []}
        groups[key]['assign_ids'].append(a['id'])
        groups[key]['tasks'].append({'name': a['task_name'], 'due': str(a['due_date'])})
        if a.get('remark'):
            groups[key]['remarks'].append(a['remark'])

    for i, (wechat_name, data) in enumerate(groups.items()):
        msg = build_reminder_message(data['tasks'], data['dept_name'])

        success, result = send_to_wechat(wechat_name, msg, activate=(i==0))
        if success:
            for aid in data['assign_ids']:
                mark_as_reminded(aid)
                update_assignment(aid, schedule_status='sent')
            logger.info(f"定时发送成功: {wechat_name}")
        else:
            logger.error(f"定时发送失败: {wechat_name} - {result}")

# 使用APScheduler
try:
    from apscheduler.schedulers.background import BackgroundScheduler

    scheduler = BackgroundScheduler()
    # 每天在配置的时间窗口内，每分钟执行一次
    scheduler.add_job(send_scheduled_reminders, 'cron', hour=str(SCHEDULER_HOUR), minute=f'{CHECK_START}-{CHECK_END}', id='scheduled_reminders')
    scheduler.start()
    logger.info(f"定时任务调度器已启动（每天{SCHEDULER_HOUR}:{SCHEDULER_MINUTE:02d}，检查窗口{CHECK_START}-{CHECK_END}每分钟）")
except ImportError:
    # 备用方案：使用简单线程定时检查
    import threading
    def backup_scheduler():
        from datetime import datetime
        while True:
            now = datetime.now()
            # 只在配置的时间窗口内检查
            if now.hour == SCHEDULER_HOUR and CHECK_START <= now.minute <= CHECK_END:
                send_scheduled_reminders()
            time.sleep(60)

    backup_thread = threading.Thread(target=backup_scheduler, daemon=True)
    backup_thread.start()
    logger.info(f"备用定时任务调度器已启动（每天{SCHEDULER_HOUR}:{SCHEDULER_MINUTE:02d}，检查窗口{CHECK_START}-{CHECK_END}每分钟）")

if __name__ == '__main__':
    debug_mode = get_config('app.debug', True)
    host = get_config('app.host', '0.0.0.0')
    port = get_config('app.port', 5000)
    app.run(debug=debug_mode, host=host, port=port)
