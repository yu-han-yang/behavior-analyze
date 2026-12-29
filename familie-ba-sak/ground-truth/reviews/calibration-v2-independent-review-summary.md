# calibration-v2 独立审查结论摘要

## 审查状态

```yaml
reviewTarget: calibration-v2
decision: REJECTED_BY_INDEPENDENT_REVIEW
usableForV8: false
nextAllowedStage: SOURCE_SEMANTIC_GRAPH_V1_PILOT
```

正式结论：Source Fact Card V2 或校准组装仍存在系统性问题。在修复源码事实门禁、共享控制流图、事务分组、前态证明和 Interaction 身份之前，不得开始 V8。

## 已确认的表面结果

- 12 张 Source Fact Card。
- 20 个 Operation Root 和 20 个 Behavior Target。
- 106 个 Scenario。
- 320 个 execution node、300 条 edge。
- 13 个 Aggregate、13 个 read、87 个 write。
- 107 个 Interaction、320 个 transaction segment、9 个 loop。
- Review Queue 为 0。
- V2 Validator、自测试和 85 项自动化测试均通过。

上述结果只能证明文档内部引用和测试 Fixture 符合当前 Validator，不能证明校准结果与源码语义一致。

## P0：必须解决的问题

### 1. Execution Graph 不是源码控制流图

- 300 条 edge 的 `conditionRef` 全部为空。
- 没有真实使用 `SERVICE_CALL`、`LOCAL_CALL`、`VALIDATE`、`COMPUTE`、`CATCH` 等节点。
- 每个 Scenario 都复制了一条独立线性链，没有共享 Operation 级调用图。
- `synchronousContinuationRefs` 全部为空。
- Scenario 应当引用共享源码图中的可达路径，而不是拥有自己复制的执行图。

### 2. Transaction Model 退化为逐节点分段

- 320 个 segment 恰好对应 320 个 node，每段只有一个节点。
- return、throw 等节点被错误表示为 `ASYNC_TRANSACTION`。
- `rollbackScope` 的 Schema 与 Validator 读取方式不一致，导致约束被静默跳过。
- 事务必须根据 `@Transactional`、Task 框架、异常捕获与真实提交边界推导；无法证明的框架生命周期必须进入 Review Queue。

### 3. 前态证明没有建立

- 13 个 read 的 `producesPreStateFor` 全部为空。
- 多处 location 指向第 1 行或重复使用同一 identity，属于占位信息。
- Validator 没有要求每个 write 或 transition 都能追溯到前态读取、guard、构造默认值或有限状态域证明。
- 58/106 个 Scenario 没有状态绑定或状态转换。
- 当前状态连续性主要是 `from/to` 字段自洽，而不是源码事实连续。

### 4. Interaction 身份和 Scenario 签名受记录 ID 污染

- 107 个 Interaction 归一化后约为 38 个真实语义调用点。
- 92 条记录位于 23 个重复组。
- 同一 Journal POST 被复制约 9 次；同一 Oppgave GET、Oppdrag GET 被复制约 7 次。
- Interaction 必须以源码调用点和 transport 事实建立稳定身份，并由不同 Scenario 引用。
- Scenario effect signature 不能包含 scenario-specific node/write/interaction/transaction ID。

### 5. 生命周期门禁不可执行

- 主文档同时存在 `status: SOURCE_VERIFIED`、`lifecycleStatus: ...PENDING_INDEPENDENT_REVIEW` 和 `releaseGate: NOT_GROUND_TRUTH`。
- `lifecycleStatus` 未被 Schema 和 Validator 强制检查。
- 必须改为机器可执行的单一状态机，例如：
  - `AUTHOR_SOURCE_TRACED`
  - `PENDING_INDEPENDENT_REVIEW`
  - `INDEPENDENTLY_VERIFIED`
  - `REJECTED`

## P1：重要语义问题

- 20 个 Operation Root 机械复制了相同的五个 input binding，与具体入口参数不符。
- 20 个入口仅有 23 个 branch condition，且条件没有绑定到 edge，无法证明分支穷尽。
- `henlegg` 的结果值被统一写成 `HENLAGT_FEILAKTIG_OPPRETTET`，忽略不同 årsak 到不同结果的映射。
- 动态状态被硬编码，Aggregate identity 混入可变字段，新对象创建没有使用 presence/lifecycle 维度。
- 本地 Spring application event 被错误建模为不可回滚的远程 Interaction；应表示为本地事件发布、监听器 continuation 及其事务关系。
- 9 个 loop 的 `itemBranchRefs` 为空；zero-item、middle-item failure、last-item 和 completed-item effects 的绑定不可靠。
- Journal 409 恢复被虚构为另一个 `/journalpost-query` 路径；实际应保留相同 endpoint，通过调用用途、请求和恢复角色区分。

## 外部反例结论

当前 V2 不能稳定覆盖三类外部反例：

1. 复杂同步 HTTP 写流程：多层调用、多 Aggregate、分支和事务边界。
2. Scheduler 到 Task 的框架因果链：leader、触发时间、Task 创建和重试生命周期。
3. `OpprettOppgaveTask`：远程创建成功后本地保存失败形成真实部分成功，并带来 retry、idempotency、correlation 和 compensation 风险。

## 后续工作的硬性边界

- 保持 `src/`、`calibration-v2/`、`annotator-a-v7-draft/` 只读。
- 不生成 V8，不生成全量 calibration-v3。
- 不通过修改现有 106 个 Scenario 来掩盖架构问题。
- 先建设独立的 Source Semantic Graph，并只在三个代表性流程上试点。
- Validator 必须同时检查“标注到源码”和“源码到标注”两个方向。
- 未能由源码或框架契约证明的事实必须显式进入 Review Queue，不得用默认值补齐。

## 试点流程

1. `BehandlingController.opprettBehandling`：同步 HTTP、多层调用、多 Aggregate 创建与更新。
2. `JournalførVedtaksbrevTask.doTask`：循环、Journal 409 恢复、后继 Task 与部分完成。
3. `OpprettOppgaveTask.doTask`：远程成功、本地持久化失败、重试与幂等风险。

完整独立审查原文最初来自当前 Codex 附件：

```text
/Users/yangyuhan/.codex/attachments/1ca8c5e0-73db-46f3-aae8-f8d82ee18083/pasted-text.txt
```
