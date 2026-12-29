# IdentController Endpoint Source Facts

## POST /api/ident

### 1. 基本信息

- Operation ID：`op.http.ident-controller.handter-pdl-hendelse`
- Handler：[IdentController.håndterPdlHendelse](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/kjerne/personident/IdentController.kt:21)
- 类型：`MIXED`（外部读取、条件性 Task 持久化）
- 分析状态：`SOURCE_TRACED`

### 2. 实际作用

接收一个新 personident，通过 PDL 历史 ident 查明它是否关联到本服务已知 Aktør；只有“关联到已知 Aktør 且该 Aktør 尚无此 ident”时，创建一分钟后执行的 ident 处理 Task。其他事件被忽略，但仍返回成功。

### 3. 输入与前置检查

- 请求体：`PersonIdent.ident`；Controller 未声明字段级校验。
- 类级 Azure AD 认证；无额外角色/业务权限检查。
- PDL 查询或请求反序列化失败直接传播，不返回成功。

### 4. 公共执行链

`Controller → PersonidentService.opprettTaskForIdentHendelse → PdlIdentRestClient.hentIdenter(historikk=true) → AktørIdRepository → 条件性 TaskRepository.save → HTTP 200`。

### 5. 分支

#### B1：PDL 历史中没有本地已知 Aktør

- PDL：POST `${PDL_URL}/graphql`，query `hentIdenter`，请求变量为 `nyIdent.ident`；保留历史 ident。
- 过滤所有 `AKTORID` 并逐个查询本地 Aktør；结果为空时 `identSkalLeggesTil=false`。
- 本地影响：不创建 Task；返回 HTTP 200，文本 `Håndtert ny ident`。

#### B2：存在本地 Aktør，且其中一个已经包含该 ident

- `firstOrNull { it.harIdent(nyIdent.ident) } != null`，不创建 Task。
- 即使同时还有另一个已知 Aktør 不含该 ident，源码仍以“任一包含”为准忽略事件。
- 返回与 B1 相同。

#### B3：存在本地 Aktør，但没有任何一个包含该 ident

- 创建 `IdentHendelseTask`：type `IdentHendelseTask`，payload 为完整 `PersonIdent` JSON，property `nyPersonIdent` 为请求 ident，trigger 为当前时间加一分钟。
- 本地持久化：`Task: 不存在 → 持久化`；当前事务中保存失败则异常传播，HTTP 不返回成功。
- 证据：[PersonidentService.kt:26](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/kjerne/personident/PersonidentService.kt:26)、[IdentHendelseTask.kt:35](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/kjerne/personident/IdentHendelseTask.kt:35)。

#### B4：异步 Handler

- `IdentHendelseTask.doTask` 反序列化 payload 并再次查询 PDL 历史 ident，选出活动 AktørId，检查历史 Aktør 合并冲突。
- 已知 Aktør 不含新 ident时：将其旧活动 Personident 置为 inactive/设置结束时间，flush 后加入并 flush 新 Personident；已含时不改；Aktør 不存在时返回 null。
- Task 注解配置最大失败 3 次、失败后延迟一天；框架的精确重试/持久化合同不在仓库实现中。
- 当前 HTTP 不等待 Handler，Handler 成败不改变已返回结果。

### 6. 状态与数据影响汇总

- 当前请求：只可能持久化一个延迟 Task；不会直接修改 Aktør/Personident。
- 异步后续：可能停用旧活动 Personident 并新增 Personident。
- PDL 调用是远程读取；日志不是业务状态。

### 7. 跨服务与异步关系

- PDL `POST /graphql`，`hentIdenter`，请求 ident 来源为 `PersonIdent.ident`；当前请求和后续 Task 都会查询。
- Task correlation 仅见 property `nyPersonIdent`；幂等键和重复事件去重合同未在源码证明。

### 8. 失败与部分成功

- PDL/Repository/序列化/Task 保存失败：当前请求异常，事务内 Task 不应视为已确认持久化。
- HTTP 200 只表示事件已忽略或 Task 已保存，不表示 ident 已更新。
- 重复请求在 Handler 执行前可能创建重复 Task；源码没有当前 Endpoint 级去重 guard。

### 9. 组装 Behavior 时需要人工决定的事项

