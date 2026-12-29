# VarselController Endpoint Source Fact Cards

所有 Endpoint 都标注 `@Protected`。共同的首步是根据 `innlogget-part` 和 token issuer 构造 `Avtalepart`：TokenX 参与者/导师只使用 pid；TokenX 雇主会进行 token exchange 并查询 Altinn 组织与六类措施权限；AAD 指导员/审批人会查询或缓存命中 Axsys 单位，审批人还需 AD 组。

## GET /varsler/oversikt

### 1. 基本信息

- Endpoint ID：`varsel-controller-hentvarslermedbjelleforoversikt`
- Handler：`VarselController.hentVarslerMedBjelleForOversikt`
- 源码入口：`src/main/java/no/nav/tag/tiltaksgjennomforing/varsel/VarselController.java:28-33`
- 类型：`MIXED`
- 分析状态：`NEEDS_REVIEW`

### 2. 实际作用

返回当前所选协议角色可见的、尚未读且需要显示铃铛的全部通知。雇主身份以其有措施权限的全部企业组织号作为通知标识范围。

### 3. 输入与前置检查

- 必填 Cookie `innlogget-part`；Spring 绑定为 `Avtalerolle`。
- 需受保护端点认证，并通过 `InnloggingService` 的 issuer/角色组合、审批组等检查。
- 数据访问范围是 `Avtalepart.identifikatorer()`：通常为本人标识；雇主为 Altinn 措施权限映射中的全部 `BedriftNr`。
- 查询固定要求 `lest=false` 且 `bjelle=true`；源码未定义排序。

### 4. 公共执行链

Controller → `InnloggingService.hentAvtalepart`（按角色可能调用 Altinn/Axsys）→ `Avtalepart.identifikatorer` → `VarselRepository.findAllByLestIsFalseAndBjelleIsTrueAndIdentifikatorIn` → List 返回。

### 5. 分支与流程

```yaml
branch: 身份解析成功
flow:
  - step: 1
    action: 根据所选角色解析调用者及其可用标识范围
    externalEffects:
      - 雇主分支查询 Altinn 权限；NAV 分支查询或缓存命中 Axsys
  - step: 2
    action: 查询标识范围内 lest=false 且 bjelle=true 的通知
    reads:
      - Varsel.identifikator
      - Varsel.lest
      - Varsel.bjelle
  - step: 3
    action: 返回零个、一个或多个通知，顺序未显式指定
outcome: SUCCESS
---
branch: 身份或角色校验失败
flow:
  - step: 1
    action: 在通知查询前拒绝请求
outcome: EXCEPTION
```

### 6. 状态与数据影响汇总

本地仅查询通知，不更新 `lest`。身份解析可能产生远端只读调用；无事件或消息。

### 7. 跨服务与异步关系

雇主角色可能调用 OAuth2/Altinn 权限代理，NAV 角色可能调用 Axsys；字段和失败语义见 `InnloggetBrukerController` 同一生产调用链。本 Endpoint 无显式异步。

### 8. 失败与部分成功

Cookie/认证/角色失败发生在通知查询前。外部身份查询失败会使请求整体失败。Repository 异常传播；没有写入，故无部分成功。

### 9. 组装 Behavior 时需要人工决定的事项

- 未排序的通知是否需要消费方自行排序。
- Axsys 缓存与 Altinn 客户端 fallback/重试语义需运行时确认。
- 雇主只以“措施权限映射”的组织键为范围，而不是第一步取得的全部 Altinn 组织集合，是否符合业务边界。

### 10. 证据范围与置信度

已追踪 Controller、身份分派、标识范围和 Repository 派生查询。第三方客户端及 Axsys 缓存语义不确定，故 `NEEDS_REVIEW`。

### 11. 对象状态事实

```yaml
objectStateFacts: []
observations:
  - objectType: Varsel
    instanceRole: unreadBellVarsel
    identity:
      input: cookie.innlogget-part 与认证主体
      binding: Varsel.identifikator in Avtalepart.identifikatorer, lest=false, bjelle=true
    reason: 只读取符合接收人范围的未读铃铛通知，不修改 lest 或其他字段
  - objectType: Avtale
    instanceRole: relatedAvtale
    reason: 仅通过 Varsel.avtaleId 关联返回结果，本 Endpoint 不加载或修改协议
transaction: { boundary: NONE, committedBeforeHttpSuccess: false, rollbackOnLocalFailure: false }
asyncBoundary: SYNCHRONOUS_READ_ONLY
evidence:
  - path: src/main/java/no/nav/tag/tiltaksgjennomforing/varsel/VarselController.java
    lines: 28-33
    fact: 派生查询限定 lest=false、bjelle=true 和接收人标识，未调用 save
```

