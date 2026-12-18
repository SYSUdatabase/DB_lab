# 第 14–15 周数据库数据调用与分析执行计划

**目标**　完成 TokenHub 的两轮自然语言转 SQL 对比，以及可复现的 90 天套餐日销量数据集。

**现有基线**　以 `main` 的 `1292630` 和现有 v1.1＋第 10–13 周扩展为起点。第 14 周查询现行业务库的只读投影，第 15 周在独立批次中构造历史销售与库存快照。沿用 SQL Server Express、ODBC Driver 18、PowerShell、`.venv`、Ruff 和 unittest。

**实施顺序**　空库基线 → 第 14 周两轮查询验收 → 第 15 周数据生成与验收 → 更新复现入口与报告。第 16 周预测和第 17 周补货闭环留待各周实施。计划中的文件、命令和结果均为实施目标。

## 0. 空库基线与批次管理

- [ ] 在原项目 `D:\Desktop\DB\DB_lab` 检查 `git status --short --branch` 和 `git rev-parse --short HEAD`，保留现有未提交文件。按照[根 README](../README.md#空库复现要求)准备 `.venv`，设置实验密码，给第 14、15 周分别分配未使用的 `WebW14...`、`WebW15...` RunId。在每周结果目录写入 RunId、SQL Server 实例、库名、提交号和运行配置，凭据由环境变量提供。
- [ ] 每个批次执行 `.\.venv\Scripts\python.exe tools/app_prepare.py --server $ServerInstance --suffix $Suffix --with-week10 --with-week11 --with-week12`。按根 README 设置测试变量，运行 `.\.venv\Scripts\python.exe -m unittest discover -s tests -v`，记录实际测试数和跳过项。已有第 13 周验收只作参照。全量回归用干净批次状态，查询评分使用固定样例快照，两轮之间保持数据一致。

## 1. 第 14 周 · 自然语言转 SQL

### 1.1 建立模式、问题和参考结果

- [ ] 新增 `sql/week14/install.sql` 和 `sql/week14/README.md`。从当前安装库的 `sys.tables`、`sys.columns`、`sys.foreign_keys`、`sys.check_constraints` 和 `SERVERPROPERTY` 核对实际对象、主外键、类型和 SQL Server 版本。通过 `w14` 视图公开作业所需列，使用[原业务结构](../sql/v01/01_create_tables.sql)、[退款账本](../sql/v11/07_refund_schema.sql)及[第 10 周销量口径](../sql/week10/README.md)校核。
- [ ] 写 `docs/week14/schema_context.md`，说明视图及其源表、列含义、取值、空值、连接基数、金额与 Token 单位、日期和样例。只提供允许公开的列和脱敏样例。顾客、员工、上游账号以内部编号表达，凭据、密码哈希、会话摘要、邮箱等字段排除在投影之外。
- [ ] 保存 `docs/week14/questions.json`、`sql/week14/reference_queries.sql`。锁定以下 14 题和人工编写的参考查询，记录固定时间 `as_of`、结果排序、金额比较精度和并列规则。准备左连接零值、一单多明细、退款、并列和日期边界夹具，避免空结果同时出现造成误判。

| 编号 | 问题 | 核对依据 |
|---|---|---|
| Q01 | 在售套餐有哪些，价格从低到高怎样排列？ | `Products.status` 和价格，价格相同按商品编号 |
| Q02 | Other 的在售套餐中，哪个每份 Token 最多？ | 同供应商筛选后按 Token 降序、编号升序取一行 |
| Q03 | 各供应商分别有多少个在售套餐？ | 按供应商分组并仅对在售记录计数 |
| Q04 | 指定时间窗内有哪些待支付订单，各自创建于何时？ | `Orders.created_at` 使用半开区间，且 `status='pending'` |
| Q05 | 指定订单的明细中各买了几份，成交小计是多少？ | 明细与商品连接取名称，数量和折后小计取明细快照 |
| Q06 | 指定支付窗口每天成交多少单？ | 按 `paid_at` 日期对订单计数，含后续退款订单 |
| Q07 | 支付窗口内各套餐卖出几份、成交额多少？ | `SUM(quantity)`、`SUM(subtotal)`，与 `w10.fn_SalesSummary` 对账 |
| Q08 | 哪些账号在 `as_of` 时有效且当前额度低于安全阈值？ | 当前库存快照与账号状态、建立时间及到期条件联合核对，夹具时点固定 |
| Q09 | 本窗口内各供应商被调用消耗了多少客户 Token 和上游 Token？ | 调用连接实际账号分组，两种 Token 分别汇总 |
| Q10 | 本窗口发起的退款按待结算、已结算各有多少单、应退款多少？ | `requested_at` 窗口、查询快照的 `payout_state` 和 `refund_amount` |
| Q11 | 哪些在售套餐在指定支付窗口没有成交？ | 使用 `NOT EXISTS` 或等价反连接，覆盖只有未支付订单的商品 |
| Q12 | 哪些订单包含至少两种不同商品？ | 按订单计不同商品，区分明细行数和套餐份数 |
| Q13 | 每家供应商在窗口内销量最高的套餐有哪些？ | 先按商品聚合套餐份数，保留第一名并列 |
| Q14 | 有成交的商品有哪些，每件商品最近一次支付是哪笔？ | 按商品取最新 `paid_at`，同秒用订单编号降序取一笔 |

### 1.2 首轮生成、审批和执行

- [ ] 由 Codex 直接生成 SQL。开一个新的 WebW14 结果批次，沿用 `docs/week14/prompt_v1.md`、`schema_context.md` 和 Q01–Q14。生成时只给 Codex 模板、允许的模式和题目。参考 SQL、已有 Ollama 输出及人工审查备注留给对账环节。
- [ ] 将 `tools/week14_generate.py` 增加 Codex 模式，负责组装逐题输入并归档 Codex 输出。当前 Codex 可直接生成；批量复现可由脚本调用已登录的 Codex CLI，使用隔离的生成上下文。每题保存实际输入、可确认的模型标识、模板与模式哈希、原始响应及原样提取的 `raw.sql`。调用或提取失败逐题登记。
- [x] 已建立 `tools/week14_evaluate.py`、`tests/test_week14.py` 和受限查询身份。执行器核对人工审批哈希、目标库、单条查询、执行时长和结果行数。现有权限检查已经实测指定视图可读、底表直读和写入受拒。
- [ ] 把首轮产物保存到 `result/week14/<RunId>/round1/`。逐题审查表字段、连接条件、窗口、聚合粒度、空值、重复行和方言。原始版本通过审查才执行。人工改写另存，独立记录其执行和正确性。逐题与 SQL 参考结果比对，记录原始 SQL 的执行成功数和结果正确数，未通过审查的题保留在 14 题分母里。

### 1.3 优化提示、重复对照并交付

- [ ] 根据 Codex 首轮人工复核及实际执行情况归纳问题，写入 `docs/week14/prompt_codex_v2.md`，逐项关联首轮证据。第二轮用相同 Codex 模型和相同问题、模式、样例库、参考查询及评估标准。以独立生成上下文提交修订模板，保留原始响应及 SQL 到 `round2/`，再人工核对和执行。模型版本、生成配置等只记录实际可确认的信息。
- [ ] 在 `report/stage4_report.md` 的第 14 周章节 逐题比较原始和人工改写 SQL、执行状态、参考结果与错误类别，汇总两轮执行成功和结果正确的题数。单列首轮正确、次轮退化的题，分析具体原因，并保存代表性结果截图。即使统计持平或下降，也按实际结果交付。验收要求 14 题各有两轮可追溯记录及判断。
- [x] 既有 Ollama 批次 WebW1409102829 和 `prompt_v2.md` 留存为预实验记录。第四阶段的正式两轮对照使用新 Codex 批次。
- [ ] 运行 `.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_week14.py -v`，再确认受限连接专项和两轮汇总。同步 README、ROADMAP 和两份 AI 记录。按实验工具、两轮证据与报告分逻辑步骤本地提交。

## 2. 第 15 周 · 套餐日销量数据集

### 2.1 固定业务口径与历史输入

- [ ] 将讲解中的奶茶店映射为 TokenHub 套餐。预测单位为每个商品每天的套餐成交份数，用 `SUM(CONVERT(BIGINT, quantity))`；以 Asia/Shanghai 的 `paid_at` 日期分组，按第 10 周毛销量口径计入 `paid`、`partially_refunded`、`refunded`，排除 `pending`、`cancelled`。退款只影响退款指标，购买份数保持原值。固定至少 4 个套餐作为训练范围，每个套餐在窗口开始前已可用。
- [ ] 新增 `sql/week15/install.sql`、`tools/week15_seed.py` 和 `docs/week15/holidays_2026.csv`。在 `WebW15...` 批次的 `w15` schema 建立结构对应的 `Products`、`Orders`、`OrderDetails`、`InventoryDaily` 和日历，定义主外键、唯一键及取值约束。使用单独的分析历史表保存合成输入。现有支付过程以 `SYSDATETIME()` 记支付时间，第 14 天大屏样例也不能直接提供 90 天历史支付日期。历史数据生成无需回写运行库订单、修改支付过程或关闭触发器。
- [ ] 固定交付窗口为 **2026-09-10 至 2026-12-08**（首尾均含），以 `2026-12-09` 为排除上界。同一随机种子、算法版本、日历和窗口应产生相同输入。日历标明普通工作日、周末、法定假期、调休工作日，依据官方安排登记窗口内的中秋、国庆与对应调休日期，按明确需求权重构造差异。覆盖零销售、多个明细、不同销售数量、未支付和取消订单、窗口边界及退款状态。
- [ ] 库存明细按上游账号和日期保存当日开始时的可用额度，先汇总到供应商和日期得到 `provider_quota_open`，单位为上游 Token。同一供应商的多个套餐共用该值，汇总时不跨套餐重复计入。合成生成器保存上游账号与逐日额度变化的依据，检查期初加增量等于期末、次日期初等于当日期末。套餐销售与上游调用独立建模，销量不直接从库存扣减。日期、随机种子、商品集、输入行数和签名写入批次清单。重复运行验证同一批次数据签名一致，遇到参数变化用新批次。

### 2.2 提取、切分及对账

- [ ] 新增 `sql/week15/feature_dataset.sql`，由商品集交叉连接 90 天日历得到完整网格；订单和明细先按 `product_id`、支付日聚合，再左连网格并用 0 补齐销量。库存提前按 `provider`、日期汇总，再连接开日库存。输出 `sales_date, product_id, model_provider, day_type, provider_quota_open, sales_quantity`。用稳定的 `(sales_date, product_id)` 排序。销量是标签；第 16 周使用库存时须核对该值在预测时点可获得，任何同日结束值或未来销量不得作为当日输入。
- [ ] 新增 `tools/week15_export.py` 和 `tests/test_week15.py`。导出 `result/week15/<RunId>/dataset.csv`、`train.csv`、`test.csv`、`manifest.json`、`quality.json`，另留小型可查验的历史数据或其确定性生成清单。按日期统一拆分所有商品。前 **72 天**为训练集（2026-09-10 至 2026-11-20），后 **18 天**为测试集（2026-11-21 至 2026-12-08）。
- [ ] 用独立源表聚合核对逐商品、逐日销量及全量合计。断言 `90 × N` 行、键唯一、每商品有连续 90 天、零销售日正确补 0、有效库存非负且齐全。验证同一订单多明细和同供应商多账号不会放大销量，后续退款仍计入毛销量。确认训练集 `72 × N`、测试集 `18 × N`，日期无重叠、两集合并等于完整集；将晚于上界的订单加入反例后，三份 CSV 的内容签名应一致。报告工作日、周末、假期样本数量及平均销量，核对与生成规则是否一致。
- [ ] 执行 `.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_week15.py -v`。在新批次以相同参数复现导出，比较三份 CSV 的 SHA-256。在 `report/stage4_report.md` 的第 15 周章节 说明字段、窗口、状态口径、商品范围、切分和质量结果，提供可追溯的输入与导出路径。同步 README、ROADMAP 和两份 AI 记录，按数据生成、提取校验、报告分逻辑步骤本地提交。

## 3. 复现与交付检查

- [ ] 根 README 增补两周的建库、生成、执行、验证与清理命令，`sql/README.md` 与 `tests/README.md` 增补入口。分工只填写组员已确认的信息，独立复现只在实际完成后登记。
- [ ] 在 `.venv` 运行 `python -m ruff check .`、`python -m ruff format --check .` 和完整 unittest。检查文档相对链接、`git diff --check`、测试退出码和证据文件；数据库检查未运行则标为跳过并列出原因。每次有意义的修改或验证立即同步 `docs/ai使用文档.md`，详细命令及失败尝试写入 `docs/ai_usage_log.md`。
- [ ] 各周清理前先核对写入清单的 RunId、服务器与库名。对新建批次运行 `.\tools\cleanup_reproduction.ps1 -Server $ServerInstance -Suffix $Suffix -KeepEvidence -WhatIf` 核对目标，再以相同参数撤去 `-WhatIf` 清理该批次，保存验证结果。执行阶段在原项目的本地 `main` 分步提交，按明确指令推送。
