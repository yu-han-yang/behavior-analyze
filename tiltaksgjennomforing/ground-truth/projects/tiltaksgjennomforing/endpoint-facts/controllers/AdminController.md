# AdminController Endpoint Source Fact Cards

所有 Endpoint 都位于 `/utvikler-admin`，要求 AAD token，并由 `sjekkTilgang` 验证调用者属于 `UtviklerTilgangProperties.gruppeTilgang`；失败抛 HTTP 403。涉及 `TilskuddsperiodeAnnullert`/`TilskuddsperiodeGodkjent` domain event 时，事务提交后的 Kafka producer 使用未等待 Future，完成语义在相应 Endpoint 标为 `NEEDS_REVIEW`。

## POST /utvikler-admin/reberegn

### 1. 基本信息

- Endpoint ID：`admin-controller-reberegnl-nnstilskudd`
- Handler：`AdminController.reberegnLønnstilskudd`
- 源码入口：`src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AdminController.java:38-46`
- 类型：`ADMIN`
- 分析状态：`SOURCE_TRACED`

### 2. 实际作用

按请求 UUID 顺序为指定协议重新计算缺失的工资补贴派生金额；只允许未取消/中止、属于三种工资补贴类且当前 `sumLonnstilskudd` 为空、所有计算输入齐全的协议。

### 3. 输入与前置检查

- 请求体为 UUID 列表；无非空、去重或 `@Valid`。
- 每个 ID 必须存在（`orElseThrow()` 无自定义 404）。
- 协议不得已取消/中止；类型必须是临时/永久工资补贴或暑期工作。
- `sumLonnstilskudd` 必须为 null；补贴比例、雇主税率、假期工资率、月薪和 OTP 率都必须非空。

### 4. 公共执行链

admin guard → 逐 UUID `AvtaleRepository.findById` → `Avtale.reberegnLønnstilskudd` → 措施类型对应 `AvtaleInnholdStrategy.regnUtTotalLonnstilskudd` → `AvtaleRepository.save`。

### 5. 分支与流程

```yaml
branch: 单项满足重算条件
flow:
  - step: 1
    action: 读取协议并校验状态、措施类型、缺失结果和计算输入
  - step: 2
    action: 计算假期工资、OTP、雇主税、工资总成本、补贴总额和全职等价月薪
    stateChanges:
      - "AvtaleInnhold.feriepengerBelop：旧值未知 -> 计算值"
      - "AvtaleInnhold.otpBelop：旧值未知 -> 计算值"
      - "AvtaleInnhold.arbeidsgiveravgiftBelop：旧值未知 -> 计算值"
      - "AvtaleInnhold.sumLonnsutgifter：旧值未知 -> 计算值"
      - "AvtaleInnhold.sumLonnstilskudd：null -> 计算值"
      - "AvtaleInnhold.manedslonn100pst：旧值未知 -> 计算值"
  - step: 3
    action: 对临时/永久工资补贴额外计算降低比例日期与降低后总额
    stateChanges:
      - "AvtaleInnhold.datoForRedusertProsent：旧值未知 -> 规则计算值或 null"
      - "AvtaleInnhold.sumLønnstilskuddRedusert：旧值未知 -> 规则计算值或 null"
  - step: 4
    action: 保存当前协议并继续
outcome: SUCCESS
---
branch: 第 N 项查找或 guard 失败
flow:
  - step: 1
    action: 抛出异常并终止循环
    onFailure:
      outcome: PARTIAL_FAILURE
      retainedEffects:
        - 前 N-1 项已通过各自 Repository save 提交；Controller 无覆盖全循环的事务
outcome: FAILURE
```

### 6. 状态与数据影响汇总

只更新协议当前内容的派生金额/日期字段。无 domain event 或外部调用。重复 ID 可能第二次因 `sumLonnstilskudd` 已非空而失败。

### 7. 跨服务与异步关系

无。

### 8. 失败与部分成功

Controller 未标注事务；逐项 save 可形成已完成前缀。当前项在 save 前失败不改变该项；后项不执行。

### 9. 组装 Behavior 时需要人工决定的事项

- 批量请求是否接受非原子部分成功。
- 空列表返回成功是否符合管理操作预期。

### 10. 证据范围与置信度

已追踪 Controller、域 guard、措施策略计算和 Repository save；置信度高。

### 11. 对象状态事实

```yaml
objectStateFacts:
  - objectType: Avtale
    instances:
      - instanceRole: targetAvtaleSet
        identity: { input: "body.avtaleIder[]", binding: Avtale.id }
        stateTransitions: []
        dataMutations:
          - field: Avtale.gjeldendeInnhold 的工资补贴派生金额与降低日期
            change: 满足计算前置条件时重新计算并逐条保存
            reasonNotState: 金额和计算日期是普通业务数据
        transaction: { boundary: PER_SAVE_REPOSITORY_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: false }
        evidence:
          - path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AdminController.java
            lines: 38-45
            fact: 循环按请求 ID 加载、重算并逐条 save，方法没有批次事务
          - path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java
            lines: 1187-1199
            fact: 只在计算输入齐全且 sumLonnstilskudd 为空时更新派生字段
observations:
  - objectType: TilskuddPeriode
    instanceRole: relatedTilskuddsperiodeSet
    reason: 此 Endpoint 不读写补贴期集合或状态
failureSemantics:
  outcome: PARTIAL_FAILURE
  localStateResult: EARLIER_ITEMS_RETAINED
  reason: 后续 ID 失败不会回滚此前逐条 save 已提交的协议
```

## POST /utvikler-admin/reberegn-mangler-dato-for-redusert-prosent/{migreringsDato}

### 1. 基本信息

- Endpoint ID：`admin-controller-reberegnvarigl-nnstilskuddsomikkeharredusertdato`
- Handler：`AdminController.reberegnVarigLønnstilskuddSomIkkeHarRedusertDato`
- 源码入口：`src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AdminController.java:48-73`
- 类型：`ADMIN`
- 分析状态：`NEEDS_REVIEW`

### 2. 实际作用

在一个事务内修复已签订、缺少降低比例日期的永久工资补贴协议：只处理补贴比例大于 67、期限超过 12 个月、未取消/中止且有补贴总额的协议，重算降低日期/金额，并按 Arena 迁移日期重建补贴期。

### 3. 输入与前置检查

