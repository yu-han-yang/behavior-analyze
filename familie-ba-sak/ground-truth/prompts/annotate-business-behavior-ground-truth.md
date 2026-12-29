# Business Behavior Ground Truth 2.4 独立标注提示词

将本提示词用于一个全新对话。执行者必须是未读取待评价 Business Behavior 输出、现有提取 Skill 和其他标注员结果的独立标注员。

## 本次参数

```text
PROJECT_ROOT=/Users/yangyuhan/behavior-analyze/familie-ba-sak
PROJECT_ID=familie-ba-sak
ANNOTATOR_ID=annotator-a-v6
OUTPUT_DIR=/Users/yangyuhan/behavior-analyze/familie-ba-sak/ground-truth/projects/familie-ba-sak/annotations/annotator-a-v6
```

如果用于其他项目，只替换以上四个参数，不修改其余标注原则。

## 任务

请从 `PROJECT_ROOT/src/` 独立恢复 `PROJECT_ID` 中可由源码证明的 Business Behavior Ground Truth，并按照 Ground Truth 2.4 格式写入 `OUTPUT_DIR`。

你必须完成 Operation、State Mutation、Outbound Interaction 和 Behavior 四个层次的闭环标注。不能只生成若干看起来典型的 Behavior；完整性以独立 Operation census、State Mutation census 和 Outbound Interaction census 为分母。

## 严格隔离要求

允许读取：

```text
PROJECT_ROOT/src/
PROJECT_ROOT/ground-truth/ground-truth-scope.yaml
PROJECT_ROOT/ground-truth/spec/annotation-guidelines.md
PROJECT_ROOT/ground-truth/spec/behavior-format.yaml
PROJECT_ROOT/ground-truth/prompts/annotate-business-behavior-ground-truth.md
PROJECT_ROOT/ground-truth/projects/PROJECT_ID/census/operations.yaml
PROJECT_ROOT/ground-truth/projects/PROJECT_ID/census/state-mutations.yaml
PROJECT_ROOT/ground-truth/projects/PROJECT_ID/census/outbound-interactions.yaml
PROJECT_ROOT/ground-truth/tools/validate_ground_truth.py
```

禁止读取：

```text
任何已安装或未安装的 Business Behavior 提取 Skill
任何提取 Business Behavior 的提示词、脚本、references 或示例
PROJECT_ROOT/business-behavior/
PROJECT_ROOT/ground-truth/projects/PROJECT_ID/annotations/ 下除本次空 OUTPUT_DIR 之外的所有目录
包括 annotator-a、annotator-a-v2、annotator-a-v3、annotator-a-v4、其他 annotator、pilot 和历史 Ground Truth 输出
既有 DSL、generated 目录、分析报告、覆盖率报告和 PPT
待评价系统生成的 Operation、Aggregate、Interaction 或 Behavior
```

不要搜索、打开、比较或引用上述禁止内容。若你已经在本对话中看过任何禁止内容，立即停止，报告 `CONTAMINATED`，不要生成可进入 Gold 的标注。

源码事实只能来自 `src/`。Ground Truth 规范和 census 只提供格式、门禁和入口分母，不能替代源码证据。

## 输出保护

1. 不修改 `annotator-a` 或任何既有标注目录。
2. 只写入 `OUTPUT_DIR`。
3. 如果 `OUTPUT_DIR` 已存在且包含文件，不覆盖；先报告冲突并停止。
4. 不修改项目源码。
5. 不执行 Git commit。
6. 所有证据必须使用 `src/relative/path#symbol`，禁止使用绝对路径作为 evidence。

## 开始前必须读取的规则

完整读取以下三个文件后再开始分析源码：

```text
ground-truth/ground-truth-scope.yaml
ground-truth/spec/annotation-guidelines.md
ground-truth/spec/behavior-format.yaml
```

不得只读取摘要或局部段落。标注格式以 `2.4` 为准。

## 输出目录结构

```text
OUTPUT_DIR/
├── operations.yaml
├── state-mutations.yaml
├── outbound-interactions.yaml
└── behaviors/
    ├── <behavior-id>.yaml
    └── ...
```

以下文件不允许手工编写统计值，最终由校验器生成：

```text
coverage-assessment.yaml
validation-report.md
```

## 第一步：标注全部 Operation

以独立 census 中的每一个 Operation 为分母，逐项阅读入口源码和必要的本地调用链。`operations.yaml` 中的 ID 必须与 census 完全一致，不能缩写、改名或自行重新拼接。

每个 Operation 至少记录：

```yaml
schemaVersion: "2.4"
projectRef: familie-ba-sak
annotationStatus: IN_PROGRESS
operations:
  - id: op.example
    kind: HTTP
    classification: BEHAVIOR_TRIGGER
    classificationReason: 基于该入口具体调用链的理由，不使用通用模板。
    businessStateChange: true
    behaviorDisposition:
      kind: DIRECT_BEHAVIOR
      behaviorRefs: [gt.familie-ba-sak.example]
      reason: 该入口直接触发完整的本地业务状态变化路径。
    sourceEvidence:
      - src/main/.../ExampleController.kt#handle
    reviewStatus: UNREVIEWED
```

`behaviorDisposition.kind` 只能是：

```text
DIRECT_BEHAVIOR
MERGED_INTO
EXCLUDED
NOT_APPLICABLE
UNRESOLVED
```

完成标注时 `UNRESOLVED` 必须为零。`DIRECT_BEHAVIOR` 和 `MERGED_INTO` 必须引用实际存在的 Behavior；`EXCLUDED` 和 `NOT_APPLICABLE` 必须提供结构化、针对该入口的具体裁决：

