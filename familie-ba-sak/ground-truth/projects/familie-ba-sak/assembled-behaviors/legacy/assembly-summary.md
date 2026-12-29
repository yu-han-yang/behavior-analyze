# Business Behavior

## 服务主要功能与作用

`familie-ba-sak` 是面向儿童补贴业务的案件与处理服务，核心对象包括业务案件（Fagsak）、处理（Behandling）、资格评估、处理结果、决定及支付相关数据。服务负责将申请、出生事件、过渡补贴决定和投诉重新评估等业务入口转化为可执行的处理流程，并维护处理从创建、资料登记、资格评估、结果推导、决定复核到终止或完成的状态变化。

在处理过程中，该服务统一管理申请人与儿童等人员基础、机构和监护信息、处理主题、负责单位及等待状态；根据业务规则维护资格期间、EØS 能力和差额计算数据，推导福利结果、决定期间和信件理由，并通过经济模拟和支付命令与外部经济系统协作。对于需要人工干预的场景，服务支持支付份额调整、小儿附加补贴修正、补发或决定修正、错误币种期间、EØS 退款期间以及补贴期和支付数据修复。

该服务还承担跨系统业务协调职责，包括生成、预览、归档和发送信件，分配或完成 Gosys 任务，向追偿和投诉系统创建外部处理，以及响应人员身份变化。对外则为 Infotrygd、Bisys、养老金和税务系统提供案件、人员或支付期间数据，并通过异步 Task、Kafka 消息和批处理完成年度导出、统计补发、费率调整及经济一致性核对。因此，`familie-ba-sak` 既是儿童补贴案件的业务状态管理中心，也是人员资料、决定、支付、文档、任务和外部数据交换之间的流程协调层。

## Service 涉及的 Business Behavior

当前共组装出 46 个 Business Behavior，可以按服务职责归纳为以下七组：

1. **案件、处理创建与事件接入。** 包括“获取或创建业务案件”“创建或复用处理”“接收出生事件并安排异步处理”“接收过渡补贴决定并调整小儿附加补贴”和“响应投诉系统创建重新评估”。这一组负责建立案件和处理实例，接收外部业务事件，并将需要较长时间执行的工作转换为后台 Task 或后续处理流程。
2. **申请基础、人员资料与处理控制。** 包括“登记申请基础”“登记机构与监护信息”“维护处理人员基础”“修改处理主题”“修改处理负责单位”和“暂停、调整等待并恢复处理”。这一组维护处理开始阶段所需的申请与人员资料，同时控制处理分类、组织归属和人工等待状态。
3. **资格评估、结果推导与经济模拟。** 包括“维护其他资格评估”“维护资格期间”“完成资格评估步骤”“推导并保存处理结果”“查询或刷新经济模拟”“维护人工支付份额调整”和“人工修正小儿附加补贴月份”。这一组从资格事实形成处理结果和支付基础，并支持结果校验、经济模拟及必要的人工修正。
4. **EØS 计算、修正记录与决定处理。** 包括“维护 EØS 能力时间线”“维护 EØS 外国期间金额”“维护 EØS 汇率”“维护补发修正记录”“维护决定修正记录”“维护错误币种期间”“维护 EØS 退款期间”“维护决定期间与信件理由”和“提交复核并执行决定”。这一组维护跨境差额计算和各类修正基础，生成决定期间与理由，并完成从提交决定人到批准或退回的决定流程。
5. **处理终止、文档、任务及外部业务协作。** 包括“终止处理并完成相关工作”“维护人工信件收件人”“生成、预览并发送信件”“归档来件并关联案件处理”“分配、释放并完成 Gosys 任务”“评估并发起追偿处理”和“创建并查询外部投诉处理”。这一组负责处理结束和人工工作收尾，并协调信件、归档、任务、追偿及投诉系统。
6. **批处理、统计补发和数据修复。** 包括“执行费率调整处理”“运行经济一致性核对”“补发福利决定统计”“修复并重发支付命令”“修复案件持续状态”“回填支付日期范围”和“响应人员身份变更事件”。这一组面向批量业务变化、数据一致性检查、统计或支付消息补发以及存量数据修复，保证历史案件能够继续处理并与下游保持一致。
7. **外部查询与数据提供。** 包括“查询 Infotrygd 案件与福利”“向 Bisys 提供扩展补贴期间”“向养老金系统查询儿童补贴数据”“安排养老金年度人员导出”和“向税务系统提供扩展补贴人员和期间”。这一组将本地案件和支付信息与历史福利系统及外部业务方连接，为其他系统提供同步查询或异步批量数据。

