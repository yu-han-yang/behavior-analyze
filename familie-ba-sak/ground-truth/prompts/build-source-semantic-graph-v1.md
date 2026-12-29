# Source Semantic Graph V1 试点建设完整提示词

将本提示词原样复制到一个全新 Codex 对话中执行。请使用当前项目目录直接工作，不要创建新 worktree，因为本任务依赖尚未提交但已存在于当前目录中的 Ground Truth 基础设施文件。

## 一、项目参数

```text
PROJECT_ROOT=/Users/yangyuhan/behavior-analyze/familie-ba-sak
PROJECT_ID=familie-ba-sak
SOURCE_ROOT=/Users/yangyuhan/behavior-analyze/familie-ba-sak/src
REVIEW_SUMMARY=/Users/yangyuhan/behavior-analyze/familie-ba-sak/ground-truth/reviews/calibration-v2-independent-review-summary.md
PILOT_OUTPUT=/Users/yangyuhan/behavior-analyze/familie-ba-sak/ground-truth/projects/familie-ba-sak/source-oracle-v1-pilot
```

## 二、任务目标

请基于当前 `src/` 建设 `Source Semantic Graph V1`，形成独立于 Business Behavior 标注的“源码语义事实层”，并只对三个代表性流程完成范围受控的试点事实建模与验证。

本轮解决的问题是：让后续 Source Fact Card、Scenario 和 Business Behavior 引用一个共享、可追溯、可反证的源码事实图，而不是由每个 Scenario 分别复制调用链并自行声明状态、事务和 Interaction。

本轮不是生成 Business Behavior Ground Truth，也不是生成 V8。最终产物只能标记为：

```text
PENDING_INDEPENDENT_REVIEW
```

即使所有自动化测试通过，也不能标记为 `INDEPENDENTLY_VERIFIED` 或宣布可生成 V8。

## 三、背景结论

开始前完整读取：

```text
ground-truth/reviews/calibration-v2-independent-review-summary.md
```

必须接受以下审查结论作为本轮约束：

1. `calibration-v2` 已被独立审查拒绝，不能用于生成 V8。
2. 当前 execution graph 是 Scenario 级复制链，不是共享源码控制流图。
3. 当前 transaction segment 退化为“一节点一段”。
4. read 与 write 之间没有建立可验证的前态证明。
5. 同一源码 Interaction 因 Scenario 不同被重复建模。
6. 当前 Validator 主要验证文档内部自洽，未形成源码到标注的反向闭包。
7. `Review Queue = 0` 不代表没有未知事实。
8. 当前生命周期状态不能阻止未独立审查的内容被标为 `SOURCE_VERIFIED`。

不得通过局部修改现有 106 个 Scenario 来规避这些问题。

## 四、严格隔离与保护要求

### 允许读取

```text
PROJECT_ROOT/src/
PROJECT_ROOT/build.gradle.kts
PROJECT_ROOT/settings.gradle.kts
PROJECT_ROOT/ground-truth/ground-truth-scope.yaml
PROJECT_ROOT/ground-truth/spec/source-fact-card-format-v2.yaml
PROJECT_ROOT/ground-truth/spec/source-fact-card-v2-design.md
PROJECT_ROOT/ground-truth/tools/source_analysis.py
PROJECT_ROOT/ground-truth/tools/validate_source_fact_cards_v2.py
PROJECT_ROOT/ground-truth/tools/tests/test_source_fact_cards_v2.py
PROJECT_ROOT/ground-truth/projects/PROJECT_ID/calibration-v2/
PROJECT_ROOT/ground-truth/reviews/calibration-v2-independent-review-summary.md
```

读取 `calibration-v2` 仅用于复现缺陷和建立负向回归，不能把其中声明的状态、分支、事务、Interaction 或 Scenario 当作源码事实。

### 禁止读取或使用

```text
任何 Business Behavior 提取 Skill，包括 extract-business-behavior-dsl
任何待评价 Skill 的脚本、提示词、references、示例或输出
PROJECT_ROOT/business-behavior/
PROJECT_ROOT/ground-truth/projects/PROJECT_ID/annotations/
历史 V1-V7 Ground Truth 标注及其审查结论
任何待评价系统生成的 DSL、Behavior、Aggregate 或 Interaction
```

