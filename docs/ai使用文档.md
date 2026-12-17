# 第四阶段 AI 使用文档

[第 10–13 周记录](../archive/stage3/docs/ai使用文档.md)

## 2026-12-09 第 14–15 周计划

用户要求按仓库约定生成两周执行计划。AI 读取两周任务讲解，对照现有销售统计、支付过程及建库入口，提出第 14 周固定 14 题进行两轮对照，第 15 周将讲解案例映射到 Token 套餐，以独立合成历史表复用现有销量口径，切分为 72 天训练和 18 天测试。方案已写入计划及 ROADMAP，模型调用、数据库安装、数据生成和组员复验待实施。 [执行计划](../plan/week14-15-data-analysis-plan.md)

用户审核通过并要求执行。新增两周的首批测试，先验证实现缺失时的失败；SQL Server 已运行，独立批次开始准备。模型环境变量尚未配置。两周分别进入实现，人工核对及两轮模型统计待运行。

依照已审核的第 15 周方案，AI 实现了隔离历史表与固定种子的生成程序，按官方节假日安排区分假期与调休。两个新库批次均生成 1,402 张订单、1,747 条明细和 360 条库存记录，输入签名一致。数据来源、脚本和目录见第 15 周计划。

第 15 周以支付日提取销量，按日期导出完整、训练和测试 CSV。两个批次中三份文件逐一匹配，全部 360 个商品日与源数据对账，合计 3,849 份销量，19 个零销量商品日。专项 4 项通过，组员独立复现待登记。 [第 15 周报告](../report/week15_report.md)

第 14 周使用本机 Ollama 生成两轮候选，各 14 条。AI 对首轮的转义、聚合与日期问题分类后修订提示，次轮静态发现列表错误和分组条件退化。受限身份已执行 14 条参考查询，候选执行与人工改写待人工核对。 [第 14 周报告](../report/week14_report.md)

用户要求第 14 周改由 Codex 直接生成。已更新计划、复现入口和 ROADMAP，Ollama 结果留作预实验。正式批次仍固定问题、模式和参考结果，每轮经人工复核后执行。本轮修订文档，Codex 两轮生成和验证待执行。 [执行计划](../plan/week14-15-data-analysis-plan.md)

用户要求开始执行。Codex CLI 探针所选模型不受当前账号支持，改用独立 Codex 生成上下文。生成工具增加逐题输入与原始输出归档，受限身份复验及本周七项 Python 检查通过。

