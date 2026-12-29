# Business Behavior Ground Truth 2.4 独立标注规范

本规范用于从固定项目源码独立构造可复核的 Business Behavior Ground Truth。它不是待评价提取系统的生成规则，不能读取或借用待评价系统的 Skill、提示词和既有输出。

## 1. 独立性

Ground Truth 构造只能读取目标项目的 `src/`、本规范、Ground Truth 格式文件，以及由独立源码扫描器生成的入口清单。禁止读取或引用：

- 已安装的提取 Skill 及其 references、scripts 和示例；
- 用于生成待评价 Business Behavior 的任何提示词；
- 目标项目中既有的 `business-behavior`、DSL、分析报告或汇报材料；
- 待评价系统生成的 Operation、Aggregate、Interaction 或 Behavior；
- 同一轮其他标注员的输出，以及当前标注员的失败试运行版本。

待评价结果只能在 Gold 数据冻结后进入对比阶段。若标注员已经看过待评价结果，该标注批次必须标记为 `CONTAMINATED`，不能直接发布为 Gold，需要由未接触结果的标注员重新核验。

## 2. 证据范围

允许的事实来源仅为固定源码目录中的：

1. 可执行源码及持久化逻辑；
2. 测试与 Fixture；
3. `src/` 下的契约、Schema、迁移与配置；
4. `src/` 下的注释。

每个 Operation、State Mutation、Transition、Interaction、Scenario 和 Outcome 必须带 `src/...#symbol` 形式的直接证据。路径必须存在，`symbol` 必须能在对应文件中定位。业务名称允许人工归纳，但不得增加源码中不存在的状态、分支、远端结果或因果关系。

## 3. Behavior 成立条件与边界

只有在整个 Behavior 的至少一个完整 Scenario 中存在可证明的业务状态变化时，才建立 Business Behavior。纯查询、格式转换、健康检查、日志和技术配置保留在 Operation 清单中，但不能独立成为 Behavior。

一个 Behavior 由业务目标和触发入口划定，不按 Controller、Service 类或 URL 前缀机械分组。Behavior 的观察边界是：

```text
触发 Operation 的入口
→ 同一次调用内的同步调用链和源码明确触发的自动继续执行
→ 本次执行成功、失败、部分失败或进入明确异步边界
```

调用链进入另一个本地 Service、Step 或 Handler 不能作为提前结束 Scenario 的理由。例如同一个入口在自动条件下继续完成审批，则自动审批必须保留在该入口对应的完整 Scenario 中。

## 4. Scenario 必须覆盖完整源码分支

源码能够证明的主路径、备选路径、失败路径和恢复路径均单独建模。每个 Scenario 必须独立声明：

- `stateBindings`：状态游标与 Aggregate 类型、实例和状态维度之间的绑定；
- `initialState`：该路径开始时所有相关状态游标的具体值；
- `steps`：按真实执行顺序排列的语义步骤；
- `finalState`：路径终止时所有相关状态游标的具体值；
- `outcome`：成功、业务失败、部分失败或恢复结果；
- `evidence`：路径和结果的直接源码证据。

禁止让失败或恢复路径隐式继承主路径执行到一半的状态。若失败发生在不同位置、初态不同或已提交的状态不同，应分别建立完整 Scenario。

如果一个入口存在多个合法具体初态，必须按初态拆分 Scenario，不能使用 `ANY`、`SOURCE_DEPENDENT` 等占位状态，也不能仅因存在多个初态就排除该业务分支。

生成 Scenario 之前，必须先建立 `branchCoverage` 分支账本。入口以及同步调用链中与业务结果有关的 `if/else`、`when`、提前返回和业务异常均应形成一条账本记录：

```yaml
branchCoverage:
  - id: existing-case-not-found
    condition: existingCase == null
    sourceCondition:
      kind: PREDICATE
      expression: existingFagsak == null
      sourceLocation: src/main/.../FagsakService.kt:41
    expectedInitialState:
      caseState: NON_EXISTENT
    disposition: SCENARIO
    scenarioRefs: [create-new-case]
    evidence: [src/main/.../FagsakService.kt#hentEllerOpprettFagsak]
  - id: existing-case-found
    condition: existingCase != null
    sourceCondition:
      kind: ELSE
      expression: else
      sourceLocation: src/main/.../FagsakService.kt:44
    expectedInitialState:
      caseState: [OPPRETTET, LØPENDE, AVSLUTTET]
    disposition: SCENARIO
    scenarioRefs: [return-existing-case]
    evidence: [src/main/.../FagsakService.kt#hentEllerOpprettFagsak]
```

