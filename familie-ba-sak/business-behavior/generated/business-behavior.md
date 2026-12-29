# familie-ba-sak 业务行为

本报告只展示以状态迁移为核心的 BusinessBehavior；纯读取能力保留在 Operation 清单中。

## 行为目录

| ID | 名称 | 目标 |
|---|---|---|
| B01 | 获取或创建专业案件 | 为人员和案件类型返回唯一的活动专业案件；不存在时创建初始案件。 |
| B02 | 创建或重置案件处理 | 在专业案件上建立可调查的活动处理，或复用尚未进入决定阶段的活动处理。 |
| B03 | 暂停调查中的处理 | 将可暂停处理置于人工等待状态，同时保存等待期限并延长相关工作任务。 |
| B04 | 恢复人工暂停处理 | 关闭活动人工暂停记录，将处理恢复为调查状态并重新设置工作任务期限。 |
| B05 | 提交决定给审批人 | 在业务资料完整时建立双人控制，并将调查中的处理移交给独立审批人。 |
| B06 | 审批处理决定 | 由不同审批人批准决定并启动执行，或驳回决定回到调查修订。 |
| B07 | 异步执行决定并完成处理 | 将已批准决定送往经济系统，等待确认，归档并分发信函，最后关闭处理与更新案件状态。 |
| B08 | 终止并关闭处理 | 在尚未产生不可逆外部效果时记录终止结果，结束相关任务并关闭处理。 |
| B09 | 归档来文并完成关联任务 | 将来文关联到同一案件的处理，完成外部来文归档，随后完成对应工作任务。 |
| B10 | 执行经济一致性对账 | 领取每日批次，按数据块向经济系统发送开始、数据和结束消息，并仅在全部数据送达后完成批次。 |
| B11 | 执行自动费率变更 | 对持续案件建立唯一费率运行，判定是否可自动处理，并记录已接受、已完成或被开放处理阻塞的终态。 |
| B12 | 关闭已无持续支付的案件 | 周期性识别没有当前或未来支付的持续案件并将其关闭。 |

## B01 获取或创建专业案件

目标：为人员和案件类型返回唯一的活动专业案件；不存在时创建初始案件。

触发：`op.fagsak.get-or-create`

涉及服务：`svc.familie-ba-sak`

状态范围：`agg.fagsak`

### 初始状态


#### 主状态转移链

1. 读取 op.fagsak.get-or-create
2. 校验 机构案件必须提供组织号，且请求满足案件唯一性约束。
3. agg.fagsak: ABSENT → OPPRETTET
4. 返回 outcome.case.created

#### 备选路径：已存在匹配案件

1. 读取 op.fagsak.get-or-create
2. 校验 返回已有案件而不创建重复记录。
3. 返回 outcome.case.reused
触发条件：查找到同一所有者、案件类型和机构维度的未归档案件。

### 状态转移图

```mermaid
flowchart LR
  S["Initial state"]
  P0_0["读取 op.fagsak.get-or-create"]
  S --> P0_0
  P0_1["校验 机构案件必须提供组织号，且请求满足案件唯一性约束。"]
  P0_0 --> P0_1
  P0_2["agg.fagsak: ABSENT → OPPRETTET"]
  P0_1 --> P0_2
  P0_3["返回 outcome.case.created"]
  P0_2 --> P0_3
  O_0_outcome_case_created(["SUCCESS: 新案件已创建并返回。"])
  P0_3 --> O_0_outcome_case_created
  P1_0["读取 op.fagsak.get-or-create"]
  S -->|"查找到同一所有者、案件类型和机构维度的未归档案件。"| P1_0
  P1_1["校验 返回已有案件而不创建重复记录。"]
  P1_0 --> P1_1
  P1_2["返回 outcome.case.reused"]
  P1_1 --> P1_2
  O_1_outcome_case_reused(["SUCCESS: 返回已有案件，没有新增重复案件。"])
  P1_2 --> O_1_outcome_case_reused
```

### 结果

| 类型 | 路径 | 最终状态 | 业务结果 |
|---|---|---|---|
| SUCCESS | main | agg.fagsak=OPPRETTET | 新案件已创建并返回。 |
| SUCCESS | existing-case |  | 返回已有案件，没有新增重复案件。 |

证据：`ev.fagsak.controller`, `ev.fagsak.service`, `ev.fagsak.entity`

## B02 创建或重置案件处理

目标：在专业案件上建立可调查的活动处理，或复用尚未进入决定阶段的活动处理。

触发：`op.behandling.create`

涉及服务：`svc.familie-ba-sak`, `svc.oppgave`

状态范围：`agg.fagsak`, `agg.behandling`, `agg.vedtak`

### 初始状态


#### 主状态转移链

1. 读取 op.fagsak.get
2. 校验 目标案件存在且没有阻止新建的后期活动处理。
3. agg.behandling: ABSENT → UTREDES
4. agg.vedtak: ABSENT → DRAFT
5. 创建任务 op.external.oppgave.create
6. 返回 outcome.treatment.created

#### 备选路径：重置较早阶段的活动处理

1. 读取 op.fagsak.get
2. agg.behandling: ANY → UTREDES
3. 返回 outcome.treatment.reset
触发条件：已有活动处理尚未到 BESLUTTE_VEDTAK，允许返回第一步骤继续调查。

#### 备选路径：后期活动处理阻止创建

1. 读取 op.fagsak.get
2. 校验 不得并行创建另一个活动处理。
3. 返回 outcome.treatment.conflict
触发条件：活动处理已经进入决定或后续阶段。

### 状态转移图

