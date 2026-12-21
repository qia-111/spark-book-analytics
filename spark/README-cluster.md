# Spark Standalone 运行说明

本项目除了 `local[2]` 调试模式外，还在本机验证了 Spark standalone 调度。验证环境为 Windows 11 + JDK 17 + PySpark 3.5.3，1 个 Master + 1 个 Worker，Worker 提供 2 个 core、1 GB 内存。

## 启动 Master

```powershell
$jdk = "D:\jdk17\jdk-17.0.13+11"
$jars = "path\to\pyspark-libs\pyspark\jars\*"
$env:JAVA_HOME = $jdk
$env:SPARK_SCALA_VERSION = "2.12"
& "$jdk\bin\java.exe" -cp $jars org.apache.spark.deploy.master.Master `
  --host 127.0.0.1 --port 7077 --webui-port 8080
```

## 启动 Worker

```powershell
$sparkHome = "path\to\pyspark-libs\pyspark"
$env:SPARK_HOME = $sparkHome
$env:SPARK_SCALA_VERSION = "2.12"
& "$jdk\bin\java.exe" -cp $jars org.apache.spark.deploy.worker.Worker `
  spark://127.0.0.1:7077 --cores 2 --memory 1g --webui-port 8082
```

> PySpark 的 pip 发行包没有完整的 `sbin` 目录，直接使用 `spark-class` 会提示找不到 build directories。启动 Worker 时必须把 `SPARK_HOME` 指向包含 `jars` 的 `pyspark` 目录，并设置 `SPARK_SCALA_VERSION=2.12`。

## 提交作业

```powershell
$env:SPARK_MASTER = "spark://127.0.0.1:7077"
$env:SPARK_UI = "1"
python spark/jobs/03_sales_analysis.py
```

作业运行期间可以打开：

- Master UI：<http://127.0.0.1:8080>
- Worker UI：<http://127.0.0.1:8082>
- Application UI：<http://127.0.0.1:4050>（由 `SPARK_UI_PORT` 指定）

## 验证结果

- Master UI：Alive Workers=1，Cores=2，Applications=1 Running → 最终 1 Completed
- Application UI：2 个 Active Executor，90 个 Task 完成
- 应用：`app-20261221225931-0000`，状态 FINISHED，约 2.2 分钟
- 作业仍输出与 local 模式一致的指标：图书 1,000、事件 100,000、成交额 £1,376,552.40

截图见 `web/screenshots/spark_master.png`、`spark_app.png`、`spark_executors.png`。
