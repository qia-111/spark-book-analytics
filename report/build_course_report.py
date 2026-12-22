# -*- coding: utf-8 -*-
"""Build the Web full-stack course design report for Book Pulse."""
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

from build_report_template import (
    add_body,
    add_code,
    add_figure,
    add_h1,
    add_sub,
    add_table,
    set_run,
)

TEMPLATE = Path(r"C:\Users\32606\Desktop\实验\大数据实验\实验1-傅文彬-20244080317.docx")
OUT = Path(r"C:\Users\32606\Desktop\实验\课程设计报告-基于Spark的图书数据分析平台-傅文彬-20244080317.docx")
BASE = Path(r"C:\Users\32606\Documents\deepseek-harness\default-workspace\book-analytics")
ASSETS = BASE / "report" / "assets"
SHOTS = BASE / "web" / "screenshots"


def prepare_cover(doc):
    semester = doc.paragraphs[4]
    if semester.runs:
        semester.runs[0].text = "（ 2026年秋季学期 ）"
        for r in semester.runs[1:]:
            r.text = ""
    cover_title = doc.paragraphs[3]
    if cover_title.runs:
        cover_title.runs[0].text = "课 程 设 计 报 告"
        for r in cover_title.runs[1:]:
            r.text = ""
    course = doc.paragraphs[10]
    for r in course.runs:
        if "大数据平台" in r.text:
            r.text = " Web全栈开发课程设计"
        elif r.text.strip() in ("A", "B"):
            r.text = ""
        r.font.name = "宋体"
        r._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), "宋体")

    title = doc.paragraphs[5]
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title.paragraph_format.first_line_indent = Cm(0)
    title.paragraph_format.line_spacing = 1.1
    title.paragraph_format.space_before = Pt(6)
    title.paragraph_format.space_after = Pt(0)
    run = title.add_run("基于 Spark 与 FastAPI 的图书销售数据\n全栈分析平台")
    set_run(run, "黑体", 18, True)