```mermaid
flowchart LR
  S["Initial state"]
  P0_0["读取 op.fagsak.get"]
  S --> P0_0
  P0_1["校验 目标案件存在且没有阻止新建的后期活动处理。"]
  P0_0 --> P0_1
  P0_2["agg.behandling: ABSENT → UTREDES"]
  P0_1 --> P0_2
  P0_3["agg.vedtak: ABSENT → DRAFT"]
  P0_2 --> P0_3
  P0_4["创建任务 op.external.oppgave.create"]
  P0_3 --> P0_4
  P0_5["返回 outcome.treatment.created"]
  P0_4 --> P0_5
  O_0_outcome_treatment_created(["SUCCESS: 新活动处理与决定草稿已建立。"])
  P0_5 --> O_0_outcome_treatment_created
  P1_0["读取 op.fagsak.get"]
  S -->|"已有活动处理尚未到 BESLUTTE_VEDTAK，允许返回第一步骤继续调查。"| P1_0
  P1_1["agg.behandling: ANY → UTREDES"]
  P1_0 --> P1_1
  P1_2["返回 outcome.treatment.reset"]
  P1_1 --> P1_2
  O_1_outcome_treatment_reset(["SUCCESS: 复用活动处理并回到调查状态。"])
  P1_2 --> O_1_outcome_treatment_reset
  P2_0["读取 op.fagsak.get"]
  S -->|"活动处理已经进入决定或后续阶段。"| P2_0
  P2_1["校验 不得并行创建另一个活动处理。"]
  P2_0 --> P2_1
  P2_2["返回 outcome.treatment.conflict"]
  P2_1 --> P2_2
  O_2_outcome_treatment_conflict(["BUSINESS_FAILURE: 未创建新处理，已有后期活动处理保持不变。"])
  P2_2 --> O_2_outcome_treatment_conflict
```

### 结果

| 类型 | 路径 | 最终状态 | 业务结果 |
|---|---|---|---|
| SUCCESS | main | agg.behandling=UTREDES; agg.vedtak=DRAFT | 新活动处理与决定草稿已建立。 |
| SUCCESS | reset-early-active | agg.behandling=UTREDES | 复用活动处理并回到调查状态。 |
| BUSINESS_FAILURE | advanced-active-conflict |  | 未创建新处理，已有后期活动处理保持不变。 |

证据：`ev.behandling.controller`, `ev.behandling.service`, `ev.behandling.entity`

## B03 暂停调查中的处理

目标：将可暂停处理置于人工等待状态，同时保存等待期限并延长相关工作任务。

触发：`op.behandling.pause`

涉及服务：`svc.familie-ba-sak`, `svc.oppgave`

状态范围：`agg.behandling`, `agg.pause-record`

### 初始状态

- `agg.behandling = UTREDES`

#### 主状态转移链

1. 校验 处理处于 UTREDES、期限不早于今天且不存在活动暂停记录。
2. agg.pause-record: ABSENT → ACTIVE
3. agg.behandling: UTREDES → SATT_PÅ_VENT
4. 调用 op.external.oppgave.update
5. 返回 outcome.pause.active

#### 备选路径：暂停前置条件不满足

1. 校验 必须满足状态、唯一活动暂停和期限规则。
2. 返回 outcome.pause.rejected
触发条件：处理不是 UTREDES、已有活动暂停或期限已过去。

### 状态转移图

```mermaid
flowchart LR
  S["agg.behandling=UTREDES"]
  P0_0["校验 处理处于 UTREDES、期限不早于今天且不存在活动暂停记录。"]
  S --> P0_0
  P0_1["agg.pause-record: ABSENT → ACTIVE"]
  P0_0 --> P0_1
  P0_2["agg.behandling: UTREDES → SATT_PÅ_VENT"]
  P0_1 --> P0_2
  P0_3["调用 op.external.oppgave.update"]
  P0_2 --> P0_3
  P0_4["返回 outcome.pause.active"]
  P0_3 --> P0_4
  O_0_outcome_pause_active(["SUCCESS: 暂停记录已激活，处理进入等待状态。"])
  P0_4 --> O_0_outcome_pause_active
  P1_0["校验 必须满足状态、唯一活动暂停和期限规则。"]
  S -->|"处理不是 UTREDES、已有活动暂停或期限已过去。"| P1_0
  P1_1["返回 outcome.pause.rejected"]
  P1_0 --> P1_1
  O_1_outcome_pause_rejected(["BUSINESS_FAILURE: 处理和暂停记录均未改变。"])
  P1_1 --> O_1_outcome_pause_rejected
```

### 结果

| 类型 | 路径 | 最终状态 | 业务结果 |
|---|---|---|---|
| SUCCESS | main | agg.behandling=SATT_PÅ_VENT; agg.pause-record=ACTIVE | 暂停记录已激活，处理进入等待状态。 |
| BUSINESS_FAILURE | pause-rejected | agg.behandling=UTREDES | 处理和暂停记录均未改变。 |

证据：`ev.pause.controller`, `ev.pause.service`, `ev.pause.validation`, `ev.pause.test`

## B04 恢复人工暂停处理

目标：关闭活动人工暂停记录，将处理恢复为调查状态并重新设置工作任务期限。

触发：`op.behandling.resume`

涉及服务：`svc.familie-ba-sak`, `svc.oppgave`

状态范围：`agg.behandling`, `agg.pause-record`

### 初始状态

- `agg.behandling = SATT_PÅ_VENT`
- `agg.pause-record = ACTIVE`

#### 主状态转移链

1. 校验 存在活动人工暂停记录，且处理状态为 SATT_PÅ_VENT。
2. agg.pause-record: ANY → CLOSED
3. agg.behandling: SATT_PÅ_VENT → UTREDES
4. 调用 op.external.oppgave.update
5. 返回 outcome.resume.success

#### 备选路径：机器暂停不能人工恢复

1. 校验 人工恢复入口不接受机器暂停状态。
2. 返回 outcome.resume.rejected
触发条件：处理状态为 SATT_PÅ_MASKINELL_VENT。

### 状态转移图

```mermaid
flowchart LR
  S["agg.behandling=SATT_PÅ_VENT<br/>agg.pause-record=ACTIVE"]
  P0_0["校验 存在活动人工暂停记录，且处理状态为 SATT_PÅ_VENT。"]
  S --> P0_0
  P0_1["agg.pause-record: ANY → CLOSED"]
  P0_0 --> P0_1
  P0_2["agg.behandling: SATT_PÅ_VENT → UTREDES"]
  P0_1 --> P0_2
  P0_3["调用 op.external.oppgave.update"]
  P0_2 --> P0_3
  P0_4["返回 outcome.resume.success"]
  P0_3 --> P0_4
  O_0_outcome_resume_success(["SUCCESS: 暂停关闭且处理恢复调查。"])
  P0_4 --> O_0_outcome_resume_success
  P1_0["校验 人工恢复入口不接受机器暂停状态。"]
  S -->|"处理状态为 SATT_PÅ_MASKINELL_VENT。"| P1_0
  P1_1["返回 outcome.resume.rejected"]
  P1_0 --> P1_1
  O_1_outcome_resume_rejected(["BUSINESS_FAILURE: 机器暂停处理保持不变。"])
  P1_1 --> O_1_outcome_resume_rejected
```

