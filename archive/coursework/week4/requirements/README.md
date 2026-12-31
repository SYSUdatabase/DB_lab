# 第四周任务书与交付映射

[第四周任务讲解.docx](week4.docx) 复制自用户提供的下载目录原件。只将其中课程要求作为实验核对依据。未修改任务书内容。

| 原始要求 | 当前交付 |
|---|---|
| 多表连接回答业务问题 | [query.sql](../../../../sql/v01/query.sql)，Q01～Q12 |
| 聚合、GROUP BY、HAVING、必要子查询 | Q02～Q05、Q07、Q10～Q12 |
| 创建并查询不同统计视图 | [view.sql](../../../../sql/v01/view.sql)，四经营视图及权限用途视图 |
| 主码、外码、UNIQUE、CHECK、DEFAULT、NULL | [DDL](../../../../sql/v01/01_create_tables.sql)、[constraint.sql](../../../../sql/v01/constraint.sql)，合法/非法用例 |
| 按第一周角色最小授权、越权测试 | [role.sql](../../../../sql/v01/role.sql)、[角色流程](../role_workflow.md) |
| 从空库复现 | [README](../README_combined_before_stage2.md)、[run_v01.ps1](../../../../tools/run_v01.ps1) |
| 成功建库、CRUD、正常/非法/越权、查询与视图截图 | [result](../../../evidence/stage1-legacy/result_README_before_stage2.md) |
| 设计思路、实验过程、实验总结与键设计理由 | [阶段报告](../stage_report.md) |
| AI 建议、人工修改、验证结论与分工 | [AI 日志](../ai_usage_log.md)、[分工](../team_division.md) |
| 之前每周任务中的要求也要包含 | [历史周次材料](../../../README.md)，根 README 与阶段报告整合核心结论 |

任务书没有指定必须三库复现、特定查询/用例数量或 DOCX/PDF 报告格式。两库签名和反例回归是本项目增强验收。第二名成员独立复现属于团队自定复核，不伪称教师硬性条款或已完成。

第一周角色允许会员下单/支付/改资料及店员退款，当前阶段仅提供相应只读或受限队列能力；差异在角色流程和阶段报告中说明，后续以校验身份与事务一致性的存储过程实现，不直接开放任意基表写权限。


## 第五周任务书要求与交付映射（ch6 ER）

依据用户提供的《第五周任务讲解.docx》（未复制/改写任务书原件）。第五周先对既有 v0.1 分析，不直接实施第六周的数据库结构调整。

| 第五周作业 | 当前交付 |
|---|---|
| ER 图可编辑源文件 + 清晰导出图 | [源图 mmd](../../week5/er_diagram.mmd)、[SVG](../../week5/er_diagram.svg)、[PNG](../../week5/er_diagram.png) |
| 核心实体、属性、主码、候选码、外码；命名与字典一致 | [14 表数据字典](../../week5/data_dictionary.md) |
| 基数与参与约束，业务规则/联系映射及对应实现 | [17 FK 与规则清单](../../week5/business_rules_mapping.md) |
| v0.1 问题、业务证据、影响、改进方向和保留理由 | [问题与保留清单](../../week5/v01_issues.md) |
| 设计说明及多商品订单、会员/散客购买、库存查询验证 | [设计与演示记录](../../week5/design_validation.md)、[只读 SQL 和真实输出](../../../stage2/result/week5/README.md) |

图表、静态检查和本周只读查询已完成；小组业务分歧及第二名组员独立复核仍待确认，不能标作完成。第六周才制作迁移脚本。

## 第六周 ch7 函数依赖与规范化（2026-10-14）

| 本周要求 | 实际交付 |
|---|---|
| FD、全部候选码、1NF/2NF/3NF、三类更新异常 | [14 表逐项分析](../../week6/dependency_normalization.md) |
| 目标设计、保留和拆分理由、无损连接和依赖保持 | [重构决策](../../week6/redesign_decisions.md)、[v1.0 数据字典](../../week6/data_dictionary_v10.md) |
| `migration.sql` + 实际副本迁移日志 | [迁移脚本](../../../../sql/v10/migration.sql)、[迁移结果](../../../stage2/result/week6/README.md) |
| `regression.sql` + 原业务统计/合法性/权限回归 | [回归脚本](../../../../sql/v10/regression.sql)、[执行日志索引](../../../stage2/result/week6/README.md) |
| README、报告、ER 和 AI 使用文档 | [第六周交付入口](../../week6/README.md)、[报告素材](../../week6/report_material.md)、[可编辑 v1.0 ER](../../week6/er_diagram_v10.mmd)、[AI 使用记录](../../../stage2/docs/ai使用文档_stage2.md) |

**结果边界**：周期拆分和结构/角色回归已完成，但选用的 v0.1_A 源库原本存在 VFY12/VFY13 历史异常，因此不能把旧数据时间线完整性登记为全部通过。

## 第五周设计问题的后续修复

已在独立的 v1.1 副本对部分可确定的约束实施前向修复，并执行新增正反例与 v1.0 核心回归，详见 [I01–I10 最新状态](../../week6/v11/README.md)。未决散客、同单重复商品、库存必需性、系统补货身份及原历史数据缺陷未被擅自改成已解决。

## 用户确认的第五周业务取舍（2026-10-14）

I02 同商品合并数量、I03 必须先建 Users、I04 账号必配 Inventory、I07 manual/system 创建人规则已在独立 v1.1 副本实施并通过正反例。具体结构、可编辑 ER、兼容性及执行日志见 [v1.1 数据字典和验收](../../week6/v11/data_dictionary_v11.md)。第六周的原始规范化 v1.0 验证结果未被覆盖。

## 第7–9周应用与第二阶段整合

依据[用户任务书](week7-9.docx)；应用课程版本v1.0采用内部v1.1业务结构。任务书的通用下单扣库存例子映射为本项目下单保存快照、支付到账、调用扣上游库存；用户已明确批准此业务语义。

| 要求 | 交付 |
|---|---|
| Web框架、页面→业务→DAO→SQL Server | webapp/；[结构和运行手册](../../../../docs/webapp.md) |
| 登录、商品/库存/订单/明细操作 | 顾客/店员/管理员页面与/api/v1资源接口 |
| 参数绑定、连接/事务管理 | webapp/dao.py；SQL应用过程复用旧交易边界 |
| 角色界面、后端与数据库限制 | services策略、SQL会话验证及app_runtime指定过程权限 |
| 统一异常、脱敏反馈与日志 | webapp/errors.py、统一HTTP边界、请求编号日志 |
| 集成与异常、事务、并发测试 | tests/test_app_sql.py、test_app_faults.py、test_web_integration.py、test_webapp.py；[证据](../../../../result/webapp/README.md) |
| 完整第5–9周成果与报告 | [第二阶段报告](../../../stage2/report/stage2_report.md)、第5/6周原材料及迁移/回归原脚本 |
| README、复现、AI日志和分工 | 根README、应用手册、现有AI文档和team_division增量 |

原作业截止要求为第10周周二23:59；仓库没有课程开课日，不据当前日期推算日历截止日。普通Windows账户部署和组员独立复现仍需实际执行后登记。
