# 第三阶段（第10—13周）AI 使用详细日志

仅记录第10周及之后的数据库程序对象、事务、测试与交付整理；更早的历史记录已归档。

## 2026-11-11 第10周计划与上下文复核

- 用户要求重新读取已变更项目与D:/Desktop/第10周任务讲解.docx，生成执行计划。
- 读取前git status --short为空，HEAD为afbcf54d3403d2492a031cd977cbf9c0a7c2826a。审查AGENT、README、ROADMAP、运行手册、SQL布局、表结构、应用过程、DAO/路由/服务、准备工具及WebFinal1106A和WebXY1105F记录。
- DOCX以zipfile和ElementTree提取段落及表格。首次输出编码不匹配，设置PYTHONIOENCODING=utf-8后完整重读。一次rg查询把Windows通配路径作为文件参数而失败，随后改用目录参数及精确路径重读。
- 发现manual流水禁止非空reference_id，计划改为调整记录以外键关联InventoryLog；历史已成交明细不可变触发器会影响快照回填，计划加入部署事务与保护恢复验证；现有total_quota>0约束限制清零校正，计划明确拒绝条件。
- 新增plan/week10-procedures-functions-plan.md。首次组合补丁因空更新hunk被拒绝，确认计划文件不存在且工作区无部分写入，再重新应用成功。
- 计划范围为第10周，记录第11—13周衔接。建议按金额阶梯折扣、账号维度库存校正、SQL计算与受控页面调用实施，建议规则待审核。
- 同步README、ROADMAP与两份AI记录。静态验证结果在本条之后补记。数据库测试、服务启动、浏览器检查及第10周实施待执行。

- 静态验证结果为PASS。3段PowerShell命令经Parser.ParseInput解析无错误，计划3个相对链接存在，必需对象/测试预期/未勾选实施步骤及AI记录检查通过，git diff --check退出码0。命令仅作语法解析。


## 2026-11-11 第10周实施启动

用户授权按计划执行，采用计划中的折扣、管理员校正及补货口径。工作直接在原目录的week10-procedures-functions分支进行。SQL和Web由子任务按文件归属实施，提交和文档集中核对。

Web反例先运行5项，出现4个缺少dao.week10错误和1个数值精度断言失败，随后进入实现。新后缀WebW10Base01已从v0.1完整建立至Web，准备退出码0，记录在result/week10/WebW10Base01/prepare.log。当前运行旧业务完整回归，尚未登记结果。SQL审查发现现有订单包含partially_refunded状态，销售统计将同时计入以保留原成交额；空草稿需要Orders.pricing_rule_version保存版本，计划适配时补齐该字段。


### 第10周P0及SQL/Web实现进展

基线回归首次运行73项，1项模块导入错误，原因是归档后tests/test_backup_directory.py仍引用week6.v11。同步修正该测试和ER渲染入口为db_tools.v11，随后重跑。准备入口3项反例先运行为1失败2错误，新增--with-week10及受限目标安装函数后3项通过，Ruff通过。

SQL反例先在基线只读执行，因折扣函数缺失返回56999，退出1；随后新增schema、函数和过程。Web新增5项测试先红后绿，API角色/日期/有符号BIGINT/UUID与字段白名单、56xxx错误映射、数值字符串和页面已实现，node语法及Ruff通过，数据库联调待执行。开发库WebW10Dev01完整准备成功，原基线库保留。


### 2026-11-11 第10周进展

原业务基线重跑75项全部通过，0跳过，证据result/week10/WebW10Base01/unittest_attempt2.log。SQL开发库安装及初步回归均退出0，安装日志sql_install_attempt01.log和回归sql_regression_attempt01.log位于result/week10/WebW10Dev01。独立测试反例在基线只读确认折扣函数缺失208，随后实施集成测试。Web相关14项测试、Ruff及JS语法通过。


### 2026-11-11 第10周进展

SQL开发安装和回归通过后，审查补齐销售name字段契约、SQL入口允许字段/JSON类型及订单伪造字段拒绝。独立SQL测试初轮发现QUOTED_IDENTIFIER导致1934，SQL文件显式设置会话选项后重跑通过，失败日志保留。ER新增校正实体、4条外键和快照字段，首次渲染缺少新连接端口映射而报KeyError，补齐SIDES后重导。当前测试使用开发库独占运行。


### 2026-11-11 第10周进展

Web层17项相关测试通过，Ruff检查通过；格式检查发现ER脚本一行需折行，已格式化。SQL正例回归覆盖销售125元/2订单/4件、退款后保留成交额、校正+300/-400及重复键，开发库回归通过。SQL允许字段和JSON类型审查修正已完成。


