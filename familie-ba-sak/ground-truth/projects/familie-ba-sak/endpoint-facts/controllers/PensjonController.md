# PensjonController Endpoint Source Facts

源码入口：`src/main/kotlin/no/nav/familie/ba/sak/ekstern/pensjon/PensjonController.kt`

本文件只描述该 Controller 的两个 HTTP Endpoint，不定义或合并 Business Behavior。

## POST /api/ekstern/pensjon/hent-barnetrygd

### 1. 基本信息

- Operation ID：`op.http.pensjon-controller.hent-barnetrygd`
- Handler：[PensjonController.hentBarnetrygd](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/ekstern/pensjon/PensjonController.kt:74)
- 类型：`READ_ONLY`（含 PDL 外部读取）
- 分析状态：`SOURCE_TRACED`

### 2. 实际作用

查询给定人员在本地 BA-SAK 的最后已执行处理及其从指定日期起仍相关的儿童补贴期间；再以这些期间涉及的其他人员为线索，查找他们参与的其他正常 fagsak，并把各相关 fagsak 的支付期间一并返回。

### 3. 输入与前置检查

- 请求体：`ident: String`、`fraDato: LocalDate`；源码无 ident 格式/空白 Bean Validation。
- Controller guard：若 `fraDato` 早于服务器当前日期减 2 年，抛带 BAD_REQUEST 的 `EksternTjenesteFeilException`；恰好边界日允许。
- 类级 Azure AD 认证。
- 非 `integrasjonstest` profile 还经过 `PensjonConfig` filter：`azp_name` 包含 `omsorgsopptjening`，或当前用户具 FORVALTER 角色，才允许访问 `/api/ekstern/pensjon`；否则直接发送 401，Controller 不执行。来自 pensjon 的调用也被阻止访问其他路径。
- 证据：[PensjonConfig.kt:20](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/config/PensjonConfig.kt:20)。

### 4. 公共执行链

```text
PensjonFilter / Azure AD
→ Controller fraDato guard
→ PersonidentService.hentAktør（本地或 PDL GraphQL）
→ FagsakRepository.finnFagsakForAktør
→ BehandlingRepository.finnSisteIverksatteBehandling
→ TilkjentYtelseRepository.findByBehandlingAndHasUtbetalingsoppdrag
→ 从主 fagsak 的期间提取相关 personident
→ 对每个相关 ident：Aktør → 含该 Aktør份额的 fagsak → 最后已执行处理 → TilkjentYtelse
→ 去重并返回 HTTP 200
```

### 5. 分支

#### B1：日期超出两年或 filter 拒绝

- filter 拒绝：HTTP 401，不进入 Controller。
- 日期拒绝：BAD_REQUEST 包装异常，不调用 Service。
- 两者都无业务读取/写入。

#### B2：ident 本地未命中

- `PersonidentService.hentAktør` 先查本地 Personident/AktørId；均未命中时 POST PDL `${PDL_URL}/graphql` 执行 `hentIdenter`。
- 该调用传 `lagre=false`，新 Aktør/Personident 只在内存构造，不认定持久化；最终没有活动 ident 时抛 `Feil`。

#### B3：申请人没有 fagsak或没有最后已执行处理

- `finnFagsakForAktør` 为空：立即返回空列表，不查相关 fagsak。
- 有 fagsak但 `finnSisteIverksatteBehandling` 为空：立即返回空列表。

#### B4：最后已执行处理没有含支付命令的 TilkjentYtelse

- `findByBehandlingAndHasUtbetalingsoppdrag` 为空时调用 `error`；异常传播，不返回空列表。

#### B5：主 fagsak 期间映射

- 从 TilkjentYtelse 的全部份额中保留 `stønadTom >= fraDato所在月`；不裁剪较早的 `stønadFom`。
- 每项返回：领域 YtelseType 的一一映射、份额 Aktør 的活动 ident、起止月、计算月金额、百分比转 Int。
- 即使过滤后期间为空，只要 fagsak/处理/TilkjentYtelse 存在，仍生成一个 `BarnetrygdTilPensjon`，其中 periods 为空。

#### B6：没有相关人员

- 相关 ident 来自主 fagsak periods 中 `personIdent != 主申请人活动 ident` 的项目并 `distinct`。
- 空时不查额外 fagsak，返回只含主 fagsak的列表。

#### B7：一个或多个相关人员

