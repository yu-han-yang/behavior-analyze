# Source Semantic Graph V2 三流程试点重建完整提示词

将本提示词原样用于一个全新 Codex 对话。请在当前项目目录直接工作，不要创建新 worktree；本任务依赖当前目录中尚未提交的 Ground Truth 基础设施。

## 一、项目参数

```text
PROJECT_ROOT=/Users/yangyuhan/behavior-analyze/familie-ba-sak
PROJECT_ID=familie-ba-sak
SOURCE_ROOT=/Users/yangyuhan/behavior-analyze/familie-ba-sak/src
V1_REVIEW_SUMMARY=/Users/yangyuhan/behavior-analyze/familie-ba-sak/ground-truth/reviews/source-semantic-graph-v1-pilot-independent-review-summary.md
V1_BASELINE=/Users/yangyuhan/behavior-analyze/familie-ba-sak/ground-truth/projects/familie-ba-sak/source-oracle-v1-pilot
V2_OUTPUT=/Users/yangyuhan/behavior-analyze/familie-ba-sak/ground-truth/projects/familie-ba-sak/source-oracle-v2-pilot
```

## 二、任务目标

V1 三流程试点已被独立审查判定为“3：存在系统性问题”。请重建 Source Semantic Graph V2 的事实提取和验证基础设施，并重新生成同样三个流程的 V2 试点。

V2 必须解决：

1. 候选清单由 Builder 硬编码并自我证明完整。
2. 正式 Bundle 不符合 Schema，但 Validator 仍通过。
3. 共享图遗漏真实调用、分支、读写、异常和 Interaction。
4. 存在源码上不可能的状态链。
5. 事务、循环前缀提交和部分成功结论超过证据能力。
6. correlation 只检查非空，不检查真实 value-flow。
7. release 可以通过自填 reviewer 元数据绕过。
8. 工具只能支持三个固定类，无法扩展到 Scheduler 等入口。

本轮仍然不是生成 calibration-v3 或 V8。最终生命周期只能是：

```text
PENDING_INDEPENDENT_REVIEW
```

## 三、开始前必须执行

1. 完整读取：

```text
ground-truth/reviews/source-semantic-graph-v1-pilot-independent-review-summary.md
```

2. 完整读取 V1 Schema、设计、Builder、Validator、测试和 V1 试点全部文件，以定位失败机制。
3. 完整读取三个试点入口及其效果相关的传递调用链。
4. 先复述：任务边界、禁读内容、V1 的六项 P0、V2 的架构变化、验收门槛。
5. 记录所有禁改目录和文件的 SHA-256。

不得在未理解独立审查反例之前开始编码。

## 四、独立性和保护要求

### 允许读取

```text
PROJECT_ROOT/src/
PROJECT_ROOT/ground-truth/ground-truth-scope.yaml
PROJECT_ROOT/ground-truth/spec/source-semantic-graph-format-v1.yaml
PROJECT_ROOT/ground-truth/spec/source-semantic-graph-design-v1.md
PROJECT_ROOT/ground-truth/tools/build_source_semantic_graph_v1.py
PROJECT_ROOT/ground-truth/tools/validate_source_semantic_graph_v1.py
PROJECT_ROOT/ground-truth/tools/tests/test_source_semantic_graph_v1.py
PROJECT_ROOT/ground-truth/projects/PROJECT_ID/source-oracle-v1-pilot/
PROJECT_ROOT/ground-truth/reviews/source-semantic-graph-v1-pilot-independent-review-summary.md
现有 V1/V2 Source Fact Card 基础设施，仅用于回归兼容检查
```

V1 内容只能作为缺陷复现和负向回归，不能作为 V2 源码事实。

### 禁止读取或使用

```text
任何 Business Behavior 提取 Skill
任何待评价 Skill 的提示词、脚本、references、示例和输出
PROJECT_ROOT/business-behavior/
PROJECT_ROOT/ground-truth/projects/PROJECT_ID/annotations/
历史 V1-V7 Ground Truth 标注
calibration-v2 的 Behavior/Scenario 语义
```

如果当前对话此前接触过上述内容，立即报告 `CONTAMINATED` 并停止构建。

### 禁改项