- `migreringsDato` 路径值按 `yyyy-MM-dd` 绑定。
- 查询已限定永久工资补贴、降低日期为空、协议已签订。
- 进一步 guard：比例 >67、start < end-12月、未取消、无中止原因、总补贴非 null。
- 重建还要求多个计算字段齐全且协议状态非取消/中止；不满足时只跳过重建返回 false，但前一步重算已可能改变字段。

### 4. 公共执行链

admin guard → Repository 选择候选 → 事务内 forEach → `reUtregnRedusert` → `nyeTilskuddsperioderEtterMigreringFraArena(migreringsDato,false)` → save → 提交后可能由已注册取消事件触发 Kafka。

### 5. 分支与流程

```yaml
branch: 候选满足控制器过滤且可重建
flow:
  - step: 1
    action: 按永久工资补贴、缺少降低日期、已签订查询候选
  - step: 2
    action: 重算降低比例日期和降低后补贴总额
    stateChanges:
      - "AvtaleInnhold.datoForRedusertProsent：null -> startDato+1年或 null"
      - "AvtaleInnhold.sumLønnstilskuddRedusert：旧值未知 -> 按最高67%计算值或 null"
  - step: 3
    action: 删除原 UBEHANDLET/BEHANDLET_I_ARENA 期；可取消的 GODKJENT 期改为 ANNULLERT并注册事件
    stateChanges:
      - "旧 UBEHANDLET/BEHANDLET_I_ARENA TilskuddPeriode：已存在 -> 从协议集合删除"
      - "可取消的旧 GODKJENT TilskuddPeriode.status：GODKJENT -> ANNULLERT"
    asyncEffects:
      - 为被取消且 refusjonStatus 非 UTGÅTT 的期间注册 TilskuddsperiodeAnnullert
  - step: 4
    action: 为整个协议日期范围重新计算补贴期；迁移日前结束的期标为 BEHANDLET_I_ARENA，统一从1编号并加入集合
    stateChanges:
      - "新 TilskuddPeriode：不存在 -> 已创建"
  - step: 5
    action: 保存协议并在整体事务提交后处理 domain events
outcome: SUCCESS；Kafka 最终结果未知
---
branch: 控制器候选不满足额外条件
flow:
  - step: 1
    action: 跳过该协议
outcome: NO_CHANGE
---
branch: 补贴期因已发送申请或已支付而不可取消
flow:
  - step: 1
    action: 保留该 GODKJENT 期并记录错误
  - step: 2
    action: 仍生成并加入整段新期间
outcome: SUCCESS，但旧期与新期可能并存
```

### 6. 状态与数据影响汇总

事务内可更新降低字段、删除/取消旧期并新增全量期间。取消事件提交后异步发送 Kafka；已有退款状态为 `SENDT_KRAV/UTBETALT` 的批准期被保留。

### 7. 跨服务与异步关系

取消事件由 `TilskuddsperiodeKafkaProducer` 发往 `arbeidsgiver.tiltak-tilskuddsperiode-annullert`；Future 未等待，失败只记日志。

### 8. 失败与部分成功

Controller 事务覆盖全部候选循环，未捕获运行时异常应回滚本地全批次。Kafka 在提交后发生，不能随本地回滚；Future 失败对 HTTP 不可见。重建返回 false 不抛异常，重算字段仍可能保存。

### 9. 组装 Behavior 时需要人工决定的事项

- 保留不可取消批准期同时新增全量期间的重叠边界。
- 事务事件 phase、Kafka 送达/重试和回调失败语义。
- 候选查询与 Controller 二次过滤的修复口径。

### 10. 证据范围与置信度

已追踪查询、计算策略、补贴期重建、事务和取消事件；Kafka Future 未等待，故 `NEEDS_REVIEW`。

### 11. 对象状态事实

```yaml
objectStateFacts:
  - objectType: Avtale
    instances:
      - instanceRole: qualifyingVarigLønnstilskuddAvtale
        identity:
          input: Repository 条件与 path.migreringsDato
          binding: VARIG_LONNSTILSKUDD、降低日期为空、已签订并通过 Controller 条件
        stateTransitions: []
        dataMutations:
          - { field: Avtale.gjeldendeInnhold.datoForRedusertProsent, change: 重新计算, reasonNotState: 计算日期不是独立状态 }
          - { field: Avtale.gjeldendeInnhold.sumLønnstilskuddRedusert, change: 重新计算, reasonNotState: 金额不是独立状态 }
        transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }
        evidence:
          - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AdminController.java, lines: 48-71, fact: 单事务筛选、重算、重建补贴期并保存 }
  - objectType: TilskuddPeriode
    instances:
      - instanceRole: removedRebuildPeriod
        identity: { input: qualifyingVarigLønnstilskuddAvtale.id, binding: 该协议的 UBEHANDLET/BEHANDLET_I_ARENA 旧期 }
        stateTransitions:
          - stateDimension: persistenceLifecycle
            sourceMapping: { fields: [Avtale.tilskuddPeriode membership], interpretation: orphanRemoval 集合成员关系 }
            trigger: { branch: 允许重建, step: 2 }
            from: { kind: EXACT, state: EXISTING }
            to: { kind: EXACT, state: DELETED }
            guards: ["status in [UBEHANDLET, BEHANDLET_I_ARENA]", sjekkRyddingAvTilskuddsperioder 返回 true]
            outcome: SUCCESS
            transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }
            asyncBoundary: SYNCHRONOUS_LOCAL
            evidence:
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 97-101, fact: 集合配置 orphanRemoval=true }
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 988-1006, fact: 重建时移除 UBEHANDLET/BEHANDLET_I_ARENA 旧期 }
      - instanceRole: cancelledApprovedRebuildPeriod
        identity: { input: qualifyingVarigLønnstilskuddAvtale.id, binding: 该协议的 GODKJENT 旧期 }
        stateTransitions:
          - stateDimension: decisionStatus
            sourceMapping: { fields: [TilskuddPeriode.status], interpretation: TilskuddPeriodeStatus enum }
            trigger: { branch: GODKJENT 旧期允许注销, step: 2 }
            from: { kind: EXACT, state: GODKJENT }
            to: { kind: EXACT, state: ANNULLERT }
            guards: ["refusjonStatus not in [SENDT_KRAV, UTBETALT, UTGÅTT]"]
            outcome: SUCCESS
            transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }
            asyncBoundary: SYNCHRONOUS_LOCAL_THEN_AFTER_COMMIT_KAFKA
            evidence:
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 995-1001, fact: 受保护退款状态保留，否则调用注销 }
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 680-687, fact: 非 UTGÅTT 目标期写为 ANNULLERT 并注册事件 }
      - instanceRole: newlyCalculatedPeriod
        identity: { input: 协议日期范围与 path.migreringsDato, binding: 新 UUID TilskuddPeriode.id }
        stateTransitions:
          - stateDimension: persistenceLifecycle
            sourceMapping: { fields: [TilskuddPeriode.id], interpretation: 记录存在性 }
            trigger: { branch: 允许重建, step: 3 }
            from: { kind: EXACT, state: NON_EXISTENT }
            to: { kind: EXACT, state: EXISTING }
            guards: [sjekkRyddingAvTilskuddsperioder 返回 true]
            outcome: SUCCESS
            transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }
            asyncBoundary: SYNCHRONOUS_LOCAL
            evidence:
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 1008-1019, fact: 新建期，迁移日前设 BEHANDLET_I_ARENA，其余默认 UBEHANDLET并加入集合 }
asyncContinuations:
  - sourceObject: cancelledApprovedRebuildPeriod
    possibleObjectEffects: [提交后发送 TilskuddsperiodeAnnullert]
    httpGuarantee: HTTP 成功不证明所有 Kafka Future 已送达
```