### 结果

| 类型 | 路径 | 最终状态 | 业务结果 |
|---|---|---|---|
| SUCCESS | main | agg.behandling=UTREDES; agg.pause-record=CLOSED | 暂停关闭且处理恢复调查。 |
| BUSINESS_FAILURE | machine-wait-rejected | agg.behandling=SATT_PÅ_MASKINELL_VENT | 机器暂停处理保持不变。 |

证据：`ev.pause.controller`, `ev.pause.service`, `ev.pause.validation`, `ev.pause.test`

## B05 提交决定给审批人

目标：在业务资料完整时建立双人控制，并将调查中的处理移交给独立审批人。

触发：`op.behandling.submit-decision`

涉及服务：`svc.familie-ba-sak`, `svc.oppgave`

状态范围：`agg.behandling`, `agg.approval`

### 初始状态

- `agg.behandling = UTREDES`

#### 主状态转移链

1. 校验 收件人、资格评估、派生结果、步骤顺序与步骤完成状态全部有效。
2. agg.approval: ABSENT → PROPOSED
3. agg.behandling: UTREDES → FATTER_VEDTAK
4. 创建任务 op.external.oppgave.create
5. 人工任务 human-task.approve-decision
6. 返回 outcome.submit.awaiting-approval

#### 备选路径：决定基础资料不完整

1. 校验 所有决定基础校验均须通过。
2. 返回 outcome.submit.rejected
触发条件：任一收件人、评估、结果或步骤校验失败。

### 状态转移图

```mermaid
flowchart LR
  S["agg.behandling=UTREDES"]
  P0_0["校验 收件人、资格评估、派生结果、步骤顺序与步骤完成状态全部有效。"]
  S --> P0_0
  P0_1["agg.approval: ABSENT → PROPOSED"]
  P0_0 --> P0_1
  P0_2["agg.behandling: UTREDES → FATTER_VEDTAK"]
  P0_1 --> P0_2
  P0_3["创建任务 op.external.oppgave.create"]
  P0_2 --> P0_3
  P0_4["人工任务 human-task.approve-decision"]
  P0_3 --> P0_4
  P0_5["返回 outcome.submit.awaiting-approval"]
  P0_4 --> P0_5
  O_0_outcome_submit_awaiting_approval(["ACCEPTED: 处理已提交，等待独立审批人作出决定。"])
  P0_5 --> O_0_outcome_submit_awaiting_approval
  P1_0["校验 所有决定基础校验均须通过。"]
  S -->|"任一收件人、评估、结果或步骤校验失败。"| P1_0
  P1_1["返回 outcome.submit.rejected"]
  P1_0 --> P1_1
  O_1_outcome_submit_rejected(["BUSINESS_FAILURE: 未建立审批记录，处理继续调查。"])
  P1_1 --> O_1_outcome_submit_rejected
```

### 结果

| 类型 | 路径 | 最终状态 | 业务结果 |
|---|---|---|---|
| ACCEPTED | main | agg.behandling=FATTER_VEDTAK; agg.approval=PROPOSED | 处理已提交，等待独立审批人作出决定。 |
| BUSINESS_FAILURE | invalid-decision-basis | agg.behandling=UTREDES | 未建立审批记录，处理继续调查。 |

证据：`ev.submit.service`, `ev.behandling.service`, `ev.approval.service`

## B06 审批处理决定

目标：由不同审批人批准决定并启动执行，或驳回决定回到调查修订。

触发：`op.behandling.decide`

涉及服务：`svc.familie-ba-sak`

状态范围：`agg.behandling`, `agg.approval`, `agg.vedtak`

### 初始状态

- `agg.behandling = FATTER_VEDTAK`
- `agg.approval = PROPOSED`
- `agg.vedtak = DRAFT`

#### 主状态转移链

1. 校验 当前审批人与提案处理人不同，处理尚未执行或结束。
2. agg.approval: PROPOSED → APPROVED
3. agg.vedtak: DRAFT → DECIDED
4. agg.behandling: FATTER_VEDTAK → IVERKSETTER_VEDTAK
5. 创建任务 op.task.implement-payment
6. 返回 outcome.decision.approved-payment

#### 备选路径：批准但没有支付变化

1. 校验 审批人与提案人不同，处理仍处于 FATTER_VEDTAK。
2. agg.approval: PROPOSED → APPROVED
3. agg.vedtak: DRAFT → DECIDED
4. agg.behandling: FATTER_VEDTAK → IVERKSETTER_VEDTAK
5. 创建任务 op.task.journal-decision-letter
6. 返回 outcome.decision.approved-no-payment
触发条件：决定获批且无需向经济系统发送新支付指令。

#### 备选路径：驳回并退回修订

1. 校验 审批人与提案处理人不同。
2. agg.approval: PROPOSED → REJECTED
3. agg.vedtak: DRAFT → SUPERSEDED
4. agg.behandling: FATTER_VEDTAK → UTREDES
5. 返回 outcome.decision.rejected
触发条件：审批决定为 UNDERKJENT。

#### 备选路径：提案人与审批人相同

1. 校验 提案处理人与决定审批人必须不同。
2. 返回 outcome.decision.forbidden
触发条件：当前身份与双人控制中的 saksbehandlerId 相同。

### 状态转移图

