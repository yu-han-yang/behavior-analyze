# Stage 5 独立只读外审登记

| 登记项 | 值 |
| --- | --- |
| 审查人 | Codex |
| 审查时间 | `2026-11-16T11:23:44+08:00` |
| 独立外审结论 | `PASSED`（按受审清册的收窄范围） |
| 源码 revision | `07df01fce9192507bb9114e052e086fd794a44dc` |
| 契约版本 | `0.2.8` |
| 受审清册 SHA-256 | `0e187f3ff897764a0505aa69119226709493e8c8c815add221e78e6db78a9413` |
| Stage 6 生成许可 | `reviews/stage-5-acceptance.yaml#/stage6Generation` |

本页依据用户提交的登记请求及「Stage 5 外审建议」对话中已核实的独立只读外审报告摘要编制。报告消息发表于 `2026-11-16T03:23:48Z`。本页保存核实到的结论、复核范围及限制。 [受审清册](stage-5-acceptance.yaml) · [受审交接页](stage-5-handoff.md)

## 实际审查范围

- 外审核对 Stage 4 已有证据登记为 `PASSED`，并运行 `stage-0-audit.py --verify-source` 与 `stage-5-check.py`，两项均退出 0。复核 209 项共享定义、62 个候选、141 个 Behavior、144 个 HTTP CALL、36 个独立 continuation 根及 70 条关系。关系许可限 3 条原根调用和 44 条有明确门槛的条件说明。19 条阻塞、4 条仅源码观察均无可执行许可。 [Stage 4 外审证据](stage-4-external-review-2026-11-14-182301.md)
- 独立外审的 80 个代表性离线 Behavior 用例通过。信封缺席时为 UNKNOWN 且无效果投影。已确认的终止失败优先于同时存在的成功字段，已处理的局部失败随原信封保留。Task 保存只证明该保存边界。独立 outbox 查询缺少可见的目标行时保持关系阻塞。
- 实际 HTTP wire、数据库提交和跨请求可见性、后台消费与回调、外部效果及投递仍需运行时证据。沿用清册的路径、冻结、未采用及许可限制。

## 对账 data 候选补丁技术复审

独立技术复审为 `LIMITED_CHECKS_PASS`。补丁副本的 7 个定向离线用例通过。补丁文件 SHA-256 为 `d0116475622e520fca68a5c0c35460ce45a4d7da66ec484c723be3f2f5fda27a`，将其应用在副本后所得候选定义 SHA-256 为 `ce315f4f0a675cf9b08f36cf08c5463971b2d3dba5875820c843563dc60fa87b`。正式受审共享定义 SHA-256 为 `a8abbf0e9e13502b5ff1bb3a1500d20dbd01f866d6b03df3d7b9d19de6bd43c2`。 [候选补丁](stage-5-finance-data-remediation.diff)

| 离线情形 | `sendDataExternal` | `chunkSent` |
| --- | --- | --- |
| 发出前失败 | `NOT_EXECUTED` | `NOT_EXECUTED` |
| 已派发且响应未知 | `UNKNOWN` | `NOT_EXECUTED` |
| 响应已观察后客户端失败 | `RETAINED` | `NOT_EXECUTED` |
| 正式发送返回后保存失败 | `RETAINED` | `UNKNOWN` |
| dry-run 保存失败 | `NOT_EXECUTED` | `UNKNOWN` |
| 正式发送正常返回 | `RETAINED` | `UNKNOWN` |
| dry-run 正常返回 | `NOT_EXECUTED` | `UNKNOWN` |

`RETAINED` 只保留已观察的响应，远端生效与本地提交仍须举证。原定义中 `sendData` 与 `markSent` 各自缺少 `onFailure`，也缺少相应的 `workerExecution.collect.sourceFailures` 成员。三项原始失败反例与 `S5-FINANCE-DATA-EFFECT-DISPOSITION` 继续开放。补丁保留为候选证据，其复审结果不扩大生成许可。 [原始反例与修订范围](stage-5-acceptance.yaml#/openFindings/0)

- `data` 根沿用触发、绑定、查块、已发送 NO_OP、dry-run 和实际源码写入边界。失败信封与正式发送效果排除在生成许可外。
- `relation.finance-finder-to-data` 仅限保存和独立入口绑定的条件说明，`relation.finance-data-to-close-state` 仅限 close 实际现态匹配。提交、写入归因和投递仍待证。
- Stage 6 交接以受审清册的 `stage6Generation` 为准，执行状态为 `NOT_STARTED`，外审状态为 `NOT_REQUESTED`。