## POST /utvikler-admin/reberegn-mangler-dato-for-redusert-prosent-dry-run/{migreringsDato}

### 1. 基本信息

- Endpoint ID：`admin-controller-reberegnvarigl-nnstilskuddsomikkeharredusertdatodryrun`
- Handler：`AdminController.reberegnVarigLønnstilskuddSomIkkeHarRedusertDatoDryRun`
- 源码入口：`src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AdminController.java:75-96`
- 类型：`ADMIN`
- 分析状态：`SOURCE_TRACED`

### 2. 实际作用

只统计并记录日志：在同一候选集合中有多少协议满足实际修复的 Controller 过滤条件；不重算、不重建、不保存。路径中的迁移日期实际未使用。

### 3. 输入与前置检查

- `migreringsDato` 必须能按日期绑定，但方法体不读取它。
- 管理员 AAD 组 guard。
- 查询/过滤条件与实际修复接口的控制器条件相同。

### 4. 公共执行链

admin guard → 查询候选 → 遍历并计数条件命中项 → 日志输出 → void 返回。

### 5. 分支与流程

```yaml
branch: 候选满足过滤
flow:
  - step: 1
    action: 计数器加一
outcome: 仅日志计数
---
branch: 候选不满足过滤
flow:
  - step: 1
    action: 跳过
outcome: NO_CHANGE
```

### 6. 状态与数据影响汇总

只有数据库读取、内存计数和日志；无实体赋值/save、事件或 Kafka。

### 7. 跨服务与异步关系

无。

### 8. 失败与部分成功

日期绑定、权限、查询或遍历空指针异常整体失败；无持久化部分成功。

### 9. 组装 Behavior 时需要人工决定的事项

- 路径参数未使用是否应视为接口设计遗留。
- 日志计数是否需要纳入人工运维边界。

### 10. 证据范围与置信度

已追踪至查询、过滤和无写入返回；置信度高。

### 11. 对象状态事实

```yaml
objectStateFacts: []
observations:
  - { objectType: Avtale, instanceRole: candidateVarigLønnstilskuddAvtale, identity: { input: Repository 条件, binding: Avtale.id }, reason: 仅查询、检查字段并累加内存计数 }
  - { objectType: AvtaleInnhold, instanceRole: currentAvtaleInnhold, reason: 只读取日期、金额和批准字段 }
  - { objectType: TilskuddPeriode, instanceRole: relatedTilskuddsperiodeSet, reason: dry-run 不读取或修改补贴期集合 }
transaction: { boundary: NONE, committedBeforeHttpSuccess: false, rollbackOnLocalFailure: false }
asyncBoundary: SYNCHRONOUS_READ_ONLY
evidence:
  - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AdminController.java, lines: 75-95, fact: 只有查询、条件判断、计数和日志，无 setter、事件或 save }
```

## POST /utvikler-admin/annuller-tilskuddsperiode/{tilskuddsperiodeId}

### 1. 基本信息

- Endpoint ID：`admin-controller-annullertilskuddsperiode`
- Handler：`AdminController.annullerTilskuddsperiode`
- 源码入口：`src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AdminController.java:98-108`
- 类型：`ADMIN`
- 分析状态：`NEEDS_REVIEW`

### 2. 实际作用

管理员取消指定补贴期并保存补贴期与所属协议；但退款状态为 `UTGÅTT` 时域方法明确不改状态也不发取消消息，接口仍成功返回。

### 3. 输入与前置检查

- UUID 路径参数、管理员 AAD 组。
- 补贴期必须存在，否则 404。
- 无当前补贴期状态 guard；是否变化由 `refusjonStatus` 决定。

### 4. 公共执行链

guard → `TilskuddPeriodeRepository.findById` → 所属 `Avtale.annullerTilskuddsperiode` → save period → save agreement → transaction commit → 可选取消事件 Kafka。

### 5. 分支与流程

```yaml
branch: refusjonStatus 为 UTGÅTT
flow:
  - step: 1
    action: 记录不发送取消消息并保持状态
  - step: 2
    action: 仍调用两个 Repository save
outcome: SUCCESS_NO_CHANGE
---
branch: refusjonStatus 非 UTGÅTT
flow:
  - step: 1
    action: 将补贴期状态设为取消并注册事件
    stateChanges:
      - "TilskuddPeriode.status：旧值未知 -> ANNULLERT"
    asyncEffects:
      - 注册 TilskuddsperiodeAnnullert
  - step: 2
    action: 保存补贴期和协议并提交
  - step: 3
    action: 事务后异步发送取消消息
outcome: 本地成功；Kafka 最终未知
```

### 6. 状态与数据影响汇总

非过期退款分支持久化 `status=ANNULLERT`；过期分支无业务字段变化。协议 save 用于携带 aggregate event。

### 7. 跨服务与异步关系

取消事件发往取消 Topic，Future 未等待；失败只记日志。

### 8. 失败与部分成功

本地两个 save 在同一 Controller 事务中，运行时异常回滚。提交后的 Kafka 不能回滚，发送失败不影响 HTTP 成功。

### 9. 组装 Behavior 时需要人工决定的事项

- `UTGÅTT` 返回成功但不取消的边界。
- Kafka 完成/重试/幂等。

### 10. 证据范围与置信度

本地状态与事务已追踪；异步交付不确定，故 `NEEDS_REVIEW`。

### 11. 对象状态事实

