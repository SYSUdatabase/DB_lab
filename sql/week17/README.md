# 第 17 周预测补货复现

按[第 15 周](../week15/README.md)建新 WebW15 库并导出数据，再按[第 16 周](../week16/README.md)安装预测表、运行 `train_predict.py` 并核对四个套餐的预测。以下命令在仓库根目录和同一个 PowerShell 窗口执行，沿用 `$ServerInstance` 和 `$db`。

```powershell
sqlcmd -S $ServerInstance -E -C -b -f 65001 -d $db -v "DatabaseName=$db" -i sql/week17/install.sql
if ($LASTEXITCODE) { throw '第 17 周安装失败' }
sqlcmd -S $ServerInstance -E -C -b -f 65001 -d $db -W -w 2048 -s "|" -i sql/week17/verify.sql
if ($LASTEXITCODE) { throw '补货闭环检查失败' }
```

`verify.sql` 只在新隔离库执行。它先临时更正账号 21 的训练末日期末库存，验证套餐 201 的旧建议被拒绝，再恢复样本、执行三笔入库。它还检查过期预测、供应商不匹配、差额缺少原因、零建议、重复补货及库存写入后的故障回滚。完整重跑使用新后缀。 [验收脚本](verify.sql) · [回归结果](../../result/week17/WebW15Fix31G/checks.txt)

## 补货入口

`w17.usp_RestockFromPrediction` 接收合成套餐编号、上游账号、经办员工和实际收货 Token 数。正常调用按北京时间取当天预测。SQL 按运行完成时间和运行编号降序选最新的完整成功批次，核对数据版本、商品映射、预测和回测。预测套餐的供应商须与入库账号一致。

开单或记录零建议前，过程按该批次的 `train_end` 汇总每个供应商在 `w15.InventoryDaily` 的期末额度，逐项比对 `w16.prediction_result.provider_close`。核对时的读锁保持到事务结束。任何账号缺少当日记录或供应商余额不符，整批拒绝，返回 56211 并保留失败反馈。此时先按[第 16 周要求](../week16/README.md)核对冻结源表和签名，恢复有效样本后重新预测，避免用更早的批次绕过库存检查。

固定样本预测日为 2026-12-09。隔离库回放传入该日期并启用 `@replay=1`。例如在新库中回放套餐 102，账号和员工从本轮基线查得。

```sql
DECLARE @account int=(SELECT account_id FROM dbo.UpstreamAccount WHERE account_name='Web OpenAI');
DECLARE @employee int=(SELECT employee_id FROM dbo.Employees WHERE account='web_admin');
EXEC w17.usp_RestockFromPrediction
    @product_id=102, @account_id=@account, @employee_id=@employee,
    @actual_tokens=900000, @forecast_date='20261209',
    @difference_reason=N'部分到货', @replay=1;
```

目标量由预测建议份数乘以每份上游 Token 得到。正建议须提供正数收货量，有差异时填写原因。零建议只记录跳过。过程调用第 12 周入库事务，并在同一事务写入成功反馈。失败时先回滚业务写入，再保存失败反馈并返回原错误。客户端使用自动提交连接，过程负责事务边界。同一预测日、同一商品只允许成功补货一次。

## 回读

```sql
SELECT f.forecast_date,f.run_id,f.product_id,p.predicted_sales,
       f.suggested_units,f.suggested_tokens,f.actual_tokens,f.stock_before,f.stock_after,
       t.status AS task_status,l.change_amount,f.status,f.reason,f.executed_at
FROM w17.restock_feedback f
LEFT JOIN w16.prediction_result p ON p.run_id=f.run_id AND p.product_id=f.product_id
LEFT JOIN dbo.RestockTask t ON t.task_id=f.task_id
LEFT JOIN dbo.InventoryLog l ON l.log_id=f.log_id
ORDER BY f.feedback_id;
```

[过程源文件](restock_transaction.sql) · [阶段报告](../../report/stage4_report.md) · [按 RunId 清理](../../README.md#每次复现后的清理按-runid)