`SCENARIO` 必须引用直接 Scenario 或 Scenario Template。确实不属于 Behavior 的分支可以使用 `EXCLUDED`，但必须给出 `reasonCode`、`sourceFacts`、具体 `reason` 和源码证据。证据不足时使用 `UNRESOLVED`，严格校验前必须清零。每个直接 Scenario 和 Scenario Template 都必须被分支账本引用。

每条账本项还必须记录结构化 `sourceCondition`、`expectedInitialState` 和 `effectRefs`。`sourceCondition.expression` 必须是 `sourceLocation` 所指源码行中的原始谓词或控制流片段；只能做空白归一化。禁止填写 `scenario arm ...`、`guard arm ...`、Scenario ID 或自然语言分支标题。若源码在同一位置真实写有 `A || B`、`A or B` 等复合谓词，应原样记录完整表达式；只有位于不同源码位置的独立条件才必须拆成多条记录。`sourceLocation` 使用 `src/relative/path.ext:startLine-endLine`，范围不得跨越无关代码。

```yaml
sourceCondition:
  kind: PREDICATE # PREDICATE | ELSE | EARLY_RETURN | THROW | UNCONDITIONAL
  expression: person == null
  sourceLocation: src/main/.../PersongrunnlagService.kt:348
effectRefs:
  stateMutationRefs: []
  interactionRefs: []
```

`expectedInitialState` 必须覆盖该账本项引用的全部展开 Scenario 初态；同一个 Scenario 不能被不同初态的账本项复用。`effectRefs` 必须与账本项引用的直接或展开 Scenario 中实际出现的 `stateMutationRef`、`interactionRef` 集合完全一致。这样可以避免“分支账本看似闭包，但实际遗漏写入或外部调用”，也可以避免“无审批记录、同一审批人、处理中、已关闭”等失败原因被压缩成一个不可审计的失败路径。

没有条件分支的单一路径使用 `kind: UNCONDITIONAL`，`expression` 填源码中可精确定位的方法调用、赋值或返回语句，不能填写自然语言“默认成功路径”。

当多个入口执行完全相同的业务状态链时，使用 `triggers` 将它们绑定到同一 Behavior，不得复制整套 Scenario。`PRIMARY` 表示主要入口，`ALTERNATIVE_ENTRYPOINT` 表示等价入口：

```yaml
triggers:
  - operationRef: op.http.example
    role: PRIMARY
    evidence: [src/main/.../ExampleController.kt#execute]
  - operationRef: op.task-handler.example.do-task
    role: ALTERNATIVE_ENTRYPOINT
    evidence: [src/main/.../ExampleTask.kt#doTask]
```

只有实际调用链、分支或结果不同，才拆成不同 Behavior。

## 5. 状态绑定与连续性

Aggregate 类型和 Aggregate 实例必须分离。例如“旧纠正决定”和“新纠正决定”是同一 `KorrigertVedtak` 类型的两个实例，不能创建 `ExistingKorrigertVedtak`、`NewKorrigertVedtak` 两种 Aggregate 类型。

Scenario 使用可读的 `stateRef` 绑定状态游标：

```yaml
stateBindings:
  existingCorrection:
    aggregateRef: KorrigertVedtak
    instanceRef: existingCorrection
    stateDimension: activeStatus
  newCorrection:
    aggregateRef: KorrigertVedtak
    instanceRef: newCorrection
    stateDimension: activeStatus
initialState:
  existingCorrection: ACTIVE
  newCorrection: NON_EXISTENT
```

连续性按照以下四元组分别检查：

```text
Scenario + aggregateRef + instanceRef + stateDimension
```

对于 Scenario `S` 的状态绑定 `R`：

1. `R` 的第一条 Transition 的 `from` 必须等于 `S.initialState[R]`；
2. 后续每条同 `R` Transition 的 `from` 必须等于前一条的 `to`；
3. `S.finalState[R]` 必须等于最后一条 Transition 的 `to`；
4. 未发生 Transition 的状态绑定必须满足 `initialState[R] == finalState[R]`；
5. `from` 和 `to` 不允许使用 `ANY`、`UNKNOWN`、`UNSPECIFIED` 或其他通配值；
6. `from == to` 不是状态迁移，应建模为检查、读取或普通动作；
7. 若源码不足以确定初态或终态，该路径保留在 census 中并标记 `UNRESOLVED`，不能进入已验证 Behavior。

如果同一条源码分支只因有限的具体初态组合而重复，可以使用 `scenarioTemplates`。当所有参数组合都由源码允许，且 Interaction、任务类型和 evidence 不随组合发生关联变化时，使用 `parameters` 做笛卡尔展开。模板不能使用 `ANY`，也不能用参数化掩盖真正不同的控制流。