```yaml
objectStateFacts:
  - objectType: TilskuddPeriode
    instances:
      - instanceRole: targetTilskuddsperiode
        identity: { input: path.tilskuddsperiodeId, binding: TilskuddPeriode.id }
        stateTransitions:
          - stateDimension: decisionStatus
            sourceMapping: { fields: [TilskuddPeriode.status], interpretation: TilskuddPeriodeStatus enum }
            trigger: { branch: 退款状态不是 UTGÅTT, step: 2 }
            from: { kind: SET, states: [UBEHANDLET, GODKJENT, AVSLÅTT, BEHANDLET_I_ARENA, ANNULLERT] }
            to: { kind: EXACT, state: ANNULLERT }
            continuity: CONSTRAINT_BASED
            guards: [TilskuddPeriode.refusjonStatus != UTGÅTT]
            outcome: SUCCESS
            transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }
            asyncBoundary: SYNCHRONOUS_LOCAL_THEN_AFTER_COMMIT_KAFKA
            evidence:
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AdminController.java, lines: 98-107, fact: 按 path ID 加载目标期，经关联协议注销并保存 }
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 680-687, fact: 非 UTGÅTT 分支写 status=ANNULLERT；UTGÅTT 分支不变化 }
        dataMutations: []
observations:
  - { objectType: Avtale, instanceRole: relatedAvtale, identity: { input: targetTilskuddsperiode.avtale.id, binding: Avtale.id }, reason: 作为聚合根携带事件并保存，自身业务状态不变 }
asyncContinuations:
  - sourceObject: targetTilskuddsperiode
    possibleObjectEffects: [提交后发送 TilskuddsperiodeAnnullert]
    httpGuarantee: HTTP 成功证明本地事务已提交，不证明 Kafka 已送达
```

## POST /utvikler-admin/annuller-og-resend-tilskuddsperiode/{tilskuddsperiodeId}

### 1. 基本信息

- Endpoint ID：`admin-controller-annullerogresendtilskuddsperiode`
- Handler：`AdminController.annullerOgResendTilskuddsperiode`
- 源码入口：`src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AdminController.java:110-120`
- 类型：`ADMIN`
- 分析状态：`NEEDS_REVIEW`

### 2. 实际作用

取消目标补贴期，然后复制为新的已批准补贴期，继承原批准人、批准时间、单位和序号，并发布带计算后重发序号的批准事件。

### 3. 输入与前置检查

- UUID、管理员组、补贴期存在。
- 措施类型必须是临时/永久工资补贴或暑期工作。
- 在复制步骤时原期状态必须为 `ANNULLERT`；若退款为 `UTGÅTT` 且原状态不是取消，前一步不会取消，随后失败。
- 无去重 guard。

### 4. 公共执行链

guard → find period/agreement → `annullerTilskuddsperiode` → `lagNyGodkjentTilskuddsperiodeFraAnnullertPeriode` → save agreement → commit → 取消/批准事件 listeners。

### 5. 分支与流程

```yaml
branch: 可取消并复制重发
flow:
  - step: 1
    action: 原期状态设为 ANNULLERT并注册取消事件
    stateChanges:
      - "旧 TilskuddPeriode.status：旧值未知 -> ANNULLERT"
    asyncEffects:
      - 注册取消事件
  - step: 2
    action: 复制旧期为新 UUID；新期设 GODKJENT并继承审批字段
    stateChanges:
      - "新 TilskuddPeriode：不存在 -> 已创建"
      - "新 TilskuddPeriode.status：UBEHANDLET -> GODKJENT"
      - "旧 TilskuddPeriode.aktiv：短暂 false -> true"
  - step: 3
    action: 计算相同 løpenummer 的历史取消数量并注册批准事件
    asyncEffects:
      - 注册带 resendingsnummer 的 TilskuddsperiodeGodkjent
  - step: 4
    action: 保存协议并提交
outcome: 本地成功；两个 Kafka 结果未知
---
branch: 复制 guard 失败
flow:
  - step: 1
    action: 抛出错误并回滚事务内取消/复制
outcome: FAILURE
```

### 6. 状态与数据影响汇总

成功新增一个 active、GODKJENT 补贴期；旧取消期最终也被设为 active=true。两个 domain event 可产生两条不同 Topic 消息。

### 7. 跨服务与异步关系

取消 Topic 与批准 Topic，各自未等待 Future；重发序号用于批准消息字段，但下游幂等规则未知。

### 8. 失败与部分成功

本地在一个事务中原子提交/回滚。提交后两个 Kafka 可分别成功或失败，形成远端部分成功，HTTP 无法观察。

### 9. 组装 Behavior 时需要人工决定的事项

- 旧取消期与新批准期都 active=true 是否预期。
- 两 Topic 的顺序、原子性与下游补偿未知。

### 10. 证据范围与置信度

本地域步骤已追踪；跨 Topic 最终一致性不确定，故 `NEEDS_REVIEW`。

### 11. 对象状态事实