如果当前对话已经读取过上述禁止内容，立即停止并报告 `CONTAMINATED`，不要生成可进入后续 Ground Truth 流程的产物。

### 禁改项

```text
PROJECT_ROOT/src/
PROJECT_ROOT/ground-truth/projects/PROJECT_ID/calibration-v2/
PROJECT_ROOT/ground-truth/projects/PROJECT_ID/annotations/
现有 V1/V2 Schema、Validator 和测试
```

所有新设计使用 V1 Source Semantic Graph 的独立、版本化文件，不能覆盖现有文件。不要执行 Git commit。

开始工作前记录全部禁改项的 SHA-256；结束前重新计算并证明未改变。

## 五、试点范围

只覆盖以下三个源码流程及其为证明行为所必需的传递调用路径：

### Pilot A：同步 HTTP 写流程

```text
src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/BehandlingController.kt#opprettBehandling
```

至少调查：

- Controller 到 Service、Repository 和后继处理的真实同步调用链。
- 新 `Behandling`、`Vedtak` 以及可能存在的旧实例或后继 Task。
- 构造默认值、查询结果、guard 与写入之间的前态和终态证明。
- 同一 Aggregate 类型不同实例的身份区分。
- `@Transactional` 的传播边界、提交点与异常回滚。
- 每个真实分支条件以及成功、业务拒绝、技术失败路径。

### Pilot B：循环与恢复流程

```text
src/main/kotlin/no/nav/familie/ba/sak/task/JournalførVedtaksbrevTask.kt#doTask
```

至少调查：

- Task payload 到 service/client 的调用链。
- 收件人或文档循环的真实结构、zero/first/middle/last item 语义。
- Journal 请求、409 恢复和查询已有 Journalpost 的真实 endpoint、请求用途及结果关联。
- 是“全部 journal 后统一创建 Tasks”还是逐项交错，必须以源码顺序为准。
- 循环中间失败前已经完成的外部效果和本地效果。
- 后继 Task 创建以及 `doTask`、框架完成语义之间的因果关系。

### Pilot C：跨服务部分成功流程

```text
src/main/kotlin/no/nav/familie/ba/sak/task/OpprettOppgaveTask.kt#doTask
```

至少调查：

- Task payload、远程创建 Oppgave、本地保存 `DbOppgave` 的顺序。
- 远程请求与返回 `oppgaveId`、本地关联记录之间的 correlation/value-flow。
- 远程失败、本地保存失败、重试和重复远程创建风险。
- 可由源码证明的幂等保护；无法证明时进入 Review Queue，不能写成已保证。
- 远程成功、本地失败的部分成功状态及事务边界。

不得为了满足数量要求扩展到全项目，也不得将这三个流程之外的候选宣称为已覆盖。

## 六、Source Semantic Graph 必须表达的事实

### 6.1 稳定身份

所有事实 ID 必须由源码身份产生，不能包含 Scenario ID、Behavior ID 或枚举顺序。推荐归一化身份：

```text
relativeSourcePath + enclosingSymbol + sourceRange + semanticRole
```

源码移动可能改变 ID 可以接受；同一源码调用点被多个路径引用时必须保持同一 ID。

### 6.2 Operation 级共享执行图

每个 Operation Root 只允许有一张共享执行图。Scenario 或路径分区只能通过 `nodeRefs`、`edgeRefs` 引用共享图。

节点至少支持：

```text
ENTRY
VALIDATE
READ
LOCAL_CALL
SERVICE_CALL
COMPUTE
WRITE
INTERACTION
EVENT_PUBLISH
EVENT_LISTENER
TASK_CREATE
TASK_DO
TASK_COMPLETION
CATCH
RETURN
THROW
```

边至少区分：

```text
SEQUENTIAL
TRUE_BRANCH
FALSE_BRANCH
EXCEPTION
LOOP_ENTER
LOOP_NEXT
LOOP_EXIT
CALL
RETURN
ASYNC_CONTINUATION
```

分支边必须引用具体 `conditionRef`。不得用无条件线性边代替真实 if/when/Elvis/异常/early-return 分支。

调用必须区分：

- 同步本地调用与返回。
- Spring 本地事件发布及 listener continuation。
- Task 创建、Task 执行与框架 callback。
- 真正跨进程的 HTTP、RPC、Kafka 或其他 transport。

