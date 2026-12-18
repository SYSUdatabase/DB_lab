# 第 16 周预测复现

在仓库根目录使用 PowerShell。已建好的本机实验库可以直接查询和再次预测。

```powershell
$ServerInstance = '(localdb)\DBLabWeek16'
$Suffix = 'WebW15Lab16'
$db = "TokenHubDB_v11_$Suffix"
sqlcmd -S $ServerInstance -E -C -b -f 65001 -d $db -W -w 2048 -s "|" -i sql/week16/verify.sql
```

## 新库准备

从空库开始时，按[第 15 周安装命令](../week15/README.md)创建新 WebW15 批次并运行到 week15_export 完成，保留同一窗口的 ServerInstance、Suffix 和 db 变量。使用种子 15 和本项目当前 requirements.txt。若选择 LocalDB，可先用 `SqlLocalDB create DBLab16New -s` 创建独立实例，将第 15 周命令的 ServerInstance 改为 `(localdb)\DBLab16New`。已有第 15 周基线的环境需补装 scikit-learn。

预测前会在 SERIALIZABLE 事务内核对第 15 周归档、SeedManifest 和全部冻结源表的 SHA-256，包含最后一天的期末库存。即使 CSV 未变，源表变动也会导致预测失败。请使用原种子生成的独立库，避免预测期间写入。旧版已安装的 w16 表无需迁移。

仅在新批次首次安装时执行以下命令。安装脚本拒绝覆盖已有 w16。

```powershell
sqlcmd -S $ServerInstance -E -C -b -f 65001 -d $db -v "DatabaseName=$db" -i sql/week16/install.sql
if ($LASTEXITCODE) { throw '第 16 周安装失败' }
```

## 预测与检查

```powershell
.\.venv\Scripts\python.exe -m tools.train_predict --server $ServerInstance --suffix $Suffix
if ($LASTEXITCODE) { throw '预测失败，检查 w16.prediction_run' }
sqlcmd -S $ServerInstance -E -C -b -f 65001 -d $db -W -w 2048 -s "|" -i sql/week16/verify.sql
if ($LASTEXITCODE) { throw '批次核对失败' }
```

[核验脚本](verify.sql)展示运行历史、最新成功批次的换算、误差和逐日预测。每次预测产生新批次。按指定批次查看商品与建议可执行以下 SQL，将 9 换成目标编号。

```sql
SELECT r.run_id,r.forecast_date,r.dataset_sha256,p.product_name,
       d.raw_prediction,d.predicted_sales,d.rounded_sales,d.current_stock,
       d.safety_stock,d.suggested_restock,d.suggested_restock*d.tokens_per_unit AS suggested_tokens
FROM w16.prediction_run r
JOIN w16.prediction_result d ON d.run_id=r.run_id
JOIN w15.Products p ON p.product_id=d.product_id
WHERE r.status='success' AND r.run_id=9
ORDER BY d.product_id;
```

## 专项测试

仅针对隔离实验库执行。测试会新增五个成功批次和一个故意失败的批次，用于验证回滚。支付边界和期末库存漂移用例在事务内修改样本并回滚，测试期间避免并行预测。

```powershell
$env:DB_LAB_TEST_SERVER = $ServerInstance
$env:DB_LAB_WEEK15_SUFFIX = $Suffix
$env:DB_LAB_WEEK16_SUFFIX = $Suffix
.\.venv\Scripts\python.exe -m unittest discover -s tests -p 'test_week1[56].py' -v
if ($LASTEXITCODE) { throw '专项测试失败' }
```

[第 16 周报告与假设](../../report/stage4_report.md#四第-16-周--线性回归与补货建议) · [数据库回读](../../result/week16/WebW15Lab16/checks.txt)
