# 第 14 周自然语言转 SQL

在仓库根目录运行。先按[第三阶段从空库复现](../../README.md#第三阶段从空库复现)创建以 WebW14 开头的独立批次并核验原业务基线，再安装只读投影和本周查询样例。

```powershell
$ServerInstance = 'localhost\SQLEXPRESS'
$Suffix = 'WebW14' + (Get-Date -Format 'ddHHmmss')
$env:DB_LAB_DEMO_PASSWORD = Read-Host '设置本轮实验密码'
.\.venv\Scripts\python.exe tools/app_prepare.py --server $ServerInstance --suffix $Suffix --with-week10 --with-week11 --with-week12
if ($LASTEXITCODE -ne 0) { throw '第 14 周数据库准备失败' }
$DatabaseName = "TokenHubDB_v11_$Suffix"
foreach ($name in 'install','prepare_fixture','verify_permissions','verify_reference') {
    sqlcmd -S $ServerInstance -E -C -b -f 65001 -d $DatabaseName -i "sql/week14/$name.sql"
    if ($LASTEXITCODE -ne 0) { throw "第 14 周 $name 失败" }
}
```

| 脚本 | 内容 |
|---|---|
| [install.sql](install.sql) | 从现行业务表投影 7 个查询视图，`week14_reader` 仅授予这些视图的 SELECT。 |
| [prepare_fixture.sql](prepare_fixture.sql) | 在隔离库加入两个 Other 套餐、窗口起止边界的两张待支付单、四种库存边界，以及两种退款状态。退款通过已有交易过程写入。 |
| [verify_permissions.sql](verify_permissions.sql) | 实测 7 个投影视图可读，逐表、逐视图检查四项访问权限，核对数据库级建表、建视图和执行权限，断言底表直读、视图写入返回 229。 |
| [verify_reference.sql](verify_reference.sql) | 查看当前实例版本、投影字段、相关外键与检查约束；对账第 10 周销售统计，然后以受限身份执行[参考查询](reference_queries.sql)。 |

用[问题清单](../../docs/week14/questions.json)和[模式上下文](../../docs/week14/schema_context.md)生成两轮候选查询。两轮共用同一隔离库和参考 SQL。运行样例准备后停止业务写入，保持比较的数据口径。Q08 时间固定用于判断创建、到期边界，额度采用批次库存快照。Q10 窗口上界延至 2100-01-01，覆盖使用本轮数据库系统时间记账的合成退款。

## 生成、人工核对与比较

本机验证使用 Ollama 和 qwen3:4b-instruct。模型调用凭据按服务要求配置到环境变量；本地无鉴权端点可以省略 DB_LAB_WEEK14_API_KEY。运行前检查 Ollama 已启动且模型可用。

\`\`\`powershell
$env:DB_LAB_WEEK14_ENDPOINT = 'http://127.0.0.1:11434/v1/chat/completions'
$env:DB_LAB_WEEK14_MODEL = 'qwen3:4b-instruct'
.\.venv\Scripts\python.exe -m tools.week14_generate --run-id $Suffix --round 1
.\.venv\Scripts\python.exe -m tools.week14_evaluate --run-id $Suffix --reference-only
.\.venv\Scripts\python.exe -m tools.week14_evaluate --run-id $Suffix --prepare-review 1
\`\`\`

在 \`result/week14/<RunId>/round1/review.json\` 逐项填写审核人 \`reviewer\`、决定 \`decision\`（\`approved\` 或 \`rejected\`）和依据 \`issue\`。对只读但存在口径错误、需要运行留证的查询，批准执行的同时将 \`semantic_error\` 设为 \`true\`。保持原始 SQL 和已生成的 SHA-256。人工改写另存为同题的 \`edited.sql\`，以 \`Q01.edited\` 等键添加同样的核对记录，其中 \`sha256\` 用 \`Get-FileHash -Algorithm SHA256\` 读取。报告分别记录原始文件和人工改写。

\`\`\`powershell
.\.venv\Scripts\python.exe -m tools.week14_evaluate --run-id $Suffix --round 1
\`\`\`

依据首轮记录核对[修订提示](../../docs/week14/prompt_v2.md)，保持问题、模式和模型不变。生成第二轮，按同样标准填写第二轮核对记录，再执行评估。

\`\`\`powershell
.\.venv\Scripts\python.exe -m tools.week14_generate --run-id $Suffix --round 2
.\.venv\Scripts\python.exe -m tools.week14_evaluate --run-id $Suffix --prepare-review 2
.\.venv\Scripts\python.exe -m tools.week14_evaluate --run-id $Suffix --round 2
\`\`\`

两轮评估使用独立冻结库时，两次评估命令都加 \`--database-run-id\` 和该库对应的 RunId。评估器核对身份、审批摘要、库数据签名及参考 SQL。具备有效人工记录的候选才会进入只读执行。执行结果见各轮 \`evaluation.json\`，使用[批次清理](../../README.md#每次复现后的清理按-runid)移除本轮实验库并保留结果。
