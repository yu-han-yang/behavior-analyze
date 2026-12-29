# Source Semantic Graph V1 三流程试点独立审查提示词

请将本提示词用于一个全新 Codex 对话。审查必须以当前 `src/` 为事实来源，对 Source Semantic Graph V1 三流程试点进行独立、只读、可反证的源码审查。

## 一、项目参数

```text
PROJECT_ROOT=/Users/yangyuhan/behavior-analyze/familie-ba-sak
SOURCE_ROOT=/Users/yangyuhan/behavior-analyze/familie-ba-sak/src
REVIEW_TARGET=/Users/yangyuhan/behavior-analyze/familie-ba-sak/ground-truth/projects/familie-ba-sak/source-oracle-v1-pilot
SCHEMA=/Users/yangyuhan/behavior-analyze/familie-ba-sak/ground-truth/spec/source-semantic-graph-format-v1.yaml
DESIGN=/Users/yangyuhan/behavior-analyze/familie-ba-sak/ground-truth/spec/source-semantic-graph-design-v1.md
BUILDER=/Users/yangyuhan/behavior-analyze/familie-ba-sak/ground-truth/tools/build_source_semantic_graph_v1.py
VALIDATOR=/Users/yangyuhan/behavior-analyze/familie-ba-sak/ground-truth/tools/validate_source_semantic_graph_v1.py
TESTS=/Users/yangyuhan/behavior-analyze/familie-ba-sak/ground-truth/tools/tests/test_source_semantic_graph_v1.py
```

## 二、审查目标

独立判断该试点是否真正解决了上一轮的系统性问题：

1. 是否建立了每个 Operation 共享且忠实于源码的执行图。
2. Source→Graph census 是否真实完整，而不只是抽取器输出的自我闭包。
3. Scenario 是否只是引用共享图中的可达路径。
4. Aggregate、实例、Read、Write 和前态证明是否来自源码。
5. 状态链是否语义连续，而不只是字段形式连续。
6. Interaction 是否与真实边界调用一一对应并完成去重。
7. 事务、循环、Task、异常、恢复和部分成功是否与源码执行顺序一致。
8. Validator 和测试是否能发现真实语义错误，而不是只检查 YAML 内部一致性。
9. 六条 Review Queue 是否完整、诚实，并且没有把本可由仓库证明的事实错误留作未知。
10. 该设计是否有资格进入扩大校准范围的下一阶段。

本轮只审查，不修改任何文件，不生成 calibration-v3，不生成 V8，不修复发现的问题。

## 三、独立性与读取边界

### 必须读取

完整读取以下文件，不得只看摘要或 validation report：

```text
ground-truth/spec/source-semantic-graph-format-v1.yaml
ground-truth/spec/source-semantic-graph-design-v1.md
ground-truth/tools/build_source_semantic_graph_v1.py
ground-truth/tools/validate_source_semantic_graph_v1.py
ground-truth/tools/tests/test_source_semantic_graph_v1.py
ground-truth/projects/familie-ba-sak/source-oracle-v1-pilot/source-scope.yaml
ground-truth/projects/familie-ba-sak/source-oracle-v1-pilot/extracted-source-facts.yaml
ground-truth/projects/familie-ba-sak/source-oracle-v1-pilot/manual-adjudications.yaml
ground-truth/projects/familie-ba-sak/source-oracle-v1-pilot/source-semantic-graph.yaml
ground-truth/projects/familie-ba-sak/source-oracle-v1-pilot/scenario-paths.yaml
ground-truth/projects/familie-ba-sak/source-oracle-v1-pilot/review-queue.yaml
ground-truth/projects/familie-ba-sak/source-oracle-v1-pilot/validation-report.md
ground-truth/projects/familie-ba-sak/source-oracle-v1-pilot/semantic-self-review.md
ground-truth/projects/familie-ba-sak/source-oracle-v1-pilot/change-log.md
```

完整阅读三个入口及其所有与业务效果相关的可达源码：

```text
src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/BehandlingController.kt#opprettBehandling
src/main/kotlin/no/nav/familie/ba/sak/task/JournalførVedtaksbrevTask.kt#doTask
src/main/kotlin/no/nav/familie/ba/sak/task/OpprettOppgaveTask.kt#doTask
```