```yaml
scenarioTemplates:
  - id: shelve-result-variants
    parameters:
      previousResult:
        values: [INNVILGET, AVSLÅTT, IKKE_VURDERT]
      shelveResult:
        values: [HENLAGT_SØKNAD_TRUKKET, HENLAGT_FEILAKTIG_OPPRETTET]
    scenario:
      id: "shelve-{shelveResult}-from-{previousResult}"
      # 其余字段与普通 Scenario 相同；所有占位符展开后必须消失。
```

当任务类型、Interaction、远端操作或 evidence 必须一一对应时，必须使用相关模板 `cases`，不能使用会产生伪组合的笛卡尔积：

```yaml
scenarioTemplates:
  - id: decision-next-task
    cases:
      - caseId: implement
        nextTask: IverksettMotOppdrag
        interactionRef: oi-task-iverksett-mot-oppdrag
        taskEvidence: src/main/.../BeslutteVedtak.kt#opprettTaskIverksettMotOppdrag
      - caseId: journal
        nextTask: JournalførVedtaksbrev
        interactionRef: oi-task-journalfor-vedtaksbrev
        taskEvidence: src/main/.../BeslutteVedtak.kt#opprettTaskJournalførVedtaksbrev
    scenario:
      id: "approved-{caseId}"
      # interactionRef 与 evidence 中分别使用 {interactionRef} 和 {taskEvidence}。
```

一个模板只能使用 `parameters` 或 `cases` 之一。每个 `caseId` 必须唯一，所有 case 必须提供相同的占位符键；校验器会在展开后检查 Interaction 与步骤 evidence 的一致性。

交错状态链示例：

```yaml
stateBindings:
  treatment:
    aggregateRef: Behandling
    instanceRef: currentTreatment
    stateDimension: status
  approval:
    aggregateRef: Totrinnskontroll
    instanceRef: currentApproval
    stateDimension: decisionStatus
initialState:
  treatment: UTREDES
  approval: NON_EXISTENT
steps:
  - id: create-approval
    kind: TRANSITION
    stateRef: approval
    stateMutationRef: sm-create-approval
    from: NON_EXISTENT
    to: PENDING
    evidence: [src/main/.../SendTilBeslutter.kt#utførStegOgAngiNeste]
  - id: move-to-approver
    kind: TRANSITION
    stateRef: treatment
    stateMutationRef: sm-move-to-approver
    from: UTREDES
    to: FATTER_VEDTAK
    evidence: [src/main/.../BehandlingService.kt#sendBehandlingTilBeslutter]
  - id: approve
    kind: TRANSITION
    stateRef: approval
    stateMutationRef: sm-approve
    from: PENDING
    to: APPROVED
    evidence: [src/main/.../TotrinnskontrollService.kt#besluttTotrinnskontroll]
finalState:
  treatment: FATTER_VEDTAK
  approval: APPROVED
```

## 6. 无迁移结果、FAILURE、回滚与部分失败

“Behavior 必须有状态迁移”是 Behavior 级约束，不是每个 Scenario 的约束。FAILURE Scenario 可以没有 Transition，但必须同时满足：

- `kind: FAILURE`；
- `outcome.kind: BUSINESS_FAILURE`；
- `initialState` 与 `finalState` 完全相同；
- 至少包含一个 `VALIDATE`、`DECISION` 或 `RETURN` 步骤；
- 失败条件和结果具有直接源码证据。

成功或接受的 Scenario 也可能没有状态变化，例如“对象已存在，直接返回”或“幂等请求已经完成”。这类 Scenario 必须同时满足：

- `kind` 为 `MAIN` 或 `ALTERNATIVE`；
- `outcome.kind` 为 `SUCCESS` 或 `ACCEPTED`；
- `initialState` 与 `finalState` 完全相同；
- 至少包含一个 `RETURN`、`DECISION` 或 `INTERACTION` 步骤；
- 返回或接受条件具有直接源码证据。

无迁移成功 Scenario 不会使纯查询自动成为 Behavior。`effectScope: LOCAL_STATE` 的 Behavior 整体仍必须至少有一个 Scenario 包含真实 Transition；`effectScope: CROSS_SERVICE` 的 Behavior 可以没有本地状态绑定和 Transition，但至少要有一个源码可达的 `INTERACTION`、`CREATE_TASK` 或 `PUBLISH_EVENT` 步骤。不能为了满足本地状态形状而虚构调用方 Aggregate 迁移。

事务抛错并回滚时，不记录已回滚的中间写入为 Transition。若错误发生前已有不可回滚的本地提交或外部可观察副作用，则记录已提交的 Transition/Interaction，并使用 `PARTIAL_FAILURE`。恢复或补偿路径分别使用 `RECOVERY`、`RECOVERED` 或 `COMPENSATED`。

