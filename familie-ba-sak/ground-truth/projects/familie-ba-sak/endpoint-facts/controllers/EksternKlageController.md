# EksternKlageController Endpoint Source Facts

源码入口：`src/main/kotlin/no/nav/familie/ba/sak/ekstern/EksternKlageController.kt`

本文件只描述该 Controller 的三个 HTTP Endpoint，不定义或合并 Business Behavior。

## GET /api/klage/fagsaker/{fagsakId}/kan-opprette-revurdering-klage

### 1. 基本信息

- Operation ID：`op.http.ekstern-klage-controller.kan-opprette-revurdering-klage`
- Handler：[EksternKlageController.kanOppretteRevurderingKlage](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/ekstern/EksternKlageController.kt:33)
- 类型：`READ_ONLY`
- 分析状态：`SOURCE_TRACED`

### 2. 实际作用

验证调用者角色、对 fagsak 的人员访问权以及调用应用确为 `familie-klage` 后，判断该 fagsak 是否允许创建“投诉原因的重新评估”：有开放处理时拒绝；没有开放处理但也没有已决定处理时拒绝；否则允许。

### 3. 输入与前置检查

- 路径 `fagsakId: Long`；类级 Azure AD 认证。
- `validerTilgangTilHandlingOgFagsak` 先要求最低 `SAKSBEHANDLER`，再读取 fagsak/人员基础相关 ident 并检查访问权。非系统上下文、缓存未命中时 POST familie-integrasjoner `/tilgang/v2/personer`。
- `validerTilgangTilFagsak` 在源码中构造 `Sporingsdata` 后没有调用 `auditLogger.log`；不能把这段写成已完成 CREATE 审计。
- 权限通过后要求 token claim `azp_name` 以 `teamfamilie:familie-klage` 结尾，否则抛 `Feil`。
- 证据：[TilgangService.kt:88](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/sikkerhet/TilgangService.kt:88)、[SikkerhetContext.kt:94](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/sikkerhet/SikkerhetContext.kt:94)。

### 4. 公共执行链

```text
Controller
→ TilgangService：角色、fagsak/ident 访问检查
→ SikkerhetContext.kallKommerFraKlage
→ KlageService.kanOppretteRevurdering (@Transactional readOnly)
→ FagsakRepository
→ BehandlingRepository：开放处理/已决定处理
→ Ressurs.success(KanOppretteRevurderingResponse)
```

### 5. 分支

#### B1：角色、人员访问或调用应用校验失败

- 任一失败都发生在业务资格查询前；异常直接传播，不返回 Boolean response。
- 权限检查可能已完成本地读取和远程权限读取，但无业务写入。

#### B2：fagsak 不存在

- `FagsakService.hentPåFagsakId` 通过 `FagsakRepository.finnFagsak` 查询，空结果抛 `FunksjonellFeil`。
- 返回：异常交由全局处理。

#### B3：存在开放 behandling

- `BehandlingRepository.findByFagsakAndAktivAndOpen` 非空。
- early return：不再查询最后已决定 behandling。
- 返回成功资源：`kanOppretteRevurdering=false`，原因 `ÅPEN_BEHANDLING`。

#### B4：没有开放 behandling，且没有已决定 behandling

- 读取 fagsak 全部 behandling，过滤未撤销且 status 为 `AVSLUTTET`，按 `aktivertTidspunkt` 取最大值；结果为空。
- 返回成功资源：false，原因 `INGEN_BEHANDLING`。

#### B5：没有开放 behandling，且存在已决定 behandling

- 返回成功资源：true，原因 null。
- 证据：[KlageService.kt:85](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/kjerne/klage/KlageService.kt:85)、[KlageService.kt:136](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/kjerne/klage/KlageService.kt:136)、[BehandlingHentOgPersisterService.kt:80](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/BehandlingHentOgPersisterService.kt:80)。

### 6. 状态与数据影响汇总

- 本地持久化：无；Service 事务为 read-only。
- 本地读取：Fagsak、开放活动 Behandling、必要时 fagsak 的全部 Behandling。
- 外部读取：条件性的 familie-integrasjoner 权限调用。
- Task/Event：无。