## GET /varsler/avtale-modal

### 1. 基本信息

- Endpoint ID：`varsel-controller-hentvarslermedbjelleforavtale`
- Handler：`VarselController.hentVarslerMedBjelleForAvtale`
- 源码入口：`src/main/java/no/nav/tag/tiltaksgjennomforing/varsel/VarselController.java:35-40`
- 类型：`MIXED`
- 分析状态：`NEEDS_REVIEW`

### 2. 实际作用

返回指定协议中，当前角色标识范围内所有未读且显示铃铛的通知，用于协议弹窗。

### 3. 输入与前置检查

- 必填查询参数 `avtaleId`（UUID）和 Cookie `innlogget-part`。
- 需认证并成功解析角色。
- 本方法不读取协议、不调用 `Avtalepart.sjekkTilgang`；访问范围仅靠通知记录的 `avtaleId` 和 `identifikator in 当前角色标识`。
- 固定过滤 `lest=false`、`bjelle=true`；无显式排序。

### 4. 公共执行链

Controller → 身份/权限来源解析 → `VarselRepository.findAllByLestIsFalseAndBjelleIsTrueAndAvtaleIdAndIdentifikatorIn` → List 返回。

### 5. 分支与流程

```yaml
branch: 身份解析成功
flow:
  - step: 1
    action: 解析当前角色的标识集合
    externalEffects:
      - 依角色可能查询 Altinn 或 Axsys
  - step: 2
    action: 按 avtaleId、标识集合、未读和铃铛标志查询通知
  - step: 3
    action: 返回零个、一个或多个匹配通知
outcome: SUCCESS
---
branch: 身份解析失败
flow:
  - step: 1
    action: 在通知查询前抛出认证、角色或外部权限错误
outcome: FAILURE
```

### 6. 状态与数据影响汇总

无本地写入；外部仅用于身份范围查询。

### 7. 跨服务与异步关系

同本 Controller 公共身份链；无消息、事件或后台任务。

### 8. 失败与部分成功

UUID/Cookie 绑定失败发生在 handler 前；外部身份或 Repository 失败整体传播。无部分写入。

### 9. 组装 Behavior 时需要人工决定的事项

- 是否需要显式协议级授权；源码只做通知标识范围过滤。
- 结果排序及外部权限缓存语义需人工确认。

### 10. 证据范围与置信度

已追踪到派生查询条件和返回；第三方权限/缓存运行语义未知，故 `NEEDS_REVIEW`。

### 11. 对象状态事实

```yaml
objectStateFacts: []
observations:
  - objectType: Varsel
    instanceRole: targetAvtaleUnreadBellVarsel
    identity:
      input: query.avtaleId、cookie.innlogget-part 与认证主体
      binding: Varsel.avtaleId 且 Varsel.identifikator in Avtalepart.identifikatorer
    reason: 只读取指定协议的未读铃铛通知，不更新通知状态
  - objectType: Avtale
    instanceRole: targetAvtale
    identity: { input: query.avtaleId, binding: Varsel.avtaleId }
    reason: 仅作为通知查询条件，未加载或修改协议
transaction: { boundary: NONE, committedBeforeHttpSuccess: false, rollbackOnLocalFailure: false }
asyncBoundary: SYNCHRONOUS_READ_ONLY
evidence:
  - path: src/main/java/no/nav/tag/tiltaksgjennomforing/varsel/VarselController.java
    lines: 35-40
    fact: Repository 查询按 avtaleId、接收人、lest=false、bjelle=true 过滤且无写入
```

## GET /varsler/avtale-logg

### 1. 基本信息

- Endpoint ID：`varsel-controller-hentallevarslerforavtale`
- Handler：`VarselController.hentAlleVarslerForAvtale`
- 源码入口：`src/main/java/no/nav/tag/tiltaksgjennomforing/varsel/VarselController.java:42-49`
- 类型：`MIXED`
- 分析状态：`NEEDS_REVIEW`

### 2. 实际作用

在确认当前角色对协议有访问权后，返回该协议面向当前所选角色的全部通知日志，不限已读或铃铛标志。

