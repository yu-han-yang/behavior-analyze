# Stage 4 独立外审建议 `CHANGES_REQUESTED`

审查人 **Codex**，审查时间 **2026-11-14 12:29:23 至 12:38:56（UTC+08:00）**。源码 revision 为 `07df01fce9192507bb9114e052e086fd794a44dc`，源码树 SHA-256 为 `3ac3aa95c947378a5ee3623610307950b465e60bab97c5fcfcc8e46b3f9fa4a7`，契约版本为 `0.2.8`。本轮仅做只读审查。Stage 4 正式外审状态仍为 `PENDING`，Stage 5 仍为 `NOT_STARTED`。reconstruction-progress.yaml:2019[阶段台账](sandbox:/Users/yangyuhan/behavior-analyze/familie-ba-sak/ground-truth/projects/familie-ba-sak/reconstruction-progress.yaml:2019)

两项检查器均返回 `PASS`。独立反例复现了三项实质问题，涉及默认结果的引用可用性、场景与实际分支的一致性，以及 `pageRead` 在原始 CALL 信封中的效果身份。

## 实质问题与关闭条件

| 问题与定位 | 复验证据及影响 | 关闭条件 |
|---|---|---|
| **1. 默认 UNKNOWN 分支读取缺席的 CALL 信封。** 涉及 145 个 CALL 的 UNKNOWN 场景，其中 119 个 CALL 的默认 END 还有受影响的效果投影，共 127 条。例见 `candidate.manage-treatment-wait` 的 `place → placeUnknown`，以及 `candidate.finance-reconciliation` 的 `run → runUnknown`。 | 用空结果环境求值，两者均选中 default，随后 `waitRecord`、`batchInsert` 等效果条件直接读取 `$calls.<id>.result`。按契约 §5 求值会报不可用引用。145 个 UNKNOWN 场景也无条件声明 `preservedCallResult`。检查器的空信封用例只读 END 的业务状态，未求值效果条件或场景断言。 behaviors.yaml:3699[暂停默认 END](sandbox:/Users/yangyuhan/behavior-analyze/familie-ba-sak/ground-truth/projects/familie-ba-sak/assembled-behaviors/behaviors.yaml:3699) · stage-4-check.py:249[检查器](sandbox:/Users/yangyuhan/behavior-analyze/familie-ba-sak/ground-truth/projects/familie-ba-sak/reviews/stage-4-check.py:249) | 用 `exists` 支配每个信封解引用，或显式区分信封缺席和信封存在但结论未知。增加端到端离线断言，覆盖无信封直接结束、信封存在时保留已知失败和效果，以及不生成虚假的效果实例。 |
| **2. 成功场景与失败场景可以同时命中。** 涉及 150 条成功或 no-op 场景中的 145 条。优先路径复现于暂停三个 CALL、正式及 dry-run 对账，以及 `candidate.decision-review-and-execution` 的两个 `invoke`。 | 输入匹配源码成功终点的 `200/SUCCESS`，同时给出已确认且须传播的技术失败。实际 `resultHandling` 按首匹配执行 `PROPAGATE_FAILURE`，但 `Outcome1` 与 `Failure` 的 `pathCondition` 同时为真，成功场景仍承诺 `SUCCESS`。这会让基于场景生成的验收断言与实际执行冲突。 behaviors.yaml:7783[提交决定场景](sandbox:/Users/yangyuhan/behavior-analyze/familie-ba-sak/ground-truth/projects/familie-ba-sak/assembled-behaviors/behaviors.yaml:7783) | 让场景从实际选中的结果分支派生，或在每条场景显式排除更早命中的条件。复验两种信封：确认的终止性失败优先传播并保留已有效果，源码已处理的局部失败可随可用结果保留，且只命中实际选中的场景。 |
| **3. `pageRead` 的隔离只覆盖 Behavior END 投影。** 涉及 `candidate.lookup-business-partner` 的 `behavior.samhandler-controller.sok-samhandlerinfo-fra-navn` / `invoke`。 | 外层 `page` 在第 1846 行声明 `pageRead`，真实 `pageHttpRequest` 在第 1969 行再次声明同一 ID。展开 YAML 别名后共有 **17 处效果处置引用，对应 14 个独立条目**，覆盖校验失败、页内及辅助函数失败、循环失败和成功信封。所有条目的 `sourceStep` 均为 `pageHttpRequest`，部分条件仍用外层 `page` 判定。URI 创建或前置日志失败时已进入外层动作，但 POST 尚未派发。正式 CALL 会保留原信封，失败分支还会传播该信封，因此处置表中的 `excludedEffectIds` 和空的 Behavior END 投影不足以隔离原信封的歧义。 op.http.samhandler-controller.sok-samhandlerinfo-fra-navn.yaml:1846[共享定义](sandbox:/Users/yangyuhan/behavior-analyze/familie-ba-sak/ground-truth/projects/familie-ba-sak/endpoint-facts/definitions/op.http.samhandler-controller.sok-samhandlerinfo-fra-navn.yaml:1846) · stage-4-disposition.yaml:16041[采用处置](sandbox:/Users/yangyuhan/behavior-analyze/familie-ba-sak/ground-truth/projects/familie-ba-sak/reviews/stage-4-disposition.yaml:16041) | 保留唯一的真实 POST 生产节点，并让所有消费者用该节点及实际页迭代定位。另一种可复审的处理是将采用范围缩到明确的响应和业务结果边界，原信封可留作证据，任何消费或验收均不解析该歧义效果。复验无条件参数、URI 或前置日志失败、POST 超时、已收到响应后出错，以及前页成功后当前页失败。 |

