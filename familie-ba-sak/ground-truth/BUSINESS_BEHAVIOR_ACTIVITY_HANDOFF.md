# Ground Truth Business Behavior 活动图构建交接说明

## 1. 本文范围

本文只保留从源码构建 Ground Truth Business Behavior 活动流程的工作，包括：

1. 从 `src` 识别全部 HTTP Endpoint；
2. 沿真实调用链为每个 Endpoint 编写源码事实卡；
3. 基于 Endpoint 事实卡人工归纳 Business Behavior；
4. 明确多个 Endpoint 在 Behavior 中是顺序、替代、可选、重复还是独立关系；
5. 将 Endpoint 的条件分支映射为 Behavior 活动图中的判断节点；
6. 描述同步写入、外部调用、异步后续、事务回滚和部分失败；
7. 最终生成便于人工审查的活动流程和 PlantUML 活动图。

以下历史内容不再作为当前方案的一部分：早期 DSL 元模型、Skill 生成结果、V1—V7 自动 Ground Truth 标注试验、Source Fact Card/Source Semantic Graph 试点、PPT 制作过程以及基于单个对象 `from → to` 的状态机设计。

## 2. Ground Truth 基本原则

- Ground Truth 必须来自当前固定版本的 `src`。
- 不允许使用现有 Skill、旧 Business Behavior、历史 annotations 或旧审查结论生成事实。
- Endpoint 事实卡是源码事实中间层，Business Behavior 是人工语义组装层。
- Endpoint 事实卡可以帮助定位，但与源码冲突时以源码为准。
- 不要求一次生成最终结果。允许先得到草稿，再通过人工检查反例和源码证据迭代修正。
- Validator 只能检查格式和部分约束，不能代替人工语义审查。
- 不得为了闭合流程而发明入口、条件、状态、远端目标、失败结果或调用顺序。

## 3. 当前主流程

```text
固定版本 src
    ↓
HTTP Endpoint Census
    ↓
Endpoint 源码事实卡（调用链、分支、写入、外部调用、事务和异步）
    ↓
条件状态影响（每个条件 TRUE/FALSE 对整个执行的影响）
    ↓
人工归纳 Business Behavior
    ↓
Behavior 活动图（操作、判断、合流、失败、异步边界）
    ↓
PlantUML 与人工审查
```

## 4. Endpoint 事实卡结构

现有事实卡按 Controller 保存，每个 Endpoint 固定包含：

1. 实际目的；
2. 输入与校验；
3. 完整调用链；
4. 真实条件分支；
5. 读取；
6. 本地持久化影响；
7. 外部服务调用；
8. 异步后续；
9. 返回、错误和事务可见性；
10. 不确定项；
11. 结构化事实。

原第 11 节是“对象状态事实”。当前方向已经改变：第 11 节应改为“条件状态及其对 Endpoint 执行的影响”。

## 5. Business Behavior 组装规则

一个 Behavior 表示一个清晰的业务目标，不等于一个 Controller，也不等于一个 Endpoint。

多个 Endpoint 只有在共同完成同一业务目标时才能放入同一个 Behavior，并必须说明它们的关系：

- `A -> B`：B 必须在 A 后执行；
- `A? -> B`：A 是 B 的可选预览或校验；
- `A*`：A 可以重复；
- `A | B`：A、B 是替代入口；
- `INDEPENDENT_*`：入口属于同一业务主题，但没有固定顺序；
- `HTTP_TRIGGER -> ASYNC_CONTINUATION`：HTTP 只创建 Task 或启动后台工作；
- `CREATE -> UPDATE* -> DELETE?`：对象或业务记录具有创建、重复修改和可选删除过程。

每个 Endpoint 必须在 Behavior 中拥有自己的 operation。每个 operation 必须包含：

- Endpoint；
- purpose；
- position；
- requires；
- scenarios；
- 带编号的 flow。

每个 flow step 必须直接说明：

- 执行了什么动作；
- 该步骤产生哪些本地写入；
- 该步骤产生哪些外部效果；
- 该步骤产生哪些异步后续；
- 失败时哪些效果提交、回滚或保留。