从整体上看，这 46 个 Behavior 覆盖了儿童补贴案件的核心处理链、人工调整与复核、决定和支付协作、文档与任务处理、外部数据服务以及运维修复。其中，前五组构成日常案件办理主流程，后两组主要承担批量修复、统计补发和跨系统数据交换。

## 汇总

- Behavior 数量：46

| Behavior | Lifecycle pattern | 关系说明 |
|---|---|---|
| 获取或创建业务案件 | `GET_EXISTING | CREATE` | 同一入口根据案件是否已存在选择复用或创建，不表示两个独立 HTTP 步骤。 |
| 创建或复用处理 | `REUSE_EARLY_ACTIVE | CREATE` | 同一入口优先复用可重置的早期活动处理，否则创建新处理；不可复用活动处理会阻止创建。 |
| 接收出生事件并安排异步处理 | `HTTP_TRIGGER -> ASYNC_CONTINUATION` | HTTP 只保存出生事件 Task；案件处理由后台继续。 |
| 接收过渡补贴决定并调整小儿附加补贴 | `HTTP_TRIGGER -> ASYNC_CONTINUATION` | HTTP 只安排事件 Task；自动处理、决定和经济实施不是同步结果。 |
| 响应投诉系统创建重新评估 | `VALIDATE? -> CREATE` | GET 可选地判断能否创建；POST 可以直接执行并再次应用业务校验。 |
| 登记申请基础 | `UPDATE*` | 申请基础可以重复登记或替换；相同申请不产生变化。 |
| 登记机构与监护信息 | `UPDATE` | 机构或监护信息独立于申请和人员基础维护。 |
| 维护处理人员基础 | `INDEPENDENT_PERSON_FOUNDATION_UPDATES` | 增加儿童、刷新登记资料和登记死亡日期是人员基础上的独立更新，没有固定调用顺序。 |
| 修改处理主题 | `UPDATE*` | 处理主题可独立修改，并同步受影响的 Gosys 任务。 |
| 修改处理负责单位 | `UPDATE*` | 负责单位修改独立于处理主题，并单独同步 Gosys 任务。 |
| 暂停、调整等待并恢复处理 | `PAUSE -> UPDATE_WAIT* -> RESUME?` | 暂停必须先创建活动等待记录；等待期限可修改零次或多次，之后可恢复处理。 |
| 维护其他资格评估 | `UPDATE*` | 其他评估可独立修改，不自动重置资格期间或决定数据。 |
| 维护资格期间 | `CREATE | UPDATE | DELETE` | 资格期间可新增、修改、清空或删除；这些入口没有固定调用顺序，但都要求处理可编辑。 |
| 完成资格评估步骤 | `APPROVE -> DERIVE_CONTINUATION` | 入口完成资格评估步骤，并可继续推导支付、决定期间和模拟。 |
| 推导并保存处理结果 | `VALIDATE? -> UPDATE` | 结果校验是可选前置；真实结果推导可直接执行。 |
| 查询或刷新经济模拟 | `READ | REFRESH` | 同一 GET 入口根据模拟是否需要刷新选择只读返回或重新调用 Oppdrag。 |
| 维护人工支付份额调整 | `CREATE -> UPDATE* -> DELETE? | RESET` | 支付调整可创建、修改和删除；显式回退入口只重置处理步骤和派生数据。 |
| 人工修正小儿附加补贴月份 | `CREATE | DELETE` | 增加与移除月份是替代修改，不要求固定顺序。 |
| 维护 EØS 能力时间线 | `UPDATE* | DELETE` | 能力时间线拥有独立更新和删除入口；变更时同步其依赖并回退结果。 |
| 维护 EØS 外国期间金额 | `UPDATE* | DELETE` | 外国期间金额拥有独立更新和删除入口，并可同步汇率。 |
| 维护 EØS 汇率 | `UPDATE* | DELETE` | 汇率拥有独立更新和删除入口；更新时可以查询 ECB。 |
| 维护补发修正记录 | `CREATE -> REVOKE?` | 补发修正拥有独立创建和停用生命周期。 |
| 维护决定修正记录 | `CREATE -> REVOKE?` | 决定修正拥有独立创建和停用生命周期。 |
| 维护错误币种期间 | `CREATE -> UPDATE* -> DELETE?` | 错误币种期间拥有独立的创建、更新和删除生命周期。 |
| 维护 EØS 退款期间 | `CREATE -> UPDATE* -> DELETE?` | EØS 退款期间拥有独立的创建、更新和删除生命周期。 |
| 维护决定期间与信件理由 | `REBUILD_PERIODS | UPDATE_REASONS*` | 重建决定期间与维护既有期间理由是独立入口；理由更新要求目标期间已存在。 |
| 提交复核并执行决定 | `SUBMIT -> (APPROVE | REJECT)` | 处理必须先发送给决定人；随后执行入口按复核结论批准或退回。 |
| 终止处理并完成相关工作 | `REVOKE -> ASYNC_CONTINUATION?` | 终止处理可以同步结束，也可以创建信件分发等异步后续。 |
| 维护人工信件收件人 | `CREATE -> DELETE?` | 人工收件人拥有独立创建和删除生命周期。 |
| 生成、预览并发送信件 | `INDEPENDENT_DOCUMENT_OPERATIONS` | 决定信生成、两种预览和两种正式发送入口没有固定调用顺序；预览不是发送的必选前置。 |
| 归档来件并关联案件处理 | `ARCHIVE_AND_LINK | COMPLETE_TASK_AND_LINK` | 两个入口是不同调用上下文下的替代归档入口，不要求依次执行。 |
| 分配、释放并完成 Gosys 任务 | `INDEPENDENT_TASK_OPERATIONS` | 完成、分配、清除分配、移除应用标记和批量完成没有固定顺序；每个入口依赖当前任务状态。 |
| 评估并发起追偿处理 | `ASSESS -> TRIGGER_RECOVERY?` | 福利处理先保存追偿选择；满足外部条件时可另行创建追偿系统任务。 |
| 创建并查询外部投诉处理 | `CREATE -> READ*` | 创建外部投诉处理后可以查询；查询也可独立执行。 |
| 执行费率调整处理 | `VALIDATE? -> (TRIGGER | EXECUTE) | TERMINATE_OVERDUE` | 资格检查可选；费率调整可异步安排或同步执行，超期终止是独立触发。 |
| 运行经济一致性核对 | `TRIGGER_REAL | TRIGGER_DRY_RUN` | 正式运行与 dry-run 都创建批次和 Task，是替代触发方式；dry-run 不调用 Oppdrag。 |
| 补发福利决定统计 | `FILTER_OR_TRIGGER` | 带 dryRun 参数的入口可只筛选或创建 Task；另外两个入口直接安排补发。 |
| 修复并重发支付命令 | `INDEPENDENT_REPAIR_OPERATIONS` | 生成缺失命令、重发单个修正命令和批量重发是独立修复入口。 |
| 修复案件持续状态 | `UPDATE*` | 案件持续状态修复独立于支付日期范围回填。 |
| 回填支付日期范围 | `UPDATE_ONE | UPDATE_BATCH` | 单个和批量回填是替代入口，不要求先后。 |
| 响应人员身份变更事件 | `HTTP_TRIGGER -> ASYNC_CONTINUATION` | HTTP 保存延迟 Task；身份切换由 Task 后续完成。 |
| 查询 Infotrygd 案件与福利 | `INDEPENDENT_READS` | 持续案件、案件历史和福利记录是三个独立查询入口。 |
| 向 Bisys 提供扩展补贴期间 | `READ` | 单一查询入口合并本地和 Infotrygd 期间。 |
| 向养老金系统查询儿童补贴数据 | `READ` | 同步查询入口独立返回相关案件的支付期间。 |
| 安排养老金年度人员导出 | `HTTP_TRIGGER -> ASYNC_CONTINUATION` | HTTP 只保存年度导出 Task；人员查询和 Kafka 批次发送在后台发生。 |
| 向税务系统提供扩展补贴人员和期间 | `INDEPENDENT_READS` | 年度人员和指定人员期间是独立查询；真实或测试数据由运行时分支决定。 |