### 2026-11-11 第10周进展

全新WebW10Final01通过--with-week10从空库安装，原v1.1回归先执行，周次安装后完成。SQL/API/页面模块已集成，静态SQL审查与参数边界修正完成。独立数据库测试仍在开发库运行，最终库暂不运行写测试。


### 2026-11-11 第10周进展

SQL/API和页面已分步本地提交。提交前diff检查曾提示sql/app/week10.sql末尾多空行，已去除；后续检查重新核验。第10周数据库集成初轮发现1934会话选项及夹具唯一键问题，已保留各尝试日志并修正，32项新增测试继续运行。ER目视核验19实体26关系后去掉长实体标题重复类型标签，修正标题重叠。


### 2026-11-11 第10周进展

新增39项测试在开发库全部通过，0失败0跳过，结果result/week10/SqlTestsAttempt07。覆盖26项SQL、准备入口和Web回归。验收工具拒绝基线库与重复证据目录，原结果哈希保持不变。浏览器第一次发现校正筛选参数400，已补反例并修复；原因改用UTF-16存储长度校验，SQL8115映射400。新增安装前后8表业务计数/校验和保存，正在WebW10Final02验证完整新库；另建专用回滚批次验证安装中断。


### 2026-11-11 第10周进展

安装强制失败实验已通过，sql/week10/test_install_rollback.sql触发56998后连接关闭回滚，校验新schema/字段不存在、保护触发器启用、8表计数/校验和与原值一致，证据WebW10Rollback1/rollback_result.json。全量114项首轮有1项错误码顺序回归，修复授权优先后原SQL13项和新SQL26项通过。浏览器第三次流程通过9张截图，第二次失败为脚本误用注册username字段，改为现有account字段后通过。为保持第二阶段报告图源与18表数据一致，第三阶段另存er_diagram_week10可编辑源/渲染脚本/SVG/PNG，原应用ER保留，更新增量数据字典。


### 2026-11-11 第10周进展

最终新库WebW10Final03从空链路安装成功，安装前后8表业务校验一致；完整115项unittest通过，0失败0跳过，full_unittest.log保留。最终审查发现校正响应丢失后可能换键，已保存待确认参数/操作键至sessionStorage，重开表单恢复原请求并锁定参数，新请求需显式新建；列表BIGINT total仅在Week10 DAO中转字符串，大数反例先红后绿。最终浏览器正在模拟服务端提交后响应丢失、关闭重开和原键重试。


### 2026-11-11 第10周进展

最终验证收尾：115项完整测试和40项周次逐例验收通过；新页面Edge10张截图通过，包括服务端已提交但响应丢失后的关窗恢复和原键重试，员工管理11张截图通过。旧业务追加脚本在补货/补货建议按钮重名处失败，保留18张过程/失败截图，定位改为exact=True，完整重跑待补做。Ruff、格式、JS语法和diff检查通过。已关闭本轮5052预览并核验无监听，shutdown.json保存结果。普通Windows身份仍待有效管理员权限，runtime_preflight.json记录false。


## 2026-11-11 补充提交现有复现结果

用户要求commit。检查工作区后，仅余WebNewRun01的源库、Web与v1.1复现输出未跟踪。本轮将这三个目录作为已有运行记录提交，未重新运行数据库或测试。提交前检查文件范围、凭据模式与git diff --check。


## 2026-11-11 直接在main提交

用户要求直接commit到main。已将week10-procedures-functions的全部提交快进合入main，工作区干净，并在AGENT.md记录后续直接在main本地逐步提交的约束。

## 2026-11-23 第12周复查与并发死锁修正