## 7. Operation 与 State Mutation 闭包

`annotations/<annotator>/operations.yaml` 中的 Operation ID 是本批次唯一权威标识。State Mutation、Behavior 和 Interaction 禁止自行缩写或重新拼接 Operation ID。

每个 Operation 必须声明 `behaviorDisposition`：

- `DIRECT_BEHAVIOR`：直接触发一个或多个 Behavior；
- `MERGED_INTO`：作为另一个完整 Behavior 的入口、延续或内部触发被合并；
- `EXCLUDED`：已检查但因明确规则不形成 Behavior；
- `NOT_APPLICABLE`：纯读或技术入口，不适用 Behavior；
- `UNRESOLVED`：证据尚不足，验证完成前必须清零。

`EXCLUDED` 和 `NOT_APPLICABLE` 必须使用结构化裁决：

```yaml
behaviorDisposition:
  kind: EXCLUDED
  behaviorRefs: []
  reasonCode: REMOTE_ONLY_NO_LOCAL_TRANSITION
  sourceFacts:
    - 入口调用 Journal 客户端更新远端 Journalpost
    - 当前服务调用链中没有本地业务 Aggregate 持久化
  reason: 该入口只有远端 Journalpost 更新，不形成当前服务的本地业务状态链。
  preStateAnalysis: 调用链读取请求和远端 Journalpost，不读取当前服务中可形成具体初态的业务 Aggregate。
  postStateAnalysis: 调用链只观察远端响应；当前服务没有 Repository save、dirty checking 或持久任务写入。
  exclusionPaths:
    - id: update-remote-journalpost
      sourceCondition:
        kind: UNCONDITIONAL
        expression: journalClient.oppdaterJournalpost(request)
        sourceLocation: src/main/.../JournalføringService.kt:84
      callPath:
        - src/main/.../JournalføringController.kt#oppdaterJournalpost
        - src/main/.../JournalføringService.kt#oppdaterJournalpost
        - src/main/.../JournalClient.kt#oppdaterJournalpost
      terminalEffect:
        kind: REMOTE_ONLY
        evidence: [src/main/.../JournalClient.kt#oppdaterJournalpost]
        description: 当前服务仅观察远端更新结果，没有本地业务持久化。
```

禁止把“请求相关写入、远端影响、任务编排或更宽分支”等多种可能性拼成通用模板。`INSUFFICIENT_EVIDENCE` 只能与 `UNRESOLVED` 一起使用，不能用来直接排除入口。

除 `PURE_READ` 和 `TECHNICAL_ONLY` 外，所有 `EXCLUDED` Operation 都必须填写 `exclusionPaths`、`preStateAnalysis` 与 `postStateAnalysis`。`exclusionPaths.callPath` 是唯一权威调用链，避免两个路径字段互相矛盾。每条路径必须包含结构化源码条件、从当前 Operation 开始的调用序列，以及带直接证据的 `terminalEffect`；源码条件可以锚定 `callPath` 中任一真实分支位置，不要求位于入口文件。证据不能只停留在 Controller，也不能把公共错误类、日志或异常包装器伪装成调用终点。校验器会验证路径首尾和相邻 symbol。高度相似裁决文本或十条以上非读排除中单一 `reasonCode` 超过 70% 时产生复核警告，但不会仅凭统计比例否定源码确实同质的项目。

`exclusionPaths` 必须覆盖入口的完整可观察路径，不能在权限校验、leader 检查、参数校验或第一次技术调用处提前终止。如果这些检查通过后仍有 Service 调用、持久化、任务创建或远端调用，必须继续追踪到真实终点并处置全部效果。只要某条可达路径包含 `INCLUDED` 业务 Mutation，该 Operation 就不能保持 `EXCLUDED`，必须改为 `DIRECT_BEHAVIOR` 或 `MERGED_INTO`。`TestVerktøy`、`/internal`、dev/preprod 专用入口仍保留在 Operation census，默认按 `TECHNICAL_ONLY` 处置；只有源码证明它复用同一条生产业务状态链时，才能作为 `ALTERNATIVE_ENTRYPOINT`，不能仅凭测试工具创建任务就单独生成 Behavior。

Operation 四项必须一致：`PURE_READ → false → NOT_APPLICABLE → PURE_READ`，`TECHNICAL_ONLY → false → NOT_APPLICABLE → TECHNICAL_ONLY`，本地状态型 `BEHAVIOR_TRIGGER → true → DIRECT_BEHAVIOR/MERGED_INTO`。纯跨服务业务入口使用 `effectScope: CROSS_SERVICE`，允许 `businessStateChange: false`，但必须引用含真实 Interaction 的 Behavior。调用已有 Behavior 方法的 TaskHandler、Scheduler 或 Consumer 不能因为“入口不是 HTTP”而排除；状态链相同时作为 `ALTERNATIVE_ENTRYPOINT` 合并，状态链或终点不同时建立独立 Behavior。Task census 必须分别枚举 `doTask` 和 `onCompletion`，后者产生的状态回调、后继任务或消息不能归入前者后丢失。

