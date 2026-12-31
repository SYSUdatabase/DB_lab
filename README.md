# TokenHub 数据库数据调用与补货应用（v3.0）

**陈诗翰、肖懿、阮依成**　｜　[个人贡献与分工](docs/team_division.md) · [技术决策与 AI 使用报告](docs/ai使用文档.md)

我们从同一笔订单追踪三个问题。顾客在哪一天成交，套餐次日可能卖出几份，上游账号实际需要补多少 Token？陈诗翰负责查询对账和销量数据，肖懿负责预测、回测与结果写回，阮依成负责边界复核和补货入库。可从[套餐 102 的交接示例](docs/team_division.md#第四阶段的交接)查看预测、收货和库存记录怎样对应。

## 第 14–17 周交付

[阶段报告](report/stage4_report.md) · [SQL 源码索引](sql/README.md#第-1417-周数据分析与补货) · [结果索引](result/README.md) · [AI 使用详细日志](docs/ai_usage_log.md)

| 周次 | 提交内容 | 入口 |
|---|---|---|
| 14 | 14 道业务问题、两版提示、两轮原始 SQL 和结果分析 | [逐题核对与提示迭代](docs/week14/query_review.md) · [模式上下文](docs/week14/schema_context.md) · [问题](docs/week14/questions.json) · [初版](docs/week14/prompt_v1.md) · [优化版](docs/week14/prompt_codex_v2.md) · [首轮](result/week14/WebW14Codex01/round1/) · [次轮](result/week14/WebW14Codex01/round2/) · [分析](report/stage4_report.md#二第-14-周--自然语言转-sql) |
| 15 | 4 个套餐、90 天销量，按日期切分，缺失销售日补零 | [数据生成](tools/week15_seed.py) · [提取 SQL](sql/week15/feature_dataset.sql) · [训练集](result/week15/WebW1509102829/train.csv) · [测试集](result/week15/WebW1509102829/test.csv) · [数据说明](report/stage4_report.md#三第-15-周--套餐日销量数据集) |
| 16 | 每个套餐单独训练线性回归，次日预测、建议和回测写回 SQL Server | [预测脚本](tools/train_predict.py) · [运行记录](result/week16/WebW15Lab16/checks.txt) · [预测报告](report/stage4_report.md#四第-16-周--线性回归与补货建议) |
| 17 | 选最新有效预测，生成补货单、入库并记录反馈 | [补货事务](sql/week17/restock_transaction.sql) · [验收结果](result/week17/WebW15V3D1218/checks.txt) |

## 复现自然语言转 SQL

1. 按第 14 周说明新建 WebW14 库，安装只读视图、普通样例和支付时间边界样例，再核对权限与参考结果。 [建库与权限检查](sql/week14/README.md)
2. 回放提交的结果时，复制原两轮 SQL 和对应审批摘要到新批次，分别运行评估器。结果写入新批次的 `evaluation.json`。 [两轮回放命令](sql/week14/README.md#回放已提交的两轮-sql)
3. 重新生成时，先用初版模板和同一套模式生成首轮，核对并登记审批，再运行对账。根据首轮结果检查日期口径、汇总粒度与并列规则，使用优化版生成第二轮，在同一数据库快照复核。 [生成、人工核对与比较](sql/week14/README.md#生成人工核对与比较)

## 复现销量预测与补货

```mermaid
%%{init: {"flowchart": {"curve": "linear", "htmlLabels": false, "nodeSpacing": 20, "rankSpacing": 36, "wrappingWidth": 230}}}%%
flowchart TB
    seed["生成历史样本<br/>week15_seed.py"]
    sales["提取套餐日销量<br/>无成交补零<br/>feature_dataset.sql"]
    train["按套餐训练与回测<br/>train_predict.py"]
    files["导出三份 CSV<br/>week15_export.py"]
    forecast["预测次日销量<br/>换算建议补货量"]
    storage["写回预测结果<br/>运行记录与回测"]
    restock["按有效预测开单<br/>第 17 周补货流程"]
    receipt["入库并记录反馈<br/>第 12 周入库事务"]

    seed --> sales --> train --> forecast --> storage --> restock --> receipt
    sales --> files

    classDef main fill:#eaf2ff,stroke:#466a94,color:#142d49,stroke-width:1.5px,font-size:22px
    classDef export fill:#f0f8f4,stroke:#467b69,color:#163c30,stroke-width:1.5px,font-size:22px
    class seed,sales,train,forecast,storage,restock,receipt main
    class files export
    linkStyle default stroke:#587c9f,stroke-width:2.4px
```

1. 在仓库根目录使用 PowerShell，安装 `requirements.txt` 中的 Python 依赖。按第 15 周命令新建 WebW15 批次，安装历史表、用种子 15 生成样本，并导出三份 CSV 和校验清单。 [第 15 周完整命令](sql/week15/README.md)
2. 在同一个批次安装第 16 周 SQL，执行 `python -m tools.train_predict --server $ServerInstance --suffix $Suffix`，再运行 `sql/week16/verify.sql` 查看预测日期、批次、逐日回测和建议。程序直接查询 SQL Server，CSV 用于交付和对账。 [第 16 周完整命令](sql/week16/README.md)
3. 安装第 17 周 SQL 并运行 `sql/week17/verify.sql`。核验脚本回放 2026-12-09 的建议，检查补货单、实际量、流水、库存变化和回滚后的失败反馈。 [第 17 周完整命令](sql/week17/README.md)

复现完成后按批次清理。 [按 RunId 清理](#每次复现后的清理按-runid)

## 空库复现要求

使用 Windows、Python 3.11+、SQL Server Express、ODBC Driver 18、PowerShell 和 `sqlcmd`。建库账号须具备创建、备份和还原隔离实验库的权限。安装基础业务库时使用 `--with-week10 --with-week11 --with-week12`。各周命令见上面的 SQL 复现入口。

跨周回归使用单独的 WebW13 实验库。 [回归测试入口](tests/README.md) · [Web 应用手册](docs/webapp.md)

## 历史交付

[第 10–13 周报告、分工与验收结果](archive/stage3/README.md) · [第 1–9 周归档](archive/README.md)

## 每次复现后的清理（按 RunId）

按第1至第4步依次操作。第3步的路径A与路径B二选一，完成所选路径后进入第4步。需要清理中断批次或同时撤销受限运行账户时，先阅读后面的特殊情况，再执行第3步。

**一次从空库复现会创建三个数据库。** 两次复现使用两个RunId，会产生两组、共六个数据库；清理时每个RunId分别执行一遍本流程。

每次执行 tools/app_prepare.py --suffix Web... 时使用一个从未使用过的后缀；这个后缀就是本次复现的 **RunId**。例如 WebNewRun01。不要复用旧后缀。

该流程会为一个 RunId 创建：

- SQL Server 数据库：TokenHubDB_v01_<RunId>、TokenHubDB_v10_<RunId>、TokenHubDB_v11_<RunId>。
- SQL 备份：v0.1→v1.0、v1.0→v1.1 两份 `.bak`，统一放在 `result/sql_backups/<RunId>/`。构建脚本查询当前 SQL Server 服务账户，并用 `icacls` 只向该账户授予此批次目录的 Modify 权限；当前项目用户保留目录管理权限。确切备份路径在执行 BACKUP 前写入 `result/week6/v11/<RunId>/copy_*.backup_path.txt`，即使备份或还原中断也能定位部分文件。
- 本次证据目录：result/source_<RunId>/、result/week6/v11/<RunId>/、result/webapp/<RunId>/。
- 可再生成的 Python/Ruff 测试缓存。

| 生成物 | 完整批次清理的处理 |
|---|---|
| v0.1、v1.0、v1.1三个数据库及其MDF/LDF | 按精确库名删除，文件由SQL Server释放 |
| Web账户、会话、订单、余额、调用、补货、退款及近14天样例 | 在该批次数据库内，随库删除 |
| app.Dashboard等程序对象与数据库角色 | 随该批次v1.1库删除 |
| 两份备份及`result/sql_backups/<RunId>/` | 按记录路径删除，并核对目录已删除 |
| `result/source_<RunId>/`、`result/week6/v11/<RunId>/`、`result/webapp/<RunId>/` | 完整清理删除；带KeepEvidence时保留 |
| `__pycache__`、Ruff等缓存 | 脚本扫描并清理仓库内共享缓存 |
| instance中的运行配置及共享日志 | 按下面的运行账户或共享日志步骤清理 |
| .venv、源码、.git、archive与其它RunId的证据 | 作为环境与项目材料保留 |

### 1. 停止本次Web服务

先保存需要保留的截图、对象编号与日志。在终端A按Ctrl+C，等待前台Web进程退出。若本次通过普通账户计划任务启动，在有权限管理任务的PowerShell中执行下列任务命令，任务名应与配置时的账户一致。

```powershell
$RuntimeAccountName = 'TokenHubWeb'
$RuntimeTaskName = "TokenHub-$RuntimeAccountName"
Disable-ScheduledTask -TaskName $RuntimeTaskName | Out-Null
Stop-ScheduledTask -TaskName $RuntimeTaskName
```

停止后在终端B检查本次端口。下例为5050，自定义端口时同步修改。

```powershell
$WebPort = 5050
$listeners = Get-NetTCPConnection -LocalPort $WebPort -State Listen -ErrorAction SilentlyContinue
if ($listeners) {
    $listeners | Select-Object LocalPort, OwningProcess
    throw '端口仍有监听，请先核对并停止本次Web服务'
}
'本次Web端口已释放'
```

预期输出为`本次Web端口已释放`，随后进入第2步。

### 2. 指定要清理的RunId和服务器

在同一清理终端执行后续步骤。输入创建时记录的RunId，服务器填写准备时传给`app_prepare.py --server`的值。

```powershell
Set-Location 'D:\Desktop\DB\DB_lab'
$Suffix = Read-Host '输入要清理的RunId，例如WebR1113220000'
$ServerInstance = 'localhost\SQLEXPRESS'
if ($Suffix -notmatch '^Web[A-Za-z0-9]{3,12}$') { throw 'RunId格式无效' }
"本次清理RunId=$Suffix；服务器=$ServerInstance"
@("TokenHubDB_v01_$Suffix", "TokenHubDB_v10_$Suffix", "TokenHubDB_v11_$Suffix")
```

核对输出的三个库名属于本次复现。每次填写一个RunId。

### 3. 选择清理路径，先预览再删除

**路径A与路径B二选一。** 路径A完整删除本批次及证据；路径B删除数据库与备份，同时保留日志、清单和验收证据。

#### 路径A　完整删除本批次（包含证据目录）

先执行预览，核对三个数据库、备份路径与三个证据目录均对应第2步的RunId。

```powershell
$KeepEvidence = $false
powershell.exe -NoProfile -ExecutionPolicy Bypass -File tools/cleanup_reproduction.ps1 `
  -Suffix $Suffix -Server $ServerInstance -WhatIf
if ($LASTEXITCODE -ne 0) { throw '清理预览失败，请检查错误输出' }
```

核对预览后执行删除。在确认提示中输入`Y`确认当前项，或输入`A`确认本次全部操作。

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File tools/cleanup_reproduction.ps1 `
  -Suffix $Suffix -Server $ServerInstance -Confirm
if ($LASTEXITCODE -ne 0) { throw '清理未完成，请检查错误输出' }
```

预期末尾输出`Cleanup verification PASS for <RunId>.`，随后直接进入第4步。

#### 路径B　删除数据库和备份，保留证据目录

先执行预览。此路径在预览和删除时均使用`-KeepEvidence`。

```powershell
$KeepEvidence = $true
powershell.exe -NoProfile -ExecutionPolicy Bypass -File tools/cleanup_reproduction.ps1 `
  -Suffix $Suffix -Server $ServerInstance -KeepEvidence -WhatIf
if ($LASTEXITCODE -ne 0) { throw '清理预览失败，请检查错误输出' }
```

核对预览中的数据库与备份路径均对应第2步的RunId，再执行删除。在确认提示中输入`Y`确认当前项，或输入`A`确认本次全部操作。

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File tools/cleanup_reproduction.ps1 `
  -Suffix $Suffix -Server $ServerInstance -KeepEvidence -Confirm
if ($LASTEXITCODE -ne 0) { throw '清理未完成，请检查错误输出' }
```

预期末尾输出`Cleanup verification PASS for <RunId>.`，随后进入第4步。三个证据目录继续保存在原位置。

### 4. 核验清理结果

在完成第3步的同一终端执行下面的只读核验。`$KeepEvidence`沿用所选路径的值。路径A核对三个数据库和四个批次目录均已删除；路径B核对三个数据库与备份目录已删除。

```powershell
$remainingDatabaseCount = sqlcmd -S $ServerInstance -d master -E -C -b -h -1 -W -Q "SET NOCOUNT ON; SELECT COUNT(*) FROM sys.databases WHERE name IN(N'TokenHubDB_v01_$Suffix',N'TokenHubDB_v10_$Suffix',N'TokenHubDB_v11_$Suffix');"
if ($LASTEXITCODE -ne 0) { throw '数据库核验连接失败' }
if ([int]("$remainingDatabaseCount".Trim()) -ne 0) { throw '本批次仍有数据库' }
$runPaths = @("result/sql_backups/$Suffix")
if (-not $KeepEvidence) {
    $runPaths += @("result/source_$Suffix", "result/week6/v11/$Suffix", "result/webapp/$Suffix")
}
$remainingPaths = @($runPaths | Where-Object { Test-Path -LiteralPath $_ })
if ($remainingPaths.Count) { throw "本批次仍有待清理目录：$($remainingPaths -join ', ')" }
"清理核验通过；RunId=$Suffix；保留证据=$KeepEvidence"
```

预期输出为`清理核验通过`及本次RunId。需要清理另一批次时，从第2步重新填写那个RunId，并完成第3、4步。再次创建时生成新的RunId。

### 清理范围与特殊情况

大屏过程、近14天样例顾客/商品/订单、余额、Token批次和退款账本随该批次v1.1数据库一同清除。样例脚本不创建额外数据库或Windows账户。若还要撤销该批次专用运行账户，应在执行清理前选择后面的`-RemoveRuntime`组合命令，一次清理完成。

`-Server` 必须与准备时传给 `app_prepare.py --server` 的值一致；默认是 `localhost\SQLEXPRESS`。清理脚本核对成功运行留下的 `result/webapp/<RunId>/manifest.json`，只处理由后缀精确组成的三个数据库名，不使用 `LIKE` 或数据库通配符。新批次只检查 `result/sql_backups/<RunId>/`，不访问 SQL Server 的 `Program Files` 默认备份目录；删除数据库时 SQL Server 会一并释放对应 MDF/LDF，不要手动删除数据库文件。

对应的Git已跟踪结果文件会在工作区显示删除，应在提交前核对。批次目录外另存的截图和报告按保存位置管理。

#### 复现中断，尚未生成manifest.json

确认该后缀是本次新建且三个目标数据库属于本次复现后，在第3步所选路径的预览和删除命令中同时加入`-AllowIncomplete`。下面以保留证据为例，完成第1、2步后用本组命令执行第3步。

```powershell
$KeepEvidence = $true
powershell.exe -NoProfile -ExecutionPolicy Bypass -File tools/cleanup_reproduction.ps1 `
  -Suffix $Suffix -Server $ServerInstance -KeepEvidence -AllowIncomplete -WhatIf
if ($LASTEXITCODE -ne 0) { throw '中断批次清理预览失败' }
```

核对预览后执行删除，成功后进入第4步。

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File tools/cleanup_reproduction.ps1 `
  -Suffix $Suffix -Server $ServerInstance -KeepEvidence -AllowIncomplete -Confirm
if ($LASTEXITCODE -ne 0) { throw '中断批次清理未完成' }
```

#### 同时删除受限Web运行账户

只有执行过 tools/setup_web_runtime.ps1 并且要一并撤销该次专用运行环境时才使用。先在同一终端设置`$RuntimeAccountName`为配置时的账户名，与停止任务时保持一致。必须提供当时的准确 -RuntimeAccountName；默认账户名是 TokenHubWeb。该选项会停止并删除指向本仓库 tools/run_web.ps1 的计划任务、删除对应 SQL 登录、带有 TokenHub 专用描述的本地账户及其未加载的用户配置目录，并删除 instance/runtime.json、运行日志等指定文件。它不会读取运行配置中的密钥。请确认该账户/任务没有被其它项目或复现共用，并在管理员 PowerShell 中执行：

本组命令替代第3步的普通清理命令，完成后进入第4步。下面保留批次证据；完整删除证据时，将`$KeepEvidence`设为`$false`，并从预览和删除两条命令中同时去掉`-KeepEvidence`。中断批次还需在两条命令中同时加入`-AllowIncomplete`。

```powershell
$RuntimeAccountName = 'TokenHubWeb'
$KeepEvidence = $true
powershell.exe -NoProfile -ExecutionPolicy Bypass -File tools/cleanup_reproduction.ps1 `
  -Suffix $Suffix -Server $ServerInstance -KeepEvidence -RemoveRuntime -RuntimeAccountName $RuntimeAccountName -WhatIf
if ($LASTEXITCODE -ne 0) { throw '运行账户清理预览失败' }
```

核对预览后执行删除。账户配置目录已加载时，先注销该账户或重启电脑，再重试。

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File tools/cleanup_reproduction.ps1 `
  -Suffix $Suffix -Server $ServerInstance -KeepEvidence -RemoveRuntime -RuntimeAccountName $RuntimeAccountName -Confirm
if ($LASTEXITCODE -ne 0) { throw '运行账户清理未完成' }
```

如果没有配置受限运行账户，不要加 `-RemoveRuntime`；开发预览的环境变量随终端关闭，不需要额外清理。**旧批次兼容**：在此备份目录改造前创建的批次（包括早期 `WebNewRun01`）把 `.bak` 放在 SQL Server 的默认 `Program Files` 目录。若当前账户无权访问，脚本会在任何删除动作前中止；只需对这种旧批次在具有对应 NTFS 权限的提升 PowerShell 中执行同一条清理命令。新批次的备份隔离在仓库内，不需要管理员权限清理。

清理结束核对脚本末尾的验证结果。中途失败示例带有`-KeepEvidence`，需要连同该批次证据一并删除时，将`$KeepEvidence`设为`$false`并从两条命令中同时去掉该参数。

### 可选　清理共享日志和当前终端变量

前台预览也会产生共享运行日志。服务停止后，如本机运行记录无需保留，可单独清除以下文件；这些日志可能包含多个批次。

```powershell
$sharedLogs = @('instance/webapp.log', 'instance/webapp.log.1', 'instance/webapp.log.2', 'instance/webapp.log.3')
foreach ($logPath in $sharedLogs) {
    if (Test-Path -LiteralPath $logPath -PathType Leaf) {
        Remove-Item -LiteralPath $logPath -Force
    }
}
```

前台预览终端可清除本次环境变量。

```powershell
Remove-Item Env:DB_LAB_DEMO_PASSWORD, Env:DB_LAB_SECRET, Env:DB_LAB_PREVIEW, Env:DB_LAB_APP_DATABASE, Env:DB_LAB_SERVER, Env:DB_LAB_PORT -ErrorAction SilentlyContinue
```

清理程序位置：`tools/cleanup_reproduction.ps1`。它会在末尾核对三个数据库、备份文件、`result/sql_backups/<RunId>/` 和证据目录是否按选项清除。`.venv/`、`.git/`、SQL 源文件、`archive/`、其它 RunId 的数据库/结果、历史验收证据均保留；Python 临时 SQL 文件夹由 `TemporaryDirectory` 自动清理。

清理脚本只处理命令中指定的 -Suffix 对应的三个数据库、该批次备份和三个证据子目录，不使用 LIKE 或通配符，也不会触及其它 RunId。旧项目测试数据库已按名单清理；archive/、本阶段结果、.venv/ 和 .git/ 均保留；未使用`-RemoveRuntime`时保留instance/。result/webapp/、result/week6/ 等父目录保留，只清理指定 RunId 子目录。SQL 备份只处理该批次记录的精确路径，不扫描或删除其它批次备份。
