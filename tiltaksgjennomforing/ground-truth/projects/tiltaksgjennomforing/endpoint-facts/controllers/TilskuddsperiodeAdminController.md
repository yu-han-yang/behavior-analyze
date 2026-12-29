# TilskuddsperiodeAdminController Endpoint Source Fact Cards

该 Controller 仅在 `tiltaksgjennomforing.kafka.enabled=true` 时注册；默认/生产配置为 true，labs 配置为 false。

## POST /utvikler-admin/tilskuddsperioder/send-tilskuddsperiode-godkjent-melding/{tilskuddsperiodeId}

### 1. 基本信息

- Endpoint ID：`tilskuddsperiodeadmin-controller-sendtilskuddsperiodegodkjentmelding`
- Handler：`TilskuddsperiodeAdminController.sendTilskuddsperiodeGodkjentMelding`
- 源码入口：`src/main/java/no/nav/tag/tiltaksgjennomforing/tilskuddsperiode/TilskuddsperiodeAdminController.java:46-54`
- 类型：`ADMIN`
- 分析状态：`NEEDS_REVIEW`

### 2. 实际作用

管理员为现有补贴期重新构造一条“补贴期已批准”Kafka 消息并发往退款/补贴下游；不改变补贴期或协议状态，且 `resendingsnummer` 被设为 null。

### 3. 输入与前置检查

- 路径参数 `tilskuddsperiodeId` 必须是 UUID。
- 类级 `@ProtectedWithClaims(issuer="aad")` 要求 AAD token。
- `sjekkTilgang` 要求 token groups 包含 `UtviklerTilgangProperties.gruppeTilgang`，否则 HTTP 403。
- 补贴期必须存在；否则 `RessursFinnesIkkeException` → HTTP 404。
- 消息构造会读取所属协议当前内容及补贴期的金额、日期、百分比、单位、批准人/时间等；源码未对可能的 null 值逐项 guard。

### 4. 公共执行链

Controller admin guard → `TilskuddPeriodeRepository.findById` → `TilskuddPeriode.getAvtale` → `TilskuddsperiodeGodkjentMelding.create(..., null)` → `TilskuddsperiodeKafkaProducer.publiserTilskuddsperiodeGodkjentMelding` → Jackson 序列化 → `KafkaTemplate.send(topic,key,json)` 注册 callback → handler 返回。

### 5. 分支与流程

```yaml
branch: 消息序列化成功并提交异步发送
flow:
  - step: 1
    action: 校验开发管理员 AD 组并读取补贴期及所属协议
  - step: 2
    action: 从协议当前内容与补贴期构造批准消息，resendingsnummer 设为 null
    reads:
      - 协议/版本 ID、类型、日期、参与者、雇主、指导员、企业、单位
      - 补贴期 ID、金额、日期、比例、序号、审批人和审批时间
  - step: 3
    action: 序列化为 JSON
  - step: 4
    action: 以 tilskuddsperiodeId 字符串为 Kafka key 发往批准 Topic
    asyncEffects:
      - "Kafka send: arbeidsgiver.tiltak-tilskuddsperiode-godkjent"
  - step: 5
    action: 不等待 Future 完成即结束 HTTP handler
outcome: HTTP 请求同步完成；Kafka 最终成功未知
---
branch: JSON 序列化失败
flow:
  - step: 1
    action: 记录错误并从 Producer 提前返回
    onFailure:
      outcome: PARTIAL_FAILURE
      retainedEffects:
        - 已读取数据但未发送 Kafka；Controller 仍正常返回
outcome: HTTP 成功但没有消息
---
branch: Kafka Future 后续失败
flow:
  - step: 1
    action: onFailure callback 仅记录 warn
    asyncEffects:
      - 发送失败不能由 HTTP 调用方观察
outcome: HTTP 已成功返回，消息未送达
```

### 6. 状态与数据影响汇总

无本地持久化变化。同步请求只完成权限/数据库读取、消息构造和异步 send 提交；真正 Kafka 送达可能在 HTTP 返回后发生。

### 7. 跨服务与异步关系

- Producer：`TilskuddsperiodeKafkaProducer`。
- Topic：`arbeidsgiver.tiltak-tilskuddsperiode-godkjent`。
- Key：补贴期 UUID 字符串。
- Value：完整 `TilskuddsperiodeGodkjentMelding` JSON。
- 返回值：`ListenableFuture` 未保存、未等待，只挂成功/失败日志 callback。
- 无源码可证明的重试、幂等、correlation 或补偿；相同 ID 可重复发送。

### 8. 失败与部分成功

权限/查找/消息构造失败会同步传播且不调用 Kafka。序列化失败被吞掉，HTTP 看似成功但未发送。send 调用若同步抛异常会传播；Future 异步失败仅记录日志。数据库无写事务，Kafka 成功也无需本地回滚。

### 9. 组装 Behavior 时需要人工决定的事项

- HTTP 200 应表示“提交发送”还是“已送达”；源码只证明前者。
- KafkaTemplate 的重试、acks、幂等 producer 和 callback 生命周期需结合运行配置确认。
- `resendingsnummer=null` 对下游去重的含义未知。

### 10. 证据范围与置信度

已追踪 Controller、Repository、消息字段、Producer、Topic 与 Future callback。由于 Future 未等待且 Kafka 交付语义不可静态确定，标记 `NEEDS_REVIEW`。

### 11. 对象状态事实

