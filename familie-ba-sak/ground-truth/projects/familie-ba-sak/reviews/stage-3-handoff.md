# Stage 3 候选业务目标与 Endpoint 关联

Stage 3 独立定向复审于 2026-11-13 14:33:37（UTC+08:00）给出 `PASSED`，已正式登记。当前交接范围见文末逐候选清单。Stage 4–6 的执行状态均为 `NOT_STARTED`，外审状态均为 `NOT_REQUESTED`。 [独立复审证据](stage-3-external-review-2026-11-13-143337.md) · [正式台账](../reconstruction-progress.yaml)

## 首次内部交付记录

## 入口基线

Stage 2 台账正式登记 `PASSED`，审查人为 Codex，结论时间为 2026-11-12 20:30（UTC+08:00）。从项目根执行 `python3 -B ground-truth/projects/familie-ba-sak/reviews/stage-0-audit.py --verify-source`，源码基线与依赖元数据基线均 `PASS`。源码 revision 为 `07df01fce9192507bb9114e052e086fd794a44dc`，树摘要为 `3ac3aa95c947378a5ee3623610307950b465e60bab97c5fcfcc8e46b3f9fa4a7`。契约 v0.2.7 生效，实际定义分别使用 v0.2.0–v0.2.7。

Stage 2 联合门禁以当前日期首次复跑时，仅两项派生 YAML 的 `date` 不一致，物化器按 `date.today()` 填充该字段。保持所有受审文件和工具原样，以登记日 2026-11-12 在进程内固定日期复跑，209 个定义与个人记录、派生核对和登记后清单全部通过，错误 0。登记后清单含 258 项，SHA-256 为 `e73a6356a47b1f1f62116b29e7a12387aaeccad751ff05f3a0ec9371cf595559`。交接后重核这份历史清单时，台账的 Stage 2 登记版本对应本次修改前摘要 `80b4c5bd617024d4f202d5be92d8576f947cd7c1a566e6372ae28c43a60b4572`。本轮仅追加 Stage 3 执行记录并同步候选汇总与更新时间。

[外审登记](../reconstruction-progress.yaml) · [独立外审报告](stage-2-external-review-2026-11-12-2030.md) · [登记后清单](stage-2-file-inventory.yaml) · [Stage 2 个人记录索引](stage-2-validation.yaml)

## 交付与盘点

| 计数 | Endpoint | Continuation | 合计 |
|---|---:|---:|---:|
| 纳入候选的定义 | 145 | 38 | 183 |
| 独立保留 | 25 | 0 | 25 |
| 待确认，仅有定位引用 | 0 | 1 | 1 |
| 清册总计 | 170 | 39 | 209 |

62 个候选产生 195 次定义引用，涉及 184 个去重定义，其中 1 个只用于定位待修路径。旧 46 个 Behavior 提供 98 条操作线索，各自复查到源码声明路由和当前定义。旧记录中的状态转移、调用先后及事务断言只作导航。别名按 handler 去重。

70 条关系中，51 条在源码范围内确认，19 条阻塞。其中 3 条已确认源码关系另有定义参数绑定问题。另登记 48 项未采用的 continuation 声明和 36 个未采用的可定位调度节点。声明与节点可能指向同一关系，分别用于导航，不计入 70 条关系。正式 `CALL` 编排留到 Stage 4。 [候选与清册](../behavior-candidates.yaml)

## 已确认的关联边界

| 场景 | 使用条件 |
|---|---|
| 暂停后调整或恢复 | 操作人员持有同一可信处理 ID，且后续服务实际查到活跃记录并通过自身守卫。原响应无法替代读取当前状态。 |
| 自动决定、人工信触发暂停、到期恢复 | 源码直接调用共享服务，使用本次已生成的对象或已查到的记录；无额外 HTTP 请求。 |
| 出生、身份、过渡补贴、养老金年度导出 | 保留实际构造、保存、激活和 worker 的读取边界。出生测试入口须满足环境谓词，身份事件可无 Task。养老金 202 仅返回关联值。 |
| 经济对账 | run 与 dryrun 为替代入口。finder 可能跳过，close 由 start 独立安排。存在未发送块时走延迟路径，dry-run 仍可能写本地状态。 |
| 归档与分发 | 以实际 Map 条目组装任务。死亡且无遗产地址的 fallback 清空处理 ID 后编码新 Task；普通未知地址分支只写日志。 |
| 诊断线程、回调、outbox | 源码启动或回调的输入可以定位。实际调度、取消、数据库可见性和投递须另有证据。 |

