# familie-ba-sak Stage 6 独立只读外审报告

**建议结论：`PASSED`。** 通过范围为本清单锁定的业务流程视图及 Stage 5 逐项许可。未发现该范围内的阻塞。发布回执按可取得的记录核验，证据层级见下表。本报告供后续登记，项目台账的 Stage 6 外审状态在审查期间为 `NOT_REQUESTED`。

| 登记项 | 审查结果 |
| --- | --- |
| 审查人 | Codex（独立只读外审） |
| 审查完成时间 | `2026-11-16T14:25:49+08:00`（Asia/Shanghai） |
| 项目根目录 | `/Users/yangyuhan/behavior-analyze/familie-ba-sak` |
| GT | `ground-truth/projects/familie-ba-sak` |
| 源码 revision | `07df01fce9192507bb9114e052e086fd794a44dc` |
| 源码树 SHA-256 | `3ac3aa95c947378a5ee3623610307950b465e60bab97c5fcfcc8e46b3f9fa4a7` |
| 适用契约 | `v0.2.8`，共享定义沿用各自声明版本 |
| Stage 5 受审清册 SHA-256 | `0e187f3ff897764a0505aa69119226709493e8c8c815add221e78e6db78a9413` |
| Stage 6 生成清单 SHA-256 | `e13671f3a9311adb6c5e2ca5e6f0664a0bbaac14f8d8cbf1acea44f9c3fd11ad` |
| 审查时台账 SHA-256 | `4ae481bac9cd58e9a9621eb4e3f8843fced426e6ce055a1e2ad040399f7df44a` |

## 基线、再生成与检查范围

- 从 `views/README.md`、`views/manifest.json`、`reviews/stage-6-handoff.md`、`reconstruction-progress.yaml` 和 `reviews/stage-5-acceptance.yaml#/stage6Generation` 进入。Stage 5 已正式登记为有证据的 `PASSED`，登记中的外审时间为 `2026-11-16T11:23:44+08:00`。外审证据 `reviews/stage-5-external-review-2026-11-16-112344.md` 的 SHA-256 为 `1e698b543ddf97692a3eb147466858d871f0e3324b1849801ed42b83fef5c2ef`，与台账相符。源码 HEAD 与登记 revision 一致。
- 在项目根执行 `python3 -B ground-truth/projects/familie-ba-sak/reviews/stage-6-check.py`，退出码 0，结果 `PASS`。检查器在内存中调用生成器，37 个正式文件逐字节一致，含 36 个 Markdown 和 1 份 manifest。另行读取已发布字节，复算 36 份 Markdown 的逐文件哈希、manifest 自身哈希及清单中全部 229 个上游 SHA-256。源码及依赖元数据基线均为 `PASS`。
- 链接检查覆盖 36 份 Markdown 中 352,530 个按文件去重的链接目标，核查生成页锚点、YAML Pointer 及源码行范围。正式检查统计 105,113 个流程节点、16,051 条效果引用和 1,781 项 CALL 离线检查。CALL 检查包含必需绑定缺席、终点辨识、首匹配失败优先、原信封保留、缺席信封及迭代效果。节点与效果引用计数是静态覆盖量。
- 重放 68 个有限离线用例。暂停更新 14、暂停恢复 12、对账现态关联 9、激活 13、outbox 目标行 8、归档映射 3、嵌套投影 4、多 CALL 与循环身份 3、远端超时保留既有效果 2。检查器对照清册中的暂停 5、决定 3、对账 6、Task 与线程 4 条有序源码轨迹。
- 四项内存变异均被检出。分别为将条件关系改为执行步骤、将冻结名称查询加入展开、将正式对账效果加入 data、将默认 UNKNOWN 改为成功。可从 `reviews/stage-6-check.py` 的 `targeted`、`verify_links` 与 `regressions` 回查。

## 发布回执

| 范围 | 本轮可复核证据 |
| --- | --- |
| 37 个正式 `views/` 文件 | `reconstruction-progress.yaml#/stages/stage6/execution/recordedEdits` 中 37 条逐文件回执摘录。复算当前 SHA-256 并核对回执路径，均吻合。 |
| 3 个更新的 `reviews/` 文件 | 同一记录内的 `stage-6-generate.py`、`stage-6-check.py`、`stage-6-handoff.md` 三条本轮回执摘录与当前哈希均吻合。 |
| 台账写入 | 台账现状为 `COMPLETED`、`READY_FOR_INDEPENDENT_REVIEW`。原发布对话摘要报告台账写入也取得回执，合计 41 项。可逐条核验到的台账内摘录为 40 项。原始成对工具日志和台账自身原始回执在可取得的资料中未查到。 |
| `views/endpoint-05.md` 第一次发布 | `publicationRecovery` 标记首次回执 `UNCONFIRMED`，理由为 `Maximum call stack size exceeded`。拆卷后的最终文件有独立登记的回执和匹配哈希，纳入上述 37 项。 |

