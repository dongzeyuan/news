import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin

url = "https://jtw.sh.gov.cn/xydt/"
headers = {'User-Agent': 'Mozilla/5.0'}
res = requests.get(url, headers=headers)
res.encoding = 'utf-8'
soup = BeautifulSoup(res.text, 'html.parser')

items = soup.select('ul.uli14 li')
print(f"找到 {len(items)} 条新闻")
for li in items[:5]:
    a = li.select_one('a')
    date_span = li.select_one('span.date')
    if a:
        title = a.get_text(strip=True)
        link = urljoin(url, a['href'])  # 相对路径需要补全
        date = date_span.get_text(strip=True) if date_span else "无日期"
        print(f"标题: {title[:30]}...")
        print(f"链接: {link}")
        print(f"日期: {date}\n")