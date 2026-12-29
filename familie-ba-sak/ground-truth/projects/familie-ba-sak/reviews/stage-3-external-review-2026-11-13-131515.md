# Stage 3 独立外审建议 `CHANGES_REQUESTED`

候选清册、源码基线和 Stage 2 受审定义的哈希均可复核。Stage 3 当前有两类放行问题：部分定义的 `review.semantics` 不满足契约第 7 节的字面门槛，以及部分关系缺少组装所需的绑定或观测条件。建议修正后定向复审，再正式登记 Stage 3 外审结论。

| 登记项 | 核验结果 |
|---|---|
| 审查人、时间 | Codex，2026-11-13 13:15:15（UTC+08:00） |
| 源码 revision | `07df01fce9192507bb9114e052e086fd794a44dc` |
| 源码树 SHA-256 | `3ac3aa95c947378a5ee3623610307950b465e60bab97c5fcfcc8e46b3f9fa4a7` |
| 候选文件 SHA-256 | `6f1f66537a1591aa23069140f52e75fad6e9232a8af479e8fc0913a89c4dd18b` |
| 契约 | 现行 `0.2.7`，按各定义声明的实际版本核验 |
| 审查方式 | 只读。未修改源码、共享定义、候选、交接页或台账。未运行应用、任务引擎、数据库或外部投递。 |

behavior-candidates.yaml[候选与清册](sandbox:/Users/yangyuhan/behavior-analyze/familie-ba-sak/ground-truth/projects/familie-ba-sak/behavior-candidates.yaml) · stage-3-handoff.md[Stage 3 交接](sandbox:/Users/yangyuhan/behavior-analyze/familie-ba-sak/ground-truth/projects/familie-ba-sak/reviews/stage-3-handoff.md) · reconstruction-progress.yaml[进度台账](sandbox:/Users/yangyuhan/behavior-analyze/familie-ba-sak/ground-truth/projects/familie-ba-sak/reconstruction-progress.yaml)

## 阻塞发现与关闭条件

