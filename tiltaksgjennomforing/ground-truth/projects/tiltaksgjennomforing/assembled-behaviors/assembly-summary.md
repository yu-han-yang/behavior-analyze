# Business Behavior

## 服务主要功能与作用

`tiltaksgjennomforing-api` 是面向劳动市场措施协议执行过程的业务服务，核心对象是协议（Avtale）、协议内容版本（AvtaleInnhold）和补贴期（TilskuddPeriode）。服务负责连接雇主、参与人、导师、NAV 指导员和决定人，支持协议从创建、编辑、批准和签订，到日期或业务内容调整、补贴期处理、注销及软删除的完整生命周期。

该服务不仅保存协议当前状态，还承担业务流程编排作用。它根据当前用户角色和权限决定可见数据及允许执行的操作，在协议发生变化时创建新的内容版本、重新计算或重建补贴期，并在满足条件时推动协议进入下一业务状态。对于需要决定人参与的工资补贴场景，服务负责生成待处理补贴期、执行批准或拒绝决定，并支持退回、重算和异常修复。

在协议主流程之外，服务还负责生成协议 PDF、查询雇主账户和企业资料、维护业务通知、关联归档返回的 journalpostId，以及向 Kafka 和 DVH 等下游发布协议或补贴期消息。管理员接口提供历史数据修复、消息重发和全量数据重放能力。因此，该服务既是措施协议的业务状态管理中心，也是协议业务与身份授权、人员和组织资料、文档归档、通知及数据共享系统之间的协调层。

## Service 涉及的 Business Behavior

当前共组装出 34 个 Business Behavior，可以按服务职责归纳为以下五组：

1. **协议创建与查询。** 包括“创建协议”“查询可访问协议”“保存并重放协议搜索”“查询待决定协议”“生成协议 PDF”和“查询雇主账户”。这一组负责建立协议、按角色和权限返回协议及历史版本、保存可复用的搜索条件，并为决定人、文档生成和雇主账户查询提供业务入口。
2. **协议编辑与审批。** 包括“编辑协议当前内容”“协议参与方批准”“指导员代参与方批准”“撤销协议批准”“缩短协议”“延长协议”“变更已批准协议业务内容”和“变更补贴计算”。这一组负责维护协议内容版本和日期范围，记录各参与方或指导员的批准，支持撤销批准，并在协议内容或补贴计算变化时同步调整相关补贴期。
3. **补贴期及协议生命周期管理。** 包括“将已拒绝补贴期退回决定人”“批准或拒绝补贴期”“注销协议”“软删除协议”“分享协议给参与方”“接管协议”“调整 Arena 迁移日期并重建补贴期”“切换协议补录许可”“变更补贴成本单位”和“刷新协议权威资料”。这一组负责补贴期的送审与决定、协议终止或删除、协议责任人和分享关系变更，以及迁移、补录、成本单位和权威资料刷新等生命周期操作。
4. **身份、通知与归档。** 包括“查询登录用户业务身份”“查询企业资料”“查询和处理业务通知”和“归档协议版本”。这一组为协议业务提供当前用户的角色与权限范围、企业基础资料和通知读取能力，并保存协议内容版本与外部归档记录之间的关联。
5. **管理员修复与消息重放。** 包括“管理员重算工资补贴”“管理员修复补贴期”“扫描补贴期日期异常”“管理员重发补贴期消息”“重放协议数据共享消息”和“重放 DVH 数据仓库消息”。这一组主要用于存量数据校正、异常排查以及异步消息补发，保证历史协议、补贴期和下游数据能够恢复到可继续处理或重新同步的状态。

从整体上看，这 34 个 Behavior 共同覆盖了协议业务的主流程、辅助查询、跨系统协作和运维修复。其中，前四组面向日常业务办理，最后一组主要面向管理员和运维场景。

## 汇总

- Behavior 总数：34

