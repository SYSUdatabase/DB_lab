# 数据库与 Web 回归测试

测试覆盖基础库、Web 业务、第 10–13 周事务与并发，以及第 14、15 周的数据分析流程。历史第二阶段结果见[归档](../archive/stage2/result/README.md)。

| 测试范围 | 文件及证据 |
|---|---|
| 第10周过程、函数与 Web 接口 | `test_week10_sql.py`、`test_week10_web.py`；[40项逐例结果](../archive/stage3/result/week10/W10FinalVerify03/results.json) |
| 第11—12周触发器、查询、分类及业务事务 | `test_week11_12_sql.py`；[SQL 结果](../archive/stage3/result/week12/WebXY1124D/README.md) |
| 第13周并发与超时回滚 | `test_week13_sql.py`、[双会话执行器](../tools/week13_verify.py)；[正式验收](../archive/stage3/result/week13/WebW13Run03/README.md)、[修复复验](../archive/stage3/result/week13/WebW13Fix01/README.md)、[129项统一验收](../archive/stage3/result/week13/WebW13Final01/README.md)、[最终134项验收](../archive/stage3/result/week13/WebW13Restock2/README.md) |
| 基础业务、权限与回滚 | 登录注册、商品、订单、退款、员工管理、受限 SQL 身份、异常及证据工具等现有测试 |

按[第三阶段复现步骤](../archive/stage3/README.md#第三阶段从空库复现)新建 WebW13 隔离批次，在同一终端保留实验密码与测试环境变量。完整回归还需按下文为第 14、15 周单独建库并设置对应变量。

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m ruff check webapp tests tools
```

全量测试不应有失败、错误或跳过。第13周完整双会话现象另用 `tools/week13_verify.py` 执行；不得连接现有业务数据库。结果保存及清理按 README 对应步骤进行。

提交前的 135 项回归包含一位数订单首次及重复结算。下单重试数量另用 Edge 专项检查。安装 `requirements-qa.txt` 后运行 `.\.venv\Scripts\python.exe tools/check_order_quantity.py`。 [复验记录](../archive/stage3/result/week13/WebW13C02115943/README.md)

第 14 周使用 `test_week14.py` 检查候选 SQL 审批、结果比较、超时、行数和支付时间边界。按[第 14 周核验入口](../sql/week14/README.md)准备独立库，并将 `DB_LAB_WEEK14_DATABASE` 设为库名以运行数据库回归。第 15 周使用 `test_week15.py` 检查生成、切分和 SQL 对账。按[第 15 周复现入口](../sql/week15/README.md)生成固定种子数据，并将 `DB_LAB_WEEK15_SUFFIX` 设为该批次 RunId 以运行两项数据库测试。
