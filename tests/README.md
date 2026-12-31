# 数据库与 Web 回归测试

测试覆盖基础库、Web 业务、第 10–13 周事务与并发、第 14–16 周数据分析及第 17 周补货。历史第二阶段结果见[归档](../archive/stage2/result/README.md)。

| 测试范围 | 文件及证据 |
|---|---|
| 第10周过程、函数与 Web 接口 | `test_week10_sql.py`、`test_week10_web.py`；[40项逐例结果](../archive/stage3/result/week10/W10FinalVerify03/results.json) |
| 第11—12周触发器、查询、分类及业务事务 | `test_week11_12_sql.py`；[SQL 结果](../archive/stage3/result/week12/WebXY1124D/README.md) |
| 第13周并发与超时回滚 | `test_week13_sql.py`、[双会话执行器](../tools/week13_verify.py)；[正式验收](../archive/stage3/result/week13/WebW13Run03/README.md)、[修复复验](../archive/stage3/result/week13/WebW13Fix01/README.md)、[129项统一验收](../archive/stage3/result/week13/WebW13Final01/README.md)、[最终134项验收](../archive/stage3/result/week13/WebW13Restock2/README.md) |
| 基础业务、权限与回滚 | 登录注册、商品、订单、退款、员工管理、受限 SQL 身份、异常及证据工具等现有测试 |

按[第三阶段复现步骤](../archive/stage3/README.md#第三阶段从空库复现)新建 WebW13 隔离批次，在同一终端保留实验密码与测试环境变量。完整回归还需按下文为第 14、15 周单独建库并设置对应变量。在第 15 周种子 15 的库中按[第 16 周说明](../sql/week16/README.md)安装预测表，将 `$env:DB_LAB_WEEK16_SUFFIX` 设为 `$env:DB_LAB_WEEK15_SUFFIX`，否则会跳过 6 项数据库测试。

第 17 周另用[补货验收脚本](../sql/week17/README.md)在新装的 w17 库中运行。先确认第 16 周已有成功预测。通过条件包括期末库存变化时报 56211 并保留失败反馈，恢复样本后三笔入库合计 2,340,000 Token、零建议跳过、重复入库拒绝和故障回滚。

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m ruff check webapp tests tools
```

全量测试不应有失败、错误或跳过。第13周完整双会话现象另用 `tools/week13_verify.py` 执行；不得连接现有业务数据库。结果保存及清理按 README 对应步骤进行。

提交前的 135 项回归包含一位数订单首次及重复结算。下单重试数量另用 Edge 专项检查。安装 `requirements-qa.txt` 后运行 `.\.venv\Scripts\python.exe tools/check_order_quantity.py`。 [复验记录](../archive/stage3/result/week13/WebW13C02115943/README.md)

第 14 周使用 `test_week14.py` 检查候选 SQL 审批、结果比较、超时、行数和支付时间边界。按[第 14 周核验入口](../sql/week14/README.md)准备独立库，并将 `DB_LAB_WEEK14_DATABASE` 设为库名以运行数据库回归。第 15 周使用 `test_week15.py` 检查生成、切分和 SQL 对账。按[第 15 周复现入口](../sql/week15/README.md)生成固定种子数据，并将 `DB_LAB_WEEK15_SUFFIX` 设为该批次 RunId 以运行两项数据库测试。

## 第二阶段浏览器验收

先安装 `requirements-qa.txt` 并准备本机 Edge。使用 `tools/app_prepare.py` 的全新 Web 后缀，省略第 10–12 周扩展选项，保留建库清单。应用应连接该 18 表基线。运行脚本的终端沿用同一 `$Suffix`、`$ServerInstance`、`DB_LAB_DEMO_PASSWORD` 与实际服务端口。每次完整验收使用新的批次，避免已有账号影响注册测试。

```powershell
$env:DB_LAB_SERVER = $ServerInstance
$env:DB_LAB_APP_DATABASE = "TokenHubDB_v11_$Suffix"
$Url = 'http://127.0.0.1:5050'
.\.venv\Scripts\python.exe tools/stage2_browser_e2e.py --suffix $Suffix --url $Url
if ($LASTEXITCODE) { throw '浏览器验收失败' }
.\.venv\Scripts\python.exe tools/stage2_reconcile.py --suffix $Suffix --prepared
if ($LASTEXITCODE) { throw '浏览器结果与数据库对账失败' }
```

管理员登录后先进入商品目录，再新增商品。对账默认沿用原来的两个历史后缀。`--prepared` 要求本机 `localhost\SQLEXPRESS` 或 LocalDB、活动应用库及 `result/webapp/<Suffix>/manifest.json` 匹配，浏览器清单须已通过且指向同一库。完整输出位于 `result/stage2/<Suffix>/`。[新增商品截图](../result/stage2/WebFix31Ui/07_管理员新增商品.png) · [25 项 SQL 对账](../result/stage2/WebFix31Ui/database_reconciliation.json)
