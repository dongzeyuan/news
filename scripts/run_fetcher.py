#!/usr/bin/env python3
import json
import os
import sys
import logging
import sqlite3
from concurrent.futures import ThreadPoolExecutor, as_completed

# 添加项目根目录到路径，便于导入 fetcher
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)

from scripts.fetcher import ProvinceFetcher
from scripts.config_loader import get_config

# ========== 加载配置 ==========
CONFIG_PATH = os.path.join(BASE_DIR, 'config', 'provinces.json')

# 从统一配置加载参数
fetcher_config = get_config('fetcher', {})
database_config = get_config('database', {})
logging_config = get_config('logging', {})

DB_PATH = os.path.join(BASE_DIR, database_config.get('path', 'data/news.db'))
LOG_FILE = os.path.join(BASE_DIR, 'logs', 'fetcher.log')
MAX_WORKERS = fetcher_config.get('concurrent_requests', 5)
MAX_RETRIES = fetcher_config.get('max_retries', 3)
RETRY_DELAY = fetcher_config.get('retry_delay', 5)
TIMEOUT = fetcher_config.get('timeout', 30)
USER_AGENT = fetcher_config.get('user_agent', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
# =============================

def setup_logging():
    """配置日志，同时输出到文件和控制台"""
    logger = logging.getLogger()
    logger.setLevel(logging.INFO)

    # 文件处理器
    fh = logging.FileHandler(LOG_FILE, encoding='utf-8')
    fh.setLevel(logging.INFO)

    # 控制台处理器
    ch = logging.StreamHandler()
    ch.setLevel(logging.INFO)

    # 格式化
    formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    fh.setFormatter(formatter)
    ch.setFormatter(formatter)

    logger.addHandler(fh)
    logger.addHandler(ch)

def init_database(db_path):
    """确保数据库和表存在（自动创建目录）"""
    db_dir = os.path.dirname(db_path)
    if db_dir and not os.path.exists(db_dir):
        os.makedirs(db_dir)
        print(f"创建目录: {db_dir}")

    conn = sqlite3.connect(db_path)
    conn.execute('''
        CREATE TABLE IF NOT EXISTS news (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            province TEXT NOT NULL,
            region TEXT NOT NULL,
            title TEXT NOT NULL,
            publish_date TEXT,
            url TEXT UNIQUE NOT NULL,
            content TEXT,
            fetched_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS report_topics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            department TEXT NOT NULL,
            description TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    conn.execute('''
    CREATE TABLE IF NOT EXISTS topic_news (
        topic_id INTEGER NOT NULL,
        news_id INTEGER NOT NULL,
        added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        PRIMARY KEY (topic_id, news_id),
        FOREIGN KEY (topic_id) REFERENCES report_topics(id),
        FOREIGN KEY (news_id) REFERENCES news(id)
        )
    ''')

    conn.execute('''
    CREATE TABLE IF NOT EXISTS todos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        content TEXT NOT NULL,
        status INTEGER DEFAULT 0,  -- 0: 待办, 1: 已办
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    conn.commit()
    conn.close()
    logging.info(f"数据库初始化完成: {db_path}")

def fetch_province(province_name, config, db_path):
    """单个省份抓取任务（供线程池调用）"""
    # 检查是否启用
    if not config.get('enabled', True):
        logging.info(f"跳过 {province_name}（已禁用）")
        return province_name, 0

    # 检查配置是否完整（避免抓取不完整的省份）
    if '待补充' in str(config):
        logging.warning(f"跳过 {province_name}：配置不完整")
        return province_name, 0

    config['name'] = province_name
    fetcher = ProvinceFetcher(config, db_path)
    try:
        inserted = fetcher.run(limit=10, delay=1)
        return province_name, inserted
    except Exception as e:
        logging.exception(f"{province_name} 抓取异常: {e}")
        return province_name, 0

def main():
    setup_logging()
    logger = logging.getLogger(__name__)

    # 初始化数据库
    init_database(DB_PATH)

    # 加载配置文件
    try:
        with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
            provinces = json.load(f)
    except Exception as e:
        logger.error(f"加载配置文件失败: {e}")
        sys.exit(1)

    logger.info(f"共加载 {len(provinces)} 个省份配置，并发数 {MAX_WORKERS}")

    # 使用线程池并发抓取
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        future_to_province = {
            executor.submit(fetch_province, name, cfg, DB_PATH): name
            for name, cfg in provinces.items()
        }

        total_inserted = 0
        for future in as_completed(future_to_province):
            province_name = future_to_province[future]
            try:
                name, inserted = future.result()
                total_inserted += inserted
                logger.info(f"完成 {name}，新增 {inserted} 条")
            except Exception as e:
                logger.error(f"{province_name} 任务异常: {e}")

    logger.info(f"\n全部抓取完成，总计新增 {total_inserted} 条新闻。")

if __name__ == "__main__":
    main()