沿真实调用关系继续阅读 Service、Repository、Client、Mapper、Task、事件监听器、实体构造、扩展函数和必要配置。不能只检查试点 YAML 中已经列出的 symbol。

### 禁止读取或使用

```text
任何 Business Behavior 提取 Skill
任何待评价 Skill 的提示词、脚本、references 或输出
PROJECT_ROOT/business-behavior/
PROJECT_ROOT/ground-truth/projects/familie-ba-sak/annotations/
历史 V1-V7 标注
calibration-v2 的 Behavior/Scenario 内容
上一轮自我总结作为正确性证据
```

`validation-report.md` 和 `semantic-self-review.md` 只能作为待验证声明，不能作为源码事实。

如果当前对话已经读取过禁止内容，停止审查并报告 `CONTAMINATED`。

## 四、只读要求

- 不修改 `src/`、Schema、设计、Builder、Validator、测试或试点数据。
- 不创建审查结果文件；审查报告直接输出在最终回复中。
- 可以运行只读检查、Validator 和测试。
- 如需构造恶意 Fixture，只能在系统临时目录中创建，并在报告中说明；不能写入项目目录。
- 不执行 Git commit、checkout、reset、clean 或其他会改变项目状态的操作。

## 五、审查方法

不要从“51 个 candidate 是否全部被裁决”开始得出闭包结论。必须先从源码独立建立一个只用于审查的事实清单，再与 51 个 candidate 比较。

依次执行：

1. 从三个源码入口独立恢复调用图和控制流。
2. 独立枚举分支、读取、写入、边界调用、事务注解、循环、Task/Event continuation 和退出路径。
3. 再打开 `extracted-source-facts.yaml`，比较遗漏、误报和错误合并。
4. 检查人工裁决是否逐条有源码依据。
5. 检查共享图是否忠实表达独立恢复的源码事实。
6. 检查 20 条 Scenario Path 是否是共享图上的真实、可达、有序路径。
7. 检查 Validator 和测试能否拒绝你发现的错误类型。
8. 独立复核全部六条 Review Queue。
9. 另外选择至少一个范围外反例，判断 Schema 和工具是否具有可扩展性，但不得要求试点覆盖范围外业务。

自动化结果通过不能替代上述源码审查。

## 六、必须检查的内容

### 6.1 Builder 与候选 Census

检查 Builder 是否：

- 真正从源码分析三个流程，还是硬编码了路径、节点、条件、状态和 Interaction。
- 能发现嵌套调用、接口分派、重载、扩展函数、trailing lambda、scope function 和隐式接收者。
- 能区分方法调用与同名字段、字符串、注释或命名参数。
- 能发现 if、when、Elvis、early return、throw、catch 和循环分支。
- 能发现 Repository read/write、JPA dirty checking 和持久化集合修改。
- 能发现 task/event 创建和消费，而不是只发现当前 YAML 需要的内容。
- 对无法解析的动态调用产生 unresolved，而不是静默忽略。
- 输出 ID 是否真的由源码身份确定，连续运行是否确定。

对每个独立发现但不在 51 个 candidate 中的事实，记录为 Source→Graph 漏项。不要因为它最终不进入业务 Scenario 就忽略；它至少需要 INCLUDED、EXCLUDED_WITH_SOURCE_REASON 或 UNRESOLVED 裁决。

### 6.2 共享执行图

逐 Operation 检查：

- 是否真的只有一张权威图。
- 同一源码调用点是否只有一个节点。
- 节点类型是否与源码语义匹配。
- 同步 call/callee/return continuation 是否真实。
- 每条相邻 edge 是否存在真实控制流关系。
- TRUE/FALSE/EXCEPTION/LOOP 边是否引用真实 condition。
- condition expression、依赖值和行号是否与源码一致。
- catch、throw、early return 和异常传播是否完整。
- 是否为了构造 Scenario 而增加源码中不存在的边。
- 是否遗漏某个真实分支却仍声明 SOURCE→Graph 闭包。