```text
PROJECT_ROOT/src/
PROJECT_ROOT/ground-truth/projects/PROJECT_ID/source-oracle-v1-pilot/
PROJECT_ROOT/ground-truth/projects/PROJECT_ID/calibration-v2/
PROJECT_ROOT/ground-truth/projects/PROJECT_ID/annotations/
全部现有 V1 Schema、Builder、Validator 和测试
全部现有 Source Fact Card V1/V2 文件
```

只创建新的 V2 文件和 `source-oracle-v2-pilot/`。不执行 Git commit。

## 五、三个试点入口

```text
A: src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/BehandlingController.kt#opprettBehandling
B: src/main/kotlin/no/nav/familie/ba/sak/task/JournalførVedtaksbrevTask.kt#doTask
C: src/main/kotlin/no/nav/familie/ba/sak/task/OpprettOppgaveTask.kt#doTask
```

V2 仍只对这三个入口产生权威试点数据，但所有工具必须由 scope 配置驱动，禁止在通用工具中出现这三个类名、方法名、业务路径、endpoint、状态或固定候选列表。

三个入口只能写在试点 `source-scope.yaml` 和测试期望数据中。通用工具源文件中若出现：

```text
BehandlingController
JournalførVedtaksbrevTask
OpprettOppgaveTask
CANDIDATE_SPECS
固定 51 条候选
```

应由测试直接失败。

## 六、V2 总体架构

必须拆成四个互不自证的组件：

```text
源码 + source-scope
  ├─> 通用 Source Frontend ─> extracted-source-candidates.yaml
  ├─> 独立 Surface Audit Scanner ─> audit-surface-candidates.yaml
  └─> 人工源码阅读 ─> manual-adjudications.yaml

三方事实对账
  └─> Graph Assembler ─> source-semantic-graph.yaml + scenario-paths.yaml

Schema Validator + Semantic Validator
  └─> validation-report.md
```

约束：

1. Frontend 不得读取 V1/V2 试点结果来决定候选。
2. Audit Scanner 不得导入 Frontend 或 Assembler 的候选生成函数、固定表或业务规则。
3. Assembler 只消费候选、裁决和 scope，不扫描源码来悄悄补事实。
4. Validator 不得调用 Frontend 的候选函数来证明 Frontend 完整。
5. Validator 可以验证 source snapshot、候选身份、Schema、引用和已声明语义；独立 Audit Scanner 负责提供第二个过度近似分母。
6. 自动化报告必须区分：
   - `FRONTEND_CANDIDATE_COVERAGE`
   - `AUDIT_SURFACE_COVERAGE`
   - `MANUAL_SOURCE_REVIEW_STATUS`
7. 禁止再使用“SOURCE→Graph 绝对闭包”描述单一抽取器的自闭合结果。

## 七、通用 Source Frontend

### 7.1 Scope 驱动

Frontend 输入只能来自：

- 项目根目录。
- 一个或多个 `rootSymbol/rootLocation`。
- 允许的源码后缀和扫描边界。
- 最大调用深度、包范围等显式限制。

不得为项目 ID 或类名写特判。

### 7.2 最低抽取能力

对 Kotlin/Java 至少发现：

- method/function declaration、constructor、annotation。
- 普通调用、qualified call、接口/实现候选、重载候选。
- extension function、trailing lambda、scope function 和隐式 receiver。
- if、when、Elvis、safe-call、early return、throw、try/catch/finally。
- for/while、map/forEach/associate 等可影响业务效果的高阶循环。
- Repository/read query、save/delete/update。
- 实体字段赋值、copy/apply/also/let/run 中的赋值。
- 持久化集合 add/remove/clear/addAll。
- HTTP/RPC/Kafka/producer/client 边界候选。
- Task/Event 创建、save、handler、callback。
- `@Transactional`、propagation、rollback/noRollback 参数。
- 枚举、布尔、构造默认值和状态字段。

无法唯一解析的 dynamic dispatch 或 overload 必须产生：

```text
AMBIGUOUS_CALL
DYNAMIC_DISPATCH
UNRESOLVED_TARGET
```

候选，不能静默停止调用链。

### 7.3 候选不是事实

每条候选必须包括：

