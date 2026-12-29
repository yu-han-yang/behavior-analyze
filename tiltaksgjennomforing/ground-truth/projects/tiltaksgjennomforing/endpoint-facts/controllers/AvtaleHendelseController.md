# AvtaleHendelseController Endpoint Source Fact Cards

这些管理/修复接口创建 `AvtaleMeldingEntitet`。实体构造时注册 `AvtaleMeldingOpprettet` domain event；Repository save 发布事件后，`@TransactionalEventListener` 向普通与 compact 两个 Kafka Topic 各发一次，Future callback 成功时分别把 `sendt` 或 `sendtCompacted` 设为 true 并再次保存。

## POST /utvikler-admin/avtale-hendelse/send-melding-en-avtale/{avtaleId}

### 1. 基本信息

- Endpoint ID：`avtalehendelse-controller-sendmeldingforenavtale`
- Handler：`AvtaleHendelseController.sendMeldingForEnAvtale`
- 源码入口：`src/main/java/no/nav/tag/tiltaksgjennomforing/datadeling/AvtaleHendelseController.java:38-43`
- 类型：`ADMIN`
- 分析状态：`NEEDS_REVIEW`

### 2. 实际作用

为指定协议创建一条当前快照的 `STATUSENDRING` 数据共享消息记录，并通过该记录的 domain event 尝试发送到两个 Kafka Topic。

### 3. 输入与前置检查

- 路径参数 `avtaleId`（UUID）；协议必须存在，否则 404。
- 类级 `@ProtectedWithClaims(issuer="aad")` 要求 AAD token。
- 与同 Controller 的批量接口不同，本方法没有调用 `sjekkTilgang`，因此源码没有要求开发管理员 AD 组。
- 不检查协议状态、是否已生成同类消息或是否需要重发。

### 4. 公共执行链

Controller → `AvtaleRepository.findById` → `AvtaleHendelseService.sendAvtaleHendelseMeldingPåEnAvtale` → `AvtaleMelding.create` → Jackson 序列化 → 构造并保存 `AvtaleMeldingEntitet`（注册 domain event）→ 事务事件 listener → 两次 `KafkaTemplate.send` → callbacks 可再次保存发送标志。

### 5. 分支与流程

```yaml
branch: 快照序列化并保存成功
flow:
  - step: 1
    action: 读取协议和当前 AvtaleInnhold，构造 SYSTEM 执行的 STATUSENDRING 快照
  - step: 2
    action: 生成随机 meldingId 和当前时间并序列化 JSON
  - step: 3
    action: 创建消息实体并注册 AvtaleMeldingOpprettet
    stateChanges:
      - "AvtaleMeldingEntitet：不存在 -> 已创建（sendt=false，sendtCompacted=false）"
  - step: 4
    action: 保存消息实体；事务提交后 listener 向两个 Topic 提交异步发送
    asyncEffects:
      - "Kafka send arbeidsgiver.tiltak-avtale-hendelse，key=avtaleId"
      - "Kafka send arbeidsgiver.tiltak-avtale-hendelse-compact，key=avtaleId"
  - step: 5
    when:
      - 普通 Topic Future 成功
    action: callback 标记普通发送成功并保存
    stateChanges:
      - "AvtaleMeldingEntitet.sendt：false -> true"
  - step: 6
    when:
      - compact Topic Future 成功
    action: callback 标记 compact 发送成功并保存
    stateChanges:
      - "AvtaleMeldingEntitet.sendtCompacted：false -> true"
outcome: HTTP 返回时最终 Kafka/标志状态未知
---
branch: 快照 JSON 序列化失败
flow:
  - step: 1
    action: 记录错误并从 lagMelding 返回，不创建消息
outcome: HTTP 正常返回但无消息记录、无 Kafka
---
branch: 任一 Kafka Future 失败
flow:
  - step: 1
    action: 对应 callback 只记录错误，不更新对应发送标志
outcome: 消息记录保留；另一个 Topic 仍可能成功
```

### 6. 状态与数据影响汇总

同步可证明的本地效果是成功序列化后保存一条消息记录。Kafka 和两个发送标志分别独立完成，允许 `sendt=true/sendtCompacted=false` 或相反。协议本身不变。

### 7. 跨服务与异步关系

两个 Topic、相同 `avtaleId` key、相同 JSON value；Future 均未等待。无显式 correlation ID、去重、补偿；随机 `meldingId` 不作为 Kafka key，重复调用会产生新记录和重复消息。

### 8. 失败与部分成功

协议查找失败在写入前返回 404。序列化失败被吞掉并造成 HTTP 假成功。初始 save 失败会传播；save 成功后 Kafka 任一失败不会回滚消息记录。两个 callback 分别更新同一实体，提交顺序和并发覆盖细节取决于 JPA/Kafka 回调线程运行语义。