排除理由必须由可执行源码事实推出，禁止循环论证，例如“不是 Behavior 因为没有 Behavior”“Mutation 已排除所以入口可排除”或“分类为技术入口所以没有业务效果”。Validator 会同时检查 `classificationReason`、`reason` 和 `sourceFacts`；只有实际 guard、查询、写入、回滚、远端调用或任务终点可作为裁决依据。

每条进入 Ground Truth 的 State Mutation 必须：

- 通过 `censusRefs` 引用独立 `census/state-mutations.yaml` 中的源码写入候选；
- 使用存在的 `triggeringOperationRefs`；
- 声明 `aggregateRef`、`instanceRef`、`stateDimension`、具体 `stateBefore/stateAfter`；
- 被至少一个 Behavior Transition 通过 `stateMutationRef` 引用；
- 与引用它的 Transition 在 Aggregate 绑定和 `from/to` 上一致。
- 对每个 `triggeringOperationRefs` 提供 `operationReachability`，调用路径第一项必须是该 Operation 的直接证据，最后一项必须是该 Mutation 的直接证据；相邻 symbol 必须形成源码可定位的调用边；
- 为 `INCLUDED` Mutation 分别填写结构化 `preStateProof` 和 `postStateProof`。前者通过 `kind`、`expression`、`sourceLocation`、`evidence`、`coveredStates` 锚定 guard、查询结果、构造器默认值或源码不变量；后者通过同样可定位的表达式锚定产生后态的赋值或构造语句，并用 `provesState` 精确等于 `stateAfter`。自由文本推导不能作为证明。

```yaml
reachabilityDisposition: PROVEN
operationReachability:
  - operationRef: op.http.example
    callPath:
      - src/main/.../ExampleController.kt#execute
      - src/main/.../ExampleService.kt#changeStatus
```

`callPath` 不是“相关文件列表”。第一项必须与 Operation `sourceEvidence` 重合，最后一项必须与 Mutation `sourceEvidence` 重合，且前一个 symbol 的源码体必须以真实调用语法调用下一个 symbol。字段名、命名参数（如 `melding = ...`）、赋值左值或普通文本中出现同名词都不构成调用边。Kotlin 调用边必须结合接收者类型、参数个数与命名参数解析重载，并继续遍历接口实现、扩展函数和 `apply/also/let/run` 的隐式接收者；不能用简单的同名方法匹配证明或否定可达性。不能把所有候选随意绑定到少数入口，也不能用公共 `Feil`、异常包装器或日志函数伪造业务调用链。

确实不存在 census 入口可达路径的非业务候选使用 `reachabilityDisposition: NO_ENTRYPOINT_PATH`、空 `triggeringOperationRefs` 和空 `operationReachability`，且只能标记为 `EXCLUDED`。同时必须填写结构化 `noEntrypointProof`，列出 `candidateEvidence`、已搜索的 `searchedOperationKinds` 和具体 `reason`；`searchedOperationKinds` 必须完整覆盖 Operation census 中实际出现的全部入口类型。校验器会从每个入口构建保守的源码调用图，直接调用或经 Service、Repository wrapper、Handler 等中间层形成的传递路径都会推翻 `NO_ENTRYPOINT_PATH`。重载或动态分派存在歧义时，不能把歧义当作“无路径”的证据，应继续人工追链或暂记 `UNRESOLVED`。

Operation 可达性还形成 Behavior 级效果闭包：某 Mutation 若可由触发 Behavior 的 Operation 到达，它必须在该 Behavior 中作为 `TRANSITION` 使用，或在 Mutation 的 `behaviorOmissions` 中按 `behaviorRef` 明确裁决；不得从 Scenario 和分支 `effectRefs` 同时消失。`behaviorOmissions` 必须记录精确的 `operationRefs`、受控 `reasonCode`、源码事实、理由和证据，同一效果不能对同一 Behavior 既“使用”又“省略”。