```mermaid
flowchart LR
  S["agg.behandling=FATTER_VEDTAK<br/>agg.approval=PROPOSED<br/>agg.vedtak=DRAFT"]
  P0_0["校验 当前审批人与提案处理人不同，处理尚未执行或结束。"]
  S --> P0_0
  P0_1["agg.approval: PROPOSED → APPROVED"]
  P0_0 --> P0_1
  P0_2["agg.vedtak: DRAFT → DECIDED"]
  P0_1 --> P0_2
  P0_3["agg.behandling: FATTER_VEDTAK → IVERKSETTER_VEDTAK"]
  P0_2 --> P0_3
  P0_4["创建任务 op.task.implement-payment"]
  P0_3 --> P0_4
  P0_5["返回 outcome.decision.approved-payment"]
  P0_4 --> P0_5
  O_0_outcome_decision_approved_payment(["ACCEPTED: 决定已批准，支付执行已进入异步任务链。"])
  P0_5 --> O_0_outcome_decision_approved_payment
  P1_0["校验 审批人与提案人不同，处理仍处于 FATTER_VEDTAK。"]
  S -->|"决定获批且无需向经济系统发送新支付指令。"| P1_0
  P1_1["agg.approval: PROPOSED → APPROVED"]
  P1_0 --> P1_1
  P1_2["agg.vedtak: DRAFT → DECIDED"]
  P1_1 --> P1_2
  P1_3["agg.behandling: FATTER_VEDTAK → IVERKSETTER_VEDTAK"]
  P1_2 --> P1_3
  P1_4["创建任务 op.task.journal-decision-letter"]
  P1_3 --> P1_4
  P1_5["返回 outcome.decision.approved-no-payment"]
  P1_4 --> P1_5
  O_1_outcome_decision_approved_no_payment(["ACCEPTED: 决定已批准并直接进入信函处理。"])
  P1_5 --> O_1_outcome_decision_approved_no_payment
  P2_0["校验 审批人与提案处理人不同。"]
  S -->|"审批决定为 UNDERKJENT。"| P2_0
  P2_1["agg.approval: PROPOSED → REJECTED"]
  P2_0 --> P2_1
  P2_2["agg.vedtak: DRAFT → SUPERSEDED"]
  P2_1 --> P2_2
  P2_3["agg.behandling: FATTER_VEDTAK → UTREDES"]
  P2_2 --> P2_3
  P2_4["返回 outcome.decision.rejected"]
  P2_3 --> P2_4
  O_2_outcome_decision_rejected(["SUCCESS: 决定被驳回，处理回到调查修订。"])
  P2_4 --> O_2_outcome_decision_rejected
  P3_0["校验 提案处理人与决定审批人必须不同。"]
  S -->|"当前身份与双人控制中的 saksbehandlerId 相同。"| P3_0
  P3_1["返回 outcome.decision.forbidden"]
  P3_0 --> P3_1
  O_3_outcome_decision_forbidden(["BUSINESS_FAILURE: 审批未记录，所有聚合保持待审批状态。"])
  P3_1 --> O_3_outcome_decision_forbidden
```

### 结果

| 类型 | 路径 | 最终状态 | 业务结果 |
|---|---|---|---|
| ACCEPTED | main | agg.behandling=IVERKSETTER_VEDTAK; agg.approval=APPROVED; agg.vedtak=DECIDED | 决定已批准，支付执行已进入异步任务链。 |
| ACCEPTED | approved-without-payment-change | agg.behandling=IVERKSETTER_VEDTAK; agg.approval=APPROVED; agg.vedtak=DECIDED | 决定已批准并直接进入信函处理。 |
| SUCCESS | rejected-for-rework | agg.behandling=UTREDES; agg.approval=REJECTED; agg.vedtak=SUPERSEDED | 决定被驳回，处理回到调查修订。 |
| BUSINESS_FAILURE | same-person-forbidden | agg.behandling=FATTER_VEDTAK; agg.approval=PROPOSED; agg.vedtak=DRAFT | 审批未记录，所有聚合保持待审批状态。 |

证据：`ev.approval.service`, `ev.decision.service`, `ev.decision.test`

## B07 异步执行决定并完成处理

目标：将已批准决定送往经济系统，等待确认，归档并分发信函，最后关闭处理与更新案件状态。

触发：`op.task.implement-payment`

涉及服务：`svc.familie-ba-sak`, `svc.economy`, `svc.journal-archive`

状态范围：`agg.behandling`, `agg.fagsak`, `agg.approval`, `agg.vedtak`

### 初始状态

- `agg.behandling = IVERKSETTER_VEDTAK`
- `agg.approval = APPROVED`
- `agg.vedtak = DECIDED`

#### 主状态转移链

1. 校验 支付份额不超过百分之百，且存在有效 APPROVED 双人控制。
2. 调用 op.external.economy.implement
3. 创建任务 op.task.poll-payment-status
4. 等待 经济系统返回最终支付状态。
5. 读取 op.external.economy.status
6. 创建任务 op.task.journal-decision-letter
7. 调用 op.external.journal.archive-outgoing
8. 创建任务 op.task.distribute-decision-letter
9. 创建任务 op.task.finish-treatment
10. agg.behandling: IVERKSETTER_VEDTAK → AVSLUTTET
11. agg.fagsak: ANY → LØPENDE
12. 返回 outcome.implementation.finished-running

#### 备选路径：完成处理并关闭无持续支付案件

1. 调用 op.external.economy.implement
2. 创建任务 op.task.poll-payment-status
3. 等待 经济系统返回 KVITTERT_OK。
4. 创建任务 op.task.journal-decision-letter
5. 创建任务 op.task.finish-treatment
6. agg.behandling: IVERKSETTER_VEDTAK → AVSLUTTET
7. agg.fagsak: ANY → AVSLUTTET
8. 返回 outcome.implementation.finished-closed
触发条件：支付确认、信函链均成功，但最新决定没有当前或未来支付。

#### 备选路径：经济系统仍排队

1. 调用 op.external.economy.implement
2. 创建任务 op.task.poll-payment-status
3. 等待 LAGT_PÅ_KØ 时按已运行时长延后一分钟或十五分钟重试。
4. 返回 outcome.implementation.pending
触发条件：状态查询返回 LAGT_PÅ_KØ。

#### 备选路径：支付状态需要人工跟进