```yaml
stableId: 基于 path + enclosingSymbol + sourceRange + syntacticRole
sourcePath: 相对路径
sourceRange: 起止行列
enclosingSymbol: 完整 symbol
syntacticKind: 受 Schema 约束的枚举
snippetHash: 源码片段哈希
rawDependencies: 直接可见的符号/值
discoveryProvenance: FRONTEND
resolutionStatus: RESOLVED | AMBIGUOUS | UNRESOLVED
```

不得在抽取阶段直接写入 Business Outcome、状态迁移或事务提交结论。

### 7.4 通用性测试

在临时目录构造最小 Kotlin Fixture：

1. 初始源码只有入口和一次 write。
2. 加入一个 if/throw，候选必须新增 condition、throw 和 edge surface。
3. 加入一个 client call，候选必须新增 interaction surface。
4. 加入一个 scheduler root，Frontend 必须接受 scope 并发现 scheduled trigger。
5. 改变无关注释，语义候选数量不应变化；受影响源码片段哈希应按规则处理。

这些测试必须通过实际调用 Frontend，而不是检查固定字符串。

## 八、独立 Surface Audit Scanner

Audit Scanner 使用与 Frontend 不同的、故意过度近似的扫描策略，独立枚举：

- branch/return/throw/catch/loop 表面位置。
- 调用表达式和 unresolved receiver。
- Repository/client/producer/task/event 关键调用。
- 字段写入和集合修改。
- transaction/scheduled/listener/task annotation。

要求：

- 它可以产生误报，但不能共享 Frontend 的候选列表或解析结果。
- 每个 audit candidate 最终都必须映射到 frontend candidate、人工 INCLUDED、人工 EXCLUDED，或 Review Queue。
- Frontend 未发现但 Audit Scanner 发现的项必须阻断 author 校验，直到人工裁决。
- Audit Scanner 不得宣称证明语义，只用于防止 Frontend 静默漏扫。

## 九、V2 Schema

创建真正可执行的 Schema，并在 Validator 的第一步加载执行。

Schema 必须覆盖所有正式产物字段，禁止 `additionalProperties` 静默吞掉拼写错误。至少约束：

- artifact kind、schema version、project、source snapshot。
- lifecycle state。
- operation root kinds。
- candidates、adjudications、nodes、edges、conditions。
- reads、writes、pre-state proof、value-flow。
- transaction regions、loops、framework causality。
- interactions、scenario paths、effect signatures。
- Review Queue 和外部 review attestation reference。

Operation kind 至少支持：

```text
HTTP
TASK_DO
TASK_COMPLETION
SCHEDULED
MESSAGE_CONSUMER
EVENT_LISTENER
COMMAND
```

Outcome、transaction disposition、candidate kind 等必须各自使用单一、清晰且实际匹配数据的枚举。

必须证明以下输入被 Schema 阶段拒绝：

- `TOTALLY_INVALID` outcome。
- 未声明字段。
- 错误类型的 `rollbackScope`。
- 缺少 source identity。
- 非法 root kind。
- Scenario 自己定义 node/write/interaction。

## 十、共享执行图和路径

每个 Operation 只有一张共享图。Scenario Path 只能引用图事实。

### 10.1 Call edge

每个同步 CALL 必须分别记录：

```yaml
callerCallsite:
  sourcePath: ...
  sourceRange: ...
  symbol: ...
calleeDeclaration:
  sourcePath: ...
  sourceRange: ...
  symbol: ...
dispatchStatus: EXACT | POSSIBLE_TARGETS | UNRESOLVED
returnContinuationRef: ...
```

不能再用 callee 文件中的任意行替代 caller callsite。

### 10.2 条件与可满足性

- 每条 TRUE/FALSE/EXCEPTION/LOOP edge 都引用具体 condition。
- Scenario 记录 condition assignment，而不是仅记录 condition ID。
- Validator 检查同一路径中同一 condition 不可同时为 true 和 false。
- 对嵌套条件记录父条件依赖。
- 对状态条件将读取值、condition 和分支 effect 通过 value reference 连接。
- 对无法自动求解的复杂表达式标记 `SATISFIABILITY_UNRESOLVED`，不能直接写 SOURCE_PROVEN。

### 10.3 路径退出

为每条可观察退出建模：

