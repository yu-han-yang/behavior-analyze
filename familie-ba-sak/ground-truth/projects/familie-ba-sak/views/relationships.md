# 关系与执行边界

[返回索引](README.md)

由受审 DSL 和 Stage 5 许可生成。节点链接中的片段按 YAML 路径定位。

# 原执行根的同步调用

## relation.automatic-decision-service-call

DIRECT_SHARED_SERVICE_CALL

[源定义](../behavior-candidates.yaml#/candidates/8/relationships/5) · [逐项许可](../reviews/stage-5-acceptance.yaml#/relationships/25) · [生成许可](../reviews/stage-5-acceptance.yaml#/stage6Generation/originalRootRelationshipIds/0)

**PASSED** · 仅在生产根展开实际同步服务调用。
  目标 HTTP 仅定位。

- 生产方 `op.http.behandling-steg-controller.send-til-beslutter` · 关联方 `op.http.behandling-steg-controller.iverksett-vedtak`
- 同步服务调用位于 [原执行根](endpoint-02-part-2.md#ophttpbehandling-steg-controllersend-til-beslutter)。 目标 HTTP 源码定位 [`endpoint-facts/definitions/op.http.behandling-steg-controller.iverksett-vedtak.yaml`](../endpoint-facts/definitions/op.http.behandling-steg-controller.iverksett-vedtak.yaml)。
- `sourceNodeIds` `["sendCallerAutomatic", "sendApprovedDTO", "sendAutomaticApprovalRunner"]`
- 守卫 · 先完成提交处理，随后独立求值的自动决定谓词为真。
- 守卫 · behandlingEtterBeslutterSteg 正常可用。
- 同值或参数 · 提交步骤正常返回的 Behandling 与源码构造的 RestBeslutningPåVedtak(Beslutning.GODKJENT) → StegService.håndterBeslutningForVedtak 的两个参数 · Behandling / RestBeslutningPåVedtak
  - 值来源 · 保留真实返回对象；决定 DTO 从源码字面枚举构造，不经 HTTP。
  - 可用条件 · 先完成提交处理，随后独立求值的自动决定谓词为真。
  - 可用条件 · behandlingEtterBeslutterSteg 正常可用。
- `producerCall` `{"behaviorId": "behavior.behandling-steg-controller.send-til-beslutter", "callId": "invoke"}`
- `unavailable` `自动谓词为假时返回提交步骤的处理；提交未正常返回或参数不可用时不可进入直接调用。人工 HTTP 与后续 worker 均不可由本关系发起。`
- [`direct call with synthesized approval`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/StegService.kt#L305-L333) · [`other handler calls same service`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/BehandlingStegController.kt#L148-L161)

## relation.manual-letter-wait-service

DIRECT_SHARED_SERVICE_CALL

[源定义](../behavior-candidates.yaml#/candidates/10/relationships/2) · [逐项许可](../reviews/stage-5-acceptance.yaml#/relationships/38) · [生成许可](../reviews/stage-5-acceptance.yaml#/stage6Generation/originalRootRelationshipIds/1)

**PASSED** · 仅在生产根展开实际同步服务调用。
  目标 HTTP 仅定位。

- 生产方 `op.http.dokument-controller.send-brev` · 关联方 `op.http.sett-pa-vent-controller.sett-behandling-pa-vent`
- 同步服务调用位于 [原执行根](endpoint-02-part-3.md#ophttpdokument-controllersend-brev)。 目标 HTTP 源码定位 [`endpoint-facts/definitions/op.http.sett-pa-vent-controller.sett-behandling-pa-vent.yaml`](../endpoint-facts/definitions/op.http.sett-pa-vent-controller.sett-behandling-pa-vent.yaml)。
- `sourceNodeIds` `["manualWaitingTemplate", "manualWaitRequest", "manualWaitTx"]`
- 守卫 · 处理非空且模板 setterBehandlingPåVent()，前序任务保存路径正常走完。
- 守卫 · 本次服务计算出的日期及原因均可用。
- 同值或参数 · 实际 loaded treatment.id、now 加模板天数、模板等待原因 → SettPåVentService.settBehandlingPåVent 的三个参数 · Long / LocalDate / SettPåVentÅrsak
  - 值来源 · 天数由模板计算；可选周数按源码乘 7 后转 Long；源码直接调用共享服务，HTTP 入口无调用边。
  - 可用条件 · 处理非空且模板 setterBehandlingPåVent()，前序任务保存路径正常走完。
  - 可用条件 · 本次服务计算出的日期及原因均可用。
- `producerCall` `{"behaviorId": "behavior.dokument-controller.send-brev", "callId": "invoke"}`
- `unavailable` `模板条件不成立、处理为空或所需值不可用时无此调用；候选不补发等待 HTTP 请求。`
- [`direct service call after dispatch-task save`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/brev/DokumentService.kt#L120-L133) · [`separate HTTP entry also calls service`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/settp%C3%A5vent/SettP%C3%A5VentController.kt#L27-L39) · [`actual shared service`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/settp%C3%A5vent/SettP%C3%A5VentService.kt#L42-L59)

## relation.expiry-resume-service-call

DIRECT_SHARED_SERVICE_CALL

[源定义](../behavior-candidates.yaml#/candidates/19/relationships/1) · [逐项许可](../reviews/stage-5-acceptance.yaml#/relationships/58) · [生成许可](../reviews/stage-5-acceptance.yaml#/stage6Generation/originalRootRelationshipIds/2)

**PASSED** · 仅在生产根展开实际同步服务调用。
  目标 HTTP 仅定位。

- 生产方 `task.ta-behandlinger-etter-ventefrist-av-vent` · 关联方 `op.http.sett-pa-vent-controller.gjenoppta-behandling`
- 同步服务调用位于 [原执行根](continuation-04.md#taskta-behandlinger-etter-ventefrist-av-vent)。 目标 HTTP 源码定位 [`endpoint-facts/definitions/op.http.sett-pa-vent-controller.gjenoppta-behandling.yaml`](../endpoint-facts/definitions/op.http.sett-pa-vent-controller.gjenoppta-behandling.yaml)。
- `sourceNodeIds` `["waiting", "waitTreatmentId", "resumeTransaction"]`
- 守卫 · 当前选中的活跃等待期限严格早于本次 LocalDate.now()；当前等待处理 ID 可用。
- 同值或参数 · worker 当前活跃等待记录的 it.behandling.id → SettPåVentService.gjenopptaBehandling(behandlingId) · Long
  - 值来源 · 直接取记录所关联的 ID；日期走 service 默认参数；无 HTTP 请求。
  - 可用条件 · 当前选中的活跃等待期限严格早于本次 LocalDate.now()；当前等待处理 ID 可用。
- `unavailable` `不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。`
- [`explicit service call`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/TaBehandlingerEtterVentefristAvVentTask.kt#L20-L28) · [`separate HTTP route`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/settp%C3%A5vent/SettP%C3%A5VentController.kt#L57-L67) · [`service reads current row and changes deadline`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/settp%C3%A5vent/SettP%C3%A5VentService.kt#L93-L114)

# 条件关联说明

## relation.new-treatment-to-gosys

EXPLICIT_TASK_SCHEDULE

[源定义](../behavior-candidates.yaml#/candidates/0/relationships/1) · [逐项许可](../reviews/stage-5-acceptance.yaml#/relationships/1) · [生成许可](../reviews/stage-5-acceptance.yaml#/stage6Generation/conditionalNotesOnlyRelationshipIds/0)

**LIMITED** · 仅生成带明示门槛的关系说明。
  不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。

- 生产方 `op.http.behandling-controller.opprett-behandling` · 关联方 `task.opprett-oppgave`
- 条件关联说明。两端各自以实际入口与观察证据为准。
- 独立查看 [`op.http.behandling-controller.opprett-behandling`](endpoint-01.md#ophttpbehandling-controlleropprett-behandling)
- 独立查看 [`task.opprett-oppgave`](continuation-03.md#taskopprett-oppgave)
- 守卫 · 进入新建分支；真实保存返回处理可用，且其类型是 FØRSTEGANGSBEHANDLING 或 REVURDERING 且非自动。
- 守卫 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- 同值或参数 · 实际 lagretBehandling.id、BehandleSak、当前日期、可空 nyBehandling.navIdent → OpprettOppgaveTaskDTO in Task.payload · Long / Oppgavetype / LocalDate / String?
  - 值来源 · 源码 factory 编解码；不是复用已有处理的无条件副作用。
  - 可用条件 · 进入新建分支；真实保存返回处理可用，且其类型是 FØRSTEGANGSBEHANDLING 或 REVURDERING 且非自动。
  - 可用条件 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- `producerCall` `{"behaviorId": "behavior.behandling-controller.opprett-behandling", "callId": "invoke"}`
- `producerSites` `[{"sourceNodeId": "createServiceEntityTaskSave", "sourceEffects": [{"definitionRef": "op.http.behandling-controller.opprett-behandling", "effectId": "createServiceEntityTaskSaveAttempt", "iterations": [], "category": "localEffects", "callId": "invoke"}], "sourceBindings": {"task": {"transform": "conditionallyPersistedManualTask", "args": []}}, "iterations": [], "schedulePoint": "共享根的原 Task 构造和保存位置。"}]`
- `activation` `需确认实际持久化记录可见、引擎选择且消费根收到所保存的同一 Task；消费者在独立根按原定义解码并运行。`
- `completion` `消费根自己的终点或异常；完成回调、引擎完成状态与外部投递分别按对应实际证据判定。`
- `ifOnlySavedOrLaunched` `保留原根已达效果及其最终已知处置；后台开始及完成为 UNKNOWN。`
- `unavailable` `不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。`
- [`persisted treatment and conditional manual task`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/BehandlingService.kt#L112-L135) · [`actual predicate`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/domene/Behandling.kt#L97-L102) · [`task schema`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/OpprettOppgaveTask.kt#L23-L59)

## relation.first-treatment-to-infotrygd

EXPLICIT_TASK_SCHEDULE

[源定义](../behavior-candidates.yaml#/candidates/0/relationships/2) · [逐项许可](../reviews/stage-5-acceptance.yaml#/relationships/2) · [生成许可](../reviews/stage-5-acceptance.yaml#/stage6Generation/conditionalNotesOnlyRelationshipIds/1)

**LIMITED** · 仅生成带明示门槛的关系说明。
  不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。

- 生产方 `op.http.behandling-controller.opprett-behandling` · 关联方 `task.send-start-behandling-infotrygd`
- 条件关联说明。两端各自以实际入口与观察证据为准。
- 独立查看 [`op.http.behandling-controller.opprett-behandling`](endpoint-01.md#ophttpbehandling-controlleropprett-behandling)
- 独立查看 [`task.send-start-behandling-infotrygd`](continuation-04.md#tasksend-start-behandling-infotrygd)
- 守卫 · håndterNyBehandling 正常返回，实际返回处理是 FØRSTEGANGSBEHANDLING。
- 守卫 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- 同值或参数 · 实际返回的 behandling.fagsak.aktør，按工厂查得活跃 FNR → StartBehandlingDto.fnrStoenadsmottaker in Task.payload · Aktør → String
  - 值来源 · factory 显式取活跃标识再编解码；不使用原 HTTP 请求的 applicantIdent 替代。
  - 可用条件 · håndterNyBehandling 正常返回，实际返回处理是 FØRSTEGANGSBEHANDLING。
  - 可用条件 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- `producerCall` `{"behaviorId": "behavior.behandling-controller.opprett-behandling", "callId": "invoke"}`
- `producerSites` `[{"sourceNodeId": "createServiceFeedSave", "sourceEffects": [{"definitionRef": "op.http.behandling-controller.opprett-behandling", "effectId": "createServiceFeedSaveAttempt", "iterations": [], "category": "localEffects", "callId": "invoke"}], "sourceBindings": {"task": {"transform": "conditionallyPersistedFirstTreatmentFeedTask", "args": []}}, "iterations": [], "schedulePoint": "共享根的原 Task 构造和保存位置。"}]`
- `activation` `需确认实际持久化记录可见、引擎选择且消费根收到所保存的同一 Task；消费者在独立根按原定义解码并运行。`
- `completion` `消费根自己的终点或异常；完成回调、引擎完成状态与外部投递分别按对应实际证据判定。`
- `ifOnlySavedOrLaunched` `保留原根已达效果及其最终已知处置；后台开始及完成为 UNKNOWN。`
- `unavailable` `不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。`
- [`actual returned type and actor`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/StegService.kt#L72-L81) · [`delegate`](../../../../src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/infotrygd/InfotrygdFeedService.kt#L18-L21) · [`save`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/OpprettTaskService.kt#L75-L77) · [`derive and serialize FNR`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/SendStartBehandlingTilInfotrygdTask.kt#L26-L53)

## relation.birth-test-enqueue

EXPLICIT_TASK_SCHEDULE

[源定义](../behavior-candidates.yaml#/candidates/1/relationships/1) · [逐项许可](../reviews/stage-5-acceptance.yaml#/relationships/4) · [生成许可](../reviews/stage-5-acceptance.yaml#/stage6Generation/conditionalNotesOnlyRelationshipIds/2)

**LIMITED** · 仅生成带明示门槛的关系说明。
  不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。

- 生产方 `op.http.test-verktoy-controller.motta-fodselshendelse` · 关联方 `task.behandle-fodselshendelse`
- 条件关联说明。两端各自以实际入口与观察证据为准。
- 独立查看 [`op.http.test-verktoy-controller.motta-fodselshendelse`](endpoint-01.md#ophttptest-verktoy-controllermotta-fodselshendelse)
- 独立查看 [`task.behandle-fodselshendelse`](continuation-01.md#taskbehandle-fodselshendelse)
- 守卫 · preprod/dev 为真；对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- 同值或参数 · NyBehandlingHendelse.morsIdent / barnasIdenter → Task.payload → BehandleFødselshendelseTaskDTO.nyBehandling · String / List&lt;String&gt;
  - 值来源 · 包装原对象，objectMapper 写入和读取同 DTO；触发时间按源码工厂加七天，非运行承诺。
  - 可用条件 · preprod/dev 为真；对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- `producerCall` `{"behaviorId": "behavior.test-verktoy-controller.motta-fodselshendelse", "callId": "invoke"}`
- `sourceDefinitionNodes` `[{"id": "saveTask", "ref": "endpoint-facts/definitions/op.http.test-verktoy-controller.motta-fodselshendelse.yaml#/flow/1/then/3"}]`
- `producerSites` `[{"sourceNodeId": "saveTask", "sourceEffects": [{"definitionRef": "op.http.test-verktoy-controller.motta-fodselshendelse", "effectId": "saveTaskRow", "iterations": [], "category": "localEffects", "callId": "invoke"}, {"definitionRef": "op.http.test-verktoy-controller.motta-fodselshendelse", "effectId": "saveTaskJob", "iterations": [], "category": "asyncEffects", "callId": "invoke", "scheduledExecutionIdentity": "只在确有同一 Task 或闭包执行证据时关联实际后台实例。"}], "sourceBindings": {"task": {"ref": "$steps.constructTask.result.task"}}, "iterations": [], "schedulePoint": "Task save accepted; not actual worker completion", "sourceActivation": "Processing library after actual persistence/commit/eligibility, runtime UNKNOWN"}]`
- `activation` `需确认实际持久化记录可见、引擎选择且消费根收到所保存的同一 Task；消费者在独立根按原定义解码并运行。`
- `completion` `消费根自己的终点或异常；完成回调、引擎完成状态与外部投递分别按对应实际证据判定。`
- `ifOnlySavedOrLaunched` `保留原根已达效果及其最终已知处置；后台开始及完成为 UNKNOWN。`
- `unavailable` `不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。`
- [`wrap event then save task`](../../../../src/main/kotlin/no/nav/familie/ba/sak/internal/TestVerkt%C3%B8yController.kt#L90-L100) · [`NyBehandlingHendelse fields`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/BehandlingController.kt#L181-L185) · [`decode worker input`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/BehandleF%C3%B8dselshendelseTask.kt#L45-L50) · [`factory and trigger`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/BehandleF%C3%B8dselshendelseTask.kt#L101-L114)

## relation.birth-manual-review

EXPLICIT_TASK_SCHEDULE

[源定义](../behavior-candidates.yaml#/candidates/1/relationships/2) · [逐项许可](../reviews/stage-5-acceptance.yaml#/relationships/5) · [生成许可](../reviews/stage-5-acceptance.yaml#/stage6Generation/conditionalNotesOnlyRelationshipIds/3)

**LIMITED** · 仅生成带明示门槛的关系说明。
  不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。

- 生产方 `task.behandle-fodselshendelse` · 关联方 `task.opprett-vurder-fodselshendelse`
- 条件关联说明。两端各自以实际入口与观察证据为准。
- 独立查看 [`task.behandle-fodselshendelse`](continuation-01.md#taskbehandle-fodselshendelse)
- 独立查看 [`task.opprett-vurder-fodselshendelse`](continuation-03.md#taskopprett-vurder-fodselshendelse)
- 守卫 · 仅 try 中捕获 FunksjonellFeil，母亲 aktør 查找成功。
- 守卫 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- 同值或参数 · PersonidentService.hentAktør(morsIdent).aktørId + VurderLivshendelse + 固定说明 → 人工评估 worker 的 Task.payload · String / Oppgavetype / String
  - 值来源 · 工厂包装与序列化；不把母亲的原始 ident 直接当作 aktørId。
  - 可用条件 · 仅 try 中捕获 FunksjonellFeil，母亲 aktør 查找成功。
  - 可用条件 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- `sourceDefinitionNodes` `[{"id": "catchManual", "ref": "endpoint-facts/continuations/task.behandle-fodselshendelse.yaml#/flow/0/flow/3/onFailure/0/flow/2"}]`
- `producerSites` `[{"sourceNodeId": "catchManual", "sourceEffects": [{"definitionRef": "task.behandle-fodselshendelse", "effectId": "catchManualAttempt", "iterations": [], "category": "localEffects", "executionIdentity": "以原 continuation 的真实执行关联和尝试身份定位。"}, {"definitionRef": "task.behandle-fodselshendelse", "effectId": "catchManualActivation", "iterations": [], "category": "asyncEffects", "executionIdentity": "以原 continuation 的真实执行关联和尝试身份定位。", "scheduledExecutionIdentity": "只在确有同一 Task 或闭包执行证据时关联实际后台实例。"}], "sourceBindings": {"task": {"ref": "$steps.birthCatchTask.result.value"}}, "iterations": [], "schedulePoint": "Source task save reached after construction; normal call return if no failure", "sourceActivation": "Actual storage, transaction outcome and engine dispatch; runtime UNKNOWN"}]`
- `activation` `需确认实际持久化记录可见、引擎选择且消费根收到所保存的同一 Task；消费者在独立根按原定义解码并运行。`
- `completion` `消费根自己的终点或异常；完成回调、引擎完成状态与外部投递分别按对应实际证据判定。`
- `ifOnlySavedOrLaunched` `保留原根已达效果及其最终已知处置；后台开始及完成为 UNKNOWN。`
- `unavailable` `不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。`
- [`guarded catch and save`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/BehandleF%C3%B8dselshendelseTask.kt#L64-L96) · [`factory and worker DTO`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/OpprettVurderF%C3%B8dselshendelseKonsekvensForYtelseOppgave.kt#L24-L55)

## relation.birth-to-rate-update

EXPLICIT_TASK_SCHEDULE

[源定义](../behavior-candidates.yaml#/candidates/1/relationships/3) · [逐项许可](../reviews/stage-5-acceptance.yaml#/relationships/6) · [生成许可](../reviews/stage-5-acceptance.yaml#/stage6Generation/conditionalNotesOnlyRelationshipIds/4)

**LIMITED** · 仅生成带明示门槛的关系说明。
  不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。

- 生产方 `task.behandle-fodselshendelse` · 关联方 `task.satsendring`
- 条件关联说明。两端各自以实际入口与观察证据为准。
- 独立查看 [`task.behandle-fodselshendelse`](continuation-01.md#taskbehandle-fodselshendelse)
- 独立查看 [`task.satsendring`](continuation-03.md#tasksatsendring)
- 守卫 · 路由 SEND_TIL_BA，母亲的运行中未归档案件尚未有同月运行记录且费率陈旧。
- 守卫 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- 同值或参数 · 从母亲标识解析出的 actor 的当前合格案件 ID、源码活动费率月 → SatsendringTaskDto in Task.payload · Long / YearMonth
  - 值来源 · 按实际 JSON DTO；率调整保存后出生 worker 的 RekjørSenereException 不证明任务随后完成。
  - 可用条件 · 路由 SEND_TIL_BA，母亲的运行中未归档案件尚未有同月运行记录且费率陈旧。
  - 可用条件 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- `sourceDefinitionNodes` `[{"id": "birthSatsSchedule", "ref": "endpoint-facts/continuations/task.behandle-fodselshendelse.yaml#/flow/0/flow/3/flow/1/cases/0/flow/0/flow/2/body/1/then/1/then/2/then/0/body/2"}]`
- `producerSites` `[{"sourceNodeId": "birthSatsSchedule", "sourceEffects": [{"definitionRef": "task.behandle-fodselshendelse", "effectId": "birthSatsScheduleAttempt", "iterations": [{"loopId": "satsActorCasesLoop", "index": "该保存或派发节点所在的真实零基迭代下标"}], "category": "localEffects", "executionIdentity": "以原 continuation 的真实执行关联和尝试身份定位。"}, {"definitionRef": "task.behandle-fodselshendelse", "effectId": "birthSatsScheduleActivation", "iterations": [{"loopId": "satsActorCasesLoop", "index": "该保存或派发节点所在的真实零基迭代下标"}], "category": "asyncEffects", "executionIdentity": "以原 continuation 的真实执行关联和尝试身份定位。", "scheduledExecutionIdentity": "只在确有同一 Task 或闭包执行证据时关联实际后台实例。"}], "sourceBindings": {"task": {"ref": "$steps.birthSatsTask.result.value"}}, "iterations": ["satsActorCasesLoop"], "schedulePoint": "Source task save reached after construction; normal call return if no failure", "sourceActivation": "Actual storage, transaction outcome and engine dispatch; runtime UNKNOWN"}]`
- `activation` `需确认实际持久化记录可见、引擎选择且消费根收到所保存的同一 Task；消费者在独立根按原定义解码并运行。`
- `completion` `消费根自己的终点或异常；完成回调、引擎完成状态与外部投递分别按对应实际证据判定。`
- `ifOnlySavedOrLaunched` `保留原根已达效果及其最终已知处置；后台开始及完成为 UNKNOWN。`
- `unavailable` `不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。`
- [`rate guard and later requeue`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/BehandleF%C3%B8dselshendelseTask.kt#L64-L80) · [`derive eligible case`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/autovedtak/satsendring/StartSatsendring.kt#L105-L135) · [`persist task`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/OpprettTaskService.kt#L117-L131)

## relation.birth-to-infotrygd-feed

EXPLICIT_TASK_SCHEDULE

[源定义](../behavior-candidates.yaml#/candidates/1/relationships/4) · [逐项许可](../reviews/stage-5-acceptance.yaml#/relationships/7) · [生成许可](../reviews/stage-5-acceptance.yaml#/stage6Generation/conditionalNotesOnlyRelationshipIds/5)

**LIMITED** · 仅生成带明示门槛的关系说明。
  不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。

- 生产方 `task.behandle-fodselshendelse` · 关联方 `task.send-fodselsmelding-infotrygd`
- 条件关联说明。两端各自以实际入口与观察证据为准。
- 独立查看 [`task.behandle-fodselshendelse`](continuation-01.md#taskbehandle-fodselshendelse)
- 独立查看 [`task.send-fodselsmelding-infotrygd`](continuation-04.md#tasksend-fodselsmelding-infotrygd)
- 守卫 · 选中 SEND_TIL_INFOTRYGD；以原始事件的子女标识进入 feed 调用。
- 守卫 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- 同值或参数 · 原始 NyBehandlingHendelse.barnasIdenter → feed factory 入参；worker 的 Task.payload · List&lt;String&gt;
  - 值来源 · 包装后序列化，由 worker 依序读取；不使用 BA 自动评估后的筛选列表。
  - 可用条件 · 选中 SEND_TIL_INFOTRYGD；以原始事件的子女标识进入 feed 调用。
  - 可用条件 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- `sourceDefinitionNodes` `[{"id": "sendBirthFeed", "ref": "endpoint-facts/continuations/task.behandle-fodselshendelse.yaml#/flow/0/flow/3/flow/1/cases/1/flow/0/body/1"}]`
- `producerSites` `[{"sourceNodeId": "sendBirthFeed", "sourceEffects": [{"definitionRef": "task.behandle-fodselshendelse", "effectId": "sendBirthFeedAttempt", "iterations": [], "category": "localEffects", "executionIdentity": "以原 continuation 的真实执行关联和尝试身份定位。"}, {"definitionRef": "task.behandle-fodselshendelse", "effectId": "sendBirthFeedActivation", "iterations": [], "category": "asyncEffects", "executionIdentity": "以原 continuation 的真实执行关联和尝试身份定位。", "scheduledExecutionIdentity": "只在确有同一 Task 或闭包执行证据时关联实际后台实例。"}], "sourceBindings": {"task": {"ref": "$steps.birthFeedTask.result.value"}}, "iterations": [], "schedulePoint": "Source task save reached after construction; normal call return if no failure", "sourceActivation": "Actual storage, transaction outcome and engine dispatch; runtime UNKNOWN"}]`
- `activation` `需确认实际持久化记录可见、引擎选择且消费根收到所保存的同一 Task；消费者在独立根按原定义解码并运行。`
- `completion` `消费根自己的终点或异常；完成回调、引擎完成状态与外部投递分别按对应实际证据判定。`
- `ifOnlySavedOrLaunched` `保留原根已达效果及其最终已知处置；后台开始及完成为 UNKNOWN。`
- `unavailable` `不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。`
- [`source branch`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/BehandleF%C3%B8dselshendelseTask.kt#L83-L85) · [`delegation`](../../../../src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/infotrygd/InfotrygdFeedService.kt#L13-L16) · [`save`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/OpprettTaskService.kt#L71-L76) · [`doTask`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/SendF%C3%B8dselsmeldingTilInfotrygdTask.kt#L25-L31)

## relation.transition-benefit-enqueue

EXPLICIT_TASK_SCHEDULE

[源定义](../behavior-candidates.yaml#/candidates/2/relationships/0) · [逐项许可](../reviews/stage-5-acceptance.yaml#/relationships/8) · [生成许可](../reviews/stage-5-acceptance.yaml#/stage6Generation/conditionalNotesOnlyRelationshipIds/6)

**LIMITED** · 仅生成带明示门槛的关系说明。
  不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。

- 生产方 `op.http.vedtak-om-overgangsstonad-controller.handter-vedtak-om-overgangsstonad` · 关联方 `task.vedtak-om-overgangsstonad`
- 条件关联说明。两端各自以实际入口与观察证据为准。
- 独立查看 [`op.http.vedtak-om-overgangsstonad-controller.handter-vedtak-om-overgangsstonad`](endpoint-01.md#ophttpvedtak-om-overgangsstonad-controllerhandter-vedtak-om-overgangsstonad)
- 独立查看 [`task.vedtak-om-overgangsstonad`](continuation-04.md#taskvedtak-om-overgangsstonad)
- 守卫 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- 同值或参数 · Personident.ident → Task.payload → personidentService.hentAktør · String
  - 值来源 · 原字符串作 payload，另复制进 Properties；没有 JSON DTO。
  - 可用条件 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- `producerCall` `{"behaviorId": "behavior.vedtak-om-overgangsstonad-controller.handter-vedtak-om-overgangsstonad", "callId": "invoke"}`
- `sourceDefinitionNodes` `[{"id": "saveTask", "ref": "endpoint-facts/definitions/op.http.vedtak-om-overgangsstonad-controller.handter-vedtak-om-overgangsstonad.yaml#/flow/0/flow/2"}]`
- `producerSites` `[{"sourceNodeId": "saveTask", "sourceEffects": [{"definitionRef": "op.http.vedtak-om-overgangsstonad-controller.handter-vedtak-om-overgangsstonad", "effectId": "saveTaskRow", "iterations": [], "category": "localEffects", "callId": "invoke"}, {"definitionRef": "op.http.vedtak-om-overgangsstonad-controller.handter-vedtak-om-overgangsstonad", "effectId": "saveTaskJob", "iterations": [], "category": "asyncEffects", "callId": "invoke", "scheduledExecutionIdentity": "只在确有同一 Task 或闭包执行证据时关联实际后台实例。"}], "sourceBindings": {"task": {"ref": "$steps.constructTask.result.task"}}, "iterations": [], "schedulePoint": "TaskService.save call returned; database commit and worker eligibility/dispatch are not established", "sourceActivation": "Processing library after actual persistence/commit/eligibility, runtime UNKNOWN"}]`
- `activation` `需确认实际持久化记录可见、引擎选择且消费根收到所保存的同一 Task；消费者在独立根按原定义解码并运行。`
- `completion` `消费根自己的终点或异常；完成回调、引擎完成状态与外部投递分别按对应实际证据判定。`
- `ifOnlySavedOrLaunched` `保留原根已达效果及其最终已知处置；后台开始及完成为 UNKNOWN。`
- `unavailable` `不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。`
- [`read ident and save`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/autovedtak/sm%C3%A5barnstillegg/VedtakOmOvergangsst%C3%B8nadController.kt#L20-L25) · [`plain string payload and lookup`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/VedtakOmOvergangsst%C3%B8nadTask.kt#L24-L50)

## relation.identity-event-enqueue

EXPLICIT_TASK_SCHEDULE

[源定义](../behavior-candidates.yaml#/candidates/3/relationships/0) · [逐项许可](../reviews/stage-5-acceptance.yaml#/relationships/9) · [生成许可](../reviews/stage-5-acceptance.yaml#/stage6Generation/conditionalNotesOnlyRelationshipIds/7)

**LIMITED** · 仅生成带明示门槛的关系说明。
  不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。

- 生产方 `op.http.ident-controller.handter-pdl-hendelse` · 关联方 `task.ident-hendelse`
- 条件关联说明。两端各自以实际入口与观察证据为准。
- 独立查看 [`op.http.ident-controller.handter-pdl-hendelse`](endpoint-01.md#ophttpident-controllerhandter-pdl-hendelse)
- 独立查看 [`task.ident-hendelse`](continuation-02.md#taskident-hendelse)
- 守卫 · identSkalLeggesTil(nyIdent) 为真。
- 守卫 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- 同值或参数 · 外部 PersonIdent 对象 → Task.payload → IdentHendelseTask.doTask · PersonIdent（源码可见 ident:String）
  - 值来源 · objectMapper 编解码原 DTO；Properties.nyPersonIdent 只用于元数据。
  - 可用条件 · identSkalLeggesTil(nyIdent) 为真。
  - 可用条件 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- `producerCall` `{"behaviorId": "behavior.ident-controller.handter-pdl-hendelse", "callId": "invoke"}`
- `sourceDefinitionNodes` `[{"id": "saveTask", "ref": "endpoint-facts/definitions/op.http.ident-controller.handter-pdl-hendelse.yaml#/flow/1/body/2/then/2"}]`
- `producerSites` `[{"sourceNodeId": "saveTask", "sourceEffects": [{"definitionRef": "op.http.ident-controller.handter-pdl-hendelse", "effectId": "persistTask", "iterations": [], "category": "localEffects", "callId": "invoke"}, {"definitionRef": "op.http.ident-controller.handter-pdl-hendelse", "effectId": "queueIdent", "iterations": [], "category": "asyncEffects", "callId": "invoke", "scheduledExecutionIdentity": "只在确有同一 Task 或闭包执行证据时关联实际后台实例。"}], "sourceBindings": {"task": {"ref": "$steps.constructTask.result.task"}}, "iterations": [], "schedulePoint": "Save pending local commit; actual worker start not observed", "sourceActivation": "Runner after persistence/trigger timestamp; runtimeUNKNOWN"}]`
- `activation` `需确认实际持久化记录可见、引擎选择且消费根收到所保存的同一 Task；消费者在独立根按原定义解码并运行。`
- `completion` `消费根自己的终点或异常；完成回调、引擎完成状态与外部投递分别按对应实际证据判定。`
- `ifOnlySavedOrLaunched` `保留原根已达效果及其最终已知处置；后台开始及完成为 UNKNOWN。`
- `unavailable` `不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。`
- [`pass request to service`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/personident/IdentController.kt#L21-L26) · [`eligible branch save`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/personident/PersonidentService.kt#L60-L69) · [`encode/decode PersonIdent`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/personident/IdentHendelseTask.kt#L25-L44)

## relation.pension-export-enqueue

EXPLICIT_TASK_SCHEDULE

[源定义](../behavior-candidates.yaml#/candidates/4/relationships/0) · [逐项许可](../reviews/stage-5-acceptance.yaml#/relationships/10) · [生成许可](../reviews/stage-5-acceptance.yaml#/stage6Generation/conditionalNotesOnlyRelationshipIds/8)

**LIMITED** · 仅生成带明示门槛的关系说明。
  不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。

- 生产方 `op.http.pensjon-controller.bestill-personer-med-barnetrygd-for-gitt-ar-pa-kafka` · 关联方 `continuation.hent-alle-identer-til-psys`
- 条件关联说明。两端各自以实际入口与观察证据为准。
- 独立查看 [`op.http.pensjon-controller.bestill-personer-med-barnetrygd-for-gitt-ar-pa-kafka`](endpoint-01.md#ophttppensjon-controllerbestill-personer-med-barnetrygd-for-gitt-ar-pa-kafka)
- 独立查看 [`continuation.hent-alle-identer-til-psys`](continuation-01.md#continuationhent-alle-identer-til-psys)
- 守卫 · 年份在 1970–2300。
- 守卫 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- 同值或参数 · path år 和 PensjonService 生成的 uuid → Task.payload HentAlleIdenterTilPsysRequestDTO；worker 查询及消息关联 · Int / UUID
  - 值来源 · objectMapper 编解码 DTO；UUID.toString() 只在 HTTP 文本与元数据使用。
  - 可用条件 · 年份在 1970–2300。
  - 可用条件 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- `producerCall` `{"behaviorId": "behavior.pensjon-controller.bestill-personer-med-barnetrygd-for-gitt-ar-pa-kafka", "callId": "invoke"}`
- `sourceDefinitionNodes` `[{"id": "saveTask", "ref": "endpoint-facts/definitions/op.http.pensjon-controller.bestill-personer-med-barnetrygd-for-gitt-ar-pa-kafka.yaml#/flow/3/then/2"}]`
- `producerSites` `[{"sourceNodeId": "saveTask", "sourceEffects": [{"definitionRef": "op.http.pensjon-controller.bestill-personer-med-barnetrygd-for-gitt-ar-pa-kafka", "effectId": "taskPersistence", "iterations": [], "category": "localEffects", "callId": "invoke"}, {"definitionRef": "op.http.pensjon-controller.bestill-personer-med-barnetrygd-for-gitt-ar-pa-kafka", "effectId": "identifierJob", "iterations": [], "category": "asyncEffects", "callId": "invoke", "scheduledExecutionIdentity": "只在确有同一 Task 或闭包执行证据时关联实际后台实例。"}], "sourceBindings": {"task": {"ref": "$steps.constructTask.result.task"}}, "iterations": [], "schedulePoint": "Save invocation; normal return does not independently prove outer transaction committed or worker started", "sourceActivation": "External processing engine after task is eligible; commit/claim/retry timing UNKNOWN"}]`
- `activation` `需确认实际持久化记录可见、引擎选择且消费根收到所保存的同一 Task；消费者在独立根按原定义解码并运行。`
- `completion` `消费根自己的终点或异常；完成回调、引擎完成状态与外部投递分别按对应实际证据判定。`
- `ifOnlySavedOrLaunched` `保留原根已达效果及其最终已知处置；后台开始及完成为 UNKNOWN。`
- `unavailable` `不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。`
- [`range and 202`](../../../../src/main/kotlin/no/nav/familie/ba/sak/ekstern/pensjon/PensjonController.kt#L138-L153) · [`UUID and save`](../../../../src/main/kotlin/no/nav/familie/ba/sak/ekstern/pensjon/PensjonService.kt#L44-L48) · [`decode and correlated publications`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/HentAlleIdenterTilPsysTask.kt#L31-L44) · [`factory`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/HentAlleIdenterTilPsysTask.kt#L52-L61)

## relation.existing-wait-to-update

INDEPENDENT_REQUEST_DATA_DEPENDENCY

[源定义](../behavior-candidates.yaml#/candidates/5/relationships/0) · [逐项许可](../reviews/stage-5-acceptance.yaml#/relationships/11) · [生成许可](../reviews/stage-5-acceptance.yaml#/stage6Generation/conditionalNotesOnlyRelationshipIds/9)

**LIMITED** · 仅生成带明示门槛的关系说明。
  没有活跃记录时不采用关系，修改和恢复保留各自的源码失败；先前 POST 成功不解除后续校验。

- 生产方 `op.http.sett-pa-vent-controller.sett-behandling-pa-vent` · 关联方 `op.http.sett-pa-vent-controller.oppdater-sett-behandling-pa-vent`
- 条件关联说明。两端各自以实际入口与观察证据为准。
- 独立查看 [`op.http.sett-pa-vent-controller.sett-behandling-pa-vent`](endpoint-01.md#ophttpsett-pa-vent-controllersett-behandling-pa-vent)
- 独立查看 [`op.http.sett-pa-vent-controller.oppdater-sett-behandling-pa-vent`](endpoint-01.md#ophttpsett-pa-vent-controlleroppdater-sett-behandling-pa-vent)
- 守卫 · 操作人员选中同一处理并持有独立来源的 Long ID；观察到活跃等待记录可读。
- 守卫 · 消费时活跃等待存在，且新期限或原因有变化，期限校验通过。
- 同值或参数 · 操作人员的同一 behandlingId；当前查询所得 active wait → 后续请求的 @PathVariable behandlingId；服务内按 ID 查询活跃记录 · Long / SettPåVent
  - 值来源 · Long 原值重用；活跃记录经 repository 重查，不从前一 HTTP DTO 解包。
  - 可用条件 · 操作人员选中同一处理并持有独立来源的 Long ID；观察到活跃等待记录可读。
  - 可用条件 · 消费时活跃等待存在，且新期限或原因有变化，期限校验通过。
- `producerCall` `{"behaviorId": "behavior.manage-treatment-wait", "callId": "place"}`
- `consumerCall` `{"behaviorId": "behavior.manage-treatment-wait", "callId": "update"}`
- `binding` `{"id": "behandlingId", "type": "Long", "source": "独立可信 Behavior 输入，在两次独立调用中使用同一选中处理的值。"}`
- `unavailable` `没有活跃记录时不采用关系，修改和恢复保留各自的源码失败；先前 POST 成功不解除后续校验。`
- [`separate request entries`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/settp%C3%A5vent/SettP%C3%A5VentController.kt#L27-L67) · [`active-row lookup`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/settp%C3%A5vent/SettP%C3%A5VentService.kt#L25-L38) · [`create wait`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/settp%C3%A5vent/SettP%C3%A5VentService.kt#L42-L59) · [`consume current active wait`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/settp%C3%A5vent/SettP%C3%A5VentService.kt#L63-L89)

## relation.existing-wait-to-resume

INDEPENDENT_REQUEST_DATA_DEPENDENCY

[源定义](../behavior-candidates.yaml#/candidates/5/relationships/1) · [逐项许可](../reviews/stage-5-acceptance.yaml#/relationships/12) · [生成许可](../reviews/stage-5-acceptance.yaml#/stage6Generation/conditionalNotesOnlyRelationshipIds/10)

**LIMITED** · 仅生成带明示门槛的关系说明。
  没有活跃记录时不采用关系，修改和恢复保留各自的源码失败；先前 POST 成功不解除后续校验。

- 生产方 `op.http.sett-pa-vent-controller.sett-behandling-pa-vent` · 关联方 `op.http.sett-pa-vent-controller.gjenoppta-behandling`
- 条件关联说明。两端各自以实际入口与观察证据为准。
- 独立查看 [`op.http.sett-pa-vent-controller.sett-behandling-pa-vent`](endpoint-01.md#ophttpsett-pa-vent-controllersett-behandling-pa-vent)
- 独立查看 [`op.http.sett-pa-vent-controller.gjenoppta-behandling`](endpoint-01.md#ophttpsett-pa-vent-controllergjenoppta-behandling)
- 守卫 · 操作人员选中同一处理并持有独立来源的 Long ID；观察到活跃等待记录可读。
- 守卫 · 消费时活跃等待存在且当前处理可恢复。
- 同值或参数 · 操作人员的同一 behandlingId；当前查询所得 active wait → 后续请求的 @PathVariable behandlingId；服务内按 ID 查询活跃记录 · Long / SettPåVent
  - 值来源 · Long 原值重用；活跃记录经 repository 重查，不从前一 HTTP DTO 解包。
  - 可用条件 · 操作人员选中同一处理并持有独立来源的 Long ID；观察到活跃等待记录可读。
  - 可用条件 · 消费时活跃等待存在且当前处理可恢复。
- `producerCall` `{"behaviorId": "behavior.manage-treatment-wait", "callId": "place"}`
- `consumerCall` `{"behaviorId": "behavior.manage-treatment-wait", "callId": "resume"}`
- `binding` `{"id": "behandlingId", "type": "Long", "source": "独立可信 Behavior 输入，在两次独立调用中使用同一选中处理的值。"}`
- `unavailable` `没有活跃记录时不采用关系，修改和恢复保留各自的源码失败；先前 POST 成功不解除后续校验。`
- [`separate request entries`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/settp%C3%A5vent/SettP%C3%A5VentController.kt#L27-L67) · [`active-row lookup`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/settp%C3%A5vent/SettP%C3%A5VentService.kt#L25-L38) · [`create wait`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/settp%C3%A5vent/SettP%C3%A5VentService.kt#L42-L59) · [`consume current active wait`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/settp%C3%A5vent/SettP%C3%A5VentService.kt#L93-L114)

## relation.finance-run-enqueue

EXPLICIT_TASK_SCHEDULE

[源定义](../behavior-candidates.yaml#/candidates/6/relationships/0) · [逐项许可](../reviews/stage-5-acceptance.yaml#/relationships/13) · [生成许可](../reviews/stage-5-acceptance.yaml#/stage6Generation/conditionalNotesOnlyRelationshipIds/11)

**LIMITED** · 仅生成带明示门槛的关系说明。
  不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。

- 生产方 `op.http.konsistensavstemming-controller.kjor-konsistensavstemming` · 关联方 `task.konsistensavstem-start`
- 条件关联说明。两端各自以实际入口与观察证据为准。
- 独立查看 [`op.http.konsistensavstemming-controller.kjor-konsistensavstemming`](endpoint-01.md#ophttpkonsistensavstemming-controllerkjor-konsistensavstemming)
- 独立查看 [`task.konsistensavstem-start`](continuation-03.md#taskkonsistensavstem-start)
- 守卫 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- 同值或参数 · 新 Batch.id、生成 UUID、sendTilØkonomi=true，取请求 triggerTid → Task.payload → KonsistensavstemmingStartTaskDTO · Long / UUID / Boolean / LocalDateTime
  - 值来源 · 源码序列化；输入的 avstemmingdato 仅用于日志对照，启动 worker 重新取当前时间。
  - 可用条件 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- `producerCall` `{"behaviorId": "behavior.finance-reconciliation", "callId": "run"}`
- `sourceDefinitionNodes` `[{"id": "startTask", "ref": "endpoint-facts/definitions/op.http.konsistensavstemming-controller.kjor-konsistensavstemming.yaml#/flow/0/flow/1/body/4"}]`
- `producerSites` `[{"sourceNodeId": "startTask", "sourceEffects": [{"definitionRef": "op.http.konsistensavstemming-controller.kjor-konsistensavstemming", "effectId": "startTaskRow", "iterations": [], "category": "localEffects", "callId": "run"}, {"definitionRef": "op.http.konsistensavstemming-controller.kjor-konsistensavstemming", "effectId": "reconcileJob", "iterations": [], "category": "asyncEffects", "callId": "run", "scheduledExecutionIdentity": "只在确有同一 Task 或闭包执行证据时关联实际后台实例。"}], "sourceBindings": {"task": {"ref": "$steps.constructStartTask.result.task"}}, "iterations": [], "schedulePoint": "Save while controller transaction active if configured; not yet worker start/completion", "sourceActivation": "External task engine and trigger eligibility"}]`
- `activation` `需确认实际持久化记录可见、引擎选择且消费根收到所保存的同一 Task；消费者在独立根按原定义解码并运行。`
- `completion` `消费根自己的终点或异常；完成回调、引擎完成状态与外部投递分别按对应实际证据判定。`
- `ifOnlySavedOrLaunched` `保留原根已达效果及其最终已知处置；后台开始及完成为 UNKNOWN。`
- `unavailable` `不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。`
- [`mode, Batch, UUID and save`](../../../../src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/%C3%B8konomi/KonsistensavstemmingController.kt#L31-L69) · [`typed DTO`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/dto/KonsistensavstemmingTaskDTO.kt#L7-L12) · [`decode and use actual execution time`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/KonsistensavstemMotOppdragStartTask.kt#L25-L35)

## relation.finance-dry-run-enqueue

EXPLICIT_TASK_SCHEDULE

[源定义](../behavior-candidates.yaml#/candidates/6/relationships/1) · [逐项许可](../reviews/stage-5-acceptance.yaml#/relationships/14) · [生成许可](../reviews/stage-5-acceptance.yaml#/stage6Generation/conditionalNotesOnlyRelationshipIds/12)

**LIMITED** · 仅生成带明示门槛的关系说明。
  不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。

- 生产方 `op.http.konsistensavstemming-controller.kjor-konsistensavstemming-uten-sending-til-okonomi` · 关联方 `task.konsistensavstem-start`
- 条件关联说明。两端各自以实际入口与观察证据为准。
- 独立查看 [`op.http.konsistensavstemming-controller.kjor-konsistensavstemming-uten-sending-til-okonomi`](endpoint-01.md#ophttpkonsistensavstemming-controllerkjor-konsistensavstemming-uten-sending-til-okonomi)
- 独立查看 [`task.konsistensavstem-start`](continuation-03.md#taskkonsistensavstem-start)
- 守卫 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- 同值或参数 · 新 Batch.id、生成 UUID、sendTilØkonomi=false，取源码 LocalDateTime.now() → Task.payload → KonsistensavstemmingStartTaskDTO · Long / UUID / Boolean / LocalDateTime
  - 值来源 · 源码序列化；输入的 avstemmingdato 仅用于日志对照，启动 worker 重新取当前时间。
  - 可用条件 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- `producerCall` `{"behaviorId": "behavior.finance-reconciliation", "callId": "dryRun"}`
- `sourceDefinitionNodes` `[{"id": "startTask", "ref": "endpoint-facts/definitions/op.http.konsistensavstemming-controller.kjor-konsistensavstemming-uten-sending-til-okonomi.yaml#/flow/0/flow/1/body/4"}]`
- `producerSites` `[{"sourceNodeId": "startTask", "sourceEffects": [{"definitionRef": "op.http.konsistensavstemming-controller.kjor-konsistensavstemming-uten-sending-til-okonomi", "effectId": "startTaskRow", "iterations": [], "category": "localEffects", "callId": "dryRun"}, {"definitionRef": "op.http.konsistensavstemming-controller.kjor-konsistensavstemming-uten-sending-til-okonomi", "effectId": "reconcileJob", "iterations": [], "category": "asyncEffects", "callId": "dryRun", "scheduledExecutionIdentity": "只在确有同一 Task 或闭包执行证据时关联实际后台实例。"}], "sourceBindings": {"task": {"ref": "$steps.constructStartTask.result.task"}}, "iterations": [], "schedulePoint": "Save while controller transaction active if configured; not yet worker start/completion", "sourceActivation": "External task engine and trigger eligibility"}]`
- `activation` `需确认实际持久化记录可见、引擎选择且消费根收到所保存的同一 Task；消费者在独立根按原定义解码并运行。`
- `completion` `消费根自己的终点或异常；完成回调、引擎完成状态与外部投递分别按对应实际证据判定。`
- `ifOnlySavedOrLaunched` `保留原根已达效果及其最终已知处置；后台开始及完成为 UNKNOWN。`
- `unavailable` `不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。`
- [`mode, Batch, UUID and save`](../../../../src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/%C3%B8konomi/KonsistensavstemmingController.kt#L31-L69) · [`typed DTO`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/dto/KonsistensavstemmingTaskDTO.kt#L7-L12) · [`decode and use actual execution time`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/KonsistensavstemMotOppdragStartTask.kt#L25-L35)

## relation.finance-start-to-finder

EXPLICIT_TASK_SCHEDULE

[源定义](../behavior-candidates.yaml#/candidates/6/relationships/2) · [逐项许可](../reviews/stage-5-acceptance.yaml#/relationships/15) · [生成许可](../reviews/stage-5-acceptance.yaml#/stage6Generation/conditionalNotesOnlyRelationshipIds/13)

**LIMITED** · 仅生成带明示门槛的关系说明。
  不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。

- 生产方 `task.konsistensavstem-start` · 关联方 `task.konsistensavstem-find-periods`
- 条件关联说明。两端各自以实际入口与观察证据为准。
- 独立查看 [`task.konsistensavstem-start`](continuation-03.md#taskkonsistensavstem-start)
- 独立查看 [`task.konsistensavstem-find-periods`](continuation-03.md#taskkonsistensavstem-find-periods)
- 守卫 · Batch 未 FERDIG，已取得去重排序处理列表且该 chunk 的创建谓词为真。
- 守卫 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- 同值或参数 · transaksjonsId、chunkNr、worker 当前 avstemmingsdato、batchId、处理块、模式标志 → 对应 Task.payload → 后续 worker DTO · UUID / Int / LocalDateTime / Long / List&lt;Long&gt; / Boolean
  - 值来源 · 原值写 DTO；finder 每块按 index 计算触发时间，close 独立保存而非由最后一个 data worker 调用。
  - 可用条件 · Batch 未 FERDIG，已取得去重排序处理列表且该 chunk 的创建谓词为真。
  - 可用条件 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- `sourceDefinitionNodes` `[{"id": "saveFinderTask", "ref": "endpoint-facts/continuations/task.konsistensavstem-start.yaml#/flow/7/body/2/then/0/body/2"}]`
- `producerSites` `[{"sourceNodeId": "saveFinderTask", "sourceEffects": [{"definitionRef": "task.konsistensavstem-start", "effectId": "saveFinderTaskTask", "iterations": [{"loopId": "chunks", "index": "该保存或派发节点所在的真实零基迭代下标"}], "category": "localEffects", "executionIdentity": "以原 continuation 的真实执行关联和尝试身份定位。"}, {"definitionRef": "task.konsistensavstem-start", "effectId": "saveFinderTaskWorker", "iterations": [{"loopId": "chunks", "index": "该保存或派发节点所在的真实零基迭代下标"}], "category": "asyncEffects", "executionIdentity": "以原 continuation 的真实执行关联和尝试身份定位。", "scheduledExecutionIdentity": "只在确有同一 Task 或闭包执行证据时关联实际后台实例。"}], "sourceBindings": {"task": "Finder DTO with batch/transaction/chunk/date/treatmentIDs/send flag, properties transaction/chunk; trigger=startTid.plusSeconds(3*zeroBasedIndex)"}, "iterations": ["chunks"], "schedulePoint": "Save accepts constructed task; actual commit/claim unknown", "sourceActivation": "Independent task engine at trigger time"}]`
- `activation` `需确认实际持久化记录可见、引擎选择且消费根收到所保存的同一 Task；消费者在独立根按原定义解码并运行。`
- `completion` `消费根自己的终点或异常；完成回调、引擎完成状态与外部投递分别按对应实际证据判定。`
- `ifOnlySavedOrLaunched` `保留原根已达效果及其最终已知处置；后台开始及完成为 UNKNOWN。`
- `unavailable` `不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。`
- [`skip finished`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/KonsistensavstemMotOppdragStartTask.kt#L25-L38) · [`build per-branch DTO`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/KonsistensavstemMotOppdragStartTask.kt#L48-L76) · [`persist typed task`](../../../../src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/%C3%B8konomi/AvstemmingService.kt#L116-L143) · [`DTO fields`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/dto/KonsistensavstemmingTaskDTO.kt#L22-L36)

## relation.finance-start-to-close

EXPLICIT_TASK_SCHEDULE

[源定义](../behavior-candidates.yaml#/candidates/6/relationships/3) · [逐项许可](../reviews/stage-5-acceptance.yaml#/relationships/16) · [生成许可](../reviews/stage-5-acceptance.yaml#/stage6Generation/conditionalNotesOnlyRelationshipIds/14)

**LIMITED** · 仅生成带明示门槛的关系说明。
  不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。

- 生产方 `task.konsistensavstem-start` · 关联方 `task.konsistensavstem-close`
- 条件关联说明。两端各自以实际入口与观察证据为准。
- 独立查看 [`task.konsistensavstem-start`](continuation-03.md#taskkonsistensavstem-start)
- 独立查看 [`task.konsistensavstem-close`](continuation-03.md#taskkonsistensavstem-close)
- 守卫 · Batch 未 FERDIG 且前序分块循环正常结束；允许空集合。
- 守卫 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- 同值或参数 · batchId、transaksjonsId、worker 当前 avstemmingsdato、模式标志 → 对应 Task.payload → 后续 worker DTO · Long / UUID / LocalDateTime / Boolean
  - 值来源 · 原值写 DTO；finder 每块按 index 计算触发时间，close 独立保存而非由最后一个 data worker 调用。
  - 可用条件 · Batch 未 FERDIG 且前序分块循环正常结束；允许空集合。
  - 可用条件 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- `sourceDefinitionNodes` `[{"id": "saveCloseTask", "ref": "endpoint-facts/continuations/task.konsistensavstem-start.yaml#/flow/8/body/0"}]`
- `producerSites` `[{"sourceNodeId": "saveCloseTask", "sourceEffects": [{"definitionRef": "task.konsistensavstem-start", "effectId": "saveCloseTaskTask", "iterations": [], "category": "localEffects", "executionIdentity": "以原 continuation 的真实执行关联和尝试身份定位。"}, {"definitionRef": "task.konsistensavstem-start", "effectId": "saveCloseTaskWorker", "iterations": [], "category": "asyncEffects", "executionIdentity": "以原 continuation 的真实执行关联和尝试身份定位。", "scheduledExecutionIdentity": "只在确有同一 Task 或闭包执行证据时关联实际后台实例。"}], "sourceBindings": {"task": "Close DTO with batchId/transaksjonsId/new worker avstemmingsdato/sendTilØkonomi; property transaksjonsId"}, "iterations": [], "schedulePoint": "Save accepts constructed task; actual commit/claim unknown", "sourceActivation": "Independent task engine at trigger time"}]`
- `activation` `需确认实际持久化记录可见、引擎选择且消费根收到所保存的同一 Task；消费者在独立根按原定义解码并运行。`
- `completion` `消费根自己的终点或异常；完成回调、引擎完成状态与外部投递分别按对应实际证据判定。`
- `ifOnlySavedOrLaunched` `保留原根已达效果及其最终已知处置；后台开始及完成为 UNKNOWN。`
- `unavailable` `不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。`
- [`skip finished`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/KonsistensavstemMotOppdragStartTask.kt#L25-L38) · [`build per-branch DTO`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/KonsistensavstemMotOppdragStartTask.kt#L48-L85) · [`persist typed task`](../../../../src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/%C3%B8konomi/AvstemmingService.kt#L98-L110) · [`DTO fields`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/dto/KonsistensavstemmingTaskDTO.kt#L22-L36)

## relation.finance-finder-to-data

EXPLICIT_TASK_SCHEDULE

[源定义](../behavior-candidates.yaml#/candidates/6/relationships/4) · [逐项许可](../reviews/stage-5-acceptance.yaml#/relationships/17) · [生成许可](../reviews/stage-5-acceptance.yaml#/stage6Generation/conditionalNotesOnlyRelationshipIds/15)

**LIMITED** · finder 的生产与保存及 data 入口绑定仅作条件说明；排除 data 失败及正式发送的结果信封。
  不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。

- 生产方 `task.konsistensavstem-find-periods` · 关联方 `task.konsistensavstem-data`
- 条件关联说明。两端各自以实际入口与观察证据为准。
- 独立查看 [`task.konsistensavstem-find-periods`](continuation-03.md#taskkonsistensavstem-find-periods)
- 独立查看 [`task.konsistensavstem-data`](continuation-03.md#taskkonsistensavstem-data)
- 守卫 · 按 UUID/chunkNr 检查尚未完成，期间计算正常返回；期间列表可为空。
- 守卫 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- 同值或参数 · finder DTO 的 UUID/chunkNr/日期/标志及查询计算出的期间 → Task.payload → KonsistensavstemmingDataTaskDTO · UUID / Int / LocalDateTime / Boolean / List&lt;PerioderForBehandling&gt;
  - 值来源 · 写 DTO；metadata 中 UUID/chunkNr 的 toString 不替代 payload 的强类型字段。
  - 可用条件 · 按 UUID/chunkNr 检查尚未完成，期间计算正常返回；期间列表可为空。
  - 可用条件 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- `sourceDefinitionNodes` `[{"id": "saveDataTask", "ref": "endpoint-facts/continuations/task.konsistensavstem-find-periods.yaml#/flow/0/flow/8"}]`
- `producerSites` `[{"sourceNodeId": "saveDataTask", "sourceEffects": [{"definitionRef": "task.konsistensavstem-find-periods", "effectId": "saveDataTaskTask", "iterations": [], "category": "localEffects", "executionIdentity": "以原 continuation 的真实执行关联和尝试身份定位。"}, {"definitionRef": "task.konsistensavstem-find-periods", "effectId": "saveDataTaskWorker", "iterations": [], "category": "asyncEffects", "executionIdentity": "以原 continuation 的真实执行关联和尝试身份定位。", "scheduledExecutionIdentity": "只在确有同一 Task 或闭包执行证据时关联实际后台实例。"}], "sourceBindings": {"task": {"ref": "$steps.constructDataTask.result.task"}}, "iterations": [], "schedulePoint": "Save accepts constructed task; actual commit/claim unknown", "sourceActivation": "Independent task engine at trigger time"}]`
- `activation` `需确认实际持久化记录可见、引擎选择且消费根收到所保存的同一 Task；消费者在独立根按原定义解码并运行。`
- `completion` `消费根自己的终点或异常；完成回调、引擎完成状态与外部投递分别按对应实际证据判定。`
- `ifOnlySavedOrLaunched` `保留原根已达效果及其最终已知处置；后台开始及完成为 UNKNOWN。`
- `unavailable` `不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。`
- [`guard, compute and save`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/KonsistensavstemMotOppdragFinnPerioderForRelevanteBehandlingerTask.kt#L28-L67) · [`data task fields`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/dto/KonsistensavstemmingTaskDTO.kt#L14-L20) · [`decode and consume`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/KonsistensavstemMotOppdragDataTask.kt#L22-L33)

## relation.finance-data-to-close-state

SHARED_PERSISTED_STATE

[源定义](../behavior-candidates.yaml#/candidates/6/relationships/5) · [逐项许可](../reviews/stage-5-acceptance.yaml#/relationships/18) · [生成许可](../reviews/stage-5-acceptance.yaml#/stage6Generation/conditionalNotesOnlyRelationshipIds/16)

**LIMITED** · 只核对 close 的现态匹配；禁止将目标行状态归因于本次 data 写入或推断正式发送结果。
  空查询、仅见其它块、目标块未发送或不可用时均不采用该关系。close 保留独立源码守卫：先查未发送块并按源码延迟，再检查 Batch；空结果在 close 自身可继续。

- 生产方 `task.konsistensavstem-data` · 关联方 `task.konsistensavstem-close`
- 条件关联说明。两端各自以实际入口与观察证据为准。
- 独立查看 [`task.konsistensavstem-data`](continuation-03.md#taskkonsistensavstem-data)
- 独立查看 [`task.konsistensavstem-close`](continuation-03.md#taskkonsistensavstem-close)
- 守卫 · data 与 close 均实际执行，data 处理目标 (transaksjonsId: UUID, chunkNr: Int)，close 查询同一交易。
- 守卫 · close 的实际查询结果包含与本次 data 相同 transaksjonsId 和 chunkNr 的行，且该行 erSendt=true。
- 守卫 · close 实际查询没有未发送块，且通过其后 Batch 尚未 FERDIG 的源码守卫。
- 同值或参数 · 本次 data 按 (transaksjonsId, chunkNr) 查到的行及保存的 erSendt 标记 → close 按交易实际读出的结果中同一交易和块号的行及 erSendt；另用全结果检查未发送块 · UUID / Int / Boolean
  - 值来源 · 以实际查到的同一 UUID 和 chunkNr 匹配行，并观察 erSendt=true；无 CALL 输出传递，单凭 save 不足。
  - 可用条件 · data 与 close 均实际执行，data 处理目标 (transaksjonsId: UUID, chunkNr: Int)，close 查询同一交易。
  - 可用条件 · close 的实际查询结果包含与本次 data 相同 transaksjonsId 和 chunkNr 的行，且该行 erSendt=true。
  - 可用条件 · close 实际查询没有未发送块，且通过其后 Batch 尚未 FERDIG 的源码守卫。
- `binding` `{"transaksjonsId": "同 UUID", "chunkNr": "同 Int", "erSendt": "实际 close 查询行的 Boolean true"}`
- `observedStateJoin` `{"query": "dataChunkRepository.findByTransaksjonsId", "key": ["transaksjonsId", "chunkNr"], "requireMatchingRow": true, "requiredRowState": {"erSendt": true}, "requireNoUnsentRows": true, "requireBatchNotFinished": true}`
- `unavailable` `空查询、仅见其它块、目标块未发送或不可用时均不采用该关系。close 保留独立源码守卫：先查未发送块并按源码延迟，再检查 Batch；空结果在 close 自身可继续。`
- [`chunk lookup, optional remote send and mark erSendt`](../../../../src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/%C3%B8konomi/AvstemmingService.kt#L52-L89) · [`independent close guard`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/KonsistensavstemMotOppdragAvsluttTask.kt#L30-L56) · [`typed identity and state fields`](../../../../src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/%C3%B8konomi/DataChunk.kt#L30-L37)

## relation.payment-completion-hook

FRAMEWORK_COMPLETION_HOOK

[源定义](../behavior-candidates.yaml#/candidates/9/relationships/0) · [逐项许可](../reviews/stage-5-acceptance.yaml#/relationships/26) · [生成许可](../reviews/stage-5-acceptance.yaml#/stage6Generation/conditionalNotesOnlyRelationshipIds/17)

**LIMITED** · 仅生成带明示门槛的关系说明。
  引擎未执行回调或 Task 不可用时不进入回调；单凭 doTask 正常返回不得断言引擎已调用。

- 生产方 `task.iverksett-mot-oppdrag` · 关联方 `task.iverksett-mot-oppdrag.on-completion`
- 条件关联说明。两端各自以实际入口与观察证据为准。
- 独立查看 [`task.iverksett-mot-oppdrag`](continuation-02.md#taskiverksett-mot-oppdrag)
- 独立查看 [`task.iverksett-mot-oppdrag.on-completion`](continuation-02.md#taskiverksett-mot-oppdragon-completion)
- 守卫 · 独立引擎实际调用对应 onCompletion 并传入同一 Task。
- 同值或参数 · 处理引擎持有的同一原始 Task → onCompletion(task: Task) · Task
  - 值来源 · 传原 Task；回调重新 decode payload，使用自己的查找/派生值。
  - 可用条件 · 独立引擎实际调用对应 onCompletion 并传入同一 Task。
- `activation` `实际任务引擎选择对应 onCompletion，携带同一个原始 Task 和本次调用上下文。正常 doTask 返回本身不证明激活。`
- `unavailable` `引擎未执行回调或 Task 不可用时不进入回调；单凭 doTask 正常返回不得断言引擎已调用。`
- [`doTask and independent onCompletion`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/IverksettMotOppdragTask.kt#L30-L41)

## relation.payment-status-completion-hook

FRAMEWORK_COMPLETION_HOOK

[源定义](../behavior-candidates.yaml#/candidates/9/relationships/1) · [逐项许可](../reviews/stage-5-acceptance.yaml#/relationships/27) · [生成许可](../reviews/stage-5-acceptance.yaml#/stage6Generation/conditionalNotesOnlyRelationshipIds/18)

**LIMITED** · 仅生成带明示门槛的关系说明。
  引擎未执行回调或 Task 不可用时不进入回调；单凭 doTask 正常返回不得断言引擎已调用。

- 生产方 `task.status-fra-oppdrag` · 关联方 `task.status-fra-oppdrag.on-completion`
- 条件关联说明。两端各自以实际入口与观察证据为准。
- 独立查看 [`task.status-fra-oppdrag`](continuation-04.md#taskstatus-fra-oppdrag)
- 独立查看 [`task.status-fra-oppdrag.on-completion`](continuation-04.md#taskstatus-fra-oppdragon-completion)
- 守卫 · 独立引擎实际调用对应 onCompletion 并传入同一 Task。
- 同值或参数 · 处理引擎持有的同一原始 Task → onCompletion(task: Task) · Task
  - 值来源 · 传原 Task；回调重新 decode payload，使用自己的查找/派生值。
  - 可用条件 · 独立引擎实际调用对应 onCompletion 并传入同一 Task。
- `activation` `实际任务引擎选择对应 onCompletion，携带同一个原始 Task 和本次调用上下文。正常 doTask 返回本身不证明激活。`
- `unavailable` `引擎未执行回调或 Task 不可用时不进入回调；单凭 doTask 正常返回不得断言引擎已调用。`
- [`doTask and independent onCompletion`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/StatusFraOppdragTask.kt#L41-L56)

## relation.payment-hook-to-status

EXPLICIT_TASK_SCHEDULE

[源定义](../behavior-candidates.yaml#/candidates/9/relationships/2) · [逐项许可](../reviews/stage-5-acceptance.yaml#/relationships/28) · [生成许可](../reviews/stage-5-acceptance.yaml#/stage6Generation/conditionalNotesOnlyRelationshipIds/19)

**LIMITED** · 仅生成带明示门槛的关系说明。
  不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。

- 生产方 `task.iverksett-mot-oppdrag.on-completion` · 关联方 `task.status-fra-oppdrag`
- 条件关联说明。两端各自以实际入口与观察证据为准。
- 独立查看 [`task.iverksett-mot-oppdrag.on-completion`](continuation-02.md#taskiverksett-mot-oppdragon-completion)
- 独立查看 [`task.status-fra-oppdrag`](continuation-04.md#taskstatus-fra-oppdrag)
- 守卫 · 两项 Task 均已构造后先保存 status。
- 守卫 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- 同值或参数 · 原 DTO 的 personIdent → aktørId，另由该值查得活跃 FNR；同一 behandling/vedtak ID、FAGSYSTEM 与原 metadata → 目标 Task.payload（及对应 metadata） · String / Long / Properties
  - 值来源 · StatusFraOppdragDTO JSON 编解码，并保留原 metadata。
  - 可用条件 · 两项 Task 均已构造后先保存 status。
  - 可用条件 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- `sourceDefinitionNodes` `[{"id": "saveStatus", "ref": "endpoint-facts/continuations/task.iverksett-mot-oppdrag.on-completion.yaml#/flow/8"}]`
- `producerSites` `[{"sourceNodeId": "saveStatus", "sourceEffects": [{"definitionRef": "task.iverksett-mot-oppdrag.on-completion", "effectId": "saveStatusRow", "iterations": [], "category": "localEffects", "executionIdentity": "以原 continuation 的真实执行关联和尝试身份定位。"}, {"definitionRef": "task.iverksett-mot-oppdrag.on-completion", "effectId": "saveStatusJob", "iterations": [], "category": "asyncEffects", "executionIdentity": "以原 continuation 的真实执行关联和尝试身份定位。", "scheduledExecutionIdentity": "只在确有同一 Task 或闭包执行证据时关联实际后台实例。"}], "sourceBindings": {"task": {"ref": "$steps.constructStatus.result.task"}}, "iterations": [], "schedulePoint": "Task save accepted; not actual worker completion", "sourceActivation": "Processing library after actual persistence/commit/eligibility, runtime UNKNOWN"}]`
- `activation` `需确认实际持久化记录可见、引擎选择且消费根收到所保存的同一 Task；消费者在独立根按原定义解码并运行。`
- `completion` `消费根自己的终点或异常；完成回调、引擎完成状态与外部投递分别按对应实际证据判定。`
- `ifOnlySavedOrLaunched` `保留原根已达效果及其最终已知处置；后台开始及完成为 UNKNOWN。`
- `unavailable` `不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。`
- [`payloads and ordered saves`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/IverksettMotOppdragTask.kt#L38-L62) · [`StatusFraOppdragTask`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/StatusFraOppdragTask.kt#L41-L48)

## relation.payment-hook-to-bisys

EXPLICIT_TASK_SCHEDULE

[源定义](../behavior-candidates.yaml#/candidates/9/relationships/3) · [逐项许可](../reviews/stage-5-acceptance.yaml#/relationships/29) · [生成许可](../reviews/stage-5-acceptance.yaml#/stage6Generation/conditionalNotesOnlyRelationshipIds/20)

**LIMITED** · 仅生成带明示门槛的关系说明。
  不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。

- 生产方 `task.iverksett-mot-oppdrag.on-completion` · 关联方 `task.send-melding-til-bisys`
- 条件关联说明。两端各自以实际入口与观察证据为准。
- 独立查看 [`task.iverksett-mot-oppdrag.on-completion`](continuation-02.md#taskiverksett-mot-oppdragon-completion)
- 独立查看 [`task.send-melding-til-bisys`](continuation-04.md#tasksend-melding-til-bisys)
- 守卫 · 两项 Task 构造正常且先前 status save 返回。
- 守卫 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- 同值或参数 · SendMeldingTilBisysTask.TASK_STEP_TYPE 与原 DTO behandlingsId → 新 Bisys Task 的 type 与 payload；worker 读取 task.payload · String / Long → String
  - 值来源 · type 固定为 SendMeldingTilBisysTask.TASK_STEP_TYPE，Long.toString() 编码，worker 使用 toLong()；无父 metadata 输入。
  - 可用条件 · 两项 Task 构造正常且先前 status save 返回。
  - 可用条件 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- `sourceDefinitionNodes` `[{"id": "saveBisys", "ref": "endpoint-facts/continuations/task.iverksett-mot-oppdrag.on-completion.yaml#/flow/9"}]`
- `producerSites` `[{"sourceNodeId": "saveBisys", "sourceEffects": [{"definitionRef": "task.iverksett-mot-oppdrag.on-completion", "effectId": "saveBisysRow", "iterations": [], "category": "localEffects", "executionIdentity": "以原 continuation 的真实执行关联和尝试身份定位。"}, {"definitionRef": "task.iverksett-mot-oppdrag.on-completion", "effectId": "saveBisysJob", "iterations": [], "category": "asyncEffects", "executionIdentity": "以原 continuation 的真实执行关联和尝试身份定位。", "scheduledExecutionIdentity": "只在确有同一 Task 或闭包执行证据时关联实际后台实例。"}], "sourceBindings": {"task": {"ref": "$steps.constructBisys.result.task"}}, "iterations": [], "schedulePoint": "Task save accepted; not actual worker completion", "sourceActivation": "Processing library after actual persistence/commit/eligibility, runtime UNKNOWN"}]`
- `activation` `需确认实际持久化记录可见、引擎选择且消费根收到所保存的同一 Task；消费者在独立根按原定义解码并运行。`
- `completion` `消费根自己的终点或异常；完成回调、引擎完成状态与外部投递分别按对应实际证据判定。`
- `ifOnlySavedOrLaunched` `保留原根已达效果及其最终已知处置；后台开始及完成为 UNKNOWN。`
- `unavailable` `不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。`
- [`payloads and ordered saves`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/IverksettMotOppdragTask.kt#L38-L62) · [`SendMeldingTilBisysTask`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/SendMeldingTilBisysTask.kt#L38-L127)

## relation.status-to-decision-archive

EXPLICIT_TASK_SCHEDULE

[源定义](../behavior-candidates.yaml#/candidates/9/relationships/4) · [逐项许可](../reviews/stage-5-acceptance.yaml#/relationships/30) · [生成许可](../reviews/stage-5-acceptance.yaml#/stage6Generation/conditionalNotesOnlyRelationshipIds/21)

**LIMITED** · 仅生成带明示门槛的关系说明。
  不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。

- 生产方 `task.status-fra-oppdrag` · 关联方 `task.journalfor-vedtaksbrev`
- 条件关联说明。两端各自以实际入口与观察证据为准。
- 独立查看 [`task.status-fra-oppdrag`](continuation-04.md#taskstatus-fra-oppdrag)
- 独立查看 [`task.journalfor-vedtaksbrev`](continuation-03.md#taskjournalfor-vedtaksbrev)
- 守卫 · KVITTERT_OK，下一步为 journal 且处理允许寄信。
- 守卫 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- 同值或参数 · status DTO vedtaksId 与原 metadata → 目标 Task.payload（及对应 metadata） · Long → String / Properties
  - 值来源 · 仅走该 next-step 分支；使用相应 factory，journal 明确转成决定 ID 文本。
  - 可用条件 · KVITTERT_OK，下一步为 journal 且处理允许寄信。
  - 可用条件 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- `sourceDefinitionNodes` `[{"id": "statusstatusJournal", "ref": "endpoint-facts/continuations/task.status-fra-oppdrag.yaml#/flow/2/body/8/else/2/cases/0/flow/1"}]`
- `producerSites` `[{"sourceNodeId": "statusstatusJournal", "sourceEffects": [{"definitionRef": "task.status-fra-oppdrag", "effectId": "statusJournalSchedule", "iterations": [], "category": "asyncEffects", "executionIdentity": "以原 continuation 的真实执行关联和尝试身份定位。", "scheduledExecutionIdentity": "只在确有同一 Task 或闭包执行证据时关联实际后台实例。"}], "sourceBindings": {"task": {"ref": "$steps.statusstatusJournalConstruct.result.task"}}, "iterations": [], "schedulePoint": "Task constructed/serialized then TaskRepositoryWrapper.save delegates external TaskService.save; pending transaction commit", "sourceActivation": "Task engine selection after committed record; actual dispatch/context UNKNOWN"}]`
- `activation` `需确认实际持久化记录可见、引擎选择且消费根收到所保存的同一 Task；消费者在独立根按原定义解码并运行。`
- `completion` `消费根自己的终点或异常；完成回调、引擎完成状态与外部投递分别按对应实际证据判定。`
- `ifOnlySavedOrLaunched` `保留原根已达效果及其最终已知处置；后台开始及完成为 UNKNOWN。`
- `unavailable` `不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。`
- [`receipt branches and task saves`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/StatusFraOppdrag.kt#L35-L97) · [`JournalførVedtaksbrevTask`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/Journalf%C3%B8rVedtaksbrevTask.kt#L1-L48)

## relation.status-to-recovery

EXPLICIT_TASK_SCHEDULE

[源定义](../behavior-candidates.yaml#/candidates/9/relationships/5) · [逐项许可](../reviews/stage-5-acceptance.yaml#/relationships/31) · [生成许可](../reviews/stage-5-acceptance.yaml#/stage6Generation/conditionalNotesOnlyRelationshipIds/22)

**LIMITED** · 仅生成带明示门槛的关系说明。
  不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。

- 生产方 `task.status-fra-oppdrag` · 关联方 `task.iverksett-mot-familie-tilbake`
- 条件关联说明。两端各自以实际入口与观察证据为准。
- 独立查看 [`task.status-fra-oppdrag`](continuation-04.md#taskstatus-fra-oppdrag)
- 独立查看 [`task.iverksett-mot-familie-tilbake`](continuation-02.md#taskiverksett-mot-familie-tilbake)
- 守卫 · KVITTERT_OK，下一步为 IVERKSETT_MOT_FAMILIE_TILBAKE。
- 守卫 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- 同值或参数 · status DTO behandlingsId 与原 metadata → 目标 Task.payload（及对应 metadata） · Long / Properties
  - 值来源 · 仅走该 next-step 分支；使用相应 factory，journal 明确转成决定 ID 文本。
  - 可用条件 · KVITTERT_OK，下一步为 IVERKSETT_MOT_FAMILIE_TILBAKE。
  - 可用条件 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- `sourceDefinitionNodes` `[{"id": "statusstatusRecovery", "ref": "endpoint-facts/continuations/task.status-fra-oppdrag.yaml#/flow/2/body/8/else/2/cases/1/flow/1"}]`
- `producerSites` `[{"sourceNodeId": "statusstatusRecovery", "sourceEffects": [{"definitionRef": "task.status-fra-oppdrag", "effectId": "statusRecoverySchedule", "iterations": [], "category": "asyncEffects", "executionIdentity": "以原 continuation 的真实执行关联和尝试身份定位。", "scheduledExecutionIdentity": "只在确有同一 Task 或闭包执行证据时关联实际后台实例。"}], "sourceBindings": {"task": {"ref": "$steps.statusstatusRecoveryConstruct.result.task"}}, "iterations": [], "schedulePoint": "Task constructed/serialized then TaskRepositoryWrapper.save delegates external TaskService.save; pending transaction commit", "sourceActivation": "Task engine selection after committed record; actual dispatch/context UNKNOWN"}]`
- `activation` `需确认实际持久化记录可见、引擎选择且消费根收到所保存的同一 Task；消费者在独立根按原定义解码并运行。`
- `completion` `消费根自己的终点或异常；完成回调、引擎完成状态与外部投递分别按对应实际证据判定。`
- `ifOnlySavedOrLaunched` `保留原根已达效果及其最终已知处置；后台开始及完成为 UNKNOWN。`
- `unavailable` `不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。`
- [`receipt branches and task saves`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/StatusFraOppdrag.kt#L35-L97) · [`IverksettMotFamilieTilbakeTask`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/IverksettMotFamilieTilbakeTask.kt#L1-L45)

## relation.status-to-finalization

EXPLICIT_TASK_SCHEDULE

[源定义](../behavior-candidates.yaml#/candidates/9/relationships/6) · [逐项许可](../reviews/stage-5-acceptance.yaml#/relationships/32) · [生成许可](../reviews/stage-5-acceptance.yaml#/stage6Generation/conditionalNotesOnlyRelationshipIds/23)

**LIMITED** · 仅生成带明示门槛的关系说明。
  不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。

- 生产方 `task.status-fra-oppdrag` · 关联方 `task.ferdigstill-behandling`
- 条件关联说明。两端各自以实际入口与观察证据为准。
- 独立查看 [`task.status-fra-oppdrag`](continuation-04.md#taskstatus-fra-oppdrag)
- 独立查看 [`task.ferdigstill-behandling`](continuation-02.md#taskferdigstill-behandling)
- 守卫 · KVITTERT_OK，下一步为 FERDIGSTILLE_BEHANDLING。
- 守卫 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- 同值或参数 · status DTO aktørId 和 behandlingsId → 目标 Task.payload（及对应 metadata） · String / Long
  - 值来源 · 仅走该 next-step 分支；使用相应 factory，journal 明确转成决定 ID 文本。
  - 可用条件 · KVITTERT_OK，下一步为 FERDIGSTILLE_BEHANDLING。
  - 可用条件 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- `sourceDefinitionNodes` `[{"id": "statusstatusFinish", "ref": "endpoint-facts/continuations/task.status-fra-oppdrag.yaml#/flow/2/body/8/else/2/cases/2/flow/1"}]`
- `producerSites` `[{"sourceNodeId": "statusstatusFinish", "sourceEffects": [{"definitionRef": "task.status-fra-oppdrag", "effectId": "statusFinishSchedule", "iterations": [], "category": "asyncEffects", "executionIdentity": "以原 continuation 的真实执行关联和尝试身份定位。", "scheduledExecutionIdentity": "只在确有同一 Task 或闭包执行证据时关联实际后台实例。"}], "sourceBindings": {"task": {"ref": "$steps.statusstatusFinishConstruct.result.task"}}, "iterations": [], "schedulePoint": "Task constructed/serialized then TaskRepositoryWrapper.save delegates external TaskService.save; pending transaction commit", "sourceActivation": "Task engine selection after committed record; actual dispatch/context UNKNOWN"}]`
- `activation` `需确认实际持久化记录可见、引擎选择且消费根收到所保存的同一 Task；消费者在独立根按原定义解码并运行。`
- `completion` `消费根自己的终点或异常；完成回调、引擎完成状态与外部投递分别按对应实际证据判定。`
- `ifOnlySavedOrLaunched` `保留原根已达效果及其最终已知处置；后台开始及完成为 UNKNOWN。`
- `unavailable` `不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。`
- [`receipt branches and task saves`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/StatusFraOppdrag.kt#L35-L97) · [`FerdigstillBehandlingTask`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/FerdigstillBehandlingTask.kt#L24-L31)

## relation.payment-to-infotrygd-decision-feed

EXPLICIT_TASK_SCHEDULE

[源定义](../behavior-candidates.yaml#/candidates/9/relationships/8) · [逐项许可](../reviews/stage-5-acceptance.yaml#/relationships/34) · [生成许可](../reviews/stage-5-acceptance.yaml#/stage6Generation/conditionalNotesOnlyRelationshipIds/24)

**LIMITED** · 仅生成带明示门槛的关系说明。
  不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。

- 生产方 `task.iverksett-mot-oppdrag` · 关联方 `task.send-vedtak-infotrygd`
- 条件关联说明。两端各自以实际入口与观察证据为准。
- 独立查看 [`task.iverksett-mot-oppdrag`](continuation-02.md#taskiverksett-mot-oppdrag)
- 独立查看 [`task.send-vedtak-infotrygd`](continuation-04.md#tasksend-vedtak-infotrygd)
- 守卫 · 已正常返回支付实施；前一已实施处理不存在、其类型为 MIGRERING_FRA_INFOTRYGD_OPPHØRT，或当前处理为人工迁移。
- 守卫 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- 同值或参数 · 实际实施处理的 behandling.id 与当前受益人活跃标识 → InfotrygdVedtakFeedTaskDto in Task.payload 与 metadata · Long / String
  - 值来源 · 工厂以两值编解码 JSON，并另设置标识 metadata；worker 以处理 ID 重查权益；不绑定 HTTP DTO。
  - 可用条件 · 已正常返回支付实施；前一已实施处理不存在、其类型为 MIGRERING_FRA_INFOTRYGD_OPPHØRT，或当前处理为人工迁移。
  - 可用条件 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- `sourceDefinitionNodes` `[{"id": "economicWorkFeedSave", "ref": "endpoint-facts/continuations/task.iverksett-mot-oppdrag.yaml#/flow/0/flow/2/body/1/flow/11/flow/4/then/4"}]`
- `producerSites` `[{"sourceNodeId": "economicWorkFeedSave", "sourceEffects": [{"definitionRef": "task.iverksett-mot-oppdrag", "effectId": "economicWorkFeedSaveAttempt", "iterations": [], "category": "localEffects", "executionIdentity": "以原 continuation 的真实执行关联和尝试身份定位。"}, {"definitionRef": "task.iverksett-mot-oppdrag", "effectId": "economicWorkFeedDispatch", "iterations": [], "category": "asyncEffects", "executionIdentity": "以原 continuation 的真实执行关联和尝试身份定位。", "scheduledExecutionIdentity": "只在确有同一 Task 或闭包执行证据时关联实际后台实例。"}], "sourceBindings": {"task": {"ref": "$steps.economicWorkFeedTask.result.value"}}, "iterations": [], "schedulePoint": "Source save attempt and normally returned call, commit unknown", "sourceActivation": "Task storage, actual commit and processing engine eligibility and dispatch; worker does not execute synchronously"}]`
- `activation` `需确认实际持久化记录可见、引擎选择且消费根收到所保存的同一 Task；消费者在独立根按原定义解码并运行。`
- `completion` `消费根自己的终点或异常；完成回调、引擎完成状态与外部投递分别按对应实际证据判定。`
- `ifOnlySavedOrLaunched` `保留原根已达效果及其最终已知处置；后台开始及完成为 UNKNOWN。`
- `unavailable` `不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。`
- [`dispatch treatment step`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/IverksettMotOppdragTask.kt#L30-L36) · [`conditional feed task`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/IverksettMotOppdrag.kt#L60-L84) · [`SendVedtakTilInfotrygdTask`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/SendVedtakTilInfotrygdTask.kt#L31-L54)

## relation.recovery-to-decision-archive

EXPLICIT_TASK_SCHEDULE

[源定义](../behavior-candidates.yaml#/candidates/9/relationships/9) · [逐项许可](../reviews/stage-5-acceptance.yaml#/relationships/35) · [生成许可](../reviews/stage-5-acceptance.yaml#/stage6Generation/conditionalNotesOnlyRelationshipIds/25)

**LIMITED** · 仅生成带明示门槛的关系说明。
  不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。

- 生产方 `task.iverksett-mot-familie-tilbake` · 关联方 `task.journalfor-vedtaksbrev`
- 条件关联说明。两端各自以实际入口与观察证据为准。
- 独立查看 [`task.iverksett-mot-familie-tilbake`](continuation-02.md#taskiverksett-mot-familie-tilbake)
- 独立查看 [`task.journalfor-vedtaksbrev`](continuation-03.md#taskjournalfor-vedtaksbrev)
- 守卫 · 存在活动决定；按实际追偿条件完成前序路径，处理允许寄决定信。
- 守卫 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- 同值或参数 · 实际活动 vedtak.id 与原 Task metadata → JournalførVedtaksbrevTask payload 与 metadata · Long → String / Properties
  - 值来源 · 使用当前活动决定 ID 转文本；条件可跳过远端追偿，仍可创建归档任务。
  - 可用条件 · 存在活动决定；按实际追偿条件完成前序路径，处理允许寄决定信。
  - 可用条件 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- `producerSites` `[{"sourceNodeId": "recoveryJournalTask", "sourceEffects": [{"definitionRef": "task.iverksett-mot-familie-tilbake", "effectId": "recoveryJournalTask_recoveryJournalTaskWrite", "iterations": [], "category": "asyncEffects", "executionIdentity": "以原 continuation 的真实执行关联和尝试身份定位。", "scheduledExecutionIdentity": "只在确有同一 Task 或闭包执行证据时关联实际后台实例。"}], "sourceBindings": {"task": {"transform": "SavedJournalTaskActualDecisionID_PreservedMetadata", "args": [{"ref": "$continuation.inputs.task"}]}}, "iterations": [], "schedulePoint": "共享根的原 Task 构造和保存位置。"}]`
- `activation` `需确认实际持久化记录可见、引擎选择且消费根收到所保存的同一 Task；消费者在独立根按原定义解码并运行。`
- `completion` `消费根自己的终点或异常；完成回调、引擎完成状态与外部投递分别按对应实际证据判定。`
- `ifOnlySavedOrLaunched` `保留原根已达效果及其最终已知处置；后台开始及完成为 UNKNOWN。`
- `unavailable` `不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。`
- [`optional recovery, then guarded archive scheduling`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/IverksettMotFamilieTilbake.kt#L28-L62) · [`decode decision id`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/Journalf%C3%B8rVedtaksbrevTask.kt#L20-L44)

## relation.send-treatment-letter-distribution

EXPLICIT_TASK_SCHEDULE

[源定义](../behavior-candidates.yaml#/candidates/10/relationships/0) · [逐项许可](../reviews/stage-5-acceptance.yaml#/relationships/36) · [生成许可](../reviews/stage-5-acceptance.yaml#/stage6Generation/conditionalNotesOnlyRelationshipIds/26)

**LIMITED** · 仅生成带明示门槛的关系说明。
  不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。

- 生产方 `op.http.dokument-controller.send-brev` · 关联方 `task.distribuer-dokument`
- 条件关联说明。两端各自以实际入口与观察证据为准。
- 独立查看 [`op.http.dokument-controller.send-brev`](endpoint-02-part-3.md#ophttpdokument-controllersend-brev)
- 独立查看 [`task.distribuer-dokument`](continuation-01.md#taskdistribuer-dokument)
- 守卫 · 发送服务已正常完成前置处理；从归档结果建立 Map；当前 journalpost 条目可用。
- 守卫 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- 同值或参数 · 归档返回的 journalpostId、该 Map 项的接收者、模板、可空 treatment ID、可空地址 → DistribuerDokumentDTO / task metadata · String / Long? / Brevmal / Boolean / ManuellAdresseInfo?
  - 值来源 · 每个 Map 条目用源码 factory；erManueltSendt=true；案件发送的 DTO treatmentId 为 null。
  - 可用条件 · 发送服务已正常完成前置处理；从归档结果建立 Map；当前 journalpost 条目可用。
  - 可用条件 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- `producerCall` `{"behaviorId": "behavior.dokument-controller.send-brev", "callId": "invoke"}`
- `sourceDefinitionNodes` `[{"id": "manualDispatchTask", "ref": "endpoint-facts/definitions/op.http.dokument-controller.send-brev.yaml#/flow/0/flow/19/body/11/body/7"}]`
- `producerSites` `[{"sourceNodeId": "manualDispatchTask", "sourceEffects": [{"definitionRef": "op.http.dokument-controller.send-brev", "effectId": "manualDistributionTaskSave", "iterations": [{"loopId": "manualDispatch", "index": "该保存或派发节点所在的真实零基迭代下标"}], "category": "asyncEffects", "callId": "invoke", "scheduledExecutionIdentity": "只在确有同一 Task 或闭包执行证据时关联实际后台实例。"}], "sourceBindings": {"task": {"ref": "$steps.dispatchTaskCopy.result.value"}}, "iterations": ["manualDispatch"], "schedulePoint": "Construct/serialize/trigger/copy completed; save invocation pending actual transaction outcome", "sourceActivation": "Committed task/engine selection required; runtime UNKNOWN; no doTask expansion"}]`
- `activation` `需确认实际持久化记录可见、引擎选择且消费根收到所保存的同一 Task；消费者在独立根按原定义解码并运行。`
- `completion` `消费根自己的终点或异常；完成回调、引擎完成状态与外部投递分别按对应实际证据判定。`
- `ifOnlySavedOrLaunched` `保留原根已达效果及其最终已知处置；后台开始及完成为 UNKNOWN。`
- `unavailable` `不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。`
- [`DokumentController.sendBrev`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/brev/DokumentController.kt#L107-L137) · [`archive results keyed by journalpostId`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/brev/DokumentService.kt#L74-L134) · [`map entry to task payload`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/brev/DokumentService.kt#L210-L234) · [`doTask`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/DistribuerDokumentTask.kt#L26-L55)

## relation.send-case-letter-distribution

EXPLICIT_TASK_SCHEDULE

[源定义](../behavior-candidates.yaml#/candidates/11/relationships/0) · [逐项许可](../reviews/stage-5-acceptance.yaml#/relationships/39) · [生成许可](../reviews/stage-5-acceptance.yaml#/stage6Generation/conditionalNotesOnlyRelationshipIds/27)

**LIMITED** · 仅生成带明示门槛的关系说明。
  不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。

- 生产方 `op.http.dokument-controller.send-brev-pa-fagsak` · 关联方 `task.distribuer-dokument`
- 条件关联说明。两端各自以实际入口与观察证据为准。
- 独立查看 [`op.http.dokument-controller.send-brev-pa-fagsak`](endpoint-02-part-3.md#ophttpdokument-controllersend-brev-pa-fagsak)
- 独立查看 [`task.distribuer-dokument`](continuation-01.md#taskdistribuer-dokument)
- 守卫 · 发送服务已正常完成前置处理；从归档结果建立 Map；当前 journalpost 条目可用。
- 守卫 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- 同值或参数 · 归档返回的 journalpostId、该 Map 项的接收者、模板、可空 treatment ID、可空地址 → DistribuerDokumentDTO / task metadata · String / Long? / Brevmal / Boolean / ManuellAdresseInfo?
  - 值来源 · 每个 Map 条目用源码 factory；erManueltSendt=true；案件发送的 DTO treatmentId 为 null。
  - 可用条件 · 发送服务已正常完成前置处理；从归档结果建立 Map；当前 journalpost 条目可用。
  - 可用条件 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- `producerCall` `{"behaviorId": "behavior.dokument-controller.send-brev-pa-fagsak", "callId": "invoke"}`
- `sourceDefinitionNodes` `[{"id": "manualDispatchTask", "ref": "endpoint-facts/definitions/op.http.dokument-controller.send-brev-pa-fagsak.yaml#/flow/0/flow/12/body/9/body/7"}]`
- `producerSites` `[{"sourceNodeId": "manualDispatchTask", "sourceEffects": [{"definitionRef": "op.http.dokument-controller.send-brev-pa-fagsak", "effectId": "manualDistributionTaskSave", "iterations": [{"loopId": "manualDispatch", "index": "该保存或派发节点所在的真实零基迭代下标"}], "category": "asyncEffects", "callId": "invoke", "scheduledExecutionIdentity": "只在确有同一 Task 或闭包执行证据时关联实际后台实例。"}], "sourceBindings": {"task": {"ref": "$steps.dispatchTaskCopy.result.value"}}, "iterations": ["manualDispatch"], "schedulePoint": "Construct/serialize/trigger/copy completed; save invocation pending actual transaction outcome", "sourceActivation": "Committed task/engine selection required; runtime UNKNOWN; no doTask expansion"}]`
- `activation` `需确认实际持久化记录可见、引擎选择且消费根收到所保存的同一 Task；消费者在独立根按原定义解码并运行。`
- `completion` `消费根自己的终点或异常；完成回调、引擎完成状态与外部投递分别按对应实际证据判定。`
- `ifOnlySavedOrLaunched` `保留原根已达效果及其最终已知处置；后台开始及完成为 UNKNOWN。`
- `unavailable` `不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。`
- [`DokumentController.sendBrevPåFagsak`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/brev/DokumentController.kt#L158-L179) · [`archive results keyed by journalpostId`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/brev/DokumentService.kt#L74-L134) · [`map entry to task payload`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/brev/DokumentService.kt#L210-L234) · [`doTask`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/DistribuerDokumentTask.kt#L26-L55)

## relation.payment-share-scan-dispatch

IN_MEMORY_DISPATCH

[源定义](../behavior-candidates.yaml#/candidates/13/relationships/0) · [逐项许可](../reviews/stage-5-acceptance.yaml#/relationships/42) · [生成许可](../reviews/stage-5-acceptance.yaml#/stage6Generation/conditionalNotesOnlyRelationshipIds/28)

**LIMITED** · 仅生成带明示门槛的关系说明。
  不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。

- 生产方 `op.http.forvalter-controller.identifiser-utbetalinger-over100-prosent` · 关联方 `continuation.forvalter.scan-over-100`
- 条件关联说明。两端各自以实际入口与观察证据为准。
- 独立查看 [`op.http.forvalter-controller.identifiser-utbetalinger-over100-prosent`](endpoint-02-part-3.md#ophttpforvalter-controlleridentifiser-utbetalinger-over100-prosent)
- 独立查看 [`continuation.forvalter.scan-over-100`](continuation-01.md#continuationforvalterscan-over-100)
- 守卫 · UUID 生成并到达 thread 建立/启动；任务体实际开始执行。
- 同值或参数 · UUID.randomUUID().toString() → ForvalterService.identifiserUtbetalingerOver100Prosent(callId) · String
  - 值来源 · 闭包捕获同一个字符串；HTTP Pair 不向线程供值。
  - 可用条件 · UUID 生成并到达 thread 建立/启动；任务体实际开始执行。
- `producerCall` `{"behaviorId": "behavior.forvalter-controller.identifiser-utbetalinger-over100-prosent", "callId": "invoke"}`
- `sourceDefinitionNodes` `[{"id": "scanThread", "ref": "endpoint-facts/definitions/op.http.forvalter-controller.identifiser-utbetalinger-over100-prosent.yaml#/flow/1/flow/1"}]`
- `producerSites` `[{"sourceNodeId": "scanThread", "sourceEffects": [{"definitionRef": "op.http.forvalter-controller.identifiser-utbetalinger-over100-prosent", "effectId": "diagnosticThread", "iterations": [], "category": "asyncEffects", "callId": "invoke", "scheduledExecutionIdentity": "只在确有同一 Task 或闭包执行证据时关联实际后台实例。"}], "sourceBindings": {"callId": {"ref": "$steps.scanUUID.result.value"}}, "iterations": [], "schedulePoint": "Actual JVM thread start", "sourceActivation": "OS/JVM thread scheduling independent of HTTP"}]`
- `activation` `需实际执行调度所绑定的闭包，并保留该次捕获值和执行身份；启动与执行返回各自记录。`
- `completion` `消费根自己的终点或异常；完成回调、引擎完成状态与外部投递分别按对应实际证据判定。`
- `ifOnlySavedOrLaunched` `保留原根已达效果及其最终已知处置；后台开始及完成为 UNKNOWN。`
- `unavailable` `不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。`
- [`thread closure captures UUID string`](../../../../src/main/kotlin/no/nav/familie/ba/sak/internal/ForvalterController.kt#L111-L118) · [`MDC and scan entry`](../../../../src/main/kotlin/no/nav/familie/ba/sak/internal/ForvalterService.kt#L143-L150)

## relation.payment-share-page-dispatch

IN_MEMORY_DISPATCH

[源定义](../behavior-candidates.yaml#/candidates/13/relationships/1) · [逐项许可](../reviews/stage-5-acceptance.yaml#/relationships/43) · [生成许可](../reviews/stage-5-acceptance.yaml#/stage6Generation/conditionalNotesOnlyRelationshipIds/29)

**LIMITED** · 仅生成带明示门槛的关系说明。
  不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。

- 生产方 `continuation.forvalter.scan-over-100` · 关联方 `continuation.forvalter.check-payment-page`
- 条件关联说明。两端各自以实际入口与观察证据为准。
- 独立查看 [`continuation.forvalter.scan-over-100`](continuation-01.md#continuationforvalterscan-over-100)
- 独立查看 [`continuation.forvalter.check-payment-page`](continuation-01.md#continuationforvaltercheck-payment-page)
- 守卫 · 分页查询有当前 paged slice，提取当前页对象并构造 async；页任务体实际执行。
- 同值或参数 · 当前 slice 的 fagsaker/sideNr 及根 callId → async 闭包：校验 caseIds，页日志使用 sideNr/MDC · List&lt;Long&gt; / Int / String
  - 值来源 · 按 slice 物化列表；捕获当前页，禁止从 HTTP 响应派生。
  - 可用条件 · 分页查询有当前 paged slice，提取当前页对象并构造 async；页任务体实际执行。
- `sourceDefinitionNodes` `[{"id": "launchPage", "ref": "endpoint-facts/continuations/continuation.forvalter.scan-over-100.yaml#/flow/2/body/1"}]`
- `producerSites` `[{"sourceNodeId": "launchPage", "sourceEffects": [{"definitionRef": "continuation.forvalter.scan-over-100", "effectId": "pageCoroutine", "iterations": [{"loopId": "pages", "index": "该保存或派发节点所在的真实零基迭代下标"}], "category": "asyncEffects", "executionIdentity": "以原 continuation 的真实执行关联和尝试身份定位。", "scheduledExecutionIdentity": "只在确有同一 Task 或闭包执行证据时关联实际后台实例。"}], "sourceBindings": {"caseIds": {"ref": "$steps.capturePage.result.caseIds"}, "callId": {"ref": "$continuation.inputs.callId"}, "sideNr": {"ref": "$steps.capturePage.result.pageNumber"}}, "iterations": ["pages"], "schedulePoint": "Actual async created and deferred appended; not durable persisted Task", "sourceActivation": "Default coroutine dispatcher schedules this in-memory page body while the HTTP caller has already returned"}]`
- `activation` `需实际执行调度所绑定的闭包，并保留该次捕获值和执行身份；启动与执行返回各自记录。`
- `completion` `消费根自己的终点或异常；完成回调、引擎完成状态与外部投递分别按对应实际证据判定。`
- `ifOnlySavedOrLaunched` `保留原根已达效果及其最终已知处置；后台开始及完成为 UNKNOWN。`
- `unavailable` `不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。`
- [`page capture/async/await`](../../../../src/main/kotlin/no/nav/familie/ba/sak/internal/ForvalterService.kt#L154-L185) · [`page validator`](../../../../src/main/kotlin/no/nav/familie/ba/sak/internal/ForvalterService.kt#L190-L208)

## relation.rates-one-enqueue

EXPLICIT_TASK_SCHEDULE

[源定义](../behavior-candidates.yaml#/candidates/15/relationships/0) · [逐项许可](../reviews/stage-5-acceptance.yaml#/relationships/45) · [生成许可](../reviews/stage-5-acceptance.yaml#/stage6Generation/conditionalNotesOnlyRelationshipIds/30)

**LIMITED** · 仅生成带明示门槛的关系说明。
  不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。

- 生产方 `op.http.satsendring-controller.utfor-satsendring-itask-pa-fagsak` · 关联方 `task.satsendring`
- 条件关联说明。两端各自以实际入口与观察证据为准。
- 独立查看 [`op.http.satsendring-controller.utfor-satsendring-itask-pa-fagsak`](endpoint-03.md#ophttpsatsendring-controllerutfor-satsendring-itask-pa-fagsak)
- 独立查看 [`task.satsendring`](continuation-03.md#tasksatsendring)
- 守卫 · 已获得请求的 fagsakId。
- 守卫 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- 同值或参数 · 本分支 fagsakId，及源码选出的 SATSENDRINGMÅNED_JULI_2023 → Task.payload SatsendringTaskDto · Long / YearMonth
  - 值来源 · 按工厂 JSON 编解码，metadata 字符串仅为关联。
  - 可用条件 · 已获得请求的 fagsakId。
  - 可用条件 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- `producerCall` `{"behaviorId": "behavior.satsendring-controller.utfor-satsendring-itask-pa-fagsak", "callId": "invoke"}`
- `sourceDefinitionNodes` `[{"id": "oneSaveTask", "ref": "endpoint-facts/definitions/op.http.satsendring-controller.utfor-satsendring-itask-pa-fagsak.yaml#/flow/2/flow/1/body/3/flow/2"}]`
- `producerSites` `[{"sourceNodeId": "oneSaveTask", "sourceEffects": [{"definitionRef": "op.http.satsendring-controller.utfor-satsendring-itask-pa-fagsak", "effectId": "oneTaskRow", "iterations": [], "category": "localEffects", "callId": "invoke"}, {"definitionRef": "op.http.satsendring-controller.utfor-satsendring-itask-pa-fagsak", "effectId": "oneJob", "iterations": [], "category": "asyncEffects", "callId": "invoke", "scheduledExecutionIdentity": "只在确有同一 Task 或闭包执行证据时关联实际后台实例。"}], "sourceBindings": {"task": {"ref": "$steps.oneSaveTaskConstruct.result.task"}}, "iterations": [], "schedulePoint": "Task save under service transaction; actual commit/activation conditional", "sourceActivation": "Independent engine after persistence"}]`
- `activation` `需确认实际持久化记录可见、引擎选择且消费根收到所保存的同一 Task；消费者在独立根按原定义解码并运行。`
- `completion` `消费根自己的终点或异常；完成回调、引擎完成状态与外部投递分别按对应实际证据判定。`
- `ifOnlySavedOrLaunched` `保留原根已达效果及其最终已知处置；后台开始及完成为 UNKNOWN。`
- `unavailable` `不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。`
- [`entry and selected case(s)`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/autovedtak/satsendring/SatsendringController.kt#L39-L43) · [`actual source month`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/autovedtak/satsendring/StartSatsendring.kt#L165-L171) · [`save rate record and Task`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/OpprettTaskService.kt#L117-L131) · [`decode and execute`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/SatsendringTask.kt#L21-L38)

## relation.rates-many-enqueue

EXPLICIT_TASK_SCHEDULE

[源定义](../behavior-candidates.yaml#/candidates/15/relationships/1) · [逐项许可](../reviews/stage-5-acceptance.yaml#/relationships/46) · [生成许可](../reviews/stage-5-acceptance.yaml#/stage6Generation/conditionalNotesOnlyRelationshipIds/31)

**LIMITED** · 仅生成带明示门槛的关系说明。
  不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。

- 生产方 `op.http.satsendring-controller.utfor-satsendring-itask-pa-fagsaker` · 关联方 `task.satsendring`
- 条件关联说明。两端各自以实际入口与观察证据为准。
- 独立查看 [`op.http.satsendring-controller.utfor-satsendring-itask-pa-fagsaker`](endpoint-03.md#ophttpsatsendring-controllerutfor-satsendring-itask-pa-fagsaker)
- 独立查看 [`task.satsendring`](continuation-03.md#tasksatsendring)
- 守卫 · 已到达 Set 中的当前 fagsakId；空集合无任务。
- 守卫 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- 同值或参数 · 本分支 fagsakId，及源码选出的 SATSENDRINGMÅNED_JULI_2023 → Task.payload SatsendringTaskDto · Long / YearMonth
  - 值来源 · 按工厂 JSON 编解码，metadata 字符串仅为关联。
  - 可用条件 · 已到达 Set 中的当前 fagsakId；空集合无任务。
  - 可用条件 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- `producerCall` `{"behaviorId": "behavior.satsendring-controller.utfor-satsendring-itask-pa-fagsaker", "callId": "invoke"}`
- `sourceDefinitionNodes` `[{"id": "caseSaveTask", "ref": "endpoint-facts/definitions/op.http.satsendring-controller.utfor-satsendring-itask-pa-fagsaker.yaml#/flow/2/body/0/flow/1/body/3/flow/2"}]`
- `producerSites` `[{"sourceNodeId": "caseSaveTask", "sourceEffects": [{"definitionRef": "op.http.satsendring-controller.utfor-satsendring-itask-pa-fagsaker", "effectId": "caseTaskRow", "iterations": [{"loopId": "cases", "index": "该保存或派发节点所在的真实零基迭代下标"}], "category": "localEffects", "callId": "invoke"}, {"definitionRef": "op.http.satsendring-controller.utfor-satsendring-itask-pa-fagsaker", "effectId": "caseJob", "iterations": [{"loopId": "cases", "index": "该保存或派发节点所在的真实零基迭代下标"}], "category": "asyncEffects", "callId": "invoke", "scheduledExecutionIdentity": "只在确有同一 Task 或闭包执行证据时关联实际后台实例。"}], "sourceBindings": {"task": {"ref": "$steps.caseSaveTaskConstruct.result.task"}}, "iterations": ["cases"], "schedulePoint": "Task save under service transaction; actual commit/activation conditional", "sourceActivation": "Independent engine after persistence"}]`
- `activation` `需确认实际持久化记录可见、引擎选择且消费根收到所保存的同一 Task；消费者在独立根按原定义解码并运行。`
- `completion` `消费根自己的终点或异常；完成回调、引擎完成状态与外部投递分别按对应实际证据判定。`
- `ifOnlySavedOrLaunched` `保留原根已达效果及其最终已知处置；后台开始及完成为 UNKNOWN。`
- `unavailable` `不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。`
- [`entry and selected case(s)`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/autovedtak/satsendring/SatsendringController.kt#L45-L49) · [`actual source month`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/autovedtak/satsendring/StartSatsendring.kt#L165-L171) · [`save rate record and Task`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/OpprettTaskService.kt#L117-L131) · [`decode and execute`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/SatsendringTask.kt#L21-L38)

## relation.rates-identities-enqueue

EXPLICIT_TASK_SCHEDULE

[源定义](../behavior-candidates.yaml#/candidates/15/relationships/2) · [逐项许可](../reviews/stage-5-acceptance.yaml#/relationships/47) · [生成许可](../reviews/stage-5-acceptance.yaml#/stage6Generation/conditionalNotesOnlyRelationshipIds/32)

**LIMITED** · 仅生成带明示门槛的关系说明。
  不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。

- 生产方 `op.http.satsendring-controller.utfor-satsendring-pa-liste-identer` · 关联方 `task.satsendring`
- 条件关联说明。两端各自以实际入口与观察证据为准。
- 独立查看 [`op.http.satsendring-controller.utfor-satsendring-pa-liste-identer`](endpoint-03.md#ophttpsatsendring-controllerutfor-satsendring-pa-liste-identer)
- 独立查看 [`task.satsendring`](continuation-03.md#tasksatsendring)
- 守卫 · 当前 ident 已解析为 actor；案件运行且未归档，无同月 Satskjøring 且仍为旧费率。
- 守卫 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- 同值或参数 · 本分支 fagsakId，及源码选出的 SATSENDRINGMÅNED_JULI_2023 → Task.payload SatsendringTaskDto · Long / YearMonth
  - 值来源 · 按工厂 JSON 编解码，metadata 字符串仅为关联。
  - 可用条件 · 当前 ident 已解析为 actor；案件运行且未归档，无同月 Satskjøring 且仍为旧费率。
  - 可用条件 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- `producerCall` `{"behaviorId": "behavior.satsendring-controller.utfor-satsendring-pa-liste-identer", "callId": "invoke"}`
- `sourceDefinitionNodes` `[{"id": "identCaseSaveTask", "ref": "endpoint-facts/definitions/op.http.satsendring-controller.utfor-satsendring-pa-liste-identer.yaml#/flow/2/body/5/body/1/then/3/then/0/body/3"}]`
- `producerSites` `[{"sourceNodeId": "identCaseSaveTask", "sourceEffects": [{"definitionRef": "op.http.satsendring-controller.utfor-satsendring-pa-liste-identer", "effectId": "identCaseTaskRow", "iterations": [{"loopId": "identifiers", "index": "该保存或派发节点所在的真实零基迭代下标"}, {"loopId": "runningCases", "index": "该保存或派发节点所在的真实零基迭代下标"}], "category": "localEffects", "callId": "invoke"}, {"definitionRef": "op.http.satsendring-controller.utfor-satsendring-pa-liste-identer", "effectId": "identCaseJob", "iterations": [{"loopId": "identifiers", "index": "该保存或派发节点所在的真实零基迭代下标"}, {"loopId": "runningCases", "index": "该保存或派发节点所在的真实零基迭代下标"}], "category": "asyncEffects", "callId": "invoke", "scheduledExecutionIdentity": "只在确有同一 Task 或闭包执行证据时关联实际后台实例。"}], "sourceBindings": {"task": {"ref": "$steps.identCaseSaveTaskConstruct.result.task"}}, "iterations": ["identifiers", "runningCases"], "schedulePoint": "Task save under service transaction; actual commit/activation conditional", "sourceActivation": "Independent engine after persistence"}]`
- `activation` `需确认实际持久化记录可见、引擎选择且消费根收到所保存的同一 Task；消费者在独立根按原定义解码并运行。`
- `completion` `消费根自己的终点或异常；完成回调、引擎完成状态与外部投递分别按对应实际证据判定。`
- `ifOnlySavedOrLaunched` `保留原根已达效果及其最终已知处置；后台开始及完成为 UNKNOWN。`
- `unavailable` `不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。`
- [`entry and selected case(s)`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/autovedtak/satsendring/SatsendringController.kt#L69-L75) · [`identity and outdated guard`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/autovedtak/satsendring/StartSatsendring.kt#L105-L135) · [`save rate record and Task`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/OpprettTaskService.kt#L117-L131) · [`decode and execute`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/SatsendringTask.kt#L21-L38)

## relation.rates-test-enqueue

EXPLICIT_TASK_SCHEDULE

[源定义](../behavior-candidates.yaml#/candidates/15/relationships/3) · [逐项许可](../reviews/stage-5-acceptance.yaml#/relationships/48) · [生成许可](../reviews/stage-5-acceptance.yaml#/stage6Generation/conditionalNotesOnlyRelationshipIds/33)

**LIMITED** · 仅生成带明示门槛的关系说明。
  不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。

- 生产方 `op.http.test-verktoy-controller.utfor-satsendring-pa-fagsak` · 关联方 `task.satsendring`
- 条件关联说明。两端各自以实际入口与观察证据为准。
- 独立查看 [`op.http.test-verktoy-controller.utfor-satsendring-pa-fagsak`](endpoint-03.md#ophttptest-verktoy-controllerutfor-satsendring-pa-fagsak)
- 独立查看 [`task.satsendring`](continuation-03.md#tasksatsendring)
- 守卫 · 源码环境谓词 erPreprod() || erDev() 为真且构造及保存正常返回；框架实际注册和派发另证。
- 守卫 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- 同值或参数 · 本分支 fagsakId，及源码选出的 SATSENDRINGMÅNED_JULI_2023 → Task.payload SatsendringTaskDto · Long / YearMonth
  - 值来源 · 按工厂 JSON 编解码，metadata 字符串仅为关联。
  - 可用条件 · 源码环境谓词 erPreprod() || erDev() 为真且构造及保存正常返回；框架实际注册和派发另证。
  - 可用条件 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- `producerCall` `{"behaviorId": "behavior.test-verktoy-controller.utfor-satsendring-pa-fagsak", "callId": "invoke"}`
- `sourceDefinitionNodes` `[{"id": "oneSaveTask", "ref": "endpoint-facts/definitions/op.http.test-verktoy-controller.utfor-satsendring-pa-fagsak.yaml#/flow/1/then/1/body/3"}]`
- `producerSites` `[{"sourceNodeId": "oneSaveTask", "sourceEffects": [{"definitionRef": "op.http.test-verktoy-controller.utfor-satsendring-pa-fagsak", "effectId": "oneSaveTaskRow", "iterations": [], "category": "localEffects", "callId": "invoke"}, {"definitionRef": "op.http.test-verktoy-controller.utfor-satsendring-pa-fagsak", "effectId": "oneSaveTaskJob", "iterations": [], "category": "asyncEffects", "callId": "invoke", "scheduledExecutionIdentity": "只在确有同一 Task 或闭包执行证据时关联实际后台实例。"}], "sourceBindings": {"task": {"ref": "$steps.oneConstructTask.result.task"}}, "iterations": [], "schedulePoint": "Task save accepted; not actual worker completion", "sourceActivation": "Processing library after actual persistence/commit/eligibility, runtime UNKNOWN"}]`
- `activation` `需确认实际持久化记录可见、引擎选择且消费根收到所保存的同一 Task；消费者在独立根按原定义解码并运行。`
- `completion` `消费根自己的终点或异常；完成回调、引擎完成状态与外部投递分别按对应实际证据判定。`
- `ifOnlySavedOrLaunched` `保留原根已达效果及其最终已知处置；后台开始及完成为 UNKNOWN。`
- `unavailable` `不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。`
- [`entry and selected case(s)`](../../../../src/main/kotlin/no/nav/familie/ba/sak/internal/TestVerkt%C3%B8yController.kt#L64-L73) · [`actual source month`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/autovedtak/satsendring/StartSatsendring.kt#L165-L171) · [`save rate record and Task`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/OpprettTaskService.kt#L117-L131) · [`decode and execute`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/SatsendringTask.kt#L21-L38)

## relation.internal-reconciliation-enqueue

EXPLICIT_TASK_SCHEDULE

[源定义](../behavior-candidates.yaml#/candidates/17/relationships/0) · [逐项许可](../reviews/stage-5-acceptance.yaml#/relationships/51) · [生成许可](../reviews/stage-5-acceptance.yaml#/stage6Generation/conditionalNotesOnlyRelationshipIds/34)

**LIMITED** · 仅生成带明示门槛的关系说明。
  不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。

- 生产方 `op.http.test-verktoy-controller.kjor-intern-konsistensavstemming` · 关联方 `task.opprett-intern-konsistensavstemming`
- 条件关联说明。两端各自以实际入口与观察证据为准。
- 独立查看 [`op.http.test-verktoy-controller.kjor-intern-konsistensavstemming`](endpoint-03.md#ophttptest-verktoy-controllerkjor-intern-konsistensavstemming)
- 独立查看 [`task.opprett-intern-konsistensavstemming`](continuation-03.md#taskopprett-intern-konsistensavstemming)
- 守卫 · 源码环境谓词 erPreprod() || erDev() 为真且构造及保存正常返回；框架实际注册和派发另证。
- 守卫 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- 同值或参数 · maksAntallTasker → Task.payload 字符串由 worker 的 objectMapper.readValue 解码为 Int · Int → String → Int
  - 值来源 · 生产端 maksAntallTasker.toString() 写入数字文本；worker 使用 objectMapper.readValue&lt;Int&gt;(task.payload)。
  - 可用条件 · 源码环境谓词 erPreprod() || erDev() 为真且构造及保存正常返回；框架实际注册和派发另证。
  - 可用条件 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- `producerCall` `{"behaviorId": "behavior.test-verktoy-controller.kjor-intern-konsistensavstemming", "callId": "invoke"}`
- `sourceDefinitionNodes` `[{"id": "saveTask", "ref": "endpoint-facts/definitions/op.http.test-verktoy-controller.kjor-intern-konsistensavstemming.yaml#/flow/1/then/1"}]`
- `producerSites` `[{"sourceNodeId": "saveTask", "sourceEffects": [{"definitionRef": "op.http.test-verktoy-controller.kjor-intern-konsistensavstemming", "effectId": "saveTaskRow", "iterations": [], "category": "localEffects", "callId": "invoke"}, {"definitionRef": "op.http.test-verktoy-controller.kjor-intern-konsistensavstemming", "effectId": "saveTaskJob", "iterations": [], "category": "asyncEffects", "callId": "invoke", "scheduledExecutionIdentity": "只在确有同一 Task 或闭包执行证据时关联实际后台实例。"}], "sourceBindings": {"task": {"ref": "$steps.constructTask.result.task"}}, "iterations": [], "schedulePoint": "Task save accepted; not actual worker completion", "sourceActivation": "Processing library after actual persistence/commit/eligibility, runtime UNKNOWN"}]`
- `activation` `需确认实际持久化记录可见、引擎选择且消费根收到所保存的同一 Task；消费者在独立根按原定义解码并运行。`
- `completion` `消费根自己的终点或异常；完成回调、引擎完成状态与外部投递分别按对应实际证据判定。`
- `ifOnlySavedOrLaunched` `保留原根已达效果及其最终已知处置；后台开始及完成为 UNKNOWN。`
- `unavailable` `不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。`
- [`guard and enqueue`](../../../../src/main/kotlin/no/nav/familie/ba/sak/internal/TestVerkt%C3%B8yController.kt#L102-L111) · [`Int.toString writes numeric text; readValue decodes Int`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/OpprettInternKonsistensavstemmingTaskerTask.kt#L27-L44)

## relation.internal-reconciliation-chunk

EXPLICIT_TASK_SCHEDULE

[源定义](../behavior-candidates.yaml#/candidates/17/relationships/1) · [逐项许可](../reviews/stage-5-acceptance.yaml#/relationships/52) · [生成许可](../reviews/stage-5-acceptance.yaml#/stage6Generation/conditionalNotesOnlyRelationshipIds/35)

**LIMITED** · 仅生成带明示门槛的关系说明。
  不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。

- 生产方 `task.opprett-intern-konsistensavstemming` · 关联方 `task.intern-konsistensavstemming`
- 条件关联说明。两端各自以实际入口与观察证据为准。
- 独立查看 [`task.opprett-intern-konsistensavstemming`](continuation-03.md#taskopprett-intern-konsistensavstemming)
- 独立查看 [`task.intern-konsistensavstemming`](continuation-02.md#taskintern-konsistensavstemming)
- 守卫 · 读取未归档案件、排序后 chunked(3000).take(max)；存在当前块。
- 守卫 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- 同值或参数 · 当前分块案件 ID 与基于 index 的触发时间 → Task.payload 的 caseIds 与 Task.triggerTid · Set&lt;Long&gt; / LocalDateTime
  - 值来源 · List.toSet()；startTid.plusSeconds(15 * index.toLong())，不保证运行顺序。
  - 可用条件 · 读取未归档案件、排序后 chunked(3000).take(max)；存在当前块。
  - 可用条件 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- `sourceDefinitionNodes` `[{"id": "saveChunk", "ref": "endpoint-facts/continuations/task.opprett-intern-konsistensavstemming.yaml#/flow/3/body/0/flow/1"}]`
- `producerSites` `[{"sourceNodeId": "saveChunk", "sourceEffects": [{"definitionRef": "task.opprett-intern-konsistensavstemming", "effectId": "saveChunkRow", "iterations": [{"loopId": "chunks", "index": "该保存或派发节点所在的真实零基迭代下标"}], "category": "localEffects", "executionIdentity": "以原 continuation 的真实执行关联和尝试身份定位。"}, {"definitionRef": "task.opprett-intern-konsistensavstemming", "effectId": "saveChunkJob", "iterations": [{"loopId": "chunks", "index": "该保存或派发节点所在的真实零基迭代下标"}], "category": "asyncEffects", "executionIdentity": "以原 continuation 的真实执行关联和尝试身份定位。", "scheduledExecutionIdentity": "只在确有同一 Task 或闭包执行证据时关联实际后台实例。"}], "sourceBindings": {"task": {"ref": "$steps.constructTask.result.task"}}, "iterations": ["chunks"], "schedulePoint": "TaskService.save call reached; actual task persistence is unresolved", "sourceActivation": "Processing library after actual persistence/commit/eligibility, runtime UNKNOWN"}]`
- `activation` `需确认实际持久化记录可见、引擎选择且消费根收到所保存的同一 Task；消费者在独立根按原定义解码并运行。`
- `completion` `消费根自己的终点或异常；完成回调、引擎完成状态与外部投递分别按对应实际证据判定。`
- `ifOnlySavedOrLaunched` `保留原根已达效果及其最终已知处置；后台开始及完成为 UNKNOWN。`
- `unavailable` `不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。`
- [`chunk and save`](../../../../src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/%C3%B8konomi/internkonsistensavstemming/InternKonsistensavstemmingService.kt#L30-L49) · [`factory and payload`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/InternKonsistensavstemmingTask.kt#L30-L55)

## relation.internal-reconciliation-finance-read

IN_MEMORY_DISPATCH

[源定义](../behavior-candidates.yaml#/candidates/17/relationships/2) · [逐项许可](../reviews/stage-5-acceptance.yaml#/relationships/53) · [生成许可](../reviews/stage-5-acceptance.yaml#/stage6Generation/conditionalNotesOnlyRelationshipIds/36)

**LIMITED** · 仅生成带明示门槛的关系说明。
  不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。

- 生产方 `task.intern-konsistensavstemming` · 关联方 `continuation.internkonsistens.fetch-latest-orders`
- 条件关联说明。两端各自以实际入口与观察证据为准。
- 独立查看 [`task.intern-konsistensavstemming`](continuation-02.md#taskintern-konsistensavstemming)
- 独立查看 [`continuation.internkonsistens.fetch-latest-orders`](continuation-01.md#continuationinternkonsistensfetch-latest-orders)
- 守卫 · 已解码 caseIds 且到达 async；await 正常返回后才可消费结果。
- 同值或参数 · Task 解码的 fagsakIder → async 中的 finance client 请求 · Set&lt;Long&gt;
  - 值来源 · 闭包捕获；外部响应按 fagsakId 关联本地份额。
  - 可用条件 · 已解码 caseIds 且到达 async；await 正常返回后才可消费结果。
- `sourceDefinitionNodes` `[{"id": "launchRemote", "ref": "endpoint-facts/continuations/task.intern-konsistensavstemming.yaml#/flow/1"}]`
- `producerSites` `[{"sourceNodeId": "launchRemote", "sourceEffects": [{"definitionRef": "task.intern-konsistensavstemming", "effectId": "orderCoroutine", "iterations": [], "category": "asyncEffects", "executionIdentity": "以原 continuation 的真实执行关联和尝试身份定位。", "scheduledExecutionIdentity": "只在确有同一 Task 或闭包执行证据时关联实际后台实例。"}], "sourceBindings": {"caseIds": {"ref": "$steps.decode.result.cases"}}, "iterations": [], "schedulePoint": "Actual launch BEFORE local reads", "sourceActivation": "Independent coroutine, later runBlocking await"}]`
- `activation` `需实际执行调度所绑定的闭包，并保留该次捕获值和执行身份；启动与执行返回各自记录。`
- `completion` `消费根自己的终点或异常；完成回调、引擎完成状态与外部投递分别按对应实际证据判定。`
- `ifOnlySavedOrLaunched` `保留原根已达效果及其最终已知处置；后台开始及完成为 UNKNOWN。`
- `unavailable` `不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。`
- [`decode set`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/InternKonsistensavstemmingTask.kt#L30-L35) · [`capture async and join local rows`](../../../../src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/%C3%B8konomi/internkonsistensavstemming/InternKonsistensavstemmingService.kt#L73-L89)

## relation.autobrev-test-enqueue

EXPLICIT_TASK_SCHEDULE

[源定义](../behavior-candidates.yaml#/candidates/18/relationships/0) · [逐项许可](../reviews/stage-5-acceptance.yaml#/relationships/54) · [生成许可](../reviews/stage-5-acceptance.yaml#/stage6Generation/conditionalNotesOnlyRelationshipIds/37)

**LIMITED** · 仅生成带明示门槛的关系说明。
  不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。

- 生产方 `op.http.test-verktoy-controller.kjor-scheduler-for-autobrev` · 关联方 `task.autobrev`
- 条件关联说明。两端各自以实际入口与观察证据为准。
- 独立查看 [`op.http.test-verktoy-controller.kjor-scheduler-for-autobrev`](endpoint-03.md#ophttptest-verktoy-controllerkjor-scheduler-for-autobrev)
- 独立查看 [`task.autobrev`](continuation-01.md#taskautobrev)
- 守卫 · 源码环境谓词 erPreprod() || erDev() 为真且构造及保存正常返回；框架实际注册和派发另证。
- 守卫 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- 同值或参数 · 空 payload，默认触发时间 LocalDateTime.now().plusSeconds(30) → Autobrev worker Task · String / LocalDateTime
  - 值来源 · 源码构造，无 HTTP 参数；worker 重新选业务月份。
  - 可用条件 · 源码环境谓词 erPreprod() || erDev() 为真且构造及保存正常返回；框架实际注册和派发另证。
  - 可用条件 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- `producerCall` `{"behaviorId": "behavior.test-verktoy-controller.kjor-scheduler-for-autobrev", "callId": "invoke"}`
- `sourceDefinitionNodes` `[{"id": "saveTask", "ref": "endpoint-facts/definitions/op.http.test-verktoy-controller.kjor-scheduler-for-autobrev.yaml#/flow/1/then/1"}]`
- `producerSites` `[{"sourceNodeId": "saveTask", "sourceEffects": [{"definitionRef": "op.http.test-verktoy-controller.kjor-scheduler-for-autobrev", "effectId": "saveTaskRow", "iterations": [], "category": "localEffects", "callId": "invoke"}, {"definitionRef": "op.http.test-verktoy-controller.kjor-scheduler-for-autobrev", "effectId": "saveTaskJob", "iterations": [], "category": "asyncEffects", "callId": "invoke", "scheduledExecutionIdentity": "只在确有同一 Task 或闭包执行证据时关联实际后台实例。"}], "sourceBindings": {"task": {"ref": "$steps.constructTask.result.task"}}, "iterations": [], "schedulePoint": "Task save accepted; not actual worker completion", "sourceActivation": "Processing library after actual persistence/commit/eligibility, runtime UNKNOWN"}]`
- `activation` `需确认实际持久化记录可见、引擎选择且消费根收到所保存的同一 Task；消费者在独立根按原定义解码并运行。`
- `completion` `消费根自己的终点或异常；完成回调、引擎完成状态与外部投递分别按对应实际证据判定。`
- `ifOnlySavedOrLaunched` `保留原根已达效果及其最终已知处置；后台开始及完成为 UNKNOWN。`
- `unavailable` `不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。`
- [`optional test scheduler call`](../../../../src/main/kotlin/no/nav/familie/ba/sak/internal/TestVerkt%C3%B8yController.kt#L53-L62) · [`construct with empty payload`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/autovedtak/omregning/AutobrevScheduler.kt#L40-L50) · [`worker source`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/autovedtak/omregning/AutobrevTask.kt#L29-L32)

## relation.autobrev-supplement-enqueue

EXPLICIT_TASK_SCHEDULE

[源定义](../behavior-candidates.yaml#/candidates/18/relationships/2) · [逐项许可](../reviews/stage-5-acceptance.yaml#/relationships/56) · [生成许可](../reviews/stage-5-acceptance.yaml#/stage6Generation/conditionalNotesOnlyRelationshipIds/38)

**LIMITED** · 仅生成带明示门槛的关系说明。
  不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。

- 生产方 `task.autobrev` · 关联方 `task.send-autobrev-opphor-smabarn`
- 条件关联说明。两端各自以实际入口与观察证据为准。
- 独立查看 [`task.autobrev`](continuation-01.md#taskautobrev)
- 独立查看 [`task.send-autobrev-opphor-smabarn`](continuation-04.md#tasksend-autobrev-opphor-smabarn)
- 守卫 · 源码选择集合中有当前案件，先前的源码步骤正常结束。
- 守卫 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- 同值或参数 · 小儿补贴当月终止查询选中的案件 ID → 对应 Autobrev DTO → 目标 Task.payload · Long
  - 值来源 · 按实际 DTO 写入和读取；不从父 worker 的 HTTP 响应传递。
  - 可用条件 · 源码选择集合中有当前案件，先前的源码步骤正常结束。
  - 可用条件 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- `sourceDefinitionNodes` `[{"id": "saveSmall", "ref": "endpoint-facts/continuations/task.autobrev.yaml#/flow/0/flow/5/body/0/flow/2/flow/2"}]`
- `producerSites` `[{"sourceNodeId": "saveSmall", "sourceEffects": [{"definitionRef": "task.autobrev", "effectId": "saveSmallRow", "iterations": [{"loopId": "smallCases", "index": "该保存或派发节点所在的真实零基迭代下标"}], "category": "localEffects", "executionIdentity": "以原 continuation 的真实执行关联和尝试身份定位。"}, {"definitionRef": "task.autobrev", "effectId": "saveSmallJob", "iterations": [{"loopId": "smallCases", "index": "该保存或派发节点所在的真实零基迭代下标"}], "category": "asyncEffects", "executionIdentity": "以原 continuation 的真实执行关联和尝试身份定位。", "scheduledExecutionIdentity": "只在确有同一 Task 或闭包执行证据时关联实际后台实例。"}], "sourceBindings": {"task": {"ref": "$steps.smallCreator_construct.result.task"}}, "iterations": ["smallCases"], "schedulePoint": "Actual save INSIDE temporary MDC body; finally restoration still executes afterwards; commit/worker activation UNKNOWN", "sourceActivation": "Processing after actual task commit/eligibility; external engine lifecycle UNKNOWN"}]`
- `activation` `需确认实际持久化记录可见、引擎选择且消费根收到所保存的同一 Task；消费者在独立根按原定义解码并运行。`
- `completion` `消费根自己的终点或异常；完成回调、引擎完成状态与外部投递分别按对应实际证据判定。`
- `ifOnlySavedOrLaunched` `保留原根已达效果及其最终已知处置；后台开始及完成为 UNKNOWN。`
- `unavailable` `不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。`
- [`select candidate cases`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/autovedtak/omregning/AutobrevTask.kt#L47-L59) · [`serialize and save target task`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/OpprettTaskService.kt#L99-L115) · [`SendAutobrevOpphørSmåbarnstilleggTask`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/SendAutobrevOpph%C3%B8rSm%C3%A5barnstilleggTask.kt#L23-L27)

## relation.wait-expiry-enqueue

EXPLICIT_TASK_SCHEDULE

[源定义](../behavior-candidates.yaml#/candidates/19/relationships/0) · [逐项许可](../reviews/stage-5-acceptance.yaml#/relationships/57) · [生成许可](../reviews/stage-5-acceptance.yaml#/stage6Generation/conditionalNotesOnlyRelationshipIds/39)

**LIMITED** · 仅生成带明示门槛的关系说明。
  不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。

- 生产方 `op.http.test-verktoy-controller.ta-behandlinger-etter-ventefrist-av-vent` · 关联方 `task.ta-behandlinger-etter-ventefrist-av-vent`
- 条件关联说明。两端各自以实际入口与观察证据为准。
- 独立查看 [`op.http.test-verktoy-controller.ta-behandlinger-etter-ventefrist-av-vent`](endpoint-03.md#ophttptest-verktoy-controllerta-behandlinger-etter-ventefrist-av-vent)
- 独立查看 [`task.ta-behandlinger-etter-ventefrist-av-vent`](continuation-04.md#taskta-behandlinger-etter-ventefrist-av-vent)
- 守卫 · 源码环境谓词 erPreprod() || erDev() 为真且构造及保存正常返回；框架实际注册和派发另证。
- 守卫 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- 同值或参数 · 源码固定空字符串 payload → worker Task（以 repository 读出的数据进行判断） · String
  - 值来源 · 固定空串；不传递 HTTP 的处理 ID。
  - 可用条件 · 源码环境谓词 erPreprod() || erDev() 为真且构造及保存正常返回；框架实际注册和派发另证。
  - 可用条件 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- `producerCall` `{"behaviorId": "behavior.test-verktoy-controller.ta-behandlinger-etter-ventefrist-av-vent", "callId": "invoke"}`
- `sourceDefinitionNodes` `[{"id": "saveTask", "ref": "endpoint-facts/definitions/op.http.test-verktoy-controller.ta-behandlinger-etter-ventefrist-av-vent.yaml#/flow/1/then/1"}]`
- `producerSites` `[{"sourceNodeId": "saveTask", "sourceEffects": [{"definitionRef": "op.http.test-verktoy-controller.ta-behandlinger-etter-ventefrist-av-vent", "effectId": "saveTaskRow", "iterations": [], "category": "localEffects", "callId": "invoke"}, {"definitionRef": "op.http.test-verktoy-controller.ta-behandlinger-etter-ventefrist-av-vent", "effectId": "saveTaskJob", "iterations": [], "category": "asyncEffects", "callId": "invoke", "scheduledExecutionIdentity": "只在确有同一 Task 或闭包执行证据时关联实际后台实例。"}], "sourceBindings": {"task": {"ref": "$steps.constructTask.result.task"}}, "iterations": [], "schedulePoint": "Task save accepted; not actual worker completion", "sourceActivation": "Processing library after actual persistence/commit/eligibility, runtime UNKNOWN"}]`
- `activation` `需确认实际持久化记录可见、引擎选择且消费根收到所保存的同一 Task；消费者在独立根按原定义解码并运行。`
- `completion` `消费根自己的终点或异常；完成回调、引擎完成状态与外部投递分别按对应实际证据判定。`
- `ifOnlySavedOrLaunched` `保留原根已达效果及其最终已知处置；后台开始及完成为 UNKNOWN。`
- `unavailable` `不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。`
- [`save empty-payload Task`](../../../../src/main/kotlin/no/nav/familie/ba/sak/internal/TestVerkt%C3%B8yController.kt#L113-L123) · [`read active waits and compare`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/TaBehandlingerEtterVentefristAvVentTask.kt#L20-L28)

## relation.decision-archive-to-ordinary-distribution

EXPLICIT_TASK_SCHEDULE

[源定义](../behavior-candidates.yaml#/candidates/20/relationships/0) · [逐项许可](../reviews/stage-5-acceptance.yaml#/relationships/59) · [生成许可](../reviews/stage-5-acceptance.yaml#/stage6Generation/conditionalNotesOnlyRelationshipIds/40)

**LIMITED** · 仅生成带明示门槛的关系说明。
  不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。

- 生产方 `task.journalfor-vedtaksbrev` · 关联方 `task.distribuer-dokument`
- 条件关联说明。两端各自以实际入口与观察证据为准。
- 独立查看 [`task.journalfor-vedtaksbrev`](continuation-03.md#taskjournalfor-vedtaksbrev)
- 独立查看 [`task.distribuer-dokument`](continuation-01.md#taskdistribuer-dokument)
- 守卫 · 归档阶段正常建立 Map，当前条目及必需值可用。
- 守卫 · 不是机构监护人且没有源码判定的手工收件人。
- 守卫 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- 同值或参数 · 当前 Map 的 journalpostId/recipient；当前 treatment.id、计算出的模板、可空地址、原 Task metadata → 目标 worker DistribuerDokumentDTO / metadata · String / Long / Brevmal / Boolean / ManuellAdresseInfo? / Properties
  - 值来源 · 按实际工厂序列化；erManueltSendt=false。
  - 可用条件 · 归档阶段正常建立 Map，当前条目及必需值可用。
  - 可用条件 · 不是机构监护人且没有源码判定的手工收件人。
  - 可用条件 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- `producerSites` `[{"sourceNodeId": "journalNormalTask", "sourceEffects": [{"definitionRef": "task.journalfor-vedtaksbrev", "effectId": "journalNormalTask_journalNormalTaskWrite", "iterations": [{"loopId": "journalScheduleLoop", "index": "该保存或派发节点所在的真实零基迭代下标"}], "category": "asyncEffects", "executionIdentity": "以原 continuation 的真实执行关联和尝试身份定位。", "scheduledExecutionIdentity": "只在确有同一 Task 或闭包执行证据时关联实际后台实例。"}], "sourceBindings": {"task": {"transform": "SavedOrdinaryDistributionTask", "args": [{"ref": "$continuation.inputs.task"}]}}, "iterations": ["journalScheduleLoop"], "schedulePoint": "共享根的原 Task 构造和保存位置。"}]`
- `activation` `需确认实际持久化记录可见、引擎选择且消费根收到所保存的同一 Task；消费者在独立根按原定义解码并运行。`
- `completion` `消费根自己的终点或异常；完成回调、引擎完成状态与外部投递分别按对应实际证据判定。`
- `ifOnlySavedOrLaunched` `保留原根已达效果及其最终已知处置；后台开始及完成为 UNKNOWN。`
- `unavailable` `不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。`
- [`archive and separate per-recipient tasks`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/Journalf%C3%B8rVedtaksbrev.kt#L73-L127) · [`DTO field producer`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/Journalf%C3%B8rVedtaksbrev.kt#L211-L223) · [`doTask`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/DistribuerDokumentTask.kt#L26-L55)

## relation.decision-archive-to-special-distribution

EXPLICIT_TASK_SCHEDULE

[源定义](../behavior-candidates.yaml#/candidates/20/relationships/1) · [逐项许可](../reviews/stage-5-acceptance.yaml#/relationships/60) · [生成许可](../reviews/stage-5-acceptance.yaml#/stage6Generation/conditionalNotesOnlyRelationshipIds/41)

**LIMITED** · 仅生成带明示门槛的关系说明。
  不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。

- 生产方 `task.journalfor-vedtaksbrev` · 关联方 `task.distribuer-vedtaksbrev-til-institusjon-verge-eller-manuell-brev-mottaker`
- 条件关联说明。两端各自以实际入口与观察证据为准。
- 独立查看 [`task.journalfor-vedtaksbrev`](continuation-03.md#taskjournalfor-vedtaksbrev)
- 独立查看 [`task.distribuer-vedtaksbrev-til-institusjon-verge-eller-manuell-brev-mottaker`](continuation-02.md#taskdistribuer-vedtaksbrev-til-institusjon-verge-eller-manuell-brev-mottaker)
- 守卫 · 归档阶段正常建立 Map，当前条目及必需值可用。
- 守卫 · 是机构监护人或源码判定有手工收件人。
- 守卫 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- 同值或参数 · 当前 Map 的 journalpostId/recipient；当前 treatment.id、计算出的模板、可空地址、原 Task metadata → 目标 worker DistribuerDokumentDTO / metadata · String / Long / Brevmal / Boolean / ManuellAdresseInfo? / Properties
  - 值来源 · 按实际工厂序列化；erManueltSendt=false。
  - 可用条件 · 归档阶段正常建立 Map，当前条目及必需值可用。
  - 可用条件 · 是机构监护人或源码判定有手工收件人。
  - 可用条件 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- `producerSites` `[{"sourceNodeId": "journalSpecialTask", "sourceEffects": [{"definitionRef": "task.journalfor-vedtaksbrev", "effectId": "journalSpecialTask_journalSpecialTaskWrite", "iterations": [{"loopId": "journalScheduleLoop", "index": "该保存或派发节点所在的真实零基迭代下标"}], "category": "asyncEffects", "executionIdentity": "以原 continuation 的真实执行关联和尝试身份定位。", "scheduledExecutionIdentity": "只在确有同一 Task 或闭包执行证据时关联实际后台实例。"}], "sourceBindings": {"task": {"transform": "SavedSpecialDistributionTask", "args": [{"ref": "$continuation.inputs.task"}]}}, "iterations": ["journalScheduleLoop"], "schedulePoint": "共享根的原 Task 构造和保存位置。"}]`
- `activation` `需确认实际持久化记录可见、引擎选择且消费根收到所保存的同一 Task；消费者在独立根按原定义解码并运行。`
- `completion` `消费根自己的终点或异常；完成回调、引擎完成状态与外部投递分别按对应实际证据判定。`
- `ifOnlySavedOrLaunched` `保留原根已达效果及其最终已知处置；后台开始及完成为 UNKNOWN。`
- `unavailable` `不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。`
- [`archive and separate per-recipient tasks`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/Journalf%C3%B8rVedtaksbrev.kt#L73-L127) · [`DTO field producer`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/Journalf%C3%B8rVedtaksbrev.kt#L211-L223) · [`DistribuerVedtaksbrevTilInstitusjonVergeEllerManuellBrevMottakerTask`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/DistribuerVedtaksbrevTilInstitusjonVergeEllerManuellBrevMottakerTask.kt#L23-L29)

## relation.automatic-distribution-to-finalization

EXPLICIT_TASK_SCHEDULE

[源定义](../behavior-candidates.yaml#/candidates/20/relationships/2) · [逐项许可](../reviews/stage-5-acceptance.yaml#/relationships/61) · [生成许可](../reviews/stage-5-acceptance.yaml#/stage6Generation/conditionalNotesOnlyRelationshipIds/42)

**LIMITED** · 仅生成带明示门槛的关系说明。
  不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。

- 生产方 `task.distribuer-dokument` · 关联方 `task.ferdigstill-behandling`
- 条件关联说明。两端各自以实际入口与观察证据为准。
- 独立查看 [`task.distribuer-dokument`](continuation-01.md#taskdistribuer-dokument)
- 独立查看 [`task.ferdigstill-behandling`](continuation-02.md#taskferdigstill-behandling)
- 守卫 · 进入带 treatmentId 的自动决定信分支并走到决定信步骤的实际保存位置。
- 守卫 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- 同值或参数 · data.behandlingId!! 与实际处理案件的受益人活跃标识 → FerdigstillBehandlingTask factory 与目标 payload · Long / String
  - 值来源 · 使用目标 factory；不从分发返回体抽取 ID。
  - 可用条件 · 进入带 treatmentId 的自动决定信分支并走到决定信步骤的实际保存位置。
  - 可用条件 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- `sourceDefinitionNodes` `[{"id": "distAutoFinishSave", "ref": "endpoint-facts/continuations/task.distribuer-dokument.yaml#/flow/0/flow/1/cases/2/flow/1/flow/0/body/1/flow/11/flow/4"}]`
- `producerSites` `[{"sourceNodeId": "distAutoFinishSave", "sourceEffects": [{"definitionRef": "task.distribuer-dokument", "effectId": "distAutoFinishSaveAttempt", "iterations": [], "category": "localEffects", "executionIdentity": "以原 continuation 的真实执行关联和尝试身份定位。"}, {"definitionRef": "task.distribuer-dokument", "effectId": "distAutoFinishSaveActivation", "iterations": [], "category": "asyncEffects", "executionIdentity": "以原 continuation 的真实执行关联和尝试身份定位。", "scheduledExecutionIdentity": "只在确有同一 Task 或闭包执行证据时关联实际后台实例。"}], "sourceBindings": {"task": {"ref": "$steps.distAutoFinishTask.result.value"}}, "iterations": [], "schedulePoint": "Source task save reached after construction; normal call return if no failure", "sourceActivation": "Actual storage, transaction outcome and engine dispatch; runtime UNKNOWN"}]`
- `activation` `需确认实际持久化记录可见、引擎选择且消费根收到所保存的同一 Task；消费者在独立根按原定义解码并运行。`
- `completion` `消费根自己的终点或异常；完成回调、引擎完成状态与外部投递分别按对应实际证据判定。`
- `ifOnlySavedOrLaunched` `保留原根已达效果及其最终已知处置；后台开始及完成为 UNKNOWN。`
- `unavailable` `不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。`
- [`worker routing`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/DistribuerDokumentTask.kt#L26-L51) · [`distribution then finalization task`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/DistribuerVedtaksbrev.kt#L19-L36) · [`consume saved task`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/FerdigstillBehandlingTask.kt#L24-L48)

## relation.distribution-address-fallback

EXPLICIT_TASK_SCHEDULE

[源定义](../behavior-candidates.yaml#/candidates/20/relationships/3) · [逐项许可](../reviews/stage-5-acceptance.yaml#/relationships/62) · [生成许可](../reviews/stage-5-acceptance.yaml#/stage6Generation/conditionalNotesOnlyRelationshipIds/43)

**LIMITED** · 仅生成带明示门槛的关系说明。
  不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。

- 生产方 `task.distribuer-dokument` · 关联方 `task.distribuer-dokument-pa-journalpost-id`
- 条件关联说明。两端各自以实际入口与观察证据为准。
- 独立查看 [`task.distribuer-dokument`](continuation-01.md#taskdistribuer-dokument)
- 独立查看 [`task.distribuer-dokument-pa-journalpost-id`](continuation-02.md#taskdistribuer-dokument-pa-journalpost-id)
- 守卫 · 带处理的分发路径捕获 RessursException，匹配收件人死亡且无遗产地址，且 behandlingId 非空；非数字且地址未知只记录日志。
- 守卫 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- 同值或参数 · 当前分发的 DistribuerDokumentDTO → 按 journalpostId 分发 worker 的 Task.payload · DistribuerDokumentDTO
  - 值来源 · 使用 DTO.copy(behandlingId = null) 再由 fallback factory 编码；旧 payload 的转换只由目标 worker 定义。
  - 可用条件 · 带处理的分发路径捕获 RessursException，匹配收件人死亡且无遗产地址，且 behandlingId 非空；非数字且地址未知只记录日志。
  - 可用条件 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- `sourceDefinitionNodes` `[{"id": "distManualParentFallbackSave", "ref": "endpoint-facts/continuations/task.distribuer-dokument.yaml#/flow/0/flow/1/cases/1/flow/0/onFailure/0/flow/1"}, {"id": "distAutoFallbackSave", "ref": "endpoint-facts/continuations/task.distribuer-dokument.yaml#/flow/0/flow/1/cases/2/flow/1/flow/0/body/1/flow/11/flow/0/onFailure/0/flow/1"}]`
- `producerSites` `[{"sourceNodeId": "distManualParentFallbackSave", "sourceEffects": [{"definitionRef": "task.distribuer-dokument", "effectId": "distManualParentFallbackSaveAttempt", "iterations": [], "category": "localEffects", "executionIdentity": "以原 continuation 的真实执行关联和尝试身份定位。"}, {"definitionRef": "task.distribuer-dokument", "effectId": "distManualParentFallbackSaveActivation", "iterations": [], "category": "asyncEffects", "executionIdentity": "以原 continuation 的真实执行关联和尝试身份定位。", "scheduledExecutionIdentity": "只在确有同一 Task 或闭包执行证据时关联实际后台实例。"}], "sourceBindings": {"task": {"ref": "$steps.distManualParentFallbackTask.result.value"}}, "iterations": [], "schedulePoint": "Source task save reached after construction; normal call return if no failure", "sourceActivation": "Actual storage, transaction outcome and engine dispatch; runtime UNKNOWN"}, {"sourceNodeId": "distAutoFallbackSave", "sourceEffects": [{"definitionRef": "task.distribuer-dokument", "effectId": "distAutoFallbackSaveAttempt", "iterations": [], "category": "localEffects", "executionIdentity": "以原 continuation 的真实执行关联和尝试身份定位。"}, {"definitionRef": "task.distribuer-dokument", "effectId": "distAutoFallbackSaveActivation", "iterations": [], "category": "asyncEffects", "executionIdentity": "以原 continuation 的真实执行关联和尝试身份定位。", "scheduledExecutionIdentity": "只在确有同一 Task 或闭包执行证据时关联实际后台实例。"}], "sourceBindings": {"task": {"ref": "$steps.distAutoFallbackTask.result.value"}}, "iterations": [], "schedulePoint": "Source task save reached after construction; normal call return if no failure", "sourceActivation": "Actual storage, transaction outcome and engine dispatch; runtime UNKNOWN"}]`
- `activation` `需确认实际持久化记录可见、引擎选择且消费根收到所保存的同一 Task；消费者在独立根按原定义解码并运行。`
- `completion` `消费根自己的终点或异常；完成回调、引擎完成状态与外部投递分别按对应实际证据判定。`
- `ifOnlySavedOrLaunched` `保留原根已达效果及其最终已知处置；后台开始及完成为 UNKNOWN。`
- `unavailable` `不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。`
- [`conditional fallback and save`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/brev/DokumentDistribueringService.kt#L51-L88) · [`decode and fallback worker`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/DistribuerDokumentP%C3%A5JournalpostIdTask.kt#L50-L109)

# 阻塞关系

## relation.case-id-to-treatment

INDEPENDENT_REQUEST_DATA_DEPENDENCY

[源定义](../behavior-candidates.yaml#/candidates/0/relationships/0) · [逐项许可](../reviews/stage-5-acceptance.yaml#/relationships/0) · [生成许可](../reviews/stage-5-acceptance.yaml#/stage6Generation/blockedRelationshipIds/0)

**BLOCKED** · 显示解除阻塞所需证据。
  源码支持类型与同值依赖；实际客户端串联、Ressurs JSON 路径和跨请求可见性未证。

- 生产方 `op.http.fagsak-controller.hent-eller-opprett-fagsak` · 关联方 `op.http.behandling-controller.opprett-behandling`
- 守卫 · 案件投影正常完成且真实成功响应可解码。
- 守卫 · 客户端或操作人员确认选择的案件与本次申请匹配，提交 NyBehandling 所有必需值；消费端仍可拒绝。
- 同值或参数 · 成功投影的 RestMinimalFagsak.id → NyBehandling.fagsakId · Long → Long
  - 值来源 · 同一 Long 值；HTTP 提取未获证，禁止猜测 /data/id；申请人标识与其它必填值由本次请求提供。
  - 可用条件 · 案件投影正常完成且真实成功响应可解码。
  - 可用条件 · 客户端或操作人员确认选择的案件与本次申请匹配，提交 NyBehandling 所有必需值；消费端仍可拒绝。
- `producerCall` `{"behaviorId": "behavior.fagsak-controller.hent-eller-opprett-fagsak", "callId": "invoke"}`
- `unavailable` `不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。`
- [`lookup/create source endpoint`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/fagsak/FagsakController.kt#L46-L60) · [`case id forwarded into response projection`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/fagsak/FagsakService.kt#L83-L90) · [`RestMinimalFagsak.id`](../../../../src/main/kotlin/no/nav/familie/ba/sak/ekstern/restDomene/RestFagsak.kt#L84-L89) · [`NyBehandling request`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/BehandlingController.kt#L140-L177) · [`actual repository lookup by supplied case ID`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/BehandlingService.kt#L65-L76)

## relation.complaint-eligibility-to-create

INDEPENDENT_REQUEST_DATA_DEPENDENCY

[源定义](../behavior-candidates.yaml#/candidates/7/relationships/0) · [逐项许可](../reviews/stage-5-acceptance.yaml#/relationships/19) · [生成许可](../reviews/stage-5-acceptance.yaml#/stage6Generation/blockedRelationshipIds/1)

**BLOCKED** · 显示解除阻塞所需证据。
  两端分别复核；实际客户端调用顺序和资格 JSON 路径未证明。

- 生产方 `op.http.ekstern-klage-controller.kan-opprette-revurdering-klage` · 关联方 `op.http.ekstern-klage-controller.opprett-revurdering-klage`
- 守卫 · 客户端选择先检查并获取成功且为 true 的资格 DTO；之后仍独立提交同一案件。
- 同值或参数 · 客户端既有 fagsakId 和可选资格 DTO 的布尔判断 → POST fagsakId；布尔值只作客户端候选决策 · Long / Boolean
  - 值来源 · 复用同一案件 ID；不向 POST 注入 eligibility DTO。
  - 可用条件 · 客户端选择先检查并获取成功且为 true 的资格 DTO；之后仍独立提交同一案件。
- `producerCall` `{"behaviorId": "behavior.ekstern-klage-controller.kan-opprette-revurdering-klage", "callId": "invoke"}`
- `unavailable` `不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。`
- [`two handlers`](../../../../src/main/kotlin/no/nav/familie/ba/sak/ekstern/EksternKlageController.kt#L33-L66) · [`creation independently derives eligibility`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/klage/KlageService.kt#L85-L106)

## relation.submit-to-manual-decision

INDEPENDENT_REQUEST_DATA_DEPENDENCY

[源定义](../behavior-candidates.yaml#/candidates/8/relationships/0) · [逐项许可](../reviews/stage-5-acceptance.yaml#/relationships/20) · [生成许可](../reviews/stage-5-acceptance.yaml#/stage6Generation/blockedRelationshipIds/2)

**BLOCKED** · 显示解除阻塞所需证据。
  源码支持人工复核领域前提；真实的两个请求串联及状态可见性未证。

- 生产方 `op.http.behandling-steg-controller.send-til-beslutter` · 关联方 `op.http.behandling-steg-controller.iverksett-vedtak`
- 守卫 · 提交走人工复核分支；消费时同一处理的当前步骤、有效复核数据和操作者权限满足决定条件。
- 同值或参数 · 操作人员已有 behandlingId；已可读的同一处理复核状态 → 决定请求路径 ID；决定人另提供 RestBeslutningPåVedtak · Long / RestBeslutningPåVedtak
  - 值来源 · 相同处理 ID；决定 DTO 独立提供，响应 JSON 字段不作数据来源。
  - 可用条件 · 提交走人工复核分支；消费时同一处理的当前步骤、有效复核数据和操作者权限满足决定条件。
- `producerCall` `{"behaviorId": "behavior.behandling-steg-controller.send-til-beslutter", "callId": "invoke"}`
- `unavailable` `不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。`
- [`separate proposal and decision requests`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/BehandlingStegController.kt#L132-L162) · [`manual versus automatic route`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/SendTilBeslutter.kt#L67-L90) · [`actual decision and dual control`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/BeslutteVedtak.kt#L70-L97)

## relation.decision-to-payment-task

EXPLICIT_TASK_SCHEDULE

[源定义](../behavior-candidates.yaml#/candidates/8/relationships/1) · [逐项许可](../reviews/stage-5-acceptance.yaml#/relationships/21) · [生成许可](../reviews/stage-5-acceptance.yaml#/stage6Generation/blockedRelationshipIds/3)

**BLOCKED** · 显示解除阻塞所需证据。
  源码及已审 flow 有保存操作；本 Endpoint 的 continuations 为空，缺少可用的版本化调度引用/绑定。

- 生产方 `op.http.behandling-steg-controller.iverksett-vedtak` · 关联方 `task.iverksett-mot-oppdrag`
- 守卫 · 批准且实际选择 IVERKSETT_MOT_OPPDRAG。
- 守卫 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- 同值或参数 · 实际处理、决定、当前操作者及 factory 取得的 actor 标识；IverksettingTaskDTO → worker Task.payload；metadata 按生产工厂保留 · Long / String / Task
  - 值来源 · 按两端引用的 factory/worker 声明编码与解码；不绑定任何 HTTP 输出。
  - 可用条件 · 批准且实际选择 IVERKSETT_MOT_OPPDRAG。
  - 可用条件 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- `producerCall` `{"behaviorId": "behavior.behandling-steg-controller.iverksett-vedtak", "callId": "invoke"}`
- `unavailable` `不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。`
- [`decision route`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/BehandlingStegController.kt#L148-L162) · [`choose source branch`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/BeslutteVedtak.kt#L77-L120) · [`construct and save actual Task`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/BeslutteVedtak.kt#L192-L195) · [`IverksettMotOppdragTask`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/IverksettMotOppdragTask.kt#L30-L36)

## relation.decision-to-archive-task

EXPLICIT_TASK_SCHEDULE

[源定义](../behavior-candidates.yaml#/candidates/8/relationships/2) · [逐项许可](../reviews/stage-5-acceptance.yaml#/relationships/22) · [生成许可](../reviews/stage-5-acceptance.yaml#/stage6Generation/blockedRelationshipIds/4)

**BLOCKED** · 显示解除阻塞所需证据。
  源码及已审 flow 有保存操作；本 Endpoint 的 continuations 为空，缺少可用的版本化调度引用/绑定。

- 生产方 `op.http.behandling-steg-controller.iverksett-vedtak` · 关联方 `task.journalfor-vedtaksbrev`
- 守卫 · 批准且选 JOURNALFØR_VEDTAKSBREV，处理允许发决定信。
- 守卫 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- 同值或参数 · 实际 vedtak.id、behandling.id 和受益人活跃标识 → worker Task.payload；metadata 按生产工厂保留 · Long / String / Task
  - 值来源 · 按两端引用的 factory/worker 声明编码与解码；不绑定任何 HTTP 输出。
  - 可用条件 · 批准且选 JOURNALFØR_VEDTAKSBREV，处理允许发决定信。
  - 可用条件 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- `producerCall` `{"behaviorId": "behavior.behandling-steg-controller.iverksett-vedtak", "callId": "invoke"}`
- `unavailable` `不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。`
- [`decision route`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/BehandlingStegController.kt#L148-L162) · [`choose source branch`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/BeslutteVedtak.kt#L77-L120) · [`construct and save actual Task`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/BeslutteVedtak.kt#L197-L204) · [`JournalførVedtaksbrevTask`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/Journalf%C3%B8rVedtaksbrevTask.kt#L1-L48)

## relation.decision-to-finalization-task

EXPLICIT_TASK_SCHEDULE

[源定义](../behavior-candidates.yaml#/candidates/8/relationships/3) · [逐项许可](../reviews/stage-5-acceptance.yaml#/relationships/23) · [生成许可](../reviews/stage-5-acceptance.yaml#/stage6Generation/blockedRelationshipIds/5)

**BLOCKED** · 显示解除阻塞所需证据。
  源码及已审 flow 有保存操作；本 Endpoint 的 continuations 为空，缺少可用的版本化调度引用/绑定。

- 生产方 `op.http.behandling-steg-controller.iverksett-vedtak` · 关联方 `task.ferdigstill-behandling`
- 守卫 · 批准且选 FERDIGSTILLE_BEHANDLING，仅源码允许的技术变更或迁移日期更改。
- 守卫 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- 同值或参数 · 实际 behandling.id 和受益人活跃标识 → worker Task.payload；metadata 按生产工厂保留 · Long / String / Task
  - 值来源 · 按两端引用的 factory/worker 声明编码与解码；不绑定任何 HTTP 输出。
  - 可用条件 · 批准且选 FERDIGSTILLE_BEHANDLING，仅源码允许的技术变更或迁移日期更改。
  - 可用条件 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- `producerCall` `{"behaviorId": "behavior.behandling-steg-controller.iverksett-vedtak", "callId": "invoke"}`
- `unavailable` `不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。`
- [`decision route`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/BehandlingStegController.kt#L148-L162) · [`choose source branch`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/BeslutteVedtak.kt#L77-L120) · [`construct and save actual Task`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/BeslutteVedtak.kt#L165-L170) · [`FerdigstillBehandlingTask`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/FerdigstillBehandlingTask.kt#L24-L31)

## relation.decision-to-finish-review-task

EXPLICIT_TASK_SCHEDULE

[源定义](../behavior-candidates.yaml#/candidates/8/relationships/4) · [逐项许可](../reviews/stage-5-acceptance.yaml#/relationships/24) · [生成许可](../reviews/stage-5-acceptance.yaml#/stage6Generation/blockedRelationshipIds/6)

**BLOCKED** · 显示解除阻塞所需证据。
  源码及已审 flow 有保存操作；本 Endpoint 的 continuations 为空，缺少可用的版本化调度引用/绑定。

- 生产方 `op.http.behandling-steg-controller.iverksett-vedtak` · 关联方 `task.ferdigstill-oppgaver`
- 守卫 · 源码条件 !erManuellMigrering || !behandlingErAutomatiskBesluttet。
- 守卫 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- 同值或参数 · 实际 behandling.id 与 GodkjenneVedtak → worker Task.payload；metadata 按生产工厂保留 · Long / Oppgavetype / Task
  - 值来源 · 按两端引用的 factory/worker 声明编码与解码；不绑定任何 HTTP 输出。
  - 可用条件 · 源码条件 !erManuellMigrering || !behandlingErAutomatiskBesluttet。
  - 可用条件 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- `producerCall` `{"behaviorId": "behavior.behandling-steg-controller.iverksett-vedtak", "callId": "invoke"}`
- `unavailable` `不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。`
- [`decision route`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/BehandlingStegController.kt#L148-L162) · [`choose source branch`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/BeslutteVedtak.kt#L77-L120) · [`construct and save actual Task`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/BeslutteVedtak.kt#L173-L189) · [`FerdigstillOppgaver`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/FerdigstillOppgaver.kt#L22-L28)

## relation.send-treatment-letter-optional-preview

DOMAIN_ASSOCIATION

[源定义](../behavior-candidates.yaml#/candidates/10/relationships/1) · [逐项许可](../reviews/stage-5-acceptance.yaml#/relationships/37) · [生成许可](../reviews/stage-5-acceptance.yaml#/stage6Generation/blockedRelationshipIds/7)

**BLOCKED** · 显示解除阻塞所需证据。
  仅确认同一业务目标；无证据要求预览先于发送或字节一致。

- 生产方 `op.http.dokument-controller.hent-forhandsvisning` · 关联方 `op.http.dokument-controller.send-brev`
- 守卫 · 操作人员确有预览需求并另行提交发送，两个请求各自满足条件。
- 同值或参数 · 调用者自己的 ManueltBrevRequest 和目标 ID → 各自请求参数；发送在自己的服务中重新生成信件 · ManueltBrevRequest / Long
  - 值来源 · 没有从 preview 的 ByteArray 生成 send 参数的转换。
  - 可用条件 · 操作人员确有预览需求并另行提交发送，两个请求各自满足条件。
- `producerCall` `{"behaviorId": "behavior.dokument-controller.hent-forhandsvisning", "callId": "invoke"}`
- `unavailable` `不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。`
- [`treatment preview/send separate`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/brev/DokumentController.kt#L79-L134)

## relation.send-case-letter-optional-preview

DOMAIN_ASSOCIATION

[源定义](../behavior-candidates.yaml#/candidates/11/relationships/1) · [逐项许可](../reviews/stage-5-acceptance.yaml#/relationships/40) · [生成许可](../reviews/stage-5-acceptance.yaml#/stage6Generation/blockedRelationshipIds/8)

**BLOCKED** · 显示解除阻塞所需证据。
  仅确认同一业务目标；无证据要求预览先于发送或字节一致。

- 生产方 `op.http.dokument-controller.hent-forhandsvisning-pa-fagsak` · 关联方 `op.http.dokument-controller.send-brev-pa-fagsak`
- 守卫 · 操作人员确有预览需求并另行提交发送，两个请求各自满足条件。
- 同值或参数 · 调用者自己的 ManueltBrevRequest 和目标 ID → 各自请求参数；发送在自己的服务中重新生成信件 · ManueltBrevRequest / Long
  - 值来源 · 没有从 preview 的 ByteArray 生成 send 参数的转换。
  - 可用条件 · 操作人员确有预览需求并另行提交发送，两个请求各自满足条件。
- `producerCall` `{"behaviorId": "behavior.dokument-controller.hent-forhandsvisning-pa-fagsak", "callId": "invoke"}`
- `unavailable` `不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。`
- [`case preview path id only logged; send consumes id`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/brev/DokumentController.kt#L137-L172)

## relation.decision-pdf-write-read

INDEPENDENT_REQUEST_DATA_DEPENDENCY

[源定义](../behavior-candidates.yaml#/candidates/12/relationships/0) · [逐项许可](../reviews/stage-5-acceptance.yaml#/relationships/41) · [生成许可](../reviews/stage-5-acceptance.yaml#/stage6Generation/blockedRelationshipIds/9)

**BLOCKED** · 显示解除阻塞所需证据。
  存在写后读的数据关系；实际调用顺序、存储提交和生成内容的读回身份未证。

- 生产方 `op.http.dokument-controller.generer-vedtaksbrev` · 关联方 `op.http.dokument-controller.hent-vedtaksbrev`
- 守卫 · 调用者独立选择读回同一决定；读取时同一记录可见且存在 PDF。
- 同值或参数 · 已有 vedtakId 和决定记录上的 stønadBrevPdF → GET vedtakId；内部取已保存 PDF · Long / ByteArray
  - 值来源 · 相同 ID；存储字段复用；不把 POST 响应的字节传入 GET。
  - 可用条件 · 调用者独立选择读回同一决定；读取时同一记录可见且存在 PDF。
- `producerCall` `{"behaviorId": "behavior.dokument-controller.generer-vedtaksbrev", "callId": "invoke"}`
- `unavailable` `不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。`
- [`independent handlers use same decision id`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/brev/DokumentController.kt#L46-L77) · [`read existing PDF only`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/brev/DokumentService.kt#L63-L70)

## relation.rate-precheck-to-sync

INDEPENDENT_REQUEST_DATA_DEPENDENCY

[源定义](../behavior-candidates.yaml#/candidates/15/relationships/4) · [逐项许可](../reviews/stage-5-acceptance.yaml#/relationships/49) · [生成许可](../reviews/stage-5-acceptance.yaml#/stage6Generation/blockedRelationshipIds/10)

**BLOCKED** · 显示解除阻塞所需证据。
  资格查询只表明当时条件，客户端顺序与 Ressurs wire 未证。

- 生产方 `op.http.satsendring-controller.kan-kjore-satsendring-pa-fagsak` · 关联方 `op.http.satsendring-controller.utfor-satsendring-synkront-pa-fagsak`
- 守卫 · 调用者有意先查询同一案件；实际成功布尔值为 true；同步入口执行时仍满足权限和旧费率条件。
- 同值或参数 · 调用者持有的 fagsakId 与可选查询布尔值 → 同步 PATH fagsakId；布尔值只供操作者判断 · Long / Boolean
  - 值来源 · 复用 Long；不将 Boolean 绑定进写请求。
  - 可用条件 · 调用者有意先查询同一案件；实际成功布尔值为 true；同步入口执行时仍满足权限和旧费率条件。
- `producerCall` `{"behaviorId": "behavior.satsendring-controller.kan-kjore-satsendring-pa-fagsak", "callId": "invoke"}`
- `unavailable` `不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。`
- [`separate entrypoints`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/autovedtak/satsendring/SatsendringController.kt#L51-L67) · [`independent reevaluation`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/autovedtak/satsendring/StartSatsendring.kt#L137-L159)

## relation.autobrev-age-enqueue

EXPLICIT_TASK_SCHEDULE

[源定义](../behavior-candidates.yaml#/candidates/18/relationships/1) · [逐项许可](../reviews/stage-5-acceptance.yaml#/relationships/55) · [生成许可](../reviews/stage-5-acceptance.yaml#/stage6Generation/blockedRelationshipIds/11)

**BLOCKED** · 显示解除阻塞所需证据。
  消费端 review.extraction=IN_PROGRESS，未过契约第 7 节。

- 生产方 `task.autobrev` · 关联方 `task.send-autobrev-6-18`
- 守卫 · 源码选择集合中有当前案件，先前的源码步骤正常结束。
- 守卫 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- 同值或参数 · 选中案件 ID、年龄 6 或 18、工厂读取的当前年月 → 对应 Autobrev DTO → 目标 Task.payload · Long / Int / YearMonth
  - 值来源 · 按实际 DTO 写入和读取；不从父 worker 的 HTTP 响应传递。
  - 可用条件 · 源码选择集合中有当前案件，先前的源码步骤正常结束。
  - 可用条件 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- `unavailable` `不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。`
- [`select candidate cases`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/autovedtak/omregning/AutobrevTask.kt#L34-L45) · [`serialize and save target task`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/OpprettTaskService.kt#L79-L97) · [`SendAutobrev6og18ÅrTask`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/SendAutobrev6og18%C3%85rTask.kt#L25-L34)

## relation.tax-people-to-periods

INDEPENDENT_REQUEST_DATA_DEPENDENCY

[源定义](../behavior-candidates.yaml#/candidates/21/relationships/0) · [逐项许可](../reviews/stage-5-acceptance.yaml#/relationships/63) · [生成许可](../reviews/stage-5-acceptance.yaml#/stage6Generation/blockedRelationshipIds/12)

**BLOCKED** · 显示解除阻塞所需证据。
  缺少税务客户端编排、外部 DTO wire 与同一数据模式的证据。

- 生产方 `op.http.skatteetaten-controller.finn-personer-med-utvidet-barnetrygd` · 关联方 `op.http.skatteetaten-controller.hent-perioder-med-utvidet-barnetrygd`
- 守卫 · 税务客户端有意选择人员；先成功解码本次同年度返回的具体标识，并满足期间查询自己的契约。
- 同值或参数 · 成功返回中选中人员的 ident，及请求年度 → SkatteetatenPerioderRequest.identer / aar · List&lt;String&gt; / String
  - 值来源 · 源码仅支持按选择提取 ident 字符串；真实 JSON 路径与选择规则未知。
  - 可用条件 · 税务客户端有意选择人员；先成功解码本次同年度返回的具体标识，并满足期间查询自己的契约。
- `producerCall` `{"behaviorId": "behavior.skatteetaten-controller.finn-personer-med-utvidet-barnetrygd", "callId": "invoke"}`
- `unavailable` `不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。`
- [`person list for year`](../../../../src/main/kotlin/no/nav/familie/ba/sak/ekstern/skatteetaten/SkatteetatenController.kt#L35-L54) · [`period request independently reads ids and year`](../../../../src/main/kotlin/no/nav/familie/ba/sak/ekstern/skatteetaten/SkatteetatenController.kt#L70-L89)

## relation.case-status-preview-to-update

DOMAIN_ASSOCIATION

[源定义](../behavior-candidates.yaml#/candidates/22/relationships/0) · [逐项许可](../reviews/stage-5-acceptance.yaml#/relationships/64) · [生成许可](../reviews/stage-5-acceptance.yaml#/stage6Generation/blockedRelationshipIds/13)

**BLOCKED** · 显示解除阻塞所需证据。
  仅证明共享选择逻辑；更新入口不接收列表，不能承诺它更新上次观察到的完全相同集合。

- 生产方 `op.http.forvalter-controller.finn-fagsaker-som-skal-avsluttes` · 关联方 `op.http.forvalter-controller.oppdater-lopende-status-pa-fagsaker`
- 守卫 · 操作人员可独立请求查询和更新；两次查询的当前状态均满足源码条件。
- 同值或参数 · 查询结果的 List&lt;Long&gt; → 无 HTTP 绑定；更新服务重新运行 repository 查询 · List&lt;Long&gt;
  - 值来源 · 没有按 GET 返回 ID 对 POST 传值的转换。
  - 可用条件 · 操作人员可独立请求查询和更新；两次查询的当前状态均满足源码条件。
- `producerCall` `{"behaviorId": "behavior.forvalter-controller.finn-fagsaker-som-skal-avsluttes", "callId": "invoke"}`
- `unavailable` `不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。`
- [`query and update independent`](../../../../src/main/kotlin/no/nav/familie/ba/sak/internal/ForvalterController.kt#L212-L220) · [`update performs own selection`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/fagsak/FagsakService.kt#L73-L81)

## relation.wait-statistics-to-independent-poll

INDEPENDENT_OUTBOX_POLL

[源定义](../behavior-candidates.yaml#/candidates/23/relationships/0) · [逐项许可](../reviews/stage-5-acceptance.yaml#/relationships/65) · [生成许可](../reviews/stage-5-acceptance.yaml#/stage6Generation/blockedRelationshipIds/14)

**BLOCKED** · 显示解除阻塞所需证据。
  源码证明发布和独立查询；缺少将本次请求绑定至具体可见 outbox 行的运行证据。

- 生产方 `op.http.sett-pa-vent-controller.sett-behandling-pa-vent` · 关联方 `continuation.saksstatistikk.send-pending`
- 守卫 · 等待服务达到发布事件；listener 实际获得事件、写入相应记录，记录对独立 poll 可见且 sent timestamp 为空。
- 守卫 · leader gate 为真，查询返回该具体记录。
- 同值或参数 · 事件 behandlingId 与 listener 产生的具体 outbox row → poll 从 repository 读取的独立行；调度输入为 invocation · Long / SaksstatistikkMellomlagring
  - 值来源 · 持久化间接关联；不向 poll 传 HTTP 路径参数或请求上下文。
  - 可用条件 · 等待服务达到发布事件；listener 实际获得事件、写入相应记录，记录对独立 poll 可见且 sent timestamp 为空。
  - 可用条件 · leader gate 为真，查询返回该具体记录。
- `producerCall` `{"behaviorId": "behavior.manage-treatment-wait", "callId": "place"}`
- `unavailable` `不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。`
- [`publishes before wait-row save`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/settp%C3%A5vent/SettP%C3%A5VentService.kt#L36-L38) · [`publish typed event`](../../../../src/main/kotlin/no/nav/familie/ba/sak/statistikk/saksstatistikk/SaksstatistikkEventPublisher.kt#L14-L18) · [`map/save if invoked`](../../../../src/main/kotlin/no/nav/familie/ba/sak/statistikk/saksstatistikk/SaksstatistikkEventListener.kt#L19-L46) · [`independent polling`](../../../../src/main/kotlin/no/nav/familie/ba/sak/statistikk/saksstatistikk/SaksstatistikkScheduler.kt#L19-L43) · [`pending query`](../../../../src/main/kotlin/no/nav/familie/ba/sak/statistikk/saksstatistikk/domene/SaksstatistikkMellomlagringRepository.kt#L8-L11)

## relation.prevalidation-to-treatment-result

DOMAIN_ASSOCIATION

[源定义](../behavior-candidates.yaml#/candidates/32/relationships/0) · [逐项许可](../reviews/stage-5-acceptance.yaml#/relationships/66) · [生成许可](../reviews/stage-5-acceptance.yaml#/stage6Generation/blockedRelationshipIds/15)

**BLOCKED** · 显示解除阻塞所需证据。
  源码证实相关业务用途；缺少跨请求编排与结果绑定证据。

- 生产方 `op.http.behandling-steg-controller.valider-behandlingsresultat` · 关联方 `op.http.behandling-steg-controller.utled-behandlingsresultat`
- 守卫 · 只有操作者明确选择同一业务对象且后续入口的独立守卫满足时才考虑串联。
- 同值或参数 · 调用者自己的当前目标标识或可选业务观察 → 下一入口各自声明的路径与请求；无已证实的前一响应绑定 · Long / Boolean
  - 值来源 · 前置校验布尔结果可供操作者判断；执行入口不接收该布尔值。
  - 可用条件 · 只有操作者明确选择同一业务对象且后续入口的独立守卫满足时才考虑串联。
- `producerCall` `{"behaviorId": "behavior.behandling-steg-controller.valider-behandlingsresultat", "callId": "invoke"}`
- `unavailable` `不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。`
- [`BehandlingStegController.validerBehandlingsresultat`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/BehandlingStegController.kt#L81-L103) · [`actual target declaration and use`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/BehandlingStegController.kt#L80-L114) · [`BehandlingStegController.utledBehandlingsresultat`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/BehandlingStegController.kt#L103-L116)

## relation.journal-archive-to-task-link

DOMAIN_ASSOCIATION

[源定义](../behavior-candidates.yaml#/candidates/46/relationships/0) · [逐项许可](../reviews/stage-5-acceptance.yaml#/relationships/67) · [生成许可](../reviews/stage-5-acceptance.yaml#/stage6Generation/blockedRelationshipIds/16)

**BLOCKED** · 显示解除阻塞所需证据。
  源码证实相关业务用途；缺少跨请求编排与结果绑定证据。

- 生产方 `op.http.journalforing-controller.journalfor-v2` · 关联方 `op.http.oppgave-controller.ferdigstill-oppgave-og-knytt-journalpost-til-behandling`
- 守卫 · 只有操作者明确选择同一业务对象且后续入口的独立守卫满足时才考虑串联。
- 同值或参数 · 调用者自己的当前目标标识或可选业务观察 → 下一入口各自声明的路径与请求；无已证实的前一响应绑定 · String / Long
  - 值来源 · 任务与归档身份须由操作者独立核实；不把归档回执中的案件 ID 当作任务/归档 ID。
  - 可用条件 · 只有操作者明确选择同一业务对象且后续入口的独立守卫满足时才考虑串联。
- `producerCall` `{"behaviorId": "behavior.journalforing-controller.journalfor-v2", "callId": "invoke"}`
- `unavailable` `不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。`
- [`JournalføringController.journalførV2`](../../../../src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/journalf%C3%B8ring/Journalf%C3%B8ringController.kt#L74-L94) · [`actual target declaration and use`](../../../../src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/oppgave/OppgaveController.kt#L142-L158) · [`OppgaveController.ferdigstillOppgaveOgKnyttJournalpostTilBehandling`](../../../../src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/oppgave/OppgaveController.kt#L142-L158)

## relation.local-choice-to-manual-recovery

DOMAIN_ASSOCIATION

[源定义](../behavior-candidates.yaml#/candidates/48/relationships/0) · [逐项许可](../reviews/stage-5-acceptance.yaml#/relationships/68) · [生成许可](../reviews/stage-5-acceptance.yaml#/stage6Generation/blockedRelationshipIds/17)

**BLOCKED** · 显示解除阻塞所需证据。
  源码证实相关业务用途；缺少跨请求编排与结果绑定证据。

- 生产方 `op.http.behandling-steg-controller.lagre-tilbakekreving-og-ga-videre-til-neste-steg` · 关联方 `op.http.fagsak-controller.opprett-tilbakekrevingsbehandling`
- 守卫 · 只有操作者明确选择同一业务对象且后续入口的独立守卫满足时才考虑串联。
- 同值或参数 · 调用者自己的当前目标标识或可选业务观察 → 下一入口各自声明的路径与请求；无已证实的前一响应绑定 · Long
  - 值来源 · 手工入口先访问远端资格并通过远端引用重查本地结束处理；不消费步骤输出。
  - 可用条件 · 只有操作者明确选择同一业务对象且后续入口的独立守卫满足时才考虑串联。
- `producerCall` `{"behaviorId": "behavior.behandling-steg-controller.lagre-tilbakekreving-og-ga-videre-til-neste-steg", "callId": "invoke"}`
- `unavailable` `不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。`
- [`BehandlingStegController.lagreTilbakekrevingOgGåVidereTilNesteSteg`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/BehandlingStegController.kt#L117-L132) · [`actual target declaration and use`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/tilbakekreving/TilbakekrevingService.kt#L205-L233) · [`FagsakController.opprettTilbakekrevingsbehandling`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/fagsak/FagsakController.kt#L203-L234)

## relation.complaint-create-to-read

DOMAIN_ASSOCIATION

[源定义](../behavior-candidates.yaml#/candidates/49/relationships/0) · [逐项许可](../reviews/stage-5-acceptance.yaml#/relationships/69) · [生成许可](../reviews/stage-5-acceptance.yaml#/stage6Generation/blockedRelationshipIds/18)

**BLOCKED** · 显示解除阻塞所需证据。
  源码证实相关业务用途；缺少跨请求编排与结果绑定证据。

- 生产方 `op.http.klage-controller.opprett-klage` · 关联方 `op.http.klage-controller.hent-klagebehandlinger`
- 守卫 · 只有操作者明确选择同一业务对象且后续入口的独立守卫满足时才考虑串联。
- 同值或参数 · 调用者已持有请求路径 fagsakId，创建正常时源码返回 Ressurs.success(fagsakId) → 独立 GET 的路径 fagsakId（调用者已有） · Long
  - 值来源 · 同一 Long 案件 ID，无新生成投诉 ID，无已证实的 HTTP 响应提取。
  - 可用条件 · 只有操作者明确选择同一业务对象且后续入口的独立守卫满足时才考虑串联。
- `producerCall` `{"behaviorId": "behavior.klage-controller.opprett-klage", "callId": "invoke"}`
- `unavailable` `不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。`
- [`KlageController.opprettKlage`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/klage/KlageController.kt#L27-L35) · [`actual target declaration and use`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/klage/KlageController.kt#L26-L48) · [`KlageController.hentKlagebehandlinger`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/klage/KlageController.kt#L39-L47) · [`create client uses Unit and has no complaint ID result`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/klage/KlageClient.kt#L21-L33)

# 仅源码观察

## relation.birth-event-enqueue

EXPLICIT_TASK_SCHEDULE

[源定义](../behavior-candidates.yaml#/candidates/1/relationships/0) · [逐项许可](../reviews/stage-5-acceptance.yaml#/relationships/3) · [生成许可](../reviews/stage-5-acceptance.yaml#/stage6Generation/observationOnlyRelationshipIds/0)

**OBSERVATION_ONLY** · 保留生产侧源码保存、启动或其他片段定位。
  修复并复核与目标 inputs 一致的版本化定义绑定。

- 生产方 `op.http.behandling-controller.opprett-eller-oppdater-behandling-fra-hendelse` · 关联方 `task.behandle-fodselshendelse`
- 守卫 · SYSTEM 权限校验通过；进入 try；对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- 同值或参数 · NyBehandlingHendelse.morsIdent / barnasIdenter → Task.payload → BehandleFødselshendelseTaskDTO.nyBehandling · String / List&lt;String&gt;
  - 值来源 · 包装原对象，objectMapper 写入和读取同 DTO；触发时间按源码工厂加七天，非运行承诺。
  - 可用条件 · SYSTEM 权限校验通过；进入 try；对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- `producerCall` `{"behaviorId": "behavior.behandling-controller.opprett-eller-oppdater-behandling-fra-hendelse", "callId": "invoke"}`
- `sourceDefinitionNodes` `[{"id": "birthEnqueue", "ref": "endpoint-facts/definitions/op.http.behandling-controller.opprett-eller-oppdater-behandling-fra-hendelse.yaml#/flow/0/flow/2/flow/1"}]`
- `bindingBlock` `{"status": "BLOCKED", "findingRef": "S3-DEF-BIRTH-TASK-BINDING", "neededEvidence": "修复并复核与目标 inputs 一致的版本化定义绑定。"}`
- `unavailable` `不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。`
- [`wrap event then save task`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/BehandlingController.kt#L73-L87) · [`NyBehandlingHendelse fields`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/BehandlingController.kt#L181-L185) · [`decode worker input`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/BehandleF%C3%B8dselshendelseTask.kt#L45-L50) · [`factory and trigger`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/BehandleF%C3%B8dselshendelseTask.kt#L101-L114)

## relation.status-hook-to-statistics

EXPLICIT_TASK_SCHEDULE

[源定义](../behavior-candidates.yaml#/candidates/9/relationships/7) · [逐项许可](../reviews/stage-5-acceptance.yaml#/relationships/33) · [生成许可](../reviews/stage-5-acceptance.yaml#/stage6Generation/observationOnlyRelationshipIds/1)

**OBSERVATION_ONLY** · 保留生产侧源码保存、启动或其他片段定位。
  修复并复核与目标 inputs 一致的版本化定义绑定。

- 生产方 `task.status-fra-oppdrag.on-completion` · 关联方 `task.publiser-vedtak-v2`
- 守卫 · 引擎执行独立回调，解析原 DTO 并取得活跃 personIdent。
- 守卫 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- 同值或参数 · 由 status DTO aktørId 解析的活跃标识、status DTO behandlingsId → PubliserVedtakV2Task factory 的 metadata / payload · String / Long → String
  - 值来源 · 实际 factory 以 behandlingId.toString() 作 payload；worker 不从 HTTP 响应取值。
  - 可用条件 · 引擎执行独立回调，解析原 DTO 并取得活跃 personIdent。
  - 可用条件 · 对应分支被选中，构造所需值齐全，实际 Task 构造与 save 正常返回；独立 worker 还须实际收到并成功读取该 Task。
- `sourceDefinitionNodes` `[{"id": "savePublish", "ref": "endpoint-facts/continuations/task.status-fra-oppdrag.on-completion.yaml#/flow/7"}]`
- `bindingBlock` `{"status": "BLOCKED", "findingRef": "S3-DEF-PUBLISH-DECISION-INPUT", "neededEvidence": "修复并复核与目标 inputs 一致的版本化定义绑定。"}`
- `unavailable` `不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。`
- [`look up person and enqueue`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/StatusFraOppdragTask.kt#L50-L56) · [`Task payload and source publication`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/PubliserVedtakV2Task.kt#L22-L43)

## relation.rate-diagnostic-dispatch

IN_MEMORY_DISPATCH

[源定义](../behavior-candidates.yaml#/candidates/14/relationships/0) · [逐项许可](../reviews/stage-5-acceptance.yaml#/relationships/44) · [生成许可](../reviews/stage-5-acceptance.yaml#/stage6Generation/observationOnlyRelationshipIds/2)

**OBSERVATION_ONLY** · 保留生产侧源码保存、启动或其他片段定位。
  修复并复核与目标 inputs 一致的版本化定义绑定。

- 生产方 `op.http.satsendring-controller.finn-saker-uten-siste-sats` · 关联方 `continuation.satsendring.find-missing-rates`
- 守卫 · 到达 scope.launch，协程实际执行。
- 同值或参数 · 生成的 UUID 字符串 → satsendringService.finnLøpendeFagsakerUtenSisteSats(callId) · String
  - 值来源 · 闭包捕获；scope 是执行上下文，目标已审输入是 callId。
  - 可用条件 · 到达 scope.launch，协程实际执行。
- `producerCall` `{"behaviorId": "behavior.satsendring-controller.finn-saker-uten-siste-sats", "callId": "invoke"}`
- `sourceDefinitionNodes` `[{"id": "launch", "ref": "endpoint-facts/definitions/op.http.satsendring-controller.finn-saker-uten-siste-sats.yaml#/flow/0/flow/3"}]`
- `bindingBlock` `{"status": "BLOCKED", "findingRef": "S3-DEF-RATE-SCAN-EXTRA-SCOPE", "neededEvidence": "修复并复核与目标 inputs 一致的版本化定义绑定。"}`
- `unavailable` `不采用该关系，保留生产端独立结果和已达效果；不向消费端传递缺席值。`
- [`launch with callId`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/autovedtak/satsendring/SatsendringController.kt#L98-L105) · [`consumer scan and log`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/autovedtak/satsendring/SatsendringService.kt#L31-L57)

## relation.aged-treatment-dismissal-enqueue

EXPLICIT_TASK_SCHEDULE

[源定义](../behavior-candidates.yaml#/candidates/16/relationships/0) · [逐项许可](../reviews/stage-5-acceptance.yaml#/relationships/50) · [生成许可](../reviews/stage-5-acceptance.yaml#/stage6Generation/observationOnlyRelationshipIds/3)

**OBSERVATION_ONLY** · 保留生产侧源码保存、启动或其他片段定位。
  单独修复并复审版本化根输入。生产节点只绑定 task，目标声明还要求 payload；实际 worker 在根内解码 task.payload。

- 生产方 `op.http.satsendring-controller.henlegg-behandlinger-med-lang-liggetid` · 关联方 `task.henlegg-behandling`
- 守卫 · LocalDate.parse 成功；源码 assert 的激活取决于运行环境；集合有当前项且 toLong 成功。
- 守卫 · 当前项 DTO 与 Task 正常构造，且达到实际保存点。
- 同值或参数 · 当前输入处理 ID 文本、日期文本、固定原因及说明 → 生产端构造 HenleggBehandlingTaskDTO 并编码为 Task.payload，再把整个 Task 传给 save；只观察到保存点。 · String → Long / String → LocalDate / HenleggÅrsak / String
  - 值来源 · Kotlin toLong() 和 LocalDate.parse；输入转换失败不构造该项；DTO 序列化。
  - 可用条件 · LocalDate.parse 成功；源码 assert 的激活取决于运行环境；集合有当前项且 toLong 成功。
  - 可用条件 · 当前项 DTO 与 Task 正常构造，且达到实际保存点。
- `producerCall` `{"behaviorId": "behavior.satsendring-controller.henlegg-behandlinger-med-lang-liggetid", "callId": "invoke"}`
- `sourceDefinitionNodes` `[{"id": "schedule", "ref": "endpoint-facts/definitions/op.http.satsendring-controller.henlegg-behandlinger-med-lang-liggetid.yaml#/flow/0/flow/2/body/1/body/1"}]`
- `bindingBlock` `{"status": "BLOCKED", "findingRef": "S3-DEF-AGED-DISMISSAL-TASK-INPUT", "producerBindings": ["task"], "targetRequiredInputs": ["task", "payload"], "neededEvidence": "单独修复并复审版本化根输入。生产节点只绑定 task，目标声明还要求 payload；实际 worker 在根内解码 task.payload。"}`
- `unavailable` `该项条件失败或参数缺席时不采用。实际 worker 独立收到 Task 后，若 payload 缺席或无法解码则在 readValue 失败，后续查找、期限校验及终止路径不执行。`
- [`date and Long parsing`](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/autovedtak/satsendring/SatsendringController.kt#L77-L96) · [`typed payload save`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/OpprettTaskService.kt#L133-L155) · [`receive Task, decode and then apply worker guards`](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/HenleggBehandlingTask.kt#L31-L56)