1. 调用 op.external.economy.implement
2. 创建任务 op.task.poll-payment-status
3. 读取 op.external.economy.status
4. 返回 outcome.implementation.manual
触发条件：状态既不是 KVITTERT_OK 也不是 LAGT_PÅ_KØ。

### 状态转移图

```mermaid
flowchart LR
  S["agg.behandling=IVERKSETTER_VEDTAK<br/>agg.approval=APPROVED<br/>agg.vedtak=DECIDED"]
  P0_0["校验 支付份额不超过百分之百，且存在有效 APPROVED 双人控制。"]
  S --> P0_0
  P0_1["调用 op.external.economy.implement"]
  P0_0 --> P0_1
  P0_2["创建任务 op.task.poll-payment-status"]
  P0_1 --> P0_2
  P0_3["等待 经济系统返回最终支付状态。"]
  P0_2 --> P0_3
  P0_4["读取 op.external.economy.status"]
  P0_3 --> P0_4
  P0_5["创建任务 op.task.journal-decision-letter"]
  P0_4 --> P0_5
  P0_6["调用 op.external.journal.archive-outgoing"]
  P0_5 --> P0_6
  P0_7["创建任务 op.task.distribute-decision-letter"]
  P0_6 --> P0_7
  P0_8["创建任务 op.task.finish-treatment"]
  P0_7 --> P0_8
  P0_9["agg.behandling: IVERKSETTER_VEDTAK → AVSLUTTET"]
  P0_8 --> P0_9
  P0_10["agg.fagsak: ANY → LØPENDE"]
  P0_9 --> P0_10
  P0_11["返回 outcome.implementation.finished-running"]
  P0_10 --> P0_11
  O_0_outcome_implementation_finished_running(["SUCCESS: 决定已执行、信函已处理、处理已关闭且案件继续运行。"])
  P0_11 --> O_0_outcome_implementation_finished_running
  P1_0["调用 op.external.economy.implement"]
  S -->|"支付确认、信函链均成功，但最新决定没有当前或未来支付。"| P1_0
  P1_1["创建任务 op.task.poll-payment-status"]
  P1_0 --> P1_1
  P1_2["等待 经济系统返回 KVITTERT_OK。"]
  P1_1 --> P1_2
  P1_3["创建任务 op.task.journal-decision-letter"]
  P1_2 --> P1_3
  P1_4["创建任务 op.task.finish-treatment"]
  P1_3 --> P1_4
  P1_5["agg.behandling: IVERKSETTER_VEDTAK → AVSLUTTET"]
  P1_4 --> P1_5
  P1_6["agg.fagsak: ANY → AVSLUTTET"]
  P1_5 --> P1_6
  P1_7["返回 outcome.implementation.finished-closed"]
  P1_6 --> P1_7
  O_1_outcome_implementation_finished_closed(["SUCCESS: 决定链完成，处理和无持续支付案件均已关闭。"])
  P1_7 --> O_1_outcome_implementation_finished_closed
  P2_0["调用 op.external.economy.implement"]
  S -->|"状态查询返回 LAGT_PÅ_KØ。"| P2_0
  P2_1["创建任务 op.task.poll-payment-status"]
  P2_0 --> P2_1
  P2_2["等待 LAGT_PÅ_KØ 时按已运行时长延后一分钟或十五分钟重试。"]
  P2_1 --> P2_2
  P2_3["返回 outcome.implementation.pending"]
  P2_2 --> P2_3
  O_2_outcome_implementation_pending(["ACCEPTED: 支付仍在经济系统队列中，状态任务计划重试。"])
  P2_3 --> O_2_outcome_implementation_pending
  P3_0["调用 op.external.economy.implement"]
  S -->|"状态既不是 KVITTERT_OK 也不是 LAGT_PÅ_KØ。"| P3_0
  P3_1["创建任务 op.task.poll-payment-status"]
  P3_0 --> P3_1
  P3_2["读取 op.external.economy.status"]
  P3_1 --> P3_2
  P3_3["返回 outcome.implementation.manual"]
  P3_2 --> P3_3
  O_3_outcome_implementation_manual(["PARTIAL_FAILURE: 支付指令已发送但确认失败，后续信函与关闭步骤未执行。"])
  P3_3 --> O_3_outcome_implementation_manual
```

### 结果

| 类型 | 路径 | 最终状态 | 业务结果 |
|---|---|---|---|
| SUCCESS | main | agg.behandling=AVSLUTTET; agg.fagsak=LØPENDE; agg.vedtak=DECIDED | 决定已执行、信函已处理、处理已关闭且案件继续运行。 |
| SUCCESS | finished-and-closed-case | agg.behandling=AVSLUTTET; agg.fagsak=AVSLUTTET; agg.vedtak=DECIDED | 决定链完成，处理和无持续支付案件均已关闭。 |
| ACCEPTED | payment-queued | agg.behandling=IVERKSETTER_VEDTAK; agg.vedtak=DECIDED | 支付仍在经济系统队列中，状态任务计划重试。 |
| PARTIAL_FAILURE | payment-manual-follow-up | agg.behandling=IVERKSETTER_VEDTAK; agg.vedtak=DECIDED | 支付指令已发送但确认失败，后续信函与关闭步骤未执行。 |

证据：`ev.payment.task`, `ev.payment.service`, `ev.payment-status.step`, `ev.finish.step`

## B08 终止并关闭处理

目标：在尚未产生不可逆外部效果时记录终止结果，结束相关任务并关闭处理。

触发：`op.behandling.dismiss`

涉及服务：`svc.familie-ba-sak`, `svc.oppgave`

状态范围：`agg.behandling`, `agg.fagsak`

### 初始状态


#### 主状态转移链

1. 校验 处理尚未发送经济系统、决定信尚未归档或分发，且调用者允许使用指定终止原因。
2. 保存对应 HENLAGT_* 处理结果、终止步骤与原因，并完成开放工作任务。
3. 创建任务 op.task.journal-decision-letter
4. agg.behandling: ANY → AVSLUTTET
5. agg.fagsak: ANY → AVSLUTTET
6. 返回 outcome.dismissal.closed

#### 备选路径：外部执行已开始

1. 校验 终止只允许发生在外部执行和信函不可逆效果之前。
2. 返回 outcome.dismissal.rejected
触发条件：支付已发送、决定信已归档或已经分发。

