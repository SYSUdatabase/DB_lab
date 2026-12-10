# TokenHub v2.0：第三阶段（第10—13周）数据库编程与事务处理

本阶段提交包括**第10周存储过程与函数、第11周触发器与窗口查询、第12周递归查询和业务事务、第13周并发控制**。交付版本为 v2.0，仍使用内部 v1.1 基础库和周次增量，数据库名称继续使用 `TokenHubDB_v11_<RunId>`。见[第三阶段报告](report/stage3_report.md)。

> **重要**：新建第三阶段数据库时必须使用 `--with-week10 --with-week11 --with-week12`，否则只会安装基础业务对象，缺少第10—12周扩展。

## 第三阶段成果与证据

| 周次 | SQL与业务成果 | 提交及核验材料 |
|---|---|---|
| **10** | 销售统计、库存调整存储过程；补货量、销售汇总、折扣函数；库存校正记录表 | [procedure.sql](../../sql/week10/procedure.sql)、[function.sql](../../sql/week10/function.sql)、[报告](report/week10_report.md)、[40项逐例验证](result/week10/W10FinalVerify03/results.json) |
| **11** | 库存审计和订单完成规则触发器；排名、累计值、移动平均三种窗口查询 | [trigger.sql](../../sql/week11/trigger.sql)、[window_query.sql](../../sql/week11/window_query.sql)、[报告](report/week11_report.md) |
| **12** | 递归分类及商品分类自动维护；订单完成、补货入库事务；提交、回滚和重复调用验证 | [recursive_query.sql](../../sql/week12/recursive_query.sql)、[事务测试](../../sql/week12/test_transactions.sql)、[报告](report/week12_report.md) |
| **13** | 写入等待、读取隔离级别对照、反序死锁与同序更新、订单并发竞购 | [双会话脚本](../../sql/week13/README.md)、[第13周报告](report/week13_report.md) |

第10周专项验证 **40项通过**。第12周隔离验收批次 `WebXY1124D` 中，商品分类维护 **6/6**、第11周触发器 **14/14**、第12周事务 **14/14**，全量 Python **126项通过、0跳过**；[原始验收记录](result/week12/WebXY1124D/README.md)。
第13周正式批次 `WebW13Run03` 完成全量 Python **126 项通过、0 跳过**，并验证双会话等待、隔离、死锁与竞购；后续 `WebW13Fix01` 完成新增专项3/3、并发实验和事务14/14复验。见[正式验收](result/week13/WebW13Run03/README.md)及[审查修复复验](result/week13/WebW13Fix01/README.md)。最终批次 **WebW13Final01** 从空库安装当前完整版本，统一运行 **129项 Python 测试全部通过、0跳过**，5类并发场景、触发器14/14、事务14/14、分类维护6/6及 Ruff 检查均通过；见[统一复验](result/week13/WebW13Final01/README.md)。第13周后业务复查修复了上游额度耗尽账号补货后的状态恢复和 Web 错误提示，补货修复批次 **WebW13Restock2** 从空库构建并完成 **134项全量测试、0跳过**，5类并发场景、触发器14/14、事务14/14、分类6/6及 Ruff 均通过；见[最终验收](result/week13/WebW13Restock2/README.md)。

[第三阶段组内分工](docs/team_division.md) · [AI使用文档](docs/ai使用文档.md) · [AI详细日志](docs/ai_usage_log.md)

提交前复查修复了下单失败后重试误用旧数量，以及一位数订单退款无法模拟结算。新批次从空库运行 135 项回归全部通过、0 跳过，Edge 下单专项 7 项通过。 [提交前复验](result/week13/WebW13C02115943/README.md)

## 第10周对象及人工核验

第10周在已有Web业务基础上安装增量，数据库为19张表、26条可信外键。SQL过程/函数说明与SELECT例子见[第10周SQL](../../sql/week10/README.md)，结构模型见[第10周ER](report/er_diagram_week10.png)。

首次准备在原项目根目录执行，`WebW10Your01`须换为未使用的后缀。

```powershell
# 在项目根目录运行
$env:DB_LAB_DEMO_PASSWORD = Read-Host '设置本轮实验密码'
.\.venv\Scripts\python.exe tools/app_prepare.py --suffix WebW10Your01 --with-week10
```

新建的第10周库会在基础业务库上安装对应的存储过程、函数和库存校正记录。

每次人工核验前，在终端A选择已准备的数据库并启动。