| 发现 | 影响与复核证据 | 关闭条件 |
|---|---|---|
| **1. 第 7 节的定义状态门槛被放宽** | 候选清册给 208 项标记 `PASS_WITH_LIMITS`。实际定义中，71 项已纳入候选、10 项独立保留、1 项待确认使用 `review.semantics: INTERNAL_REVIEWED_WITH_LIMITS`。第 7 节只列 `INTERNAL_REVIEWED` 与符合条件的 `NEEDS_REVIEW` 两条组装路径。Stage 2 个人记录可证明语义审查范围，无法替代定义字段。涉及 43 个候选，27 条 `CONFIRMED_SOURCE_BOUNDED` 关系至少一端使用该枚举，其中 2 条已另设绑定阻塞。可从 `send-til-beslutter` 定义第 129437 行复核。 | 以版本化、可审查的方式对齐定义状态与契约，或明确补入该状态的兼容规则。重算受影响的 `sourcePathGate`，更新受审摘要，并逐用途保留个人记录中的限制。 |
| **2. 超期处理撤销的必填输入缺口未隔离** | `candidate.schedule-aged-treatment-dismissal` / `relation.aged-treatment-dismissal-enqueue`，候选第 4755 行。生产定义 `schedule` 第 4862 行仅绑定 `task`。`task.henlegg-behandling` 第 41 行还声明 `payload` 为必填。实际 `HenleggBehandlingTask.kt:31–32` 接收 `Task`，然后在 worker 内解码。候选没有 `assemblyBinding: BLOCKED`。 | 将 worker 根输入和 worker 内部解码结果区分清楚，复核版本化绑定。修复前把该关系限制为任务构造与保存观察。以缺少有效 payload 的 Task 复验，保留解码失败出口。 |
| **3. 经济对账的状态关系可在未观察到目标块时放行** | `candidate.finance-reconciliation` / `relation.finance-data-to-close-state`，候选第 1637 行。现有条件只要求同一 `transaksjonsId`、两个 worker 实际执行、查询无未发送块、Batch 未 `FERDIG`。`AvstemmingService.kt:70–75` 中，data worker 查不到自己的块会失败。`KonsistensavstemMotOppdragAvsluttTask.kt:34–56` 中，close 对空查询结果可继续。两者可同时满足候选条件，但本次 data 的 `erSendt` 标记没有被 close 观察到。 | 保留 close 的独立源码守卫及空集合路径。若采用 data 到 close 的状态关系，要求本次 `transaksjonsId + chunkNr` 对应行在 close 的查询结果中可见，且该行 `erSendt=true`。复验空查询、只返回其他块、目标块未发送三种情形。 |
| **4. 人工与自动决定共享保存点的限制未在候选中闭合** | `candidate.decision-review-and-execution`。四条人工 worker 关系已阻塞。`automatic-decision-service-call` 指向人工 HTTP 定义作为共享服务定位，而 `send-til-beslutter` 定义也内联了四个保存点，位于第 81405、103806、104385、104960 行，`continuations` 同样为空。候选没有明确把四条 worker 绑定限制继承到自动分支。 | 保留 `StegService.kt:305–333` 的直接服务调用、返回的 `Behandling` 和构造的批准 DTO。对自动分支四个保存点同步标记只可观察，或补齐各自版本化绑定。复验该关系不会重放人工 HTTP，也不会自动展开 worker。 |
| **5. 两处参数来源与源码不一致** | `payment-implementation` 的 `payment-hook-to-bisys` 把 metadata 列为消费项。`IverksettMotOppdragTask.kt:41–61` 仅将原 metadata 传给 status Task，Bisys Task 只设置类型和 `behandlingsId.toString()` payload。`internal-payment-reconciliation` 的 `internal-reconciliation-enqueue` 把生产端写成 `objectMapper` 序列化，实际 `OpprettInternKonsistensavstemmingTaskerTask.kt:27–43` 是生产端 `Int.toString()`、消费端 `objectMapper.readValue`。 | 修正两条关系的消费字段与转换说明。复验 Bisys 缺少父 metadata 时仍可构造，内部对账 worker 从实际数字文本解码。 |
| **6. 一条已阻塞关系仍错误记录响应身份** | `candidate.manage-external-complaint` / `relation.complaint-create-to-read`，候选第 8917 行。`KlageController.kt:26–47` 的创建响应是 `Ressurs.success(fagsakId)`，而候选写成创建返回投诉 ID。`KlageClient.kt:21–33` 的创建调用也没有返回投诉 ID。阻塞状态仍然正确。 | 将响应身份改为请求已有的案件 ID。继续要求调用方先后、远端创建后的可见性和结果匹配证据。 |

另有一项**历史定义结构问题**需要在使用时隔离。独立重复键扫描在 `op.http.skatteetaten-controller.finn-personer-med-utvidet-barnetrygd-test.yaml:1788,1794` 检出同一映射中的两个 `evidence`。宽松加载会覆盖前值。该定义哈希与 Stage 2 清单一致，当前归为 `STANDALONE`，没有候选关系依赖它。应保留其历史证据，并在合并证据键、通过严格解析前冻结该定义的独立组装用途。另有 9 个旧 outbox 声明使用裸定义 ID 作为 `definitionRef`，均已标记 `NOT_ADOPTED`。候选对这些声明的定位可解析，直接用作文件引用会失败。 dsl-contract.md[契约第 7 节](sandbox:/Users/yangyuhan/behavior-analyze/familie-ba-sak/ground-truth/projects/familie-ba-sak/dsl-contract.md) · stage-2-file-inventory.yaml[Stage 2 受审清单](sandbox:/Users/yangyuhan/behavior-analyze/familie-ba-sak/ground-truth/projects/familie-ba-sak/reviews/stage-2-file-inventory.yaml)

## 清册、历史版本与覆盖