## 未决用途

- 案件 ID 到处理创建、投诉资格到创建、税务人员到期间查询，以及手工预览、决定 PDF 写后读等关系，需要相应客户端调用链或操作规程。使用 HTTP 输出字段时还须有固定依赖契约或实际成功报文。DTO 相对字段、HTTP 200、已达 save 与实际跨请求可读分别判断。
- 统计 outbox 的生产端与独立 poll 之间，需要证明实际 listener、对应行身份和可见性。轮询按当前记录查询，HTTP 的处理 ID 不可直接用作轮询输入。
- 下表的定义问题需要定向复核。当前候选对受影响关系保留阻塞或禁止原绑定直接进入 Stage 4。

| 发现 | 候选影响 |
|---|---|
| `S3-DEF-DECISION-CONTINUATION-REFERENCES` | 复核决定 Endpoint 的四个保存节点有源码与 flow 证据，缺少可用的共享 continuation 引用和绑定。 |
| `S3-DEF-BIRTH-TASK-BINDING` | 出生 worker 的实际输入是 Task，现有声明用 request，调度节点还额外传 request。 |
| `S3-DEF-RATE-SCAN-EXTRA-SCOPE` | 诊断 coroutine 的 scope 属于调度上下文，扫描 continuation 只声明 callId。 |
| `S3-DEF-OUTBOX-WAIT-BINDING` | 等待入口的 type/typeId 与独立 poll 的输入不匹配。调整、恢复入口使用同型声明。 |
| `S3-DEF-PUBLISH-DECISION-INPUT` | 支付回执回调保存 Task，目标定义输入为 payload:String；需要明确 Task 与 payload 的边界投影。 |
| `S3-DEF-AUTOBREV-AGE-EXTRACTION` | 年龄自动信件定义仍声明 extraction 为 IN_PROGRESS。按第 7 节只保留定位引用。 |

## 内部核验范围

- 严格 YAML 解析、ID 与定义版本、Stage 2 定义摘要及个人记录、清册与候选反向索引、46 项旧线索、117 个源码文件的证据位置，以及 40 个带地址的调度节点核对通过。
- 对 51 条已确认关系检查了 92 个条件为假和 51 个参数不可用的反例，均禁止采用关系。另检查 19 条阻塞关系和 3 条仅允许源码观察的绑定限制。反例检验候选记录的有限采用规则，源码审查核对具体守卫、转换及已达操作。运行环境与正式编排未参与该检查。
- 候选 YAML 的 SHA-256 为 `6f1f66537a1591aa23069140f52e75fad6e9232a8af479e8fc0913a89c4dd18b`。台账记录各文件的编辑回执及核验结果。独立外审可优先复验四条人工决定调度、出生与统计绑定、年龄自动信件定义的有效状态，以及无活动等待和未发送对账块的反例。

## 13:15:15 外审整改与复审前核验

2026-11-13（UTC+08:00）完成内部整改。原审查建议为 `CHANGES_REQUESTED`，受审候选 SHA-256 为 `6f1f66537a1591aa23069140f52e75fad6e9232a8af479e8fc0913a89c4dd18b`。本节更新前述内部交付的范围。 [外审原文](stage-3-external-review-2026-11-13-131515.md)