### 3. 输入与前置检查

- 必填查询参数 `avtaleId` 和 Cookie `innlogget-part`。
- 需认证并解析角色；随后协议必须存在且 `avtalepart.sjekkTilgang(avtale)` 成功。
- 授权规则由具体角色实现，且统一拒绝 `slettemerket` 协议。
- Repository 最终以 `avtaleId + mottaker=innloggetPart` 查询；不是按身份标识查询。
- 无显式排序。

### 4. 公共执行链

Controller → `InnloggingService.hentAvtalepart` → `AvtaleRepository.findById` → `Avtalepart.sjekkTilgang` 动态分派 → `VarselRepository.findAllByAvtaleIdAndMottaker` → List 返回。

### 5. 分支与流程

```yaml
branch: 协议存在且当前角色有访问权
flow:
  - step: 1
    action: 解析角色及权限来源
    externalEffects:
      - 依角色可能查询 Altinn 或 Axsys
  - step: 2
    action: 按 avtaleId 读取协议
  - step: 3
    action: 执行角色特定协议访问检查
    reads:
      - Avtale.slettemerket
      - 角色实现所需的参与人、组织、NAV 单位和期限字段
  - step: 4
    action: 查询该协议且 mottaker 等于 Cookie 角色的全部通知
  - step: 5
    action: 返回零个、一个或多个通知
outcome: SUCCESS
---
branch: 协议不存在
outcome: HTTP 404
---
branch: 当前角色无协议访问权
outcome: 权限异常
```

### 6. 状态与数据影响汇总

只读取协议和通知；无状态更新。身份解析可能远端读取权限。

### 7. 跨服务与异步关系

Altinn/Axsys 关系同公共身份链；本方法无其他跨服务或异步操作。

### 8. 失败与部分成功

身份解析、协议 404 或访问拒绝均发生在通知日志查询前。无事务和本地写入；已完成的外部只读调用不可回滚但不构成业务部分成功。

### 9. 组装 Behavior 时需要人工决定的事项

- 通知查询按角色而非具体标识，是否会返回同角色其他身份生成的通知取决于数据模型约束，源码未额外过滤。
- 角色权限的时间限制及 Axsys/Altinn 运行语义需结合部署确认。

### 10. 证据范围与置信度

已追踪到协议级访问检查和通知派生查询；因外部权限缓存/客户端语义为 `NEEDS_REVIEW`。

### 11. 对象状态事实

```yaml
objectStateFacts: []
observations:
  - objectType: Avtale
    instanceRole: targetAvtale
    identity: { input: query.avtaleId, binding: Avtale.id }
    reason: 读取协议仅用于角色访问检查，没有持久化变化
  - objectType: Varsel
    instanceRole: avtaleLogVarsel
    identity:
      input: query.avtaleId 与 cookie.innlogget-part
      binding: Varsel.avtaleId 与 Varsel.mottaker
    reason: 只读取目标角色在该协议上的通知日志
transaction: { boundary: NONE, committedBeforeHttpSuccess: false, rollbackOnLocalFailure: false }
asyncBoundary: SYNCHRONOUS_READ_ONLY
evidence:
  - path: src/main/java/no/nav/tag/tiltaksgjennomforing/varsel/VarselController.java
    lines: 42-49
    fact: 读取协议、执行访问检查并查询通知，没有 setter 或 save
```

## POST /varsler/{varselId}/sett-til-lest

### 1. 基本信息

- Endpoint ID：`varsel-controller-setttillest`
- Handler：`VarselController.settTilLest`
- 源码入口：`src/main/java/no/nav/tag/tiltaksgjennomforing/varsel/VarselController.java:51-59`
- 类型：`MIXED`
- 分析状态：`NEEDS_REVIEW`

### 2. 实际作用

把属于当前角色标识范围的指定通知标记为已读；重复调用会再次保存 `lest=true`。

### 3. 输入与前置检查

- 路径参数 `varselId`（UUID）和 Cookie `innlogget-part`。
- 需认证并成功解析角色/标识范围。
- 查询以 `id + identifikator in 当前角色标识` 限定所有权。
- 源码没有对 Repository 返回 null 做显式 404 处理。

### 4. 公共执行链

Controller（事务）→ 身份解析 → `VarselRepository.findByIdAndIdentifikatorIn` → `Varsel.settTilLest` → `VarselRepository.save` → HTTP 200。