### 7. 跨服务与异步关系

- 权限：`POST ${FAMILIE_INTEGRASJONER_API_URL}/tilgang/v2/personer`，body 是 fagsak/人员基础得到的 ident 列表；系统上下文直接允许。
- 无其他跨服务调用或异步后续。

### 8. 失败与部分成功

- 所有业务读取在 read-only 事务中；无待回滚业务写入。
- 权限服务成功后本地查询仍可能失败，但权限调用是只读，无法形成业务部分写入。

### 9. 组装 Behavior 时需要人工决定的事项

- 是否把调用应用 claim 校验和人员权限服务纳入人工边界。
- `validerTilgangTilFagsak` 未实际写审计日志是否需要另行修复，不由本卡推断。

### 10. 证据范围与置信度

- 已追踪到 token claim、权限 Client、Fagsak/Behandling Repository 判断和返回原因。
- 外部权限服务和全局异常 HTTP 映射未进入源码。
- 置信度：`HIGH`。

---

### 11. 对象状态事实

```yaml
objectStateFacts: []
observations:
- objectType: Fagsak
  instanceRole: observedFagsak
  identity:
    input: path.fagsakId
    binding: Fagsak.id
  reason: 当前 Endpoint 只读取、校验或构造响应；没有同步提交该对象的本地状态转移
  evidence: &id001
  - path: src/main/kotlin/no/nav/familie/ba/sak/ekstern/EksternKlageController.kt
    lines: 34-54
    fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
  - path: src/main/kotlin/no/nav/familie/ba/sak/sikkerhet/SikkerhetContext.kt
    lines: 94-114
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/klage/KlageService.kt
    lines: 86-106
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/fagsak/FagsakService.kt
    lines: 271-291
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/fagsak/FagsakRepository.kt
    lines: 30-50
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/domene/BehandlingRepository.kt
    lines: 30-50
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/ekstern/EksternKlageController.kt
    lines: 33-53
    fact: 原事实卡已定位的直接源码证据
- objectType: Behandling
  instanceRole: observedBehandling
  identity:
    input: path.fagsakId through repository association
    binding: Behandling.id or association key
  reason: 当前 Endpoint 只读取、校验或构造响应；没有同步提交该对象的本地状态转移
  evidence: *id001
sourceVerifiedPersistence:
  summary: '- 本地持久化：无；Service 事务为 read-only。 - 本地读取：Fagsak、开放活动 Behandling、必要时 fagsak 的全部 Behandling。 - 外部读取：条件性的 familie-integrasjoner 权限调用。 - Task/Event：无。'
  evidence: *id001
transactionFacts:
  boundary: READ_ONLY_OR_EXTERNAL_BOUNDARY
  committedBeforeHttpSuccess: false
  rollbackOnLocalFailure: false
  partialSuccessPossible: false
  detail: '- 所有业务读取在 read-only 事务中；无待回滚业务写入。 - 权限服务成功后本地查询仍可能失败，但权限调用是只读，无法形成业务部分写入。 - 是否把调用应用 claim 校验和人员权限服务纳入人工边界。 - `validerTilgangTilFagsak` 未实际写审计日志是否需要另行修复，不由本卡推断。'
asyncContinuations:
- boundary: AFTER_HTTP_COMMIT
  facts: '- 权限：`POST ${FAMILIE_INTEGRASJONER_API_URL}/tilgang/v2/personer`，body 是 fagsak/人员基础得到的 ident 列表；系统上下文直接允许。 - 无其他跨服务调用或异步后续。'
  endpointCommittedEffectsOnly: false
unresolvedPreStates: []
```

## POST /api/klage/fagsaker/{fagsakId}/opprett-revurdering-klage

### 1. 基本信息

- Operation ID：`op.http.ekstern-klage-controller.opprett-revurdering-klage`
- Handler：[EksternKlageController.opprettRevurderingKlage](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/ekstern/EksternKlageController.kt:49)
- 源码注解 path 末尾含 `/`；census 规范化路由不含末尾 `/`。
- 类型：`MIXED`（本地持久化、外部读取、条件性 Task）
- 分析状态：`SOURCE_TRACED`