禁止把所有 `stateChanges` 集中放在 flow 之后，因为这样无法判断是哪一步造成了变化。

## 6. 多 Endpoint Behavior 的可读性要求

当一个 Behavior 包含多个入口时，必须同时提供：

1. `lifecycle.pattern`：总体关系；
2. `lifecycle.description`：解释哪些入口必须按顺序、哪些是替代、哪些可直接调用；
3. 每个 operation 的 `position`；
4. 每个 operation 独立的 `when / flow / outcome`；
5. 不得让一个 Endpoint 的条件、步骤或结果看起来属于另一个 Endpoint。

例如“维护错误币种和 EØS 退款期间”不应只列六个 `entrypoints` 后共用一套 flow，而应拆成错误币种的创建、修改、删除以及 EØS 退款期间的创建、修改、删除六个 operation，再说明两个子生命周期相互独立。

## 7. 活动图必须表达的内容

活动图关注整个 Behavior 的控制流，而不是单个对象的状态机。

必须包含：

- Behavior 开始和结束；
- Endpoint/Operation 节点；
- 关键业务动作；
- 条件判断节点；
- TRUE/FALSE 分支；
- 互斥分支和默认分支；
- 分支重新汇合的位置；
- 业务失败、技术失败、部分失败和 no-op；
- 本地事务提交或回滚；
- 不可回滚的外部效果；
- Task、Kafka 和后台处理边界；
- 多项循环的零项、首项、中间项、末项和中途失败。

## 8. 最新的 state 语义

当前不再把 state 的核心定义为“某个对象从状态 A 变成状态 B”。

当前 state 指：

> 一个影响业务执行的条件，在本次执行中求值为 TRUE 或 FALSE，并由此决定整个 Behavior 后续执行什么、跳过什么、提交什么以及最终得到什么结果。

例如：

```text
条件：是否已经存在活动等待记录

TRUE：
- 立即结束当前流程；
- 不创建等待记录；
- 不修改处理状态；
- 不更新 Gosys；
- 返回业务失败。

FALSE：
- 继续检查期限是否合法；
- 后续条件通过时创建等待记录；
- 修改处理状态；
- 更新 Gosys；
- 返回成功。
```

TRUE/FALSE 是条件求值结果，不是持久化对象状态。对象字段变化仍需记录，但只能作为某个分支的本地效果。

## 9. 两个项目的当前产物

### 9.1 familie-ba-sak

项目根目录：

`/Users/yangyuhan/behavior-analyze/familie-ba-sak`

Endpoint 事实：

- HTTP Endpoint：170；
- `SOURCE_TRACED`：164；
- `NEEDS_REVIEW`：6；
- `PENDING`：0；
- 索引：`ground-truth/projects/familie-ba-sak/endpoint-facts/index.yaml`；
- Controller 事实卡：`ground-truth/projects/familie-ba-sak/endpoint-facts/controllers/`。

已组装 Behavior：

- Behavior：46；
- 文件：`ground-truth/projects/familie-ba-sak/assembled-behaviors/behaviors.yaml`；
- 汇总：`ground-truth/projects/familie-ba-sak/assembled-behaviors/assembly-summary.md`。

46 个 Behavior 已覆盖案件创建、处理创建、人员和申请基础、等待、资格、结果、经济模拟、EØS、决定、文档、Gosys、追偿、投诉、批处理、修复和外部数据提供。

### 9.2 tiltaksgjennomforing

项目根目录：

`/Users/yangyuhan/behavior-analyze/tiltaksgjennomforing`

Endpoint 事实：

- HTTP Endpoint：83；
- `SOURCE_TRACED`：15；
- `NEEDS_REVIEW`：68；
- `PENDING`：0；
- `NEEDS_REVIEW` 主要表示缓存、外部权限、远端通知、Kafka、运行时实现等不能仅凭源码完全确定，并不表示 Endpoint 没有事实卡；
- 索引：`ground-truth/projects/tiltaksgjennomforing/endpoint-facts/index.yaml`；
- Controller 事实卡：`ground-truth/projects/tiltaksgjennomforing/endpoint-facts/controllers/`。