特别检查 condition 数量与源码分支数量，不能只验证 `conditionRef` 非空。

### 6.3 Scenario Path 可达性和分区

对 20 条路径逐条验证：

- 起点是对应 Operation Entry。
- 相邻 node 由声明 edge 连接。
- 条件取值之间不矛盾。
- 节点顺序符合调用栈、循环和异常传播顺序。
- 路径能够到达声明的 RETURN、THROW 或异步边界。
- Outcome 与已提交本地效果、不可回滚远程效果和异常一致。
- Effect signature 不含任何 node、edge、write、interaction、transaction、scenario ID。
- 同效果路径是否合并，不同实例、提交结果、远程结果或循环前缀是否被错误合并。
- 是否缺少可以改变可观察业务效果的路径分区。

路径数量 20 本身不构成完整性证据。

### 6.4 Aggregate、Read、Write 与状态链

检查全部 13 个 read、11 个 write 和所有 pre-state proof：

- Aggregate 类型是否是正确业务对象，而不是 DTO、请求对象或技术实体误分类。
- identity 是否来自主键、业务键、Repository predicate 或 Task payload，是否混入可变状态。
- 同类型不同实例是否通过 instanceRole 正确区分。
- read 是否真实产生声明的前态。
- `producesPreStateFor` 是否与 write/preStateProof 双向对应。
- 新实体是否使用 `NON_EXISTENT -> CREATED/PERSISTED`。
- 枚举、布尔值和状态维度是否真实存在于当前源码。
- 动态值是否通过 value-flow 表达，而非硬编码具体值。
- 每条链按 `aggregateRef + instanceRole + stateDimension` 连续。
- 同一 Scenario 内的上一写入是否确实发生在下一 transition 之前。
- 回滚路径是否错误保留了本应回滚的本地状态。
- 远程效果是否错误地随本地事务回滚。

特别检查 `opprettBehandling` 中新旧 Behandling、Vedtak、Task 和可选分支，不接受只凭方法名推导状态。

### 6.5 事务与异常

对 5 个 transaction region 分别检查：

- `@Transactional` 实际位于哪个 bean/method。
- 调用是否经过 Spring proxy，是否存在 self-invocation。
- REQUIRED 加入关系是否成立。
- region 的 entry、exit 和 nodeRefs 是否过宽或过窄。
- 远程调用发生在事务内还是事务外，以及本地回滚能否撤销远程效果。
- catch 后是否重新抛出，异常类型是否触发默认回滚。
- checked exception、显式 rollback/noRollback 规则是否有证据。
- Task framework 是否拥有外部事务、何时提交、何时 retry。
- `RETURN`/`THROW` 是否仅作为控制流节点而非事务类型。

不能仅凭“每段包含多个节点”判定事务模型正确。

### 6.6 Interaction 与 value-flow

检查三个权威远程操作及所有相关 wrapper/client：

```text
POST /arkiv/v4
POST /journalpost
POST /oppgave/opprett
```

核验：

- target service 和 endpoint 是否来自真实 client/configuration。
- wrapper 与 transport 是否合并但仍保留完整证据。
- 同一 callsite 是否只有一个 Interaction。
- 相同 endpoint 的不同 purpose 是否正确区分。
- request 字段到 remote request 的 value-flow。
- remote response、异常或 409 recovery 的具体处理。
- correlation 是否真实存在，而不是根据相似字段名猜测。
- locally observable result 是否精确。
- retry、idempotency 和 compensation 是否有源码或框架证据。
- 本地 Spring event 是否被错误列入远程 Interaction。

特别核对 Journal 409：不得把恢复查询虚构成 `/journalpost-query`；必须验证实际请求是否确为 `POST /journalpost` 以及它和 archive 请求的关联方式。

### 6.7 Journal 循环

从源码重新确定：

- iterable、item identity、循环头和退出条件。
- 收件人 journal 循环与 distribution task 循环的先后关系。
- 是否先完成全部 journal，再统一创建 Tasks。
- zero-item 是否真实可达。
- first/middle/last failure 的前缀效果。
- journal 阶段失败是否阻止 task 阶段。
- task 阶段失败时是否保留所有已完成的远程 journal 效果及部分本地 Task。
- `completedItemEffectRefs` 是否指向逐项真实效果。
- `itemBranchRefs` 是否覆盖循环内部的真实分支。