### 2. 实际作用

在权限和 `familie-klage` 调用方校验后，重新检查 fagsak 是否没有开放处理且已有已决定处理；满足时以最后已决定处理的主题和申请人为基础创建投诉原因的重新评估，初始化决定、人员基础及相关规则/EØS 数据，并可能创建处理任务。不满足或创建失败时返回结构化的“未创建”结果。

### 3. 输入与前置检查

- 路径 `fagsakId: Long`，无请求体。
- 角色、人员访问、调用应用检查与前一个 Endpoint 相同，且都在 `KlageService` 事务开始前执行。
- Service 内再次读取 fagsak；不存在时异常在 Controller 层不捕获。

### 4. 公共执行链

```text
Controller 权限/调用应用检查
→ KlageService.validerOgOpprettRevurderingKlage (@Transactional)
→ FagsakRepository
→ BehandlingRepository：开放/已决定 guard
→ 不允许：返回 IkkeOpprettet
→ 允许：读取最后已决定 behandling
  → 构造 NyBehandling(type=REVURDERING, årsak=KLAGE)
  → StegService.håndterNyBehandling (@Transactional，加入外层事务)
    → BehandlingService / Repository / VedtakRepository / TaskRepository
    → 人员基础、规则评估、EØS 复制及下一步骤保存
→ Opprettet(behandlingId) 或捕获 Exception 后 IkkeOpprettet(FEIL)
```

### 5. 分支

#### B1：资格检查不允许创建

- 有开放 behandling：返回 `IkkeOpprettet(ÅPEN_BEHANDLING)`；不创建任何实体。
- 无开放 behandling 且无已决定 behandling：返回 `IkkeOpprettet(INGEN_BEHANDLING)`；不创建任何实体。
- 两者都是 HTTP 成功资源中的业务结果，不抛异常。

#### B2：资格允许，但创建前二次读取找不到上一已决定 behandling

- `opprettRevurderingKlage` 再次调用 `hentSisteBehandlingSomErVedtatt`；并发变化可使其与 guard 结果不同。
- 抛 `Feil` 后被 private 方法的 `catch (Exception)` 捕获，返回 `IkkeOpprettet(FEIL, message)`。
- 此失败发生在新 Behandlung 写入前。

#### B3：新建请求值

- `kategori`、`underkategori`、申请人 ident、fagsakId 来自最后已决定 Behandlung。
- 固定 `behandlingType=REVURDERING`、`behandlingÅrsak=KLAGE`；`navIdent` 来自 token 的 `NAVident`，缺失时为 `VL`；`barnasIdenter=[]`，后续从上一已结束处理的支付数据推导。
- 请求没有 `søknadMottattDato`，但 `NyBehandling` 对 KLAGE 原因不触发“申请日期必填”校验。

#### B4：创建时出现新的活动 behandling 或 Infotrygd 冲突

- `BehandlingService` 先查活动 behandling：若其步骤早于 `BESLUTTE_VEDTAK`，会复用该实例、增加第一步骤并重置 status；若已到/超过决定步骤则抛 `FunksjonellFeil`。
- 新建路径保存前再次查活动实例；若出现则停用旧实例后保存新实例。没有本地活动实例时，会 POST Infotrygd `/infotrygd/barnetrygd/aapen-sak`，若非迁移还可能 POST `/infotrygd/barnetrygd/lopende-barnetrygd`；冲突时抛 `FunksjonellFeil`。
- 因资格 guard 与创建链分别查询，源码不提供跨查询锁定证据。

#### B5：新建/复用成功的本地影响

