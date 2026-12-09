# 第 14 周模式上下文

本批次使用 SQL Server Express x64 17.0.1000.7，兼容级别 170，使用 T-SQL。时间戳为 Asia/Shanghai 本地时间。以下视图为问题允许访问的全部业务对象。

| 对象与源表 | 列、类型和含义 |
|---|---|
| `w14.Products` ← `dbo.Products` | `product_id int` 商品主键，`name nvarchar(100)` 唯一套餐名，`price decimal(10,2)` 当前单价（元），`model_provider varchar(50)` 供应商（OpenAI、Claude、Gemini、Other），`token_amount int` 每份客户 Token，`status varchar(20)` 商品状态（active、inactive、discontinued）。 |
| `w14.Orders` ← `dbo.Orders` | `order_id int` 订单主键，`status varchar(20)` 订单状态（pending、paid、cancelled、refunded、partially_refunded），`created_at datetime2(0)` 创建时间，`paid_at datetime2(0)` 支付时间。待支付或取消订单的支付时间为空。 |
| `w14.OrderDetails` ← `dbo.OrderDetails` | `detail_id int` 明细主键，`order_id int` 订单外键，`product_id int` 商品外键，`quantity int` 套餐份数，`subtotal decimal(10,2)` 该行在订单中保存的折后成交小计（元）。同一订单、同一商品至多 1 行。 |
| `w14.UpstreamAccount` ← `dbo.UpstreamAccount` | `account_id int` 账号主键，`provider varchar(50)` 供应商，`safety_threshold bigint` 预警阈值（上游 Token），`status varchar(20)` 账号状态（active、suspended、depleted、expired），`created_at datetime2(0)` 创建时间，`expires_at datetime2(0)` 到期时间，空值表示无到期时间。 |
| `w14.Inventory` ← `dbo.Inventory` | `account_id int` 唯一的账号外键，`current_quota bigint` 查询快照中的可用上游 Token。 |
| `w14.TokenUsageLogs` ← `dbo.TokenUsageLogs` | `log_id int` 调用主键，`account_id int` 实际使用的上游账号外键，`tokens_used int` 客户 Token 量，`upstream_tokens_consumed int` 上游 Token 量，`used_at datetime2(0)` 调用时间。 |
| `w14.RefundLedger` ← `dbo.RefundLedger` | `order_id int` 同时是主键和订单外键，`requested_at datetime2(0)` 退款申请时间，`refund_amount decimal(10,2)` 应退款金额（元），`payout_state varchar(24)` 当前结算状态（awaiting_transfer、settled）。 |

各列除明确说明外均非空。每个订单有零到多条明细，每个商品可出现在多条明细，每个订单至多有一条退款记录。每个上游账号至多有一条库存记录，可以有多条使用记录。产品的 `model_provider` 和上游账号的 `provider` 是供应商分类。

在售表示商品状态为 active。成交按支付时间确认，包含 paid、refunded 和 partially_refunded 状态。成交份数是明细购买数量，原成交额是明细小计，后续退款另行统计。当前库存是固定批次快照，Q08 的历史参考时点用于判断账号创建和到期边界。有效账号状态为 active，且已创建、尚未到期。退款状态使用查询时保存的状态。

脱敏样例形态为 `(product_id=1, model_provider='OpenAI', price=3.90, token_amount=50000, status='active')` 及 `(order_id=1, product_id=5, quantity=1, subtotal=6.90)`。
