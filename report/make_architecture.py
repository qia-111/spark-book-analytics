# -*- coding: utf-8 -*-
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

OUT = Path(r"C:\Users\32606\Documents\deepseek-harness\default-workspace\book-analytics\report\assets")
OUT.mkdir(parents=True, exist_ok=True)
W, H = 2000, 1100
img = Image.new("RGB", (W, H), (250, 248, 244))
d = ImageDraw.Draw(img)
title = ImageFont.truetype(r"C:\Windows\Fonts\simhei.ttf", 34)
box = ImageFont.truetype(r"C:\Windows\Fonts\msyh.ttc", 25)
small = ImageFont.truetype(r"C:\Windows\Fonts\msyh.ttc", 19)
mono = ImageFont.truetype(r"C:\Windows\Fonts\consola.ttf", 20)

INK = (30, 43, 66)
BLUE = (49, 102, 163)
GREEN = (36, 128, 119)
ORANGE = (169, 105, 34)
GRAY = (100, 110, 125)


def arrow(x1, y1, x2, y2, color=GRAY, width=4):
    d.line([(x1, y1), (x2, y2)], fill=color, width=width)
    import math
    ang = math.atan2(y2 - y1, x2 - x1)
    for delta in (2.6, -2.6):
        d.line([(x2, y2), (x2 - 22 * math.cos(ang + delta), y2 - 22 * math.sin(ang + delta))], fill=color, width=width)


def box_rect(x, y, w, h, text, fill=(255, 255, 255), border=BLUE, color=INK, font=None):
    d.rounded_rectangle([x, y, x + w, y + h], radius=18, fill=fill, outline=border, width=3)
    font = font or box
    lines = text.split("\n")
    total = len(lines) * (font.size + 10)
    yy = y + (h - total) / 2
    for line in lines:
        tw = d.textlength(line, font=font)
        d.text((x + (w - tw) / 2, yy), line, font=font, fill=color)
        yy += font.size + 10


# title
d.text((70, 36), "Book Pulse 数据平台总体架构", font=title, fill=INK)
d.text((70, 86), "真实图书元数据 + 模拟行为事件 → Spark 分层计算 → 静态可视化大屏", font=small, fill=GRAY)

# left column sources
box_rect(70, 210, 330, 150, "数据源\nbooks.toscrape.com\n+ 模拟用户/事件", fill=(240, 247, 255))
box_rect(70, 520, 330, 150, "Python 采集与生成\ncrawl_books.py\ngenerate_events.py", fill=(248, 245, 238))
box_rect(70, 820, 330, 130, "原始数据 ODS\nbooks.csv / users.csv\nevents.csv", fill=(247, 249, 247))
arrow(235, 362, 235, 512)
arrow(235, 672, 235, 812)

# center raw -> spark
box_rect(540, 210, 580, 150, "PySpark 3.5.3\nSpark ETL + Spark SQL + MLlib", fill=(239, 249, 246), border=GREEN)
arrow(402, 285, 532, 285, GREEN)

# center processing row
box_rect(500, 460, 320, 160, "DWD 明细层\nbooks / events\nParquet 分区", fill=(255, 255, 255), border=GREEN)
box_rect(900, 460, 360, 160, "DWS / ADS\n经营指标 + RFM\n用户分群", fill=(255, 255, 255), border=GREEN)
arrow(712, 362, 652, 452, GREEN)
arrow(822, 540, 892, 540, GREEN)
d.text((500, 660), "Spark SQL：品类/价格/趋势/渠道/TOP20", font=small, fill=GRAY)
d.text((940, 660), "MLlib KMeans：R/F/M 分群", font=small, fill=GRAY)

# export
box_rect(900, 790, 360, 140, "dashboard.json\n一次性导出，前端直接读取", fill=(255, 250, 238), border=ORANGE)
arrow(1080, 622, 1080, 782, ORANGE)

# frontend
box_rect(1410, 430, 480, 210, "Vue 3 + ECharts\n静态可视化大屏\n累计成交 / 趋势 / 品类 / 用户 / 榜单", fill=(239, 247, 255), border=BLUE)
arrow(1262, 860, 1410, 560, BLUE)
d.text((1410, 690), "GitHub Pages", font=box, fill=BLUE)
d.text((1410, 735), "https://qia-111.github.io/spark-book-analytics/", font=mono, fill=INK)
d.text((1410, 775), "无需后端；打开页面即可查看分析结果", font=small, fill=GRAY)

# footer note
d.text((70, 1020), "说明：图书元数据为真实抓取；用户与行为事件为课程设计模拟数据。Spark 与前端完全解耦，公网只托管静态结果。", font=small, fill=GRAY)

path = OUT / "architecture.png"
img.save(path)
print(path, img.size)