```yaml
behaviorDisposition:
  kind: EXCLUDED
  behaviorRefs: []
  reasonCode: REMOTE_ONLY_NO_LOCAL_TRANSITION
  sourceFacts:
    - 该入口调用 Journal 客户端更新远端 Journalpost
    - 当前服务调用链中没有本地业务 Aggregate 持久化
  reason: 该入口只有远端 Journalpost 更新，不形成当前服务的本地状态链。
  exclusionPaths:
    - id: update-remote-journal-only
      sourceCondition:
        kind: PREDICATE
        expression: journalpostId != null
        sourceLocation: src/main/.../JournalføringController.kt:51
      callPath:
        - src/main/.../JournalføringController.kt#oppdaterJournalpost
        - src/main/.../JournalClient.kt#oppdaterJournalpost
      terminalEffect:
        kind: REMOTE_ONLY
        evidence:
          - src/main/.../JournalClient.kt#oppdaterJournalpost
        description: 调用方只观察远端 Journalpost 更新响应，本地业务 Aggregate 未持久化。
  preStateAnalysis: 调用链未读取当前服务中可形成具体初态的业务 Aggregate。
  postStateAnalysis: 调用链只观察远端响应，未发生本地 Repository、dirty checking 或持久任务写入。
```

禁止把“请求相关写入、远端影响、任务编排或更宽分支”等多种可能性拼成通用模板。`INSUFFICIENT_EVIDENCE` 只能对应 `UNRESOLVED`，不能用于直接排除。

除 `PURE_READ` 与 `TECHNICAL_ONLY` 外，`EXCLUDED` 必须填写 `exclusionPaths`、`preStateAnalysis`、`postStateAnalysis`；`exclusionPaths.callPath` 是唯一权威调用链。每条路径必须从当前 Operation 的直接证据开始，在有源码可定位的相邻调用后结束于 `terminalEffect.evidence`；`sourceCondition` 可以位于 `callPath` 中任一分支实现。不得把公共错误类、异常包装器、日志函数或同文件中无关方法当作调用终点。调用链证据不得只停留在 Controller，至少要到达 Service、Repository、Client、Producer 或持久任务写入点。不要通过替换类名或 Operation ID 批量复制理由；校验器会把归一化相似度高于 0.85 的裁决标为人工复核警告。

排除路径必须覆盖入口的完整可观察执行，不能停在权限校验、leader 检查、参数校验或第一次技术调用。检查通过后若还有业务 Service 调用、Repository 写入、任务创建或远端调用，继续追踪并逐项处置；任何可达的 `INCLUDED` Mutation 都会推翻该 Operation 的 `EXCLUDED` 结论。排除理由必须引用这种源码事实，禁止“不是 Behavior 因为没有 Behavior”“Mutation 已排除所以 Operation 可排除”等循环论证。`TestVerktøy`、`/internal`、dev/preprod 专用入口保留在 census，默认 `TECHNICAL_ONLY`；只有源码证明它与生产入口共享同一状态链时，才作为目标 Behavior 的 `ALTERNATIVE_ENTRYPOINT`。

分类、状态变化与处置必须一致：

```text
PURE_READ       -> businessStateChange=false -> NOT_APPLICABLE -> reasonCode PURE_READ
TECHNICAL_ONLY  -> businessStateChange=false -> NOT_APPLICABLE -> reasonCode TECHNICAL_ONLY
BEHAVIOR_TRIGGER + LOCAL_STATE -> businessStateChange=true -> DIRECT_BEHAVIOR 或 MERGED_INTO
BEHAVIOR_TRIGGER + CROSS_SERVICE -> businessStateChange 可为 false -> DIRECT_BEHAVIOR 或 MERGED_INTO
```

纯跨服务业务入口使用 `effectScope: CROSS_SERVICE`。它不强制本地 Aggregate Transition，但必须进入一个包含真实 `INTERACTION`、`CREATE_TASK` 或 `PUBLISH_EVENT` 步骤的 Behavior；禁止为满足格式虚构本地状态链。

只要入口调用链可达本地业务状态迁移、持久任务创建、恢复处理、状态回调处理或其他 Behavior 的同一完整状态链，就不能使用通用 `REQUEST_VALUE_WITHOUT_PROVABLE_PRESTATE` 排除。等价任务入口应使用 `MERGED_INTO`，并作为目标 Behavior 的 `ALTERNATIVE_ENTRYPOINT` trigger。若十条以上非读排除中某一 `reasonCode` 超过 70%，逐条复核并在报告中保留警告；不得仅凭比例判定同质源码为错误。

Operation 裁决的 `reasonCode` 只能取：

```text
PURE_READ
TECHNICAL_ONLY
REMOTE_ONLY_NO_LOCAL_TRANSITION
MERGED_WITH_ANOTHER_ENTRYPOINT
ROLLED_BACK_BEFORE_OBSERVABLE_COMMIT
REQUEST_VALUE_WITHOUT_PROVABLE_PRESTATE
NO_PERSISTED_BUSINESS_STATE
DUPLICATE_ENTRYPOINT
INSUFFICIENT_EVIDENCE
```

## 第二步：裁决 State Mutation census

以独立 `census/state-mutations.yaml` 中的每个语法候选为分母，沿调用链检查 Repository save/update/delete、JPA dirty checking、状态字段赋值、持久化任务、持久事件、事务内写入以及测试中的可观察持久化结果。必须检查 `apply/also/let/run` 隐式接收者赋值、事务内已加载实体的无显式 `save` 更新，以及持久化集合的 `add/remove/clear`。扫描器只定位候选，不决定 Aggregate 或状态语义。

不要把日志、临时变量、纯 DTO 转换当作 State Mutation。不要因为状态值来自请求就直接忽略写入；先记录到 census，再依据能否形成具体连续状态链决定 `INCLUDED`、`EXCLUDED` 或 `UNRESOLVED`。