```yaml
objectStateFacts:
  - objectType: TilskuddPeriode
    instances:
      - instanceRole: previousTilskuddsperiode
        identity: { input: path.tilskuddsperiodeId, binding: TilskuddPeriode.id }
        stateTransitions:
          - stateDimension: decisionStatus
            sourceMapping: { fields: [TilskuddPeriode.status], interpretation: TilskuddPeriodeStatus enum }
            trigger: { branch: 旧期退款不是 UTGÅTT, step: 2 }
            from: { kind: SET, states: [UBEHANDLET, GODKJENT, AVSLÅTT, BEHANDLET_I_ARENA, ANNULLERT] }
            to: { kind: EXACT, state: ANNULLERT }
            continuity: CONSTRAINT_BASED
            guards: [refusjonStatus != UTGÅTT]
            outcome: SUCCESS
            transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }
            asyncBoundary: SYNCHRONOUS_LOCAL_THEN_AFTER_COMMIT_KAFKA
            evidence:
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AdminController.java, lines: 110-119, fact: 以 path ID 旧期为目标先注销再生成批准副本 }
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 680-687, fact: 非 UTGÅTT 分支将旧期设为 ANNULLERT }
        dataMutations:
          - { field: TilskuddPeriode.aktiv, change: 复制时短暂 false 后明确恢复 true, reasonNotState: 最终持久化仍为 ACTIVE }
      - instanceRole: newApprovedTilskuddsperiode
        identity: { input: previousTilskuddsperiode 的复制字段, binding: 新 UUID TilskuddPeriode.id }
        stateTransitions:
          - stateDimension: persistenceLifecycle
            sourceMapping: { fields: [TilskuddPeriode.id], interpretation: 记录存在性 }
            trigger: { branch: 旧期已为 ANNULLERT, step: 3 }
            from: { kind: EXACT, state: NON_EXISTENT }
            to: { kind: EXACT, state: EXISTING }
            guards: [previousTilskuddsperiode.status == ANNULLERT]
            outcome: SUCCESS
            transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }
            asyncBoundary: SYNCHRONOUS_LOCAL_THEN_AFTER_COMMIT_KAFKA
            evidence:
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 1055-1068, fact: 创建新 UUID 副本，设 GODKJENT并加入集合 }
          - stateDimension: decisionStatus
            sourceMapping: { fields: [TilskuddPeriode.status], interpretation: 新副本创建后的 enum 状态 }
            trigger: { branch: 初始化新批准副本, step: 3 }
            from: { kind: EXACT, state: UBEHANDLET }
            to: { kind: EXACT, state: GODKJENT }
            guards: [previousTilskuddsperiode.status == ANNULLERT]
            outcome: SUCCESS
            transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }
            asyncBoundary: SYNCHRONOUS_LOCAL_THEN_AFTER_COMMIT_KAFKA
            evidence:
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/TilskuddPeriode.java, lines: 74-86, fact: 复制方法创建默认 UBEHANDLET 新实例 }
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 1060-1067, fact: 同一新实例随后设为 GODKJENT并注册批准事件 }
asyncContinuations:
  - sourceObjects: [previousTilskuddsperiode, newApprovedTilskuddsperiode]
    possibleObjectEffects: [取消消息与批准消息分别异步发送]
    httpGuarantee: 两个 Kafka Future 独立，允许外部部分成功；本地事务失败则本地转移全部回滚
```

## POST /utvikler-admin/annuller-og-generer-tilskuddsperiode/{tilskuddsperiodeId}

### 1. 基本信息

- Endpoint ID：`admin-controller-annulleroggenerertilskuddsperiode`
- Handler：`AdminController.annullerOgGenererTilskuddsperiode`
- 源码入口：`src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AdminController.java:122-132`
- 类型：`ADMIN`
- 分析状态：`NEEDS_REVIEW`

### 2. 实际作用

取消目标补贴期并复制出同日期、金额、比例和序号的新未处理补贴期。

### 3. 输入与前置检查

- UUID、管理员组、记录存在。
- 三种支持措施类型；复制时旧期必须已是 `ANNULLERT`。
- `UTGÅTT` 退款可能阻止前一步取消并导致后续 guard 失败。

### 4. 公共执行链

guard → find → agreement.cancel → agreement.copy-as-unhandled → save agreement → commit → 可选取消事件 Kafka。

### 5. 分支与流程

```yaml
branch: 可取消并生成
flow:
  - step: 1
    action: 将旧期设 ANNULLERT并注册取消事件
    stateChanges:
      - "旧 TilskuddPeriode.status：旧值未知 -> ANNULLERT"
    asyncEffects:
      - 注册 TilskuddsperiodeAnnullert
  - step: 2
    action: 复制为新 UUID 的 UBEHANDLET 期并加入协议
    stateChanges:
      - "新 TilskuddPeriode：不存在 -> 已创建（status=UBEHANDLET，aktiv=true）"
      - "旧 TilskuddPeriode.aktiv：短暂 false -> true"
  - step: 3
    action: 保存协议并提交
outcome: 本地成功；取消 Kafka 未知
---
branch: guard 失败
outcome: 事务回滚
```

### 6. 状态与数据影响汇总

新增未处理期，旧期取消但最终 active=true；可能发布取消消息，不发布新期批准消息。

### 7. 跨服务与异步关系

仅取消事件 Kafka，Future 未等待。

### 8. 失败与部分成功

本地事务回滚完整；提交后 Kafka 失败不会撤销新旧补贴期状态。

### 9. 组装 Behavior 时需要人工决定的事项

- active 语义及重复生成容许性。
- Kafka 最终交付。

### 10. 证据范围与置信度

本地复制与事件已追踪；异步送达不确定，故 `NEEDS_REVIEW`。

### 11. 对象状态事实

```yaml
objectStateFacts:
  - objectType: TilskuddPeriode
    instances:
      - instanceRole: previousTilskuddsperiode
        identity: { input: path.tilskuddsperiodeId, binding: TilskuddPeriode.id }
        stateTransitions:
          - stateDimension: decisionStatus
            sourceMapping: { fields: [TilskuddPeriode.status], interpretation: TilskuddPeriodeStatus enum }
            trigger: { branch: 旧期退款不是 UTGÅTT, step: 2 }
            from: { kind: SET, states: [UBEHANDLET, GODKJENT, AVSLÅTT, BEHANDLET_I_ARENA, ANNULLERT] }
            to: { kind: EXACT, state: ANNULLERT }
            continuity: CONSTRAINT_BASED
            guards: [refusjonStatus != UTGÅTT]
            outcome: SUCCESS
            transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }
            asyncBoundary: SYNCHRONOUS_LOCAL_THEN_AFTER_COMMIT_KAFKA
            evidence:
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AdminController.java, lines: 122-131, fact: 按 path ID 对旧期先注销再创建新未处理期 }
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 680-687, fact: 非 UTGÅTT 分支将旧期设为 ANNULLERT }
        dataMutations:
          - { field: TilskuddPeriode.aktiv, change: 复制时短暂 false 后恢复 true, reasonNotState: 最终未停用 }
      - instanceRole: newUnprocessedTilskuddsperiode
        identity: { input: previousTilskuddsperiode 的复制字段, binding: 新 UUID TilskuddPeriode.id }
        stateTransitions:
          - stateDimension: persistenceLifecycle
            sourceMapping: { fields: [TilskuddPeriode.id], interpretation: 记录存在性 }
            trigger: { branch: 旧期已为 ANNULLERT, step: 3 }
            from: { kind: EXACT, state: NON_EXISTENT }
            to: { kind: EXACT, state: EXISTING }
            guards: [previousTilskuddsperiode.status == ANNULLERT]
            outcome: SUCCESS
            transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }
            asyncBoundary: SYNCHRONOUS_LOCAL
            evidence:
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 1084-1091, fact: 从 ANNULLERT 旧实例复制出新 UUID、active=true、status=UBEHANDLET 并加入集合 }
asyncContinuations:
  - sourceObject: previousTilskuddsperiode
    possibleObjectEffects: [提交后发送取消消息]
    httpGuarantee: HTTP 成功不证明 Kafka 已送达；新未处理期没有批准消息
```