- 正常 return。
- 业务异常。
- 技术异常。
- catch/rethrow。
- 事务内失败。
- 事务提交后的 Controller/response 失败。
- 远程效果已发生、本地事务失败。

路径相邻性只是最低门槛，不能替代条件和事务可达性。

## 十一、状态、Read、Write 和前态证明

### 11.1 Read 必须结构化

Repository query、实体加载、Task payload、构造默认值和 guard input 必须成为结构化 read/value source。不能只压缩为一个泛化 node。

每个 read 明确：

- 返回实例角色。
- identity/value expression。
- 可为空性和 cardinality。
- 为哪些 condition、write 或 transition 提供前态。

### 11.2 状态真实性

- 枚举值必须属于当前源码声明的枚举域。
- 布尔值必须与赋值和查询 guard 一致。
- 新对象创建使用 presence 维度。
- 动态状态使用 value reference，不硬编码关系型占位符。
- 同类型不同实例使用 instanceRole，不能合并。

### 11.3 状态链可达性

Validator 除连续性外必须检查：

- from 值来自当前路径上的 read/guard/constructor/previous write。
- branch assignment 允许该 from 值。
- 同一路径已经排除的值不能作为后续 from。
- write 必须位于 scenario node path 上。
- rollback disposition 与本地 write 的最终可见性一致。

将 V1 的 `AVSLUTTET -> UTREDES` reuse 链作为负向回归：该路径必须被拒绝。

## 十二、事务与外部效果

### 12.1 证据层次

```text
SOURCE_ANNOTATION_PROVEN
SOURCE_CALL_BOUNDARY_PROVEN
FRAMEWORK_CONTRACT_PROVEN
UNRESOLVED
```

不要把 `@Transactional` 的存在自动扩大为整个 Operation 的精确 runtime transaction。必须区分：

- Controller 非事务部分。
- 经过 Spring bean proxy 的事务入口。
- bean 内 self-invocation。
- 方法返回到 proxy commit 的未知或已证明区间。
- commit 后 Controller post-processing。
- Task framework 外层事务。

### 12.2 提交结论

- 本地事务中某项 save 后发生 rethrow，默认不能声明前缀已提交。
- 只有 REQUIRES_NEW、显式 flush+独立提交或框架合同才能证明局部 commit。
- 远程 HTTP 效果不能随本地事务回滚。
- `COMMITTED`、`ROLLED_BACK`、`PARTIAL_COMMIT`、`UNKNOWN` 必须有结构化证据。
- Unknown 可以进入 Review Queue，不能被 effect signature 伪装为确定结果。

将 V1 B 流程“Task middle/last failure 本地前缀 PARTIAL_COMMIT”作为负向测试：没有独立事务证据时必须拒绝或变为 UNKNOWN。

### 12.3 事务后失败

A 流程必须表示：

```text
事务 Service 返回/可能提交
→ Controller post-access validation
→ response/DTO rendering
→ return 或失败
```

如果 commit 的精确时点依赖代理合同，用未知边界表达，但不能遗漏这类路径。

## 十三、Interaction 与 correlation

### 13.1 Interaction Census

V2 B 流程至少独立核查：

- Archive `POST /arkiv/v4`。
- 409 recovery 使用的真实 `POST /journalpost`。
- 组织查询 `GET /organisasjon/{nr}`。
- PDL GraphQL POST。

V2 C 流程至少核查：

- Oppgave `POST /oppgave/opprett`。

这不是固定期望列表；Frontend 和 Audit Scanner 必须由源码自行发现。

### 13.2 结构化 value-flow

Correlation 不能用自由文本左右值。使用可验证链：

```yaml
sourceValueRef: 指向参数/read/constructor/remote response 的字段
transformSteps:
  - nodeRef: ...
    expression: ...
sinkValueRef: 指向 request/local write 的字段
evidenceRefs: [...]
proofStatus: SOURCE_PROVEN | UNRESOLVED
```

Validator 至少验证：

- 每个 value reference 存在。
- transform node 位于共享图和 Scenario 路径上。
- source/sink 字段出现在对应源码证据中。
- 调用方向正确。
- 不能使用 `inventedFoo -> inventedBar` 通过非空检查。

### 13.3 请求差异

C 流程的以下事实不得作为 warning-only 排除：

