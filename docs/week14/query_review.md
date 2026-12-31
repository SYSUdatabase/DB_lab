# 第 14 周逐题核对与提示迭代

陈诗翰负责题目、模式说明、两版提示和结果对账。阮依成复查时提出两种容易漏测的情况。一笔订单跨日支付，Q06 应归入哪一天？同一商品在同一秒有两笔支付，Q14 应保留哪一笔？为此，补验加入了[订单 116 和 117](../../result/week14/WebW14Time1210/evaluation.json)。下表按这版样本核对两轮结果。

正式批次为 [WebW14Codex01](../../result/week14/WebW14Codex01/)。两轮各生成并执行 14 条原始 SQL，各有 14 条与参考查询一致，退化 0 题。第二轮 11 条 SQL 文本有改动，Q01、Q04、Q12 原文相同。就本批样本而言，第二版提示没有提高正确率。

## 审批记录与核对依据

- [首轮审批](../../result/week14/WebW14Codex01/round1/review.json)和[次轮审批](../../result/week14/WebW14Codex01/round2/review.json)按题保存授权与 SQL 的 SHA-256。两轮分别得到整批只读执行授权。每题均为 `approved`，`semantic_error` 均为 `false`。28 份 `raw.sql` 与各自的原始响应、审批哈希一致。表中“无”表示两轮都按原文执行，未归档人工改写稿。
- 原审批按轮授权。下表由 AI 于 2026 年 12 月 31 日根据候选文件和回放结果辅助整理。“问题类型”列说明每题需要防范的错误。逐题检查条件来自题意、参考查询和样例结果。
- 生成使用独立 Codex 上下文，模型版本在[首轮清单](../../result/week14/WebW14Codex01/round1/manifest.json)和[次轮清单](../../result/week14/WebW14Codex01/round2/manifest.json)均记为 `not exposed`。对照[模式](schema_context.md)、[问题清单](questions.json)和[参考 SQL](../../sql/week14/reference_queries.sql)，以 `week14_reader` 读取 7 个视图，逐题比对列值、重复次数和顺序。
- 表内链接打开对应的原始 SQL。行数来自同一独立库 WebW14Fix31R 的[首轮回放](../../result/week14/WebW14Fix31R/round1/evaluation.json)和[次轮回放](../../result/week14/WebW14Fix31R/round2/evaluation.json)，已加入[普通样例](../../sql/week14/prepare_fixture.sql)与[跨日和同秒样例](../../sql/week14/prepare_temporal_fixture.sql)。[原始截图](../../result/week14/WebW14Codex01/comparison.png)保留在原批次。补样前后 Q06 的 7 月 1 日成交数分别为 2 单和 4 单，轮次之间只在同一份数据上比较。

## 两轮 SQL 与结果

Q04、Q06、Q07、Q09、Q11、Q14 的时间窗口均为 2026 年 7 月 1 日起至 9 月 1 日前。成交包含 `paid`、`refunded`、`partially_refunded`。各题具体使用的时间、状态和分组如下。