- 复查（另开AI会话，只读）：临时库WebXY1123V（391d95e，app_prepare第10—12周）。嵌套失败经app.[Execute]：54490/54491原样返回、数据回滚、无266；直接SQL外层事务中失败后@@TRANCOUNT 1→0；同一订单/补货单双连接并发10轮均一成一败（直接53131/53311，Web 55009）；6顾客×20单并发完成：直接死锁78/120、89/120，经Web 82/120，付款与调用混跑付款45/60失败，一致性0差异；临时副本过程对比：去掉预检查120/120、预检查前锁UpstreamAccount 120/120。新商品未挂分类、可挂根节点；depleted账号补货777000后可售余量不变；受限身份app_runtime_probe可自设w12.fail_point，仅本请求54490回滚。test_transactions.sql连跑两次12/12。清理脚本核验PASS。
- 肖懿决定“开始修吧”：只改问题1代码（order_transaction.sql加一条UPDLOCK,HOLDLOCK锁供应商账号行），其余写文档。
- 更正：前文“Web支付经w12.usp_CompleteOrder加锁后核对，不受影响”仅指无超卖，未考虑死锁；原句保留。
- 复测WebXY1124A：app_prepare退出0；test_transactions 12/12、TRANCOUNT=0；test_week11_12_sql 9 OK；全量124 OK；ruff check/format（webapp tests tools）通过，对全仓库运行时db_tools旧脚本20项原有问题，不在范围内未改。压测脚本stress.py、alter.py存入证据目录：修改后直接/Web均120/120；修改前（按文件去掉锁临时替换）直接死锁84/120、Web 83/120。首次压测修改前一轮因测试商品唯一键冲突未执行、恢复脚本有误，修正后整组重跑，日志为重跑结果。
- 文档：week12_report.md补嵌套事务说明、Web重复操作55009、分类维护限制、表关系表、不重置数据的理由与用例依赖、未覆盖项、并发核对一节、已知限制；删去过时的“受限账户验收待补做”；证据链接改为WebXY1124A。sql/week12/README.md、根README同步。未推送。
- 终审（另开AI会话，只读）：对照两份讲义与agent.md检查87d96a7，提出8点（用例未查全部业务表、ROADMAP缺死锁修正、证据链接指向旧批次、证据说明残留“暂存”段、扩展需加参数、第12周报告缺分工、未说明删除订单、ROADMAP第10周旧条目）。肖懿决定“继续改”，第5、8点按AI建议（不改默认安装、旧条目不改原文只追加）。
- 测试脚本：T5补批次与paid_at；R2补审计、actual_amount、completed_at；R4补total_quota、流水、审计；新增R6（status='failed'补货单→53312）。53313在本库不可构造（供应商CHECK四值，trg_W6_ProductsHistory禁止改已引用商品供应商，四个供应商均有被引用商品），新增R7核对此前提，未伪造场景。
- 复测WebXY1124B：app_prepare --with-week10 --with-week11 --with-week12退出0；test_trigger 14/14、test_transactions 14/14、TRANCOUNT=0；test_week11_12_sql 9 OK；全量124 OK；ruff check、format --check通过。启动方式：Win32_Process Create 运行带BOM的脚本，避免SSH断开中止；首次启动命令因PowerShell 5吞掉引号未执行，改为启动脚本后成功。清理-KeepEvidence PASS。
- 文档：README开头写明建库参数及链接改指WebXY1124B；分工表链接改指WebXY1124B；第11周报告补删除订单保护、验证表补S与1124B、覆盖补A7；第12周报告补R6/R7、覆盖范围、分工链接；ROADMAP补死锁修正与终审两节，第10周旧条目下追加说明；R、S证据说明末尾补记已写入AI记录。用户转达的“11-24”按实际日期记为11-23。


## 2026-11-23 第12周商品分类自动维护修正

- **用户人工发现与要求**：阮依成指出第12周 `w12.ProductCategoryAssignments` 只在安装时为已有商品建立映射，Web 后续新增/删除商品时没有自动维护，要求修复，并把本次人工发现与修改同步记录到 AI 使用日志和 AI 使用文档。
- **实现方案**：将维护放在数据库层，避免只在 Web 单一路径维护。商品新增和更新由 `dbo.Products` 的 AFTER INSERT、UPDATE 触发器处理；OpenAI 根据 `token_amount <= 100000` 映射到分类 8，否则分类 9；Claude、Gemini、Other 分别映射到分类 5、6、7。商品删除成功时，由 `w12.ProductCategoryAssignments.product_id` 外键的 `ON DELETE CASCADE` 清除映射。已有订单或调用历史的商品仍受原有历史保护和外键限制，不能绕过规则删除或变更供应商。
- **代码与测试**：
  - 修改 `sql/week12/category.sql`：增加级联删除，并新增 `dbo.trg_W12_ProductCategoryAssignments`，对 inserted 集合执行映射更新和缺失映射补建；原递归函数 `w12.fn_CategoryDescendants` 不变。
  - 新增 `sql/week12/test_category_maintenance.sql`：6 个用例覆盖新增商品、OpenAI 容量跨越 100K、供应商变更为 Claude/Gemini/Other、删除后商品及映射均不存在；通过递归函数连接映射表检查可见性与叶子分类。测试在事务中执行并回滚。
  - 修改 `tests/test_week11_12_sql.py`：增加分类自动维护 SQL 回归与源码检查。