- allocation 是否为空以及 `enhetsnummer`。
- `behandlesAvApplikasjon` 的真实分支。
- description/category/theme/assignee 等源码支持的请求差异。

只有差异改变可观察业务效果或失败路径时拆 Scenario；否则保留为参数化 path variant，但必须进入 value-flow。

### 13.4 Task metadata

将：

```text
task.metadata["oppgaveId"] = value
```

建模为源码可证明的内存 map write。是否由 Task framework 持久化必须是独立 framework fact；没有合同则进入 Review Queue。禁止标记为 JPA dirty checking。

## 十四、循环

B 流程必须按真实顺序建两个循环：

```text
完成全部 recipient journal
→ 得到完整 journal result map
→ 再创建 distribution tasks
```

必须覆盖：

- zero/first/middle/last 的真实可达性。
- normal、special 及 mixed task subtype。
- `ferdigstilt == false` 直接错误。
- 409 recovery 后 `.single` 的 zero/multiple match 失败。
- recipient construction、组织查询、PDL、附件/PDF 失败发生在哪个循环之前或之中。
- journal failure 阻止 task loop。
- task failure 保留远程 journal 效果，但本地 task prefix 的提交状态由事务证据决定。

Loop effect 必须引用 item-specific fact，不能用统计字符串代替。

## 十五、A/B/C 必须修复的具体回归

### A：Behandling

- 分开 `active == null`、`active.status == AVSLUTTET`、可 reuse 状态和二次读取结果。
- reuse 前态只能来自真实可达状态，不得使用 AVSLUTTET。
- 补全 behandling årsak/type、迁移校验、旧 Behandling、旧 Vedtak、新 Vedtak、Task、Feed。
- 继续追踪 `RegistrerPersongrunnlag` 静态可达的三个下游服务及主要写入。
- 补全 `håndterSteg` 守卫和异常。
- 补全事务提交后 post-access/render 失败。

### B：Journal

- 补全 recipient construction、附件/PDF、finished=false、recovery cardinality。
- 补全组织和 PDL Interaction。
- 修复 CALL caller/callee evidence。
- 补全 normal/special/mixed distribution task 分支。
- 不得在缺少传播证据时声明 task prefix 已提交。

### C：Oppgave

- 补全 allocation、application owner、description 和 request fields。
- 保持 remote `oppgaveId -> DbOppgave.gsakId` 的真实绑定。
- 区分 metadata 内存写和框架持久化。
- 远程成功、本地 DB 失败为外部遗留风险；retry/idempotency/compensation 依证据决定。

## 十六、Release 信任边界

Bundle 内部的字段不能自证独立审查。

V2 设计要求：

1. `source-oracle-v2-pilot/` 内只能保持 `PENDING_INDEPENDENT_REVIEW`。
2. Builder 和 Assembler 禁止创建独立审查 attestation。
3. release 模式必须要求显式传入 Bundle 外部的 attestation 文件。
4. attestation 至少绑定：
   - bundle canonical hash；
   - schema version；
   - review verdict；
   - reviewer identity；
   - review timestamp；
   - review report hash。
5. 本轮不创建真实 attestation，也不伪造 reviewer。
6. 没有外部 attestation 时 release 必须失败。
7. Bundle 内自填 `INDEPENDENTLY_VERIFIED`、reviewer 或清空 queue 仍必须失败。

如果当前环境没有可信签名或身份系统，设计文档必须明确：外部 attestation 依赖人工流程/代码所有权边界，不得宣称密码学不可伪造。当前试点 release 始终 fail-closed。

## 十七、必须创建的文件

### 规范

```text
ground-truth/spec/source-semantic-graph-format-v2.yaml
ground-truth/spec/source-semantic-graph-design-v2.md
ground-truth/spec/source-semantic-review-attestation-v1.yaml
```

### 工具

```text
ground-truth/tools/source_semantic_frontend_v2.py
ground-truth/tools/source_semantic_audit_scanner_v2.py
ground-truth/tools/assemble_source_semantic_graph_v2.py
ground-truth/tools/validate_source_semantic_graph_v2.py
```

### 测试

```text
ground-truth/tools/tests/test_source_semantic_frontend_v2.py
ground-truth/tools/tests/test_source_semantic_graph_v2.py
```