- 新建：保存 `Behandling`，创建活动 `Vedtak`；保存 `ArbeidsfordelingPåBehandling`；写处理日志；`opprettBehandleSakOppgave()` 为 true 时保存 `OpprettOppgaveTask`，payload 关联 behandlingId、任务类型 `BehandleSak`，可带当前 navIdent。
- 人员基础：从上一已结束处理支付数据得到儿童，读取/保存 Aktør/Personident；通过 PDL 读取人员/关系/登记信息并创建新活动 `PersonopplysningGrunnlag`，必要时停用旧基础；自动 EØS 路径还可能读取 AAREG。
- KLAGE 属于非 SØKNAD、非 FØDSELSHENDELSE 原因：初始化规则评估；首次且有上一已决定处理时从其规则合并，并复制 `EndretUtbetalingAndel`。
- 有上一已决定处理时，当前 Behandlung 的 Kompetanse、UtenlandskPeriodebeløp、Valutakurs 被上一处理的副本替换。
- 通用步骤最后保存下一处理步骤。
- 复用路径不会创建新 Vedtak/OpprettOppgaveTask，但仍继续重建人员基础、规则评估/EØS 数据并保存步骤。
- 证据：[KlageService.kt:109](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/kjerne/klage/KlageService.kt:109)、[StegService.kt:84](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/StegService.kt:84)、[BehandlingService.kt:66](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/BehandlingService.kt:66)、[RegistrerPersongrunnlag.kt:21](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/RegistrerPersongrunnlag.kt:21)。

#### B6：不会创建 Infotrygd 开始处理 Task

- 本 Endpoint 调用 `StegService.håndterNyBehandling`，不是 `håndterNyBehandlingOgSendInfotrygdFeed`；且类型固定为 REVURDERING。
- 因此当前链不保存 `SendStartBehandlingTilInfotrygdTask`。

#### B7：创建链抛 Exception

- private `opprettRevurderingKlage` 捕获 `Exception`，记录日志并返回 `IkkeOpprettet(FEIL, e.message)`，Controller 随后包装成功资源。
- 事务不确定性：异常若从嵌套的 `@Transactional` `StegService.håndterNyBehandling` 穿过其 Spring proxy，可能把共享事务标为 rollback-only；外层捕获后在提交时仍可能抛 `UnexpectedRollbackException`，从而没有结构化成功响应。若异常发生在调用嵌套事务前，通常无新写入。精确行为依赖 Spring 代理和异常类型，标为 `UNKNOWN_TRANSACTION_OUTCOME`，不猜测提交。

#### B8：创建成功

- 返回 `Ressurs.success(OpprettRevurderingResponse(Opprettet(revurdering.id.toString())))`。
- 外层事务通常在 Service 返回后提交；精确 commit 时点由 Spring proxy 决定。

### 6. 状态与数据影响汇总

- 不允许路径：只读，无业务写入。
- 新建成功：Behandling、Vedtak、Arbeidsfordeling、日志、人员基础、规则评估、EØS 副本、步骤状态；条件性 OpprettOppgaveTask，以及可能的新 Aktør/Personident、EndretUtbetalingAndel。
- 复用成功：更新既有 Behandling status/步骤并重建或替换上述基础；不创建新 Vedtak。
- 仅内存：`NyBehandling` DTO 和返回对象。

### 7. 跨服务与异步关系

- 权限：familie-integrasjoner `/tilgang/v2/personer`。
- 创建链外部读取：PDL `/graphql`、familie-integrasjoner `/arbeidsfordeling/enhet/BAR`，条件性 `/aareg/arbeidsforhold`，Infotrygd 开放/持续案件 endpoint；处理单位变化还可能经 OppgaveService patch 外部任务。
- 异步：条件性 `OpprettOppgaveTask`，后续创建 Gosys `BehandleSak` Oppgave；当前 HTTP 不等待 Handler。没有 Infotrygd start-feed Task。

### 8. 失败与部分成功

- guard 前/guard 中失败：无创建写入。
- 创建事务内失败：本地回滚结论依赖嵌套事务代理；捕获异常造成的 rollback-only/提交行为必须保留为不确定项。
- 远程查询成功不能被本地事务回滚；Oppgave patch 若在后续处理单位更新中成功，也可能在本地失败时保留远端效果。
- 捕获后的 `IkkeOpprettet(FEIL)` 不保证一定能提交并返回，见 B7。

### 9. 组装 Behavior 时需要人工决定的事项

- “资格拒绝”“新建”“复用”和“捕获失败”如何划分人工场景。
- 是否把 `OpprettOppgaveTask` 后续纳入边界。
- 需用运行时 Spring 配置/集成测试确认 B7 的 rollback-only 与 HTTP 结果。

