# Source Semantic Graph V1 三流程试点独立审查摘要

## 最终判定

```yaml
reviewTarget: source-oracle-v1-pilot
decision: SYSTEMIC_REDESIGN_REQUIRED
decisionNumber: 3
usableForCalibrationV3: false
usableForV8: false
nextAllowedStage: SOURCE_SEMANTIC_GRAPH_V2_PILOT_REBUILD
```

当前 V1 不能作为扩大校准范围的事实基础。问题不是 Review Queue 非空，而是 Candidate census、共享图、状态、事务、Interaction 和 Validator 均存在系统性缺陷。

## 六项 P0

### P0-1：Candidate census 是硬编码自闭包

- Builder 使用固定类名、路径和 `CANDIDATE_SPECS` 手工生成 51 条候选。
- Validator 又调用 Builder 的同一候选函数复算闭包。
- 生产候选和证明完整性使用同一固定分母，`51 total / 0 omitted` 不可信。
- 三个流程均存在源码可证明但不在候选、共享图或 Scenario 中的事实。

### P0-2：A 流程存在源码上不可能的状态链

- `path.a.reuse` 声明 `AVSLUTTET -> UTREDES`。
- 源码中 `status == AVSLUTTET` 会进入 new 分支，不可能进入 reuse。
- `active == null` 与 `active.status == AVSLUTTET` 被错误合并。
- 旧实例失活、Task、Feed 等正交条件也被错误合并或泛化。

### P0-3：A 流程遗漏事务提交后的失败

- 事务方法返回后，Controller 仍执行 post-access validation 和 DTO/response 构造。
- 这些步骤失败时，本地业务事务可能已经提交。
- 当前路径没有表达“本地已提交但 HTTP 响应失败”的部分成功或未知结果。

### P0-4：B 流程的异常与循环提交结论错误

- `journalpost.ferdigstilt == false` 会直接抛错，但没有进入路径。
- Task 循环 middle/last failure 被断言为本地 `PARTIAL_COMMIT`。
- 仓库未证明 `TaskService.save` 使用独立事务；当前一面保留框架 unresolved，一面又确定前缀已经提交，语义冲突。

### P0-5：B 流程漏掉两个真实 Interaction

- 组织收件人会调用组织查询服务。
- 个人或监护人名称会调用 PDL GraphQL。
- 两者都位于同步可达路径，会改变请求值、失败方式和循环中止位置。
- V1 只记录 archive、409 recovery 和 Oppgave 三个 Interaction，因此边界调用 Census 不完整。

### P0-6：Validator 不执行 Schema，且 release 可自签绕过

- 正式 Bundle 含 Schema 不允许的字段和枚举，author 模式仍然零错误。
- Validator 不验证条件可满足性、真实 value-flow、事务边界或提交结论。
- 恶意 Fixture 中非法 outcome、虚假 correlation、过宽事务、错误前态均可通过。
- 自填 `INDEPENDENTLY_VERIFIED`、假 reviewer、清空 queue 后，release 可以通过。

## 三项 P1

1. C 的 allocation 和 `behandlesAvApplikasjon` 会改变远程请求体，不能作为 warning-only 排除。
2. `task.metadata["oppgaveId"]` 只证明内存赋值，不能证明 JPA dirty checking 或持久化。
3. B 的一条 CALL edge 使用了错误 caller 文件和行号；CALL 应同时记录 caller callsite 与 callee declaration。

## 三流程必须重新建立的事实

### A：`BehandlingController#opprettBehandling`

- 独立恢复完整控制流，不复用 V1 的固定候选。
- 区分 active 不存在、active 为 AVSLUTTET、可 reuse 的真实状态和并发二次读取。
- 补全处理原因、处理类型、迁移校验、旧处理/旧 Vedtak、person-grunnlag/vilkår/EØS、步骤守卫及异常。
- 明确事务代理返回点与 Controller post-access/render 阶段。
- 为事务后失败表达本地已提交、HTTP 失败及可能的客户端重试风险。

### B：`JournalførVedtaksbrevTask#doTask`

- 补全收件人构造、附件/PDF、finished=false、409 recovery 的零/多匹配、组织查询和 PDL 查询。
- 保持“先全部 journal，再统一创建 distribution task”的真实顺序。
- 区分 normal/special/mixed Task 类型。
- 远程 journal 前缀可保留；本地 Task 前缀是否提交必须由事务合同证明，否则为 unresolved。

### C：`OpprettOppgaveTask#doTask`

- 补全 allocation、application owner、description 和 request-field 的 value-flow。
- 保留 `oppgaveId -> DbOppgave.gsakId` 的正确绑定。
- 将 Task metadata 分成可证明的内存赋值和框架持久化 unresolved。
- 保留远程成功、本地保存失败的风险；retry、idempotency、compensation 继续由证据决定。

## Review Queue 复核结果

- `rq.a.deep-person-basis`：大部分可由当前源码解决，不能整体留作 unknown。
- `rq.a.transaction-runtime`：只保留真实框架未知；必须补入本地可证明的事务和 post-commit 事实。
- `rq.b.external-journal-durability`：保留。
- `rq.b.task-framework`：当前内容混入本地可证明事实，应拆分。
- `rq.c.remote-retry-idempotency`：保留。
- `rq.c.partial-success`：保留。

遗漏的队列主题至少包括：

- Controller 事务后权限/渲染失败。
- Task metadata 的持久化机制。
- B 中 Task save 的事务传播。
- 组织/PDL Interaction 的 retry 和失败语义。

## V2 的架构要求

1. 通用源码前端必须由 scope 中的 root 驱动，禁止固定三个类名和候选列表。
2. Candidate extractor、graph assembler、audit scanner 和 Validator 必须解耦。
3. Validator 首先执行 Schema，再进行引用和语义门禁。
4. Source→Graph 不能宣称绝对自动完备；必须区分：
   - 通用前端候选覆盖；
   - 独立审计扫描覆盖；
   - 人工源码审查结论。
5. Scenario 只引用共享图，不创建事实。
6. 状态、事务、Interaction 和 correlation 必须由结构化证据/value-flow 支撑。
7. release attestation 必须位于生成 Bundle 之外，并绑定 Bundle hash；本轮不得创建或自签。
8. Schema 必须支持 HTTP、TASK_DO、TASK_COMPLETION、SCHEDULED、MESSAGE/EVENT 等可扩展根类型。
9. V1 及其试点目录保持只读，V2 使用全新版本文件和输出目录。

## 独立审查原文

```text
/Users/yangyuhan/.codex/attachments/bd472191-d954-41f5-b968-01411d744298/pasted-text.txt
```
