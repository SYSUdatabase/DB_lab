# TokenHub 小组分工与个人贡献

陈诗翰负责把业务问题转成查询和可核对的数据，肖懿负责数据库写入规则、事务和预测，阮依成负责业务验收和补货流程集成。第四阶段沿用了前三阶段的表结构和业务规则，三人的工作在销量、库存和收货三个环节相接。

## 第四阶段的交接

| 负责人 | 负责的工作 | 交给下一环节的结果 |
|---|---|---|
| **陈诗翰** | 第 14 周负责 14 道题的模式说明、两轮提示与 SQL 对账。第 15 周负责按支付日提取销量、补零和按日期切分。 | [逐题核对](week14/query_review.md)记录了两轮结果。[销量集](../result/week15/WebW1509102829/quality.json)保留 19 个零销量商品日，4 个套餐各有连续 90 天，供肖懿按日回测。 |
| **肖懿** | 第 16 周负责分套餐预测、库存折算、回测及事务写回。核对期末库存和源数据签名，处理导出包缺少 Git 元数据及数据库行数反馈异常。 | [批次 9](../result/week16/WebW15Lab16/checks.txt)包含 4 条预测与 72 条回测。4 个套餐依次建议补 0、8、8、4 份，连同每份 Token 数和运行编号交给阮依成的补货流程。 |
| **阮依成** | 复查第 14、15 周交付，提出跨日与同秒支付补验，整理第三阶段归档。第 17 周负责预测筛选、收货、差额反馈、回滚验证及版本整合。 | [边界样例](../result/week14/WebW14Time1210/evaluation.json)能区分创建日和支付日。[补货记录](../result/week17/WebW15V3D1218/checks.txt)将 3 笔收货关联到预测、单据和流水，另有 1 笔零建议跳过。 |

**交接示例**　套餐 102 的预测销量是 8.7147 份，向上取整为 9 份。加 6 份安全库存、减 7 份现有库存，建议补 8 份。按每份 120,000 Token 计算，目标为 960,000 Token。该笔实际到货 900,000 Token，补货单保留原目标量，库存流水只增加实到量。可沿[销量查询](../sql/week15/feature_dataset.sql)、[预测明细](../result/week17/WebW15V3D1218/prediction.txt)和[入库反馈](../result/week17/WebW15V3D1218/checks.txt)逐项核对。

第 16 周安排陈诗翰、阮依成复核套餐映射与安全库存，并独立复现。现有[空库自动复验](../result/week17/WebW15V3D1218/week15_16_tests.log)通过了 15 项专项测试，两人的独立复现结论尚未登记。

## 前三阶段的分工

| 成员 | 需求与建库 | 规范化与 Web 应用 | 数据库编程与事务 |
|---|---|---|---|
| **陈诗翰** | 梳理角色权限和店员流程，负责建库、样例、CRUD 和查询脚本。 | 从 DDL 整理 [ER 模型](../archive/coursework/week5/er_diagram.mmd)，分析周期依赖，将重复的周期定义拆入 [UsagePeriod](../sql/v10/migration.sql)，负责 Web 数据库基础代码。 | 负责第 10 周过程与函数、第 11 周窗口查询及触发器测试结果、第 13 周[双会话并发实验](../archive/stage3/report/week13_report.md)。 |
| **肖懿** | 划定入库范围，设计样例数据的一致性规则，复核库存含义和权限。 | 组织[新环境部署](../archive/stage2/result/stage2/WebXY1105F/README.md)及受限账户验收，要求脚本检查运行条件，逐项复查[页面截图与图注](../archive/stage2/result/stage2/WebXY1106S/README.md)。 | 负责库存审计、订单完成与补货事务及 Web 接入，明确业务流水与审计表的分工，推进[并发死锁修复](../archive/stage3/result/week12/WebXY1124A/README.md)。 |
| **阮依成** | 确定 Token 中转站场景，梳理购买和使用流程，负责建库测试与阶段材料整合。 | 对照 DDL [独立复核 ER 图](../archive/coursework/week5/independent_review.md)，明确退款处理，实际使用网站发现缺少注册入口，推动顾客注册与员工停用功能。 | 负责分类层级、递归查询及事务证据核对，发现[商品分类未随修改更新](../sql/week12/test_category_maintenance.sql)，并跟进[耗尽账号补货后恢复可用](../tests/test_restock_feedback.py)。 |

[第一周分工](../archive/coursework/week1-2/team_division.md) · [第三周分工](../archive/coursework/week3/team_division.md) · [第四周安排](../archive/coursework/week4/team_division.md) · [第二阶段分工](../archive/stage2/docs/team_division_stage2.md) · [第三阶段分工](../archive/stage3/docs/team_division.md) · [成员决策与 AI 使用](ai使用文档.md)
