# 第 15 周套餐日销量数据集

在仓库根目录执行。以下命令按本周专用 `WebW15` 后缀从空库创建第 10–13 周基线，再安装第 15 周对象。运行环境和 SQL Server 建库权限见[空库复现要求](../../README.md#空库复现要求)。

```powershell
if (-not (Test-Path .venv/Scripts/python.exe)) { python -m venv .venv }
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) { throw '依赖安装失败' }

$ServerInstance = 'localhost\SQLEXPRESS'
$Suffix = 'WebW15' + (Get-Date -Format 'ddHHmmss')
$env:DB_LAB_DEMO_PASSWORD = Read-Host '设置本轮实验密码（12–72 UTF-8 字节）'
.\.venv\Scripts\python.exe tools/app_prepare.py --server $ServerInstance --suffix $Suffix --with-week10 --with-week11 --with-week12
if ($LASTEXITCODE -ne 0) { throw '第 15 周基线建库失败' }

$db = "TokenHubDB_v11_$Suffix"
sqlcmd -S $ServerInstance -E -C -b -f 65001 -d $db -v "DatabaseName=$db" -i sql/week15/install.sql
if ($LASTEXITCODE -ne 0) { throw '第 15 周初始化失败' }
.\.venv\Scripts\python.exe -m tools.week15_seed --server $ServerInstance --suffix $Suffix --seed 15
if ($LASTEXITCODE -ne 0) { throw '历史样本生成或源签名检查失败' }
.\.venv\Scripts\python.exe -m tools.week15_export --server $ServerInstance --suffix $Suffix
if ($LASTEXITCODE -ne 0) { throw '日销量提取或源数据对账失败' }
$env:DB_LAB_WEEK15_SUFFIX = $Suffix
$env:DB_LAB_TEST_SERVER = $ServerInstance
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_week15.py -v
if ($LASTEXITCODE -ne 0) { throw '第 15 周专项检查失败' }
```

专项中的基准行和销量断言使用种子 15。切换种子时使用新批次。相同种子重复运行生成器会重新计算并核对数据库中所有源行的 SHA-256。直接运行导出脚本会生成完整集、训练集、测试集、清单和对账结果。已有同名产物内容不同时，使用新 RunId。

ZIP 解压目录没有 `.git` 时，导出脚本仍计算文件签名，`git_base_commit` 和 `git_commit` 均为 null。未安装 Git 时只跳过检查提交状态的专项测试。

在 Git 仓库中，新清单的 `git_base_commit` 记录导出时的 HEAD。仅当五个直接来源文件均与该提交一致时，`git_commit` 才记录可复现提交。`source_sha256` 记录实际读取的生成脚本、导出脚本、安装 SQL、提取 SQL 和日历文件的字节签名。

SQL 从 `w15.Calendar` 与 `w15.Products` 生成日历网格，单独聚合按支付日计算的订单销量、按供应商计算的期初额度，再连接网格。数据库使用现有 SQL Server 日期约定，以 Asia/Shanghai 的 `DATETIME2` 本地时间记录样本。

复验时另建一个库，逐项比较 `manifest.json` 的 `csv_sha256`。需要清理时先用 `-WhatIf` 核对库与备份，再用同一 RunId 执行清理并保留证据。 [批次清理](../../README.md#每次复现后的清理按-runid)

```powershell
.\tools\cleanup_reproduction.ps1 -Server $ServerInstance -Suffix $Suffix -KeepEvidence -WhatIf
```

交付字段、统计口径及核验结果见[第 15 周报告](../../report/stage4_report.md#三第-15-周--套餐日销量数据集)。