| 题目 | 问题类型 | 业务条件与结果抽查 | 首轮 SQL | 次轮 SQL | 人工改写 | 提示调整后的变化 |
|---|---|---|---|---|---|---|
| Q01 在售价格排序 | 筛选、稳定排序 | 只取 `Products.status='active'`，按价格、商品编号依次升序。首行为商品 8，单价 1.90 元。 | [正确 13 行](../../result/week14/WebW14Codex01/round1/Q01/raw.sql) | [正确 13 行](../../result/week14/WebW14Codex01/round2/Q01/raw.sql) | 无 | 两轮相同。价格并列时保留编号顺序。 |
| Q02 Other 最大套餐 | 限定范围、并列取一 | 先筛选 Other 的在售商品，再按 `token_amount` 降序、编号升序取第一行。结果为商品 19，共 65,000 Token。 | [正确 1 行](../../result/week14/WebW14Codex01/round1/Q02/raw.sql) | [正确 1 行](../../result/week14/WebW14Codex01/round2/Q02/raw.sql) | 无 | 调换两个筛选条件的顺序。取一行的规则不变。 |
| Q03 供应商在售数 | 分组、去重 | 在商品表按供应商分组。Claude、Gemini、OpenAI、Other 分别有 3、3、4、3 款，合计与 Q01 的 13 款一致。 | [正确 4 行](../../result/week14/WebW14Codex01/round1/Q03/raw.sql) | [正确 4 行](../../result/week14/WebW14Codex01/round2/Q03/raw.sql) | 无 | 排序字段从别名 `provider` 换成 `model_provider`，未引入明细表重复计数。 |
| Q04 待支付订单 | 日期字段、区间上界 | 筛选 `pending` 及创建时间，保留 7 月 1 日零点的订单 112，排除 9 月 1 日零点。按创建时间、编号排序。 | [正确 7 行](../../result/week14/WebW14Codex01/round1/Q04/raw.sql) | [正确 7 行](../../result/week14/WebW14Codex01/round2/Q04/raw.sql) | 无 | 两轮相同。题目要求列出全部订单，不能限为一行。 |
| Q05 订单 1 明细 | 连接键、成交价 | 以 `product_id` 连接明细和商品，直接读明细 `subtotal`。商品 4 和 5 各一份，小计分别为 59.90 元和 6.90 元。 | [正确 2 行](../../result/week14/WebW14Codex01/round1/Q05/raw.sql) | [正确 2 行](../../result/week14/WebW14Codex01/round2/Q05/raw.sql) | 无 | `INNER JOIN` 简写为 `JOIN`。没有用当前价重算成交小计。 |
| Q06 每日成交单数 | 支付日、计数粒度 | 用 `paid_at` 筛选并按支付日分组，直接在订单表计数。跨日订单 116 计入 7 月 1 日，当天共 4 单，未出现 6 月 30 日。 | [正确 41 行](../../result/week14/WebW14Codex01/round1/Q06/raw.sql) | [正确 41 行](../../result/week14/WebW14Codex01/round2/Q06/raw.sql) | 无 | 只改日期别名。两轮均按支付日汇总，无须连接明细。 |
| Q07 各套餐原成交额 | 一对多连接、求和 | 按订单号连接订单和明细，按商品号获取名称。分商品汇总 `quantity` 和 `subtotal`。商品 1 共 15 份、58.50 元。 | [正确 11 行](../../result/week14/WebW14Codex01/round1/Q07/raw.sql) | [正确 11 行](../../result/week14/WebW14Codex01/round2/Q07/raw.sql) | 无 | 简写内连接并调整金额别名。未按订单行数代替份数，未扣后续退款。 |
| Q08 低库存账号 | 有效期、严格不等式 | 按账号编号连接。参考时点为 8 月 31 日 23:59:59，须已创建、在用且未到期。账号 18 的 100 低于阈值 200。等于阈值、刚到期和未来账号均排除。 | [正确 1 行](../../result/week14/WebW14Codex01/round1/Q08/raw.sql) | [正确 1 行](../../result/week14/WebW14Codex01/round2/Q08/raw.sql) | 无 | 调换内连接左右表及等号两侧，保留严格小于和到期边界。 |
| Q09 各家调用消耗 | 调用日、两列口径 | 按 `used_at` 筛选，按调用的 `account_id` 查供应商。两列分别转 `bigint` 后求和。Claude 客户消耗 1,080,600，上游消耗 1,296,720 Token。 | [正确 3 行](../../result/week14/WebW14Codex01/round1/Q09/raw.sql) | [正确 3 行](../../result/week14/WebW14Codex01/round2/Q09/raw.sql) | 无 | 简写内连接。仍按上游供应商分组，保留两种消耗的列顺序。 |
| Q10 退款状态 | 发起时间、状态域 | 按退款发起时间筛选 2026 年 7 月 1 日起至 2100 年 1 月 1 日前，按当前结算状态汇总。待结算 1 单、4.10 元，已结算 1 单、6.50 元。 | [正确 2 行](../../result/week14/WebW14Codex01/round1/Q10/raw.sql) | [正确 2 行](../../result/week14/WebW14Codex01/round2/Q10/raw.sql) | 无 | 去掉两种状态的 `IN` 限制。当前模式只有两种状态，结果相同。若将来扩展状态，应重新核对筛选。 |
| Q11 无成交套餐 | 反连接、空集合 | 从在售商品出发，用与商品号关联的 `NOT EXISTS` 排除窗口内已成交的明细。结果只有商品 18、19。 | [正确 2 行](../../result/week14/WebW14Codex01/round1/Q11/raw.sql) | [正确 2 行](../../result/week14/WebW14Codex01/round2/Q11/raw.sql) | 无 | 简写子查询中的内连接。支付窗口和状态条件仍在子查询里。 |
| Q12 多商品订单 | 分组后筛选 | 按订单号分组，保留 `COUNT_BIG(DISTINCT product_id) >= 2` 的组。订单 1 含两种商品。无额外日期或状态限制。 | [正确 68 行](../../result/week14/WebW14Codex01/round1/Q12/raw.sql) | [正确 68 行](../../result/week14/WebW14Codex01/round2/Q12/raw.sql) | 无 | 两轮相同。`HAVING` 保留在分组之后，重复购买同款不增加种类数。 |
| Q13 各家销量第一 | 窗口排名、保留并列 | 只算 7 月 3 日的支付，先按供应商与商品汇总份数，再在各供应商内排名。OpenAI 的 1、2 号商品各 1 份，并列第一。 | [正确 4 行](../../result/week14/WebW14Codex01/round1/Q13/raw.sql) | [正确 4 行](../../result/week14/WebW14Codex01/round2/Q13/raw.sql) | 无 | 简写连接，`DENSE_RANK` 改为 `RANK`。只取第一名时两者都保留并列。若取多名，需区分跳号规则。 |
| Q14 最近支付订单 | 按组取一、同秒排序 | 按商品号分区，依次按 `paid_at` 和 `order_id` 降序取第一行。商品 20 的两笔支付同秒，选 117，排除 116。 | [正确 11 行](../../result/week14/WebW14Codex01/round1/Q14/raw.sql) | [正确 11 行](../../result/week14/WebW14Codex01/round2/Q14/raw.sql) | 无 | 调整窗口列别名和连接写法。`ROW_NUMBER` 仍保证每个商品只取一行。 |