### 5. 分支与流程

```yaml
branch: 找到当前角色可访问的通知
flow:
  - step: 1
    action: 解析当前角色标识范围
    externalEffects:
      - 依角色可能查询 Altinn 或 Axsys
  - step: 2
    action: 按 varselId 和标识范围读取通知
  - step: 3
    action: 标记通知已读
    stateChanges:
      - "Varsel.lest：旧值未知 -> true"
  - step: 4
    action: 保存通知
    stateChanges:
      - "Varsel：已读状态持久化"
  - step: 5
    action: 返回 HTTP 200 空响应
outcome: SUCCESS
---
branch: 通知不存在或不属于当前标识范围
flow:
  - step: 1
    action: Repository 返回 null
  - step: 2
    action: 调用 null.settTilLest 失败
    onFailure:
      outcome: FAILURE
      retainedEffects:
        - 当前事务内无通知写入
outcome: 未捕获的 NullPointerException
```

### 6. 状态与数据影响汇总

本地持久化的唯一业务变化是目标 `Varsel.lest` 变为 true。身份解析可能远端读取权限；无消息或事件注册。

### 7. 跨服务与异步关系

外部关系仅来自角色解析；通知更新自身没有外部调用或异步后续。

### 8. 失败与部分成功

方法标注 `@Transactional`。保存前的身份、查找或空指针失败不会提交通知修改；保存异常按默认运行时事务语义回滚。外部只读权限调用不受本地事务回滚。具体 Axsys 缓存和 Altinn fallback 语义未知。

### 9. 组装 Behavior 时需要人工决定的事项

- 不存在/无权限通知目前表现为未捕获空指针，而不是明确 404/403，是否作为同一失败边界。
- 已读更新对已读通知是幂等结果，但 Repository 仍执行保存。
- 外部权限缓存语义需人工确认。

### 10. 证据范围与置信度

已追踪事务、实体赋值和 Repository save；外部身份运行语义不确定，故 `NEEDS_REVIEW`。

### 11. 对象状态事实

```yaml
objectStateFacts:
  - objectType: Varsel
    instances:
      - instanceRole: targetVarsel
        identity:
          input: path.varselId 与当前 Avtalepart.identifikatorer
          binding: Varsel.id 且 Varsel.identifikator 属于调用者范围
        stateTransitions:
          - stateDimension: readStatus
            sourceMapping:
              fields: [Varsel.lest]
              interpretation: false 表示 UNREAD，true 表示 READ
            trigger: { branch: 找到调用者可访问的通知, step: 2 }
            from: { kind: SET, states: [UNREAD, READ] }
            to: { kind: EXACT, state: READ }
            continuity: CONSTRAINT_BASED
            guards: [通知 ID 与调用者标识范围匹配]
            outcome: SUCCESS
            transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }
            asyncBoundary: SYNCHRONOUS_LOCAL
            evidence:
              - path: src/main/java/no/nav/tag/tiltaksgjennomforing/varsel/VarselController.java
                lines: 51-58
                fact: 在事务内按 ID 和接收人范围加载通知，调用 settTilLest 并 save 后返回 200
        dataMutations: []
observations:
  - objectType: Avtale
    instanceRole: relatedAvtale
    reason: 仅由通知关联，不加载或修改协议
```

## POST /varsler/sett-alle-til-lest

### 1. 基本信息

- Endpoint ID：`varsel-controller-settflerevarslertillest`
- Handler：`VarselController.settFlereVarslerTilLest`
- 源码入口：`src/main/java/no/nav/tag/tiltaksgjennomforing/varsel/VarselController.java:61-66`
- 类型：`MIXED`
- 分析状态：`NEEDS_REVIEW`

### 2. 实际作用

在一个事务内按请求列表顺序逐个把通知标为已读；每项都复用单条更新逻辑并重新解析当前角色。

### 3. 输入与前置检查

- 请求体为 UUID 列表，源码没有 `@Valid`、非空或去重限制。
- 必填 Cookie `innlogget-part` 和受保护认证。
- 每个 ID 分别通过 `id + 当前角色标识范围` 查询；任一不存在或无权限会触发空指针失败。
- 空列表直接返回 200，不执行身份解析。

### 4. 公共执行链

外层事务 → 按列表顺序 `forEach` → 同实例直接调用 `settTilLest` → 每项身份解析/查找/赋值/save → 全部完成后 HTTP 200。