def build():
    doc = Document(str(TEMPLATE))
    prepare_cover(doc)
    for p in list(doc.paragraphs[18:]):
        p._element.getparent().remove(p._element)

    # ---------------------------------------------------------------
    # 摘要
    # ---------------------------------------------------------------
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    r = p.add_run("摘  要")
    set_run(r, "黑体", 16, True)

    add_body(doc, "本课程设计面向 Web 全栈应用场景，完成了一个从数据采集、Spark 离线分析、FastAPI 后端接口、LLM 数据解读到 Vue 前端与公网部署的完整项目。项目抓取 books.toscrape.com 的 1,000 本图书、50 个品类真实元数据，并生成 2,000 个用户、100,000 条浏览、加购、购买、借阅行为事件，用于验证 Spark 离线分析链路。")
    add_body(doc, "系统以 PySpark 3.5.3 为计算引擎，构建 ODS、DWD、DWS、ADS 四层数据仓库，使用 Spark SQL 计算品类、价格带、评分、月度趋势、渠道和畅销书等指标，使用 Spark MLlib KMeans 对用户 R/F/M 特征做四类分群。除 local[2] 模式外，项目还启动 Spark standalone master 和 worker（1 个 worker、2 个 core），在 Spark UI 中验证作业由独立 executor 调度执行。分析结果导出为轻量 JSON，由 FastAPI 后端提供 /api/dashboard、/api/books、/api/ai/insight 接口，Vue 3 + ECharts 前端优先调用 API、在静态环境回退到 JSON；LLM 接口在配置 Key 时调用 DeepSeek，无 Key 时使用规则版 Mock。")
    add_body(doc, "实验结果表明：在 100,000 条行为事件中，购买事件 21,963 次，销量 43,827 本，成交额 £1,376,552.40；£40 以上价格带的收入最高；RFM 四类用户中，高价值用户 277 人、活跃用户 700 人、低价值用户 797 人、流失风险用户 195 人，KMeans 轮廓系数约为 0.5947。公网大屏可正常访问，验证了从数据到展示的完整闭环。")

    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10)
    r = p.add_run("关键词：")
    set_run(r, "黑体", 11.5, True)
    r2 = p.add_run("Spark；数据仓库；Spark SQL；MLlib；KMeans；FastAPI；LLM；Web 全栈")
    set_run(r2, "宋体", 11.5)

    # ---------------------------------------------------------------
    add_h1(doc, "一、项目背景与需求分析", page_break=True)
    add_body(doc, "图书零售既需要了解“哪些书好卖”，也需要回答“什么价格带贡献收入”“哪些用户值得重点运营”“不同渠道的效率如何”等问题。这些问题涉及海量、结构化的业务数据，适合用 Spark 做离线数据仓库和分析。")
    add_body(doc, "本项目的目标不是做一个简单的图表页面，而是完成一套可复现、可部署的 Web 全栈应用：数据从真实站点采集，经过 Spark 分层建模，通过 FastAPI 提供 API，使用 Vue 前端展示，并接入可选的 LLM 数据解读。")

    add_sub(doc, "1.1 功能需求")
    add_table(
        doc,
        ["需求", "说明"],
        [
            ["数据采集", "抓取 1,000 本图书的真实元数据，字段包括书名、品类、价格、评分、库存等"],
            ["行为数据", "生成用户、浏览、加购、购买、借阅事件，支持销售与 RFM 分析"],
            ["数据仓库", "完成 ODS → DWD → DWS → ADS 分层，支持重复运行"],
            ["统计分析", "品类、价格带、评分、月度趋势、渠道、畅销书 TOP 20"],
            ["用户分群", "提取 R/F/M 特征，用 KMeans 聚成四类用户"],
            ["Web 后端", "FastAPI 提供 /api/dashboard、/api/books、/api/ai/insight"],
            ["前端交互", "Vue 3 + ECharts 大屏，包含总览、趋势、品类、用户、榜单、检索"],
            ["AI 解读", "基于 Spark 聚合摘要调用 LLM，无 Key 时使用规则版 Mock"],
            ["公网部署", "GitHub Pages 静态前端；FastAPI 可部署到 Render 等 Python 平台"],
        ],
        [3.4, 10.6],
        caption="表 1　系统功能需求",
        font_size=9.5,
    )
    add_body(doc, "非功能需求包括：分析流程可复现；原始数据与模拟数据边界清晰；页面在桌面端和移动端可浏览；静态模式不依赖本机后端，API 模式通过 FastAPI 提供服务；报告中给出真实运行数据而不是占位数字。")

    add_sub(doc, "1.2 交付物")
    add_body(doc, "课程设计交付物包括三部分：一是设计报告（本文）；二是完整源码、数据、Spark 作业和运行说明；三是公网可访问网址。当前公网地址为 https://qia-111.github.io/spark-book-analytics/ ，源码仓库为 https://github.com/qia-111/spark-book-analytics 。")

    # ---------------------------------------------------------------
    add_h1(doc, "二、数据来源与数据说明")
    add_body(doc, "项目数据分为“真实图书元数据”和“模拟用户行为数据”两类。两类数据在报告和页面中都做了明确区分，避免把模拟结果误读为真实商业结论。")

    add_sub(doc, "2.1 图书元数据")
    add_body(doc, "图书元数据来自 books.toscrape.com。该站点是公开的网页抓取练习站点，包含 1,000 本图书、50 个品类。爬虫先读取分类列表，再分页遍历每个品类，最后并发访问图书详情页，解析评论数、UPC 和库存，最终保存为 books.csv 和 books.db。")
    add_table(
        doc,
        ["字段", "含义", "示例"],
        [
            ["book_id", "内部图书编号", "1"],
            ["title", "书名", "Into the Wild"],
            ["category", "品类", "Travel"],
            ["price_gbp", "价格（英镑）", "56.70"],
            ["rating", "1～5 星评分", "5"],
            ["stock", "库存数量", "3"],
            ["availability", "库存描述", "In stock (3 available)"],
            ["upc", "站点 UPC", "a7c3f1010d64799a"],
        ],
        [3.0, 5.4, 5.4],
        caption="表 2　图书元数据字段",
        font_size=9.5,
    )
    add_body(doc, "清洗时对原始站点的两个非标准分类做了归并：Default 归为“综合”，Add a comment 归为“互动”；其余品类保持原名。最终数据为 1,000 本、50 个品类，价格范围 £10.00～£59.99，平均价格 £35.07，平均评分 2.92。")

    add_sub(doc, "2.2 用户与行为事件")
    add_body(doc, "由于公开图书元数据没有销售流水，项目用固定随机种子生成 2,000 个用户和 100,000 条行为事件，字段与生成规则如下表所示。事件不是真实成交记录，而是用来验证 Spark 分层、SQL 聚合和 MLlib 建模的模拟业务数据。")
    add_table(
        doc,
        ["字段", "含义"],
        [
            ["event_id", "事件编号 E0000001～E0100000"],
            ["user_id", "用户编号 1～2000"],
            ["book_id", "关联图书编号"],
            ["event_time", "事件时间，2026-01-01 至 2026-12-15"],
            ["event_type", "view / cart / purchase / borrow"],
            ["channel", "web / app / store"],
            ["quantity", "购买数量（其他事件为 1）"],
            ["amount", "购买金额，其他事件为 0"],
        ],
        [3.4, 10.6],
        caption="表 3　行为事件字段",
        font_size=9.5,
    )
    add_body(doc, "生成器为每个用户设置 2～3 个偏好品类、活跃度和价格敏感度；按用户偏好选择图书，按月份施加季节权重，再按 view、cart、purchase、borrow 的概率生成事件。最终事件分布为：浏览 55,218 条、购买 21,963 条、加购 16,837 条、借阅 5,982 条。")

    # ---------------------------------------------------------------
    add_h1(doc, "三、系统总体架构")
    add_body(doc, "项目采用前后端分离 + 静态托管的双模式。FastAPI 后端提供 /api/dashboard、/api/books、/api/ai/insight 接口，并可直接托管 Vue 前端；前端优先请求 /api/dashboard，若处于 GitHub Pages 静态托管环境则自动回退到 web/data/dashboard.json。")
    add_figure(doc, ASSETS / "architecture.png", "图 1　Book Pulse 数据平台总体架构", 15.0)
    add_body(doc, "这种架构有两个好处：第一，免费平台无法长期运行 Spark 集群时，公网页面仍然稳定可用；第二，Spark 计算和前端展示完全解耦，后续可以把离线作业替换成实时作业，而页面结构基本不变。")

    add_sub(doc, "3.1 技术栈")
    add_table(
        doc,
        ["层次", "技术", "用途"],
        [
            ["数据采集", "Python、requests、BeautifulSoup", "抓取 1,000 本图书"],
            ["数据生成", "NumPy、Pandas", "生成用户与 100,000 条事件"],
            ["批处理", "PySpark 3.5.3", "ETL、Spark SQL、MLlib"],
            ["存储", "CSV / Parquet / JSON", "ODS、DWD、DWS、ADS"],
            ["前端", "Vue 3、ECharts 5.5", "可视化大屏与 AI 解读入口"],
            ["后端", "FastAPI、Uvicorn", "数据 API、图书检索、AI 接口、静态托管"],
            ["LLM", "DeepSeek Chat Completions / Mock", "经营数据解读，无 Key 时降级"],
            ["部署", "GitHub Pages / Render", "静态前端与 Python Web 服务"],
        ],
        [3.0, 5.5, 6.0],
        caption="表 4　技术栈",
        font_size=9.5,
    )

    add_sub(doc, "3.2 运行环境")
    add_body(doc, "项目在 Windows 11 上完成，Python 使用 3.12，Spark 使用 3.5.3，Java 使用 17.0.13（PySpark 3.5 不兼容 Java 25，因此单独配置了 JDK 17）；Windows 下通过 winutils 提供 Hadoop 本地文件系统支持。日常调试使用 local[2]；另外启动了一个 Spark standalone master 和一个 worker（2 个 core、1 GB 内存），用于验证作业的独立 executor 调度。")

    # ---------------------------------------------------------------
    add_h1(doc, "四、数据仓库与 ETL")
    add_body(doc, "数据仓库分为 ODS、DWD、DWS、ADS 四层。ODS 保留原始 CSV；DWD 做类型转换、去重、维度关联和 Parquet 分区；DWS 存放聚合结果；ADS 生成前端需要的 JSON。")

    add_table(
        doc,
        ["层次", "内容", "输出"],
        [
            ["ODS", "books.csv、users.csv、events.csv", "原始 CSV"],
            ["DWD", "dwd_books、dwd_events（按 month 分区）", "Parquet"],
            ["DWS", "品类销售、价格分布、月销售、RFM、用户分群", "Parquet"],
            ["ADS", "overview / category / trend / rfm 等", "JSON"],
        ],
        [2.0, 8.6, 3.8],
        caption="表 5　数据仓库分层",
        font_size=9.5,
    )

    add_sub(doc, "4.1 五个 Spark 作业")
    add_body(doc, "项目将 ETL 拆成五个作业，便于逐层排查问题：")
    add_table(
        doc,
        ["作业", "输入", "主要工作", "输出"],
        [
            ["01_clean_books", "raw/books.csv", "去重、价格/评分/库存清洗、品类归并、价格带", "dwd_books"],
            ["02_clean_events", "raw/events.csv、users.csv", "时间解析、日期/月份/星期拆分、关联图书", "dwd_events"],
            ["03_sales_analysis", "dwd_books、dwd_events", "Spark SQL 指标与排行榜", "DWS parquet + JSON"],
            ["04_rfm_clusters", "purchases", "RFM + StandardScaler + KMeans", "rfm_clusters.json"],
            ["05_export_dashboard_data", "ADS JSON", "合并前端数据包", "dashboard.json"],
        ],
        [3.3, 3.6, 4.8, 2.8],
        caption="表 6　Spark 作业清单",
        font_size=8.8,
    )
    add_code(doc, [
        "events = (spark.read.csv(...)",
        "    .withColumn('event_time', to_timestamp('event_time',",
        "        'yyyy-MM-dd HH:mm:ss'))",
        "    .withColumn('month', date_format('event_time', 'yyyy-MM'))",
        "    .withColumn('is_purchase',",
        "        when(col('event_type') == 'purchase', 1).otherwise(0)))",
        "dwd.write.mode('overwrite').partitionBy('month').parquet(out)",
    ])

    # ---------------------------------------------------------------
    add_h1(doc, "五、Spark SQL 分析")
    add_body(doc, "分析层围绕图书零售的经营问题设计指标，所有数据来自 DWD 明细表，通过 Spark SQL 聚合。")
    add_table(
        doc,
        ["指标", "计算口径", "结果"],
        [
            ["图书总数", "dwd_books 去重计数", "1,000"],
            ["品类数", "category 去重", "50"],
            ["行为事件", "dwd_events 计数", "100,000"],
            ["购买用户", "购买事件 user_id 去重", "1,997"],
            ["订单数", "purchase 事件数", "21,963"],
            ["销量", "purchase quantity 求和", "43,827 本"],
            ["成交金额", "purchase amount 求和", "£1,376,552.40"],
            ["平均价格", "图书价格均值", "£35.07"],
            ["平均评分", "图书评分均值", "2.92"],
        ],
        [3.1, 6.8, 4.5],
        caption="表 7　核心经营指标",
        font_size=9.5,
    )
    add_body(doc, "图 2 是可视化大屏的总览截图。成交金额、订单数、用户数、客单价等指标与 Spark SQL 结果逐一对应。")
    add_figure(doc, SHOTS / "overview_light.png", "图 2　Book Pulse 数据大屏总览", 15.0)

    add_sub(doc, "5.1 品类与价格")
    add_body(doc, "按成交额统计，综合、Nonfiction、互动三个品类排名前三，成交额分别约为 £79,849.94、£61,995.95、£50,975.16。价格带方面，£40 以上图书贡献 £769,448.01，占全部成交额约 55.9%；£20～40 贡献 £471,488.75，低于 £20 贡献 £135,615.64。")
    add_body(doc, "该结果说明在高价书占比较高的品类结构中，客单价对总收入的影响很直接。但需要注意，行为事件是模拟生成的，价格与销量的关系被生成规则影响，不能直接当作真实市场结论。")
    add_figure(doc, SHOTS / "category_light2.png", "图 3　品类成交额、价格带与评分分布", 15.0)

    add_sub(doc, "5.2 月度趋势与渠道")
    add_body(doc, "月度成交额在 1～11 月大致保持 10.9 万～12.7 万英镑，12 月因数据只到 12 月 15 日，金额为 £56,187.15，属于未完整月份。渠道方面，web 占 47.90%，app 占 44.17%，store 占 7.93%，线上渠道合计超过 92%。")
    add_body(doc, "该结果可以支持“优先保障 Web/App 体验、门店做补充”的运营建议；但渠道数据同样是模拟生成，真实项目需要接入订单系统或埋点日志。")
    add_table(
        doc,
        ["渠道", "订单数", "销量", "成交额", "收入占比"],
        [
            ["web", "10,474", "20,901", "£659,388.94", "47.90%"],
            ["app", "9,750", "19,439", "£608,053.04", "44.17%"],
            ["store", "1,739", "3,487", "£109,110.42", "7.93%"],
        ],
        [2.2, 2.8, 2.3, 3.8, 2.7],
        caption="表 8　渠道成交结果",
        font_size=9.5,
    )

    add_sub(doc, "5.3 畅销书 TOP 20")
    add_body(doc, "畅销书榜按成交额排序，排名前五的是 Silence in the Dark (Logan Point #4)、Suzie Snowflake: One beautiful flake (a self-esteem story)、Catastrophic Happiness: Finding Joy in Childhood's Messy Years、The Grownup、Amid the Chaos。图书书名和品类来自真实抓取元数据，销量和成交额来自模拟事件。")
    add_figure(doc, SHOTS / "ranking_light.png", "图 4　畅销书 TOP 20", 15.0)

    # ---------------------------------------------------------------
    add_sub(doc, "5.4 Spark Standalone 集群运行验证")
    add_body(doc, "为了提供更直接的分布式运行证据，除了 local[2] 之外，还在本机启动了 Spark standalone 集群：1 个 Master、1 个 Worker，Worker 提供 2 个 core 和 1 GB 内存。Master UI 监听 8080，Worker UI 监听 8082；作业通过 SPARK_MASTER=spark://127.0.0.1:7077 提交，并启用 Spark Application UI。")
    add_code(doc, [
        "# 启动 Master 与 Worker（PySpark 发行包的 jars 目录）",
        "java -cp pyspark\\jars\\* org.apache.spark.deploy.master.Master \\",
        "  --host 127.0.0.1 --port 7077 --webui-port 8080",
        "java -cp pyspark\\jars\\* org.apache.spark.deploy.worker.Worker \\",
        "  spark://127.0.0.1:7077 --cores 2 --memory 1g",
        "",
        "$env:SPARK_MASTER='spark://127.0.0.1:7077'",
        "$env:SPARK_UI='1'",
        "python spark/jobs/03_sales_analysis.py",
    ])
    add_body(doc, "作业运行期间，Master UI 显示 Alive Workers=1、Cores in use=2/2、Applications=1 Running；Application UI 的 Executors 页显示 2 个 Active Executor、90 个已完成 Task，累计 Input 约 38 MB、Shuffle Read/Write 约 1.5 MB。作业结束后，Master UI 显示应用 app-20261221225931-0000 状态 FINISHED、耗时约 2.2 分钟。")
    add_figure(doc, SHOTS / "spark_master.png", "图 5　Spark Standalone Master UI：1 个 Worker、2 个 core，应用 FINISHED", 14.5)
    add_figure(doc, SHOTS / "spark_executors.png", "图 6　Spark Application UI：2 个 Executor、90 个 Task 完成", 14.5)
    add_body(doc, "需要说明的是，这是在一台机器上启动的 standalone Master + Worker，不是多机物理集群；它能够证明作业经过 standalone 调度、使用独立 Executor 和 Spark UI 可观测，但生产级分布式部署仍需要多台机器或资源管理器。")

    add_h1(doc, "六、Spark MLlib 用户分群")
    add_body(doc, "用户分群采用经典的 RFM 模型：R 表示最近一次购买距参考日期的天数，F 表示购买次数，M 表示累计成交金额。参考日期取数据中的最大购买时间（2026-12-15）。")
    add_code(doc, [
        "rfm = (purchases.groupBy('user_id')",
        "    .agg(max('event_time').alias('last_purchase'),",
        "         count('*').alias('frequency'),",
        "         sum('amount').alias('monetary'))",
        "    .withColumn('recency_days', datediff(lit(ref), last_purchase)))",
        "",
        "assembler = VectorAssembler(",
        "    inputCols=['recency_days','frequency','monetary'],",
        "    outputCol='features')",
        "kmeans = KMeans(k=4, seed=42, featuresCol='scaled')",
    ])
    add_body(doc, "由于 R、F、M 量纲差异很大，先使用 StandardScaler 做标准化，再用 KMeans 聚类。聚类完成后用轮廓系数（silhouette）评估，并用各簇的平均 R、F、M 给簇命名：平均消费金额最高的是高价值用户，平均最近购买时间最久的是流失风险用户，消费金额最低的是低价值用户，剩余为活跃用户。")
    add_body(doc, "实际轮廓系数为 0.5947，四类用户结果如下表。高价值用户只有 277 人，但平均客单价 £1,523.67、平均购买 23.33 次；流失风险用户 195 人，最近一次购买平均距今约 185.6 天。")
    add_table(
        doc,
        ["用户分群", "人数", "平均最近天数", "平均频次", "平均消费", "总消费"],
        [
            ["低价值用户", "797", "41.8", "6.43", "£386.14", "£307,750.34"],
            ["活跃用户", "700", "21.3", "13.95", "£866.36", "£606,449.23"],
            ["高价值用户", "277", "14.8", "23.33", "£1,523.67", "£422,057.45"],
            ["流失风险用户", "195", "185.6", "3.13", "£206.64", "£40,295.38"],
        ],
        [2.8, 1.4, 2.6, 2.0, 2.4, 2.8],
        caption="表 9　RFM 四类用户结果",
        font_size=9.0,
    )
    add_figure(doc, SHOTS / "users_light2.png", "图 7　用户分群与消费贡献", 15.0)
    add_body(doc, "从运营角度，高价值用户应做会员维护和专属推荐；活跃用户可通过提升购买频次向高价值迁移；低价值用户可通过低价品类和优惠券提升；流失风险用户适合做召回。上述建议基于模拟数据，真实业务中还需要结合利润、退货率和生命周期价值进一步验证。")

    # ---------------------------------------------------------------
    add_h1(doc, "七、Web 全栈实现")
    add_body(doc, "前端使用 Vue 3 做数据驱动，ECharts 5.5 做图表渲染，所有依赖文件放在 vendor 目录中，不依赖外部 CDN。页面采用暖白底色、分段主题色块和轻阴影卡片：总览用米白，趋势区用浅蓝，品类区用浅绿，用户区用浅紫，榜单用白底表格，结论区用暖陶色，避免全篇单一深色。桌面端采用左侧导航 + 主内容区，移动端隐藏侧边栏并单列显示。")
    add_table(
        doc,
        ["页面模块", "内容"],
        [
            ["总览", "8 个 KPI 卡片：图书数、事件数、成交额、用户数、订单、价格、评分、客单价"],
            ["销售趋势", "月度成交额柱状图、购买用户折线、渠道贡献环图"],
            ["品类与价格", "品类成交额 TOP 12、价格带收入环图、评分分布柱状图"],
            ["用户分群", "RFM 四类用户卡片、分群人数与客单价组合图"],
            ["畅销榜", "TOP 20 图书表格：书名、品类、价格、评分、订单、销量、成交额"],
            ["图书检索", "按书名/品类筛选 1,000 本图书，显示前 40 条"],
            ["分析结论", "品类集中度、价格带策略、用户价值三张结论卡片"],
            ["AI 解读", "FastAPI + LLM 后端，输入问题生成经营分析建议（无 Key 用规则版）"],
        ],
        [3.4, 10.6],
        caption="表 10　可视化页面模块",
        font_size=9.5,
    )

    add_sub(doc, "7.1 FastAPI 后端与接口")
    add_body(doc, "项目使用 FastAPI 实现 Web 后端：启动时加载 Spark 导出的 dashboard.json，提供健康检查、看板数据、图书分页检索和 AI 解读接口；同时通过 StaticFiles 直接托管 Vue 前端。API Key 只放在服务端环境变量，浏览器只访问 /api/*。")
    add_code(doc, [
        "app = FastAPI()",
        "@app.get('/api/dashboard')",
        "def dashboard(): return load_dashboard()",
        "",
        "@app.get('/api/books')",
        "def books(q='', category='', page=1, page_size=20): ...",
        "",
        "@app.post('/api/ai/insight')",
        "def ai_insight(payload: InsightRequest): ...",
    ])
    add_table(
        doc,
        ["接口", "方法", "作用"],
        [
            ["/api/health", "GET", "服务与数据文件状态"],
            ["/api/dashboard", "GET", "返回 KPI、品类、趋势、RFM 等看板数据"],
            ["/api/books", "GET", "按关键词/品类筛选图书，支持分页"],
            ["/api/ai/insight", "POST", "基于 Spark 聚合摘要生成经营建议"],
        ],
        [4.5, 2.0, 8.3],
        caption="表 11　FastAPI 接口",
        font_size=9.5,
    )

    add_sub(doc, "7.2 AI 数据解读与降级")
    add_body(doc, "AI 接口把图书数、成交额、客单价、RFM 分群等摘要作为上下文，发送给 OpenAI 兼容的 DeepSeek Chat Completions 接口；若未配置 DEEPSEEK_API_KEY，则返回基于同一份 Spark 聚合结果的规则版回答，并明确标注为 Mock，不伪造真实模型输出。")
    add_figure(doc, SHOTS / "ai_section.png", "图 8　Web 全栈页面中的 AI 数据解读模块", 15.0)
    add_body(doc, "在课程演示环境中，AI 接口的调用需要 FastAPI 后端运行；若处于 GitHub Pages 静态托管环境，页面会显示 AI 模块并使用客户端规则版解读，同时提示启动 FastAPI 后可切换后端 LLM。")

    add_sub(doc, "7.3 前端 API 优先与静态回退")
    add_body(doc, "前端先请求 /api/dashboard；若返回成功，则进入 API 模式，AI 解读调用 FastAPI；若处于 GitHub Pages 等静态托管环境，接口不存在，则自动回退读取 web/data/dashboard.json，AI 模块使用客户端规则版。这样同一份前端同时支持“FastAPI 全栈运行”和“静态大屏展示”两种部署方式。")
    add_body(doc, "页面最终读取 web/data/dashboard.json 或 /api/dashboard，不直接连接 Spark。Spark 作业可以在本地重新运行，生成新的 JSON 后再同步到 docs/，即可更新公网页面。")

    # ---------------------------------------------------------------
    add_h1(doc, "八、系统测试与运行结果")
    add_body(doc, "本次测试覆盖数据采集、Spark ETL、指标计算、MLlib 分群、Spark standalone 调度、FastAPI API、AI 接口和前端加载等环节。日常环境为 Windows 11 + JDK 17 + PySpark 3.5.3；除 local[2] 外，还在 standalone Master + 1 个 Worker（2 core）上验证了 03 销售分析作业。")

    add_table(
        doc,
        ["测试项", "输入/操作", "预期", "实际结果"],
        [
            ["图书采集", "抓取 50 个品类", "1,000 本", "1,000 本；50 个品类；无缺失值"],
            ["事件生成", "2,000 用户/100,000 事件", "四类事件", "view 55,218 / purchase 21,963 / cart 16,837 / borrow 5,982"],
            ["DWD 清洗", "01、02 作业", "Parquet 可查询", "dwd_books 1,000；dwd_events 100,000"],
            ["Spark SQL", "03 作业", "指标完整", "overview 等指标与 JSON 输出正常"],
            ["Standalone 集群", "1 Master + 1 Worker", "独立 Executor 调度", "2 Executor、90 Task；应用 FINISHED 约 2.2 分钟"],
            ["MLlib", "04 作业", "4 类分群", "silhouette 0.5947；四类用户 797/700/277/195"],
            ["FastAPI", "/api/health、/api/dashboard、/api/books", "API 可用", "health=ok；dashboard 返回；/api/books 支持检索与分页"],
            ["AI 接口", "POST /api/ai/insight", "可返回解读", "无 Key 时 mode=mock，返回规则版解读"],
            ["前端加载", "打开本地页面", "图表有数据", "dashboard.json 加载成功，6 个图表正常渲染"],
        ],
        [2.7, 3.6, 2.4, 5.7],
        caption="表 12　系统测试结果",
        font_size=9.0,
    )
    add_body(doc, "需要说明：表 12 中 Spark SQL 的“指标完整”以实际运行日志和 dashboard JSON 为依据；模拟数据规模为 10 万条事件，目的是验证分析流程，不代表生产级数据量。")

    # ---------------------------------------------------------------
    add_h1(doc, "九、公网部署与访问")
    add_body(doc, "项目支持两种部署方式：其一，GitHub Pages 托管 web 的静态大屏，前端自动回退到 dashboard.json，适合稳定展示；其二，FastAPI 同时托管前端与 /api/* 接口，适合 Web 全栈运行，可部署到 Render 等 Python Web 服务。当前静态公网地址已部署并验证。")
    add_table(
        doc,
        ["项目", "地址/说明"],
        [
            ["公网大屏", "https://qia-111.github.io/spark-book-analytics/"],
            ["GitHub 仓库", "https://github.com/qia-111/spark-book-analytics"],
            ["静态部署", "GitHub Pages，main 分支 /docs"],
            ["全栈后端", "FastAPI：backend/main.py，可用 uvicorn 启动"],
            ["接口前缀", "/api/dashboard、/api/books、/api/ai/insight"],
            ["访问方式", "HTTPS，无需登录"],
        ],
        [3.4, 10.6],
        caption="表 13　公网部署信息",
        font_size=9.5,
    )
    add_body(doc, "公网静态地址在 2026-12-21 完成部署并验证可以访问，页面加载了 100,000 条事件、1,000 本图书和 50 个品类的聚合结果。FastAPI 接口已在本地验证，前端在 API 模式下会显示 AI 解读区域，在静态模式下自动隐藏该区域。部署步骤、源码结构和复现命令已写入仓库 README。")

    # ---------------------------------------------------------------
    add_h1(doc, "十、总结与展望")
    add_body(doc, "本项目完成了从数据采集到 Web 全栈展示的完整链路：抓取 1,000 本真实图书，生成 100,000 条模拟行为事件；使用 PySpark 构建四层数据仓库，完成经营指标分析与 MLlib 用户分群；使用 FastAPI 提供数据、检索和 AI 解读接口；使用 Vue 3 + ECharts 搭建可视化大屏，并部署到 GitHub Pages，同时支持 API 优先和静态回退。")
    add_body(doc, "项目中遇到并解决了几个实际问题：PySpark 3.5.3 与 Java 25 不兼容，改用 JDK 17；Python 3.12 缺少 distutils，导致 MLlib 导入失败，通过 setuptools 兼容层解决；Windows 下缺少 Hadoop winutils，配置 HADOOP_HOME 后本地 Parquet 读写正常；前端最初依赖外部 CDN，后来改为本地 vendor 文件，保证公网页面稳定。")
    add_body(doc, "项目仍有明显局限：行为事件是模拟数据，不能直接指导真实经营；Spark 主要在单机 local[2] 和单机 standalone（1 个 Worker、2 个 core）上运行，没有多机物理集群，数据量只有 10 万条；公网 GitHub Pages 当前采用静态 JSON 回退，FastAPI 全栈后端需要部署到 Python Web 服务；LLM 接口在无 API Key 时使用规则版 Mock；评分与评论字段来自站点，评论数基本为 0，因此没有做文本情感分析；用户分群只使用了 KMeans，尚未尝试更复杂的模型。")
    add_body(doc, "后续可以扩展到：用 Kafka/Flink 替代离线模拟流，做实时销售监控；把 Parquet 存储迁移到 HDFS/Hive 或数据湖；接入真实订单和用户日志；配置 DeepSeek API Key 并使用真实 LLM；增加 ALS 协同过滤、文本评论情感分析和预测模型；将已实现的 FastAPI 后端部署到 Render 等云平台，形成完整的公网全栈应用。")

    # ---------------------------------------------------------------
    add_h1(doc, "参考文献")
    for ref in [
        "[1] Apache Spark 官方文档. Spark SQL, DataFrames and Datasets Guide. https://spark.apache.org/docs/3.5.3/",
        "[2] Apache Spark 官方文档. Machine Learning Library (MLlib) Guide. https://spark.apache.org/docs/3.5.3/ml-guide.html",
        "[3] ECharts 官方文档. https://echarts.apache.org/",
        "[4] Vue.js 官方文档. https://vuejs.org/",
        "[5] books.toscrape.com. A demo website for web scraping practice. https://books.toscrape.com/",
        "[6] 课程资料. Web全栈开发课程设计：Web 应用与大数据分析实践资料.",
    ]:
        add_body(doc, ref)

    add_h1(doc, "附录")
    add_sub(doc, "A. 项目目录")
    add_code(doc, [
        "book-analytics/",
        "├─ crawler/              图书爬虫",
        "├─ data_generator/       模拟用户与行为事件",
        "├─ data/raw/             原始 CSV",
        "├─ data/warehouse/       DWD/DWS/ADS（可重建）",
        "├─ spark/jobs/           5 个 PySpark 作业",
        "├─ web/                  Vue3 + ECharts 源码",
        "├─ docs/                 GitHub Pages 部署目录",
        "└─ report/               设计报告与架构图",
    ])
    add_sub(doc, "B. 一键运行")
    add_code(doc, [
        "python crawler/crawl_books.py",
        "python data_generator/generate_events.py",
        "powershell -ExecutionPolicy Bypass -File spark/run_pipeline.ps1",
        "cd web && python -m http.server 5500",
    ])
    add_sub(doc, "C. 公网访问")
    add_body(doc, "https://qia-111.github.io/spark-book-analytics/")

    doc.save(str(OUT))
    print(OUT)


if __name__ == "__main__":
    build()