断电前历史回执单列。以下四项均为 `UNCONFIRMED`，依据 `execution/recoverySnapshot`。前三项另有本轮更新摘录。入口检查记录复用，其现存 SHA-256 与恢复快照和 manifest 一致。

| 断电前文件 | 台账恢复快照 SHA-256 |
| --- | --- |
| `reviews/stage-6-generate.py` | `87bc35369aff69e6611341b3cd3ed812b0d04caa0f38c50e0c86bf92a87d8d53` |
| `reviews/stage-6-check.py` | `d4050e5c95f7b0ba8c74ab08596406a8631ec4c2d81db3efb41f0c7b474dffe6` |
| `reviews/stage-6-handoff.md` | `5d6bca3fa52c4c16acc9a341e44290bcf96f13afdc4ed8e398b19c4c487a2f7d` |
| `reviews/stage-6-entry-checks.json` | `349c00b02dd1f9acff44af35b0b36db8c00ba082a2cfc0bf697eb16401d656aa` |

## 逐项许可

独立解析正式 Markdown、manifest、清册和 Behavior DSL。按稳定 ID 对照每一条生成许可与清册记录，验证 321 个索引条目、144 个 CALL 的原始 `with`、方法、路由、共享定义目标、逐 CALL 结果候选顺序，以及 36 个独立触发声明。三项显式 body 用途包含共享定义允许的 null，缺席 body 的 wire 保持 `UNKNOWN`。

| 许可 | 正式交付 |
| --- | --- |
| 141 个 Behavior、144 个 HTTP CALL、36 个受限独立 continuation 根 | 8 卷编排、21 卷 Endpoint 展开、4 卷 continuation。共享定义、生成许可和逐项验收可从对应视图回查。 |
| 3 条同步服务调用 | `relation.automatic-decision-service-call`、`relation.manual-letter-wait-service`、`relation.expiry-resume-service-call` 的源码节点均定位在各自原执行根。目标 HTTP 作为定位证据。参见 `views/relationships.md:9–70`。 |
| 44 条条件关系 | 逐条核对守卫和各绑定的参数可用条件。视图以条件说明呈现，两端以独立执行及观察证据为准。 |
| 19 条阻塞、4 条仅观察关系 | 保留对应的阻塞或观察说明，执行边为零。 |
| 29 项未展开定义、9 项历史 outbox 裸 ID | 源码导航目录独立于验收展开。冻结名称查询、税务测试入口和仅定位的年龄自动信件可供定位。9 条历史声明均为 `NOT_ADOPTED`， assembly 和定义文件引用许可均为 false。 |

## 独立源码抽查

下表 Kotlin 路径相对 `src/main/kotlin/no/nav/familie/ba/sak/`，视图和 YAML 路径相对 GT。