### 10. 证据范围与置信度

- 已追踪 Controller、资格 Repository、公共 behandling 创建链、人员/规则/EØS 初始化、Client 和 Task 边界。
- 未确认：嵌套事务异常被捕获后的精确提交/UnexpectedRollback 行为；Task 框架最终执行合同。
- 置信度：`HIGH`（源码控制流与效果点）；事务失败最终结果为 `MEDIUM`。

---

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: Behandling
  instances:
  - instanceRole: newBehandling
    identity:
      input: generated id; association from path.fagsakId
      binding: Behandling.id
    stateTransitions:
    - stateDimension: persistenceLifecycle
      sourceMapping:
        fields:
        - repository existence for Behandling.id
        interpretation: repository 保存、查询或删除证明持久化存在性
      trigger:
        branch: 第 4 节对应的成功持久化分支
        step: 1
      from:
        kind: EXACT
        state: NON_EXISTENT
      to:
        kind: EXACT
        state: EXISTING
      guards:
      - 第 2、4 节列出的权限、存在性、可编辑性和业务校验
      outcome: SUCCESS
      transaction:
        boundary: LOCAL_TRANSACTION
        committedBeforeHttpSuccess: true
        rollbackOnLocalFailure: true
      asyncBoundary: SYNCHRONOUS_LOCAL
      evidence: &id001
      - path: src/main/kotlin/no/nav/familie/ba/sak/ekstern/EksternKlageController.kt
        lines: 50-70
        fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/klage/KlageService.kt
        lines: 99-119
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/StegService.kt
        lines: 84-104
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/ekstern/EksternKlageController.kt
        lines: 49-69
        fact: 原事实卡已定位的直接源码证据
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/klage/KlageService.kt
        lines: 109-129
        fact: 原事实卡已定位的直接源码证据
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/BehandlingService.kt
        lines: 66-86
        fact: 原事实卡已定位的直接源码证据
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/RegistrerPersongrunnlag.kt
        lines: 21-41
        fact: 原事实卡已定位的直接源码证据
    dataMutations: []
    observations: []
- objectType: Behandling
  instances:
  - instanceRole: previousActiveBehandling
    identity:
      input: path.fagsakId through repository association
      binding: Behandling.id or association key
    stateTransitions:
    - stateDimension: activeStatus
      sourceMapping:
        fields:
        - Behandling.aktiv
        interpretation: true/ACTIVE 表示活动，false/INACTIVE 表示保留历史但不再活动
      trigger:
        branch: 第 4 节对应的成功持久化分支
        step: 1
      from:
        kind: EXACT
        state: ACTIVE
      to:
        kind: EXACT
        state: INACTIVE
      guards:
      - 第 2、4 节列出的权限、存在性、可编辑性和业务校验
      outcome: SUCCESS
      transaction:
        boundary: LOCAL_TRANSACTION
        committedBeforeHttpSuccess: true
        rollbackOnLocalFailure: true
      asyncBoundary: SYNCHRONOUS_LOCAL
      evidence: *id001
    dataMutations: []
    observations: []
- objectType: Vedtak
  instances:
  - instanceRole: newVedtak
    identity:
      input: generated id; association from path.fagsakId
      binding: Vedtak.id
    stateTransitions:
    - stateDimension: persistenceLifecycle
      sourceMapping:
        fields:
        - repository existence for Vedtak.id
        interpretation: repository 保存、查询或删除证明持久化存在性
      trigger:
        branch: 第 4 节对应的成功持久化分支
        step: 1
      from:
        kind: EXACT
        state: NON_EXISTENT
      to:
        kind: EXACT
        state: EXISTING
      guards:
      - 第 2、4 节列出的权限、存在性、可编辑性和业务校验
      outcome: SUCCESS
      transaction:
        boundary: LOCAL_TRANSACTION
        committedBeforeHttpSuccess: true
        rollbackOnLocalFailure: true
      asyncBoundary: SYNCHRONOUS_LOCAL
      evidence: *id001
    dataMutations: []
    observations: []