排除的 State Mutation 必须提供 `reasonCode`、`sourceFacts` 以及基于源码和规范的具体 `reason`，不能只写通用模板。使用 `REQUEST_VALUE_WITHOUT_PROVABLE_PRESTATE` 时还必须填写 `preStateSearch`：`guardEvidence`、`queryEvidence`、`constructorEvidence`、`invariantEvidence`、`finiteDomainEvidence`、`callerEvidence` 和 `reason`。前六项均为显式证据列表，`callerEvidence` 非空；即使某类证据未找到，也必须保留空列表，以便复核者确认搜索范围。查询方法若明确选择 active/aktiv/current/指定状态实例，查询结果就是 `QUERY_RESULT` 前态证明；不能再以“赋值来自请求”排除。源码明确创建新对象或新任务时，使用 `NON_EXISTENT → CREATED/PERSISTED` 和 `CONSTRUCTOR_DEFAULT`，而不是把创建动作视为前态未知。

State Mutation census 与标注文件是双向闭包：每个候选必须被至少一个 `INCLUDED`、`EXCLUDED` 或临时 `UNRESOLVED` Mutation 裁决；每条 Mutation 的 `censusRefs` 也必须真实存在。扫描器只提供语法候选，不替标注员决定 Aggregate、初态或终态。

Census 必须覆盖 Kotlin scope function 中的隐式字段赋值（包括 `apply/also/let/run`）、`@Transactional` 实体加载后的 JPA dirty checking、`@OneToMany/@ManyToMany/@ElementCollection` 持久化集合的 `add/remove/clear`，以及 Repository 的 `save/saveAll/delete/deleteAll`。是否显式再次调用 `save` 不能作为排除 dirty checking 或集合变更的理由。

`stateBefore/stateAfter` 必须保持源码真实性：枚举值或常量必须能在相应 guard、查询、构造器或赋值证据中定位；`ACTIVE/INACTIVE` 等规范化生命周期值只在源码以 `aktiv=true/false` 等明确布尔语义支持时允许。禁止根据方法名、业务常识或期望状态链补造源码未出现的状态值。

## 8. Interaction 与跨服务状态

调用方源码只能证明调用发生、请求内容、关联标识、返回内容以及本地如何处理结果。远端 Aggregate 的权威 Transition 必须由远端所属项目的源码证明。

- 调用方记录 `Interaction` 和本地可观察结果；
- Behavior 中的 `INTERACTION`、`CREATE_TASK`、`PUBLISH_EVENT` 步骤通过 `interactionRef` 引用 Interaction；
- Interaction 使用 `callerOperationRefs` 连接本地入口；
- `callerServiceRef` 表示当前可部署服务，`callerComponentRef` 表示发起调用的本地组件，`localClientComponentRef` 表示本地 Client、Producer 或 TaskRepository 包装器；
- 已知远端项目但尚未完成全局对账时使用 `targetServiceRef` 和 `targetOperationHint`；
- 只有读取远端所属项目源码并完成裁决后，才能填写权威 `targetOperationRef`；
- 禁止在调用方使用 `ANY → 某远端状态` 代替远端状态机。

`targetServiceRef` 必须表示远端可部署服务、消息主题权威方或本地持久任务队列，不能填写 `OppgaveService`、`ØkonomiService` 这类本地包装类名。持久化的 outbox、scheduler row、Prosesstask 或任务表记录如果形成异步边界，统一建模为 `transport: PERSISTENT_TASK`，即使它没有立即发出 HTTP/Kafka 调用。

每个 Interaction 必须明确关联字段。`BOUND` 的每条 `correlationBindings` 除 `localField/targetField/semanticKey` 外必须提供 `evidence`，该证据中应能定位真实的本地值到请求、消息或任务字段的赋值流；字段名称相似不等于绑定。若源码没有显式关联标识，使用 `correlationDisposition: NO_EXPLICIT_BINDING`，不得用“person、case、task 等之一”这样的通用模板代替事实；同时必须填写 `correlationAbsenceProof.inspectedRequestEvidence` 和 `reason`，证明已经检查真实请求或消息构造，而不是未搜索就宣称没有关联键。若证据中已经出现 `behandlingId`、`fagsakId`、`oppgaveId`、`journalpostId`、`requestId` 等具体标识字段，不能声明 `NO_EXPLICIT_BINDING`。

一个 Interaction 只表示一个具体的远端命令、查询、事件类型或持久任务类型。不得使用 `read or update journal post`、`query or mutate task`、`reconcile, implement, or read status` 这类合并描述。多个本地 Operation 只有在源码证明它们调用同一个客户端方法和同一个远端语义操作时才能共享 Interaction，并且必须声明：

```yaml
callerConvergence:
  kind: SAME_CLIENT_OPERATION
  sharedEvidence:
    - src/main/.../JournalClient.kt#getJournalpost
  reason: 两个入口最终调用同一个 getJournalpost 客户端方法。
```

声明收敛后，每条 `callerReachability.callPath` 都必须经过至少一个 `sharedEvidence`，不能只在文字上声称“共同调用同一客户端”。