## POST /utvikler-admin/annuller-og-generer-behandlet-i-arena-perioder/{avtaleId}/{dato}

### 1. 基本信息

- Endpoint ID：`admin-controller-annulleroggenererbehandletiarenaperioder`
- Handler：`AdminController.annullerOgGenererBehandletIArenaPerioder`
- 源码入口：`src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AdminController.java:134-150`
- 类型：`ADMIN`
- 分析状态：`NEEDS_REVIEW`

### 2. 实际作用

对指定协议中结束日期早于给定日期的所有补贴期逐一取消，并各复制为新的 `BEHANDLET_I_ARENA` 期。

### 3. 输入与前置检查

- `avtaleId` UUID；`dato` 为 `yyyy-MM-dd`。
- 管理员组；协议必须存在。
- Repository 按所属协议和 `sluttDato < dato` 选择期间。
- 每项复制要求支持措施类型且取消后状态为 `ANNULLERT`。

### 4. 公共执行链

guard → find agreement → query periods before date → 事务内复制列表后 forEach cancel + copy Arena → save agreement → commit/events。

### 5. 分支与流程

```yaml
branch: 所有选中期间均成功
flow:
  - step: 1
    action: 查询截止日前结束的期间
  - step: 2
    action: 对每期取消
    stateChanges:
      - "旧 TilskuddPeriode.status：旧值未知 -> ANNULLERT"
    asyncEffects:
      - 对实际取消项注册取消事件
  - step: 3
    action: 复制为新 BEHANDLET_I_ARENA 期
    stateChanges:
      - "新 TilskuddPeriode：不存在 -> 已创建（status=BEHANDLET_I_ARENA，aktiv=true）"
      - "旧 TilskuddPeriode.aktiv：短暂 false -> true"
  - step: 4
    action: 保存协议并提交
outcome: SUCCESS；Kafka 最终未知
---
branch: 第 N 项失败
flow:
  - step: 1
    action: 终止循环
    onFailure:
      outcome: FAILURE
      retainedEffects:
        - 本地所有项在同一事务，运行时异常下回滚
outcome: FAILURE
```

### 6. 状态与数据影响汇总

每个成功目标新增 Arena 已处理副本并取消旧期；空查询只保存协议并成功。取消事件数量依旧期退款状态而异。

### 7. 跨服务与异步关系

提交后可发送多条取消 Kafka；Future 分别未等待，无批次原子性。

### 8. 失败与部分成功

本地事务覆盖循环与 save。提交后多条 Kafka 可形成任意成功前缀/组合，无法由 HTTP 观察。

### 9. 组装 Behavior 时需要人工决定的事项

- 多消息无顺序/原子保证及旧新都 active 的含义。
- 日期严格早于，不含等于。

### 10. 证据范围与置信度

本地查询/循环/事务已追踪；多 Future 完成不确定，故 `NEEDS_REVIEW`。

### 11. 对象状态事实

```yaml
objectStateFacts:
  - objectType: TilskuddPeriode
    instances:
      - instanceRole: previousTilskuddsperiodeBeforeDate
        identity: { input: path.avtaleId 与 path.dato, binding: TilskuddPeriode.avtale.id 且 sluttDato < dato }
        stateTransitions:
          - stateDimension: decisionStatus
            sourceMapping: { fields: [TilskuddPeriode.status], interpretation: TilskuddPeriodeStatus enum }
            trigger: { branch: 遍历查询结果且退款不是 UTGÅTT, step: 2 }
            from: { kind: SET, states: [UBEHANDLET, GODKJENT, AVSLÅTT, BEHANDLET_I_ARENA, ANNULLERT] }
            to: { kind: EXACT, state: ANNULLERT }
            continuity: CONSTRAINT_BASED
            guards: [refusjonStatus != UTGÅTT]
            outcome: SUCCESS
            transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }
            asyncBoundary: SYNCHRONOUS_LOCAL_THEN_AFTER_COMMIT_KAFKA
            evidence:
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AdminController.java, lines: 134-149, fact: 按协议和截止日期查询旧期并在单事务逐项注销、复制、保存 }
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 680-687, fact: 非 UTGÅTT 旧期写为 ANNULLERT }
      - instanceRole: newArenaProcessedTilskuddsperiode
        identity: { input: previousTilskuddsperiodeBeforeDate 的复制字段, binding: 新 UUID TilskuddPeriode.id }
        stateTransitions:
          - stateDimension: persistenceLifecycle
            sourceMapping: { fields: [TilskuddPeriode.id], interpretation: 记录存在性 }
            trigger: { branch: 旧期成功注销, step: 3 }
            from: { kind: EXACT, state: NON_EXISTENT }
            to: { kind: EXACT, state: EXISTING }
            guards: [previousTilskuddsperiodeBeforeDate.status == ANNULLERT]
            outcome: SUCCESS
            transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }
            asyncBoundary: SYNCHRONOUS_LOCAL
            evidence:
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 1094-1102, fact: 创建新 UUID 副本、设 BEHANDLET_I_ARENA 并加入集合；旧实例最终 active=true }
asyncContinuations:
  - sourceObject: previousTilskuddsperiodeBeforeDate
    possibleObjectEffects: [每个非 UTGÅTT 旧期可能产生提交后取消消息]
    httpGuarantee: 本地批次原子提交；多个 Kafka Future 不由 HTTP 成功保证
```

## POST /utvikler-admin/lag-tilskuddsperioder-for-en-avtale/{avtaleId}/{migreringsDato}

### 1. 基本信息

- Endpoint ID：`admin-controller-lagtilskuddsperioderpaenavtale`
- Handler：`AdminController.lagTilskuddsperioderPåEnAvtale`
- 源码入口：`src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AdminController.java:152-161`
- 类型：`ADMIN`
- 分析状态：`NEEDS_REVIEW`

### 2. 实际作用

按协议全日期范围重新生成补贴期，并把迁移日前完成的期间标成 `BEHANDLET_I_ARENA`；此前未处理/Arena 期被移除，可取消的批准期被取消。

### 3. 输入与前置检查

- UUID 协议 ID、日期格式、管理员组、协议存在。
- 必需计算字段齐全且协议非取消/中止，否则域方法返回 false；Controller 仍 save 并成功。
- 对批准期的退款状态决定取消、保留或不变。

