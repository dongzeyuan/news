import re
import requests
import time
import random
import logging
from bs4 import BeautifulSoup
from urllib.parse import urljoin
from tenacity import retry, stop_after_attempt, wait_exponential

logger = logging.getLogger(__name__)

class ProvinceFetcher:
    def __init__(self, config, db_path):
        """
        config: 单个省份的配置字典（包含url, selectors等）
        db_path: 数据库文件路径
        """
        self.config = config
        self.db_path = db_path
        self.headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def _fetch_url(self, url, referer=None):
        """增强版请求函数"""
        headers = self.headers.copy()
        if referer:
            headers['Referer'] = referer
        else:
            headers['Referer'] = self.config['url']

        resp = requests.get(url, headers=headers, timeout=10)
        resp.encoding = self.config.get('encoding', 'utf-8')
        resp.raise_for_status()
        return resp.text

    def fetch_list(self, limit=10):
        """抓取列表页，返回 (title, date, link) 列表"""
        url = self.config['url']
        logger.info(f"[{self.config['name']}] 正在抓取列表页: {url}")
        html = self._fetch_url(url)
        soup = BeautifulSoup(html, 'html.parser')
        items = soup.select(self.config['list_item_selector'])[:limit]
        results = []
        for item in items:
            title_elem = item.select_one(self.config['title_selector'])
            link_elem = item.select_one(self.config['link_selector'])
            date_elem = item.select_one(self.config['date_selector']) if 'date_selector' in self.config else None
            if not title_elem or not link_elem:
                continue
            title = title_elem.get_text(strip=True)
            link = link_elem.get('href')
            if link:
                link = urljoin(url, link)
            date = date_elem.get_text(strip=True) if date_elem else None
            results.append((title, date, link))
        logger.info(f"[{self.config['name']}] 列表页抓取到 {len(results)} 条新闻")
        return results

    def fetch_article(self, article_url):
        """抓取正文"""
        logger.debug(f"[{self.config['name']}] 抓取详情页: {article_url}")
        html = self._fetch_url(article_url, referer=self.config['url'])
        soup = BeautifulSoup(html, 'html.parser')
        content_elem = soup.select_one(self.config['content_selector'])
        if not content_elem:
            logger.warning(f"[{self.config['name']}] 未找到正文容器: {article_url}")
            return None
        # 提取所有p标签文本，以双换行连接
        paragraphs = content_elem.find_all('p')
        if paragraphs:
            content = '\n\n'.join(p.get_text(strip=True) for p in paragraphs)
        else:
            content = content_elem.get_text(strip=True)
        return content

    def save_to_db(self, items):
        """将新闻列表存入数据库（items每个元素为 (title, date, link, content)）"""
        try:
            # 尝试使用连接池
            from db_pool import get_db_dict
            conn = get_db_dict()
        except ImportError:
            # 回退到原始实现
            import sqlite3
            conn = sqlite3.connect(self.db_path)
        
        cursor = conn.cursor()
        inserted = 0
        province = self.config['name']
        region = self.config['region']
        
        try:
            for title, date, link, content in items:
                try:
                    cursor.execute('''
                        INSERT OR IGNORE INTO news (province, region, title, publish_date, url, content)
                        VALUES (?, ?, ?, ?, ?, ?)
                    ''', (province, region, title, date, link, content))
                    if cursor.rowcount > 0:
                        inserted += 1
                except Exception as e:
                    logger.error(f"[{province}] 插入失败 {link}: {e}")
            
            conn.commit()
            logger.info(f"[{province}] 数据库新增 {inserted} 条记录")
            return inserted
        finally:
            # 确保连接被关闭或归还
            try:
                conn.close()
            except:
                pass

    def run(self, limit=10, delay=1):
        """执行完整抓取流程"""
        logger.info(f"开始抓取 {self.config['name']} ...")
        items = self.fetch_list(limit)
        if not items:
            logger.warning(f"{self.config['name']} 列表为空")
            return 0

        full_items = []
        for idx, (title, date, link) in enumerate(items, 1):
            logger.info(f"[{self.config['name']}] [{idx}/{len(items)}] 抓取详情: {title[:30]}...")
            content = self.fetch_article(link)
            full_items.append((title, date, link, content))
            if idx < len(items):
                time.sleep(random.uniform(delay*0.8, delay*1.2))  # 随机延时

        inserted = self.save_to_db(full_items)
        logger.info(f"{self.config['name']} 完成，新增 {inserted} 条")
        return inserted