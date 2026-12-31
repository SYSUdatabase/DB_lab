# 第四阶段 AI 使用详细日志

[成员决策与 AI 使用报告](ai使用文档.md) · [个人分工及交接](team_division.md) · [第四阶段原始摘要](../archive/stage4/ai_usage_notes.md) · [第 10–13 周记录](../archive/stage3/docs/ai_usage_log.md)

本日志按执行日期保留当时的尝试、失败与复跑情况。第 14、15 周由陈诗翰负责，阮依成负责交付复查与支付边界补验。第 16 周由肖懿负责，第 17 周由阮依成负责。第 16 周独立复核安排及已取得的自动复验结果见[分工表](team_division.md)。

## 2026-12-09 第 14–15 周执行计划

- 静态审查第 14、15 周任务讲解、`agent.md`、`README.md`、`sql/week10/function.sql`、`sql/week12/order_transaction.sql`、`sql/app/dashboard_recent_data.sql` 和 `tools/app_prepare.py`。本地 `main` 起点为 `1292630`。第 12 周支付过程按系统时间写 `paid_at`，现有大屏样例不能替代历史销量输入。
- 用户指定本轮产出为执行计划。AI 提议用只读投影和固定参考查询评估两轮生成 SQL，在独立数据库批次保存合成历史，按支付日与既有毛销量口径生成按日期切分的数据集。修改 `plan/week14-15-data-analysis-plan.md`、`ROADMAP.md` 及两份 AI 记录。验收限日期算术、题数、相对链接和 `git diff --check`。未执行数据库、模型及数据集验证。 [执行计划](../plan/week14-15-data-analysis-plan.md)
- PowerShell 检查确认题号连续覆盖 Q01–Q14，日期分割为 72 天和 18 天，计划内相对链接可解析，`git diff --cached --check` 退出码为 0。
- 执行阶段先加 `tests/test_week14.py` 和 `tests/test_week15.py`，用 unittest 定向发现确认两项因对应实现尚不存在而失败，退出码 1。首次准备后缀超过建库工具的 12 位上限且在建库前被拒，调整为 `WebW14` 或 `WebW15` 加八位日期时间，重新以独立批次启动。检查模型配置只读取环境变量名称，未发现已配置的模型 API。
- 第 15 周实现 `sql/week15/install.sql`、`tools/week15_seed.py`、`docs/week15/holidays_2026.csv`。在 WebW1509102829、WebW15R09102950 安装并运行种子程序，退出码 0；两个批次的输入 SHA-256 均为 3f8cae82037cf36f3082f295fb21b79e6686dddc46688d35f36ec66b4c7caa45。种子重复执行时核对已有数据签名。
- 第 15 周新增 `sql/week15/feature_dataset.sql`、`tools/week15_export.py` 和 `tests/test_week15.py`。运行导出及专项，4 项通过、0 跳过。验证源聚合、上下界、共享供应商库存和三份导出签名。复验批次 WebW15R09102950 使用 -KeepEvidence 清理成功。 [双批次签名比较](../result/week15/WebW1509102829/reproduction.json)
- 第 14 周实现受限投影、参考查询、生成和评估工具。SQL 权限反例在安装前返回 57001，安装后权限矩阵和底表读取／视图写入拒绝检查通过。初批次运行旧回归后残留业务夹具，改用干净批次 WebW14C09103555 校核参考查询；14 条通过，Q07 与第 10 周统计函数结果一致。模型生成以 WebW1409102829 保存原始响应，Ollama qwen3:4b-instruct 温度 0，两轮各提取 14 条 SQL，执行器生成逐题摘要。优化根据首轮静态问题，人工核对与候选 SQL 执行待完成。 [权限日志](../result/week14/WebW14C09103555/verify_permissions_all_views.log) · [参考结果](../result/week14/WebW14C09103555/reference_check.json)
- 旧版第 13 周测试限定 WebW13 库名，直接在 WebW14/WebW15 运行产生拒绝。改为独立 WebW13F09103608 建完整底库，并设置 DB_LAB_WEEK15_SUFFIX 指向本轮第 15 周样本库，完整回归 145 项通过、0 跳过，退出码 0。 [全量回归](../archive/stage3/result/week13/WebW13F09103608/unittest.log)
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
- `tests/test_week15.py` 的清单反例先因溯源函数缺失失败，退出 1。更新 `tools/week15_export.py`，记录五份来源文件 SHA-256、基线 HEAD 和可复现提交，补充专用 WebW15 建库命令与两份历史清单的版本说明。历史 SQL、评估结果、清单和 CSV 无改动。 [历史版本说明](../report/stage4_report.md#三第-15-周--套餐日销量数据集)
- 运行 `python -B -m unittest discover -s tests -p 'test_week1[45].py' -v`，12 项通过，2 项数据库测试因未设置专用批次而跳过，退出 0。相关五个 Python 文件 Ruff 检查和格式检查退出 0。核对 WebW15 命令参数、现有种子签名、三份历史 CSV 签名与当前来源文件哈希。未重建数据库。

## 2026-12-10 第 14–15 周交付检查与第三阶段归档

- 第 14 周用新建批次 `WebW14A005b2d4` 运行 `verify_permissions.sql`、`verify_reference.sql`，再用归档的 28 条带审批摘要的 SQL 逐题比较。两轮各执行 14/14，正确 14/14，退化 0 题。模型生成依据原归档记录。
- 第 15 周在 `WebW15A005b2d4` 从空库安装、用种子 15 生成并重新导出。输入 SHA-256 与两份历史清单相同，三份 CSV 与正式批次逐字节一致。设置专用 `DB_LAB_WEEK15_SUFFIX` 后运行 `python -B -m unittest discover -s tests -p 'test_week1[45].py' -v`，14 项通过、0 跳过，退出码 0。两套临时批次各自的库和备份清理验证通过。
- 根据阮依成指示，迁移第 10–13 周报告、计划、分工、AI 记录、阶段说明和历史结果。移动时逐文件核对 SHA-256，随后更新受影响的文档链接。SQL 安装、通用工具和回归测试沿用原运行路径。 [第三阶段归档](../archive/stage3/README.md)
- 阮依成确认陈诗翰负责第 14、15 周，阮依成负责交付检查和第三阶段归档。 [分工记录](team_division.md)
- 归档后核对 1,064 个已跟踪文件均有对应归档文件，检查 596 处本地链接与锚点，未发现断链。`git diff --check` 通过。第 10 周 ER 渲染入口可从归档位置读取 19 个实体和 26 条外键。

## 2026-12-10 跨日支付与同秒支付回归

- 阮依成要求补验 Q06 的跨日支付和 Q14 的同秒排序。AI 先添加回归测试，确认原样本缺少这两种情况。旧 Web 数据字典只在历史报告中引用，已移入 `archive/stage3/docs/` 并更新链接。
- 在 `WebW14Time1210` 的原样本执行 `unittest discover -s tests -p test_week14.py -k payment_day -v`，在预期断言处因缺少两笔样例失败，退出码 1。[补样前日志](../result/week14/WebW14Time1210/temporal_before.log) 新增 `sql/week14/prepare_temporal_fixture.sql`，通过现有事务支付两张同商品订单，在同一事务内同步设置这两张新订单的支付时间和对应批次的入账时间。样例落在支付窗口的下界，创建时间分别位于下界前一秒和下界本身。
- 新增样例返回订单 116 和 117，商品编号为 20。运行 `verify_permissions.sql` 与 `verify_reference.sql` 均退出 0，含第 10 周销售对账。设置 `DB_LAB_WEEK14_DATABASE` 后执行 `unittest discover -s tests -p test_week14.py -v`，10 项通过、0 跳过。重复装载被 57007 拒绝，专用批次清理验证通过。 [专项日志](../result/week14/WebW14Time1210/temporal_after.log) · [清理日志](../result/week14/WebW14Time1210/cleanup.log)
- 用同一补样快照执行两轮已归档的 28 条 Codex SQL，原审批摘要保持一致，两轮均 14/14 正确。定向检查已读核对的 Ollama Q04、Q06、Q12，只以 `week14_reader` 执行。Q06 首轮在原样本通过，补样后把订单 116 错归到 6 月 30 日，次轮归属正确。Q04 次轮返回 1 行而参考为 7 行。Q12 次轮返回 106 行而参考为 68 行。未重新调用模型，Ollama 的三题结果限于诊断，Codex 正式题集观察到的正确率变化为 0 个百分点。 [补样前对照](../result/week14/WebW14Time1210/diagnostics_before.json) · [补样后对账](../result/week14/WebW14Time1210/evaluation.json)
- 最终 Ruff 检查、格式检查和 `git diff --check` 通过。检查 235 处本地链接与锚点。清理后再跑两周专项，12 项通过，3 项需专用数据库的检查跳过，数据库通过记录见各自隔离批次。

## 2026-12-17 第 16 周预测与补货建议

完成第 16 周。AI 依据任务讲解选用分商品回归、留后 18 日逐日评价及独立批次事务。成员尚未复核。原开发路径在本机不存在，使用当前工作区的 main。LocalDB 无服务账号，初次建库和类型转换失败，重试触发旧证据保护。在临时构建目录将 IsLocalDB 转为 int，使用当前用户独立备份目录，不修改系统 ACL。新批次 WebW15Lab16 通过第 12 周基线构建及 week15_seed，源签名与第 15 周一致。初查 dbo.Products.product_name 无此列，核对实际字段 name 和 required_upstream_tokens。新增 tests/test_week16.py，python -m unittest discover -s tests -p test_week16.py 首轮因缺少 train_predict 模块预期失败。待实现并复验。

sql/week16/install.sql 首次安装报 8141，跨列条件改用表级 CHECK。预测日历、业务映射、批次、结果及测试明细独立于 w15。

改用表级约束后安装退出码 0。tools/train_predict.py 和 requirements.txt 增加分商品 LinearRegression、回测、库存换算、分批提交与回滚。ruff check 和第 16 周 4 项测试通过，包含提交前故障注入。待核对输出及归档。

首轮命令行批次 4 生成四条结果。新增归档对照、错误输入测试和 sql/week16/verify.sql。首轮 SQL 聚合引用外层日期报 8124，改用内层关联批次日期后查询成功。db_tools/v11/build_sandbox.py 补充已在临时库验证的 LocalDB 独立备份路径，常规实例仍使用原服务账号检查。

在 WebW15Lab16 运行 python -m unittest discover -s tests -p "test_week1[56].py" -v，11 项通过、0 跳过。第 15 周归档与 72 条实际值逐行相符。批次 8 人为注入异常，结果及回测均为 0 行。批次 9 正常，sqlcmd -b 查询通过。[核对明细](../result/week16/WebW15Lab16/checks.txt) · [测试日志](../result/week16/WebW15Lab16/tests.log)。

README、sql/week16/README.md、当时的第 16 周报告、result/README.md、ROADMAP 和 team_division 已同步。AI 采用同供应商按档映射、共享额度均分、近七日均量的半天缓冲，合计建议 20 份。未指定组员，分工留待确认，未执行第 17 周补货。

文档批次 9 查询已在 SQL Server 返回 4 行。链接初查误识别旧 PowerShell 代码块，排除代码块后新增链接、git diff --check 和两份预测 Python 文件的 Ruff 检查通过。未运行其他周次全量回归。

用户确认第 16 周由肖懿负责，另两名成员复核。按既有分工核对姓名后，同步更新[分工](team_division.md)、[复核记录](../report/stage4_report.md#四第-16-周--线性回归与补货建议)和 ROADMAP。陈诗翰、阮依成的独立复现结果尚未提供。

## 第 16 周缺陷修复

用户要求以 fix 提交修复库存追溯、ZIP 导出和 NOCOUNT 误报。tests/test_week15.py 初版临时清空 PATH 引起其他 Git 测试异常，改为只拦截子进程调用。tests/test_week16.py 改用有效临时批次，消除外键对反例的干扰。隔离库 WebW15Test17 运行 python -m unittest discover -s tests -p "test_week1[56].py" -v，修复前 15 项中原有 11 项通过，4 项新反例分别暴露无 Git 调用、预测前漏检、SQL 漏检及 NOCOUNT 误判。

tools/week15_export.py 在项目根目录无 .git 时仅记文件签名。tools/train_predict.py 用归档签名、SeedManifest 和源表三方核对冻结数据，完成状态采用 OUTPUT inserted.run_id。sql/week16/verify.sql 从账号期末余额复算供应商库存。修复后 15 项通过，Ruff 检查通过。待独立解压验证。

解压测试移除 PATH 中的 Git，week15_export 和 train_predict 均退出 0，清单保留 5 个文件签名及两个空提交号。WebW15Test17 批次 29 与 WebW15Lab16 批次 9 除编号外的结果一致，三份 CSV 与归档逐字节一致。sqlcmd 默认编码读取新增中文注释时报 102，去掉该注释并在说明中指定 -f 65001，两种方式均已通过。Git 环境 15 项通过，无 Git 环境 14 项通过、仅跳过提交元数据测试，4 个 Python 文件通过 Ruff 检查与格式校验。[回归日志](../result/week16/bugfix/tests.log)。

## 2026-12-18 第 16 周复验、第 17 周闭环与阶段提交

- 阮依成要求合并第 16 周分工，检查预测实现，完成第 17 周补货闭环并整理 v3.0。新建隔离库 `WebW15V3D1218`，重建第 15 周样本，运行第 15–16 周专项，15 项通过。复验预测批次 9 的四个套餐建议为 0、8、8、4 份，与原报告一致。本次为 AI 执行复验，成员独立结论仍待提供。 [回归日志](../result/week17/WebW15V3D1218/week15_16_tests.log)
- AI 复用第 12 周入库事务，按日期和商品选择完整成功预测，把计划量写入原补货单，同步存入库存流水关联及反馈。验收脚本在安装前按预期返回 56300。首次安装在筛选索引处返回 1934，已显式设置 SQL Server 筛选索引所需的会话选项。历史样本使用显式回放，普通入口使用北京时间执行日。
- 修正选项后在原隔离批次安装成功。验收输出确认套餐 101 跳过，另三笔按批次 9 入库 900,000、960,000 和 480,000 Token。库存写入后注入的 54491 回滚了补货单、库存、流水和审计，独立失败反馈可查。较新的失败和不完整批次被排除，重复补货被拒绝。 [验收输出](../result/week17/WebW15V3D1218/checks.txt)
- 第 14 周另建库回放两轮各 14/14，专项 10 项通过。第 15 周三份重导 CSV 与原交付 SHA-256 一致。使用独立 WebW13 基线及第 14、15 周隔离库运行全量 Python 回归，160 项通过、0 跳过。 [第 14 周回放](../result/week14/WebW14V3D1218/round2/evaluation.json) · [导出清单](../result/week15/WebW15V3D1218/manifest.json) · [全量回归](../result/week17/WebW15V3D1218/full_unittest.log)
- 检查 215 个本地链接和锚点，预测文件 Ruff 检查和格式核对通过，`git diff --check` 通过。按 RunId 清理本次新建的三个复现批次，保留阶段证据。 [清理记录](../result/week17/WebW15V3D1218/cleanup.log)

- 依据第二至第四阶段分工和 SQL 验收材料起草根目录的陈诗翰课程总结。默认渲染器缺少 soffice，改用 Microsoft Word 导出临时 PDF。首次导出末段跨页，精简段落并调整行距后重导成功，目视核对 1 页，退出码 0。 [课程总结](../陈诗翰_课程总结.docx)
- 根据用户对详略的反馈，核对已打开的陈诗翰课程总结与保存版本一致后，在 WPS 中修订四段心得。临时文件跨盘替换失败，改用文档对象保存并逐段比对通过，WPS 导出 1 页，目视核对通过。

## 2026-12-31 第 17 周库存更正反例

- SQL Server LocalDB 独立批次 WebW15Fix31R 和 WebW15Fix31G 使用种子 15，均从空库准备并完成第 16 周预测。测试环境只调整实例和数据文件位置。未改原有数据库。
- 先在 R 批次用原过程运行新增的 [verify.sql](../sql/week17/verify.sql)。末日账号 21 的期末值从 911,327 调为 1,871,327，套餐 201 原建议 8 份已失效。旧过程仍返回 completed，业务库存从 100,000,000 增到 100,960,000。脚本恢复样本后按预期报 56300，sqlcmd -b 非零退出。
- 核对输入与业务写入使用同一事务。对预测及来源库存使用 HOLDLOCK，按供应商聚合，缺少末日账号记录同样拒绝。G 批次依次执行 sqlcmd -b -i sql/week17/install.sql、sql/week17/verify.sql 和 sql/week16/verify.sql 均退出 0。[验收输出](../result/week17/WebW15Fix31G/checks.txt)记录 56211、54491、56208、三笔入库及零建议跳过。再次运行 tools.week15_seed --seed 15，输入签名与原始批次一致。
- 在 R 批次单独替换过程后用三条连接复查。先占用 OpenAI 的供应商锁，让套餐 101 在核对库存后等待。第三条连接更新末日库存时触发锁超时 1222。释放供应商锁后原过程返回 skipped。再增加没有末日库存的同供应商测试账号，汇总余额未变，过程仍按 56211 拒绝。补充[专项运行说明](../sql/week17/README.md)和[测试变量](../tests/README.md)。

### 第 14 周逐题对照

- WebW14Fix31R 从空库安装两组夹具，以 week14_reader 运行两轮已批准的原始 SQL。仅在测试环境允许指定的 LocalDB 实例名。两次 tools.week14_evaluate --round 均退出 0，快照一致，执行与正确数均为 14，退化 0 题。[首轮](../result/week14/WebW14Fix31R/round1/evaluation.json) · [次轮](../result/week14/WebW14Fix31R/round2/evaluation.json)
- 对照两份生成清单、28 份响应和审批哈希、28 个表内 SQL 链接和回放行数，均匹配。Q01、Q04、Q12 原文相同。单列 Ollama 预实验 Q04、Q06、Q12 的六份候选及定向结果。补样前后数据不同，轮间比较限定于同库。[逐题记录](week14/query_review.md)保留原授权范围，未补写个人审核结论。

### 第二阶段浏览器验收

- 旧版首次登录 web_admin 后找不到“新增商品”，18 秒后超时。在[浏览器脚本](../tools/stage2_browser_e2e.py)复用 nav 等待商品目录标题及加载状态。应用页面与业务逻辑未改动。
- 旧版[对账工具](../tools/stage2_reconcile.py)限两个历史后缀。先运行[四项测试](../tests/test_stage2_reconcile.py)，新增入口尚不存在时失败。实现后 4/4 通过，默认名单、活动库、本机实例、清单和扩展表限制均已核对。
- 以新建的 WebFix31Ui 基线、环回地址和预览身份运行 Edge。主流程 42 事件、22 张图，员工流程 10 事件、11 张图，另有 7 项数量检查。stage2_reconcile.py --prepared 对账 25 项及 22 个截图哈希，四个脚本均退出 0。归档[新增商品截图](../result/stage2/WebFix31Ui/07_管理员新增商品.png)和[SQL 明细](../result/stage2/WebFix31Ui/database_reconciliation.json)。未切换 Windows 运行账户。

### 归档复现与回归

- 旧 PowerShell 和 Python 入口均找不到迁移前 ZIP。修正根目录及基准 SQL 路径，支持指定新批次和 SQL 文件目录。旧 R12 在重建的 10 视图库报 51721。现与迁移脚本一致，9 视图基线缺少客服视图，10 视图基线包含该视图，取消临时文本改写。
- [归档核验](../archive/coursework/week6/reproduction/qa_reproduction.py)默认批次通过。W6Fix31A 从 344 个原始文件开始，备份还原、迁移、R01–R12、VFY01–VFY14 及 3,763 条非权限记录核对通过，退出 0。[本次输出](../result/week6/reproduction/W6Fix31A/checks.txt) · [第一阶段报告](../archive/coursework/week4/stage_report.md)
- 完整回归首次在临时副本因截图脚本编码和临时 Git 初始化失败。保留原 BOM 后，WebW13Fix31G 运行 164 项，163 项通过，唯一异常是第 15 周临时 Git 初始化。将新增对账测试的环境替换限定在工具模块内，避免清空进程环境。随后离线复跑 73 项通过，包含前述 Git 用例，91 项需数据库。未再整批重跑。Ruff 检查和改动文件格式检查通过。

## 2026-12-31 小组贡献与协作记录整理

- 小组要求突出陈诗翰、肖懿、阮依成的技术贡献。AI 对照四个阶段的分工、历史提交、实验记录和结果表，按成员整理[技术决策与 AI 使用报告](ai使用文档.md)，将原摘要按原有顺序放入[第四阶段归档](../archive/stage4/ai_usage_notes.md)，只调整相对链接。
- [分工表](team_division.md)补充各阶段工作与套餐 102 的交接示例。按原分工和执行日志区分独立复核安排与自动复验。首次检查报告、分工表、归档共 94 个本地链接及锚点，全部可定位。
- README、第二至第四阶段报告、第一至第三阶段使用记录及结果索引增加成员贡献或交接说明，修正第二阶段资料指向。核对权限异常分支、并发压测、订单 116/117 与补货单 14 的流水。逐题复查两轮候选，28 份 SQL 均与响应和审批哈希一致。检查本次 15 份 Markdown 文件的 531 个相对链接与锚点，全部可定位。仅调整文档，未重新执行数据库实验。

## 2026-12-31 肖懿个人课程总结

- 肖懿提供个人实验心得作为行文和版式参考，要求重点回顾认识的变化。AI 按此方向起草[总结](../肖懿_课程总结.docx)，结合[第四周库存查询](../archive/coursework/week4/ai使用文档_full_history.md)和[订单完成规则](../sql/week12/order_transaction.sql)，区分上游余额、已经售出但尚未使用的额度和实际消耗。初稿用算子对比与奶茶券作类比，个人感受由肖懿本人定稿。
- 核对[同一供应商的并发压测](../archive/stage3/result/week12/WebXY1124A/stress.log)和[补货前更正库存的反例](../result/week17/WebW15Fix31G/checks.txt)。支付入口旧版 37 笔成功、83 笔死锁，调整后 120 笔成功。套餐 201 更正期末额度后，折合库存从 7 份变为 15 份，建议补货从 8 份变为 0 份。本次未重跑数据库。
- 本机没有 LibreOffice，改用 Word 只读导出工作副本。修正临时渲染脚本的参数和文本提取方式后，`render_and_diff.py` 对照两份文档，退出码 0。逐页检查两页图像，导出文本去除排版空白后与 Word 正文一致，原件未改动。
- 肖懿提出将奶茶券的结尾改为选做 TokenHub 后遇到的新问题和三人的学习收获。AI 用“付款后要不要扣库存”串起学期前后的理解。对比两版 Word，仅正文末段文字有变，重新检查两页排版。