不得仅因 Schema 字段齐全就判定循环正确。

### 6.8 Oppgave 部分成功

验证完整顺序：

```text
Task payload
→ 本地读取/guard
→ 构造远程请求
→ POST /oppgave/opprett
→ 获取 oppgaveId
→ 构造并保存 DbOppgave
```

独立判断：

- 远程调用成功、本地保存失败是否确实形成 PARTIAL_FAILURE。
- 本地事务回滚是否无法撤销远程 Oppgave。
- 重试是否可能再次创建远程 Oppgave。
- 是否存在稳定 idempotency key、查询复用、去重或补偿。
- `oppgaveId -> DbOppgave.gsakId` 的绑定是否准确。

若框架或外部服务契约不足，只能维持 unresolved；不能将风险写成确定事实，也不能宣称已有保证。

### 6.9 六条 Review Queue

逐条裁决：

```text
rq.a.deep-person-basis
rq.a.transaction-runtime
rq.b.external-journal-durability
rq.b.task-framework
rq.c.remote-retry-idempotency
rq.c.partial-success
```

对每条给出：

- 是否确实无法由允许读取的当前仓库证明。
- 是否其实可以通过继续追踪本地源码解决。
- requiredEvidence 是否具体、可获得。
- relatedFactRefs 是否完整且方向正确。
- 未决问题是否影响某条 Scenario 的真实性或仅影响置信度。
- 是否还有应进入队列但被遗漏的问题。

Review Queue 非空不是缺陷；遗漏未知事实或把可证明事实长期留作未知才是缺陷。

### 6.10 Schema、Validator 和测试

先阅读实现，再运行原命令。检查：

- Schema 约束是否真的被 Validator 使用。
- 字段类型错误是否会被静默转换或忽略。
- Graph→Source 是否检查语义证据，还是只检查路径和字符串存在。
- Source→Graph 的分母是否独立于 Builder，还是 Builder 既生产候选又证明自己完整。
- `--mode release` 是否能被伪造独立审查元数据绕过。
- warning 是否会在严格模式真实阻断。
- 18 项负向门禁是否逐项命中对应错误，而不是因无关 Schema 错误通过。
- 三个源码回归是否读取真实 graph/source，还是仅匹配固定字符串。
- 是否有针对硬编码 Builder、遗漏分支、错误调用顺序、过宽事务 region、错误前态和虚假 correlation 的测试。

可以在临时目录中对文档副本进行定点破坏，验证 Validator 是否捕获。报告每个实验改变的事实、预期错误、实际退出码和实际诊断。

### 6.11 范围外可扩展性反例

至少选择一个不在试点中的入口，例如复杂 `iverksettVedtak` 写流程、Scheduler→Task 流程或本地事件监听流程。

目的只是在不生成数据的情况下回答：

- 当前 Schema 能否表达该流程。
- Builder 是否具备发现这种结构的通用能力。
- 当前实现是否明显依赖三个试点类名或固定路径。

范围外反例不计为三流程 census 漏项，但如果它证明设计或 Builder 不能推广，应作为系统性问题报告。

## 七、必须运行的验证

至少运行：

```text
python3 ground-truth/tools/validate_source_semantic_graph_v1.py --self-test
python3 ground-truth/tools/validate_source_semantic_graph_v1.py ground-truth/projects/familie-ba-sak/source-oracle-v1-pilot --project-root . --mode author
python3 ground-truth/tools/validate_source_semantic_graph_v1.py ground-truth/projects/familie-ba-sak/source-oracle-v1-pilot --project-root . --mode release
python3 -m unittest -v ground-truth/tools/tests/test_source_semantic_graph_v1.py
python3 -m unittest -v ground-truth/tools/tests/test_source_fact_cards.py ground-truth/tools/tests/test_source_fact_cards_v2.py ground-truth/tools/tests/test_generation_infrastructure.py
```

如果命令参数与实现不同，先从 `--help` 确认真实接口，再运行等价命令，并在报告中说明差异。

