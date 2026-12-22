# -*- coding: utf-8 -*-
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import math

OUT = Path(r"C:\Users\32606\Documents\deepseek-harness\default-workspace\book-analytics\report\assets")
OUT.mkdir(parents=True, exist_ok=True)
W, H = 2000, 1120
img = Image.new("RGB", (W, H), (250, 248, 244))
d = ImageDraw.Draw(img)
title = ImageFont.truetype(r"C:\Windows\Fonts\simhei.ttf", 34)
box = ImageFont.truetype(r"C:\Windows\Fonts\msyh.ttc", 23)
small = ImageFont.truetype(r"C:\Windows\Fonts\msyh.ttc", 18)
INK = (30, 43, 66)
BLUE = (49, 102, 163)
GREEN = (36, 128, 119)
ORANGE = (169, 105, 34)
GRAY = (100, 110, 125)


def arrow(x1, y1, x2, y2, color=GRAY, width=4):
    d.line([(x1, y1), (x2, y2)], fill=color, width=width)
    ang = math.atan2(y2 - y1, x2 - x1)
    for delta in (2.6, -2.6):
        d.line([(x2, y2), (x2 - 20 * math.cos(ang + delta), y2 - 20 * math.sin(ang + delta))], fill=color, width=width)


def box_rect(x, y, w, h, text, fill=(255, 255, 255), border=GREEN, color=INK, font=None):
    d.rounded_rectangle([x, y, x + w, y + h], radius=16, fill=fill, outline=border, width=3)
    font = font or box
    lines = text.split("\n")
    total = len(lines) * (font.size + 8)
    yy = y + (h - total) / 2
    for line in lines:
        tw = d.textlength(line, font=font)
        d.text((x + (w - tw) / 2, yy), line, font=font, fill=color)
        yy += font.size + 8


d.text((60, 32), "Book Pulse Web 全栈数据平台总体架构", font=title, fill=INK)
d.text((60, 80), "Spark 离线计算 + FastAPI 后端 + Vue/ECharts 前端 + 可选 LLM 解读", font=small, fill=GRAY)

# Row 1: data pipeline
y1 = 170
box_rect(55, y1, 285, 145, "数据源\nbooks.toscrape.com\n+ 模拟用户/事件", fill=(240, 247, 255), border=BLUE)
box_rect(380, y1, 310, 145, "Python 采集与生成\ncrawl_books.py\ngenerate_events.py", fill=(248, 245, 238), border=ORANGE)
box_rect(730, y1, 270, 145, "ODS 原始层\nbooks / users / events\nCSV", fill=(247, 249, 247), border=GREEN)
box_rect(1040, y1, 330, 145, "PySpark 3.5.3\nSpark ETL + Spark SQL\n+ MLlib", fill=(239, 249, 246), border=GREEN)
box_rect(1410, y1, 300, 145, "DWD 明细层\nDWD books/events\nParquet（按 month 分区）", fill=(255, 255, 255), border=GREEN)
for x1, x2 in [(340, 380), (690, 730), (1000, 1040), (1370, 1410)]:
    arrow(x1, y1 + 72, x2, y1 + 72)

# Row 2: analysis and web
y2 = 500
box_rect(55, y2, 340, 150, "Spark SQL / MLlib\n品类·价格·趋势·RFM\n用户分群 KMeans", fill=(239, 249, 246), border=GREEN)
box_rect(435, y2, 300, 150, "DWS / ADS\n经营指标 + RFM\nads/*.json", fill=(255, 255, 255), border=GREEN)
box_rect(775, y2, 300, 150, "dashboard.json\nSpark 离线结果\n一次性导出", fill=(255, 250, 238), border=ORANGE)
box_rect(1115, y2, 370, 150, "FastAPI 后端\n/api/dashboard\n/api/books\n/api/ai/insight", fill=(234, 244, 252), border=BLUE)
box_rect(1525, y2, 340, 150, "Vue 3 + ECharts\n前端大屏\nAPI 优先 / 静态回退", fill=(240, 247, 255), border=BLUE)
arrow(400, y2 + 75, 435, y2 + 75)
arrow(735, y2 + 75, 775, y2 + 75)
arrow(1075, y2 + 75, 1115, y2 + 75)
arrow(1485, y2 + 75, 1525, y2 + 75)
arrow(1210, y1 + 145, 700, y2)
arrow(590, y1 + 145, 300, y2)

d.text((1115, y2 + 178), "LLM：DeepSeek API（有 Key）｜规则版 Mock（无 Key）", font=small, fill=GRAY)
box_rect(1525, 760, 340, 90, "公网访问\nGitHub Pages / Render", fill=(255, 250, 238), border=ORANGE)
arrow(1695, y2 + 150, 1695, 760)

d.text((55, 940), "说明：图书元数据真实抓取；行为事件为课程设计模拟数据。Spark 负责离线分析，FastAPI 提供 Web 接口，LLM 接口在无 Key 时回退到规则版。", font=small, fill=GRAY)
d.text((55, 982), "前端在 API 环境读取 /api/dashboard，在静态托管环境自动回退到 web/data/dashboard.json。", font=small, fill=GRAY)

path = OUT / "architecture.png"
img.save(path)
print(path, img.size)