`synchronousContinuationRefs` 不能为空只是症状；正确要求是每个同步调用节点都能关联真实 callee 入口和返回 continuation，或者显式标记为 `UNRESOLVED`。

### 6.3 分支条件

每个 condition 必须包含：

```yaml
expression: 源码中的条件或忠实归一化表达式
sourceLocation: 精确到相对路径和行号/符号
valueDependencies: 条件依赖的参数、读取结果或局部计算
outgoingEdgeRefs: 对应的 true/false/exception/loop 边
proofStatus: SOURCE_PROVEN | FRAMEWORK_PROVEN | UNRESOLVED
```

不能把 Scenario 名称、Outcome 名称或人工总结当作分支证据。

### 6.4 Aggregate、实例和状态事实

Aggregate identity 必须来自实体主键、业务键、Repository 查询条件或 Task payload 关联。不得将状态、时间戳或其他可变字段作为稳定 identity。

同一类型的不同实例使用 `instanceRole` 区分，例如：

```text
newTreatment
previousActiveTreatment
newDecision
createdTask
```

新对象创建使用明确的 presence/lifecycle 状态：

```text
NON_EXISTENT -> CREATED/PERSISTED
```

不能用 `UTREDES -> UTREDES` 表示一个新 `Behandling` 的创建。

动态值必须表示为 value-flow，例如：

```text
request.årsak -> behandling.resultat
repositoryResult.status -> transition.from
remoteResponse.oppgaveId -> DbOppgave.oppgaveId
```

禁止使用 `CURRENT_*`、`REQUESTED_*`、`CONCRETE_*`、`*_OR_*` 等无法绑定源码值的占位状态。

### 6.5 Read、Write 和前态证明

每个 write 或 transition 必须链接至少一种前态证明：

```text
QUERY_RESULT
GUARD
CONSTRUCTOR_DEFAULT
FINITE_DOMAIN
PREVIOUS_WRITE_IN_SAME_PATH
FRAMEWORK_CONTRACT
```

每条 read 必须说明它产生了哪些实例、字段或前态事实；没有消费者时不能伪造 `producesPreStateFor`。

每条 transition 必须满足：

1. `initialState` 来自 read、guard、constructor 或已证明的上一写入。
2. 第一条 `from` 等于 initial state。
3. 同一 `aggregateRef + instanceRole + stateDimension` 上，后一条 `from` 等于前一条 `to`。
4. final state 等于最后一条 `to`。
5. 不同实例和不同 state dimension 不得串链。
6. 每个值可追溯到源码常量、枚举、布尔值、构造默认值或显式 value-flow。

无法证明前态时必须进入 Review Queue，不能通过复制 `from/to` 让链条形式连续。

### 6.6 事务事实

事务 region 以真实边界建模，不以单个节点默认切分。每个 region 至少包含：

```yaml
kind: REQUIRED | REQUIRES_NEW | TASK_FRAMEWORK | NON_TRANSACTIONAL | UNKNOWN
entryNodeRef: ...
exitNodeRefs: [...]
nodeRefs: [...]
propagation: ...
rollbackOn: [...]
noRollbackOn: [...]
commitEvidence: [...]
rollbackEvidence: [...]
sourceEvidence: [...]
proofStatus: SOURCE_PROVEN | FRAMEWORK_PROVEN | UNRESOLVED
```

要求：

- 一个事务通常可以覆盖多个节点；如果所有 region 都只有一个节点，Validator 必须报错或要求逐项证明。
- return、throw 不是事务类型。
- 远程调用通常不随本地事务回滚，必须单独表达 external effect durability。
- `rollbackScope` 的 Schema 类型和 Validator 实现必须一致。
- Task 框架的提交、重试和 `onCompletion` 无法从当前源码证明时，使用 `UNKNOWN/UNRESOLVED` 并加入 Review Queue。

### 6.7 原子 Interaction

一个 Interaction 表示一个真实边界调用点，而不是一个 Scenario 中的一次复制。稳定身份至少由下列事实组成：

```text
caller source callsite
local client component
transport
target service/topic
target operation/endpoint
purpose
```

每个 Interaction 至少记录：

- caller node 和源码位置。
- 本地 client 类。
- target service/topic 的配置或类型证据。
- endpoint/topic/operation。
- request value-flow。
- response、异常或异步结果。
- correlation bindings。
- retry/idempotency/compensation 的证明状态。
- 哪些路径引用该 Interaction。