已组装 Behavior：

- Behavior：34；
- 文件：`ground-truth/projects/tiltaksgjennomforing/assembled-behaviors/behaviors.yaml`；
- 汇总：`ground-truth/projects/tiltaksgjennomforing/assembled-behaviors/assembly-summary.md`。

34 个 Behavior 已覆盖协议创建和查询、内容编辑、参与方批准、补贴期决定、注销和删除、通知、归档、管理员修复及消息重放。

## 10. 已被替代但暂时保留的内容

两个 `behaviors.yaml` 当前仍包含 `objectStateTransitions`：

- familie：80 条对象 transition；
- tiltak：98 条对象 transition。

这些内容已经完成过连续性和源码支持检查，但不再是下一阶段活动图的核心模型。暂时不要直接删除，避免丢失已有源码事实；应先完成新的“条件状态影响”事实，再让活动图引用条件分支。验证新模型完整后，再决定是否删除、降级为附录或仅保留对象写入说明。

## 11. 已完成的代表性示例

曾选择 familie 的“暂停、调整等待并恢复处理”作为代表：

- `POST /api/sett-på-vent/{behandlingId}`：创建等待记录、将处理置为等待、更新 Gosys 期限；
- `PUT /api/sett-på-vent/{behandlingId}`：修改期限或原因，不改变主生命周期；
- `PUT /api/sett-på-vent/{behandlingId}/fortsettbehandling`：停用等待记录、恢复处理、更新 Gosys；
- 外部 Gosys 已成功而本地事务失败时属于部分失败。

旧图按 `Behandling` 和 `SettPåVent` 两个对象分别画状态机。下一版应改画为活动图：依次展示“是否已有等待记录”“期限是否合法”“处理是否活动且处于 UTREDES”等判断的 TRUE/FALSE 对整个流程的影响。

## 12. 当前下一步

1. 分别在两个项目上执行“Endpoint 条件状态影响提示词”。
2. 将每个事实卡第 4 节改为清晰的条件表。
3. 用新的第 11 节替换“对象状态事实”。
4. 人工抽查 guard、短路、`when`、Feature Flag、循环和失败位置。
5. 基于新事实修改当前 `behaviors.yaml`，把条件组织成活动图判断节点。
6. 检查每个 TRUE/FALSE 分支的本地写入、外部效果、异步效果和 outcome。
7. 最后生成 PlantUML 活动图。

当前尚未执行第 1 步；两个项目中均不存在 `condition-impact-progress.yaml`。

---

# 提示词 A：重新解析 Endpoint 的条件状态影响

下面提示词应在一个项目一个新对话中执行。