- **验证过程**：源码测试 5 项通过，Ruff 检查与格式检查通过。首批 WebXY1124C 从空库构建成功，分类 6/6、触发器 14/14、事务 14/14；第一次全量 unittest 因构建后未保留 `DB_LAB_DEMO_PASSWORD`，13 项需要该环境变量的员工/Web 集成测试被跳过，未把这次结果作为最终全量验收。随后以同一临时密码变量贯穿构建与测试，在新批次 WebXY1124D 从空库重建并复测：分类 6/6、触发器 14/14、事务 14/14，窗口与递归查询退出码 0；全量 unittest 126 项通过、0 失败、0 错误、0 跳过；`ruff check webapp tests tools` 通过，`ruff format --check webapp tests tools` 显示 38 个文件已格式化。
- **证据与文档**：验证结果保存在 `result/week12/WebXY1124D/`；`README.md`、`sql/week12/README.md`、`report/week12_report.md`、`ROADMAP.md` 同步更新，移除“新建/修改商品不自动维护”的过期描述。触发器日志中的本机 Windows SQL 登录标识已脱敏；A2 用例仍验证 `login_name=ORIGINAL_LOGIN()`。
- **边界**：递归查询函数本身未改；已有历史引用的商品仍不能删除，级联删除仅在商品删除操作本身符合原业务约束时发生。

- **清理**：WebXY1124C、WebXY1124D 均执行 `tools/cleanup_reproduction.ps1 -KeepEvidence` 并核验 PASS，三个测试数据库及对应 SQL 备份删除，证据目录保留；未改动原有演示数据库。


## 2026-11-23 第三阶段旧库与第二阶段文件归档

- **用户要求与责任归属**：阮依成确认自己是本轮第12周商品分类自动维护缺口的人工发现者，要求更新 `docs/team_division.md`；同时清理旧测试数据库、过期的第二阶段展示操作说明，并将第二阶段验收清单、报告等历史阶段文件移入 `archive/`。
- **文档实施**：将 `docs/stage2_acceptance.md`、`docs/stage2_dashboard.md`、`report/stage2_report.md` 移到 `archive/stage2/`，按新文件位置重算内部链接，修正 README、团队分工、计划与多份历史证据索引中的指向；仅删除用户指定的旧展示操作文档及其关联的过期导航段落。两份当前 AI 记录按用户要求清理仅涉及旧展示流程编排的记录；其余技术实施、故障修复和验收历史保留，不改变 Git 既有历史。
- **数据库清理方案**：先只读查询 `sys.databases` 和当前 SQL 用户会话，清单精确匹配本机 45 个 `TokenHubDB` 实例数据库；明确保留原始 `TokenHubDB_v01_A`、`TokenHubDB_v11_WebManualA01`、`TokenHubDB_v11_WebFinal1106A`、`TokenHubDB_v11_WebEmp26A01`、`TokenHubDB_v11_WebStage2A02`，其余40个旧复现/测试库按名执行 DROP，逐个核验不存在。结束后数据库列表恰好等于5个保护项；没有强行断开正在使用的 SQL 连接，没有删除已有 Git 证据和外部 SQL 备份，具体名单见 `archive/stage2/database_cleanup_20261123.json`。
- **分工记录**：增补阮依成在第12周人工检查中指出“新增/修改/删除商品不自动维护分类映射”的问题，提出修复与文档同步要求；由 AI 辅助修改 SQL、增加专项测试及自动执行，不将脚本执行冒称其本人手动操作。结果使用 WebXY1124D 的分类6/6、触发器14/14、事务14/14、全量126/126历史记录。
- **验证与后续**：需以项目目录的链接检查、`git diff --check`、已删数据库与保留白名单、分工条目存在性及当前第10—12周入口保留为收尾条件。旧库删除后如需复跑应以全新后缀建隔离库，不使用已删库名直接启动应用。

## 2026-11-23 第三阶段交付入口精简

- **用户要求**：助教接下来只验收第10周及以后，要求根README不再列第5—9周成果；旧AI记录、分工、三份旧计划和历史ROADMAP移入归档。阮依成进一步确认陈诗翰负责第10周，第12周人工发现的商品分类维护缺口应简要写在本人对应分工行，不需要单列长段落。
- **实施**：完整保留第5—9周及Web历史过程于 `archive/stage2/`；活动 `README.md`、`ROADMAP.md`、`docs/ai_usage_log.md`、`docs/ai使用文档.md`、`docs/team_division.md` 从第10周起组织。新分工表四行：陈诗翰负责第10周及第11周窗口/测试，阮依成负责第12周分类与事务证据核对（包括人工发现分类映射缺口），肖懿负责第11—12周其余实现及验收。未继承原文“据转告已审阅确认”的不充分声明。
- **第10周新增表核查**：实际新增 `w10.InventoryAdjustments` 库存校正表，用于记录调整原因、员工、校正前后额度及操作键，`log_id` 关联原有 `dbo.InventoryLog`；第10周增量由18表22FK变成19表26FK。该记录有业务及幂等作用，不作为冗余表删除。
- **收尾**：Markdown链接验证通过，归档保留历史资料而不影响 SQL/Web 构建依赖；当前项目未执行新的数据库写入测试。原名 `.stage3_cleanup_once.py`、`.stage3_db_cleanup_once.py` 已不存在，临时整理脚本用后清理。