- 复算得到 **170 个 Endpoint、39 个 continuation**，共 209 个唯一身份。Endpoint ID 与源码清单及进度台账一致。**62 个候选、195 次定义引用、184 个被引用定义**，参与者引用、声明版本和候选反向索引一致。处置为 **183 项纳入候选**（145 Endpoint、38 continuation）、**25 项独立保留**（均为 Endpoint）、**1 项待确认**（仅定位的 continuation）。按版本 `0.2.0` 至 `0.2.7` 分别为 **18 / 14 / 43 / 47 / 19 / 11 / 56 / 1**。46 个旧 Behavior 的 98 条操作线索与固定清单路由及反向索引一致。
- Stage 2 已正式登记 `PASSED`，登记时间为 2026-11-12 20:30（UTC+08:00）。`stage-0-audit.py --verify-source` 的源码和依赖元数据基线均 `PASS`，解析后的依赖版本及运行时构建可复现性仍缺证。Stage 2 登记后清单 **258 项**（200 修改、58 新增、0 删除），SHA-256 为 `e73a6356a47b1f1f62116b29e7a12387aaeccad751ff05f3a0ec9371cf595559`。**209 份定义**均匹配受审哈希和个人记录索引，4 份批次记录哈希一致。原始 Stage 2 外审报告中的 257 项是登记前清单。
- 当前树相对登记后清单只出现一项已列文件哈希差异，即 `reconstruction-progress.yaml` 从 `80b4c5bd…4572` 到 `b06bdafb…ed6f`，另有 Stage 3 候选和交接页两个新增路径。历史联合门禁直接跑当前树时，也因 Stage 3 已执行而触发 `Unauthorized later stage state: 3`。我核验了当前 Stage 3 台账块、汇总及原有 Stage 2 登记证据。历史台账原字节未取回，无法独立证明该台账的逐字节改动范围。
- Stage 2 四份派生分别重算为 **209 / 402 / 712 / 2,306**。按实际日期运行，四份的生成字段均只有 `date` 从 `2026-11-12` 变为 `2026-11-13`。在进程内固定登记日后，四份生成字段差异均为零。历史联合检查器的 `--verify-derived` 本身只比较 validation 和 unresolved，所以该命令只报告两个日期差异。另跑的 `stage-2-contract-check.py` 返回 209 项、0 错误、0 警告。 stage-2-external-review-2026-11-12-2030.md[Stage 2 正式外审证据](sandbox:/Users/yangyuhan/behavior-analyze/familie-ba-sak/ground-truth/projects/familie-ba-sak/reviews/stage-2-external-review-2026-11-12-2030.md) · stage-2-validation.yaml[个人记录索引](sandbox:/Users/yangyuhan/behavior-analyze/familie-ba-sak/ground-truth/projects/familie-ba-sak/reviews/stage-2-validation.yaml)
- **覆盖统计**为 70 条关系、40 个可定位关系节点、48 项未采用的 continuation 声明、36 个未采用的调度节点。候选内共复算出 577 次源码锚点出现、334 个不同路径与行段、117 个文件，其中关系自身引用 81 个文件中的 158 个不同路径与行段。51 条标为源码确认，其中 3 条另设绑定阻塞，19 条标为 `BLOCKED`。92 个条件是已确认关系中登记的条件条目数。本次逐条审阅关系及参数说明，直接对照关系锚点的相关源码分支，并针对下表路径做了额外追踪和反例复验。117 个文件是锚点覆盖，未作为完整方法链的语义复审数量。

## 六项已有定义发现

| 发现 | 独立复核与影响 |
|---|---|
| `S3-DEF-DECISION-CONTINUATION-REFERENCES` | `BeslutteVedtak.kt:77–120,165–204` 证实四个保存点。完成审核任务发生在批准判断之前，使用 `!erManuellMigrering || !behandlingErAutomatiskBesluttet`。支付、归档、完成处理走各自批准后的分支，归档另查发信条件，完成处理限技术变更或特定迁移日期变更。人工定义四节点为 `ACTION/WRITE`，`continuations: []`。四条人工关系隔离正确。自动调用者的继承缺口见发现 4。 |
| `S3-DEF-BIRTH-TASK-BINDING` | `BehandlingController.kt:73–87` 构造并保存 Task，`BehandleFødselshendelseTask.kt:45–50,101–114` 从 Task 解码，工厂计算延后七天的触发时间。实际目标输入已经是 `task`，主入口的声明只传 `request`，执行节点同时传 `request` 和 `task`。候选发现中的“现有声明用 request”应明确指生产入口声明。主入口绑定阻塞有效。`TestVerktøyController.kt:90–100` 的测试入口有环境守卫，其 `saveTask` 节点只绑定 `task`，与目标根输入一致。 |
| `S3-DEF-RATE-SCAN-EXTRA-SCOPE` | `SatsendringController.kt:98–105` 使用 `scope.launch`，`SatsendringService.kt:31–57` 的显式业务参数只有 `callId`。实际调度节点和声明同时传 `callId`、`scope`。候选已阻塞原绑定。可保留闭包捕获 UUID 与启动观察。 |
| `S3-DEF-OUTBOX-WAIT-BINDING` | 暂停、调整、恢复三个定义均向相同轮询 continuation 声明 `type/typeId`，目标实际输入为 `poll`。`SettPåVentService.kt:36–38,79–82,107–109` 先发布事件，再保存等待记录。listener 是否实际调用、映射是否返回非空、写入的具体行是否对 poll 可见分别判断。候选阻塞有效。 |
| `S3-DEF-PUBLISH-DECISION-INPUT` | `StatusFraOppdragTask.kt:50–56` 回调保存完整 Task。`PubliserVedtakV2Task.kt:22–43` 在 worker 内读取 `task.payload.toLong()`，而目标定义对外声明 `payload:String`，生产节点传 `task`。候选已阻塞原绑定。 |
| `S3-DEF-AUTOBREV-AGE-EXTRACTION` | `AutobrevTask.kt:29–59` 先保存年龄任务，再处理小儿补贴停发任务。年龄 worker 在 `SendAutobrev6og18ÅrTask.kt:26–33` 解码并检查月份。受审定义仍为 `extraction: IN_PROGRESS`，候选明确限定为定位。其保存动作可在父 worker 源码中观察，年龄 worker 的路径继续待证。 |