```text
请基于当前项目源码，重新丰富现有 Endpoint 事实卡，使其能够支持后续按“条件状态对整个 Behavior 的影响”组装 Business Behavior 活动图。

项目根目录：<PROJECT_ROOT>
项目名称：<PROJECT_NAME>
源码范围：<PROJECT_ROOT>/src
现有 Endpoint 事实卡：<PROJECT_ROOT>/ground-truth/projects/<PROJECT_NAME>/endpoint-facts

本次直接修改现有 Endpoint 事实卡，不生成新的 Business Behavior，不修改 assembled-behaviors/behaviors.yaml。

一、核心目标

不要再以“某个对象从状态 A 变成状态 B”为主要目标。找出源码中影响业务流程的条件，分析该条件为 TRUE 或 FALSE 时，整个 Endpoint 的后续执行路径、持久化写入、外部调用、异步操作、返回结果和失败边界分别发生什么变化。

每个条件必须回答：
1. 判断了什么；
2. 依赖哪些输入、查询结果或运行时状态；
3. TRUE 时执行和跳过什么；
4. FALSE 时执行和跳过什么；
5. 是否终止或重新汇合；
6. 本地写入、外部调用和异步后续分别是什么；
7. outcome 是 CONTINUE、SUCCESS、BUSINESS_FAILURE、TECHNICAL_FAILURE、PARTIAL_FAILURE、NO_OP、EARLY_RETURN 还是 ASYNC_SCHEDULED；
8. 哪些效果提交、回滚或保留。

二、事实约束

- 当前 src 是最终事实来源。
- 现有事实卡只用于导航；与源码冲突时按源码修正。
- 禁止读取 assembled-behaviors、旧 Business Behavior、objectStateTransitions、旧 annotations、历史审查结论和 Skill 结果。
- 必须沿 Controller、Service、Repository、接口实现、扩展函数、scope function、回调和异步入口追踪真实调用链。
- 无法由源码确定的运行时事实标记 NEEDS_REVIEW，不得猜测。

三、纳入范围

分析 if/else、when、Elvis、提前返回、业务 guard、require/check、权限和角色、Feature Flag、存在性判断、集合 empty/any/all/none、远端结果、循环、retry、fallback、catch 和异步回调。

只纳入会改变后续步骤、本地写入、外部调用、异步操作、结果、事务或循环控制的条件。日志文本、调试信息、无业务影响的格式化和局部变量判断不单独建模。

四、复合条件

- A && B、A || B 必须保留短路顺序。
- 如果 A、B 的影响不同，则拆成父子条件。
- else-if 和 when 必须记录匹配顺序、互斥关系和默认分支。
- 不能把互斥分支写成可同时成立。

五、循环

循环必须覆盖空集合、首项、中间项、末项和中途失败，并说明已完成项目的本地效果是否回滚、远端效果是否保留、剩余项目是否继续。

六、事实卡修改

保留第 1—10 节总体结构：
- 第 3 节保留完整调用链；
- 第 4 节改为条件表；
- 第 9 节保留事务、失败和结果可见性；
- 第 10 节保留不确定项；
- 用“### 11. 条件状态及其对 Endpoint 执行的影响”替换原“对象状态事实”。

第 4 节至少包含：

| 条件 | TRUE 对整个执行的影响 | FALSE 对整个执行的影响 | 是否重新汇合 |
|---|---|---|---|

七、第 11 节 YAML

conditionImpactFacts:
  endpoint: "HTTP_METHOD /path"
  conditions:
    - id: C01
      name: 人工可读的条件名称
      kind: GUARD | EXISTENCE | ROLE | PERMISSION | FEATURE_FLAG | BUSINESS_RULE | REMOTE_RESULT | EMPTY_CHECK | LOOP_CONDITION | RETRY_CONDITION | SWITCH_BRANCH | EARLY_RETURN | OTHER
      expression: 源码条件表达式
      source:
        path: src/...
        lines: 起止行
        method: 方法名
      evaluatedAt:
        order: 1
        phase: BEFORE_ANY_EFFECT | BEFORE_LOCAL_WRITE | AFTER_LOCAL_WRITE | BEFORE_EXTERNAL_CALL | AFTER_EXTERNAL_CALL | IN_LOOP | IN_ASYNC_CONTINUATION | DURING_RESPONSE_BUILDING
      dependsOn: []
      parentCondition: null
      evaluatedWhen: ALWAYS
      trueBranch:
        meaning: 条件为真的业务含义
        execution:
          executes: []
          skips: []
        localEffects: []
        externalEffects: []
        asyncEffects: []
        outcome: CONTINUE
        terminal: false
        continuesTo: C02
        transactionEffect:
          localCommit: false
          localRollback: false
          retainedExternalEffects: []
      falseBranch:
        meaning: 条件为假的业务含义
        execution:
          executes: []
          skips: []
        localEffects: []
        externalEffects: []
        asyncEffects: []
        outcome: CONTINUE
        terminal: false
        continuesTo: C02
        transactionEffect:
          localCommit: false
          localRollback: false
          retainedExternalEffects: []
      rejoinsAt: null
  conditionGroups: []
  successPaths: []
  failurePoints: []
  unresolved: []

如果 Endpoint 没有影响业务流程的条件，使用 conditions: []，并通过 straightLineExecution.orderedEffects 描述直线流程。

八、重要规则

- TRUE/FALSE 是条件求值，不是对象生命周期状态。
- 一个条件只记录一次，统一描述对所有对象、外部调用和结果的影响。
- 字段变化放入分支 localEffects，不再构造对象 from/to 状态链。
- 必须区分未执行某一步与执行后失败。
- 不同失败位置造成的已完成效果不同，不能统一合并。
- 本地回滚不能错误撤销已完成的远端效果。

九、进度和产物

新增 endpoint-facts/condition-impact-progress.yaml，每个 Endpoint 标记 PENDING、SOURCE_TRACED 或 NEEDS_REVIEW。

新增 endpoint-facts/condition-impact-summary.md，统计 Endpoint、条件、guard、Feature Flag、权限、循环、终止分支、合流、部分失败和直线型 Endpoint 数量。

十、自查

- 每个 Endpoint 只有一个第 11 节；
- 所有 Endpoint 均进入进度文件；
- PENDING=0；
- 每个条件有源码位置并同时描述 TRUE/FALSE；
- 条件和短路顺序与源码一致；
- else-if/when 互斥关系正确；
- 循环和失败位置完整；
- 本地、外部和异步效果分离；
- YAML 可解析；
- 没有读取旧 Behavior 推导事实；
- 没有生成或修改 Business Behavior。

最后报告完成数量、条件分类、NEEDS_REVIEW、自查结果、文件路径，并明确本轮没有生成 Business Behavior。
```

