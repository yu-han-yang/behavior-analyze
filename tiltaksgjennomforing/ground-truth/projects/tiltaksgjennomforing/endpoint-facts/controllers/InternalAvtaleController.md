# InternalAvtaleController Endpoint Source Fact Cards

## GET /internal/avtaler

### 1. 基本信息

- Endpoint ID：`internalavtale-controller-hentikkejournalfoerteavtaler`
- Handler：`InternalAvtaleController.hentIkkeJournalfoerteAvtaler`
- 源码入口：`src/main/java/no/nav/tag/tiltaksgjennomforing/journalfoering/InternalAvtaleController.java:32-48`
- 类型：`TECHNICAL`
- 分析状态：`SOURCE_TRACED`

### 2. 实际作用

向被授权的系统调用方返回所有“协议已签订但协议版本尚无 journalpostId”的协议版本，映射为归档所需的完整协议快照，并附上所属协议当前的全部补贴期。

### 3. 输入与前置检查

- 无请求参数。
- 类级 `@ProtectedWithClaims(issuer="system")` 要求 system issuer。
- `InnloggingService.validerSystembruker` 进一步要求 token 的 `sub` 等于配置的唯一系统用户 ID。
- 数据条件：`AvtaleInnhold.journalpostId is null` 且 `avtaleInngått is not null`。
- Mapper 直接对参与者、雇主和指导员三个批准时间调用 `toLocalDate()`；查询条件本身不显式保证三者非 null。

### 4. 公共执行链

Controller → system user guard → `AvtaleInnholdRepository.finnAvtaleVersjonerTilJournalfoering` JPQL → 对每个版本执行 `AvtaleTilJournalfoeringMapper.tilJournalfoering` → 读取所属 `Avtale.tilskuddPeriode` 并设入 DTO → 收集 List 返回。

### 5. 分支与流程

```yaml
branch: 无待归档版本
flow:
  - step: 1
    action: 查询 journalpostId 为空且已签订的协议版本
  - step: 2
    action: 返回空列表
outcome: SUCCESS
---
branch: 存在待归档版本且映射成功
flow:
  - step: 1
    action: 查询全部符合条件的 AvtaleInnhold
    reads:
      - AvtaleInnhold.journalpostId
      - AvtaleInnhold.avtaleInngått
  - step: 2
    action: 为每个版本复制协议类型、版本、各方标识/联系信息、日期、措施字段、审批信息和金额字段
    reads:
      - 版本字段
      - 所属协议当前 gjeldendeInnhold 中的部分职位和金额字段
  - step: 3
    action: 将所属协议的全部 TilskuddPeriode 按 SortedSet 迭代顺序附到 DTO
  - step: 4
    action: 返回 DTO 列表
outcome: SUCCESS
---
branch: 任一版本映射失败
flow:
  - step: 1
    action: 捕获 Exception，仅记录错误后原样重抛
    onFailure:
      outcome: FAILURE
      retainedEffects:
        - 仅完成数据库读取和内存 DTO，未产生写入
outcome: EXCEPTION
```

### 6. 状态与数据影响汇总

只读数据库并创建 DTO；不设置 `journalpostId`，不实际执行 journalføring，也不发布事件。

### 7. 跨服务与异步关系

无跨服务调用。该 Endpoint 供外部归档组件拉取，但当前请求只返回数据；没有 Kafka、Event、Future 或后台处理。

### 8. 失败与部分成功

系统用户 guard 失败时不查询数据库。映射任一元素失败会终止整个 Stream，已创建 DTO 仅在内存中且不返回；catch 后重抛原异常。无事务写入或部分成功。

### 9. 组装 Behavior 时需要人工决定的事项

- DTO 混合“目标历史版本”字段与所属协议“当前 gjeldendeInnhold/当前补贴期”字段，人工组装时需明确快照边界。
- Repository 查询无显式排序。
- 查询条件是否能由数据库约束保证三个批准时间非 null，当前源码未证明。

### 10. 证据范围与置信度

已追踪 system 认证、JPQL、完整 Mapper 和补贴期附加至返回；置信度高。

### 11. 对象状态事实

```yaml
objectStateFacts: []
observations:
  - objectType: AvtaleInnhold
    instanceRole: pendingJournalføringVersion
    identity:
      input: Repository 查询条件
      binding: AvtaleInnhold.id，且 journalpostId 为空并满足待归档查询
    reason: 只读取并映射待归档内容版本，不设置 journalpostId
  - objectType: TilskuddPeriode
    instanceRole: relatedTilskuddsperiodeSet
    identity:
      input: pendingJournalføringVersion.avtale.id
      binding: TilskuddPeriode.avtale.id
    reason: 仅附加到归档 DTO，不修改补贴期
  - objectType: Journalpost
    instanceRole: futureJournalpost
    reason: 当前 Endpoint 不创建 Journalpost，只返回可供外部归档的资料
transaction: { boundary: NONE, committedBeforeHttpSuccess: false, rollbackOnLocalFailure: false }
asyncBoundary: SYNCHRONOUS_READ_ONLY
evidence:
  - path: src/main/java/no/nav/tag/tiltaksgjennomforing/journalfoering/InternalAvtaleController.java
    lines: 32-43
    fact: 查询待归档 AvtaleInnhold、读取关联补贴期并构造 DTO，没有 setter/save
```