### 9. 组装 Behavior 时需要人工决定的事项

- 单协议接口缺少 `sjekkTilgang` 是否是预期权限边界。
- `@TransactionalEventListener` 与 Repository 自带事务的精确发布时机、callback 线程事务以及两个 callback 对同一实体的并发保存需运行时确认。
- Kafka producer 的重试/acks/幂等未知。

### 10. 证据范围与置信度

已追踪至消息实体、domain event、两个 Topic 和 callbacks；由于 Future 未等待且 callback 持久化/并发事务语义不明确，标记 `NEEDS_REVIEW`。

### 11. 对象状态事实

```yaml
objectStateFacts:
  - objectType: AvtaleMeldingEntitet
    instances:
      - instanceRole: createdReplayMessage
        identity:
          input: path.avtaleId
          binding: 新 UUID 的 AvtaleMeldingEntitet.meldingId，AvtaleMeldingEntitet.avtaleId=path.avtaleId
        stateTransitions:
          - stateDimension: persistenceLifecycle
            sourceMapping: { fields: [AvtaleMeldingEntitet.meldingId], interpretation: 数据库记录存在性 }
            trigger: { branch: 协议存在且消息 JSON 序列化成功, step: 2 }
            from: { kind: EXACT, state: NON_EXISTENT }
            to: { kind: EXACT, state: EXISTING }
            guards: [path.avtaleId 对应协议存在, JSON 序列化成功]
            outcome: SUCCESS
            transaction: { boundary: REPOSITORY_LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }
            asyncBoundary: SYNCHRONOUS_LOCAL_THEN_ASYNC_KAFKA
            evidence:
              - path: src/main/java/no/nav/tag/tiltaksgjennomforing/datadeling/AvtaleHendelseController.java
                lines: 38-43
                fact: 按 path.avtaleId 读取协议并同步调用单协议重放服务
              - path: src/main/java/no/nav/tag/tiltaksgjennomforing/datadeling/AvtaleHendelseService.java
                lines: 80-90
                fact: 为该协议生成新 meldingId、构造并保存 AvtaleMeldingEntitet
        dataMutations: []
observations:
  - objectType: Avtale
    instanceRole: targetAvtale
    identity: { input: path.avtaleId, binding: Avtale.id }
    reason: 只读取协议快照用于构造消息，不修改协议
asyncContinuations:
  - sourceObject: createdReplayMessage
    possibleObjectEffects:
      - "AvtaleMeldingEntitet.deliveryStatus: NOT_SENT -> SENT（普通 Topic callback）"
      - "AvtaleMeldingEntitet.compactedDeliveryStatus: NOT_SENT -> SENT（compact Topic callback）"
    httpGuarantee: HTTP 成功只证明消息记录已保存，不证明任一 Kafka Future 成功；两种发送状态可部分成功
```

## POST /utvikler-admin/avtale-hendelse/dry-send-melding-alle-avtaler

### 1. 基本信息

- Endpoint ID：`avtalehendelse-controller-drysendmeldingalleavtaler`
- Handler：`AvtaleHendelseController.drySendMeldingAlleAvtaler`
- 源码入口：`src/main/java/no/nav/tag/tiltaksgjennomforing/datadeling/AvtaleHendelseController.java:45-50`
- 类型：`ADMIN`
- 分析状态：`NEEDS_REVIEW`

### 2. 实际作用

在后台线程读取全部协议并逐一尝试构造/序列化 `STATUSENDRING` 快照，用于验证可生成性；不保存消息，也不发送 Kafka。

### 3. 输入与前置检查

- 无请求参数。
- 需要 AAD token 且属于配置的开发管理员 AD 组。
- Service 方法标注 `@Async`；Controller 不等待返回。
- `skalSendes` 当前恒为 true，所以处理所有协议。

### 4. 公共执行链

Controller admin guard → Spring 异步代理调用 `sendAvtaleHendelseMeldingPåAlleAvtalerDRYRun` → HTTP 返回 → 后台 `AvtaleRepository.findAll` → 遍历所有协议 → `AvtaleMelding.create` → Jackson 序列化并丢弃字符串。

### 5. 分支与流程