### 状态转移图

```mermaid
flowchart LR
  S["Initial state"]
  P0_0["校验 处理尚未发送经济系统、决定信尚未归档或分发，且调用者允许使用指定终止原因。"]
  S --> P0_0
  P0_1["保存对应 HENLAGT_* 处理结果、终止步骤与原因，并完成开放工作任务。"]
  P0_0 --> P0_1
  P0_2["创建任务 op.task.journal-decision-letter"]
  P0_1 --> P0_2
  P0_3["agg.behandling: ANY → AVSLUTTET"]
  P0_2 --> P0_3
  P0_4["agg.fagsak: ANY → AVSLUTTET"]
  P0_3 --> P0_4
  P0_5["返回 outcome.dismissal.closed"]
  P0_4 --> P0_5
  O_0_outcome_dismissal_closed(["SUCCESS: 终止原因已保存，处理及必要时案件已关闭。"])
  P0_5 --> O_0_outcome_dismissal_closed
  P1_0["校验 终止只允许发生在外部执行和信函不可逆效果之前。"]
  S -->|"支付已发送、决定信已归档或已经分发。"| P1_0
  P1_1["返回 outcome.dismissal.rejected"]
  P1_0 --> P1_1
  O_1_outcome_dismissal_rejected(["BUSINESS_FAILURE: 终止被拒绝，已开始的执行链保持不变。"])
  P1_1 --> O_1_outcome_dismissal_rejected
```

### 结果

| 类型 | 路径 | 最终状态 | 业务结果 |
|---|---|---|---|
| SUCCESS | main | agg.behandling=AVSLUTTET; agg.fagsak=AVSLUTTET | 终止原因已保存，处理及必要时案件已关闭。 |
| BUSINESS_FAILURE | external-effect-already-started |  | 终止被拒绝，已开始的执行链保持不变。 |

证据：`ev.dismiss.service`, `ev.finish.step`, `ev.behandling.step-controller`

## B09 归档来文并完成关联任务

目标：将来文关联到同一案件的处理，完成外部来文归档，随后完成对应工作任务。

触发：`op.journal.archive`

涉及服务：`svc.familie-ba-sak`, `svc.journal-archive`, `svc.oppgave`

状态范围：`agg.journal-link`, `agg.external-journalpost`, `agg.external-work-item`, `agg.fagsak`, `agg.behandling`

### 初始状态

- `agg.external-journalpost = ANY`
- `agg.external-work-item = OPEN`

#### 主状态转移链

1. 读取 op.external.journal.get
2. 校验 所有文档有标题，接收日期存在，且所选处理属于同一案件。
3. agg.journal-link: ABSENT → LINKED
4. 调用 op.external.journal.update
5. agg.external-journalpost: ANY → FERDIGSTILT
6. agg.external-work-item: OPEN → COMPLETED
7. 返回 outcome.journal.archived

#### 备选路径：来文已完成的恢复路径

1. 读取 op.external.journal.get
2. agg.journal-link: ABSENT → LINKED
3. 读取 op.external.journal.get
4. agg.external-work-item: OPEN → COMPLETED
5. 返回 outcome.journal.recovered
触发条件：更新或完成来文调用失败，但重新查询显示外部来文已是 FERDIGSTILT。

#### 备选路径：来文归档业务校验失败

1. 校验 标题、接收日期和同案件约束必须完整。
2. 返回 outcome.journal.rejected
触发条件：文档标题、接收日期或同案件约束不满足。

#### 备选路径：外部来文未完成

1. 读取 op.external.journal.get
2. 调用 op.external.journal.update
3. 读取 op.external.journal.get
4. 返回 outcome.journal.partial
触发条件：外部更新或完成调用失败，重新查询仍不是 FERDIGSTILT。

### 状态转移图

```mermaid
flowchart LR
  S["agg.external-journalpost=ANY<br/>agg.external-work-item=OPEN"]
  P0_0["读取 op.external.journal.get"]
  S --> P0_0
  P0_1["校验 所有文档有标题，接收日期存在，且所选处理属于同一案件。"]
  P0_0 --> P0_1
  P0_2["agg.journal-link: ABSENT → LINKED"]
  P0_1 --> P0_2
  P0_3["调用 op.external.journal.update"]
  P0_2 --> P0_3
  P0_4["agg.external-journalpost: ANY → FERDIGSTILT"]
  P0_3 --> P0_4
  P0_5["agg.external-work-item: OPEN → COMPLETED"]
  P0_4 --> P0_5
  P0_6["返回 outcome.journal.archived"]
  P0_5 --> P0_6
  O_0_outcome_journal_archived(["SUCCESS: 本地关联、外部来文和工作任务全部完成。"])
  P0_6 --> O_0_outcome_journal_archived
  P1_0["读取 op.external.journal.get"]
  S -->|"更新或完成来文调用失败，但重新查询显示外部来文已是 FERDIGSTILT。"| P1_0
  P1_1["agg.journal-link: ABSENT → LINKED"]
  P1_0 --> P1_1
  P1_2["读取 op.external.journal.get"]
  P1_1 --> P1_2
  P1_3["agg.external-work-item: OPEN → COMPLETED"]
  P1_2 --> P1_3
  P1_4["返回 outcome.journal.recovered"]
  P1_3 --> P1_4
  O_1_outcome_journal_recovered(["SUCCESS: 已由前次尝试完成的来文被识别，工作任务得到补充完成。"])
  P1_4 --> O_1_outcome_journal_recovered
  P2_0["校验 标题、接收日期和同案件约束必须完整。"]
  S -->|"文档标题、接收日期或同案件约束不满足。"| P2_0
  P2_1["返回 outcome.journal.rejected"]
  P2_0 --> P2_1
  O_2_outcome_journal_rejected(["BUSINESS_FAILURE: 未建立关联，也未请求完成外部任务。"])
  P2_1 --> O_2_outcome_journal_rejected
  P3_0["读取 op.external.journal.get"]
  S -->|"外部更新或完成调用失败，重新查询仍不是 FERDIGSTILT。"| P3_0
  P3_1["调用 op.external.journal.update"]
  P3_0 --> P3_1
  P3_2["读取 op.external.journal.get"]
  P3_1 --> P3_2
  P3_3["返回 outcome.journal.partial"]
  P3_2 --> P3_3
  O_3_outcome_journal_partial(["PARTIAL_FAILURE: 外部来文未确认完成，关联任务保持开放。"])
  P3_3 --> O_3_outcome_journal_partial
```