所有 `stateBefore/stateAfter` 都要回到源码核验。枚举/常量必须真实出现；`ACTIVE/INACTIVE` 只在 `aktiv=true/false` 等明确源码赋值支持时使用。方法名或预期流程不能证明状态值。

每条 Mutation 使用统一结构：

```yaml
schemaVersion: "2.4"
projectRef: familie-ba-sak
annotationStatus: IN_PROGRESS
stateMutations:
  - id: sm-example
    aggregateRef: Behandling
    instanceRef: currentTreatment
    stateDimension: status
    stateBefore: UTREDES
    stateAfter: FATTER_VEDTAK
    triggeringOperationRefs:
      - op.example
    reachabilityDisposition: PROVEN
    operationReachability:
      - operationRef: op.example
        callPath:
          - src/main/.../ExampleController.kt#handle
          - src/main/.../ExampleService.kt#sendTilBeslutter
    censusRefs:
      - smc.repository-write.example-service.kt.42.save
    sourceEvidence:
      - src/main/.../BehandlingService.kt#sendTilBeslutter
    preStateProof:
      kind: GUARD
      expression: behandling.status == UTREDES
      sourceLocation: src/main/.../BehandlingService.kt:39
      evidence: [src/main/.../BehandlingService.kt#sendTilBeslutter]
      coveredStates: [UTREDES]
    postStateProof:
      expression: behandling.status = FATTER_VEDTAK
      sourceLocation: src/main/.../BehandlingService.kt:42
      evidence: [src/main/.../BehandlingService.kt#sendTilBeslutter]
      provesState: FATTER_VEDTAK
    groundTruthDisposition:
      kind: INCLUDED
      reason: 源码直接约束具体初态、终态并持久化状态。
    behaviorOmissions: []
    reviewStatus: UNREVIEWED
```

要求：

1. `triggeringOperationRefs` 必须使用 `operations.yaml` 中存在的完整 ID。
2. `aggregateRef` 表示类型，`instanceRef` 表示当前 Scenario 中的实例角色。
3. 同一 Aggregate 的不同实例不得伪造成不同 Aggregate 类型。
4. `stateDimension` 区分 `status`、`activeStatus`、`decisionStatus` 等不同状态轴。
5. `INCLUDED` 必须具有不同且具体的 `stateBefore/stateAfter`。
6. 每个 `INCLUDED` Mutation 最终必须被 Behavior Transition 引用。
7. `EXCLUDED` 必须给出 `reasonCode`、`sourceFacts` 和基于源码的具体 `reason`，不能使用批量通用说明。
8. 每条 Mutation 必须用非空 `censusRefs` 连接独立候选；一个语义 Mutation 可吸收同一调用链的多个候选。
9. census 中每个候选最终都必须被至少一条 Mutation 裁决，遗漏数必须为零。
10. 每个 `triggeringOperationRefs` 必须有且只有一条同 ID 的 `operationReachability`；`callPath` 第一项与 Operation `sourceEvidence` 重合，最后一项与 Mutation `sourceEvidence` 重合，相邻 symbol 必须存在真实调用语法。字段名、命名参数、赋值或普通文本中的同名词不算调用。
11. 不得为了闭包把大量 Mutation 绑定到少数无关入口。确实没有入口路径时，使用 `NO_ENTRYPOINT_PATH`、空引用和空路径，并且只能 `EXCLUDED`；还必须填写 `noEntrypointProof.candidateEvidence/searchedOperationKinds/reason`，其中 `searchedOperationKinds` 精确覆盖 census 中实际出现的全部 Operation 类型。校验器会检查经 Service、Handler、Repository wrapper 等中间层形成的传递调用路径；直接或间接路径、重载歧义都会推翻“无入口”证明。证据不足时继续追链或标记 `UNRESOLVED`。
12. `INCLUDED` 必须填写结构化、可精确定位源码的 `preStateProof/postStateProof`，自由文本推导无效。无 guard 的覆盖赋值不得默认前态；只有源码证明有限状态域时才使用 `UNGUARDED_FINITE_DOMAIN`，并让同 `domainId` 的兄弟 Mutation 与显式排除值完整覆盖该域。
13. 每条 Mutation 都声明 `behaviorOmissions`。若它可由某 Behavior 的触发 Operation 到达，则必须作为该 Behavior 的 `TRANSITION`，或以源码事实和受控 reasonCode 显式说明为何不进入该 Behavior；不能两者同时存在。
14. 使用 `REQUEST_VALUE_WITHOUT_PROVABLE_PRESTATE` 排除时必须填写 `preStateSearch.guardEvidence/queryEvidence/constructorEvidence/invariantEvidence/finiteDomainEvidence/callerEvidence/reason`。前六项都是显式列表，`callerEvidence` 非空。`find...Aktiv/Active`、带 `aktiv=true` 的查询后将同一实例置为 `false`，必须使用 `QUERY_RESULT` 建模 `ACTIVE → INACTIVE`；构造并保存新实体或新任务时使用 `NON_EXISTENT → CREATED/PERSISTED` 与 `CONSTRUCTOR_DEFAULT`，不能排除为前态未知。
15. 只要 Mutation 为 `INCLUDED`，其 `triggeringOperationRefs` 对应 Operation 必须是 `DIRECT_BEHAVIOR` 或 `MERGED_INTO`；不能出现“Mutation 已进入 Behavior，但入口仍被排除”的跨文件矛盾。

两类结构化裁决的形状如下；没有省略时 `behaviorOmissions: []`：