```powershell
# 在项目根目录运行
if (Get-NetTCPConnection -LocalPort 5050 -State Listen -ErrorAction SilentlyContinue) {
    throw '5050已有监听，请先核对对应服务'
}
$env:DB_LAB_APP_DATABASE = 'TokenHubDB_v11_WebW10Your01'
$env:DB_LAB_PREVIEW = '1'
$env:DB_LAB_PORT = '5050'
$env:DB_LAB_SECRET = [Guid]::NewGuid().ToString('N') + [Guid]::NewGuid().ToString('N')
.\.venv\Scripts\python.exe -m webapp
```

终端B检查HTTP就绪，然后访问 `http://127.0.0.1:5050/`。再次启动时使用已有数据库，准备脚本用于新批次构建。

```powershell
$homeResponse = Invoke-WebRequest 'http://127.0.0.1:5050/' -UseBasicParsing
if ($homeResponse.StatusCode -ne 200) { throw '首页尚未就绪' }
$catalog = Invoke-RestMethod 'http://127.0.0.1:5050/api/v1/products'
if ($catalog.code -ne 'OK') { throw '商品接口检查失败' }
```

| 身份 | 操作 | 预期 |
|---|---|---|
| 游客 | 浏览商品，直接访问销售统计API | 商品可读，统计401 |
| 管理员web_admin | 建Other商品P，价格200，套餐Token取未使用且能被4整除的T，每套餐上游消耗100 | 记录P与T，商品创建成功 |
| 管理员 | 建Other上游账号A，总额度1000、安全阈值200、有效期为将来；从库存校正记录新建+300，原因必填 | 可用量1300，总额度1300，记录操作编号与键 |
| 管理员 | 同一校正表单点击“重试原校正请求” | 返回同一记录，额度仍1300；新增调整使用“新建校正操作” |
| 店员web_staff | 销售统计选择起止日；补货任务计算P/A建议，最低2000、目标3000 | 统计可查，建议1700；管理员校正入口不可用，直接API403 |
| 店员 | 按建议创建任务，实际完成填写100 | 创建时库存1300，完成后1400，按实际量增加 |
| 新注册顾客 | 注册并登录新顾客，以P创建一件订单，打开详情 | 原价200、优惠10、成交190，规则amount-v1；草稿改数量会由SQL重算 |
| 顾客 | 支付、消费T/4、申请退款 | 发放T、消费T/4、回收3T/4，应退142.50；记录中途余额 |
| 顾客 | 重复退款；直接访问销售或库存校正API | 退款返回已有项，越权403 |
| 管理员 | 查看销售统计和退款账本，登记模拟结算 | 本商品销量1、成交190，退款后仍保留成交额；应退款142.50 |

顾客使用全新账户可使FIFO批次和上述数量一致。调用账号由服务端选择，库存扣减应按调用记录的account_id核对。角色和接口权限继续由第三阶段回归及人工核验确认。

金额阶梯为满100元优惠5%、满500元优惠10%，每行四舍五入至分，订单金额取折后明细之和。销售日期含首尾两天，按paid_at统计，成交额包含后续退款订单。

核验结束后先保存对象编号、金额、截图和请求编号，在页面退出登录。回到终端A按Ctrl+C并等待提示符返回，再在终端B确认端口释放。

```powershell
if (Get-NetTCPConnection -LocalPort 5050 -State Listen -ErrorAction SilentlyContinue) {
    throw 'Web服务尚未关闭，请核对终端A进程'
}
'5050端口已释放'
```

普通Windows账户部署与计划任务启停沿用[应用手册](../../docs/webapp.md)。第10周受限SQL用户模拟测试已覆盖，普通Windows身份执行新增入口的验收状态见[运行权限记录](result/week10/WebW10Final03/runtime_preflight.json)。

完整测试使用专用隔离库，配置对应的DB_LAB_APP_DATABASE、DB_LAB_WEEK10_DATABASE、DB_LAB_TEST_DATABASE及实验密码后执行。

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe tools/week10_verify.py --database $env:DB_LAB_WEEK10_DATABASE --run-id W10YourVerify01
```

浏览器验收和ER重导需要额外QA依赖。

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-qa.txt
.\.venv\Scripts\python.exe tools/week10_browser.py --url 'http://127.0.0.1:5050' --evidence result/week10/YourNewRun/browser
.\.venv\Scripts\python.exe archive/stage3/report/render_week10_er.py
```

## 第11—12周增量与验证

第11、12周增量依次装在第10周之后，新库一次构建：