```yaml
objectStateFacts: []
observations:
  - objectType: TilskuddPeriode
    instanceRole: targetTilskuddsperiode
    identity: { input: path.tilskuddsperiodeId, binding: TilskuddPeriode.id }
    reason: 只读取补贴期并构造“已批准”重发消息；源码注释和实现均明确不更新状态
  - objectType: Avtale
    instanceRole: relatedAvtale
    identity: { input: targetTilskuddsperiode.avtale.id, binding: Avtale.id }
    reason: 只读取关联协议字段用于消息内容，不修改协议
transaction: { boundary: NONE, committedBeforeHttpSuccess: false, rollbackOnLocalFailure: false }
asyncBoundary: ASYNC_EXTERNAL_SEND_NO_LOCAL_TASK
externalEffects:
  - effect: 提交 TilskuddsperiodeGodkjent Kafka send
    retainedOnLaterFailure: true
    httpGuarantee: HTTP 成功只证明调用到异步 send 返回，不证明 broker 已接收
evidence:
  - path: src/main/java/no/nav/tag/tiltaksgjennomforing/tilskuddsperiode/TilskuddsperiodeAdminController.java
    lines: 45-54
    fact: 明确不更新状态；按 ID 读取补贴期和协议，构造消息并提交 Kafka producer
```

## POST /utvikler-admin/tilskuddsperioder/send-tilskuddsperiode-annullert-melding/{tilskuddsperiodeId}

### 1. 基本信息

- Endpoint ID：`tilskuddsperiodeadmin-controller-sendtilskuddsperiodeannullertmelding`
- Handler：`TilskuddsperiodeAdminController.sendTilskuddsperiodeAnnullertMelding`
- 源码入口：`src/main/java/no/nav/tag/tiltaksgjennomforing/tilskuddsperiode/TilskuddsperiodeAdminController.java:58-65`
- 类型：`ADMIN`
- 分析状态：`NEEDS_REVIEW`

### 2. 实际作用

管理员为现有补贴期发送一条“补贴期已取消”Kafka 消息，固定取消原因为 `AVTALE_ANNULLERT`；不修改数据库中的补贴期状态。

### 3. 输入与前置检查

- UUID 路径参数、AAD 认证、开发管理员 AD 组要求与上一 Endpoint 相同。
- 补贴期必须存在；不存在返回 404。
- 不检查补贴期当前状态、所属协议是否真的取消或消息是否已发过。

### 4. 公共执行链

admin guard → `TilskuddPeriodeRepository.findById` → 构造 `TilskuddsperiodeAnnullertMelding(id, AVTALE_ANNULLERT)` → Producer 序列化 → `KafkaTemplate.send` → callback → handler 返回。

### 5. 分支与流程

```yaml
branch: 序列化成功并提交发送
flow:
  - step: 1
    action: 读取指定补贴期
  - step: 2
    action: 构造固定原因为 AVTALE_ANNULLERT 的取消消息
  - step: 3
    action: 以补贴期 UUID 为 key 异步发送
    asyncEffects:
      - "Kafka send: arbeidsgiver.tiltak-tilskuddsperiode-annullert"
  - step: 4
    action: 不等待 Future 完成即返回
outcome: HTTP 同步完成；Kafka 最终结果未知
---
branch: JSON 序列化失败
flow:
  - step: 1
    action: Producer 记录错误并返回，不抛给 Controller
outcome: HTTP 成功但未发送
---
branch: Future 异步失败
flow:
  - step: 1
    action: callback 仅记录 warn
outcome: HTTP 已返回成功，消息未送达
```

### 6. 状态与数据影响汇总

不更新本地状态；唯一意图效果是异步消息。当前 HTTP 请求只保证执行到 send 调用返回。

### 7. 跨服务与异步关系

- Topic：`arbeidsgiver.tiltak-tilskuddsperiode-annullert`。
- Key：补贴期 UUID。
- Value：`tilskuddsperiodeId` 与固定 `årsak=AVTALE_ANNULLERT`。
- Future 未等待；无可证明的 correlation、去重、重试或补偿。

### 8. 失败与部分成功

权限/UUID/查找失败在发送前失败。序列化及异步发送失败对 HTTP 调用方不可见，构成“HTTP 成功但业务消息缺失”。若 send 同步抛出异常则请求失败。无本地事务可回滚。

### 9. 组装 Behavior 时需要人工决定的事项

- 管理员重发是否需要验证真实取消原因与当前状态。
- Kafka 交付/重试/幂等及重复消费行为需人工确认。

### 10. 证据范围与置信度

已追踪至实际 Topic 和 callback；Future 未等待使完成语义必须 `NEEDS_REVIEW`。

### 11. 对象状态事实

```yaml
objectStateFacts: []
observations:
  - objectType: TilskuddPeriode
    instanceRole: targetTilskuddsperiode
    identity: { input: path.tilskuddsperiodeId, binding: TilskuddPeriode.id }
    reason: 只读取补贴期 ID 并构造“已注销”重发消息；不修改 status 或 aktiv
  - objectType: Avtale
    instanceRole: relatedAvtale
    reason: 此路由不加载或修改关联协议
transaction: { boundary: NONE, committedBeforeHttpSuccess: false, rollbackOnLocalFailure: false }
asyncBoundary: ASYNC_EXTERNAL_SEND_NO_LOCAL_TASK
externalEffects:
  - effect: 提交 TilskuddsperiodeAnnullert Kafka send
    retainedOnLaterFailure: true
    httpGuarantee: HTTP 成功只证明调用到异步 send 返回，不证明 broker 已接收
evidence:
  - path: src/main/java/no/nav/tag/tiltaksgjennomforing/tilskuddsperiode/TilskuddsperiodeAdminController.java
    lines: 57-65
    fact: 明确不更新状态；按 ID 读取补贴期，构造取消消息并提交 Kafka producer
```