### 结果

| 类型 | 路径 | 最终状态 | 业务结果 |
|---|---|---|---|
| SUCCESS | main | agg.journal-link=LINKED; agg.external-journalpost=FERDIGSTILT; agg.external-work-item=COMPLETED | 本地关联、外部来文和工作任务全部完成。 |
| SUCCESS | already-completed-recovery | agg.journal-link=LINKED; agg.external-journalpost=FERDIGSTILT; agg.external-work-item=COMPLETED | 已由前次尝试完成的来文被识别，工作任务得到补充完成。 |
| BUSINESS_FAILURE | invalid-journal-request | agg.external-work-item=OPEN | 未建立关联，也未请求完成外部任务。 |
| PARTIAL_FAILURE | external-journal-failure | agg.external-work-item=OPEN | 外部来文未确认完成，关联任务保持开放。 |

证据：`ev.journal.controller`, `ev.journal.service`, `ev.journal.test`

## B10 执行经济一致性对账

目标：领取每日批次，按数据块向经济系统发送开始、数据和结束消息，并仅在全部数据送达后完成批次。

触发：`op.schedule.reconciliation`

涉及服务：`svc.familie-ba-sak`, `svc.economy`

状态范围：`agg.reconciliation-batch`, `agg.reconciliation-chunk`

### 初始状态

- `agg.reconciliation-batch = LEDIG`

#### 主状态转移链

1. agg.reconciliation-batch: LEDIG → TATT
2. 创建任务 op.task.reconciliation-start
3. 调用 op.external.economy.reconcile-start
4. 查询相关支付期间并按配置块大小建立 DataChunk 与数据任务。
5. 创建任务 op.task.reconciliation-data
6. 调用 op.external.economy.reconcile-data
7. agg.reconciliation-chunk: PENDING → SENT
8. 创建任务 op.task.reconciliation-finish
9. 调用 op.external.economy.reconcile-finish
10. agg.reconciliation-batch: TATT → FERDIG
11. 返回 outcome.reconciliation.finished

#### 备选路径：结束任务等待未发送数据块

1. agg.reconciliation-batch: LEDIG → TATT
2. 创建任务 op.task.reconciliation-start
3. 等待 任一数据块仍未发送时，结束任务延后十五分钟重试。
4. 返回 outcome.reconciliation.pending
触发条件：结束任务执行时仍存在 erSendt=false 的数据块。

### 状态转移图

```mermaid
flowchart LR
  S["agg.reconciliation-batch=LEDIG"]
  P0_0["agg.reconciliation-batch: LEDIG → TATT"]
  S --> P0_0
  P0_1["创建任务 op.task.reconciliation-start"]
  P0_0 --> P0_1
  P0_2["调用 op.external.economy.reconcile-start"]
  P0_1 --> P0_2
  P0_3["查询相关支付期间并按配置块大小建立 DataChunk 与数据任务。"]
  P0_2 --> P0_3
  P0_4["创建任务 op.task.reconciliation-data"]
  P0_3 --> P0_4
  P0_5["调用 op.external.economy.reconcile-data"]
  P0_4 --> P0_5
  P0_6["agg.reconciliation-chunk: PENDING → SENT"]
  P0_5 --> P0_6
  P0_7["创建任务 op.task.reconciliation-finish"]
  P0_6 --> P0_7
  P0_8["调用 op.external.economy.reconcile-finish"]
  P0_7 --> P0_8
  P0_9["agg.reconciliation-batch: TATT → FERDIG"]
  P0_8 --> P0_9
  P0_10["返回 outcome.reconciliation.finished"]
  P0_9 --> P0_10
  O_0_outcome_reconciliation_finished(["SUCCESS: 所有数据块与结束消息已发送，批次完成。"])
  P0_10 --> O_0_outcome_reconciliation_finished
  P1_0["agg.reconciliation-batch: LEDIG → TATT"]
  S -->|"结束任务执行时仍存在 erSendt=false 的数据块。"| P1_0
  P1_1["创建任务 op.task.reconciliation-start"]
  P1_0 --> P1_1
  P1_2["等待 任一数据块仍未发送时，结束任务延后十五分钟重试。"]
  P1_1 --> P1_2
  P1_3["返回 outcome.reconciliation.pending"]
  P1_2 --> P1_3
  O_1_outcome_reconciliation_pending(["ACCEPTED: 批次仍被领取，结束任务等待剩余数据块。"])
  P1_3 --> O_1_outcome_reconciliation_pending
```

### 结果

| 类型 | 路径 | 最终状态 | 业务结果 |
|---|---|---|---|
| SUCCESS | main | agg.reconciliation-batch=FERDIG; agg.reconciliation-chunk=SENT | 所有数据块与结束消息已发送，批次完成。 |
| ACCEPTED | chunks-still-pending | agg.reconciliation-batch=TATT; agg.reconciliation-chunk=PENDING | 批次仍被领取，结束任务等待剩余数据块。 |

证据：`ev.reconciliation.scheduler`, `ev.reconciliation.tasks`, `ev.reconciliation.finish-task`, `ev.reconciliation.test`

## B11 执行自动费率变更

目标：对持续案件建立唯一费率运行，判定是否可自动处理，并记录已接受、已完成或被开放处理阻塞的终态。

触发：`op.task.rate-change`

涉及服务：`svc.familie-ba-sak`

状态范围：`agg.fagsak`, `agg.rate-run`, `agg.behandling`

### 初始状态

- `agg.fagsak = LØPENDE`

#### 主状态转移链

1. agg.rate-run: ABSENT → STARTED
2. 校验 案件处于 LØPENDE，并满足该费率时点的自动处理条件。
3. 必要时按功能开关将可兼容的开放处理置于机器等待，并创建自动费率变更处理。
4. 创建任务 op.task.implement-payment
5. agg.rate-run: STARTED → COMPLETED
6. 返回 outcome.rate-change.accepted