| Behavior | Lifecycle pattern | 关系说明 |
|---|---|---|
| 创建协议 | `CREATE_BY_EMPLOYER | CREATE_BY_ADVISOR | CREATE_MENTOR_AGREEMENT` | 三个入口是不同角色或协议类型的替代创建入口，不要求依次调用。 Arena 清理标记只是指导员创建入口的条件分支，不是独立协议生命周期。 |
| 查询可访问协议 | `INDEPENDENT_READS` | 详情、编号、历史、分页列表和雇主工作台查询互不构成调用顺序。 每个入口独立执行自己的角色和访问范围检查。 |
| 保存并重放协议搜索 | `SAVE_SEARCH -> REPLAY_SEARCH*` | POST 创建或复用保存搜索；GET 只有在已有搜索标识时才会更新统计并重放。 GET 可被直接调用，但不存在的搜索标识只返回空结果。 |
| 查询待决定协议 | `READ` | 单一只读入口，不推进协议或补贴期生命周期。 |
| 生成协议 PDF | `READ` | PDF 按需生成，不形成必须发生的协议状态步骤。 |
| 查询雇主账户 | `READ` | 真实账户与测试实现是同一查询入口的运行时分支。 |
| 编辑协议当前内容 | `VALIDATE? -> UPDATE` | dry-run 是可选预览，不是实际更新的必选前置。 实际更新可直接调用，并按措施类型决定是否重建补贴期。 |
| 协议参与方批准 | `PARTY_APPROVAL* + MENTOR_CONFIDENTIALITY?` | 参与方批准可按业务规则发生多次；导师保密声明是独立可选操作。 满足全部条件时，参与方批准入口可进一步签订协议。 |
| 指导员代参与方批准 | `APPROVE_PARTICIPANT | APPROVE_EMPLOYER | APPROVE_BOTH` | 四条路由是三种代批目标的替代入口，不表示调用先后。 两个代参与人路由共享同一 Endpoint 实现和业务流程。 |
| 撤销协议批准 | `REVOKE` | 撤销只允许在协议签订前发生，不要求先调用本文件中的其他批准入口。 |
| 缩短协议 | `VALIDATE? -> UPDATE` | dry-run 可选；真实缩短可直接执行。 |
| 延长协议 | `VALIDATE? -> UPDATE` | dry-run 可选；真实延长可直接执行。 |
| 变更已批准协议业务内容 | `INDEPENDENT_UPDATE_OPERATIONS` | 六个入口分别修改不同内容维度，没有固定调用顺序。 每次操作都创建新的协议内容版本，并可复用共同校验与失败边界。 |
| 变更补贴计算 | `VALIDATE? -> UPDATE` | dry-run 是可选计算预览；真实变更可直接执行。 |
| 将已拒绝补贴期退回决定人 | `UPDATE` | 单一入口把当前活动拒绝期替换为新的未处理版本。 |
| 批准或拒绝补贴期 | `APPROVE | REJECT` | 批准与拒绝是对同一未处理补贴期的替代决定，不表示先后。 首次批准可以附带签订协议。 |
| 注销协议 | `REVOKE` | 注销结束协议并清理可处理补贴期，是协议生命周期的终止操作。 |
| 软删除协议 | `DELETE` | 软删除后协议不再参与正常业务查询。 |
| 分享协议给参与方 | `TRIGGER*` | 分享可按需重复触发，不改变协议主生命周期。 |
| 接管协议 | `UPDATE` | 接管把协议分配给当前指导员，并按需要重算补贴数据。 |
| 调整 Arena 迁移日期并重建补贴期 | `VALIDATE? -> UPDATE` | dry-run 是可选预览；真实入口可以直接保存迁移日期并按条件重建。 |
| 切换协议补录许可 | `UPDATE*` | 同一入口可独立开启或关闭补录许可。 |
| 变更补贴成本单位 | `UPDATE` | 成本单位更新可独立执行，并会重建未处理补贴期。 |
| 刷新协议权威资料 | `UPDATE*` | 刷新可按需重复执行，不要求位于其他更新操作之前或之后。 |
| 查询登录用户业务身份 | `READ` | 不同角色是同一查询入口的互斥身份分支。 |
| 查询企业资料 | `READ` | 单一外部查询入口，不改变本地业务状态。 |
| 查询和处理业务通知 | `INDEPENDENT_READS_AND_UPDATES` | 三个查询入口与两个已读更新入口没有固定调用顺序。 标记已读可以发生在任一查询之后，也可以直接按已知通知 ID 调用。 |
| 归档协议版本 | `READ_PENDING? -> UPDATE_ARCHIVE_LINK` | GET 可选地发现待归档版本；PUT 可由已知版本直接保存归档关联。 |
| 管理员重算工资补贴 | `RECALCULATE | (VALIDATE_REDUCTION_FIX? -> REPAIR_REDUCTION_DATE)` | 按列表补算缺失金额与修复永久工资补贴降低日期是独立管理员操作。 降低日期 dry-run 只是该修复入口的可选预览。 |
| 管理员修复补贴期 | `INDEPENDENT_REPAIR_OPERATIONS` | 六个管理员入口是针对补贴期的独立修复动作，没有固定调用顺序。 每个入口只依赖自身目标补贴期或协议状态。 |
| 扫描补贴期日期异常 | `VALIDATE` | 扫描只记录运维日志，不修改协议或补贴期。 |
| 管理员重发补贴期消息 | `TRIGGER_APPROVED | TRIGGER_CANCELLED` | 批准消息与取消消息是针对不同消息类型的替代重发入口。 |
| 重放协议数据共享消息 | `TRIGGER_ONE | VALIDATE_ALL | TRIGGER_ALL` | 单协议重发、全量 dry-run 和全量后台重发互不要求顺序。 dry-run 只验证全量快照，不是全量发送的必选前置。 |
| 重放 DVH 数据仓库消息 | `TRIGGER_SELECTED | TRIGGER_ALL` | 指定列表和全量后台入口是替代触发方式，不要求先后。 |

