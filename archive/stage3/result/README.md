# 第三阶段实验结果索引（第10—13周）

本目录重点保留第三阶段各周 SQL 调用、异常、事务回滚及并发验证证据。原第5—9周结果已经归档。

| 周次 | 主要结果与证据 |
|---|---|
| 10 | [40项逐例结果](week10/W10FinalVerify03/results.json)、[全量115项与专项结果](week10/README.md) |
| 11 | [14项触发器验证](week13/WebW13Run03/test_trigger.log)、[窗口查询](week13/WebW13Run03/window_query.log) |
| 12 | [分类维护6项](week13/WebW13Run03/test_category_maintenance.log)、[递归查询](week13/WebW13Run03/recursive_query.log)、[事务14项](week13/WebW13Run03/test_transactions.log)、[受限账户验收](week12/WebXY1123R/README.md) |
| 13 | [正式批次](week13/WebW13Run03/README.md)、[修复专项复验](week13/WebW13Fix01/README.md)、[129项统一验收](week13/WebW13Final01/README.md)、[最终134项验收](week13/WebW13Restock2/README.md) |
| 提交前修复 | [135 项回归及 Edge 下单专项](week13/WebW13C02115943/README.md) |

第三阶段报告见[阶段报告](../report/stage3_report.md)，复现说明见[阶段索引](../README.md#第三阶段从空库复现)。

## 构建记录

本目录另保留第 10–13 周批次的源库日志、v1.1 构建结果和 Web 安装清单。新批次的输出仍由建库工具写入项目根目录的 `result/`。

- `source_Web*` 保存源库创建和校验日志。历史批次的重复构建日志另见[第二阶段压缩归档及校验](../../stage2/result/README.md)。
- `week6/v11/` 保存已归档批次的 v1.1 构建记录，`webapp/` 保存这些批次的 Web 安装清单和过程记录。