修订候选 SHA-256 为 `d9b4a0627396f375373b3b00c1f0ad4e70ea8fc08b314134a5e55b456240da05`。契约升级至 v0.2.8，仅增补第 7 节兼容规则。209 份定义的声明版本、源码和 Stage 2 个人记录均按原哈希复验。Stage 2 登记后清单原件保留。其历史契约与台账哈希和本轮差异分别记录在台账。 [修订候选](../behavior-candidates.yaml) · [契约](../dsl-contract.md) · [整改记录](../reconstruction-progress.yaml)

| 外审发现 | 修复与反例结果 | 剩余限制 |
|---|---|---|
| 第 7 节状态门槛 | 逐定义与逐用途复算。82 个实际使用受限枚举的定义涉及 43 个候选和 27 条源码确认关系。全清册 207 项通过受限路径。条件为假或值缺失时拒绝采用。 | 年龄自动信件仍为 `IN_PROGRESS`，只作定位。税务测试另冻结。 |
| 超期处理撤销绑定 | 保存节点只传 `task`，消费定义额外要求 `payload`。生产与消费两端均标记组装阻塞。空文本和坏格式在有限解码模型中失败，实际定义的 `decode.onFailure` 位于查询前。 | 仅观察构造和已达保存，待修复根输入并复审。实际 worker 接收 Task 后才解码。 |
| 对账 data 到 close | 匹配同一交易与块号，实际查到该行且 `erSendt=true`，并满足 close 自身守卫。空查询、其它块、其它交易、目标块未发送、同交易其它块未发送、已结束 Batch 均未采用关系。匹配且已发送的对照通过。 | close 自身的空查询、未发送块延迟及 Batch 分支保留。保存尝试不证明可见性。 |
| 自动决定 | 使用提交返回的 `Behandling` 和构造的批准 DTO，在原提交执行根内直调 service。定位了自动分支四个保存点，逐一继承人工分支的绑定阻塞。 | 保存点仅观察，人工 HTTP 仅定位。自动分支禁止重放人工 HTTP 或展开 worker。 |
| Bisys 与内部对账参数 | Bisys 只设置 Task 类型与 `behandlingsId.toString()`，源码构造块没有父 metadata 引用。内部对账由 `Int.toString()` 生产数字文本，worker 以 `objectMapper.readValue` 解码。有限模型核对 0、37 和 Int 两端边界。 | 保留实际保存顺序与独立 worker 边界。数字文本反例为离线核验。 |
| 投诉创建与读取 | 创建源码正常返回请求已有的 `fagsakId`。远端创建客户端返回 Unit。关系在条件和参数均存在时仍阻塞。 | 待证调用顺序、远端可见性和同案件结果匹配。 |
| 税务历史重复键和 outbox 裸 ID | 税务测试同一映射第 1788、1794 行均为 `evidence`，宽松加载以后者覆盖前者。保留原字节和 STANDALONE，冻结独立组装。9 条裸 ID 声明均为 NOT_ADOPTED，未进入文件引用或可组装关系。 | 税务测试需合并证据键并严格复验。outbox 仍需要实际行身份和可见性证据。 |

209 项清册继续覆盖 170 个 Endpoint 与 39 个 continuation。62 个候选含 195 次引用、184 个去重定义。70 条关系中，**47 条**是 Stage 3 外审正式登记 PASSED 后可交 Stage 4 的条件范围，**19 条**继续阻塞，**4 条**只观察生产侧构造或调度/保存。自动决定的四个继承限制与既有人工阻塞对应，未另计为关系。逐候选的独立源码使用、条件关系、观察和阻塞均见 `stage4Scope`。独立入口还须遵守当前用途的权限、输入、输出和状态守卫。

候选采用规则通过 70 个阶段门槛、23 个关系阻塞、119 个条件为假及 70 个值不可用的离线检查。未启动应用、任务引擎、数据库或外部发送。此处记录整改完成时的状态，当时待独立复审。Stage 4 的入口仍需有证据的 Stage 3 外审 PASSED。

## 正式交接范围

受审候选 SHA-256 为 `d9b4a0627396f375373b3b00c1f0ad4e70ea8fc08b314134a5e55b456240da05`。47 条可交接关系包括 44 条有条件关系和 3 条留在原执行根的直接服务调用。另有 19 条继续阻塞、4 条仅作源码观察。