#### 备选路径：案件已按目标费率更新

1. agg.rate-run: ABSENT → STARTED
2. agg.rate-run: STARTED → COMPLETED
3. 返回 outcome.rate-change.noop
触发条件：最新处理已经反映目标费率时点，无需创建新处理。

#### 备选路径：开放处理阻塞自动费率变更

1. agg.rate-run: ABSENT → STARTED
2. 校验 开放处理必须满足机器暂停开关与兼容性规则。
3. agg.rate-run: STARTED → BLOCKED
4. 返回 outcome.rate-change.blocked
触发条件：存在不允许机器暂停或不能兼容费率变更的开放处理。

### 状态转移图

```mermaid
flowchart LR
  S["agg.fagsak=LØPENDE"]
  P0_0["agg.rate-run: ABSENT → STARTED"]
  S --> P0_0
  P0_1["校验 案件处于 LØPENDE，并满足该费率时点的自动处理条件。"]
  P0_0 --> P0_1
  P0_2["必要时按功能开关将可兼容的开放处理置于机器等待，并创建自动费率变更处理。"]
  P0_1 --> P0_2
  P0_3["创建任务 op.task.implement-payment"]
  P0_2 --> P0_3
  P0_4["agg.rate-run: STARTED → COMPLETED"]
  P0_3 --> P0_4
  P0_5["返回 outcome.rate-change.accepted"]
  P0_4 --> P0_5
  O_0_outcome_rate_change_accepted(["ACCEPTED: 自动费率处理已创建并交给后续决定执行链。"])
  P0_5 --> O_0_outcome_rate_change_accepted
  P1_0["agg.rate-run: ABSENT → STARTED"]
  S -->|"最新处理已经反映目标费率时点，无需创建新处理。"| P1_0
  P1_1["agg.rate-run: STARTED → COMPLETED"]
  P1_0 --> P1_1
  P1_2["返回 outcome.rate-change.noop"]
  P1_1 --> P1_2
  O_1_outcome_rate_change_noop(["SUCCESS: 案件无需变更，运行记录正常完成。"])
  P1_2 --> O_1_outcome_rate_change_noop
  P2_0["agg.rate-run: ABSENT → STARTED"]
  S -->|"存在不允许机器暂停或不能兼容费率变更的开放处理。"| P2_0
  P2_1["校验 开放处理必须满足机器暂停开关与兼容性规则。"]
  P2_0 --> P2_1
  P2_2["agg.rate-run: STARTED → BLOCKED"]
  P2_1 --> P2_2
  P2_3["返回 outcome.rate-change.blocked"]
  P2_2 --> P2_3
  O_2_outcome_rate_change_blocked(["BUSINESS_FAILURE: 自动费率变更未创建新处理，阻塞原因已持久化。"])
  P2_3 --> O_2_outcome_rate_change_blocked
```

### 结果

| 类型 | 路径 | 最终状态 | 业务结果 |
|---|---|---|---|
| ACCEPTED | main | agg.fagsak=LØPENDE; agg.rate-run=COMPLETED | 自动费率处理已创建并交给后续决定执行链。 |
| SUCCESS | already-up-to-date | agg.fagsak=LØPENDE; agg.rate-run=COMPLETED | 案件无需变更，运行记录正常完成。 |
| BUSINESS_FAILURE | open-treatment-blocks | agg.fagsak=LØPENDE; agg.rate-run=BLOCKED | 自动费率变更未创建新处理，阻塞原因已持久化。 |

证据：`ev.rate.task`, `ev.rate.service`, `ev.rate.entity`, `ev.rate.test`

## B12 关闭已无持续支付的案件

目标：周期性识别没有当前或未来支付的持续案件并将其关闭。

触发：`op.schedule.case-status`

涉及服务：`svc.familie-ba-sak`

状态范围：`agg.fagsak`

### 初始状态

- `agg.fagsak = LØPENDE`

#### 主状态转移链

1. 读取 op.fagsak.update-statuses
2. 应用规则 rule.case.no-current-payment
3. agg.fagsak: LØPENDE → AVSLUTTET
4. 返回 outcome.case-status.closed

#### 备选路径：仍存在当前或未来支付

1. 读取 op.fagsak.update-statuses
2. 应用规则 rule.case.no-current-payment
3. 返回 outcome.case-status.unchanged
触发条件：最新决定包含覆盖当前月份或未来月份的支付期间。

### 状态转移图

```mermaid
flowchart LR
  S["agg.fagsak=LØPENDE"]
  P0_0["读取 op.fagsak.update-statuses"]
  S --> P0_0
  P0_1["应用规则 rule.case.no-current-payment"]
  P0_0 --> P0_1
  P0_2["agg.fagsak: LØPENDE → AVSLUTTET"]
  P0_1 --> P0_2
  P0_3["返回 outcome.case-status.closed"]
  P0_2 --> P0_3
  O_0_outcome_case_status_closed(["SUCCESS: 已无持续支付的案件被关闭。"])
  P0_3 --> O_0_outcome_case_status_closed
  P1_0["读取 op.fagsak.update-statuses"]
  S -->|"最新决定包含覆盖当前月份或未来月份的支付期间。"| P1_0
  P1_1["应用规则 rule.case.no-current-payment"]
  P1_0 --> P1_1
  P1_2["返回 outcome.case-status.unchanged"]
  P1_1 --> P1_2
  O_1_outcome_case_status_unchanged(["SUCCESS: 案件仍有支付，状态保持持续。"])
  P1_2 --> O_1_outcome_case_status_unchanged
```

### 结果

| 类型 | 路径 | 最终状态 | 业务结果 |
|---|---|---|---|
| SUCCESS | main | agg.fagsak=AVSLUTTET | 已无持续支付的案件被关闭。 |
| SUCCESS | payment-still-running | agg.fagsak=LØPENDE | 案件仍有支付，状态保持持续。 |

证据：`ev.fagsak.scheduler`, `ev.fagsak.service`, `ev.fagsak.entity`