## 提示改动与反例

[初版](prompt_v1.md)明确 SQL Server、只读查询、可用字段和解释格式。[正式次轮](prompt_codex_v2.md)在生成前增加五项核对，分别检查输出粒度与排序、业务时间、状态与聚合、连接缺行与并列、关键条件说明。变更作用于整批问题，保留同一份模式和题目。Q04 与 Q06 需要使用不同的业务时间，Q13 要保留并列而 Q14 只能取一条，单一的排序或限行规则无法覆盖两种需求。

[Ollama 预实验的补样对照](../../result/week14/WebW14Time1210/evaluation.json)采用[另一份次轮提示](prompt_v2.md)。以下三题只用于分析预实验的变化，单独计数。

| 题目 | 首轮 | 次轮 | 原因及复核方法 |
|---|---|---|---|
| Q04 | 正确，7 行 | 错误，1 行 | 次轮误加 `TOP (1)`，漏掉 6 单。先区分“列出全部”和“只取最早一笔”，再核对完整订单号集合。 |
| Q06 | 错误，42 行 | 正确，41 行 | 首轮按创建日分组，多出 6 月 30 日，7 月 1 日只有 3 单。次轮统一按支付日后，7 月 1 日恢复为 4 单。 |
| Q12 | 正确，68 行 | 错误，106 行 | 次轮漏掉 `HAVING`。应同时检查每行不同商品数至少为 2，且总行数与参考一致。 |

预实验修正了一个日期口径，又引入两处退化。正式两轮都通过了同一组边界样例。复跑可沿用[只读回放命令](../../sql/week14/README.md)，使用新批次编号并保留原始审批文件。