wrapper 与 transport 只能合并为一个语义 Interaction，并用多个 source evidence 保留层级。不同用途调用相同 endpoint 时，通过 `purpose` 与 request/value-flow 区分，不能虚构另一个 endpoint。

本地 Spring application event 不得建模为远程 Interaction。

### 6.8 循环

循环至少表达：

```yaml
headerNodeRef: ...
iterableValueRef: ...
itemIdentityRef: ...
enterEdgeRef: ...
nextEdgeRef: ...
exitEdgeRef: ...
itemBranchRefs: [...]
zeroItemPathRef: ...
completedItemEffectRefs: [...]
failurePositions: [FIRST_ITEM, MIDDLE_ITEM, LAST_ITEM]
```

只声明循环数量或 `LAST_ITEM` 不算证明。每种 failure position 只有在前缀效果不同、最终效果不同或恢复逻辑不同时才独立成路径。

### 6.9 框架因果关系

Task、Scheduler、Spring Event、事务代理和异步 callback 必须由显式 framework fact 表达：

```yaml
framework: ...
producerNodeRef: ...
consumerNodeRef: ...
causalityKind: TASK_DISPATCH | COMPLETION_CALLBACK | EVENT_LISTENER | SCHEDULED_TRIGGER
ordering: BEFORE_COMMIT | AFTER_COMMIT | ASYNC | UNKNOWN
retrySemantics: ...
sourceEvidence: [...]
proofStatus: SOURCE_PROVEN | FRAMEWORK_PROVEN | UNRESOLVED
```

框架语义不能只靠方法名推断。若需要依赖外部框架契约而仓库中没有证据，放入 Review Queue，并明确需要人工或官方框架资料确认的具体问题。

### 6.10 Scenario Path 与效果签名

Scenario 不拥有执行节点，只引用共享图的一条或多条有序路径。

效果签名不得包含任何记录 ID。签名只能由规范化业务事实组成，例如：

- Operation Root 和满足的分支条件。
- Aggregate 类型、实例角色、状态维度、from/to 或 value-flow。
- 外部 Interaction 的稳定语义身份和结果类别。
- Task/Event 的创建与消费效果。
- 本地提交、回滚、远程已生效、部分成功和恢复结果。
- 循环完成前缀或失败位置。

仅 ID 不同而语义效果相同的路径必须合并；不同实例、不同远程效果、不同本地提交结果或不同循环前缀不得合并。

## 七、生命周期状态机

新 Schema 必须使用一个可执行的生命周期字段：

```text
AUTHOR_SOURCE_TRACED
PENDING_INDEPENDENT_REVIEW
INDEPENDENTLY_VERIFIED
REJECTED
```

规则：

1. 本轮产物只能到 `PENDING_INDEPENDENT_REVIEW`。
2. author 模式允许存在 Review Queue，但必须完整暴露。
3. release 模式只有 `INDEPENDENTLY_VERIFIED` 且 Review Queue 清零后才能通过。
4. Validator 不能仅因 proof 字段非空就允许进入 `INDEPENDENTLY_VERIFIED`。
5. 不再同时使用互相矛盾的 `status`、`lifecycleStatus` 和 `releaseGate`。

## 八、双向闭包验证

新 Validator 不能只检查 YAML 内部引用。至少实现以下两类闭包：

### Graph → Source

- 每个 node、edge condition、read、write、interaction、transaction evidence 和 loop evidence 指向存在的源码文件、symbol 和合理行号。
- 稳定 ID 与源码身份一致。
- Interaction target、状态值、字段名和调用点可以在证据中找到。
- Scenario path 中相邻 node 必须由共享图 edge 连接。

### Source → Graph

在三个试点 Operation 的范围内，枚举并裁决：

- 可达方法调用。
- if/when/Elvis/early return/throw/catch 分支。
- Repository 查询和持久化写入。
- JPA dirty checking 和持久化集合修改。
- 外部 client/producer 调用。
- Task/Event 创建与 continuation。
- `@Transactional` 及可识别的事务传播。
- 循环及其关键失败位置。

每个候选必须是：

```text
INCLUDED
EXCLUDED_WITH_SOURCE_REASON
UNRESOLVED_IN_REVIEW_QUEUE
```

遗漏候选必须导致失败。不能用“当前没有 Scenario 引用”作为排除理由。