- 每个 ident 再解析 Aktør；查询所有“有该 Aktør支付份额”的 fagsak，仅保留 `FagsakType.NORMAL`、owner Aktør 不等于原主申请人，并 `distinct`。
- 每个相关 fagsak 若无最后已执行处理则被 `mapNotNull` 忽略；有处理但无含支付命令 TilkjentYtelse 则抛异常，中止整个请求。
- 相关 fagsak 可返回空 periods，与主 fagsak一样。
- 最终使用 `barnetrygdMedRelaterteSaker.plus(main).distinct()`；按 `BarnetrygdTilPensjon` 完整 data-class equality 去重，不单按 fagsakId 去重。相关项先于主项，源码不额外排序。
- 证据：[PensjonService.kt:30](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/ekstern/pensjon/PensjonService.kt:30)、[PensjonService.kt:50](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/ekstern/pensjon/PensjonService.kt:50)、[PensjonService.kt:63](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/ekstern/pensjon/PensjonService.kt:63)。

#### B8：任一循环/读取异常

- Controller 无 catch（日期 guard 除外）；不返回已构造的前缀列表。

### 6. 状态与数据影响汇总

- 本地持久化：无。
- 本地读取：Personident/Aktør、Fagsak、Behandling、TilkjentYtelse 及 AndelTilkjentYtelse。
- 外部读取：仅 ident 本地未命中等情况下的 PDL GraphQL。
- 内存：期间过滤/映射、相关 fagsak展开、列表去重。

### 7. 跨服务与异步关系

- PDL `/graphql` `hentIdenter`，请求值来自输入 ident 或主期间中的相关人员 ident；响应决定 Aktør。
- 无 Task、Kafka 或异步后续。

### 8. 失败与部分成功

- 全链只读、无事务注解；多个 Repository/PDL 读取没有共同快照保证。
- 相关人员循环中后项失败会丢弃已构造的前缀响应；无本地写入需要补偿。

### 9. 组装 Behavior 时需要人工决定的事项

- 主 fagsak 和由儿童/相关人员展开的其他 fagsak 是否保留为一个人工查询边界。
- 相同 fagsakId 但 DTO 内容不同不会被 `distinct()` 合并，是否符合消费者预期需人工确认。

### 10. 证据范围与置信度

- 已追踪 filter、日期 guard、PDL、本地 Repository、真实循环/过滤/去重和返回。
- 未进入 PDL 服务端及数据库并发隔离。
- 置信度：`HIGH`。

---

### 11. 对象状态事实

```yaml
objectStateFacts: []
observations:
- objectType: Personident
  instanceRole: observedPersonident
  identity:
    input: validated request business key
    binding: Personident.id or association key
  reason: 当前 Endpoint 只读取、校验或构造响应；没有同步提交该对象的本地状态转移
  evidence: &id001
  - path: src/main/kotlin/no/nav/familie/ba/sak/ekstern/pensjon/PensjonController.kt
    lines: 79-99
    fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/personident/PersonidentService.kt
    lines: 76-96
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/fagsak/FagsakRepository.kt
    lines: 34-54
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/domene/BehandlingRepository.kt
    lines: 88-108
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/beregning/domene/TilkjentYtelseRepository.kt
    lines: 20-40
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/ekstern/pensjon/PensjonController.kt
    lines: 74-94
    fact: 原事实卡已定位的直接源码证据
  - path: src/main/kotlin/no/nav/familie/ba/sak/config/PensjonConfig.kt
    lines: 20-40
    fact: 原事实卡已定位的直接源码证据
- objectType: Aktør
  instanceRole: observedAktr
  identity:
    input: validated request business key
    binding: Aktør.id or association key
  reason: 当前 Endpoint 只读取、校验或构造响应；没有同步提交该对象的本地状态转移
  evidence: *id001
- objectType: Fagsak
  instanceRole: observedFagsak
  identity:
    input: validated request business key
    binding: Fagsak.id or association key
  reason: 当前 Endpoint 只读取、校验或构造响应；没有同步提交该对象的本地状态转移
  evidence: *id001
- objectType: Behandling
  instanceRole: observedBehandling
  identity:
    input: validated request business key
    binding: Behandling.id or association key
  reason: 当前 Endpoint 只读取、校验或构造响应；没有同步提交该对象的本地状态转移
  evidence: *id001
- objectType: TilkjentYtelse
  instanceRole: observedTilkjentYtelse
  identity:
    input: validated request business key
    binding: TilkjentYtelse.id or association key
  reason: 当前 Endpoint 只读取、校验或构造响应；没有同步提交该对象的本地状态转移
  evidence: *id001
- objectType: AndelTilkjentYtelse
  instanceRole: observedAndelTilkjentYtelse
  identity:
    input: validated request business key
    binding: AndelTilkjentYtelse.id or association key
  reason: 当前 Endpoint 只读取、校验或构造响应；没有同步提交该对象的本地状态转移
  evidence: *id001
sourceVerifiedPersistence:
  summary: '- 本地持久化：无。 - 本地读取：Personident/Aktør、Fagsak、Behandling、TilkjentYtelse 及 AndelTilkjentYtelse。 - 外部读取：仅 ident 本地未命中等情况下的 PDL GraphQL。 - 内存：期间过滤/映射、相关 fagsak展开、列表去重。'
  evidence: *id001
transactionFacts:
  boundary: READ_ONLY_OR_EXTERNAL_BOUNDARY
  committedBeforeHttpSuccess: false
  rollbackOnLocalFailure: false
  partialSuccessPossible: true
  detail: '- 全链只读、无事务注解；多个 Repository/PDL 读取没有共同快照保证。 - 相关人员循环中后项失败会丢弃已构造的前缀响应；无本地写入需要补偿。 - 主 fagsak 和由儿童/相关人员展开的其他 fagsak 是否保留为一个人工查询边界。 - 相同 fagsakId 但 DTO 内容不同不会被 `distinct()` 合并，是否符合消费者预期需人工确认。'
asyncContinuations:
- boundary: AFTER_HTTP_COMMIT
  facts: '- PDL `/graphql` `hentIdenter`，请求值来自输入 ident 或主期间中的相关人员 ident；响应决定 Aktør。 - 无 Task、Kafka 或异步后续。'
  endpointCommittedEffectsOnly: false
unresolvedPreStates: []
```