Interaction ID 必须基于稳定语义，例如 `oi-journal-get-post`、`oi-task-iverksett-mot-oppdrag`，禁止 `oi-001` 这类顺序编号。`localClientComponentRef` 必须是源码中的 Client、Producer 或任务包装器，不能填 `this`。`targetServiceRef` 必须由 `targetIdentityEvidence` 证明，禁止 `this-remote-authority`、`*-remote-authority` 等按本地类名自动拼接的虚构目标。REST、GraphQL、RPC 的 `operation` 表示语义操作，不能直接填 `postForEntity`、`exchange` 等传输 API；Wrapper 候选和直接传输候选必须按类型解析后的调用路径及具体方法签名，通过同一个 Interaction 的多个 `censusRefs` 收敛。一个候选不能被多个 Interaction 重复认领，具有相同 transport、target、operation、taskType 的重复 Interaction 也不允许。`PERSISTENT_TASK` 必须用 `taskType` 表示一个具体任务类型，不能把多种任务合并成 `save`。

`locallyObservableResult.success` 和 `failure` 必须描述调用方实际观察到的具体响应、确认、异常或重试状态，并分别提供 `successEvidence` 和 `failureEvidence`。禁止使用“returns normally to the local caller”“propagates or handles a call failure locally”等统一模板；若源码只证明异常向上传播，就据实写明异常类型或传播位置，不能补造远端失败语义。

每个 Interaction 必须通过 `censusRefs` 引用独立 `census/outbound-interactions.yaml` 中的调用候选，且每个候选都必须被裁决。Behavior 中的 Interaction 步骤 evidence 必须与被引用 Interaction 的 `sourceEvidence` 至少有一项重合；相关任务类型使用 `scenarioTemplates.cases` 后，该检查在每个展开 Scenario 上分别执行。

每个 `callerOperationRefs` 还必须有一条同 ID 的 `callerReachability`：

```yaml
callerReachabilityDisposition: PROVEN
callerReachability:
  - operationRef: op.scheduler.send-shadow-case
    callPath:
      - src/main/.../SkyggesakScheduler.kt#sendSkyggesaker
      - src/main/.../IntegrasjonClient.kt#opprettSkyggesak
```

调用路径必须从对应入口证据开始，并终止于 Interaction 的 `sourceEvidence`。Wrapper 调用与直接 HTTP/Kafka 边界属于同一个语义操作时，应将两者的 census 候选收敛到一个 Interaction，而不是把直接传输点绑定到一个不相关的 HTTP Operation。若找不到入口可达路径，使用 `NO_ENTRYPOINT_PATH` 并保留为空调用者的 `SUPPORTING_ONLY`/`EXCLUDED` 裁决，同时提供与 Mutation 相同结构的 `noEntrypointProof`；不能为了满足引用闭包而虚构调用者，也不能用无证明的空路径逃避建模。

Interaction 同样受 Behavior 级效果闭包约束：凡是从某 Behavior 触发 Operation 可达的 Interaction，都必须成为该 Behavior 的 `INTERACTION`、`CREATE_TASK` 或 `PUBLISH_EVENT` 步骤，或者以 `behaviorOmissions` 显式、源码化地解释为什么位于 Behavior 观察边界之外。

## 9. 状态前态、覆盖写入与事务结果

具体 `stateBefore` 必须由源码证明，不能根据“通常从某状态开始”猜测。对于无 guard 的覆盖赋值，例如 `behandling.resultat = ...`：

1. 若源码存在有限前态枚举，枚举所有从该入口可达的具体前态，使用 Scenario Template 展开；
2. 若上游 guard 或不变量把前态限制为单一值，使用 `preStateProof.kind: GUARD` 或 `INVARIANT`，并让 `coveredStates` 精确等于本条 `stateBefore`；
3. 若赋值本身无 guard，但源码给出有限状态域，使用 `UNGUARDED_FINITE_DOMAIN`。具有同一 `domainId` 的兄弟 Mutation 与 `excludedDomainValues` 必须无重叠地覆盖整个 `domainValues`；
4. 若无法证明有限前态域，保持 `UNRESOLVED`，不得默认写成 `IKKE_VURDERT`；
5. 同一个方法内对处理步骤、活动标志、关联对象生命周期和迁移日期等其他业务维度的写入，也必须分别进入 Mutation census 裁决，不能只保留最醒目的 `status`。

特别检查两类高频漏标：一是 `find...Aktiv/Active`、带 `aktiv=true` 条件的 Repository 查询后把同一实例置为 `false`，其前态已由查询证明为 `ACTIVE`；二是构造并保存新 Aggregate、任务或关联对象，其前态是 `NON_EXISTENT`。这两类都不能使用 `REQUEST_VALUE_WITHOUT_PROVABLE_PRESTATE`。

