# -*- coding: utf-8 -*-
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
s = requests.Session()
s.headers.update({'User-Agent': 'Mozilla/5.0 course-project/1.0'})
r = s.get('https://books.toscrape.com/', timeout=30)
r.encoding = 'utf-8'
soup = BeautifulSoup(r.text, 'html.parser')
cats = soup.select('div.side_categories ul li ul li a')
print('categories', len(cats))
for a in cats[:5]:
    print(a.get_text(strip=True), urljoin(r.url, a.get('href')))