| 场景 | 实际查看的 Kotlin 源码 | 视图、DSL 与核验结果 |
| --- | --- | --- |
| 暂停、更新、恢复与到期恢复 | `kjerne/behandling/settpåvent/SettPåVentController.kt:27–67`、`SettPåVentService.kt:25–118`、`SettPåVentUtils.kt:37–64`、`task/TaBehandlingerEtterVentefristAvVentTask.kt:20–28` | `views/orchestration-01.md:310` 对照 `assembled-behaviors/behaviors.yaml#/behaviors/7`，以及 `views/endpoint-01.md:44077,44351,44594`。三入口各自鉴权并绑定本次处理 ID。更新校验活跃记录及期限与原因，恢复先核验现态。到期 worker 以当前记录 ID 和严格早于当天的条件执行，`views/continuation-04.md:5810–5929` 的 `waitTreatmentId`、`resumeTransaction` 与 `waitRecord` 进一步定位到 `waiting` 实际索引。 |
| 自动决定及原根同步调用 | `kjerne/behandling/BehandlingStegController.kt:132–162`、`kjerne/steg/StegService.kt:305–333,436–534`、`kjerne/steg/BeslutteVedtak.kt:48–120`、`kjerne/brev/DokumentService.kt:120–133` | `views/endpoint-02-part-2.md:10720,11690–11712,26969–26975` 对照 send-til-beslutter 共享 DSL 的 `#/flow/1/flow/2/flow/3`。送审步骤正常返回后另求值自动条件，使用返回的处理对象及源码构造的 `RestBeslutningPåVedtak(Beslutning.GODKJENT)`。同根保留同步服务。四个自动 worker 位置仅保留各自分支的保存观察，绑定仍为 `BLOCKED`。手工信件路径在前序任务保存之后才按模板及非空处理守卫调用等待服务。 |
| 对账 data 与相邻关系 | `integrasjoner/økonomi/KonsistensavstemmingController.kt:31–69`、`integrasjoner/økonomi/AvstemmingService.kt:62–89`、`task/KonsistensavstemMotOppdragDataTask.kt:22–33`、`task/KonsistensavstemMotOppdragFinnPerioderForRelevanteBehandlingerTask.kt:28–67`、`task/KonsistensavstemMotOppdragAvsluttTask.kt:30–56` | `views/continuation-03.md:317–374` 对照 `endpoint-facts/continuations/task.konsistensavstem-data.yaml#/flow/0`。保留独立入口、真实 payload 解码、UUID/chunkNr 查块、已发送提前返回的 NO_OP 和 dry-run 后本地 `erSendt=true`／`repository.save` 调用位置。正式分支显示到许可边界，正式发送效果和 data 失败信封继续排除。两条关系的证据见下节。 |
| Task 保存、回调和效果身份 | `config/TaskRepositoryWrapper.kt:15–19`、`task/IverksettMotOppdragTask.kt:30–62`、`task/StatusFraOppdragTask.kt:41–56`、`kjerne/autovedtak/satsendring/SatsendringController.kt:69–74`、`kjerne/autovedtak/satsendring/StartSatsendring.kt:105–134` | `views/continuation-02.md:11006,11157–11174` 与 `views/continuation-04.md:5617,5759–5774` 分开呈现 doTask 与 actual onCompletion。Oppdrag hook 先保存 status 再保存 Bisys，status hook 保存发布任务。local save 和 async job 各有自己的效果 ID 及 Task 关联条件。另抽查 `views/endpoint-03.md:1465` 与 `views/orchestration-02.md:234,239` 的 `identCaseTaskRow`，以 `invoke` 和 `identifiers`、`runningCases` 两级索引识别实例，Behavior 投影仅量化已达迭代。 |

对账两条相邻关系的定向结论

- `relation.finance-finder-to-data`（`views/relationships.md:473–499`，清册 `#/relationships/17`）。finder 通过 UUID/chunkNr 去重守卫并取得期间列表后才构造和保存 Task。独立 data 根须收到并成功解码同一 Task。强类型绑定来自 payload，metadata 的字符串仅用于定位。
- `relation.finance-data-to-close-state`（`views/relationships.md:500–525`，清册 `#/relationships/18`）。close 必须实际读到同 UUID/chunkNr 且 `erSendt=true` 的行，查询结果无未发送块，随后通过 Batch 尚未 `FERDIG` 的守卫。空结果可沿 close 自身路径继续，关系在空结果、仅有其他块或目标行不可用时不成立。匹配行只作为 close 实际观察的现态，视图明确禁止归因于本次 data 写入。正式发送及本次写入的持久可见性仍未定。
- `S5-FINANCE-DATA-EFFECT-DISPOSITION` 继续开放。现有修订补丁仍为候选证据。共享定义需补 `sendData` 和 `markSent` 的失败发生、收集与按阶段区分的效果处置，随后依次复验共享定义和受影响候选、关系及 Stage 5 许可。Stage 6 通过建议仅覆盖现有收窄视图。

CALL 缺席信封抽查覆盖暂停三个 CALL、对账 run／dry-run 及嵌套费率 CALL。可从 `views/orchestration-01.md:350–354,375–378,400–404` 和 `views/orchestration-02.md:236–239` 回查。结果按首匹配，已确认的终止失败优先。无信封时业务状态为 `UNKNOWN`，效果条件受信封与字段存在性约束，投影为空。已观察信封但结论仍未知时，保留可用的原失败及效果。

## 可交付范围与运行时限制

可交付 37 个正式文件，含索引、编排、共享 Endpoint 与受限 continuation 展开、关系说明、源码导航和生成清单。生成器、检查器、交接页及历史入口记录作为可复核交付证据。报告基于静态源码和有限离线样例，运行时证据仍须覆盖：

- 实际 HTTP wire、序列化、部署条件与框架行为。
- 事务实际提交、回滚及跨请求可见性。Task 保存之后的引擎领取、尝试身份、实际开始与完成、回调及投递。
- 外部副作用、远端业务回执、发送与重试语义。保存、日志及源路径完成各自按已观察边界解释。
- 已解析依赖版本仍为 `UNKNOWN`，运行时构建可复现性仍为 `NOT_ESTABLISHED`。
