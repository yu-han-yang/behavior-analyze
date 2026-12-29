# InternalDvhMeldingProdusentController Endpoint Source Fact Cards

## POST /utvikler-admin/dvh-melding/patch

### 1. 基本信息

- Endpoint ID：`internaldvhmeldingprodusent-controller-patcheavtale`
- Handler：`InternalDvhMeldingProdusentController.patcheAvtale`
- 源码入口：`src/main/java/no/nav/tag/tiltaksgjennomforing/datavarehus/InternalDvhMeldingProdusentController.java:32-43`
- 类型：`ADMIN`
- 分析状态：`NEEDS_REVIEW`

### 2. 实际作用

管理员为请求中存在的协议逐一创建 `PATCHING` 数据仓库事件记录；每条记录提交后通过 domain event 尝试向 DVH Kafka Topic 发送 Avro 消息，并在回调成功后标记为已发送。

### 3. 输入与前置检查

- 请求体为 `{"avtaleIder":[UUID,...]}`；没有 `@Valid`、非空或去重校验。
- 要求 AAD token，且 token groups 包含 `DvhMeldingProperties.gruppeTilgang`，否则 403。
- `findAllById` 只返回实际存在的协议；缺失 ID 被静默忽略。
- 事件 `utførtAv` 优先取 TokenUtils 支持 issuer 的用户标识；取不到时为字符串 `patch`。
- Avro 工厂直接解引用协议的当前内容、参与者、企业和指导员标识；缺失值可能导致同步异常。

### 4. 公共执行链

Controller admin guard → `AvtaleRepository.findAllById` → 逐协议生成 UUID/时间/执行人 → `AvroTiltakHendelseFabrikk.konstruer` → 构造 `DvhMeldingEntitet` 并注册 `DvhMeldingOpprettet` → `DvhMeldingEntitetRepository.save` → 事务事件 listener → `KafkaTemplate.send(arbeidsgiver.tiltak-dvh-melding)` → callback 成功时 `sendt=true` 并 save。

### 5. 分支与流程

```yaml
branch: 请求 ID 对应协议且单项构造/保存成功
flow:
  - step: 1
    action: 从协议当前内容构造 PATCHING Avro 事件
  - step: 2
    action: 创建 DVH 消息实体
    stateChanges:
      - "DvhMeldingEntitet：不存在 -> 已创建（sendt=false）"
  - step: 3
    action: 保存实体并在提交后提交 Kafka Future
    asyncEffects:
      - "Kafka send arbeidsgiver.tiltak-dvh-melding，key=随机 meldingId"
  - step: 4
    when:
      - Kafka Future 成功
    action: callback 标记并保存发送成功
    stateChanges:
      - "DvhMeldingEntitet.sendt：false -> true"
outcome: HTTP 返回时 Kafka 最终结果可能未知
---
branch: 部分请求 ID 不存在
flow:
  - step: 1
    action: findAllById 省略不存在的 ID
  - step: 2
    action: 仅为存在协议创建消息且不报告缺失项
outcome: PARTIAL_SUCCESS
---
branch: 第 N 个存在协议处理失败
flow:
  - step: 1
    action: 中止 forEach，后续协议不处理
    onFailure:
      outcome: PARTIAL_FAILURE
      retainedEffects:
        - 前 N-1 条 Repository save 各自已可能提交，当前方法无覆盖全循环的事务
        - 前序 Kafka 发送和 callback 更新可能已发生
outcome: FAILURE
---
branch: Kafka Future 失败
flow:
  - step: 1
    action: callback 仅记录错误，sendt 保持 false
outcome: 消息记录保留但未确认发送
```

### 6. 状态与数据影响汇总

每个成功处理的协议新增一条 `dvh_melding`；Kafka callback 成功后再把该记录 `sendt` 改为 true。协议不修改。重复 ID/重复请求可创建多条随机 ID 消息。

### 7. 跨服务与异步关系

- Topic：`arbeidsgiver.tiltak-dvh-melding`。
- Key：Avro 事件的随机 `meldingId`。
- Value：`AvroTiltakHendelse`，包含协议/版本、状态、措施、各方标识、日期、金额、批准状态和单位等。
- Future 未等待；无可证明的 correlation、去重、补偿。Producer 重试/acks/幂等配置需结合 Kafka 配置和框架。

### 8. 失败与部分成功

Controller 无 `@Transactional`，循环前缀的 save 不会因后项失败整体回滚。缺失 ID 形成静默部分成功。消息实体提交后 Kafka 失败不会回滚；Kafka 成功而 callback 本地 save 失败时，下游已有消息但 `sendt` 仍可能为 false。