上述三条源码已确认但绑定阻塞的关系是 `birth-event-enqueue`、`rate-diagnostic-dispatch` 和 `status-hook-to-statistics`。每条关系的 `assemblyBinding` 均为 `BLOCKED`。其生产者、消费者的 `relationshipUses` 仍显示通用的源码确认措辞，复审时应验证所有组装入口都会读取关系级阻塞。

## 独立请求和代表性反例

| 场景 | 实际源码与候选结论 |
|---|---|
| 暂停后调整或恢复 | `SettPåVentController.kt:27–67` 是三个独立请求，各自鉴权。调用者提供同一个可信 `behandlingId`，调整还需本次请求的期限及原因。响应源码投影为 `Ressurs<RestUtvidetBehandling>`，本地 DTO 有 `behandlingId` 字段，实际信封路径未证，也无需从该响应取值。消费时，`SettPåVentService.kt:25–38,63–118` 重查活跃记录。缺失时调整抛 `Feil`、恢复抛 `FunksjonellFeil`，关系均不采用。到期 worker 在 `TaBehandlingerEtterVentefristAvVentTask.kt:20–28` 对严格早于今天的记录直接调用 service，service 仍重查当前状态。 |
| 案件、投诉资格、费率资格、税务人员 | `FagsakController.kt:46–60` 的案件响应为 HTTP 201，`RestMinimalFagsak.kt:84–89` 可定位 `id:Long`。处理创建另收 `NyBehandling`，并在 `BehandlingService.kt:65–76` 重查案件和处理状态。`EksternKlageController.kt:33–66`、`KlageService.kt:85–106` 表明资格判断和创建分别读取当前案件并计算资格。费率同步入口再次校验旧费率。税务两端分别读取数据模式开关，期间入口独立使用 `identer/aar` 查询。固定客户端顺序和实际成功报文均缺证。上游 ID 或字段缺席时不得代填。 |
| 人工预览、决定 PDF、提交后人工决定 | 预览与发送各收自己的目标和请求体，发送重新生成。决定 PDF 写入和读取各以 `vedtakId` 查找，读取还需要当前 PDF 存在及权限成立。提交与人工决定各收已有处理 ID，决定请求另需 DTO、权限和当前复核状态。三个场景均缺少所主张的实际跨请求顺序或可见性证据。 |
| 对账可见未发送块 | `KonsistensavstemMotOppdragAvsluttTask.kt:34–46` 先检查未发送块，有则抛 `RekjørSenereException`，计划延后 15 分钟。此检查在 `FERDIG` 判断之前。空结果可继续的反例见发现 3。start 独立安排 close，finder 可跳过，dry-run 仍可能写本地状态。 |
| 上游参数缺席、任务只保存 | `StegService.kt:309–319` 中，提交步骤没有可用的正常返回对象时无法到达自动决定调用。出生测试入口保存 Task 后即可返回，worker 必须另有实际收到并解码的证据。同样的区分适用于养老金 HTTP 202、支付回调以及诊断线程启动。 |
| 轮询没有对应 outbox 行 | `SaksstatistikkEventListener.kt:19–46` 只在实际收到事件且映射非空后保存。`SaksstatistikkScheduler.kt:19–45` 在 leader 守卫内独立轮询，repository 查询仅筛 `sendtTidspunkt IS NULL`。空集合或只有其他行均不能关联这次请求。`KafkaProducer.kt:79–91,197–204` 还显示真实发送和模拟实现均可写发送时间，仅凭标记不足以确认外部投递。 |