```powershell
$env:DB_LAB_DEMO_PASSWORD = Read-Host '设置本轮实验密码'
.\.venv\Scripts\python.exe tools/app_prepare.py --suffix WebW12Your01 --with-week10 --with-week11 --with-week12
```

`WebW12Your01` 须换为未使用的后缀。建库后按 [第11周 SQL](../../sql/week11/README.md) 与 [第12周 SQL](../../sql/week12/README.md) 的命令运行测试脚本和只读查询；`test_category_maintenance.sql` 使用事务内临时商品并回滚，`test_transactions.sql` 会写入新的测试商品、订单和补货单，因此所有写入测试只在专用实验库上运行。全量 Python 测试另设 `DB_LAB_WEEK12_DATABASE` 指向同一 v1.1 库，其余变量同第10周。用完按下文“每次复现后的清理”删除本批次。

## 两项业务事务的完整流程

- **订单完成：** Web `orders.pay` → `app.[Execute]` → `dbo.usp_W6_PayPendingOrder` → `w12.usp_CompleteOrder`。在事务内锁定待支付订单和明细，验证买家、商品数量、金额与折扣快照；按供应商名称升序获取共用事务锁，锁定余额与上游账号，检查可售额度；增加顾客余额、更新订单为 paid、发放 Token 批次。订单完成规则触发器在同一事务内再次核验。任何一步失败均整体回滚；重复完成返回53131，可售不足返回53132。支付占用可售额度，物理库存于顾客实际调用时扣减。
- **补货入库：** Web `restocks.complete` → `app.[Execute]` → `dbo.usp_W6_RestockAccount` → `w12.usp_ReceiveRestock`。锁定补货单、检查状态与实际到货量，取得对应供应商事务锁，锁定上游账号与库存；同时增加总额度及当前库存，未到期且有效期已开始的 depleted 账号恢复 active，suspended 及到期账号不自动激活，写 InventoryLog、触发 InventoryAudit，最后更新单据为 completed，保存实际量与入库时间。核对库存=总额度−已用后提交；失败整体回滚，重复入库返回53311。
- **事务边界：** Web 入口持有外层事务，内层提交不提前释放外层锁。两个事务均由 SQL Server 执行，异常时统一回滚。直接 SQL 测试通过会话故障点分别注入54490、54491，验证已写入的余额或库存、流水、审计及单据状态均恢复。

实现及调用：[订单事务](../../sql/week12/order_transaction.sql)、[补货事务](../../sql/week12/restock_transaction.sql)、[第13周共用锁](../../sql/week13/provider_lock.sql)、[事务与故障注入结果](result/week13/WebW13Final01/test_transactions.log)。

## 双会话操作顺序

在独立实验库打开 A、B 和观察窗口，先执行 `sql/week13/init.sql`，A/B 分别执行 `session.sql` 确认 SPID、隔离级别和 RCSI；每次只选中对应脚本中的一个步骤执行，发生阻塞后用 `observe.sql` 采集锁与等待关系。

| 实验 | A/B 执行顺序 | 预期结果 |
|---|---|---|
| 写等待 | A1 扣P×2 → B1 请求补货 → 观察 → A2提交；重置后改为A2回滚 | P=13或15，核对订单和补货状态 |
| 脏读 | A1 未提交补货 → B1_ru读取 → A2回滚；重置后以B1_rc、B1_locking_rc对照 | RU读15；锁式RC等待后读10 |
| 不可重复读 | A1_rc读10 → B1提交 → A2再次读；重置后 A1_rr → B1等待 → A2读10并提交 | RC读10、15；RR读10、10 |
| 死锁 | A1锁P → B1_reverse锁Q → A2等待Q → B2_reverse请求P | 1205，失败事务回滚 |
| 同序改进 | A1锁P → B1_ordered等待P → A2更新Q并提交 | 两边均提交，P=13、Q=11 |
| 实际竞购 | 准备两个不同P×6订单 → A完成但不提交 → B完成并等待 → A提交 | 一单成功，另一单53132，可售余量4份 |

每轮执行 `state.sql` 核对结果，确认两边事务计数为0，执行 `reset.sql` 后开始下一轮；实验结束恢复隔离设置，清理独立批次。脚本链接、各步骤和实际竞购夹具见[第13周完整操作说明](../../sql/week13/README.md)。

## 第三阶段从空库复现

运行要求：Windows、Python 3.11+、SQL Server Express、ODBC Driver 18、PowerShell、`sqlcmd`；建库账号须有创建及备份还原实验库的权限。以下命令均在仓库根目录运行，用**从未使用的新后缀**创建隔离实验库。

