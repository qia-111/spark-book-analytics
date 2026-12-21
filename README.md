# Book Pulse · 基于 Spark 的图书销售与阅读行为分析平台

大数据课程设计（方案二）：从图书元数据抓取、模拟行为事件、Spark 数据仓库与 MLlib 用户分群，到可公网访问的可视化大屏。

- 项目主页（GitHub Pages）：**https://qia-111.github.io/spark-book-analytics/**
- 在线大屏：**https://qia-111.github.io/spark-book-analytics/**
- 源码仓库：**https://github.com/qia-111/spark-book-analytics**

## 项目做了什么

- 抓取 **books.toscrape.com** 的 **1,000 本图书、50 个品类**（真实元数据）。
- 生成 **2,000 个用户、100,000 条行为事件**（浏览、加购、购买、借阅），用于 Spark 分析；事件为课程设计模拟数据。
- 使用 **PySpark 3.5.3 + Spark SQL** 构建 `ODS → DWD → DWS → ADS` 分层。
- 使用 **Spark MLlib KMeans** 对用户 R / F / M 特征做 4 类分群，silhouette ≈ **0.5947**。
- 使用 **Vue 3 + ECharts** 构建静态数据大屏，部署到 **GitHub Pages**。

## 关键结果

| 指标 | 值 |
|---|---|
| 图书数 | 1,000 |
| 品类数 | 50 |
| 行为事件 | 100,000 |
| 购买用户 | 1,997 |
| 订单数 | 21,963 |
| 销量（本） | 43,827 |
| 成交金额 | £1,376,552.40 |
| 平均价格 | £35.07 |
| 平均评分 | 2.92（满分 5） |
| 用户分群 | 低价值 797 / 活跃 700 / 高价值 277 / 流失风险 195 |
| KMeans silhouette | 0.5947 |

## 目录

```text
book-analytics/
├─ crawler/                 图书爬虫（1000 本、50 品类）
├─ data_generator/          模拟用户与行为事件生成
├─ data/
│  ├─ raw/                  原始 CSV（books / users / events）
│  └─ warehouse/            Spark 生成的 DWD/DWS/ADS（可重建，不提交）
├─ spark/
│  ├─ jobs/                 5 个 PySpark 作业
│  ├─ utils/common.py       SparkSession 与路径
│  └─ run_pipeline.ps1      一键运行
├─ web/                     Vue3 + ECharts 源码
├─ docs/                    GitHub Pages 部署目录（由 web 复制）
├─ report/                  课程设计报告
└─ screenshots/             运行截图
```

## 如何复现

### 1. Python 数据采集与模拟

要求 Python 3.10+，安装依赖：

```bash
pip install -r requirements.txt
python crawler/crawl_books.py
python data_generator/generate_events.py
```

### 2. Spark 离线计算

要求 Java 17、Spark 3.5.3 / PySpark 3.5.3。Windows 需要配置 `HADOOP_HOME` 和 `winutils.exe`。

```bash
# 设置 JAVA_HOME / HADOOP_HOME / PYTHONPATH / PYSPARK_PYTHON
powershell -ExecutionPolicy Bypass -File spark/run_pipeline.ps1
```

或者逐个运行：

```bash
python spark/jobs/01_clean_books.py
python spark/jobs/02_clean_events.py
python spark/jobs/03_sales_analysis.py
python spark/jobs/04_rfm_clusters.py
python spark/jobs/05_export_dashboard_data.py
```

### 3. Spark Standalone 运行证据

除 local[2] 外，项目还在一台机器上启动 Spark standalone Master + 1 个 Worker（2 core、1 GB），验证独立 Executor 调度：

```powershell
# 具体命令见 spark/README-cluster.md
$env:SPARK_MASTER = "spark://127.0.0.1:7077"
$env:SPARK_UI = "1"
python spark/jobs/03_sales_analysis.py
```

- Master UI：http://127.0.0.1:8080
- Worker UI：http://127.0.0.1:8082
- Application UI：http://127.0.0.1:4050
- 结果：2 个 Executor、90 个 Task，应用 `app-20261221225931-0000` FINISHED，约 2.2 分钟。

截图位于 `web/screenshots/spark_master.png`、`spark_app.png`、`spark_executors.png`。

### 4. 本地预览大屏

```bash
cd web
python -m http.server 5500
# 打开 http://127.0.0.1:5500
```

### 5. 部署

`docs/` 是 GitHub Pages 的部署目录。把 `web/` 的更新同步到 `docs/`，提交并推送即可：

```bash
cp -r web/* docs/      # 或在 PowerShell 中 Copy-Item
git add docs && git commit -m "deploy dashboard"
git push
```

## 数据说明

- **图书元数据**：真实抓取自 books.toscrape.com（1000 本 / 50 品类）。
- **用户、行为事件**：由 `data_generator/generate_events.py` 按固定随机种子生成，属于模拟数据。
- 原始站点中有 `Default` / `Add a comment` 两个非标准分类，清洗时分别归并为“综合”“互动”。
- 金额单位为英镑（£）。
- 数据时间范围：2026-01-01 至 2026-12-15。

## 技术栈

- 数据采集：Python、requests、BeautifulSoup
- 计算：PySpark 3.5.3、Spark SQL、Spark MLlib
- 前端：Vue 3、ECharts 5.5
- 部署：GitHub Pages（静态站点）
- 报告：Word / PDF

## 课程设计报告

报告文件：

- `report/课程设计报告-基于Spark的图书数据分析平台.docx`
- `report/课程设计报告-基于Spark的图书数据分析平台.pdf`
