# 第 14 周自然语言转 SQL

## Codex 正式批次

批次 `WebW14Codex01` 已在独立 Codex 上下文中生成首轮 14 条 SQL。每题保存完整输入、原始响应及原样提取的 SQL。正式对照使用 `WebW14C09103555` 的冻结样本，已重新验证只读权限并执行 14 条参考查询，快照 SHA-256 与前次一致。 [执行计划](../plan/week14-15-data-analysis-plan.md) · [参考结果](../result/week14/WebW14Codex01/reference_check.json)

下表列出首轮原始 SQL 和逐题核对点。首轮 14 条均已获用户批准并完成只读评估。

| 首轮 SQL | 核对点 | 正式次轮 SQL | 两轮对账 |
|---|---|---|---|
| [Q01](../result/week14/WebW14Codex01/round1/Q01/raw.sql) | 在售、价格升序及同价商品编号 | [Q01](../result/week14/WebW14Codex01/round2/Q01/raw.sql) | 12 行一致 |
| [Q02](../result/week14/WebW14Codex01/round1/Q02/raw.sql) | Other 在售、只取一行及并列规则 | [Q02](../result/week14/WebW14Codex01/round2/Q02/raw.sql) | 1 行一致 |
| [Q03](../result/week14/WebW14Codex01/round1/Q03/raw.sql) | 按供应商统计在售套餐 | [Q03](../result/week14/WebW14Codex01/round2/Q03/raw.sql) | 4 行一致 |
| [Q04](../result/week14/WebW14Codex01/round1/Q04/raw.sql) | 待支付状态与创建时间半开区间 | [Q04](../result/week14/WebW14Codex01/round2/Q04/raw.sql) | 7 行一致 |
| [Q05](../result/week14/WebW14Codex01/round1/Q05/raw.sql) | 订单 1 的明细数量、保存的小计 | [Q05](../result/week14/WebW14Codex01/round2/Q05/raw.sql) | 2 行一致 |
| [Q06](../result/week14/WebW14Codex01/round1/Q06/raw.sql) | 使用支付日筛选与分组 | [Q06](../result/week14/WebW14Codex01/round2/Q06/raw.sql) | 41 行一致 |
| [Q07](../result/week14/WebW14Codex01/round1/Q07/raw.sql) | 按套餐汇总份数和折后成交额 | [Q07](../result/week14/WebW14Codex01/round2/Q07/raw.sql) | 10 行一致 |
| [Q08](../result/week14/WebW14Codex01/round1/Q08/raw.sql) | 账号有效区间与严格低于库存阈值 | [Q08](../result/week14/WebW14Codex01/round2/Q08/raw.sql) | 1 行一致 |
| [Q09](../result/week14/WebW14Codex01/round1/Q09/raw.sql) | 按实际账号供应商汇总两类 Token | [Q09](../result/week14/WebW14Codex01/round2/Q09/raw.sql) | 3 行一致 |
| [Q10](../result/week14/WebW14Codex01/round1/Q10/raw.sql) | 按结算状态汇总窗口内退款 | [Q10](../result/week14/WebW14Codex01/round2/Q10/raw.sql) | 2 行一致 |
| [Q11](../result/week14/WebW14Codex01/round1/Q11/raw.sql) | 在售且窗口内无成交的反连接 | [Q11](../result/week14/WebW14Codex01/round2/Q11/raw.sql) | 2 行一致 |
| [Q12](../result/week14/WebW14Codex01/round1/Q12/raw.sql) | 每单至少两种不同商品 | [Q12](../result/week14/WebW14Codex01/round2/Q12/raw.sql) | 68 行一致 |
| [Q13](../result/week14/WebW14Codex01/round1/Q13/raw.sql) | 先聚合再按供应商排名，保留并列第一 | [Q13](../result/week14/WebW14Codex01/round2/Q13/raw.sql) | 4 行一致 |
| [Q14](../result/week14/WebW14Codex01/round1/Q14/raw.sql) | 每个商品最近一次支付，同秒按订单编号降序 | [Q14](../result/week14/WebW14Codex01/round2/Q14/raw.sql) | 10 行一致 |

## 两轮对账

首轮由用户批准 14 条只读执行，Codex 代录审批。以 `week14_reader` 在 `WebW14C09103555` 执行并复验，14 条候选的行值和排序均与参考查询一致。 [首轮审批](../result/week14/WebW14Codex01/round1/review.json) · [首轮评估](../result/week14/WebW14Codex01/round1/evaluation.json)

首轮未发现错误，第二轮提示补充日期字段、汇总粒度、连接基数和并列顺序的自检要求。工作区中原有的次轮预检在可见首轮内容的 Codex 上下文生成，其记录已移入 `round2_precheck`。正式次轮按修订提示在独立上下文生成。 [修订提示](../docs/week14/prompt_codex_v2.md) · [原次轮预检](../result/week14/WebW14Codex01/round2_precheck/ai_evaluation.json)