## PUT /internal/avtaler

### 1. 基本信息

- Endpoint ID：`internalavtale-controller-journalfoeravtaler`
- Handler：`InternalAvtaleController.journalfoerAvtaler`
- 源码入口：`src/main/java/no/nav/tag/tiltaksgjennomforing/journalfoering/InternalAvtaleController.java:50-58`
- 类型：`TECHNICAL`
- 分析状态：`SOURCE_TRACED`

### 2. 实际作用

接收协议版本 ID 到 journalpostId 的映射，并把数据库中实际存在的这些版本标记为已归档。请求中不存在的版本 ID 被静默忽略。

### 3. 输入与前置检查

- 请求体为 `Map<UUID,String>`；没有 Bean Validation、非空或 journalpostId 格式检查。
- 要求 system issuer，且 token `sub` 必须等于配置的系统用户 ID。
- 只加载 Map key 对应且真实存在的版本；未找到的 key 不产生异常。
- value 可以由 JSON 绑定为 null；此时字段被设为 null。

### 4. 公共执行链

Controller（事务）→ system user guard → `AvtaleInnholdRepository.findAllById(keySet)` → 遍历实体设置 `journalpostId=Map.get(id)` → `saveAll` → HTTP 200。

### 5. 分支与流程

```yaml
branch: 请求 ID 对应现有版本
flow:
  - step: 1
    action: 批量加载所有存在的 AvtaleInnhold
  - step: 2
    action: 对每个已加载版本设置请求映射中的 journalpostId
    stateChanges:
      - "AvtaleInnhold.journalpostId：旧值未知 -> 请求值（请求值可为 null）"
  - step: 3
    action: 批量保存已加载版本并提交事务
    stateChanges:
      - "已加载 AvtaleInnhold：journalpostId 持久化"
  - step: 4
    action: 返回 HTTP 200 空响应
outcome: SUCCESS
---
branch: 部分或全部请求 ID 不存在
flow:
  - step: 1
    action: findAllById 只返回存在的版本
  - step: 2
    action: 仅更新并保存返回的版本
    stateChanges:
      - "存在的 AvtaleInnhold.journalpostId：旧值未知 -> 对应请求值"
  - step: 3
    action: 不报告缺失 ID并返回 HTTP 200
outcome: PARTIAL_SUCCESS
---
branch: 空 Map
flow:
  - step: 1
    action: 不更新任何版本
  - step: 2
    action: 返回 HTTP 200
outcome: SUCCESS
```

### 6. 状态与数据影响汇总

本地唯一持久化变化是已找到版本的 `journalpostId`。该接口并不创建 journalpost，也不验证外部归档结果；它记录调用方提交的标识。

### 7. 跨服务与异步关系

无跨服务调用或异步发布。外部系统已完成 journalføring 是请求方语义，当前源码无法验证。

### 8. 失败与部分成功

方法事务覆盖加载、赋值和 `saveAll`；运行时异常按默认语义回滚全部本地变更。缺失 ID 不是异常，会形成“请求键部分未处理但返回成功”的显式部分成功。远端 journalpost 若已由调用方创建，不受本地事务回滚影响，但当前仓库看不到该远端过程。

### 9. 组装 Behavior 时需要人工决定的事项

- 是否把静默忽略缺失 ID 定义为允许的部分成功。
- null value 会使版本保持/恢复为未归档状态，是否是受支持用途。
- 外部 journalpost 的幂等、所有权和补偿不在当前仓库中。

### 10. 证据范围与置信度

已追踪 system guard、批量加载、实体字段赋值、事务与 saveAll；对本地效果置信度高，外部归档前置事实未知。

### 11. 对象状态事实

```yaml
objectStateFacts:
  - objectType: AvtaleInnhold
    instances:
      - instanceRole: targetJournalførtVersion
        identity:
          input: body map key
          binding: AvtaleInnhold.id
        stateTransitions:
          - stateDimension: journalpostLinkStatus
            sourceMapping:
              fields: [AvtaleInnhold.journalpostId]
              interpretation: null 表示 UNLINKED；非 null 表示 LINKED，但接口允许覆盖已有值
            trigger: { branch: 请求 ID 在数据库中存在, step: 2 }
            from: { kind: SET, states: [UNLINKED, LINKED] }
            to:
              kind: PREDICATE
              expression: journalpostId == body[targetJournalførtVersion.id]
            continuity: CONSTRAINT_BASED
            guards: [system issuer 校验通过, 目标 AvtaleInnhold 能由 findAllById 找到]
            outcome: SUCCESS
            transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }
            asyncBoundary: SYNCHRONOUS_LOCAL
            evidence:
              - path: src/main/java/no/nav/tag/tiltaksgjennomforing/journalfoering/InternalAvtaleController.java
                lines: 50-57
                fact: 事务内按请求 key 批量加载，将每个版本的 journalpostId 设为对应请求值并 saveAll 后返回 200
        dataMutations: []
observations:
  - objectType: Journalpost
    instanceRole: submittedJournalpostReference
    identity: { input: body map value, binding: AvtaleInnhold.journalpostId }
    reason: 仅记录调用方提交的标识；源码没有创建或验证外部 Journalpost
  - objectType: TilskuddPeriode
    instanceRole: relatedTilskuddsperiodeSet
    reason: PUT 路径不读取或修改补贴期
```