- 是否将异步 Personident 更新纳入边界。
- Task 框架重试、并发与幂等语义需依赖外部框架合同复核。

### 10. 证据范围与置信度

- 已追踪到 PDL transport、Task 构造、Handler 和 Personident 写入。
- 未进入 Task 框架与 PDL 服务端。
- 置信度：`HIGH`（仓库控制流）。

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: IdentHendelseTask
  instances:
  - instanceRole: createdTask
    identity:
      input: generated task id; payload/properties carry correlation
      binding: IdentHendelseTask.id and payload/properties
    stateTransitions:
    - stateDimension: executionLifecycle
      sourceMapping:
        fields:
        - IdentHendelseTask.id
        - IdentHendelseTask.type
        - IdentHendelseTask.triggerTid
        interpretation: Task 行及类型、payload/属性、触发时间证明已排队
      trigger:
        branch: 第 4 节对应的成功持久化分支
        step: 1
      from:
        kind: EXACT
        state: NON_EXISTENT
      to:
        kind: EXACT
        state: SCHEDULED
      guards:
      - 第 2、4 节列出的权限、存在性、可编辑性和业务校验
      outcome: SUCCESS
      transaction:
        boundary: LOCAL_TRANSACTION
        committedBeforeHttpSuccess: true
        rollbackOnLocalFailure: true
      asyncBoundary: TASK_SCHEDULED_ONLY
      evidence: &id001
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/personident/IdentController.kt
        lines: 22-42
        fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/personident/PersonidentService.kt
        lines: 61-81
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/pdl/PdlIdentRestClient.kt
        lines: 32-52
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/personident/IdentHendelseTask.kt
        lines: 25-45
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/personident/IdentController.kt
        lines: 21-41
        fact: 原事实卡已定位的直接源码证据
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/personident/PersonidentService.kt
        lines: 26-46
        fact: 原事实卡已定位的直接源码证据
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/personident/IdentHendelseTask.kt
        lines: 35-55
        fact: 原事实卡已定位的直接源码证据
    dataMutations: []
    observations: []
observations:
- objectType: Task
  instanceRole: observedTask
  identity:
    input: generated task id; payload/properties carry correlation
    binding: Task.id 或查询关联键
  reason: 本 Endpoint 对该对象只读取、校验、构造响应或关联异步后续，未确认同步本地状态转移
  evidence: *id001
- objectType: Aktør
  instanceRole: observedAktr
  identity:
    input: validated request and repository association
    binding: Aktør.id 或查询关联键
  reason: 本 Endpoint 对该对象只读取、校验、构造响应或关联异步后续，未确认同步本地状态转移
  evidence: *id001
- objectType: Personident
  instanceRole: observedPersonident
  identity:
    input: validated request and repository association
    binding: Personident.id 或查询关联键
  reason: 本 Endpoint 对该对象只读取、校验、构造响应或关联异步后续，未确认同步本地状态转移
  evidence: *id001
sourceVerifiedPersistence:
  summary: '- 当前请求：只可能持久化一个延迟 Task；不会直接修改 Aktør/Personident。 - 异步后续：可能停用旧活动 Personident 并新增 Personident。 - PDL 调用是远程读取；日志不是业务状态。'
  evidence: *id001
transactionFacts:
  boundary: LOCAL_TRANSACTION
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: true
  partialSuccessPossible: false
  detail: '- PDL/Repository/序列化/Task 保存失败：当前请求异常，事务内 Task 不应视为已确认持久化。 - HTTP 200 只表示事件已忽略或 Task 已保存，不表示 ident 已更新。 - 重复请求在 Handler 执行前可能创建重复 Task；源码没有当前 Endpoint 级去重 guard。 - 是否将异步 Personident 更新纳入边界。 - Task 框架重试、并发与幂等语义需依赖外部框架合同复核。'
asyncContinuations:
- boundary: AFTER_HTTP_COMMIT
  facts: '- PDL `POST /graphql`，`hentIdenter`，请求 ident 来源为 `PersonIdent.ident`；当前请求和后续 Task 都会查询。 - Task correlation 仅见 property `nyPersonIdent`；幂等键和重复事件去重合同未在源码证明。'
  endpointCommittedEffectsOnly: true
unresolvedPreStates: []
```