```yaml
branch: 异步任务成功启动
flow:
  - step: 1
    action: Controller 提交 @Async 方法并结束 HTTP 请求
    asyncEffects:
      - 后台读取全部协议并逐个构造 STATUSENDRING 消息
  - step: 2
    action: 后台对每个协议序列化快照但不保存、不发送
  - step: 3
    when:
      - 单项 JSON 序列化失败
    action: 记录错误并继续下一个协议
outcome: HTTP 只证明任务已提交；后台完成数未知
---
branch: 后台未捕获异常
flow:
  - step: 1
    action: 异常终止剩余遍历
    onFailure:
      outcome: PARTIAL_FAILURE
      retainedEffects:
        - 前缀协议已完成只读构造/序列化，无持久化效果
outcome: HTTP 调用方不可观察
```

### 6. 状态与数据影响汇总

无业务持久化、Kafka 或远端修改。HTTP 返回后仍可能有大量数据库读取和 CPU/内存工作。

### 7. 跨服务与异步关系

使用 Spring `@Async void`；没有 Future、job ID、进度或回调返回给 HTTP 调用方。Executor 配置/队列/线程生命周期未在此调用链中明确。

### 8. 失败与部分成功

权限失败时不启动任务。任务开始后的异常无法通过 void 返回给调用方；JSON 异常按项捕获继续，其它异常可终止后续处理。无写入回滚问题。

### 9. 组装 Behavior 时需要人工决定的事项

- dry-run 是技术验证还是后台管理行为边界。
- `@Async` Executor 容量、拒绝策略、异常处理和应用关闭时任务命运需运行时确认。

### 10. 证据范围与置信度

已追踪后台循环和无写入事实；异步生命周期不可静态确定，故 `NEEDS_REVIEW`。

### 11. 对象状态事实

```yaml
objectStateFacts: []
observations:
  - objectType: Avtale
    instanceRole: allAvtaleSnapshots
    identity: { input: none, binding: AvtaleRepository.findAll() }
    reason: HTTP 线程只安排异步 dry-run；后台只读取、序列化并计数，不保存协议或消息实体
  - objectType: AvtaleMeldingEntitet
    instanceRole: hypotheticalReplayMessage
    reason: dry-run 调用 lagMeldingDRYRun，仅构造 JSON，不创建持久化消息记录
transaction: { boundary: NONE, committedBeforeHttpSuccess: false, rollbackOnLocalFailure: false }
asyncBoundary: BACKGROUND_METHOD_READ_ONLY
asyncContinuations:
  - method: AvtaleHendelseService.sendAvtaleHendelseMeldingPåAlleAvtalerDRYRun
    possibleObjectEffects: []
    httpGuarantee: HTTP 成功只证明异步方法已被提交，不证明全量扫描完成
evidence:
  - path: src/main/java/no/nav/tag/tiltaksgjennomforing/datadeling/AvtaleHendelseController.java
    lines: 45-50
    fact: Controller 调用 dry-run 服务后立即结束
  - path: src/main/java/no/nav/tag/tiltaksgjennomforing/datadeling/AvtaleHendelseService.java
    lines: 55-72
    fact: "@Async 后台读取全部协议并逐项调用只序列化方法"
  - path: src/main/java/no/nav/tag/tiltaksgjennomforing/datadeling/AvtaleHendelseService.java
    lines: 93-103
    fact: dry-run 方法不调用 Repository.save
```

## POST /utvikler-admin/avtale-hendelse/send-melding-alle-avtaler

### 1. 基本信息

- Endpoint ID：`avtalehendelse-controller-sendmeldingalleavtaler`
- Handler：`AvtaleHendelseController.sendMeldingAlleAvtaler`
- 源码入口：`src/main/java/no/nav/tag/tiltaksgjennomforing/datadeling/AvtaleHendelseController.java:53-59`
- 类型：`ADMIN`
- 分析状态：`NEEDS_REVIEW`

### 2. 实际作用

在后台遍历全部协议，为每个协议创建一条当前 `STATUSENDRING` 快照消息记录，并由 domain event 分别尝试发送到普通与 compact Kafka Topic。

### 3. 输入与前置检查

- 无请求参数；要求 AAD token 与开发管理员 AD 组。
- Controller 标注 `@Transactional`，但实际批处理 Service 为代理上的 `@Async void`，工作发生在另一线程，不能由 Controller 事务覆盖。
- `skalSendes` 恒为 true；没有批次去重或进度记录。

### 4. 公共执行链

Controller 事务内 admin guard → 提交 `@Async` 调用并返回/提交空事务 → 后台查询全部协议 → 顺序遍历 → 每项构造/保存消息实体 → 每次 save 触发事务事件 listener → 两个 Kafka sends/callbacks。

### 5. 分支与流程