独立 Codex 上下文完成正式首轮 14 条 SQL，未读取参考查询。保存输入、原始输出、SQL 和审批清单。AI 静态核对未发现需要退回的候选，评估器确认 14 条均等待人工审批。 [逐题记录](../report/week14_report.md#codex-正式批次)

用户批准首轮 14 条只读执行，Codex 代录审批并复验，14 条与参考结果一致。工作区已有的次轮预检保留在独立目录，正式次轮按修订提示使用独立 Codex 生成上下文。 [两轮对账](../report/week14_report.md#两轮对账)

正式次轮 14 条候选已归档，均通过哈希和只读语句检查。待用户复核正式次轮后执行。 [逐题 SQL](../report/week14_report.md#codex-正式批次)

用户批准第二轮 14 条。评估器以同一冻结库和受限身份执行，14 条均与参考结果一致，退化 0 题。已从评估输出截取代表性结果，并按 RunId 清理实验库，保留报告和验收记录。 [两轮对账](../report/week14_report.md#两轮对账)

用户要求修复两周交付复查发现的四处问题。第 14 周允许同一批次补齐响应后续导，原稿和改写稿均完成审核后才封存。第 15 周复现命令使用专用后缀，新清单区分基线、可复现提交和源文件签名。定向测试 12 项通过，两个数据库集成测试跳过，历史 CSV 哈希一致。 [复现与清单口径](../sql/week15/README.md)

## 2026-12-10 第 14–15 周交付检查与第 10–13 周归档

阮依成要求按两周任务讲解检查交付，并归档第 10–13 周历史材料。AI 在独立 SQL Server 批次复跑两轮已归档的查询，各 14/14 与参考结果一致。两周专项 14 项通过、0 跳过。第 15 周从空库重新导出的三份 CSV 与原交付逐字节一致。按阮依成确认，陈诗翰负责第 14、15 周，阮依成负责交付检查与第三阶段归档。 [详细日志](ai_usage_log.md) · [小组分工](team_division.md) · [第三阶段归档](../archive/stage3/README.md)

## 2026-12-10 第 14 周边界补验与数据字典归档

阮依成指出原样本缺少跨日支付和同商品同秒支付，要求补验 Q06 和 Q14。AI 先用测试确认缺口，再在独立实验库补入两笔交易。旧 Web 数据字典只在历史报告中引用，已[归档](../archive/stage3/docs/app_data_dictionary.md)。

专项回归补样前因缺少两笔交易失败，补样后 10 项全部通过。订单 116 在午夜前创建，与 117 在午夜同秒支付。Q06 将两笔都归入支付日，Q14 取编号更大的 117。正式 Codex 两轮均为 14/14。Ollama 定向复验确认修订提示后的 Q06 正确，Q04、Q12 各有一处退化。 [第 14 周报告](../report/week14_report.md#支付时间边界复验) · [对账证据](../result/week14/WebW14Time1210/evaluation.json)

## 2026-12-17 第 16 周预测与补货建议

用户要求完成第 16 周。AI 依据任务讲解选用分商品回归、留后 18 日逐日评价及独立批次事务。成员尚未复核。原开发路径在本机不存在，使用当前工作区的 main。LocalDB 无服务账号，初次建库和类型转换失败，重试触发旧证据保护。在临时构建目录将 IsLocalDB 转为 int，使用当前用户独立备份目录，不修改系统 ACL。新批次 WebW15Lab16 通过第 12 周基线构建及 week15_seed，源签名与第 15 周一致。初查 dbo.Products.product_name 无此列，核对实际字段 name 和 required_upstream_tokens。新增 tests/test_week16.py，python -m unittest discover -s tests -p test_week16.py 首轮因缺少 train_predict 模块预期失败。待实现并复验。

sql/week16/install.sql 首次安装报 8141，跨列条件改用表级 CHECK。预测日历、业务映射、批次、结果及测试明细独立于 w15。

改用表级约束后安装退出码 0。tools/train_predict.py 和 requirements.txt 增加分商品 LinearRegression、回测、库存换算、分批提交与回滚。ruff check 和第 16 周 4 项测试通过，包含提交前故障注入。待核对输出及归档。

首轮命令行批次 4 生成四条结果。新增归档对照、错误输入测试和 sql/week16/verify.sql。首轮 SQL 聚合引用外层日期报 8124，改用内层关联批次日期后查询成功。db_tools/v11/build_sandbox.py 补充已在临时库验证的 LocalDB 独立备份路径，常规实例仍使用原服务账号检查。

在 WebW15Lab16 运行 python -m unittest discover -s tests -p "test_week1[56].py" -v，11 项通过、0 跳过。第 15 周归档与 72 条实际值逐行相符。批次 8 人为注入异常，结果及回测均为 0 行。批次 9 正常，sqlcmd -b 查询通过。[核对明细](../result/week16/WebW15Lab16/checks.txt) · [测试日志](../result/week16/WebW15Lab16/tests.log)。

README、sql/week16/README.md、report/week16_report.md、result/README.md、ROADMAP 和 team_division 已同步。AI 采用同供应商按档映射、共享额度均分、近七日均量的半天缓冲，合计建议 20 份。未指定组员，分工留待确认，未执行第 17 周补货。

文档批次 9 查询已在 SQL Server 返回 4 行。链接初查误识别旧 PowerShell 代码块，排除代码块后新增链接、git diff --check 和两份预测 Python 文件的 Ruff 检查通过。未运行其他周次全量回归。

用户确认第 16 周由肖懿负责，另两名成员复核。按既有分工核对姓名后，同步更新[分工](team_division.md)、[复核记录](../report/week16_report.md#复核记录)和 ROADMAP。陈诗翰、阮依成的独立复现结果尚未提供。

## 第 16 周缺陷修复

用户要求以 fix 提交修复库存追溯、ZIP 导出和 NOCOUNT 误报。tests/test_week15.py 初版临时清空 PATH 引起其他 Git 测试异常，改为只拦截子进程调用。tests/test_week16.py 改用有效临时批次，消除外键对反例的干扰。隔离库 WebW15Test17 运行 python -m unittest discover -s tests -p "test_week1[56].py" -v，修复前 15 项中原有 11 项通过，4 项新反例分别暴露无 Git 调用、预测前漏检、SQL 漏检及 NOCOUNT 误判。

tools/week15_export.py 在项目根目录无 .git 时仅记文件签名。tools/train_predict.py 用归档签名、SeedManifest 和源表三方核对冻结数据，完成状态采用 OUTPUT inserted.run_id。sql/week16/verify.sql 从账号期末余额复算供应商库存。修复后 15 项通过，Ruff 检查通过。待独立解压验证。

解压测试移除 PATH 中的 Git，week15_export 和 train_predict 均退出 0，清单保留 5 个文件签名及两个空提交号。WebW15Test17 批次 29 与 WebW15Lab16 批次 9 除编号外的结果一致，三份 CSV 与归档逐字节一致。sqlcmd 默认编码读取新增中文注释时报 102，去掉该注释并在说明中指定 -f 65001，两种方式均已通过。Git 环境 15 项通过，无 Git 环境 14 项通过、仅跳过提交元数据测试，4 个 Python 文件通过 Ruff 检查与格式校验。[回归日志](../result/week16/bugfix/tests.log)。