- objectType: PersonopplysningGrunnlag
  instances:
  - instanceRole: newPersonopplysningGrunnlag
    identity:
      input: generated id; association from path.fagsakId
      binding: PersonopplysningGrunnlag.id
    stateTransitions:
    - stateDimension: persistenceLifecycle
      sourceMapping:
        fields:
        - repository existence for PersonopplysningGrunnlag.id
        interpretation: repository 保存、查询或删除证明持久化存在性
      trigger:
        branch: 第 4 节对应的成功持久化分支
        step: 1
      from:
        kind: EXACT
        state: NON_EXISTENT
      to:
        kind: EXACT
        state: EXISTING
      guards:
      - 第 2、4 节列出的权限、存在性、可编辑性和业务校验
      outcome: SUCCESS
      transaction:
        boundary: LOCAL_TRANSACTION
        committedBeforeHttpSuccess: true
        rollbackOnLocalFailure: true
      asyncBoundary: SYNCHRONOUS_LOCAL
      evidence: *id001
    dataMutations: []
    observations: []
- objectType: Vilkårsvurdering
  instances:
  - instanceRole: newVilkårsvurdering
    identity:
      input: generated id; association from path.fagsakId
      binding: Vilkårsvurdering.id
    stateTransitions:
    - stateDimension: persistenceLifecycle
      sourceMapping:
        fields:
        - repository existence for Vilkårsvurdering.id
        interpretation: repository 保存、查询或删除证明持久化存在性
      trigger:
        branch: 第 4 节对应的成功持久化分支
        step: 1
      from:
        kind: EXACT
        state: NON_EXISTENT
      to:
        kind: EXACT
        state: EXISTING
      guards:
      - 第 2、4 节列出的权限、存在性、可编辑性和业务校验
      outcome: SUCCESS
      transaction:
        boundary: LOCAL_TRANSACTION
        committedBeforeHttpSuccess: true
        rollbackOnLocalFailure: true
      asyncBoundary: SYNCHRONOUS_LOCAL
      evidence: *id001
    dataMutations: []
    observations: []
- objectType: Task
  instances:
  - instanceRole: createdTask
    identity:
      input: generated task id; payload/properties carry correlation
      binding: Task.id and payload/properties
    stateTransitions:
    - stateDimension: executionLifecycle
      sourceMapping:
        fields:
        - Task.id
        - Task.type
        - Task.triggerTid
        interpretation: Task 行及类型、payload/属性、触发时间证明已排队
      trigger:
        branch: 第 4 节对应的成功持久化分支
        step: 1
      from:
        kind: EXACT
        state: NON_EXISTENT
      to:
        kind: EXACT
        state: SCHEDULED
      guards:
      - 第 2、4 节列出的权限、存在性、可编辑性和业务校验
      outcome: SUCCESS
      transaction:
        boundary: LOCAL_TRANSACTION
        committedBeforeHttpSuccess: true
        rollbackOnLocalFailure: true
      asyncBoundary: TASK_SCHEDULED_ONLY
      evidence: *id001
    dataMutations: []
    observations: []
observations:
- objectType: Arbeidsfordeling
  instanceRole: observedArbeidsfordeling
  identity:
    input: path.fagsakId
    binding: Arbeidsfordeling.id 或查询关联键
  reason: 本 Endpoint 对该对象只读取、校验、构造响应或关联异步后续，未确认同步本地状态转移
  evidence: *id001
- objectType: Oppgave
  instanceRole: observedOppgave
  identity:
    input: path.fagsakId
    binding: Oppgave.id 或查询关联键
  reason: 本 Endpoint 对该对象只读取、校验、构造响应或关联异步后续，未确认同步本地状态转移
  evidence: *id001
- objectType: Aktør
  instanceRole: observedAktr
  identity:
    input: path.fagsakId
    binding: Aktør.id 或查询关联键
  reason: 本 Endpoint 对该对象只读取、校验、构造响应或关联异步后续，未确认同步本地状态转移
  evidence: *id001
- objectType: Personident
  instanceRole: observedPersonident
  identity:
    input: path.fagsakId
    binding: Personident.id 或查询关联键
  reason: 本 Endpoint 对该对象只读取、校验、构造响应或关联异步后续，未确认同步本地状态转移
  evidence: *id001