另有一项检查器缺口。内存反例证明 `StrictLoader` 会拒绝普通重复键，但接受同一映射中重复的 `<<` 合并键。两份正式 Stage 4 YAML 都没有合并键，当前文件未受影响。若继续声明新交付 YAML 严格拒绝重复键，应拒绝合并键，或明确其规则并加入重复合并键反例。stage-4-check.py:41[加载器](sandbox:/Users/yangyuhan/behavior-analyze/familie-ba-sak/ground-truth/projects/familie-ba-sak/reviews/stage-4-check.py:41)

## 已核验的组装与源码边界

- **组装与关系。** 独立复算 **62 个候选、142 个 Behavior、145 个 HTTP CALL、145 个去重 Endpoint、194 次定义用途、70 条关系**。194 次用途包括 148 次 HTTP 用途、44 次独立 continuation 用途和 2 次受限片段用途，独立 continuation 去重为 36 个。逐条对照 70 项候选关系、处置、守卫和绑定定位。44 条条件关系包含 36 条 Task 边界、3 条内存派发、2 条引擎回调、2 条独立请求关联和 1 条观察状态关联。另有 3 条原根直接调用、19 条阻塞和 4 条源码观察。140 个 Behavior 各有单一 CALL，暂停和对账的两个 Behavior 用互斥选择，每次执行最多一个 CALL。共享定义承载内部事务、循环和服务调用，处置表记录跨执行根关联，分拆理由与现有证据相符。stage-4-disposition.yaml[逐项处置](sandbox:/Users/yangyuhan/behavior-analyze/familie-ba-sak/ground-truth/projects/familie-ba-sak/reviews/stage-4-disposition.yaml)
- **暂停与人工、自动决定。** `place/update` 绑定同一来源的可信 `Long behandlingId` 和 `/frist`、`/årsak`，`resume` 只绑定路径 ID。后续请求独立查活跃等待记录。缺行、选中不同处理、更新时间与原因均未变、状态不可恢复或前序证据不可用时，不采用关联。提交决定与人工决定分别绑定 `behandlendeEnhet` 查询参数和决定 DTO。自动路径仅在提交步骤正常返回并通过重新求值的条件后，使用该步骤返回的 `Behandling` 和源码构造的 `GODKJENT` DTO，在原根调用服务。人工审批四处 worker 绑定阻塞也由自动路径的对应保存点继承。三条原根调用分别是自动决定、人工信暂停和到期恢复。直接核对范围为 `SettPåVentController.kt:27–67`、`SettPåVentService.kt:25–118`、`SettPåVentUtils.kt:9–64`、`BehandlingStegController.kt:116–162`、`StegService.kt:305–333`、`SendTilBeslutter.kt:67–99`、`BeslutteVedtak.kt:48–203`、`DokumentService.kt:74–134,210–234`、`TaBehandlingerEtterVentefristAvVentTask.kt:20–28`。响应组装可能在写操作后失败，因此失败结果仍须保留已达效果。behaviors.yaml:3286[暂停组装](sandbox:/Users/yangyuhan/behavior-analyze/familie-ba-sak/ground-truth/projects/familie-ba-sak/assembled-behaviors/behaviors.yaml:3286) · stage-4-disposition.yaml:4302[自动决定处置](sandbox:/Users/yangyuhan/behavior-analyze/familie-ba-sak/ground-truth/projects/familie-ba-sak/reviews/stage-4-disposition.yaml:4302)
- **正式与 dry-run 对账及后台边界。** `/run` 绑定请求中的 `triggerTid`，`/dryrun` 无 body 并取源码当前时间。两端分别生成 UUID、保存 Batch 和 start Task。start 在自己的执行根安排 finder 和 close。空查询或只返回其他块时，close 可按自身守卫继续，`data → close` 关联跳过。关联要求实际读到同 UUID、同块号且 `erSendt=true`，无未发送块，且 Batch 尚未 `FERDIG`。已有 `erSendt=true` 可使 data 重试直接返回，标记也不能单独证明本次投递，dry-run 同样会写该标记。另核对了 36 条 Task 保存边界、3 条内存派发、2 条 `onCompletion` 和 4 条仅观察路径。保存、实际激活、独立 worker、实际回调分别举证。直接核对 `KonsistensavstemmingController.kt:31–69`、`StartTask:25–85`、`FinnPerioderForRelevanteBehandlingerTask:28–67`、`DataTask:22–32`、`AvsluttTask:30–56`、`AvstemmingService.kt:48–142`，以及两个支付任务的 `doTask/onCompletion`、诊断线程和对账协程的捕获与 `await`。超期撤销额外根输入、支付统计 Task 的 metadata 写回仍是受限片段。stage-4-disposition.yaml:3428[对账状态关系](sandbox:/Users/yangyuhan/behavior-analyze/familie-ba-sak/ground-truth/projects/familie-ba-sak/reviews/stage-4-disposition.yaml:3428)
- **CALL 信封、body 与路由。** 当前各可执行路径最多一个 HTTP CALL，跨 CALL 集合投影缺失不要求拼接前序请求信封。已确认业务拒绝或传输失败走传播，有明确源码终点的正常结果才进入成功分支，只有 200 时落 UNKNOWN。三处真正可空的 body 是 `lagre-tilbakekreving-og-ga-videre-til-neste-steg`、`hent-person-enkel`、`hent-person`。显式 null 与缺席 body 保持区分，缺席时的 wire 行为待证。另在追缴预览输入上发现同样的通用说明，但该源码 DTO 和正式绑定均为非空，建议修正说明。145 条路由与共享定义一致。旧索引中复议创建路由少了尾斜杠，正式 CALL 保留源码第 49 行声明的尾斜杠。失败映射另对照了 `ApiExceptionHandler.kt:38–103`，`pageRead` 另对照了 `SamhandlerController.kt:45–69`、`InstitusjonService.kt:28–38`、`SamhandlerKlient.kt:35–44` 和 `EksternTjenesteKaller.kt:35–49,74–107`。behaviors.yaml:45007[追缴预览绑定](sandbox:/Users/yangyuhan/behavior-analyze/familie-ba-sak/ground-truth/projects/familie-ba-sak/assembled-behaviors/behaviors.yaml:45007) · EksternKlageController.kt:49[复议源码路由](sandbox:/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/ekstern/EksternKlageController.kt:49)