## GET /api/ekstern/pensjon/bestill-personer-med-barnetrygd/{år}

### 1. 基本信息

- Operation ID：`op.http.pensjon-controller.bestill-personer-med-barnetrygd-for-gitt-ar-pa-kafka`
- Handler：[PensjonController.bestillPersonerMedBarnetrygdForGittÅrPåKafka](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/ekstern/pensjon/PensjonController.kt:138)
- 类型：`ASYNC_TRIGGER`
- 分析状态：`NEEDS_REVIEW`

### 2. 实际作用

为 1970–2300 范围内的年份创建一个持久化异步 Task，并立即返回其随机 requestId。Task 稍后查询该年有支付命令且期间覆盖该年的 fagsak owner 活动 ident，然后向 Pensjon Kafka topic 发送 START、逐 ident DATA、SLUTT 消息。

### 3. 输入与前置检查

- 路径 `år: Int`；非整数在进入 handler 前转换失败。
- 年份必须处于闭区间 `1970..2300`，否则抛 `IllegalArgumentException`。
- Azure AD 认证及 `PensjonConfig` filter 与前一个 Endpoint 相同。
- 无请求级去重 key；每次合法调用都生成新 UUID。

### 4. 公共执行链

```text
filter / Azure AD
→ 年份 guard
→ UUID.randomUUID
→ HentAlleIdenterTilPsysTask.lagTask
→ TaskRepositoryWrapper.save
→ HTTP 202 + requestId

异步：
Task Handler
→ AndelTilkjentYtelseRepository native SQL
→ KafkaProducer.send START
→ 对每个 ident send DATA
→ send SLUTT
```

### 5. 分支

#### B1：年份非法

- `<1970` 或 `>2300`：抛异常，不生成 UUID、不保存 Task。

#### B2：Task 构造或保存失败

- Task type `hentAlleIdenterTilPsys`；payload `{år, requestId}`；properties `år`、`requestId`、`callId`，后二者均为同一 UUID。
- 序列化或 Repository save 异常直接传播；不返回 requestId。

#### B3：Task 保存成功

- 本地持久化：`Task: 不存在 → 持久化`。
- 返回 HTTP 202 text/plain，body 为 UUID 字符串；不等待数据库查询或 Kafka。
- 证据：[PensjonService.kt:44](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/ekstern/pensjon/PensjonService.kt:44)、[HentAlleIdenterTilPsysTask.kt:51](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/task/HentAlleIdenterTilPsysTask.kt:51)。

#### B4：异步查询为空

- native SQL 连接 AndelTilkjentYtelse、TilkjentYtelse、Behandling、Fagsak、活动 Personident；要求支付命令非 null，且份额起止年的闭区间覆盖请求年份；SELECT DISTINCT fagsak owner ident。
- 空结果仍发送 START，随后零个 DATA，再发送 SLUTT。
- 证据：[AndelTilkjentYtelseRepository.kt:69](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/kjerne/beregning/domene/AndelTilkjentYtelseRepository.kt:69)。