参数：

- familie：`PROJECT_ROOT=/Users/yangyuhan/behavior-analyze/familie-ba-sak`，`PROJECT_NAME=familie-ba-sak`
- tiltak：`PROJECT_ROOT=/Users/yangyuhan/behavior-analyze/tiltaksgjennomforing`，`PROJECT_NAME=tiltaksgjennomforing`

---

# 提示词 B：基于条件事实修改当前 Behavior 为活动图模型

提示词 A 完成并通过人工抽查后，再执行下面的提示词。该提示词尚未在两个项目执行。

```text
请基于已经完成的 Endpoint 条件状态事实，直接修改当前 assembled-behaviors/behaviors.yaml，将 Business Behavior 的核心表达从“对象状态转移集合”调整为“条件驱动的活动流程”。

项目根目录：<PROJECT_ROOT>
项目名称：<PROJECT_NAME>
Endpoint 事实：<PROJECT_ROOT>/ground-truth/projects/<PROJECT_NAME>/endpoint-facts
当前 Behavior：<PROJECT_ROOT>/ground-truth/projects/<PROJECT_NAME>/assembled-behaviors/behaviors.yaml

一、事实来源

- 以 Endpoint 事实卡第 1—11 节为主要输入。
- src 只用于抽查和解决事实卡内部矛盾。
- 不使用旧 annotations、Skill 结果、历史 Ground Truth 或外部推测。
- 不根据旧 objectStateTransitions 推导条件。

二、保留内容

保留当前 Behavior 的 name、goal、lifecycle、involvedObjects、operations、scenarios 和已有可验证的 flow 动作。不要重新发明 Behavior 边界，也不要无理由合并或拆分 Behavior。

三、活动图建模

为每个 Behavior 新增 activityModel：

activityModel:
  startNode: N_START
  nodes:
    - id: N_START
      kind: START
    - id: N_OP_1
      kind: OPERATION
      endpoint: HTTP_METHOD /path
      label: 人工可读名称
    - id: N_C_1
      kind: DECISION
      condition: 条件名称
      expression: 源码表达式
    - id: N_A_1
      kind: ACTION
      label: 业务动作
      localEffects: []
      externalEffects: []
      asyncEffects: []
    - id: N_M_1
      kind: MERGE
    - id: N_END_SUCCESS
      kind: END
      outcome: SUCCESS
  edges:
    - from: N_START
      to: N_OP_1
    - from: N_C_1
      to: N_A_1
      when: TRUE
    - from: N_C_1
      to: N_END_BUSINESS_FAILURE
      when: FALSE

允许的 node kind：START、OPERATION、DECISION、ACTION、EXTERNAL_CALL、ASYNC_SCHEDULE、LOOP、MERGE、TRANSACTION_COMMIT、END。

四、组装规则

- 一个 Endpoint 对应一个 OPERATION 节点，可由多个场景进入。
- Endpoint 内的条件按源码求值顺序连接。
- TRUE/FALSE 必须各有明确 edge。
- else-if/when 使用有序 DECISION 节点，不能同时命中。
- 分支重新汇合时显式使用 MERGE。
- 终止分支直接进入带 outcome 的 END。
- 可选 Endpoint、替代 Endpoint、重复 Endpoint 和异步入口必须符合 lifecycle.pattern。
- flow 中每个动作必须能对应到 ACTION、EXTERNAL_CALL 或 ASYNC_SCHEDULE。
- 每个本地写入、外部效果和异步效果必须挂在产生它的节点上。
- PARTIAL_FAILURE 必须显示已保留的远端效果和未提交/已回滚的本地效果。
- HTTP_TRIGGER 只画到 Task 或后台工作成功安排；后台结果使用异步边界，不作为同步成功结果。

五、旧对象状态字段

暂时保留旧 objectStateTransitions，但增加：

objectStateTransitionsStatus: LEGACY_SUPPORTING_FACTS

activityModel 不得依赖旧对象状态链闭合。完成新活动图验证前不要删除旧字段。

六、可读性

- 节点名称使用业务语言，不使用类名堆叠。
- Endpoint 必须显示在 OPERATION 节点中。
- 条件必须写成可理解的问题。
- TRUE/FALSE 分支必须说明业务含义。
- 多 Endpoint Behavior 必须能直接看出入口顺序、替代和独立关系。
- 不增加 ref、evidenceRef、confidence 等影响阅读但非当前必需的字段。

七、自查

- 每个 Behavior 有且只有一个 START；
- 每个可达路径最终进入 END 或明确的异步边界；
- 每个 DECISION 同时有 TRUE/FALSE，或 when 的全部互斥分支和默认分支；
- 没有无来源条件；
- 没有孤立节点；
- 没有跨 Endpoint 伪造调用顺序；
- operation/scenario/flow 与 activityModel 一致；
- 成功、业务失败、技术失败、部分失败、no-op 均未错误合并；
- YAML 可解析；
- Endpoint 覆盖与修改前一致。

修改 assembly-summary.md，补充活动图节点、判断、边、终止结果、异步边界和 NEEDS_REVIEW 统计。最后报告修改文件、统计、自查结果和仍需人工确认的问题。
```