直接源码语义核验的主要范围还包括 `IverksettMotOppdragTask.kt:30–95`、`StatusFraOppdragTask.kt:41–56`、`StatusFraOppdrag.kt:35–97` 的保存顺序、回执分流和独立回调，`KonsistensavstemmingController.kt:31–69`、`KonsistensavstemMotOppdragStartTask.kt:25–85`、finder `28–67`、data `22–33`、`AvstemmingService.kt:52–143` 的 DTO 与状态流转，`ForvalterController.kt:111–118`、`ForvalterService.kt:143–208` 的线程、分页 async 和 await，及 `DokumentService.kt:74–134,210–234`、`JournalførVedtaksbrev.kt:73–127,211–223`、`DokumentDistribueringService.kt:51–87` 的 Map 条目、收件人分流和死亡无遗产地址 fallback。源码锚点全集可按候选 YAML 各关系的 `sourceEvidence` 复核。

## 逐候选交接范围

以下是**关闭本轮阻塞并正式登记 `PASSED` 后**可交 Stage 4 的范围。表中关系省略 `relation.` 前缀。所有入口还须逐定义通过第 7 节。源码直接调用保留在原执行根中，独立请求保留各自入口和现态读取，worker 只沿有证据的任务身份和激活条件关联。

| 候选（省略 `candidate.`） | 可保留的路径与等待证据 |
|---|---|
| `open-case-and-treatment` | 保留两个独立入口及处理创建到 Gosys、Infotrygd 的条件保存。`case-id-to-treatment` 等客户端或操作规程、成功信封和案件可读证据。 |
| `birth-event-handling` | 测试入口按环境守卫绑定实际 Task。已启动出生 worker 的人工评估、费率更新、Infotrygd 三支可按源码条件使用。主入口 `birth-event-enqueue` 只观察保存，等待修正绑定。 |
| `transition-benefit-notice` | 保留原 ident 字符串的 Task 保存及独立 worker 路径。 |
| `identity-change-event` | 仅在 `identSkalLeggesTil` 为真时保留任务关系，忽略分支可正常返回。 |
| `pension-annual-export` | 保留年份守卫、UUID 关联和独立 worker。HTTP 202 只证实该入口返回关联值。 |
| `manage-treatment-wait` | `existing-wait-to-update`、`existing-wait-to-resume` 仅作为操作人员提供同一 ID、且消费时确有活跃记录的独立请求路径。无证据支持由首次响应自动发起后续请求。 |
| `finance-reconciliation` | run 和 dry-run 分开使用。保留 start、finder、data、close 的保存与独立执行。`finance-data-to-close-state` 按发现 3 补足目标块的观测条件。 |
| `complaint-reassessment` | 保留资格、创建各自入口。`complaint-eligibility-to-create` 等客户端顺序及实际资格响应，创建仍重算。 |
| `decision-review-and-execution` | 保留提交和人工决定各自入口，以及自动分支的直接服务调用。`submit-to-manual-decision` 等调用规程与当前复核状态可读证据。`decision-to-payment-task`、`decision-to-archive-task`、`decision-to-finalization-task`、`decision-to-finish-review-task` 四条只观察保存，等版本化绑定。 |
| `payment-implementation` | 保留支付和回执的独立回调、status 保存、三种 `KVITTERT_OK` 分流、Infotrygd 与追偿后归档。Bisys 参数说明按发现 5 修正。`status-hook-to-statistics` 等 Task 到 payload 的边界绑定。 |
| `send-treatment-letter` | 保留按归档 Map 条目保存分发 Task，及模板条件下直接调用等待 service。`send-treatment-letter-optional-preview` 等调用规程。若要求字节一致，需对应输入、状态及比较证据。 |
| `send-case-letter` | 保留案件入口分发，实际 DTO 的处理 ID 可空。`send-case-letter-optional-preview` 的关闭条件同上。 |
| `stored-decision-pdf` | 分别保留写、读入口。`decision-pdf-write-read` 等同一决定的实际顺序、可见性和读回版本身份。 |
| `inspect-payment-share-limit` | 保留线程捕获 `callId` 及当前页闭包，沿实际 async 执行、await、取消边界使用。 |
| `inspect-missing-rates` | `rate-diagnostic-dispatch` 只观察协程启动和 `callId` 捕获，等待移除业务绑定中的 `scope`。 |
| `rate-update` | 保留四条实际任务保存路径和各独立入口。`rate-precheck-to-sync` 等客户端顺序、布尔响应和消费时复查证据。 |
| `schedule-aged-treatment-dismissal` | 保留日期、当前 ID 转换与 Task 保存观察。`aged-treatment-dismissal-enqueue` 等必填输入缺口关闭。 |
| `internal-payment-reconciliation` | 修正 `Int.toString()` 后保留启动、分块保存和 async 财务查询。财务结果只在实际 `await` 正常返回后可消费。 |
| `schedule-automatic-letters` | 保留测试入口、父 worker 的源码顺序及小儿补贴停发分支。`autobrev-age-enqueue` 只用于定位和观察保存，等定义追踪状态复核。 |
| `resume-expired-treatment-waits` | 保留测试入口保存及到期 worker 的直接 service 调用。实际恢复依赖重查后活跃记录和可恢复状态。 |
| `archive-and-distribute-decision` | 保留普通与特殊收件人分发、自动分发后完成处理、死亡无遗产地址 fallback。fallback 使用清空 `behandlingId` 后的新 Task。非数字化收件人且地址未知的分支只记日志。 |
| `tax-benefit-reporting` | 分别保留人员和期间入口。`tax-people-to-periods` 等调用规程、成功报文和两次数据模式证据。 |
| `maintain-running-case-status` | 分别保留查询、更新。`case-status-preview-to-update` 等操作顺序，若要认定同一集合，还需受约束的同一快照。 |
| `publish-case-statistics-outbox` | 发布与 poll 各自保留。`wait-statistics-to-independent-poll` 等实际 listener、具体行 ID 或功能 UUID、可见性及 poll 命中证据。 |
| `derive-treatment-result` | 分别保留校验、计算入口。`prevalidation-to-treatment-result` 等调用顺序和可读响应。计算入口仍读取并校验当前状态。 |
| `archive-incoming-documents` | 分别保留归档和关联任务。`journal-archive-to-task-link` 等操作顺序及任务、归档、处理归属证据。 |
| `assess-recovery` | 分别保留本地追偿选择和手工追偿入口。`local-choice-to-manual-recovery` 等调用方顺序及远端引用与本地处理归属。 |
| `manage-external-complaint` | 分别保留投诉创建和查询。修正案件 ID 身份后，`complaint-create-to-read` 仍等真实顺序、远端可见性和结果匹配。 |