## 对象状态转移汇总

- Behavior 总数：34
- 完成 `objectStateTransitions` 的 Behavior 数量：34
- `involvedObjects` 总数：86
- `transition` 数量：98

### 代表性对象状态链

| Behavior | 对象实例与状态维度 | 状态转移 | 业务含义 |
|---|---|---|---|
| 创建协议 | `Avtale.newAvtale.persistenceLifecycle` | `NON_EXISTENT → EXISTING` | 创建新的协议主记录；同时新建的协议内容、Arena 清理标记和通知分别以自己的实例角色建模。 |
| 创建协议 | `AvtaleInnhold.newAvtaleInnhold.persistenceLifecycle` | `NON_EXISTENT → EXISTING` | 保存协议的首个内容版本，不与协议主记录合并成同一状态链。 |
| 协议参与方批准 | `AvtaleInnhold.currentAvtaleInnhold.callerApproval` | `UNAPPROVED → APPROVED` | 当前调用方完成自己的批准。雇主、参与人和导师等角色由具体 Scenario 与 Guard 区分。 |
| 协议参与方批准 | `AvtaleInnhold.currentAvtaleInnhold.agreementLifecycle` | `UNSIGNED → SIGNED` | 当所有签订条件满足时，协议内容从未签订进入已签订状态。单方批准但条件未齐备的场景不会产生该转移。 |
| 协议参与方批准 | `AvtaleInnhold.currentAvtaleInnhold.mentorConfidentialityApproval` | `UNAPPROVED → APPROVED` | 导师保密声明作为独立状态维度记录，不与协议签订状态混为一体。 |
| 撤销协议批准 | 当前协议内容的参与人、雇主或指导员批准维度 | `{UNAPPROVED, APPROVED} → UNAPPROVED` | `SET` 前态表达撤销操作的幂等性：目标可能尚未批准，也可能已经批准，但操作完成后均为未批准。 |
| 批准或拒绝补贴期 | `TilskuddPeriode.currentTilskuddPeriode.decisionStatus` | `UBEHANDLET → GODKJENT` 或 `UBEHANDLET → AVSLÅTT` | 批准和拒绝是同一未处理补贴期的替代决定路径，不是必须依次经历的状态。 |
| 将已拒绝补贴期退回决定人 | 旧补贴期与新补贴期的活动、存在性维度 | `ACTIVE → INACTIVE`，随后 `NON_EXISTENT → EXISTING` | 退回通过停用旧实例并创建新的未处理实例实现，两个实例的状态链分别记录。 |
| 注销协议 | `TilskuddPeriode.cancelledApprovedTilskuddPeriode.decisionStatus` | `GODKJENT → ANNULLERT` | 注销协议时，已批准但需要取消的补贴期进入已取消状态；协议自身的终止状态另按独立维度记录。 |
| 接管协议 | `Avtale.targetAvtale.assignmentStatus` | `{UNASSIGNED, ASSIGNED_TO_OTHER} → ASSIGNED_TO_CALLER` | 当前指导员接管未分配或由其他人负责的协议。 |
| 查询和处理业务通知 | `Varsel.targetVarsel.readStatus` | `{UNREAD, READ} → READ` | 标记已读允许重复执行，因此前态使用集合约束而不是虚构中间状态。 |
| 重放协议或 DVH 消息 | 新消息记录的持久化维度 | `NON_EXISTENT → EXISTING` | 只有后台任务实际处理到单个协议时才发生，并标记为 `ASYNC_AFTER_HTTP_SUCCESS`；HTTP 返回本身不代表消息已经创建或送达。 |