```yaml
noEntrypointProof:
  candidateEvidence: [src/main/.../DetachedWriter.kt#write]
  searchedOperationKinds: [HTTP, KAFKA, SCHEDULED_TASK]
  reason: 逐个检查上述入口后，没有发现对 write 的直接或间接可达路径。
preStateSearch:
  guardEvidence: []
  queryEvidence: [src/main/.../Repository.kt#findById]
  constructorEvidence: []
  invariantEvidence: []
  finiteDomainEvidence: []
  callerEvidence: [src/main/.../ExampleService.kt#update]
  reason: 已检查查询、写入所在方法及可达调用者，仍无法把前态收敛为具体有限状态。
behaviorOmissions:
  - behaviorRef: gt.familie-ba-sak.example
    operationRefs: [op.example]
    reasonCode: OUTSIDE_BEHAVIOR_BOUNDARY
    sourceFacts:
      - 该写入发生在明确异步边界之后，不属于本 Behavior 的本次执行。
    reason: 当前 Behavior 在持久任务提交处结束，后续写入由独立入口触发。
    evidence: [src/main/.../DetachedWriter.kt#write]
```

`behaviorOmissions.reasonCode` 只能取 `TECHNICAL_OBSERVABILITY`、`AUTHORIZATION_OR_AUDIT_ONLY`、`DUPLICATE_ATOMIC_BOUNDARY`、`NON_BUSINESS_PERSISTENCE`、`ROLLED_BACK_BEFORE_OBSERVABLE_COMMIT`、`OUTSIDE_BEHAVIOR_BOUNDARY`。

State Mutation 裁决的 `reasonCode` 只能取：

```text
NON_BUSINESS_WRITE
ROLLED_BACK_BEFORE_OBSERVABLE_COMMIT
REQUEST_VALUE_WITHOUT_PROVABLE_PRESTATE
NO_PERSISTED_BUSINESS_STATE
DUPLICATE_MUTATION
REMOTE_AUTHORITY_ONLY
INSUFFICIENT_EVIDENCE
```

## 第三步：裁决 Outbound Interaction census

以独立 `census/outbound-interactions.yaml` 中的每个候选为分母，裁决 REST、GraphQL、RPC、Kafka、持久化任务和进程内事件边界。Wrapper call 与直接传输点可通过多个 `censusRefs` 收敛到同一个原子 Interaction。只描述调用方源码能证明的事实，不推断远端权威 Aggregate 状态。

每个 Interaction 使用：

```yaml
schemaVersion: "2.4"
projectRef: familie-ba-sak
annotationStatus: IN_PROGRESS
outboundInteractions:
  - id: oi-create-remote-record
    callerServiceRef: familie-ba-sak
    callerComponentRef: ExampleService
    localClientComponentRef: RemoteClient
    callerOperationRefs:
      - op.example
    callerReachabilityDisposition: PROVEN
    callerReachability:
      - operationRef: op.example
        callPath:
          - src/main/.../ExampleController.kt#handle
          - src/main/.../ExampleService.kt#execute
          - src/main/.../RemoteClient.kt#createRemoteRecord
    targetServiceRef: remote-service
    targetIdentityEvidence:
      - src/main/.../RemoteClient.kt#createRemoteRecord
    targetOperationHint: createRemoteRecord
    transport: REST
    operation: createRemoteRecord
    correlationDisposition: BOUND
    correlationBindings:
      - localField: behandling.id
        targetField: request.behandlingId
        semanticKey: behandlingId
        evidence: [src/main/.../ExampleService.kt#execute]
    locallyObservableResult:
      success: 调用方能够观察到的具体返回或确认。
      failure: 调用方能够观察到的异常、失败或重试结果。
      successEvidence: [src/main/.../RemoteClient.kt#createRemoteRecord]
      failureEvidence: [src/main/.../RemoteClient.kt#createRemoteRecord]
    remoteAuthorityTreatment: LOCAL_OBSERVATION_ONLY
    usageDisposition:
      kind: REFERENCED_BY_BEHAVIOR
      behaviorRefs: [gt.familie-ba-sak.example]
      reason: 该交互属于该 Behavior 的完整执行路径。
    censusRefs:
      - oic.local-client-call.example-service.kt.31.create-remote-record
      - oic.direct-remote-call.remote-client.kt.24.post-for-entity
    sourceEvidence:
      - src/main/.../RemoteClient.kt#createRemoteRecord
    behaviorOmissions: []
    reviewStatus: UNREVIEWED
```

禁止填写类似“person、actor、case、task 中的某一个字段”这种泛化描述。源码存在具体字段时必须写具体字段，并在每条绑定的 `evidence` 中证明本地字段如何赋给目标请求/消息/任务字段；仅名称相似不算 binding。源码没有显式绑定时使用：

```yaml
correlationDisposition: NO_EXPLICIT_BINDING
correlationBindings: []
correlationAbsenceProof:
  inspectedRequestEvidence: [src/main/.../RemoteClient.kt#createRemoteRecord]
  reason: 已检查该方法构造的请求字段，源码没有显式业务关联键。
```

一个 Interaction 只能表示一个具体远端命令、查询、事件类型或持久任务类型。禁止使用：

```text
read or update journal post
query or mutate task
reconcile, implement, or read status
```

多个 `callerOperationRefs` 只有在源码证明它们调用同一个客户端方法和同一个远端语义操作时才可共享 Interaction，并必须添加：

```yaml
callerConvergence:
  kind: SAME_CLIENT_OPERATION
  sharedEvidence:
    - src/main/.../RemoteClient.kt#createRemoteRecord
  reason: 多个入口最终调用同一个 createRemoteRecord 客户端方法。
```

若声明 `callerConvergence`，每条 `callerReachability.callPath` 必须实际经过至少一个 `sharedEvidence`，不能只在理由中声称收敛。

Interaction ID 必须使用稳定语义，禁止 `oi-001` 等顺序编号。`localClientComponentRef` 不能是 `this`；`targetServiceRef` 禁止 `this-remote-authority` 或任何按本地类名自动拼接的 `*-remote-authority`，必须由 `targetIdentityEvidence` 证明。REST、GraphQL、RPC 的 `operation` 不能填 `postForEntity`、`exchange` 等底层传输 API；同一语义调用的 wrapper 和直接传输候选应收敛到一个 Interaction 的多个 `censusRefs`。`PERSISTENT_TASK` 必须额外声明一个具体 `taskType`，`operation` 必须表达该任务类型而不是 `save/persist/createTask`。