### 试点数据

```text
ground-truth/projects/familie-ba-sak/source-oracle-v2-pilot/
├── source-scope.yaml
├── extracted-source-candidates.yaml
├── audit-surface-candidates.yaml
├── candidate-reconciliation.yaml
├── manual-adjudications.yaml
├── source-semantic-graph.yaml
├── scenario-paths.yaml
├── review-queue.yaml
├── validation-report.md
├── semantic-self-review.md
└── change-log.md
```

如果拆分方式造成双重权威源，可以在设计文档中做最小调整，但必须保持：Frontend 候选、独立审计候选、人工裁决、权威图和 Review Queue 分别可追溯。

## 十八、必须包含的测试

### Schema 门禁

- 非法 outcome 被拒绝。
- 非法字段和枚举被拒绝。
- V2 正式 Bundle 完整执行 Schema。
- V1 中已知 Schema/数据不一致不会在 V2 重现。

### Frontend 通用性

- 临时源码新增 branch/call/write 后候选自动变化。
- Scheduler root 可由 scope 驱动分析。
- ambiguous dispatch 形成 unresolved。
- 工具代码不存在三个试点类名和固定 candidate spec。

### 双分母对账

- Audit Scanner 新发现事实而 Frontend 未发现时 author 失败。
- 候选未裁决时失败。
- unresolved 未进入 Review Queue 时失败。
- Validator 不导入 Frontend 的候选生成函数。

### 状态与路径

- `AVSLUTTET -> UTREDES` reuse 被拒绝。
- 同一 condition 在一条路径上真假冲突被拒绝。
- write 不在 path 上被拒绝。
- rollback 路径保留本地 committed write 被拒绝。
- 事务后失败可以保留此前可能已提交的效果。

### 事务

- transaction region 越过真实方法/proxy boundary 被拒绝或 unresolved。
- 无独立事务证据的 task prefix 不能声明 PARTIAL_COMMIT。
- return/throw 不能作为事务类型。
- remote effect 不得因本地 rollback 消失。

### Interaction/value-flow

- 虚构 correlation 被拒绝。
- wrapper/transport 重复被拒绝。
- 组织/PDL 调用漏项被 audit 对账发现。
- metadata 内存写不能伪装成 JPA dirty checking。

### Release

- Bundle 内自填 reviewer 和 verified 状态仍失败。
- 缺少外部 attestation 失败。
- hash 不匹配的外部 attestation 失败。
- 测试专用有效 attestation 只能在临时目录中使 release 通过。

### 三流程源码回归

测试必须针对实际 V2 candidate/graph/source relations，不得只使用 `assertIn` 检查固定字符串。

## 十九、Review Queue 原则

V2 Review Queue 至少重新评估：

- Spring proxy 的准确 commit/rollback 时点。
- Controller 事务后权限/渲染失败的可见结果。
- Joark durability/consistency。
- Task framework 的 transaction、retry、completion。
- TaskService.save 的传播策略。
- Task metadata 持久化。
- Oppgave retry/idempotency/compensation。
- 组织/PDL retry 和外部失败语义。
- Journal external reference 中 call ID 跨 retry 的稳定性。

能由当前源码证明的部分必须从 Queue 中拆出；只有合同未知部分保留。Queue 非零不是失败。

## 二十、实施顺序

严格按以下顺序：

1. 读取并复述审查结论和边界。
2. 记录禁改项哈希。
3. 设计 V2 架构和信任边界。
4. 编写可执行 Schema。
5. 先写 Schema、硬编码检测、通用性和恶意 Fixture 测试。
6. 实现通用 Frontend。
7. 实现独立 Audit Scanner，禁止共享候选逻辑。
8. 实现 Assembler。
9. 实现先 Schema、后语义的 Validator。
10. 在三个试点上生成两套候选并对账。
11. 人工逐项追源码裁决，不接受自动候选为事实。
12. 重建共享图，再从共享图生成 Scenario Path。
13. 逐项验证 A/B/C 的已知反例。
14. 运行新测试和所有既有回归。
15. 在临时目录执行恶意定点破坏实验。
16. 进行一次独立于 Validator 的自我反证审计。
17. 重新计算禁改项哈希。
18. 输出总结，保持 pending review。