### 4. 公共执行链

guard → find → `nyeTilskuddsperioderEtterMigreringFraArena(date,false)` → save agreement → commit/events。

### 5. 分支与流程

```yaml
branch: 重建 guard 通过
flow:
  - step: 1
    action: 移除旧 UBEHANDLET/BEHANDLET_I_ARENA 期
    stateChanges:
      - "旧期：已存在 -> 从协议集合删除"
  - step: 2
    action: 取消可取消 GODKJENT 期；保留 SENDT_KRAV/UTBETALT 期
    stateChanges:
      - "可取消旧期.status：GODKJENT -> ANNULLERT"
    asyncEffects:
      - 注册取消事件
  - step: 3
    action: 生成全日期范围新期，迁移日前结束者设 BEHANDLET_I_ARENA，从1编号并加入
    stateChanges:
      - "新 TilskuddPeriode：不存在 -> 已创建"
  - step: 4
    action: 保存提交
outcome: SUCCESS；Kafka 未知
---
branch: 重建 guard 不通过
flow:
  - step: 1
    action: 不改变期间并返回 false
  - step: 2
    action: Controller 仍 save 并成功
outcome: SUCCESS_NO_CHANGE
```

### 6. 状态与数据影响汇总

可能批量删除、取消、新增补贴期；不返回是否真正重建。

### 7. 跨服务与异步关系

取消事件 Kafka Future 未等待。

### 8. 失败与部分成功

本地单事务；提交后取消消息可部分失败。保留批准期与新全量期可能共存。

### 9. 组装 Behavior 时需要人工决定的事项

- false 被吞成 HTTP 成功的语义。
- 保留不可取消期与新期重叠、Kafka 最终一致性。

### 10. 证据范围与置信度

重建分支和事务已追踪；异步不确定，故 `NEEDS_REVIEW`。

### 11. 对象状态事实

```yaml
objectStateFacts:
  - objectType: Avtale
    instances:
      - instanceRole: targetAvtale
        identity: { input: path.avtaleId, binding: Avtale.id }
        stateTransitions: []
        dataMutations: []
        evidence:
          - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AdminController.java, lines: 152-160, fact: 加载唯一目标协议，调用迁移重建并在本地事务保存 }
  - objectType: TilskuddPeriode
    instances:
      - instanceRole: removedRebuildPeriod
        identity: { input: path.avtaleId, binding: 目标协议中 UBEHANDLET/BEHANDLET_I_ARENA 旧期 }
        stateTransitions:
          - stateDimension: persistenceLifecycle
            sourceMapping: { fields: [Avtale.tilskuddPeriode membership], interpretation: orphanRemoval 集合成员关系 }
            trigger: { branch: 允许重建, step: 2 }
            from: { kind: EXACT, state: EXISTING }
            to: { kind: EXACT, state: DELETED }
            guards: ["status in [UBEHANDLET, BEHANDLET_I_ARENA]", sjekkRyddingAvTilskuddsperioder 返回 true]
            outcome: SUCCESS
            transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }
            asyncBoundary: SYNCHRONOUS_LOCAL
            evidence:
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 97-101, fact: 集合配置 orphanRemoval=true }
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 988-1006, fact: 允许重建时移除两类旧期并按条件注销 GODKJENT 旧期 }
      - instanceRole: newMigratedTilskuddsperiode
        identity: { input: targetAvtale 日期范围与 path.migreringsDato, binding: 新 UUID TilskuddPeriode.id }
        stateTransitions:
          - stateDimension: persistenceLifecycle
            sourceMapping: { fields: [TilskuddPeriode.id], interpretation: 记录存在性 }
            trigger: { branch: 允许重建, step: 3 }
            from: { kind: EXACT, state: NON_EXISTENT }
            to: { kind: EXACT, state: EXISTING }
            guards: [sjekkRyddingAvTilskuddsperioder 返回 true]
            outcome: SUCCESS
            transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }
            asyncBoundary: SYNCHRONOUS_LOCAL
            evidence:
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 1008-1019, fact: 创建新期，迁移日前设 BEHANDLET_I_ARENA，其余默认 UBEHANDLET }
asyncContinuations:
  - possibleObjectEffects: [被注销 GODKJENT 旧期的取消消息]
    httpGuarantee: HTTP 成功不证明提交后 Kafka Future 已完成
```

## POST /utvikler-admin/reberegn-ubehandlede-tilskuddsperioder/{avtaleId}

### 1. 基本信息

- Endpoint ID：`admin-controller-reberegnubehandledetilskuddsperioder`
- Handler：`AdminController.reberegnUbehandledeTilskuddsperioder`
- 源码入口：`src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AdminController.java:163-171`
- 类型：`ADMIN`
- 分析状态：`SOURCE_TRACED`

### 2. 实际作用

删除协议的全部未处理补贴期，从最后一个已批准期的次日（没有已批准期时从剩余集合第一期开始日）到协议结束日重新计算未处理期，并把整个补贴期集合重新从 1 编号。

### 3. 输入与前置检查

- UUID、管理员组、协议存在。
- 措施必须为临时/永久工资补贴或暑期工作。
- 删除未处理期后，如果没有已批准期且集合为空，调用 `first()` 会失败。
- 无协议状态 guard。

### 4. 公共执行链

guard → find → `Avtale.reberegnUbehandledeTilskuddsperioder` → remove → choose start → calculate/add → renumber all → save → commit。

### 5. 分支与流程

```yaml
branch: 至少有已批准期
flow:
  - step: 1
    action: 从集合删除全部 UBEHANDLET 期
    stateChanges:
      - "旧 UBEHANDLET TilskuddPeriode：已存在 -> 已删除"
  - step: 2
    action: 取 løpenummer 最大的 GODKJENT 期结束日次日作为起点
  - step: 3
    action: 生成至协议结束日的新期并加入，随后重新编号全集合
    stateChanges:
      - "新 TilskuddPeriode：不存在 -> 已创建"
      - "全部剩余/新 TilskuddPeriode.løpenummer：旧值未知 -> 从1连续编号"
  - step: 4
    action: 保存协议
outcome: SUCCESS
---
branch: 无已批准期但仍有其他状态期
flow:
  - step: 1
    action: 从剩余 SortedSet 第一项开始日生成并重新编号
    stateChanges:
      - "新 TilskuddPeriode：不存在 -> 已创建"
      - "全集合 løpenummer：旧值未知 -> 从1连续编号"
outcome: SUCCESS
---
branch: 删除后集合为空
flow:
  - step: 1
    action: 调用 first() 失败
    onFailure:
      outcome: FAILURE
      retainedEffects:
        - 当前事务内删除将回滚
outcome: EXCEPTION
```