## 2026-11-25 第13周实施与双会话回归

- **需求与取舍**：用户要求按仓库推进第13周。直接用库存简表可精确复现 10/8、13/15；直接修改业务库存扣减时机则会影响支付、模拟调用和退款口径。采用简化 P/Q SQL 观察锁，并在实际事务验证固定顺序及可售余量竞争。未新增前端入口。
- **反例和修正**：WebW13Run01 从空库安装旧事务，共用入口锁检查返回 57114。先调整补货夹具必填字段，再处理死锁捕获时的不可提交事务、增量脚本会话选项和 ODBC 参数批次的外层事务计数。竞购试跑记录 B 先在余额索引 RangeS-U 等待，随后改为先取供应商入口锁，再取原余额与库存行锁。中间输出保留在 `result/week13/WebW13Run01/`；中间版 WebW13Run02 全量126项通过。
- **采用**：在 `sql/week12/install.sql` 接入 `sql/week13/provider_lock.sql`，修改支付和补货事务各自的取锁链路。用 `tools/week13_verify.py` 重放 A/B 脚本，观察第三连接的 DMV 锁和等待数据。同一可售余量 10 份只允许一笔6份订单完成，另一笔返回53132且不发放余额、批次。
- **核验和证据**：WebW13Run03 以三周参数构建，`unittest discover -s tests` 126项通过、0跳过，双会话脚本通过；独立复跑触发器14/14、事务14/14、分类6/6，窗口和递归查询退出0。用 `-KeepEvidence -WhatIf` 后执行正式清理，三个本轮批次均核验通过。[复现证据](../result/week13/WebW13Run03/README.md)；RCSI 在本轮关闭，未改共享配置。未登记独立组员复现。

### 第13周审查修复

- 用户要求修复只读审查发现的三项问题。先在专用 WebW13Fix01 库运行 `tests/test_week13_sql.py`：复现别名申请不同应用锁、手工脚本在 1222 后提交后续写入，以及 Web 补货返回 503。
- 在 `sql/week13/provider_lock.sql` 使用数据库比较规则映射固定锁名，单次获取等待改为 10 秒；相关 A/B 写入步骤捕获错误后整体回滚，后续步骤校验前段事务存在。未修改余额、库存扣减时机或 Web 超时配置。
- 专项复跑 3 项通过，包含第二个键超时后撤销第一笔写入；Web 补货返回 409，库存、补货单、流水和审计不变。原双会话重放与第12周事务 14/14 通过。证据见 [WebW13Fix01](../result/week13/WebW13Fix01/README.md)；未将此轮记为全量回归或组员独立验收。


## 2026-11-25 第三阶段分工确认与综合报告完善

- 阮依成确认第13周由陈诗翰负责，并要求完善第三阶段综合报告。更新 `docs/team_division.md`，补充第13周并发控制、竞购及回归验证的分工和证据入口。
- AI 依据第10—13周报告、现行 SQL、WebW13Run03 与 WebW13Fix01 原始记录，重组 `report/stage3_report.md` 为八章，补充程序对象输入输出及异常、窗口查询和递归分类结果、两个业务事务、双会话步骤及锁关系图、实测数值与综合总结。保留原始证据引用。
- 文档明确区分 P/Q 简化库存实验和实际 Token 可售额度竞购，也区分正式批次126项全量通过与最后修复后3项专项通过、事务14/14；本次未执行 SQL 写入或重新运行全量测试，不登记为129项全量通过。
- 首轮静态检查：综合报告与分工表共42处相对链接，均存在；`git diff --check` 通过。同步更新 ROADMAP，保留最后修复版本统一全量回归的待办事项。


## 2026-11-25 第三阶段结果精简与最终统一复验