`locallyObservableResult.success/failure` 必须描述调用方实际观察到的具体响应、确认、异常或重试状态，并分别提供 `successEvidence/failureEvidence`。不得复制统一生成模板，尤其禁止“returns normally to the local caller”和“propagates or handles a call failure locally”。

每个 `callerOperationRefs` 必须有且只有一条同 ID 的 `callerReachability`。`callPath` 第一项必须与 Operation `sourceEvidence` 重合，最后一项必须与 Interaction `sourceEvidence` 重合，前一个 symbol 的源码体必须以真实调用语法调用下一个 symbol；命名参数、字段和赋值中的同名词不算调用。禁止只因为它们位于同一 Controller、同一 Client 或使用相同 DTO，就把 Interaction 绑定给 Operation。

Wrapper 调用和直接 HTTP/Kafka/RPC 传输点属于同一个语义远端操作时，用同一个 Interaction 的多个 `censusRefs` 收敛，并在 `sourceEvidence` 中保留真实客户端方法。不能把直接传输点单独绑定到不相关入口。确实没有入口可达路径时使用 `callerReachabilityDisposition: NO_ENTRYPOINT_PATH`、空调用者列表和空路径，且只能 `SUPPORTING_ONLY` 或 `EXCLUDED`；必须同时提供结构化 `noEntrypointProof`，直接或传递调用路径都会推翻该结论。

每个 outbound census 候选只能由一个 Interaction 认领；相同 transport、target、operation、taskType 的语义 Interaction 只能有一个。Klage、Oppdrag、Journalføring、Kafka 响应和 Gosys Oppgave 均要从业务 wrapper 追到真实 transport 再合并，不能按类名或 DTO 名猜测。

每条 Interaction 都声明 `behaviorOmissions`。凡是从某 Behavior 的触发 Operation 可达的 Interaction，必须成为该 Behavior 的 `INTERACTION`、`CREATE_TASK` 或 `PUBLISH_EVENT` 步骤，或者提供按 `behaviorRef`、精确 `operationRefs` 和源码证据组织的显式省略裁决。不得把步骤、`effectRefs` 和 `usageDisposition` 同时删除来隐藏可达外部效果。

`callerServiceRef` 是当前可部署服务；`callerComponentRef` 是发起调用的本地组件；`localClientComponentRef` 是本地 Client、Producer 或 TaskRepository 包装器；`targetServiceRef` 必须是远端可部署服务、主题权威方或持久任务队列，不能填写本地 `*Service`/`*Client` 类名。任何持久化 outbox、scheduler row 或任务表记录只要跨越异步边界，都必须建模为 `transport: PERSISTENT_TASK`。每个 census 候选最终必须被至少一个 Interaction 裁决。

## 第四步：构造完整 Behavior 与 Scenario

以 Operation 入口为起点跟踪完整调用路径，直到本次调用的可观察终点或明确异步边界。进入另一个本地 Service、Step 或 Handler 后仍需继续跟踪。Kotlin 调用图必须结合接收者类型与参数签名解析重载，继续穿过接口实现和扩展函数，并识别 `apply/also/let/run` 内的隐式接收者；方法同名只能作为候选，不能单独证明调用边。

Task 入口必须分别分析 `doTask` 与 `onCompletion`。尤其逐项核对 `BehandleFødselshendelseTask`、`IverksettMotOppdragTask`、`JournalførVedtaksbrevTask`、`FerdigstillBehandlingTask`、`HenleggBehandlingTask` 的 handler、完成回调、后继任务和外部效果。

必须主动枚举：

```text
正常成功路径
条件分支产生的备选路径
自动执行和人工执行路径
源码明确抛出的业务失败路径
事务回滚路径
存在已提交副作用的部分失败路径
重试、恢复或补偿路径
批处理中的逐项路径
```

### 先建立源码分支账本