## 九、自动化与人工裁决边界

Source Semantic Graph 允许半自动生成，但每条事实必须标明来源：

```text
STATICALLY_EXTRACTED
MANUALLY_CONFIRMED_FROM_SOURCE
FRAMEWORK_CONTRACT
UNRESOLVED
```

静态分析工具不能可靠证明的内容不得自动升级为已验证事实。特别包括：

- 运行时代理和动态分派不明确。
- 外部依赖中的 Task/事务框架行为。
- retry、backoff、幂等或 exactly-once 语义。
- 配置在运行环境中才能解析的远端目标。
- 可能受 feature flag 或 profile 影响的路径。

这些内容进入结构化 Review Queue，Review Queue 非零是诚实结果，不是失败。

## 十、必须创建的文件

### 规范与设计

```text
ground-truth/spec/source-semantic-graph-format-v1.yaml
ground-truth/spec/source-semantic-graph-design-v1.md
```

### 工具与测试

```text
ground-truth/tools/build_source_semantic_graph_v1.py
ground-truth/tools/validate_source_semantic_graph_v1.py
ground-truth/tools/tests/test_source_semantic_graph_v1.py
```

如现有 `source_analysis.py` 确有可复用能力，只能调用其公共能力；本轮禁止修改该文件。若能力不足，在新的 V1 工具中显式实现或将事实标为 unresolved，不要用字符串猜测伪造语义。

### 试点数据

```text
ground-truth/projects/familie-ba-sak/source-oracle-v1-pilot/
├── source-scope.yaml
├── extracted-source-facts.yaml
├── manual-adjudications.yaml
├── source-semantic-graph.yaml
├── scenario-paths.yaml
├── review-queue.yaml
├── validation-report.md
├── semantic-self-review.md
└── change-log.md
```

`source-semantic-graph.yaml` 必须是抽取事实和人工裁决合并后的权威试点文档。统计值由工具计算，不能人工填写后作为通过依据。

如果实现过程中发现上述文件划分会制造双重事实源，可以在设计文档中说明并做最小调整，但必须保持：原始候选、人工裁决、合并图和 Review Queue 可分别追溯。

## 十一、必须包含的负向测试

新测试至少证明 Validator 会拒绝：

1. 每个 Scenario 复制自己的 execution node。
2. 分支 edge 缺少 conditionRef。
3. 所有事务自动退化为单节点 segment。
4. return/throw 被当作事务类型。
5. write 或 transition 没有前态证明。
6. read 声明了不存在的 `producesPreStateFor`。
7. 同一源码 callsite 被重复建模为多个 Interaction。
8. wrapper 和 transport 被拆成两个 Interaction。
9. effect signature 因记录 ID 不同而被认为不同。
10. 本地 Spring event 被标成远程调用。
11. loop 缺少 item identity、item branch 或 zero-item path。
12. Scenario path 中相邻节点没有共享 edge。
13. SOURCE→Graph 候选没有 INCLUDED、EXCLUDED 或 UNRESOLVED 裁决。
14. 未独立审查的产物进入 release 状态。
15. Review Queue 被隐藏或声明为零但仍存在 unresolved 引用。
16. 动态状态被写成无 value-flow 的固定值。
17. Aggregate identity 使用可变状态字段。
18. 相同 endpoint 的 recovery 被虚构成不存在的新 endpoint。

还必须为三个试点流程分别建立源码回归测试，测试真实 symbol、条件、调用点和状态/Interaction 绑定，而不只是断言某段文本存在。

## 十二、实施顺序

严格按照以下顺序执行：

1. 完整读取审查摘要、V2 Schema/设计/Validator/测试和三个试点源码入口。
2. 记录禁改项哈希，并建立试点 source scope。
3. 先写设计文档，明确 Source Fact、Graph、Scenario Path 和后续 Behavior 的依赖方向。
4. 定义 V1 Schema 和生命周期状态机。
5. 编写 Validator 的负向测试，再实现 Validator。
6. 实现范围受控的源码候选抽取器。
7. 对三个流程逐项人工阅读源码并形成 adjudication；不得接受抽取结果作为最终事实。
8. 合并生成共享 Source Semantic Graph。
9. 从共享图构造 Scenario Path，不复制节点、Interaction 或 transaction region。
10. 运行新 Validator、全部新测试和现有 85 项回归。
11. 进行一次独立于 Validator 的自我反证审计。
12. 重新计算禁改项哈希。
13. 只在全部完成后输出总结。