- objectType: Kompetanse
  instanceRole: observedKompetanse
  identity:
    input: path.fagsakId
    binding: Kompetanse.id 或查询关联键
  reason: 本 Endpoint 对该对象只读取、校验、构造响应或关联异步后续，未确认同步本地状态转移
  evidence: *id001
- objectType: UtenlandskPeriodebeløp
  instanceRole: observedUtenlandskPeriodebelp
  identity:
    input: path.fagsakId
    binding: UtenlandskPeriodebeløp.id 或查询关联键
  reason: 本 Endpoint 对该对象只读取、校验、构造响应或关联异步后续，未确认同步本地状态转移
  evidence: *id001
- objectType: Valutakurs
  instanceRole: observedValutakurs
  identity:
    input: path.fagsakId
    binding: Valutakurs.id 或查询关联键
  reason: 本 Endpoint 对该对象只读取、校验、构造响应或关联异步后续，未确认同步本地状态转移
  evidence: *id001
- objectType: EndretUtbetalingAndel
  instanceRole: observedEndretUtbetalingAndel
  identity:
    input: path.fagsakId
    binding: EndretUtbetalingAndel.id 或查询关联键
  reason: 本 Endpoint 对该对象只读取、校验、构造响应或关联异步后续，未确认同步本地状态转移
  evidence: *id001
sourceVerifiedPersistence:
  summary: '- 不允许路径：只读，无业务写入。 - 新建成功：Behandling、Vedtak、Arbeidsfordeling、日志、人员基础、规则评估、EØS 副本、步骤状态；条件性 OpprettOppgaveTask，以及可能的新 Aktør/Personident、EndretUtbetalingAndel。 - 复用成功：更新既有 Behandling status/步骤并重建或替换上述基础；不创建新 Vedtak。 - 仅内存：`NyBehandling` DTO 和返回对象。'
  evidence: *id001
transactionFacts:
  boundary: LOCAL_TRANSACTION
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: true
  partialSuccessPossible: false
  detail: '- guard 前/guard 中失败：无创建写入。 - 创建事务内失败：本地回滚结论依赖嵌套事务代理；捕获异常造成的 rollback-only/提交行为必须保留为不确定项。 - 远程查询成功不能被本地事务回滚；Oppgave patch 若在后续处理单位更新中成功，也可能在本地失败时保留远端效果。 - 捕获后的 `IkkeOpprettet(FEIL)` 不保证一定能提交并返回，见 B7。 - “资格拒绝”“新建”“复用”和“捕获失败”如何划分人工场景。 - 是否把 `OpprettOppgaveTask` 后续纳入边界。 - 需用运行时 Spring 配置/集成测试确认 B7 的 rollback-only 与 HTTP 结果。'
asyncContinuations:
- boundary: AFTER_HTTP_COMMIT
  facts: '- 权限：familie-integrasjoner `/tilgang/v2/personer`。 - 创建链外部读取：PDL `/graphql`、familie-integrasjoner `/arbeidsfordeling/enhet/BAR`，条件性 `/aareg/arbeidsforhold`，Infotrygd 开放/持续案件 endpoint；处理单位变化还可能经 OppgaveService patch 外部任务。 - 异步：条件性 `OpprettOppgaveTask`，后续创建 Gosys `BehandleSak` Oppgave；当前 HTTP 不等待 Handler。没有 Infotrygd start-feed Task。'
  endpointCommittedEffectsOnly: true