## 工具与历史兼容证据

- `stage-0-audit.py --verify-source` 核对了 `src` 下 **1,532** 个文件、revision、工作树与树摘要。依赖元数据检查确认基线所列八个构建或锁定文件仍缺席。依赖解析版本、运行时构建可复现性、HTTP wire、数据库可见性、任务引擎和外部投递均无实测证据。
- `stage-4-check.py` 复验了结构、共享路由、参数声明、逐用途引用、关系分类和归档。返回 **1,204** 项 CALL/输入、**19** 项暂停/对账、**214** 项关系门槛离线断言，以及 **36** 条 Task 保存边界。对账用例使用内置行匹配函数，门槛用例使用布尔组合，CALL 用例使用构造结果信封。工具结果的范围止于这些离线检查。
- Stage 3 已有带审查人、时间、范围和证据哈希的正式 `PASSED`。Stage 2 登记后清单 **258 项中 256 项**逐字节通过，另两项为已有迁移登记的契约和台账。四个历史批次只在匹配清单哈希且引用精确匹配 `/records/<index>` 时走旧 `CSafeLoader`。内存改动一个字节即被拒绝，`/records/61/definitions`、`/records/061` 和非记录路径也未获得兼容读取。批次 1 的 `/records/61` 解析为 `task.konsistensavstem-data`。旧 Behavior 复点 **46 项**，旧摘要及旧 Behavior 归档均匹配源码清单和迁移台账。stage-3-external-review-2026-11-13-143337.md[Stage 3 登记](sandbox:/Users/yangyuhan/behavior-analyze/familie-ba-sak/ground-truth/projects/familie-ba-sak/reviews/stage-3-external-review-2026-11-13-143337.md) · stage-4-check.py:80[历史读取实现](sandbox:/Users/yangyuhan/behavior-analyze/familie-ba-sak/ground-truth/projects/familie-ba-sak/reviews/stage-4-check.py:80)