下表按 62 个候选的 `stage4Scope` 展开。候选与关系 ID 省略 `candidate.` 与 `relation.` 前缀。“独立源码使用”列为各候选的定义引用数，同一定义可能被多个候选使用。精确 ID 与允许的路径、输入、输出和可用条件见对应候选的 `stage4Scope`、`definitionUses` 和 `parameterDependencies`。 [候选权威记录](../behavior-candidates.yaml#candidates)

| 候选 | 独立源码使用 | 有条件关系 | 原执行根直接调用 | 仅源码观察 | 阻塞关系 | 仅定位 |
|---|---:|---|---|---|---|---|
| `open-case-and-treatment` | 4 | `new-treatment-to-gosys`、`first-treatment-to-infotrygd` | — | — | `case-id-to-treatment` | — |
| `birth-event-handling` | 6 | `birth-test-enqueue`、`birth-manual-review`、`birth-to-rate-update`、`birth-to-infotrygd-feed` | — | `birth-event-enqueue` | — | — |
| `transition-benefit-notice` | 2 | `transition-benefit-enqueue` | — | — | — | — |
| `identity-change-event` | 2 | `identity-event-enqueue` | — | — | — | — |
| `pension-annual-export` | 2 | `pension-export-enqueue` | — | — | — | — |
| `manage-treatment-wait` | 3 | `existing-wait-to-update`、`existing-wait-to-resume` | — | — | — | — |
| `finance-reconciliation` | 6 | `finance-run-enqueue`、`finance-dry-run-enqueue`、`finance-start-to-finder`、`finance-start-to-close`、`finance-finder-to-data`、`finance-data-to-close-state` | — | — | — | — |
| `complaint-reassessment` | 2 | — | — | — | `complaint-eligibility-to-create` | — |
| `decision-review-and-execution` | 6 | — | `automatic-decision-service-call` | — | `submit-to-manual-decision`、`decision-to-payment-task`、`decision-to-archive-task`、`decision-to-finalization-task`、`decision-to-finish-review-task` | — |
| `payment-implementation` | 10 | `payment-completion-hook`、`payment-status-completion-hook`、`payment-hook-to-status`、`payment-hook-to-bisys`、`status-to-decision-archive`、`status-to-recovery`、`status-to-finalization`、`payment-to-infotrygd-decision-feed`、`recovery-to-decision-archive` | — | `status-hook-to-statistics` | — | — |
| `send-treatment-letter` | 4 | `send-treatment-letter-distribution` | `manual-letter-wait-service` | — | `send-treatment-letter-optional-preview` | — |
| `send-case-letter` | 3 | `send-case-letter-distribution` | — | — | `send-case-letter-optional-preview` | — |
| `stored-decision-pdf` | 2 | — | — | — | `decision-pdf-write-read` | — |
| `inspect-payment-share-limit` | 3 | `payment-share-scan-dispatch`、`payment-share-page-dispatch` | — | — | — | — |
| `inspect-missing-rates` | 2 | — | — | `rate-diagnostic-dispatch` | — | — |
| `rate-update` | 8 | `rates-one-enqueue`、`rates-many-enqueue`、`rates-identities-enqueue`、`rates-test-enqueue` | — | — | `rate-precheck-to-sync` | — |
| `schedule-aged-treatment-dismissal` | 2 | — | — | `aged-treatment-dismissal-enqueue` | — | — |
| `internal-payment-reconciliation` | 4 | `internal-reconciliation-enqueue`、`internal-reconciliation-chunk`、`internal-reconciliation-finance-read` | — | — | — | — |
| `schedule-automatic-letters` | 3 | `autobrev-test-enqueue`、`autobrev-supplement-enqueue` | — | — | `autobrev-age-enqueue` | `task.send-autobrev-6-18` |
| `resume-expired-treatment-waits` | 3 | `wait-expiry-enqueue` | `expiry-resume-service-call` | — | — | — |
| `archive-and-distribute-decision` | 5 | `decision-archive-to-ordinary-distribution`、`decision-archive-to-special-distribution`、`automatic-distribution-to-finalization`、`distribution-address-fallback` | — | — | — | — |
| `tax-benefit-reporting` | 2 | — | — | — | `tax-people-to-periods` | — |
| `maintain-running-case-status` | 2 | — | — | — | `case-status-preview-to-update` | — |
| `publish-case-statistics-outbox` | 2 | — | — | — | `wait-statistics-to-independent-poll` | — |
| `register-application` | 1 | — | — | — | — | — |
| `register-institution-and-guardian` | 1 | — | — | — | — | — |
| `maintain-treatment-person-basis` | 3 | — | — | — | — | — |
| `change-treatment-theme` | 1 | — | — | — | — | — |
| `change-treatment-unit` | 1 | — | — | — | — | — |
| `maintain-other-eligibility` | 1 | — | — | — | — | — |
| `maintain-eligibility-periods` | 4 | — | — | — | — | — |
| `validate-eligibility` | 1 | — | — | — | — | — |
| `derive-treatment-result` | 2 | — | — | — | `prevalidation-to-treatment-result` | — |
| `inspect-payment-simulation` | 1 | — | — | — | — | — |
| `maintain-payment-adjustment` | 4 | — | — | — | — | — |
| `adjust-small-child-supplement` | 2 | — | — | — | — | — |
| `maintain-eea-competence` | 2 | — | — | — | — | — |
| `maintain-foreign-period-amount` | 2 | — | — | — | — | — |
| `maintain-exchange-rate` | 2 | — | — | — | — | — |
| `maintain-retroactive-correction` | 3 | — | — | — | — | — |
| `maintain-decision-correction` | 2 | — | — | — | — | — |
| `maintain-incorrect-currency-period` | 4 | — | — | — | — | — |
| `maintain-eea-reimbursement` | 4 | — | — | — | — | — |
| `maintain-decision-period-reasons` | 6 | — | — | — | — | — |
| `dismiss-treatment` | 1 | — | — | — | — | — |
| `maintain-letter-recipients` | 3 | — | — | — | — | — |
| `archive-incoming-documents` | 3 | — | — | — | `journal-archive-to-task-link` | — |
| `manage-gosys-task` | 7 | — | — | — | — | — |
| `assess-recovery` | 4 | — | — | — | `local-choice-to-manual-recovery` | — |
| `manage-external-complaint` | 2 | — | — | — | `complaint-create-to-read` | — |
| `replay-benefit-statistics` | 4 | — | — | — | — | — |
| `repair-payment-orders` | 5 | — | — | — | — | — |
| `backfill-benefit-dates` | 2 | — | — | — | — | — |
| `query-infotrygd` | 3 | — | — | — | — | — |
| `query-bisys-extended-benefits` | 1 | — | — | — | — | — |
| `query-pension-child-benefits` | 1 | — | — | — | — | — |
| `inspect-case` | 8 | — | — | — | — | — |
| `inspect-treatment` | 4 | — | — | — | — | — |
| `read-archive-material` | 4 | — | — | — | — | — |
| `read-person-register` | 3 | — | — | — | — | — |
| `lookup-business-partner` | 2 | — | — | — | — | — |
| `inspect-migrated-case-status` | 2 | — | — | — | — | — |

- 自动决定的四个保存点继续继承 `decision-to-finish-review-task`、`decision-to-payment-task`、`decision-to-archive-task` 和 `decision-to-finalization-task` 的绑定阻塞。人工 HTTP 仅用于定位共享源码。
- Stage 4 只在各关系守卫成立、参数可用且两端通过逐用途门槛时采用。跨请求状态以实际可见性为准。DTO、HTTP 响应与序列化字段分别核验。任务构造、保存、激活、完成和投递分别举证。
- 税务测试定义保持独立组装冻结。9 项历史 outbox 裸 ID 声明维持 `NOT_ADOPTED`。