每次修复后都要反查相邻事实，避免为了修复一个反例引入新状态链、路径、事务或 Interaction 错误。

## 二十一、验收门槛

只有全部满足才算本轮完成：

- V2 通用工具中没有试点类名或固定候选表。
- Frontend 对临时源码变更有真实响应。
- Audit Scanner 与 Frontend 逻辑独立。
- 正式 V2 Bundle 通过完整 Schema。
- 非法 enum、字段和类型被 Schema 拒绝。
- Frontend/Audit 两个候选分母全部对账，允许显式 unresolved，遗漏为 0。
- A 不再存在 AVSLUTTET reuse 状态链。
- A 包含事务后 Controller 失败路径。
- B 包含 finished=false、组织、PDL 和 recovery cardinality 路径。
- B 不再无证据声明本地 Task 前缀已提交。
- C request value-flow 完整，metadata 持久化保持诚实未知。
- correlation 使用结构化 value-flow，虚构值不能通过。
- transaction region 与源码边界一致或显式 unresolved。
- Scenario 只引用共享图。
- 旧 V1 已知恶意 Fixture 全部被 V2 拒绝。
- author 模式通过时只表示可提交独立审查。
- 无外部 attestation 的 release 模式失败。
- 全部既有测试仍通过。
- 禁改项哈希一致。

不能将候选数量、测试数量或 YAML 闭合替代语义验收。

## 二十二、自我反证审计

在 `semantic-self-review.md` 中逐项回答：

1. Frontend 是否存在任何项目/类/endpoint/状态特判？
2. Validator 是否直接或间接复用了 Frontend 的候选分母？
3. Audit Scanner 是否真正独立？
4. 源码新增分支时哪项测试会失败？
5. 正式 Bundle 是否逐文件执行 Schema？
6. 是否还有非法或未声明字段？
7. 三流程有哪些 Frontend/Audit 差异，如何裁决？
8. A 的 new/reuse/old-instance/task/feed 条件是否正交表达？
9. A 的 post-transaction failure 是否完整？
10. B 的 recipient、organization、PDL、archive/recovery、task loop 顺序是否正确？
11. B 的本地 Task 前缀提交是否仍被无证据确定？
12. C 的 request value-flow 是否完整？
13. C metadata 是否仍被错误标为持久化？
14. 每条状态链的 from 是否与路径条件可同时满足？
15. 每个 Interaction 是否对应唯一真实 callsite？
16. 虚构 correlation 是否会失败？
17. transaction region 是否越过真实调用/代理边界？
18. Bundle 内自签 release 是否仍可能通过？
19. Review Queue 是否既不隐藏未知，也不包揽本可证明事实？
20. 范围外 Scheduler Fixture 是否证明工具不再固定于三个入口？

任何答案暴露新问题时先修复、重新生成、重新验证，再完成本轮。

## 二十三、最终汇报

最终回复必须包括：

1. 明确声明未生成 calibration-v3/V8。
2. 独立性状态和禁读审计。
3. V2 新文件及职责。
4. Frontend、Audit Scanner、Assembler、Validator 的依赖关系证明。
5. 三流程 Frontend/Audit 候选数、对账数、Included/Excluded/Unresolved 和遗漏数。
6. 三个共享图的节点、边、条件、read/write、interaction、transaction、loop、退出路径统计。
7. V1 六项 P0 和三项 P1 的逐项回归结果。
8. A/B/C 的源码语义结论。
9. Review Queue 内容及每项证据边界。
10. Schema 执行结果。
11. 恶意 Fixture 的预期、实际退出码和诊断。
12. 新测试、既有测试、author/release 的完整结果。
13. Builder 确定性结果。
14. 禁改项前后哈希。
15. 当前状态必须为 `PENDING_INDEPENDENT_REVIEW`。

最终最大结论只能是：

```text
Source Semantic Graph V2 三流程试点已完成作者侧重建，可以提交新的独立源码审查；在审查通过前，不得生成 calibration-v3 或 V8。
```

如果任一 P0 未解决、Schema 未实际执行、Frontend 仍硬编码或 release 仍可自签，必须诚实报告未完成，不能用 Review Queue 掩盖。