## 核验哈希

以下路径相对于 GT 根目录。台账一行为本轮读取的快照哈希。

| 文件 | SHA-256 |
|---|---|
| `assembled-behaviors/behaviors.yaml` | `e92acea18d19529cb4e37a7aa28ac717656fe96bc2a9cb551be995a0fec78f5d` |
| `assembled-behaviors/assembly-summary.md` | `abf53970a4d1d62db79edcfdbeac45ee8b3cb042970941bae1c41a3bb5c1bc19` |
| `reviews/stage-4-disposition.yaml` | `ea8dddb80f9585d390b08473dbb22e62a344f9f062a627d8af550725731735dd` |
| `reviews/stage-4-handoff.md` | `81271b68831ff96d7788e5106bd327bd3e02a63a81cd55c18e1ac3e45560abd1` |
| `reviews/stage-4-check.py` | `f7a36fbbce164ed837f113d0b8f74a5b8e3c3b059f0182c6dbe8902f8d1929a4` |
| `behavior-candidates.yaml` | `d9b4a0627396f375373b3b00c1f0ad4e70ea8fc08b314134a5e55b456240da05` |
| `dsl-contract.md` | `25e5425abe3e228bd11b1766c6b90db5bf4f497157d068f96b4304c8eefbc49e` |
| `reconstruction-progress.yaml` | `32c19aaf43471cc02e87aab5e8a78e6720ae196de6fb937fa9322bd5718c0817` |
| `reviews/stage-3-external-review-2026-11-13-143337.md` | `4656d369f063983b6b44646ae3279c47c5228035129b600b7cb0b4f3cf8e4d14` |
| `reviews/stage-2-file-inventory.yaml` | `e73a6356a47b1f1f62116b29e7a12387aaeccad751ff05f3a0ec9371cf595559` |
| `assembled-behaviors/legacy/behaviors.yaml` | `432428b7aee228be45ed4dd8e9513c84d86c19d95965abbfb4ca0e8e7cc896c7` |
| `assembled-behaviors/legacy/assembly-summary.md` | `fb3a4555697dd076828d3466f89cd955d1e71e1b75af031bd1bbe613e696a797` |