### 9. 组装 Behavior 时需要人工决定的事项

- 静默忽略不存在 ID 和重复生成消息是否是预期管理语义。
- domain event phase、Repository 事务、Kafka Future 及 callback 保存的确切线程/事务需运行时确认。
- Avro 工厂第 40 行把 `arbeidsgiveravgiftBelop` 赋为 `feriepengerBelop`；是否缺陷需人工决定，事实卡不修正。

### 10. 证据范围与置信度

已追踪 Controller、Avro 工厂、实体/domain event、实际 Topic 和 callback。跨框架异步/事务及最终送达不确定，故 `NEEDS_REVIEW`。

### 11. 对象状态事实

```yaml
objectStateFacts:
  - objectType: DvhMeldingEntitet
    instances:
      - instanceRole: createdPatchMessageSet
        identity:
          input: "body.avtaleIder[]"
          binding: 每个找到的 Avtale.id 对应一个新 UUID DvhMeldingEntitet.meldingId
        stateTransitions:
          - stateDimension: persistenceLifecycle
            sourceMapping: { fields: [DvhMeldingEntitet.meldingId], interpretation: 数据库记录存在性 }
            trigger: { branch: 请求 ID 对应协议存在, step: 2 }
            from: { kind: EXACT, state: NON_EXISTENT }
            to: { kind: EXACT, state: EXISTING }
            guards: [开发者 AD 组校验通过, findAllById 返回目标协议]
            outcome: SUCCESS
            transaction: { boundary: PER_SAVE_REPOSITORY_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }
            asyncBoundary: SYNCHRONOUS_LOCAL_THEN_ASYNC_KAFKA
            evidence:
              - path: src/main/java/no/nav/tag/tiltaksgjennomforing/datavarehus/InternalDvhMeldingProdusentController.java
                lines: 32-42
                fact: 逐个已找到协议生成随机消息 ID、构造 DVH PATCH 消息实体并保存
        dataMutations: []
observations:
  - objectType: Avtale
    instanceRole: targetAvtaleSet
    identity: { input: "body.avtaleIder[]", binding: Avtale.id }
    reason: 只读取协议快照用于生成 DVH 消息，协议不变；找不到的 ID 被 findAllById 忽略
asyncContinuations:
  - sourceObject: createdPatchMessageSet
    possibleObjectEffects: ["DvhMeldingEntitet.deliveryStatus: NOT_SENT -> SENT"]
    httpGuarantee: HTTP 成功证明本地消息记录已逐项保存，但不证明 Kafka callback 成功；外部发送可失败而本地记录保留
```

## POST /utvikler-admin/dvh-melding/patchalleavtaler

### 1. 基本信息

- Endpoint ID：`internaldvhmeldingprodusent-controller-patchalleavtaler`
- Handler：`InternalDvhMeldingProdusentController.patchAlleAvtaler`
- 源码入口：`src/main/java/no/nav/tag/tiltaksgjennomforing/datavarehus/InternalDvhMeldingProdusentController.java:45-50`
- 类型：`ADMIN`
- 分析状态：`NEEDS_REVIEW`

### 2. 实际作用

在后台为全部已签订且仍满足审批检查的协议创建 DVH `PATCHING` 消息记录，并逐条异步发送到 DVH Kafka Topic。

### 3. 输入与前置检查

- 无请求参数；要求 AAD token 和 DVH 管理 AD 组。
- Service 只初筛 `gjeldendeInnhold.avtaleInngått is not null`，随后 `skalPatches` 要求 `erAvtaleInngått()` 且指导员已批准。
- `@Async void`，HTTP 不等待批处理。
- `lagDvhPatchMelding` 标注 `@Transactional`，但由同一实例内部调用，按常规 Spring proxy 语义该方法级事务不会被代理拦截；Repository save 自身事务仍可能生效。

### 4. 公共执行链

Controller admin guard → 提交 `DvhAvtalePatchService.@Async` → HTTP 返回 → 后台查询所有已签订协议 → 逐项 `skalPatches` → 自调用 `lagDvhPatchMelding` → 构造/保存实体 → domain event listener → Kafka Future/callback。

### 5. 分支与流程