如果第 3 至第 5 步发现 Schema 无法严格表达审查要求，先修正设计和测试，不要继续生成试点数据。

## 十三、自我反证审计

完成后必须人工检查并在 `semantic-self-review.md` 回答：

1. 三个 Operation 是否各自只有一张共享执行图？
2. 是否仍存在 Scenario 专属 node、Interaction 或 transaction region？
3. 每条分支边是否有源码条件？
4. 每条 write/transition 的前态来自哪里？
5. 是否存在通过复制 from/to 获得的伪连续状态链？
6. 同一源码 Interaction 是否只有一个权威记录？
7. Journal 409 是否仍使用真实 endpoint？
8. 本地 Spring event 是否与跨服务 Interaction 区分？
9. 是否有单节点事务段；如果有，每一条是否有具体源码理由？
10. 远程成功、本地失败是否被表示为不可自动回滚的部分成功？
11. loop 的 zero/first/middle/last 分区是否与源码执行顺序一致？
12. Review Queue 是否包含所有不能从源码证明的框架语义？
13. author 模式是否可用于继续人工审查，而 release 模式是否正确阻止当前产物发布？
14. 是否存在只验证 YAML 自洽、没有核对源码候选闭包的门禁？
15. 三个试点之外是否被错误宣称为已覆盖？

发现问题必须先修复并重新运行验证。不能在总结中把已知问题降格为“后续优化”。无法安全修复的内容进入 Review Queue，并保持 `PENDING_INDEPENDENT_REVIEW`。

## 十四、验收门槛

本轮完成必须同时满足：

- 新 Schema 和设计文件一致。
- 新 Validator 自测试通过。
- 所有负向测试确实能够触发失败。
- 三个源码回归通过。
- 现有 V2 和 generation infrastructure 测试仍全部通过。
- 三个试点 Operation 的 SOURCE→Graph census 零遗漏，允许有显式 unresolved。
- 重复源码 Interaction 身份为 0。
- Scenario 专属复制节点为 0。
- 无条件的真实分支 edge 为 0。
- 每个 write/transition 均有前态证明或进入 Review Queue。
- transaction region 不再机械地与 node 一一对应。
- author 校验可以通过；release 校验必须因为尚未独立审查而失败。
- 禁改项哈希前后一致。

注意：`Review Queue = 0` 不是验收要求。如果源码或框架契约不足，非零 Review Queue 才是正确结果。

## 十五、停止条件

遇到以下任一情况应停止生成数据并报告，不得猜测：

- 已读取禁止内容，导致独立性污染。
- 无法从当前源码或允许的框架证据确定关键执行顺序。
- 现有解析方式无法区分重载、动态分派或 trailing lambda，且会影响三条试点路径真实性。
- 无法证明事务或 Task callback 语义。
- 目标外部服务、endpoint、topic 或 correlation 无法解析。
- 禁改文件发生变化且无法安全恢复。

解析能力不足不等于整个任务失败：可以先完成可证明部分，把具体缺口写入 Review Queue；但不得把缺口自动补成 `SOURCE_PROVEN`。

## 十六、最终汇报格式

最终回复必须包含：

1. 明确声明未生成 V8、未生成全量 calibration-v3。
2. 新增文件列表及用途。
3. 三个试点流程各自的节点、分支、read/write、Interaction、transaction、loop 和 unresolved 数量。
4. SOURCE→Graph census 总数、Included/Excluded/Unresolved 数量和遗漏数。
5. Interaction 去重结果。
6. 状态前态证明与连续性检查结果。
7. 事务分组和部分成功检查结果。
8. 新旧全部测试的真实命令、退出码和结果。
9. author 模式和 release 模式的不同结果。
10. 禁改项哈希审计结果。
11. 当前生命周期状态必须是 `PENDING_INDEPENDENT_REVIEW`。
12. 是否具备进入下一次独立源码审查的条件。

不得使用“全部通过，因此可以生成 V8”作为结论。正确的最大结论只能是：

```text
Source Semantic Graph V1 三流程试点已完成，可以提交独立源码审查；在独立审查通过前，不得生成 calibration-v3 或 V8。
```
