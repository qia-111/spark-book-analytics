$ErrorActionPreference = 'Stop'
$jdk = 'D:\jdk17\jdk-17.0.13+11'
$py = 'C:\Users\32606\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe'
$env:JAVA_HOME = $jdk
$env:HADOOP_HOME = 'C:\hadoop'
$env:PATH = "$jdk\bin;C:\hadoop\bin;$env:PATH"
$env:PYTHONPATH = 'C:\Users\32606\Documents\deepseek-harness\default-workspace\docx-work\pyspark-libs;C:\Users\32606\Documents\deepseek-harness\default-workspace\docx-work\crawler-libs;C:\Users\32606\Documents\deepseek-harness\default-workspace\docx-work\fastapi-libs'
$env:PYSPARK_PYTHON = $py
$env:PYTHONIOENCODING = 'utf-8'
$base = 'C:\Users\32606\Documents\deepseek-harness\default-workspace\book-analytics\spark\jobs'
foreach ($job in @('01_clean_books.py','02_clean_events.py','03_sales_analysis.py','04_rfm_clusters.py','05_export_dashboard_data.py')) {
  Write-Host "=== $job ==="
  & $py "$base\$job"
  if ($LASTEXITCODE -ne 0) { Write-Host "exit=$LASTEXITCODE (spark may still succeed; check output)" }
}