其余 **34 个候选**各自只交独立入口，候选内多个入口保留其各自触发和守卫：

- `register-application`、`register-institution-and-guardian`、`maintain-treatment-person-basis`、`change-treatment-theme`、`change-treatment-unit`、`maintain-other-eligibility`、`maintain-eligibility-periods`、`validate-eligibility`。
- `inspect-payment-simulation`、`maintain-payment-adjustment`、`adjust-small-child-supplement`、`maintain-eea-competence`、`maintain-foreign-period-amount`、`maintain-exchange-rate`、`maintain-retroactive-correction`、`maintain-decision-correction`、`maintain-incorrect-currency-period`、`maintain-eea-reimbursement`、`maintain-decision-period-reasons`。
- `dismiss-treatment`、`maintain-letter-recipients`、`manage-gosys-task`、`replay-benefit-statistics`、`repair-payment-orders`、`backfill-benefit-dates`。
- `query-infotrygd`、`query-bisys-extended-benefits`、`query-pension-child-benefits`、`inspect-case`、`inspect-treatment`、`read-archive-material`、`read-person-register`、`lookup-business-partner`、`inspect-migrated-case-status`。

19 条原 `BLOCKED` 关系都有可定位的阻塞原因。可继续保留证据不足的路径及用途限制。复审应核对修订后的候选哈希、受影响定义的受审版本、失败与参数缺席反例，以及 Stage 4 对事务可见性、HTTP 序列化、任务激活、回调和外部投递限制的继承。