unresolvedPreStates: []
```

## GET /api/klage/fagsaker/{fagsakId}/vedtak

### 1. 基本信息

- Operation ID：`op.http.ekstern-klage-controller.hent-vedtak`
- Handler：[EksternKlageController.hentVedtak](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/ekstern/EksternKlageController.kt:68)
- 类型：`CROSS_SERVICE`（本地与远端只读聚合）
- 分析状态：`SOURCE_TRACED`

### 2. 实际作用

返回指定 fagsak 的全部已完成 BA 处理决定，并追加 familie-tilbake 返回的追偿决定。普通用户 token 需要 SAKSBEHANDLER 角色和人员访问权；满足特定 claim 的机器 token 跳过这两项检查。

### 3. 输入与前置检查

- 路径 `fagsakId: Long`；类级/方法级 Azure AD 认证（重复声明同一 issuer）。
- 机器 token 判定：`oid` 存在且等于 `sub`，并且 roles 包含 `access_as_application`。为 true 时完全跳过 `validerTilgangTilHandlingOgFagsak`。
- 非机器 token：要求 SAKSBEHANDLER 并检查 fagsak 人员访问权。
- 本方法不校验 `azp_name` 来自 familie-klage；任何符合机器 token 判定的 Azure AD token 都走跳过分支。

### 4. 公共执行链

```text
Controller
→ 条件性权限检查
→ KlageService.hentFagsystemVedtak
→ FagsakRepository
→ BehandlingRepository：全部 behandling → 过滤 erVedtatt
→ 每个 behandling：VedtakRepository.findByBehandlingAndAktiv
→ TilbakekrevingKlient GET /fagsystem/BA/fagsak/{id}/vedtak/v1
→ 本地列表 + 远端列表
→ Ressurs.success
```

### 5. 分支

#### B1：机器 token / 非机器 token

- 机器 token：不执行角色、人员访问或本地 fagsak 权限读取，直接进入 Service。
- 非机器 token：权限失败时异常传播，不查询决定。

#### B2：fagsak 不存在

- `FagsakRepository.finnFagsak` 为空时 `FagsakService` 抛 `FunksjonellFeil`；不调用 famille-tilbake。

#### B3：零个或多个本地已完成 behandling

- 读取 fagsak 全部 behandling，以 `erVedtatt()` 过滤。
- 零个：本地决定列表为空，仍调用 famille-tilbake。
- 每个匹配项读取活动 Vedtak；缺失时 Repository throws。`vedtaksdato` 为 null 时 `error`，此时不调用 famille-tilbake，因为本地 map 尚未完成。
- 映射字段：处理 id、类型显示名、结果显示名、决定时间、固定 `FagsystemType.ORDNIÆR`、由 behandling kategori 映射的 regelverk。

#### B4：远端追偿决定读取

- GET `${FAMILIE_TILBAKE_API_URL}/fagsystem/BA/fagsak/{fagsakId}/vedtak/v1`。
- 成功：返回 `本地 BA 决定 + 远端追偿决定`，保持各来源内部顺序，不额外排序或去重。
- 远端返回空：只返回本地列表。
- 远端失败：异常传播，不返回已经构造的本地部分列表。
- 证据：[KlageService.kt:150](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/kjerne/klage/KlageService.kt:150)、[TilbakekrevingKlient.kt:84](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/kjerne/tilbakekreving/TilbakekrevingKlient.kt:84)。

### 6. 状态与数据影响汇总

- 本地持久化：无。
- 本地读取：Fagsak、全部 Behandling、每个已完成处理的活动 Vedtak；非机器 token 另读权限相关人员。
- 外部读取：familie-tilbake；非机器 token 还可能调用 familie-integrasjoner 权限服务。
- Task/Event：无。

### 7. 跨服务与异步关系

- familie-tilbake GET `/fagsystem/BA/fagsak/{fagsakId}/vedtak/v1`，响应完整追加到本地决定后。
- 条件性权限 POST `/tilgang/v2/personer`。
- 无异步后续。

### 8. 失败与部分成功

- 本地任一映射失败时不会调用远端；远端失败时本地列表已在内存构造但不会返回。
- 无本地业务写入或回滚；本地数据库与远端决定没有共同快照，一致性未知。

### 9. 组装 Behavior 时需要人工决定的事项

- 是否把 BA 与追偿决定视为一个人工查询边界。
- 机器 token 的宽泛跳过条件是否符合预期授权范围，需要安全审查；本卡不推断调用者名单。

### 10. 证据范围与置信度

- 已追踪 token claim、权限分支、Repository 过滤/映射、真实 familie-tilbake endpoint 和列表合并。
- 未进入外部追偿服务的数据/排序合同。
- 置信度：`HIGH`。