---

# 提示词 C：为一个 Behavior 生成 PlantUML 活动图

```text
请从当前 assembled-behaviors/behaviors.yaml 中读取指定 Behavior：<BEHAVIOR_NAME>。

只依据该 Behavior 的 lifecycle、operations、scenarios、flow 和 activityModel 生成 PlantUML 活动图代码，不修改文件。

要求：
- 显示 Behavior 开始和结束；
- 每个 Endpoint 使用独立的 operation/partition 标识；
- 按源码顺序显示动作；
- 条件使用 if/elseif/else，并在箭头上显示 TRUE/FALSE 的业务含义；
- 显示分支合流；
- 显示本地写入、外部调用和异步调度，但保持文字简洁；
- SUCCESS、BUSINESS_FAILURE、TECHNICAL_FAILURE、PARTIAL_FAILURE 和 NO_OP 使用不同结束节点；
- 部分失败必须注明保留的外部效果和回滚的本地效果；
- HTTP 只安排 Task 时，不得把后台完成结果画成同步结果；
- 不按单个对象绘制状态机；
- 输出可直接渲染的完整 @startuml ... @enduml 代码。
```

## 13. 新对话的最短启动提示词

在新对话中可以直接输入：

```text
请先完整阅读：
/Users/yangyuhan/behavior-analyze/familie-ba-sak/ground-truth/BUSINESS_BEHAVIOR_ACTIVITY_HANDOFF.md

该文件是当前 Ground Truth Business Behavior 活动图工作的唯一对话交接依据。请忽略旧的 V1—V7 标注、Skill 生成和以单个对象为中心的状态机方案。

当前先执行文件中的“提示词 A”，目标项目为：<familie-ba-sak 或 tiltaksgjennomforing>。
开始前先核对项目路径、Endpoint index 和事实卡结构；完成后按提示词自查。不要生成或修改 Business Behavior。
```