### 6. 状态与数据影响汇总

删除旧未处理期、新增计算期，并可能改写所有状态期间的 `løpenummer`。无 domain event。

### 7. 跨服务与异步关系

无。

### 8. 失败与部分成功

Controller 事务覆盖全部修改，运行时异常回滚。无远端不可回滚效果。

### 9. 组装 Behavior 时需要人工决定的事项

- 对取消/Arena 等非批准剩余期也重新编号是否属于预期修复范围。
- 空集合失败的外部 HTTP 映射。

### 10. 证据范围与置信度

已追踪集合变更、起点分支、编号和 save；置信度高。

### 11. 对象状态事实

```yaml
objectStateFacts:
  - objectType: TilskuddPeriode
    instances:
      - instanceRole: previousUnprocessedTilskuddsperiode
        identity: { input: path.avtaleId, binding: 目标协议中 status=UBEHANDLET 的 TilskuddPeriode.id }
        stateTransitions:
          - stateDimension: persistenceLifecycle
            sourceMapping: { fields: [Avtale.tilskuddPeriode membership], interpretation: orphanRemoval 集合成员关系 }
            trigger: { branch: 重算所有未处理期, step: 2 }
            from: { kind: EXACT, state: EXISTING }
            to: { kind: EXACT, state: DELETED }
            guards: [TilskuddPeriode.status == UBEHANDLET]
            outcome: SUCCESS
            transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }
            asyncBoundary: SYNCHRONOUS_LOCAL
            evidence:
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 97-101, fact: 集合配置 orphanRemoval=true }
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 1027-1038, fact: 从集合移除全部 UBEHANDLET 旧实例 }
      - instanceRole: newRecalculatedTilskuddsperiode
        identity: { input: 目标协议剩余期间与结束日期, binding: 新 UUID TilskuddPeriode.id }
        stateTransitions:
          - stateDimension: persistenceLifecycle
            sourceMapping: { fields: [TilskuddPeriode.id], interpretation: 记录存在性 }
            trigger: { branch: 计算替代未处理期, step: 3 }
            from: { kind: EXACT, state: NON_EXISTENT }
            to: { kind: EXACT, state: EXISTING }
            guards: [协议措施类型为三类工资补贴之一]
            outcome: SUCCESS
            transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }
            asyncBoundary: SYNCHRONOUS_LOCAL
            evidence:
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AdminController.java, lines: 163-170, fact: 按 path ID 在事务中调用重算并保存协议 }
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 1040-1052, fact: 重新计算默认 UBEHANDLET 新期并加入集合 }
        dataMutations:
          - { field: TilskuddPeriode.løpenummer, change: 对重算后的完整集合重新编号, reasonNotState: 顺序编号不是业务状态 }
observations:
  - { objectType: Avtale, instanceRole: targetAvtale, identity: { input: path.avtaleId, binding: Avtale.id }, reason: 作为聚合根保存集合变化，自身生命周期不变 }
```

## POST /utvikler-admin/finn-avtaler-med-tilskuddsperioder-feil-datoer

### 1. 基本信息

- Endpoint ID：`admin-controller-finntilskuddsperiodermedfeildatoer`
- Handler：`AdminController.finnTilskuddsperioderMedFeilDatoer`
- 源码入口：`src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AdminController.java:173-191`
- 类型：`ADMIN`
- 分析状态：`SOURCE_TRACED`

### 2. 实际作用

扫描已签订且至少有补贴期的临时工资补贴协议；若某期的开始日早于前一序号期间的开始日，仅记录警告日志，不修改数据也不返回明细。

### 3. 输入与前置检查

- 无参数；管理员组。
- 先查全部临时工资补贴，再在内存移除未签订或无期间协议。
- 对 `løpenummer>1` 的每期，必须能找到 `løpenummer-1`，否则 `orElseThrow()` 失败。

### 4. 公共执行链

guard → `findAllByTiltakstype(MIDLERTIDIG_LONNSTILSKUDD)` → 内存过滤 → 嵌套遍历 → 查找前序号期 → 日期比较 → 可选 warn → void 返回。

### 5. 分支与流程

```yaml
branch: 日期逆序
when:
  - 当前 løpenummer > 1
  - 当前 startDato 早于前一序号 startDato
flow:
  - step: 1
    action: 记录包含当前期间 ID 的警告
outcome: LOGGED
---
branch: 日期顺序正常或 løpenummer=1
flow:
  - step: 1
    action: 不记录异常明细
outcome: NO_CHANGE
---
branch: 缺少前一序号期间
flow:
  - step: 1
    action: 查找失败并终止整个扫描
outcome: EXCEPTION
```

### 6. 状态与数据影响汇总

仅数据库读取、对返回 List 的内存 `removeIf` 和日志；不修改受管协议字段、不 save。

### 7. 跨服务与异步关系

无。

### 8. 失败与部分成功

中途缺前序号或空日期异常会停止扫描；此前日志保留，但无业务状态部分成功。

### 9. 组装 Behavior 时需要人工决定的事项

- 结果仅在日志中，是否视为可人工复核的管理能力。
- 同一 løpenummer 多条时 `findFirst` 的选择依集合迭代顺序。

### 10. 证据范围与置信度

已追踪查询、过滤、嵌套循环与无写入事实；置信度高。

### 11. 对象状态事实

```yaml
objectStateFacts: []
observations:
  - objectType: Avtale
    instanceRole: scannedMidlertidigLønnstilskuddAvtale
    identity: { input: none, binding: tiltakstype=MIDLERTIDIG_LONNSTILSKUDD 且已签订、含补贴期 }
    reason: 只读取并在内存 List 上过滤，不修改受管协议字段
  - objectType: TilskuddPeriode
    instanceRole: scannedTilskuddsperiode
    identity: { input: scannedMidlertidigLønnstilskuddAvtale.id, binding: TilskuddPeriode.avtale.id }
    reason: 只比较相邻 løpenummer 的 startDato 并记录日志，不写回字段
transaction: { boundary: NONE, committedBeforeHttpSuccess: false, rollbackOnLocalFailure: false }
asyncBoundary: SYNCHRONOUS_READ_ONLY
evidence:
  - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AdminController.java, lines: 173-190, fact: 只有 Repository 查询、内存 removeIf、字段比较和日志，无 save }
```