```powershell
if (-not (Test-Path .venv/Scripts/python.exe)) { python -m venv .venv }
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

$ServerInstance = 'localhost\SQLEXPRESS'
$Suffix = 'WebW13' + (Get-Date -Format 'ddHHmmss')
$env:DB_LAB_DEMO_PASSWORD = Read-Host '设置本轮实验密码（12—72 UTF-8 字节）'
.\.venv\Scripts\python.exe tools/app_prepare.py --server $ServerInstance --suffix $Suffix --with-week10 --with-week11 --with-week12
if ($LASTEXITCODE -ne 0) { throw '第10—12周数据库准备失败' }

$env:DB_LAB_SERVER = $ServerInstance
$env:DB_LAB_TEST_SERVER = $ServerInstance
$env:DB_LAB_TEST_DATABASE = "TokenHubDB_v01_$Suffix"
$env:DB_LAB_APP_DATABASE = "TokenHubDB_v11_$Suffix"
$env:DB_LAB_WEEK10_DATABASE = $env:DB_LAB_APP_DATABASE
$env:DB_LAB_WEEK12_DATABASE = $env:DB_LAB_APP_DATABASE
$env:DB_LAB_WEEK13_DATABASE = $env:DB_LAB_APP_DATABASE
$env:DB_LAB_PREVIEW = '1'
$env:DB_LAB_SECRET = [Guid]::NewGuid().ToString('N') + [Guid]::NewGuid().ToString('N')
```

建库后按各周 [第10周](../../sql/week10/README.md)、[第11周](../../sql/week11/README.md)、[第12周](../../sql/week12/README.md) 的调用与测试说明运行。数据库测试会修改实验数据，**只在本轮隔离库运行**：

```powershell
sqlcmd -S $ServerInstance -d $env:DB_LAB_APP_DATABASE -E -C -b -f 65001 -i sql/week11/test_trigger.sql
sqlcmd -S $ServerInstance -d $env:DB_LAB_APP_DATABASE -E -C -b -f 65001 -i sql/week11/window_query.sql
sqlcmd -S $ServerInstance -d $env:DB_LAB_APP_DATABASE -E -C -b -f 65001 -i sql/week12/recursive_query.sql
sqlcmd -S $ServerInstance -d $env:DB_LAB_APP_DATABASE -E -C -b -f 65001 -i sql/week12/test_transactions.sql
sqlcmd -S $ServerInstance -d $env:DB_LAB_APP_DATABASE -E -C -b -f 65001 -i sql/week12/test_category_maintenance.sql
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

需要核验第13周时，在启动 Web 前运行双会话工具，或按[手工步骤](../../sql/week13/README.md)在 SSMS 分别执行 A/B 段。若只做现象实验，手动检查用的 P/Q 为简化库存；自动核验还会运行实际支付、补货和两笔订单竞购。手工与自动的完整业务竞争各使用独立批次。

```powershell
.\.venv\Scripts\python.exe tools/week13_verify.py --server $ServerInstance --suffix $Suffix
if ($LASTEXITCODE -ne 0) { throw '第13周并发核验失败，请检查本轮证据' }
```

自动核验输出 `result/week13/<RunId>/concurrency.jsonl`。清理后若需留存实验依据，选择 `-KeepEvidence`；第13周独立证据目录不属于通用复现清理脚本的删除范围。

要展示第10周 Web 销售统计、补货建议及库存校正，以及第12周的订单完成和补货入库，可在同一环境启动：

```powershell
.\.venv\Scripts\python.exe -m webapp
```

浏览器访问 <http://127.0.0.1:5050/>。结束后在运行 Web 的终端按 Ctrl+C，按文末“每次复现后的清理”删除本批次数据库及备份。浏览器自动验收和 ER 图重绘的可选环境依赖为 `requirements-qa.txt`。

## 归档目录

- [第三阶段报告](report/stage3_report.md)
- [小组分工](docs/team_division.md)
- [Web 应用数据字典增量](docs/app_data_dictionary.md)
- [执行记录](ROADMAP.md)
- [第 10 周计划](plan/week10-procedures-functions-plan.md) · [第 13 周计划](plan/week13-concurrency-plan.md)
- [结果索引](result/README.md)
- [共享清理步骤](../../README.md#每次复现后的清理按-runid)

本目录汇集第 10–13 周报告、过程记录和历史验收结果。复现实验时，从项目根目录运行 SQL 安装和测试命令。