```yaml
branch: 单个协议成功创建消息
flow:
  - step: 1
    action: 后台从协议当前状态创建 STATUSENDRING JSON
  - step: 2
    action: 保存新的消息实体
    stateChanges:
      - "当前协议对应 AvtaleMeldingEntitet：不存在 -> 已创建"
  - step: 3
    action: 提交两个 Kafka Future
    asyncEffects:
      - 普通 Topic 发送
      - compact Topic 发送
  - step: 4
    when:
      - 对应 Future 成功
    action: callback 保存对应发送标志
    stateChanges:
      - "sendt 或 sendtCompacted：false -> true"
outcome: 单项可能完全、部分或尚未发送
---
branch: 单项 JSON 序列化失败
flow:
  - step: 1
    action: 记录错误、不保存该项并继续循环
outcome: PARTIAL_SUCCESS
---
branch: 第 N 项出现未捕获异常
flow:
  - step: 1
    action: 终止后台循环
    onFailure:
      outcome: PARTIAL_FAILURE
      retainedEffects:
        - 前 N-1 项已提交的消息记录不会由 Controller 事务回滚
        - 前序 Kafka 发送与 callback 状态可能已部分完成
outcome: HTTP 调用方此前已收到成功
```

### 6. 状态与数据影响汇总

后台逐项创建消息记录；没有覆盖全批次的源码事务。每条记录的两个 Kafka 发送标志独立更新。协议业务实体不修改。

### 7. 跨服务与异步关系

第一层为 `@Async void` 批任务，第二层为每条记录两个未等待 Kafka Future。Topic/key/value 与单协议接口相同；没有批次 correlation、幂等、补偿或可查询状态。

### 8. 失败与部分成功

HTTP 返回只表示异步方法已被提交。批处理中 JSON 异常被吞掉并继续；其它未捕获异常导致已完成前缀保留。每条记录保存后 Kafka 可一边成功一边失败；远端成功和本地 callback save 失败也可能产生状态不一致。Controller 的 `@Transactional` 不跨线程。

### 9. 组装 Behavior 时需要人工决定的事项

- Spring Async Executor/异常处理、Repository save 的逐项事务、事件 phase 与 callback 事务需运行时确认。
- 是否接受重复全量触发及无批次幂等。
- HTTP 成功与后台部分成功应如何呈现。

### 10. 证据范围与置信度

已追踪两层异步、逐项持久化、domain event 和 Kafka callbacks。完成/失败传播、回调并发及事务边界跨框架，故 `NEEDS_REVIEW`。

### 11. 对象状态事实

```yaml
objectStateFacts:
  - objectType: AvtaleMeldingEntitet
    instances:
      - instanceRole: asynchronouslyCreatedReplayMessageSet
        identity:
          input: 后台 AvtaleRepository.findAll() 的每个 Avtale.id
          binding: 每个新 UUID 消息记录的 AvtaleMeldingEntitet.avtaleId
        stateTransitions:
          - stateDimension: persistenceLifecycle
            sourceMapping: { fields: [AvtaleMeldingEntitet.meldingId], interpretation: 数据库记录存在性 }
            trigger: { branch: 后台遍历中协议通过 skalSendes 且 JSON 序列化成功, step: 2 }
            from: { kind: EXACT, state: NON_EXISTENT }
            to: { kind: EXACT, state: EXISTING }
            guards: [后台任务已实际执行, JSON 序列化成功]
            outcome: ASYNC_CONTINUATION
            transaction: { boundary: PER_SAVE_REPOSITORY_TRANSACTION, committedBeforeHttpSuccess: false, rollbackOnLocalFailure: true }
            asyncBoundary: BACKGROUND_METHOD_THEN_ASYNC_KAFKA
            evidence:
              - path: src/main/java/no/nav/tag/tiltaksgjennomforing/datadeling/AvtaleHendelseController.java
                lines: 53-59
                fact: HTTP 调用进入 @Async 服务，Controller 不等待批次完成
              - path: src/main/java/no/nav/tag/tiltaksgjennomforing/datadeling/AvtaleHendelseService.java
                lines: 35-52
                fact: 后台读取全部协议并逐项调用 lagMelding
              - path: src/main/java/no/nav/tag/tiltaksgjennomforing/datadeling/AvtaleHendelseService.java
                lines: 80-90
                fact: 每项独立生成新 ID 并保存消息；序列化失败只记录日志
        dataMutations: []
observations:
  - objectType: Avtale
    instanceRole: allAvtaleSnapshots
    reason: 后台只读取协议用于消息快照，协议本身不变
asyncContinuations:
  - sourceObject: asynchronouslyCreatedReplayMessageSet
    possibleObjectEffects: [普通 Topic 发送标志独立变 true, compact Topic 发送标志独立变 true]
    httpGuarantee: HTTP 成功时后台可能尚未创建任何记录；批次无全局原子性，任一 Kafka 发送都不由 HTTP 成功保证
```