### 5. 分支与流程

```yaml
branch: 空列表
flow:
  - step: 1
    action: 不处理任何通知并返回 HTTP 200
outcome: SUCCESS
---
branch: 全部通知均可访问
flow:
  - step: 1
    action: 按请求顺序遍历 UUID
  - step: 2
    action: 对当前 UUID 重新解析角色标识范围
    externalEffects:
      - 每项依角色可能再次调用 Altinn；Axsys 可能命中缓存
  - step: 3
    action: 查找并标记当前通知已读
    stateChanges:
      - "当前 Varsel.lest：旧值未知 -> true"
  - step: 4
    action: 保存当前通知并继续下一项
    stateChanges:
      - "当前 Varsel：已读状态持久化到事务上下文"
  - step: 5
    action: 全部完成后提交事务并返回 HTTP 200
outcome: SUCCESS
---
branch: 第 N 项失败
when:
  - 身份/外部权限查询、通知查找后的空指针或保存失败
flow:
  - step: 1
    action: 前 N-1 项可能已执行赋值和 save
  - step: 2
    action: 当前项抛出异常并终止后续遍历
    onFailure:
      outcome: FAILURE
      retainedEffects:
        - 前序外部只读权限调用已发生且不会回滚
        - 默认运行时事务语义下，本地通知写入随外层事务回滚
outcome: FAILURE
```

### 6. 状态与数据影响汇总

成功时所有目标通知 `lest` 持久化为 true；重复 ID 会被重复查询和保存。失败时本地修改处于同一外层事务，默认随运行时异常回滚。外部权限读取可能已执行多次。

### 7. 跨服务与异步关系

每个元素都直接调用同一 Controller 实例的方法；内部调用不会新建 Spring 事务，但外层事务已生效。身份解析的 Altinn/Axsys 调用可能逐项发生；无异步任务。

### 8. 失败与部分成功

没有 per-item catch，首个失败终止循环。对运行时异常，源码可见的外层 `@Transactional` 覆盖整个循环，本地已读更新应整体回滚；远端只读调用不会回滚。若抛出非运行时异常的第三方细节、事务代理配置变化或数据库 flush 时机导致不同语义，当前源码未显示。

### 9. 组装 Behavior 时需要人工决定的事项

- 路由名“sett-alle”实际只处理请求体列出的 ID，人工命名时需避免理解为数据库全部通知。
- 是否应在循环外只解析一次身份；当前事实是逐项解析，外部调用/缓存行为可能不同。
- Axsys 缓存和 Altinn 客户端运行语义需确认。

### 10. 证据范围与置信度

已追踪循环、同类方法调用、事务注解、实体更新和 Repository save。外部身份缓存/fallback 不确定，故 `NEEDS_REVIEW`；本地全事务语义置信度高。

### 11. 对象状态事实

```yaml
objectStateFacts:
  - objectType: Varsel
    instances:
      - instanceRole: targetVarselSet
        identity:
          input: body.varselIder[] 与当前 Avtalepart.identifikatorer
          binding: 每个 Varsel.id 且 Varsel.identifikator 属于调用者范围
        stateTransitions:
          - stateDimension: readStatus
            sourceMapping:
              fields: [Varsel.lest]
              interpretation: false 表示 UNREAD，true 表示 READ
            trigger: { branch: 逐项处理请求中的通知 ID, step: 1 }
            from: { kind: SET, states: [UNREAD, READ] }
            to: { kind: EXACT, state: READ }
            continuity: CONSTRAINT_BASED
            guards: [每个通知 ID 与调用者标识范围匹配]
            outcome: SUCCESS
            transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }
            asyncBoundary: SYNCHRONOUS_LOCAL
            evidence:
              - path: src/main/java/no/nav/tag/tiltaksgjennomforing/varsel/VarselController.java
                lines: 61-65
                fact: 外层事务逐个调用单条已读方法，完成后才返回 200
              - path: src/main/java/no/nav/tag/tiltaksgjennomforing/varsel/VarselController.java
                lines: 51-58
                fact: 单条方法按 ID 和接收人加载、设为已读并保存；任一运行时失败使外层事务整体回滚
        dataMutations: []
observations:
  - objectType: Avtale
    instanceRole: relatedAvtaleSet
    reason: 仅由目标通知集合关联，不加载或修改协议
```