写 Behavior 之前，先为入口以及同步调用链中影响业务结果的 `if/else`、`when`、提前返回和业务异常建立 `branchCoverage`。每条分支必须映射到 Scenario、Scenario Template，或者使用具体证据排除：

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
    effectRefs:
      stateMutationRefs: [sm-fagsak-create]
      interactionRefs: []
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
    effectRefs:
      stateMutationRefs: []
      interactionRefs: []
    disposition: SCENARIO
    scenarioRefs: [return-existing-case]
    evidence: [src/main/.../FagsakService.kt#hentEllerOpprettFagsak]
```

必须满足：

```text
源码已识别分支 = 已映射 Scenario/Template 的分支 + 有具体理由的排除分支
```

`sourceCondition` 必须是结构化源码锚点，`kind` 取 `PREDICATE`、`ELSE`、`EARLY_RETURN`、`THROW` 或 `UNCONDITIONAL`。`expression` 必须能够在 `sourceLocation` 指定的源码行范围内找到，只允许忽略空白；禁止写 `scenario arm ...`、`guard arm ...`、`branch arm ...`、Scenario ID 或自然语言标题。源码若在同一位置真实包含 `A || B`、`A or B` 等复合谓词，应保留完整表达式；仅当条件位于不同源码位置时拆成不同账本项。没有分支的单一路径用 `UNCONDITIONAL`，并引用真实调用、赋值或返回语句。`expectedInitialState` 必须覆盖该账本项引用的直接或展开 Scenario 的全部初态；不同初态或不同失败原因必须拆成不同 Scenario，不能共享一个笼统 FAILURE。

`effectRefs.stateMutationRefs` 和 `effectRefs.interactionRefs` 必须与该账本项引用的 Scenario/Template 展开后实际步骤中的效果集合完全一致。写账本时必须从该分支可达的 Mutation census 和 Interaction census 反查，不能根据已经写出的 Scenario 反向填空，否则仍会遗漏调用链中的次要状态轴、任务创建或外部调用。

Behavior 文件示例：

```yaml
schemaVersion: "2.4"
projectRef: familie-ba-sak
annotationStatus: IN_PROGRESS
behavior:
  id: gt.familie-ba-sak.example
  projectRef: familie-ba-sak
  name: Example behavior
  goal: 源码支持的业务目标
  triggers:
    - operationRef: op.example
      role: PRIMARY
      evidence:
        - src/main/.../ExampleController.kt#handle
  scenarios:
    - id: main
      kind: MAIN
      stateBindings:
        treatment:
          aggregateRef: Behandling
          instanceRef: currentTreatment
          stateDimension: status
      initialState:
        treatment: UTREDES
      steps:
        - id: change-status
          kind: TRANSITION
          stateRef: treatment
          stateMutationRef: sm-example
          from: UTREDES
          to: FATTER_VEDTAK
          evidence:
            - src/main/.../BehandlingService.kt#sendTilBeslutter
        - id: notify
          kind: INTERACTION
          interactionRef: oi-example
          evidence:
            - src/main/.../RemoteClient.kt#createRemoteRecord
      finalState:
        treatment: FATTER_VEDTAK
      outcome:
        kind: SUCCESS
        commitDisposition: COMMITTED
        evidence:
          - src/main/.../ExampleService.kt#execute
      evidence:
        - src/main/.../ExampleService.kt#execute
  branchCoverage:
    - id: default-success
      condition: validation succeeds
      sourceCondition:
        kind: PREDICATE
        expression: validationResult.isSuccess
        sourceLocation: src/main/.../ExampleService.kt:52
      expectedInitialState:
        treatment: UTREDES
      effectRefs:
        stateMutationRefs: [sm-example]
        interactionRefs: [oi-example]
      disposition: SCENARIO
      scenarioRefs: [main]
      evidence:
        - src/main/.../ExampleService.kt#execute
  evidence:
    - src/main/.../ExampleController.kt#handle
  review:
    status: UNREVIEWED
    contaminationStatus: CLEAN
```

当多个 Operation 执行完全相同的业务状态链时，将它们放入同一个 `triggers` 列表，使用一个 `PRIMARY` 和若干 `ALTERNATIVE_ENTRYPOINT`；不得复制整套 Scenario。只有入口的分支、状态链或结果不同才拆成不同 Behavior。

### 状态连续性硬约束

按同一个 Scenario 中的同一个 `stateRef` 检查：

```text
第一条 Transition.from == initialState[stateRef]
下一条 Transition.from == 前一条同 stateRef Transition.to
finalState[stateRef] == 最后一条 Transition.to
```

`stateRef` 通过 `stateBindings` 唯一对应：

```text
aggregateRef + instanceRef + stateDimension
```

严禁使用：

```text
ANY
UNKNOWN
UNSPECIFIED
SOURCE_DEPENDENT
SOURCE_CONSTRAINED
通配符状态
```

如果同一入口允许多个具体初态，拆分成多个 Scenario。

如果路径只因有限的具体状态取值而重复，且每个笛卡尔组合都由源码允许并共享相同的 Interaction/evidence 映射，使用 `scenarioTemplates.parameters`。模板不得包含 `ANY`，校验器将在内存中展开全部组合并逐条检查状态连续性：

```yaml
scenarioTemplates:
  - id: result-variants
    parameters:
      previousResult:
        values: [INNVILGET, AVSLÅTT, IKKE_VURDERT]
      targetResult:
        values: [HENLAGT_SØKNAD_TRUKKET, HENLAGT_FEILAKTIG_OPPRETTET]
    scenario:
      id: "shelve-{targetResult}-from-{previousResult}"
      # 其余字段遵循普通 Scenario 格式。
```

如果任务类型、Interaction、目标操作或 evidence 是一一对应关系，改用 `scenarioTemplates.cases`，禁止用笛卡尔积生成不存在的组合：

```yaml
scenarioTemplates:
  - id: approved-next-task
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
      # interactionRef: "{interactionRef}"，evidence: ["{taskEvidence}"]
```

一个模板只能包含 `parameters` 或 `cases` 之一。每个 case 的键集合必须相同、`caseId` 必须唯一。展开后，Behavior Interaction 步骤的 evidence 必须与引用 Interaction 的 `sourceEvidence` 至少有一项完全相同。

### 自动继续执行不得截断

如果入口在某个源码条件下自动调用下一业务步骤，则该 Scenario 必须继续到真实终点。例如：

```text
Behandling:
UTREDES → FATTER_VEDTAK → IVERKSETTER_VEDTAK

Totrinnskontroll:
NON_EXISTENT → PENDING → APPROVED
```

不能只记录前半段并把后半段错误地当作另一个外部 Operation。

### 无 Transition 的 FAILURE

Behavior 整体至少有一个 Scenario 包含 Transition，但 FAILURE Scenario 可以没有 Transition。此时必须满足：

```yaml
kind: FAILURE
initialState:
  treatment: AVSLUTTET
steps:
  - id: reject-closed-treatment
    kind: VALIDATE
    evidence: [src/main/.../Service.kt#execute]
finalState:
  treatment: AVSLUTTET
outcome:
  kind: BUSINESS_FAILURE
  commitDisposition: ROLLED_BACK
  evidence: [src/main/.../Service.kt#execute]
```

如果事务抛错并回滚，不能把已回滚的中间写入记录为 Transition。如果业务拒绝结果本身已持久化，保留 Transition，并使用 `BUSINESS_FAILURE + COMMITTED`；若没有 Transition，`BUSINESS_FAILURE` 只能使用 `NO_CHANGE` 或 `ROLLED_BACK`。只有部分效果已提交而其余效果失败时才使用 `PARTIAL_FAILURE + PARTIAL_COMMIT`。

### 成功但无状态变化的 Scenario

“对象已存在直接返回”和“幂等请求已经完成”可以作为无 Transition 的成功路径：

```yaml
kind: ALTERNATIVE
initialState:
  caseState: OPPRETTET
steps:
  - id: return-existing-case
    kind: RETURN
    evidence: [src/main/.../FagsakService.kt#hentEllerOpprettFagsak]
finalState:
  caseState: OPPRETTET
outcome:
  kind: SUCCESS
  commitDisposition: NO_CHANGE
  evidence: [src/main/.../FagsakService.kt#hentEllerOpprettFagsak]
```

此时 `initialState` 必须等于 `finalState`，`kind` 必须是 `MAIN` 或 `ALTERNATIVE`，`outcome.kind` 必须是 `SUCCESS` 或 `ACCEPTED`，并至少包含一个 `RETURN`、`DECISION` 或 `INTERACTION`。Behavior 整体仍必须至少包含一条真实 Transition。

### 完成初稿前的高风险语义审计

对每个 Behavior 必须从源码反向执行以下审计，不能只检查 YAML 自洽：

1. **覆盖赋值前态**：遇到 `entity.state = value` 且没有同方法 guard 限制前态时，查找枚举、构造器、Repository 查询和所有调用者，枚举全部可达前态；不得默认使用常见值。特别识别 active/aktiv 查询证明的活动前态，以及新对象构造证明的 `NON_EXISTENT` 前态。
2. **同方法其他状态轴**：检查状态、当前步骤、active 标志、关联实体生命周期、任务状态、迁移日期、检查点等所有写入；不能只建模最醒目的 status。
3. **下游与 post-validation 失败**：继续跟踪事务内的后续查询、校验和 `postValider`；为每个源码可证明的异常点建立独立 FAILURE，并判断是 `ROLLED_BACK` 还是 `PARTIAL_COMMIT`。
4. **条件任务与消息**：对“只有某条件才创建任务/发布事件”的逻辑，同时建立创建与不创建的成功分支。
5. **外部调用完整性**：信件、任务完成、解除任务归属、远端状态查询等只要在完整业务路径中发生，就进入 Interaction 和 Scenario；不能因为主状态链已存在而省略。
6. **任务、调度与非生产入口**：逐个检查 TaskHandler、Scheduler、Kafka consumer，以及 TestVerktøy、internal/dev/preprod 入口。生产异步入口若产生相同状态链，合并为 Alternative Entry Point；非生产入口默认 TECHNICAL_ONLY，只有源码证明复用同一生产状态链时才可合并，不能仅因创建测试任务建立独立 Behavior。
7. **Interaction 收敛**：对 wrapper 候选和直接传输候选执行调用链对账，确认它们是否属于同一原子远端操作；禁止把 Client 中的直接调用批量绑定到同一个无关 Controller。
8. **分支账本反查**：以该 Operation 可达的 Mutation/Interaction census 候选为分母，对照每条 `effectRefs`，确认没有因先写 Scenario 再补账本而漏项。
9. **Behavior 效果闭包**：对每个触发 Operation，枚举所有已证明可达的 Mutation 与 Interaction；逐个确认它们进入对应 Behavior 步骤，或具有结构化 `behaviorOmissions`。仅同时删除步骤、`effectRefs` 和 usage 声明不能算作排除。
10. **无入口反证**：逐个复核 `NO_ENTRYPOINT_PATH` 的候选证据、已搜索入口类型和源码调用图；存在直接或经 Service、Handler、Repository wrapper 的传递路径时必须重新追踪。
11. **排除路径终点**：逐个检查非读 `EXCLUDED` Operation 的路径是否在权限、leader、参数校验或第一次技术调用处提前终止；若源码后续仍有可观察效果，继续追踪到真实终点。
12. **Interaction 真实性**：检查语义 ID、真实本地客户端、目标身份及证据、结果证据、关联缺失证明和单一任务类型；禁止顺序 ID、`this`、`*-remote-authority`、统一结果模板和通用 `save` 任务。

## 第五步：交叉复核闭包

写完初稿后逐项检查：

1. `operations.yaml` 的 Operation ID 集合与 census 完全一致。
2. 每个 Behavior trigger 都引用存在的 Operation。
3. 每个 `BEHAVIOR_TRIGGER` 都具有非 `UNRESOLVED` 的 `behaviorDisposition`。
4. 每个 State Mutation 的 `triggeringOperationRefs` 都存在。
5. State Mutation census 的每个候选都被 `censusRefs` 裁决，且每个 `censusRefs` 都存在。
6. 每个 `INCLUDED` Mutation 都被至少一个 Transition 引用。
7. Transition 的绑定、`from/to` 与 Mutation 完全一致。
8. Outbound Interaction census 的每个候选都被 `censusRefs` 裁决。
9. 每个 Behavior 中使用的 Interaction 都存在，步骤 evidence 与 Interaction sourceEvidence 匹配。
10. `REFERENCED_BY_BEHAVIOR` 声明与实际引用 Behavior 集合完全一致。
11. 每个 Scenario 的每条状态链连续。
12. 源码中能够证明的业务失败、自动路径、恢复路径均有明确处置。
13. 所有 evidence 文件和 symbol 均存在。
14. 没有引用禁止内容。
15. 每个源码分支都在 `branchCoverage` 中映射或具体排除；复合条件能在同一 `sourceLocation` 找到完整表达式，位于不同位置的独立条件已拆分。
16. 没有通用排除理由；归一化批量模板、理由集中度和复制的可观察结果警告均已逐条人工复核。
17. 每个 Interaction 只表达一个具体远端操作，远端服务与本地包装组件已区分。
18. 没有跨 Behavior 完全重复的 Scenario 体。
19. 每个 `sourceCondition.expression` 都能在 `sourceLocation` 精确定位，不含 `scenario arm`、`guard arm` 等占位文本。
20. 每个 Mutation 的 Operation 引用都有首尾和相邻边可验证的 `operationReachability.callPath`。
21. 每个 Interaction 的调用者引用都有首尾和相邻边可验证的 `callerReachability.callPath`。
22. 每条 Branch 的 `effectRefs` 与引用 Scenario/Template 的实际 Mutation、Interaction 集合完全一致。
23. 每个 Outcome 都声明与 Transition/外部副作用一致的 `commitDisposition` 和直接证据。
24. 每个 INCLUDED Mutation 都有结构化 `preStateProof/postStateProof`；同一有限域中的前态与显式排除完整闭包。
25. 每个 `NO_ENTRYPOINT_PATH` 都有结构化证明，且不存在入口到候选 symbol 的直接或传递源码路径矛盾。
26. 每个 Operation 可达效果都进入相应 Behavior，或具有源码支持且 Operation 集合精确的 `behaviorOmissions`。
27. 多入口 Interaction 的每条调用路径都经过 `callerConvergence.sharedEvidence`。
28. Operation 的 classification、businessStateChange、disposition 和 reasonCode 相互一致；reasonCode 集中度只作为复核警告，不作为比例型硬错误。
29. 每个 `REQUEST_VALUE_WITHOUT_PROVABLE_PRESTATE` 排除都有完整 `preStateSearch`，active/current 查询和新对象构造没有被误排除。
30. 每个 INCLUDED Mutation 的触发 Operation 都是 `DIRECT_BEHAVIOR` 或 `MERGED_INTO`。
31. 每个 Interaction 都使用语义 ID、真实 `localClientComponentRef`、源码证明的 `targetServiceRef/targetIdentityEvidence`。
32. 每个 `locallyObservableResult` 都有具体 success/failure 及各自证据；不存在统一结果模板。
33. 每个 `NO_EXPLICIT_BINDING` 都有 `correlationAbsenceProof`；每个 `PERSISTENT_TASK` 只表达一个具体 `taskType`。
34. 非生产入口没有独立制造生产 Business Behavior；所有 review warnings 已处理到 0。

## 第六步：运行目录级校验

标注过程中可运行：

```bash
python3 ground-truth/tools/validate_ground_truth.py \
  ground-truth/projects/familie-ba-sak/annotations/annotator-a-v6 \
  --allow-unresolved
```

准备完成时必须运行严格校验：

```bash
python3 ground-truth/tools/validate_ground_truth.py \
  ground-truth/projects/familie-ba-sak/annotations/annotator-a-v6 \
  --fail-on-warnings
```

严格校验有任何错误或警告时继续读取源码、修正标注并重新校验，不得将错误/警告解释为可以忽略，不得手工把统计数字改成零。不要通过删除校验规则清除警告；逐组回到源码核验同质性并修正语义或具体说明。

严格校验通过后，再使用校验器生成报告：

```bash
python3 ground-truth/tools/validate_ground_truth.py \
  ground-truth/projects/familie-ba-sak/annotations/annotator-a-v6 \
  --write-reports \
  --fail-on-warnings
```

如果当前环境要求记录文件修改，在生成 `coverage-assessment.yaml` 和 `validation-report.md` 前后遵守该环境的文件修改记录规则。

## 完成条件

只有满足以下条件才报告 Annotator A v6 初稿完成：

```text
目录级严格校验通过
Operation census 差异为 0
State Mutation census 未处置候选为 0
Outbound Interaction census 未处置候选为 0
所有跨文件引用错误为 0
所有未决处置为 0
所有状态连续性错误为 0
所有证据错误为 0
所有分支账本闭包错误为 0
所有通用排除理由错误为 0
所有 review warning 为 0
所有非原子 Interaction 错误为 0
所有 Interaction evidence 关联错误为 0
所有无法在单一源码位置锚定的合并条件错误为 0
所有占位或无法源码锚定的 sourceCondition 错误为 0
所有 Mutation Operation 可达路径错误为 0
所有 Interaction caller 可达路径错误为 0
所有分支 effectRefs 不一致错误为 0
所有 Outcome commitDisposition 错误为 0
所有 Operation 分类/处置一致性错误为 0
排除 reasonCode 单一化警告为 0；若源码确实同质且该警告无法在不歪曲事实的前提下清零，保持 IN_PROGRESS 并明确报告需独立人工裁决
所有结构化前态/后态证明错误为 0
所有 NO_ENTRYPOINT_PATH 证明错误为 0
所有 REQUEST_VALUE_WITHOUT_PROVABLE_PRESTATE 的 preStateSearch 错误为 0
所有 active/current 查询与新对象构造前态误排除为 0
所有 Interaction 语义 ID、目标身份和结果证据错误为 0
所有 NO_EXPLICIT_BINDING 缺失反证为 0
所有 PERSISTENT_TASK 任务类型原子性错误为 0
所有 Operation 可达效果的 Behavior 闭包错误为 0
所有自动、失败、恢复分支已依据源码处置
annotationStatus 更新为 ANNOTATOR_A_UNREVIEWED_COMPLETE
Behavior review.status 保持 UNREVIEWED，不得自行标记 VERIFIED 或 GOLD
```

最终只汇报生成目录、机器计算的覆盖统计、严格校验结果和需要独立复核的事项。独立复核者填写 `reviewedBy` 与 `reviewEvidence` 后才能改为 `VERIFIED`；至少两名隔离复核者完成裁决后才能改为 `GOLD`。不要与待评价 Business Behavior 输出进行比较。