原冻结样本没有跨日支付和同商品同秒支付，两项当时通过 SQL 逻辑核对。后续使用独立批次实测这两个边界。 [支付时间边界复验](#支付时间边界复验)

用户批准正式次轮 14 条只读执行。次轮与首轮使用同一冻结库、参考 SQL 和结果排序标准。Q13 改用 RANK，筛选排名 1 时与首轮保留并列第一的规则相同。生成环境未提供可核实的模型具体版本。 [次轮审批](../result/week14/WebW14Codex01/round2/review.json) · [次轮评估](../result/week14/WebW14Codex01/round2/evaluation.json)

| 轮次 | 获批 | 执行成功 | 行值与排序均一致 |
|---|---:|---:|---:|
| 首轮 | 14/14 | 14/14 | 14/14 |
| 第二轮 | 14/14 | 14/14 | 14/14 |

第二轮退化 0 题。两轮正确率均为 100%，本题集未观察到修订提示带来的正确率变化。两轮原始 SQL 均直接通过对账，无人工改写。截图展示实际评估输出中的库存预警、退款汇总和销量并列三例。 [结果截图](../result/week14/WebW14Codex01/comparison.png)

验收后按 RunId 清理冻结批次的三份实验数据库和两份备份，已复查该批次数据库移除。 [清理记录](../result/week14/WebW14C09103555/cleanup.log)

## 支付时间边界复验

批次 `WebW14Time1210` 增加套餐 `W14 Other Time` 的订单 116 和 117，两笔均在 2026-07-01 00:00:00 支付。订单 116 在 6 月 30 日 23:59:59 创建。Q06 应将两笔都计入 7 月 1 日，Q14 应为该套餐返回编号较大的 117。补样前回归因缺少样例而失败。补样后 10 项测试全部通过，包括把创建日误作筛选或分组依据、同秒按订单号升序的反例。 [样例脚本](../sql/week14/prepare_temporal_fixture.sql) · [补样前日志](../result/week14/WebW14Time1210/temporal_before.log) · [补样后日志](../result/week14/WebW14Time1210/temporal_after.log)

用 `week14_reader` 在同一补样快照重跑原 28 条 Codex SQL，两轮各 14/14 与参考一致，退化 0 题。此题集上提示修订的准确率变化为 0 个百分点。 [两轮对账](../result/week14/WebW14Time1210/evaluation.json)

另用相同快照复查 Ollama 预实验中已标注口径差异的 Q04、Q06、Q12。Q06 首轮在原样本恰好通过，补样后将订单 116 错计到 6 月 30 日，次轮按支付日归入 7 月 1 日。Q04 次轮误用 `TOP (1)`，返回 1 行，参考结果为 7 行。Q12 次轮漏写 `HAVING`，返回 106 行，参考结果为 68 行。这三题证实预实验的修订修正了一种具体错误，同时出现两题退化。 [补样前对照](../result/week14/WebW14Time1210/diagnostics_before.json) · [补样后对照](../result/week14/WebW14Time1210/evaluation.json)

## Ollama 预实验

使用本机 Ollama 的 qwen3:4b-instruct 对同一组 14 题生成两轮 SQL，每轮提取 14 条。模式为项目 SQL Server 17.0.1000.7 的只读投影。独立干净批次 WebW14C09103555 中，受限身份已执行全部 14 条参考查询，商品成交汇总与第 10 周统计函数逐行双向一致。

来源及复现见[问题清单](../docs/week14/questions.json)、[模式上下文](../docs/week14/schema_context.md)、[首轮提示](../docs/week14/prompt_v1.md)、[修订提示](../docs/week14/prompt_v2.md)、[参考结果](../result/week14/WebW14C09103555/reference_check.json)和[操作命令](../sql/week14/README.md)。

## 逐题静态核对

下面是供人工复核的 AI 静态检查。建议“可运行”表示可以用只读身份执行以验证结果，其中部分 SQL 已发现业务错误。建议“退回”表示语法、模式或读取策略未通过检查。人工核对记录中的审核人、决定及文件摘要由审核者确认。

| 题号 | 首轮 | 次轮 |
|---|---|---|
| Q01 | 可运行。筛选在售并按价格和编号排序 | 可运行。同口径 |
| Q02 | 可运行。漏取单行限制，返回多个套餐 | 可运行。补上 TOP (1) |
| Q03 | 可运行。按供应商统计在售商品数 | 可运行。同口径 |
| Q04 | 可运行。时间范围和列表粒度正确 | 可运行。多加 TOP (1)，漏返回其他订单 |
| Q05 | 退回。SQL 含字面转义，且联表后的列限定不足 | 可运行。按明细和商品连接并明确列来源 |
| Q06 | 可运行。按支付日筛选但按创建日聚合 | 可运行。用支付日聚合并按订单去重 |
| Q07 | 退回。SQL 内有字面制表符转义 | 可运行。列和分组正确，整数 SUM 的大数据范围仍需核对 |
| Q08 | 退回。含字面转义，到期边界使用大于等于 | 可运行。到期边界改为严格大于 |
| Q09 | 退回。含字面转义及多处 UNION 分支排序 | 可运行。额外筛选当前账号状态，未加括号的 OR 会纳入窗外调用 |
| Q10 | 退回。含字面转义及多处 UNION 分支排序 | 可运行。用结算状态一次分组 |
| Q11 | 退回。查询含 NOLOCK，反连接逻辑符合预期 | 退回。引用不存在的订单商品字段，时间窗口和反连接口径均偏离题意 |
| Q12 | 可运行。按订单筛选至少两种商品 | 可运行。漏掉 HAVING，返回只有一种商品的订单 |
| Q13 | 可运行。按商品汇总后未选出每组最高值 | 可运行。仍未排名，额外联接账号会放大销量 |
| Q14 | 可运行。未选每个商品最近一次支付 | 退回。引用不存在的订单商品字段，外层引用了内层别名 |

首轮问题集中在输出转义、支付日期口径、分类枚举和结果粒度。修订提示加入针对这些问题的约束，并保持问题、模式、模型和采样温度一致。Q04、Q06 和 Q12 后续已在补样批次执行对照。

## Ollama 预实验执行范围

两轮原始响应、SQL 与核对清单存放在[首轮目录](../result/week14/WebW1409102829/round1/)和[次轮目录](../result/week14/WebW1409102829/round2/)。预实验的执行证据限于上述三道题的定向对照。正式两轮验收见 Codex 批次。
