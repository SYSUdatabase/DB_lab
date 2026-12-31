# 第 14 周自然语言转 SQL

[逐题核对与提示迭代](../../docs/week14/query_review.md)列出两轮原始 SQL、人工改写情况、行数与业务条件。回放时使用同一批次比较两轮，保留现有审批哈希。

在仓库根目录运行。确认满足[空库复现要求](../../README.md#空库复现要求)，使用下列命令创建以 WebW14 开头的独立批次，再安装并核验只读投影和本周查询样例。

```powershell
$ServerInstance = 'localhost\SQLEXPRESS'
$Suffix = 'WebW14' + (Get-Date -Format 'ddHHmmss')
$env:DB_LAB_DEMO_PASSWORD = Read-Host '设置本轮实验密码'
.\.venv\Scripts\python.exe tools/app_prepare.py --server $ServerInstance --suffix $Suffix --with-week10 --with-week11 --with-week12
if ($LASTEXITCODE -ne 0) { throw '第 14 周数据库准备失败' }
$DatabaseName = "TokenHubDB_v11_$Suffix"
foreach ($name in 'install','prepare_fixture','prepare_temporal_fixture','verify_permissions','verify_reference') {
    sqlcmd -S $ServerInstance -E -C -b -f 65001 -d $DatabaseName -i "sql/week14/$name.sql"
    if ($LASTEXITCODE -ne 0) { throw "第 14 周 $name 失败" }
}
```

| 脚本 | 内容 |
|---|---|
| [install.sql](install.sql) | 从现行业务表投影 7 个查询视图，`week14_reader` 仅授予这些视图的 SELECT。 |
| [prepare_fixture.sql](prepare_fixture.sql) | 在隔离库加入两个 Other 套餐、窗口起止边界的两张待支付单、四种库存边界，以及两种退款状态。退款通过已有交易过程写入。 |
| [prepare_temporal_fixture.sql](prepare_temporal_fixture.sql) | 增加同一套餐的两笔同秒支付，第一笔在窗口下界前一秒创建。两笔均在支付窗口下界入账，用于核验 Q06 的支付日口径与 Q14 的订单编号并列规则。 |
| [verify_permissions.sql](verify_permissions.sql) | 实测 7 个投影视图可读，逐表、逐视图检查四项访问权限，核对数据库级建表、建视图和执行权限，断言底表直读、视图写入返回 229。 |
| [verify_reference.sql](verify_reference.sql) | 查看当前实例版本、投影字段、相关外键与检查约束；对账第 10 周销售统计，然后以受限身份执行[参考查询](reference_queries.sql)。 |

用[问题清单](../../docs/week14/questions.json)和[模式上下文](../../docs/week14/schema_context.md)生成两轮候选查询。两轮共用同一隔离库和参考 SQL。运行样例准备后停止业务写入，保持比较的数据口径。Q08 时间固定用于判断创建、到期边界，额度采用批次库存快照。Q10 窗口上界延至 2100-01-01，覆盖使用本轮数据库系统时间记账的合成退款。

## 生成、人工核对与比较

正式实验由 Codex 直接生成。按[执行计划](../../plan/week14-15-data-analysis-plan.md)使用同一组问题、模式和初版模板保存首轮原始输出。生成记录和每题的 `raw.sql` 存入新的 `result/week14/<RunId>/round1/Q01/` 至 `Q14/`。Ollama 预实验与静态检查见[阶段记录](../../report/stage4_report.md#二第-14-周--自然语言转-sql)。

在 Codex 会话中运行时，先执行 `.\.venv\Scripts\python.exe -m tools.week14_generate --run-id $Suffix --round 1 --prepare-codex`。在独立生成上下文中，逐题使用 `input.txt` 得到 `response.json`，再运行 `.\.venv\Scripts\python.exe -m tools.week14_generate --run-id $Suffix --round 1 --import-codex` 提取原始 SQL。若使用已登录的 Codex CLI 批量调用，使用 `--codex-model` 和账号支持的模型名称完成准备、生成和提取。第二轮沿用同一种调用方式，并在首轮评估完成后提供 `docs/week14/prompt_codex_v2.md`。

补齐缺失或格式无效的 `response.json` 后，可用同一个 RunId 重跑导入。已有 SQL 和说明一致时会复用；发现内容冲突时停止，并保留原归档。

候选写入后，沿用现有评估器生成核对清单。以下命令中的 RunId 指向新一轮产物所在目录。

```powershell
.\.venv\Scripts\python.exe -m tools.week14_evaluate --run-id $Suffix --reference-only
.\.venv\Scripts\python.exe -m tools.week14_evaluate --run-id $Suffix --prepare-review 1
```

在 `result/week14/<RunId>/round1/review.json` 逐项填写审核人 `reviewer`、决定 `decision`（`approved` 或 `rejected`）和依据 `issue`。对只读但存在口径错误、需要运行留证的查询，批准执行时将 `semantic_error` 设为 `true`。保留原始 SQL 和 SHA-256。人工改写另存为同题的 `edited.sql`，用 `Q01.edited` 等键登记对应核对及 SHA-256。

任何已提供的原始 SQL 或改写稿仍待审核时，评估器不会封存 `evaluation.json`。填写审核人后仍需明确批准或拒绝。

```powershell
.\.venv\Scripts\python.exe -m tools.week14_evaluate --run-id $Suffix --round 1
```

用首轮检查结果修订 Codex 提示。保持同一模型、问题、模式、数据库快照和对账标准，保存第二轮原始输出到 `round2/`。完成第二轮人工审批后运行评估。

```powershell
.\.venv\Scripts\python.exe -m tools.week14_evaluate --run-id $Suffix --prepare-review 2
.\.venv\Scripts\python.exe -m tools.week14_evaluate --run-id $Suffix --round 2
```

两轮共用另一独立冻结库时，评估命令都加 `--database-run-id` 和该库 RunId。评估器核对身份、审批摘要、数据签名及参考 SQL。执行结果见各轮 `evaluation.json`，使用[批次清理](../../README.md#每次复现后的清理按-runid)移除本轮实验库并保留结果。

## 回放已提交的两轮 SQL

在完成本页建库与夹具步骤的新批次运行。沿用 `$ServerInstance` 和 `$Suffix`，目标目录须为新批次目录。

```powershell
foreach ($round in 1, 2) {
    $source = "result/week14/WebW14Codex01/round$round"
    $target = "result/week14/$Suffix/round$round"
    New-Item -ItemType Directory -Path $target -ErrorAction Stop | Out-Null
    Copy-Item -LiteralPath "$source/review.json" -Destination $target
    foreach ($question in Get-ChildItem -LiteralPath $source -Directory -Filter 'Q??') {
        $folder = Join-Path $target $question.Name
        New-Item -ItemType Directory -Path $folder | Out-Null
        Copy-Item -LiteralPath (Join-Path $question.FullName 'raw.sql') -Destination $folder
    }
    .\.venv\Scripts\python.exe -m tools.week14_evaluate --server $ServerInstance --run-id $Suffix --round $round
    if ($LASTEXITCODE) { throw "第 14 周第 $round 轮回放失败" }
    $report = Get-Content -LiteralPath "$target/evaluation.json" -Raw | ConvertFrom-Json
    if ($report.correct -ne 14 -or $report.regressions.Count -ne 0) { throw '回放结果与提交统计不符' }
}
```

## 支付时间边界回归

在装好两份样例的独立库运行下列测试。测试以 `week14_reader` 对照正式两轮 Q06、Q14，并断言按创建日筛选或分组、同秒取较小订单号的 SQL 会返回错误结果。

```powershell
$env:DB_LAB_TEST_SERVER = $ServerInstance
$env:DB_LAB_WEEK14_DATABASE = $DatabaseName
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_week14.py -v
```