## 对象状态转移汇总

- Behavior 总数：46
- 已完成 `objectStateTransitions` 的 Behavior 数量：46
- `involvedObjects` 总数：166
- transition 数量：80

### 代表性对象状态链

| Behavior | 对象实例与状态维度 | 状态转移 | 业务含义 |
|---|---|---|---|
| 获取或创建业务案件 | `Fagsak.newFagsak.persistenceLifecycle` | `NON_EXISTENT → EXISTING` | 不存在可复用案件时创建新的持久化业务案件。 |
| 创建或复用处理 | `Behandling.previousActiveBehandling.activeStatus` | `ACTIVE → INACTIVE` | 创建新处理前停用先前的活动处理；该实例与随后创建的 `newBehandling` 分开建模。 |
| 创建或复用处理 | `Behandling.newBehandling.persistenceLifecycle` | `NON_EXISTENT → EXISTING` | 创建新的处理实例；复用早期活动处理的分支不会伪造这条创建转移。 |
| 暂停、调整等待并恢复处理 | `Behandling.targetBehandling.lifecycleStatus` | `UTREDES → SATT_PÅ_VENT → UTREDES` | 表示处理被暂停并在满足条件后恢复。等待记录自身另以 `SettPåVent.activeStatus` 表示 `NON_EXISTENT → ACTIVE` 和 `ACTIVE → INACTIVE`。 |
| 提交复核并执行决定 | `Behandling.targetBehandling.lifecycleStatus` | `status == UTREDES and decision guards pass → FATTER_VEDTAK` | 前态由源码谓词约束，因此标记为 `PREDICATE` 和 `CONSTRAINT_BASED`，没有虚构一个额外状态。 |
| 终止处理并完成相关工作 | `Behandling.targetBehandling.lifecycleStatus` | `status != AVSLUTTET → AVSLUTTET` | 无信件和需要发送终止信两条活动分支最终都提交相同的处理终态。 |
| 分配、释放并完成 Gosys 任务 | `Oppgave.targetOppgave.assignmentStatus` | `UNASSIGNED → ASSIGNED` 或 `ASSIGNED → UNASSIGNED` | 分配与释放属于同一对象的互斥操作路径，不被解释为每个任务都必须依次经历的固定流程。 |
| 分配、释放并完成 Gosys 任务 | `Oppgave.targetOppgave.completionStatus` | `OPEN → COMPLETED` | 完成任务与人员分配是不同状态维度，分别建模。 |
| 维护人工信件收件人 | `Brevmottaker` 的新实例或目标实例 | `NON_EXISTENT → EXISTING` 或 `EXISTING → DELETED` | 新增和删除分别作用于不同实例角色，删除不会与创建错误拼接。 |
| 异步事件和批处理入口 | `Task.createdTask.executionLifecycle` | `NON_EXISTENT → SCHEDULED` | HTTP 成功仅证明 Task 已保存；Task 后续对案件、支付、信件或外部系统产生的效果不作为 HTTP 已完成状态。 |