- 用户要求落实阶段验收检查中的 README 补充、旧结果归档及重复日志和无用备份清理。
- AI 检查了构建、回归及清理脚本的实际依赖；将第5周、第6周独立历史资料和第2阶段结果归档，保留当前建库使用的 result/week6/v11/ 路径及必要批次。第10—12周受限账户验收 WebXY1123R 单独移至 result/week12/，同步修复有效 Markdown 链接。历史 ER 检查读取的 FK 证据改为归档路径，执行 db_tools/v11/qa_approved_rules.py 通过。
- 23份基础库签名相同，但各批次运行日志不完全相同。保留5份有代表性或有引用的完整目录；18个目录共203个文件无损压缩至 archive/stage2/result/source_build_logs_20261125.zip，逐文件 SHA-256 校验通过，原占用24215279字节，压缩后517368字节。按确切路径删除 WebFinal1106A 的两份 v0.1/v1.0 中间备份（16359424字节）。归档和删除清单见 archive/stage2/result/cleanup_manifest_20261125.json。
- 根 README 补齐订单、补货完整事务流程与双会话操作顺序，补充 DB_LAB_WEEK13_DATABASE、DB_LAB_TEST_SERVER 环境变量；结果与测试索引改为第三阶段。
- WebW13Final01 独立库从空库构建通过，含大屏、周次扩展；完整执行129项 unittest，0失败、0错误、0跳过，107.802秒；5类并发场景 PASS，触发器14/14、事务14/14、分类6/6，窗口和递归查询通过，Ruff检查通过、40文件格式符合要求。证据见 result/week13/WebW13Final01/README.md。重新执行清理脚本 -KeepEvidence，三份测试数据库和两份临时备份全部删除，原有五个历史库未修改。此次未重新执行完整浏览器验收或普通 Windows 运行身份验收。


## 2026-11-25 上游补货状态及 Web 冲突提示复查

- 阮依成指出：若补货代表向上游购买额度，则未到期的 depleted 上游账号补货后应恢复可用；并要求细化 Web 冲突提示。确认对象为 dbo.UpstreamAccount，不涉及顾客 Users 状态。采用 depleted 在成功入库事务内恢复 active、suspended 保持暂停、到期不自动激活的规则。
- 源码检查：w12.usp_ReceiveRestock 原先只增加 total_quota/current_quota，不改变 status；app.[Execute] 对非 pending 订单和已结束补货单统一 THROW 55009，webapp/errors.py 将多数业务错误归入通用409。新增 tests/test_restock_feedback.py，用独立 WebW13Restock1 批次先验证旧实现反例，后续记录实际结果。

- 旧版反例：WebW13Restock1 首轮测试误用未销售商品的 Other 供应商而触发53313，改用现有 OpenAI 供应商后重测，日志 red_corrected.log 确认未到期 depleted 补货后仍未激活，且六种具体错误映射均不符合预期（4个测试、9处断言失败）。随后修改 w12.usp_ReceiveRestock 在同一入库事务中恢复有效的 depleted 账号；保留 suspended 状态和到期限制。同步修改 sql/app/install.sql、sql/week10/app_adapters.sql 的前置状态检查、sql/week13/provider_lock.sql 的锁冲突错误码，以及 webapp/errors.py 的业务错误映射，保持409冲突状态与权限边界。更新重复支付和锁等待的既有回归断言，新增实际 Web 支付、补货和异常回滚用例。分工表新增阮依成第13周后业务测试与 Debug 条目。

- 最终复验：WebW13Restock1 使用 sql/week13/upgrade.sql 升级通过，新增5项专项通过（3.391秒）。WebW13Restock2 从空库构建通过，134项 Python 测试全部通过、0跳过（115.045秒）；5类并发场景、触发器14/14、事务14/14、分类6/6、窗口与递归查询、Ruff检查和41个文件格式检查均通过。两批次各自3个数据库与2份备份已按后缀清理，原有5个数据库不变。证据见 [反例与升级](../result/week13/WebW13Restock1/README.md)、[最终验收](../result/week13/WebW13Restock2/README.md)。未重新执行浏览器流程或普通Windows账户验收。阮依成要求将第13周后的测试和Debug写入组内分工，已同步分工表及阶段报告。

## 2026-12-02 提交前人工复查与修改

- 用户确认修复提交前复查提出的两处缺陷。AI 增补 `tools/check_order_quantity.py`，在 Edge 中让首个 4 份下单请求返回 409，再改为 10 份重试。修改前断言收到 4 份，退出码 1。调整 `webapp/static/app.js`，仅将主动加入的明细保存在表单内，直接提交时逐次读取当前选择。复跑专项 7 项通过，退出码 0。使用模拟响应捕获请求，未写入数据库。
- AI 在 `tests/test_week10_sql.py` 补上一位数种子订单的结算回归。在隔离库 WebW13B02115647 上，旧版 `app.Execute` 生成的凭证触发 SQL 错误 54221，专项退出码 1。基础 Web 安装和第10周适配层统一对一位数订单号补前导零，保留两位数及以上订单的凭证格式。
- 对 WebW13B02115647 应用 `sql/week13/upgrade.sql` 成功，重跑 `python -m unittest discover -s tests -p test_week10_sql.py -k single_digit -v`，1 项通过、退出码 0。断言包括结算状态、凭证格式及重复结算的账本快照。
- WebW13C02115943 从空库安装后运行 `python -m unittest discover -s tests -v`，135 项通过、0 跳过，97.870 秒，退出码 0。Ruff 检查与格式检查、JavaScript 语法检查通过。两个本轮隔离批次均通过按 RunId 清理核验并保留结果。 [提交前复验](../result/week13/WebW13C02115943/README.md)