验证 Builder 确定性时只能写到临时目录，连续运行至少两次并比较所有输出哈希。不能覆盖试点目录。

## 八、问题分级

每个问题使用：

- `P0`：会使核心源码事实、路径、状态、事务、Interaction 或闭包结论失真，阻止进入下一阶段。
- `P1`：重要遗漏或错误，会影响一个或多个试点结论，但可局部修复。
- `P2`：报告、可维护性、测试质量或非关键表达问题。

每个问题必须包含：

1. 问题描述。
2. 试点文件中的准确位置。
3. 独立源码证据，精确到文件、行号和 symbol。
4. 实际源码调用路径或控制流。
5. 为什么当前声明不成立。
6. 对 Graph、Scenario、状态链、事务或 Interaction 的影响。
7. 修复方向，但本轮不执行修复。
8. 修复后需要反查的相邻事实，防止引入新问题。

不要只给统计或笼统结论。

## 九、最终判定

必须从以下三项中选择且只能选择一项：

### 1. 试点通过，可进入扩大校准范围阶段

仅当：

- 三个流程的源码事实、路径、状态、事务、循环和 Interaction 均可信。
- Source→Graph 无未裁决遗漏。
- 六条 Review Queue 均合理，且不破坏已声明路径真实性。
- 没有 P0，P1 已不影响扩展。
- Builder、Validator 和 Schema 没有明显的试点硬编码或自证循环。

该结论只允许开始设计/生成范围扩大的 `calibration-v3`，仍不允许直接生成 V8。

### 2. 存在局部问题，修复试点后重新独立审查

适用于事实层架构成立，但少量节点、路径、状态、事务、Interaction、测试或 Review Queue 需要局部修复。

### 3. 仍存在系统性问题，需要重新设计事实层或生成基础设施

适用于共享图并非真实源码图、census 仍由 Builder 自我证明、事务/状态/Interaction 大面积模板化或硬编码、Validator 无法发现语义失真等情况。

## 十、最终报告结构

最终回复按以下结构输出：

```text
# Source Semantic Graph V1 三流程试点独立审查报告

## 最终判定
选择 1/2/3，并用一段话说明原因。

## 审查边界与独立性
列出实际读取内容、禁止内容是否接触、是否修改文件。

## 独立源码事实统计
按三个流程列出独立发现的 call、condition、read、write、interaction、transaction、loop、exit，以及与 51 个 candidate 的差异。

## P0 问题
逐项提供八类证据。

## P1 问题
逐项提供八类证据。

## P2 问题
逐项说明。

## 三个流程逐项审查
分别审查 opprettBehandling、JournalførVedtaksbrevTask、OpprettOppgaveTask。

## 状态链与前态证明
列出每条链的真实性、连续性及反例。

## 事务、循环和部分成功
给出真实边界、顺序与不确定项。

## Interaction 与 correlation
给出去重、endpoint、request/response/value-flow 结论。

## Source→Graph 与 Graph→Source 闭包
列出遗漏、误报、错误合并和 unresolved。

## Review Queue 六项裁决
逐项给出 KEEP、RESOLVABLE_FROM_SOURCE、INCORRECT 或 MISSING_RELATED_FACTS。

## Validator 与测试反证
列出运行结果和临时定点破坏实验。

## 范围外反例
说明能否推广。

## 下一步
只给与最终判定对应的下一步，不修改文件。
```

如果没有发现某一级别问题，明确写“未发现”，不要省略章节。

## 十一、最终约束

- 通过自动测试不等于通过独立源码审查。
- 不接受“YAML 引用闭合”替代源码事实完整。
- 不接受“Builder 找到 51 条且都裁决”替代独立 census。
- 不接受非空 evidence 字段替代真实 value-flow、调用和事务证明。
- 不因 Review Queue 非零直接判定失败。
- 不因当前输出看起来比 calibration-v2 更合理而降低审查标准。
- 本轮不能把生命周期改成 `INDEPENDENTLY_VERIFIED`；只有审查结论为 1 后，下一独立步骤才可执行状态晋级。
- 本轮不修改任何文件。