```yaml
branch: 协议满足 patch 条件
when:
  - avtaleInngått 非 null
  - erAvtaleInngått 为 true
  - erGodkjentAvVeileder 为 true
flow:
  - step: 1
    action: 构造 utførtAv=system 的 PATCHING Avro 事件
  - step: 2
    action: 保存新 DVH 消息记录
    stateChanges:
      - "DvhMeldingEntitet：不存在 -> 已创建（sendt=false）"
  - step: 3
    action: domain event 提交 Kafka Future
    asyncEffects:
      - "Kafka send arbeidsgiver.tiltak-dvh-melding"
  - step: 4
    when:
      - Future 成功
    action: callback 保存 sendt=true
    stateChanges:
      - "DvhMeldingEntitet.sendt：false -> true"
outcome: 单项最终状态异步确定
---
branch: 协议不满足 patch 条件
when:
  - 未真正签订或指导员未批准
flow:
  - step: 1
    action: 跳过，不创建消息
outcome: SKIPPED
---
branch: 第 N 项未捕获异常
flow:
  - step: 1
    action: 后台遍历终止
    onFailure:
      outcome: PARTIAL_FAILURE
      retainedEffects:
        - 已处理前缀的消息记录和 Kafka 效果保留
        - HTTP 调用方无法观察后台异常
outcome: PARTIAL_FAILURE
```

### 6. 状态与数据影响汇总

后台对符合条件的每个协议新增 DVH 消息记录；callback 另行更新 `sendt`。无全批次原子性，协议自身不变。

### 7. 跨服务与异步关系

第一层是 `@Async void` 全量任务，第二层是逐条未等待 Kafka Future。没有批次 ID、进度、重试入口或补偿；消息 key 为每条随机 ID。

### 8. 失败与部分成功

HTTP 成功只证明异步调用已提交。批处理未逐项 catch，首个构造/保存异常可终止剩余任务；已完成前缀保留。Kafka 成功与本地 `sendt` callback save 可分离。自调用使方法级 `@Transactional` 是否生效不能按注解表面推断；Repository 自身事务边界和事件发布仍由 Spring Data 管理。

### 9. 组装 Behavior 时需要人工决定的事项

- Async Executor、异常处理、应用重启后的任务命运。
- 自调用事务、domain event phase 和 callback 事务边界。
- 全量重复执行的去重/下游幂等。

### 10. 证据范围与置信度

已追踪筛选、循环、事务自调用、事件和 Kafka callback；异步生命周期及跨框架事务无法静态唯一确定，故 `NEEDS_REVIEW`。

### 11. 对象状态事实

```yaml
objectStateFacts:
  - objectType: DvhMeldingEntitet
    instances:
      - instanceRole: asynchronouslyCreatedPatchMessageSet
        identity:
          input: 后台查询的已签订协议集合
          binding: 每个通过筛选的 Avtale.id 对应新 UUID DvhMeldingEntitet.meldingId
        stateTransitions:
          - stateDimension: persistenceLifecycle
            sourceMapping: { fields: [DvhMeldingEntitet.meldingId], interpretation: 数据库记录存在性 }
            trigger: { branch: 后台任务中协议已签订且指导员已批准, step: 2 }
            from: { kind: EXACT, state: NON_EXISTENT }
            to: { kind: EXACT, state: EXISTING }
            guards: [后台任务实际执行, Avtale.avtaleInngått 非 null, Avtale.godkjentAvVeileder 非 null]
            outcome: ASYNC_CONTINUATION
            transaction: { boundary: PER_MESSAGE_LOCAL_TRANSACTION, committedBeforeHttpSuccess: false, rollbackOnLocalFailure: true }
            asyncBoundary: BACKGROUND_METHOD_THEN_ASYNC_KAFKA
            evidence:
              - path: src/main/java/no/nav/tag/tiltaksgjennomforing/datavarehus/InternalDvhMeldingProdusentController.java
                lines: 45-50
                fact: Controller 仅提交全量 patch 服务调用后返回
              - path: src/main/java/no/nav/tag/tiltaksgjennomforing/datavarehus/DvhAvtalePatchService.java
                lines: 25-40
                fact: "@Async 后台查询已签订协议并逐项处理"
              - path: src/main/java/no/nav/tag/tiltaksgjennomforing/datavarehus/DvhAvtalePatchService.java
                lines: 43-61
                fact: 通过指导员批准筛选后，在单消息事务中构造并保存新 DVH 消息
        dataMutations: []
observations:
  - objectType: Avtale
    instanceRole: signedAvtaleSnapshotSet
    reason: 后台只读取协议并按签订/批准条件筛选，不修改协议
asyncContinuations:
  - sourceObject: asynchronouslyCreatedPatchMessageSet
    possibleObjectEffects: ["DvhMeldingEntitet.deliveryStatus: NOT_SENT -> SENT"]
    httpGuarantee: HTTP 成功只证明后台方法已提交；消息创建、批次完成和 Kafka 送达均可能发生在返回后，且无全批次原子性
```