## 2026-12-09 第 14–15 周执行计划

- 静态审查第 14、15 周任务讲解、`agent.md`、`README.md`、`sql/week10/function.sql`、`sql/week12/order_transaction.sql`、`sql/app/dashboard_recent_data.sql` 和 `tools/app_prepare.py`。本地 `main` 起点为 `1292630`。第 12 周支付过程按系统时间写 `paid_at`，现有大屏样例不能替代历史销量输入。
- 用户指定本轮产出为执行计划。AI 提议用只读投影和固定参考查询评估两轮生成 SQL，在独立数据库批次保存合成历史，按支付日与既有毛销量口径生成按日期切分的数据集。修改 `plan/week14-15-data-analysis-plan.md`、`ROADMAP.md` 及两份 AI 记录。验收限日期算术、题数、相对链接和 `git diff --check`。未执行数据库、模型及数据集验证。 [执行计划](../plan/week14-15-data-analysis-plan.md)
- PowerShell 检查确认题号连续覆盖 Q01–Q14，日期分割为 72 天和 18 天，计划内相对链接可解析，`git diff --cached --check` 退出码为 0。
- 执行阶段先加 `tests/test_week14.py` 和 `tests/test_week15.py`，用 unittest 定向发现确认两项因对应实现尚不存在而失败，退出码 1。首次准备后缀超过建库工具的 12 位上限且在建库前被拒，调整为 `WebW14` 或 `WebW15` 加八位日期时间，重新以独立批次启动。检查模型配置只读取环境变量名称，未发现已配置的模型 API。
- 第 15 周实现 `sql/week15/install.sql`、`tools/week15_seed.py`、`docs/week15/holidays_2026.csv`。在 WebW1509102829、WebW15R09102950 安装并运行种子程序，退出码 0；两个批次的输入 SHA-256 均为 3f8cae82037cf36f3082f295fb21b79e6686dddc46688d35f36ec66b4c7caa45。种子重复执行时核对已有数据签名。
- 第 15 周新增 `sql/week15/feature_dataset.sql`、`tools/week15_export.py` 和 `tests/test_week15.py`。运行导出及专项，4 项通过、0 跳过。验证源聚合、上下界、共享供应商库存和三份导出签名。复验批次 WebW15R09102950 使用 -KeepEvidence 清理成功。 [双批次签名比较](../result/week15/WebW1509102829/reproduction.json)
- 第 14 周实现受限投影、参考查询、生成和评估工具。SQL 权限反例在安装前返回 57001，安装后权限矩阵和底表读取／视图写入拒绝检查通过。初批次运行旧回归后残留业务夹具，改用干净批次 WebW14C09103555 校核参考查询；14 条通过，Q07 与第 10 周统计函数结果一致。模型生成以 WebW1409102829 保存原始响应，Ollama qwen3:4b-instruct 温度 0，两轮各提取 14 条 SQL，执行器生成逐题摘要。优化根据首轮静态问题，人工核对与候选 SQL 执行待完成。 [权限日志](../result/week14/WebW14C09103555/verify_permissions_all_views.log) · [参考结果](../result/week14/WebW14C09103555/reference_check.json)
- 旧版第 13 周测试限定 WebW13 库名，直接在 WebW14/WebW15 运行产生拒绝。改为独立 WebW13F09103608 建完整底库，并设置 DB_LAB_WEEK15_SUFFIX 指向本轮第 15 周样本库，完整回归 145 项通过、0 跳过，退出码 0。 [全量回归](../result/week13/WebW13F09103608/unittest.log)
- Ruff 对仓库根目录检查返回 56 项已有问题，集中于本轮范围外的旧数据库工具和历史材料。按测试说明对 webapp、tools、tests 执行 Ruff 检查和格式检查，均退出 0，共 47 个 Python 文件符合格式。第 13 周两个回归批次、第 14 周初建批次与第 15 周主批次已按各自 RunId 核对清理并留存结果，第 14 周干净对照库保留待人工核对。 [第 15 周主批次清理](../result/week15/WebW1509102829/cleanup.log)
- 用户明确要求用 Codex 替换第 14 周的本地模型生成。检查现有生成和评估文件，调整正式实验的生成方式、上下文输入、归档约定及独立轮次。保留原批次、模板和权限验收证据。本轮为计划修订，未生成新候选、改动实现或运行数据库测试。 [执行计划](../plan/week14-15-data-analysis-plan.md)
- 用户要求执行修订计划。先新增独立输入测试，观察缺少 `codex_input` 时 unittest 退出 1，再实现 Codex CLI 和对话生成产物归档入口。本周七项单元检查通过，相关文件 Ruff 通过。CLI 已登录，探针报告模型 `gpt-5.4-mini` 不受当前账号支持，首轮采用独立 Codex 上下文。以 sqlcmd 在 WebW14C09103555 重跑权限矩阵，退出 0，七个投影视图可读，底表及写入检查通过。
- WebW14Codex01 首轮导入退出 0，14 份逐题输入和原始响应均已归档。以 WebW14C09103555 的受限身份运行 reference-only，14 项通过，快照签名与前次一致。逐题只读语法检查和审批哈希一致；在审核字段尚空时试运行评估，退出 1 并显示 14 条待审，未产生候选评估输出。 [参考结果](../result/week14/WebW14Codex01/reference_check.json) · [人工核对清单](../result/week14/WebW14Codex01/round1/review.json)
- 用户在对话中批准首轮 14 条只读执行。工作区已有未提交的审批、首轮评估和次轮预检。先校验首轮文件哈希，以 `week14_reader` 重跑评估器的首轮对账，确认执行 14/14、正确 14/14、查询参考与冻结库签名一致。将生成时可见首轮内容的次轮预检移入 `round2_precheck`，随后用已在工作区的 `prompt_codex_v2.md` 准备正式次轮独立输入。 [首轮评估](../result/week14/WebW14Codex01/round1/evaluation.json) · [原次轮预检](../result/week14/WebW14Codex01/round2_precheck/ai_evaluation.json)
- 正式次轮隔离上下文生成 Q01–Q14，导入与生成核对清单退出 0。14 条 SQL 与各自哈希一致，均通过只读语句检查。审批仍待用户确认，正式次轮候选未执行。 [次轮审批](../result/week14/WebW14Codex01/round2/review.json)
- 用户批准第二轮 14 条，Codex 按现有哈希代录。运行 `python -m tools.week14_evaluate --run-id WebW14Codex01 --database-run-id WebW14C09103555 --round 2` 退出 0，执行 14/14、正确 14/14、退化 0。快照签名与首轮一致。第 14 周 unittest 七项通过，三个相关 Python 文件 Ruff 检查和格式检查通过。 [次轮评估](../result/week14/WebW14Codex01/round2/evaluation.json)
- 用 Playwright 将两轮评估 JSON 中核对一致的 Q08、Q10、Q13 结果截图。首次截图断言按可见文本匹配过宽，改为逐题核对表格行数后截图成功，已目视检查。按 RunId 对 WebW14C09103555 先预览再执行 `-KeepEvidence`，清理验收通过，SQL 查询确认三个库均已移除。 [结果截图](../result/week14/WebW14Codex01/comparison.png) · [清理日志](../result/week14/WebW14C09103555/cleanup.log)

## 2026-12-09 第 14–15 周交付复查修复

- 用户要求立即修复复查的四处问题。先在 `tests/test_week14.py` 增加续导、待审原稿与待审改写稿反例，旧版 2 个失败、1 个错误，退出 1。随后调整 `tools/week14_generate.py` 和 `tools/week14_evaluate.py`，复用一致归档并拒绝覆盖冲突内容，原稿和改写稿均计入待审。同步第 14 周复现说明。
- `tests/test_week15.py` 的清单反例先因溯源函数缺失失败，退出 1。更新 `tools/week15_export.py`，记录五份来源文件 SHA-256、基线 HEAD 和可复现提交，补充专用 WebW15 建库命令与两份历史清单的版本说明。历史 SQL、评估结果、清单和 CSV 无改动。 [历史版本说明](../report/week15_report.md#验证结果)
- 运行 `python -B -m unittest discover -s tests -p 'test_week1[45].py' -v`，12 项通过，2 项数据库测试因未设置专用批次而跳过，退出 0。相关五个 Python 文件 Ruff 检查和格式检查退出 0。核对 WebW15 命令参数、现有种子签名、三份历史 CSV 签名与当前来源文件哈希。未重建数据库。