#### B5：异步查询返回多个 ident

- 顺序发送调用：START → 对 Repository 返回顺序逐项 DATA → SLUTT；SQL 无 `ORDER BY`，ident 顺序未定义。
- 每条 DTO 共用 requestId；START/SLUTT 的 personident 为 null，DATA 为对应 ident。

#### B6：真实 Kafka Producer 与 Mock Producer

- `DefaultKafkaProducer` 向 topic `teamfamilie.aapen-familie-ba-sak-identer-med-barnetrygd` 发送 JSON，不设置消息 key；`KafkaTemplate.send` 返回 future，仅挂接 `exceptionally`，方法不等待 future。
- 因发送是异步且无 key，本仓库不能证明 START/DATA/SLUTT 的 broker 确认、分区一致性或消费顺序。future 失败在回调中抛 `Feil`，但未被 handler await，是否使 Task 失败不可从此源码确认。
- `MockKafkaProducer` 只记录“跳过发送”的日志，不发布消息。
- Bean 选择取决于 profile 与 `funksjonsbrytere.kafka.producer.enabled`；运行时实际 Producer 必须结合配置。
- 证据：[KafkaProducer.kt:48](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/statistikk/producer/KafkaProducer.kt:48)、[KafkaProducer.kt:134](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/statistikk/producer/KafkaProducer.kt:134)、[KafkaProducer.kt:224](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/statistikk/producer/KafkaProducer.kt:224)。

#### B7：Handler 同步阶段失败

- payload 解析、Repository 查询或调用 Producer 本身同步抛错时，Task 失败。
- Task 注解 `maxAntallFeil=1`；精确重试/终态由外部 Task 框架合同决定。
- 若失败发生在 DATA 循环中，先前 START/DATA 可能已提交或仍在 future 中，SLUTT 不会调用；存在可观察的部分消息前缀。

### 6. 状态与数据影响汇总

- HTTP 请求：只持久化 Task，不直接查询 ident 或发送 Kafka。
- 异步读取：覆盖年份的支付份额及 fagsak owner 活动 Personident。
- 外部影响：真实 Producer 下发送 2+N 条 Kafka 消息；Mock 下不发送。
- 无其他本地业务实体写入。

### 7. 跨服务与异步关系

- Task：`hentAlleIdenterTilPsys`，业务关联字段为 år/requestId/callId；Handler `HentAlleIdenterTilPsysTask.doTask`。
- Kafka topic：`teamfamilie.aapen-familie-ba-sak-identer-med-barnetrygd`；payload 类型 `HentAlleIdenterTilPsysResponseDTO`。
- 当前 HTTP 仅返回 requestId，不等待查询、Kafka future 或消费结果。

### 8. 失败与部分成功

- Task save 失败：HTTP 非 202，无已确认后续。
- HTTP 202 后 Handler 可失败，不能改变原响应。
- DATA 循环/异步 Kafka future 可能形成 START 或部分 DATA 已发送但无 SLUTT；无补偿或同 requestId 自动重发合同可证明。
- Task 持久化 commit 时点和 Kafka retry/幂等由外部框架决定。

### 9. 组装 Behavior 时需要人工决定的事项

- 是否把 HTTP 排队和 Task/Kafka 批次纳入同一人工边界。
- 运行 profile 使用 Default 还是 Mock Producer，以及 future 异常是否能令 Task 失败，需结合运行配置/框架复核。

### 10. 证据范围与置信度

- 已追踪到年份 guard、Task Repository、payload/properties、Handler SQL、循环和真实 topic。
- NEEDS_REVIEW 具体原因：运行时配置决定注入 Default 还是 Mock Producer；本仓库无法仅从固定源码确认目标环境是否真实发布 Kafka。并且 `KafkaTemplate.send(...).exceptionally { throw Feil(...) }` 的 future 没有 await，Task 框架能否观察到异步失败无法确认。
- 其他不确定：无 key 的分区/顺序、Task 框架重试与 commit。
- 置信度：`HIGH`（HTTP 与源码调用）；异步最终交付为 `MEDIUM`。

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: HentAlleIdenterTilPsysTask
  instances:
  - instanceRole: createdTask
    identity:
      input: generated task id; payload/properties carry correlation
      binding: HentAlleIdenterTilPsysTask.id and payload/properties
    stateTransitions:
    - stateDimension: executionLifecycle
      sourceMapping:
        fields:
        - HentAlleIdenterTilPsysTask.id
        - HentAlleIdenterTilPsysTask.type
        - HentAlleIdenterTilPsysTask.triggerTid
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
      - path: src/main/kotlin/no/nav/familie/ba/sak/ekstern/pensjon/PensjonController.kt
        lines: 142-162
        fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
      - path: src/main/kotlin/no/nav/familie/ba/sak/task/HentAlleIdenterTilPsysTask.kt
        lines: 52-72
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/config/TaskRepositoryWrapper.kt
        lines: 17-37
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/task/HentAlleIdenterTilPsysTask.kt
        lines: 31-51
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/ekstern/pensjon/PensjonController.kt
        lines: 138-158
        fact: 原事实卡已定位的直接源码证据
      - path: src/main/kotlin/no/nav/familie/ba/sak/ekstern/pensjon/PensjonService.kt
        lines: 44-64
        fact: 原事实卡已定位的直接源码证据
      - path: src/main/kotlin/no/nav/familie/ba/sak/task/HentAlleIdenterTilPsysTask.kt
        lines: 51-71
        fact: 原事实卡已定位的直接源码证据
    dataMutations: []
    observations: []