Scenario 的 `outcome` 必须包含 `commitDisposition` 与证据：

```yaml
outcome:
  kind: BUSINESS_FAILURE
  commitDisposition: ROLLED_BACK
  evidence: [src/main/.../Service.kt#execute]
```

允许值为 `COMMITTED`、`NO_CHANGE`、`ROLLED_BACK`、`PARTIAL_COMMIT`、`ASYNC_ACCEPTED`。有 Transition 的成功路径不能标为 `NO_CHANGE`；零 Transition 的幂等成功路径通常为 `NO_CHANGE`。`BUSINESS_FAILURE` 不等于“必然无提交”：若业务拒绝结果本身持久化了状态，保留 Transition 并使用 `COMMITTED`；没有记录 Transition 时只能使用 `NO_CHANGE` 或 `ROLLED_BACK`。仅当部分效果已经提交、另一些效果失败时使用 `PARTIAL_FAILURE + PARTIAL_COMMIT`。

## 10. 覆盖率与目录级校验

完整性分母是独立源码清单中的：

- Operation census；
- State Mutation census；
- Outbound Interaction census。

验证必须以整个 `annotations/<annotator>/` 目录为输入，不能只验证 `behaviors/`。验证完成时至少满足：

```text
Operation census 差异 = 0
State Mutation census 未处置候选 = 0
Outbound Interaction census 未处置候选 = 0
缺失 Operation 引用 = 0
缺失 State Mutation 引用 = 0
Transition 与 State Mutation 不一致 = 0
缺失 Interaction 引用 = 0
未处置 BEHAVIOR_TRIGGER = 0
进入 Ground Truth 但未被 Behavior 使用的 Mutation = 0
声明被 Behavior 使用但实际未引用的 Interaction = 0
状态连续性错误 = 0
Gold 中通配或未决状态 = 0
越界或不存在的证据 = 0
未映射分支账本项 = 0
通用排除理由 = 0
未人工复核的归一化高相似裁决警告 = 0
非原子 Interaction = 0
Interaction 步骤与引用对象 evidence 不一致 = 0
无法在单一源码位置找到完整表达式的合并条件 = 0
占位式或无法锚定源码的 sourceCondition = 0
Operation 到 State Mutation 的不可证调用路径 = 0
Operation 到 Interaction 的不可证调用路径 = 0
分支 effectRefs 与 Scenario 步骤不一致 = 0
Outcome commitDisposition 不一致 = 0
分类、处置与 reasonCode 不一致 = 0
未人工复核的排除理由单一化警告 = 0
跨 Behavior 完全重复 Scenario = 0
缺失结构化前态或后态证明 = 0
无证明的 NO_ENTRYPOINT_PATH = 0
Operation 可达但既未进入 Behavior 也未显式省略的效果 = 0
```

覆盖统计和验证报告应由校验器计算，不能由标注模型手工宣称。

迭代期间允许保留复核警告，但宣告一批标注“完成”之前必须使用 `--fail-on-warnings`，同时满足错误数和警告数均为 0。警告不能通过删除检测规则或复制另一套模板清零；应逐组回到源码确认同质性，必要时改写为具体事实或修正裁决。

## 11. Gold 门禁

一个标注批次进入 Gold 裁决前必须满足：

- 每个 `LOCAL_STATE` Behavior 至少一个 Scenario 存在真实 Transition；每个 `CROSS_SERVICE` Behavior 至少存在真实 Interaction 且不虚构本地 Transition；
- 所有源码可证明的主要、备选、失败和恢复分支均有明确处置；
- 所有 Scenario 通过状态连续性校验；
- 所有被修改 Aggregate 实例和状态维度都有明确初态、终态；
- 所有 Transition、Interaction 和 Outcome 都有直接源码证据；
- 所有 Operation、State Mutation、Interaction 完成跨文件闭包；
- 不包含通配状态端点或未决处置；
- 不包含待评价系统或既有生成结果的引用；
- 至少两名相互隔离的标注员独立完成标注；
- 差异已经依据源码裁决，且最终文件标记为 `GOLD`。

生成器或首轮标注模型不得把自己的输出直接标记为 `VERIFIED` 或 `GOLD`，初始状态必须为：

```yaml
review:
  status: UNREVIEWED
  contaminationStatus: CLEAN
```

独立复核后，`VERIFIED` 必须填写非空的 `reviewedBy` 和 `reviewEvidence`；`GOLD` 至少需要两个互相隔离的复核者。机器校验通过只代表结构、引用、连续性和质量门禁通过，不代表源码语义已经自动获得验证。