observations:
- objectType: Behandling
  instanceRole: observedBehandling
  identity:
    input: path.år
    binding: Behandling.id 或查询关联键
  reason: 本 Endpoint 对该对象只读取、校验、构造响应或关联异步后续，未确认同步本地状态转移
  evidence: *id001
- objectType: Fagsak
  instanceRole: observedFagsak
  identity:
    input: path.år
    binding: Fagsak.id 或查询关联键
  reason: 本 Endpoint 对该对象只读取、校验、构造响应或关联异步后续，未确认同步本地状态转移
  evidence: *id001
- objectType: Task
  instanceRole: observedTask
  identity:
    input: generated task id; payload/properties carry correlation
    binding: Task.id 或查询关联键
  reason: 本 Endpoint 对该对象只读取、校验、构造响应或关联异步后续，未确认同步本地状态转移
  evidence: *id001
- objectType: Personident
  instanceRole: observedPersonident
  identity:
    input: path.år
    binding: Personident.id 或查询关联键
  reason: 本 Endpoint 对该对象只读取、校验、构造响应或关联异步后续，未确认同步本地状态转移
  evidence: *id001
- objectType: TilkjentYtelse
  instanceRole: observedTilkjentYtelse
  identity:
    input: path.år
    binding: TilkjentYtelse.id 或查询关联键
  reason: 本 Endpoint 对该对象只读取、校验、构造响应或关联异步后续，未确认同步本地状态转移
  evidence: *id001
- objectType: AndelTilkjentYtelse
  instanceRole: observedAndelTilkjentYtelse
  identity:
    input: path.år
    binding: AndelTilkjentYtelse.id 或查询关联键
  reason: 本 Endpoint 对该对象只读取、校验、构造响应或关联异步后续，未确认同步本地状态转移
  evidence: *id001
sourceVerifiedPersistence:
  summary: '- HTTP 请求：只持久化 Task，不直接查询 ident 或发送 Kafka。 - 异步读取：覆盖年份的支付份额及 fagsak owner 活动 Personident。 - 外部影响：真实 Producer 下发送 2+N 条 Kafka 消息；Mock 下不发送。 - 无其他本地业务实体写入。'
  evidence: *id001
transactionFacts:
  boundary: LOCAL_TRANSACTION
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: true
  partialSuccessPossible: false
  detail: '- Task save 失败：HTTP 非 202，无已确认后续。 - HTTP 202 后 Handler 可失败，不能改变原响应。 - DATA 循环/异步 Kafka future 可能形成 START 或部分 DATA 已发送但无 SLUTT；无补偿或同 requestId 自动重发合同可证明。 - Task 持久化 commit 时点和 Kafka retry/幂等由外部框架决定。 - 是否把 HTTP 排队和 Task/Kafka 批次纳入同一人工边界。 - 运行 profile 使用 Default 还是 Mock Producer，以及 future 异常是否能令 Task 失败，需结合运行配置/框架复核。'
asyncContinuations:
- boundary: AFTER_HTTP_COMMIT
  facts: '- Task：`hentAlleIdenterTilPsys`，业务关联字段为 år/requestId/callId；Handler `HentAlleIdenterTilPsysTask.doTask`。 - Kafka topic：`teamfamilie.aapen-familie-ba-sak-identer-med-barnetrygd`；payload 类型 `HentAlleIdenterTilPsysResponseDTO`。 - 当前 HTTP 仅返回 requestId，不等待查询、Kafka future 或消费结果。'
  endpointCommittedEffectsOnly: true
unresolvedPreStates: []
```
