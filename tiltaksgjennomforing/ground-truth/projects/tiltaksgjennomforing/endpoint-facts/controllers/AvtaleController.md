# AvtaleController Endpoint Source Fact Cards

## GET /avtaler/{avtaleId}

### 1. 基本信息

- Endpoint ID：\`avtale-controller-hent\`
- Handler：\`AvtaleController.hent\`
- 源码入口：\`src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java:58-62\`
- 类型：\`MIXED\`
- 分析状态：\`NEEDS_REVIEW\`

### 2. 实际作用

按协议 UUID 返回当前登录参与方有权查看的协议详情。参与方为参与人或导师时会在响应对象中隐藏敏感字段；已软删除、找不到或无权访问的协议不会返回。

### 3. 输入与前置检查

- 路径参数 \`avtaleId\` 必须可解析为 UUID；Cookie \`innlogget-part\` 必须可解析为 \`Avtalerolle\`。
- 类级 \`@Protected\` 要求已认证；令牌 issuer 必须与 Cookie 角色匹配。
- 雇主身份先从 Altinn 获取组织和六类措施权限；指导员/决定人先从 Axsys 获取单位，决定人还必须具有配置的 AD 组。
- Repository 找不到协议时抛 \`RessursFinnesIkkeException\`。软删除协议或角色级访问检查失败时抛 \`TilgangskontrollException\`。
- 指导员/决定人访问以同步 ABAC 结果为准；ABAC 异常降级为拒绝。雇主还受措施、企业以及结束/中断/注销后 12 周可见期限制。
- 导师必须是协议导师且已同意保密声明；参与人必须匹配协议参与人。

### 4. 公共执行链

\`AvtaleController.hent\` → \`InnloggingService.hentAvtalepart\` → 角色专属身份/权限构建 → \`Avtalepart.hentAvtale\` → \`AvtaleRepository.findById\` → \`sjekkTilgang\` → 角色专属响应脱敏 → 返回 \`Avtale\`。

### 5. 分支与流程

\`\`\`yaml
branch: 有权读取普通协议
when:
  - 协议存在且未软删除
  - 角色专属访问检查通过
flow:
  - step: 1
    action: 根据认证令牌与 Cookie 角色建立参与方身份和权限上下文
    externalEffects:
      - 雇主角色调用 Altinn 权限代理；指导员或决定人角色调用 Axsys
  - step: 2
    action: 按 UUID 读取协议并执行角色专属访问检查
    reads:
      - Avtale 当前持久化状态
    externalEffects:
      - 指导员或决定人同步查询 ABAC
    asyncEffects:
      - 指导员或决定人向单线程 Executor 提交 Poao 授权结果对比任务，不等待结果
  - step: 3
    action: 返回协议；参与人查看导师协议时清空 mentorFnr 和 mentorTimelonn，导师查看时清空 deltakerFnr
outcome: SUCCESS
---
branch: 导师尚未同意保密声明
when:
  - 角色为 MENTOR
  - 身份与协议导师匹配
  - 保密声明尚未同意
flow:
  - step: 1
    action: 读取并通过基础导师访问检查
  - step: 2
    action: 拒绝返回协议
    onFailure:
      outcome: FAILURE
      exception: FeilkodeException(IKKE_TILGANG_TIL_AVTALE)
outcome: FAILURE
---
branch: 协议不存在或访问被拒绝
flow:
  - step: 1
    action: 在找不到协议、协议已软删除、角色不匹配或授权失败时终止
    onFailure:
      outcome: FAILURE
      exception: RessursFinnesIkkeException 或 TilgangskontrollException
outcome: FAILURE
\`\`\`

### 6. 状态与数据影响汇总

无显式数据库写入。参与人/导师脱敏会修改本次加载的实体对象及其当前内容对象，但 Handler 无事务和 \`save\`，源码不能证明这些赋值会持久化。内部用户授权会产生一个后台 Poao 对比任务。

### 7. 跨服务与异步关系

- 雇主：通过令牌策略取得下游 token，再调用 Altinn 权限代理查询组织和各措施权限；结果决定可访问企业/措施范围。
- 指导员/决定人：Axsys \`GET {configured-uri}/{navIdent}?inkluderAlleEnheter=false\` 可命中 \`@Cacheable\`；单位用于建立身份上下文。
- 指导员/决定人：ABAC 以 navIdent、参与人 FNR 同步判定；STS token 用于调用，异常按无权处理。随后在手工单线程 Executor 中调用 Poao，仅比较并记录差异，不改变本次授权结果。

### 8. 失败与部分成功

身份解析、外部权限查询或本地读取任一步失败都会阻止返回，且没有数据库写入。Poao 对比任务在 HTTP 主流程之外运行，其失败会被捕获并仅记录日志，调用方不可见；请求成功不代表该任务成功。

### 9. 组装 Behavior 时需要人工决定的事项

- 是否把不同角色的脱敏结果拆为人工行为边界。
- 是否将后台 Poao 双轨授权比对视为业务外审计效果。
- Open-Entity-Manager-in-View 等运行配置是否可能使无事务脱敏赋值发生意外持久化，当前源码不能确认。

### 10. 证据范围与置信度

已追踪 Controller、\`InnloggingService\`、各 \`Avtalepart\` 实现、Repository、ABAC/Axsys/Altinn/Poao 调用至最终返回。缓存命中与新鲜度、Altinn 客户端 fallback、手工 Executor 生命周期以及无事务实体管理语义无法静态确定，因此为 \`NEEDS_REVIEW\`。

### 11. 对象状态事实

```yaml
objectStateFacts: []
observations:
  - { objectType: Avtale, instanceRole: targetAvtale, identity: { input: path.avtaleId, binding: Avtale.id }, reason: 只读取并执行角色访问检查；响应脱敏无事务/save，不能证明持久化 }
  - { objectType: AvtaleInnhold, instanceRole: currentAvtaleInnhold, reason: 只随协议读取；脱敏仅影响本次对象图 }
transaction: { boundary: NONE, committedBeforeHttpSuccess: false, rollbackOnLocalFailure: false }
asyncBoundary: SYNCHRONOUS_READ_WITH_OPTIONAL_POAO_COMPARISON
evidence:
  - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java, lines: 58-62, fact: 按 path ID 通过 Avtalepart 读取并直接返回，无 save }
```

## GET /avtaler/{avtaleId}/vis-salesforce-dialog

### 1. 基本信息

- Endpoint ID：\`avtale-controller-vissalesforcedialog\`
- Handler：\`AvtaleController.visSalesforceDialog\`
- 源码入口：\`src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java:64-75\`
- 类型：\`MIXED\`
- 分析状态：\`NEEDS_REVIEW\`

### 2. 实际作用

在完成与协议详情相同的访问控制后，判断前端是否应为该协议显示 Salesforce 对话框。只有跟进单位在配置名单中、措施为临时工资补贴且派生状态为“实施中”或“已结束”时返回 \`true\`。

### 3. 输入与前置检查

- 路径 UUID、\`innlogget-part\` Cookie、认证与角色分派要求同 \`GET /avtaler/{avtaleId}\`。
- 协议必须存在、未软删除且当前角色有权读取；导师还必须已同意保密声明。
- 判断读取配置前缀 \`tiltaksgjennomforing.salesforcekontorer.enheter\`、协议跟进单位、措施类型及由协议状态字段计算的状态。

### 4. 公共执行链

\`visSalesforceDialog\` → \`InnloggingService.hentAvtalepart\` → \`Avtalepart.hentAvtale\` → Repository/角色授权 → \`SalesforceKontorerConfig.getEnheter\` → \`Avtale.statusSomEnum\` → Boolean 返回。

### 5. 分支与流程

\`\`\`yaml
branch: 显示 Salesforce 对话框
when:
  - 有权读取协议
  - enhetOppfolging 在 Salesforce 配置单位列表中
  - tiltakstype 为 MIDLERTIDIG_LONNSTILSKUDD
  - 派生状态为 GJENNOMFØRES 或 AVSLUTTET
flow:
  - step: 1
    action: 建立角色权限并读取协议
    externalEffects:
      - 角色为雇主时查询 Altinn；为内部用户时查询 Axsys 和 ABAC
    asyncEffects:
      - 内部用户授权提交未等待的 Poao 对比任务
  - step: 2
    action: 对照运行配置、措施类型和派生状态
  - step: 3
    action: 返回 true
outcome: SUCCESS
---
branch: 不显示 Salesforce 对话框
when:
  - 协议可读
  - 三项显示条件至少一项不满足
flow:
  - step: 1
    action: 完成相同读取与权限检查
  - step: 2
    action: 返回 false
outcome: SUCCESS
---
branch: 协议不可读
flow:
  - step: 1
    action: 在身份、查找或访问检查阶段终止
    onFailure:
      outcome: FAILURE
      exception: 身份/外部调用异常、RessursFinnesIkkeException、TilgangskontrollException 或导师保密声明错误
outcome: FAILURE
\`\`\`

### 6. 状态与数据影响汇总

无显式持久化写入。角色专属脱敏与普通详情读取相同，只能证明本次内存对象变化；内部用户授权可产生后台 Poao 对比任务。

### 7. 跨服务与异步关系

角色解析和授权涉及的 Altinn、Axsys、ABAC 与 Poao 关系同详情读取。Salesforce 本身未被调用；这里只读取本地加载的单位配置。

### 8. 失败与部分成功

权限链失败时不返回 Boolean。Poao 后台任务失败不影响已经得到的 ABAC 判定和 HTTP 结果；无事务可回滚的业务写入。

### 9. 组装 Behavior 时需要人工决定的事项

- 配置名单变更是否属于独立运行时行为版本。
- 对话框显示仅是 UI 决策，是否纳入后续人工业务边界。

### 10. 证据范围与置信度

已追踪到显示条件、状态计算入口及完整访问链。配置实际值、缓存状态、Altinn fallback 和后台任务完成语义不在静态源码中，因此为 \`NEEDS_REVIEW\`。

## GET /avtaler/avtaleNr/{avtaleNr}

### 1. 基本信息

- Endpoint ID：\`avtale-controller-hentfraavtalenr\`
- Handler：\`AvtaleController.hentFraAvtaleNr\`
- 源码入口：\`src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java:77-81\`
- 类型：\`MIXED\`
- 分析状态：\`NEEDS_REVIEW\`

### 2. 实际作用

按人类可读的协议编号查找并返回当前参与方有权查看的协议。与 UUID 详情查询不同，此公共基类方法未调用参与人/导师重写的 \`hentAvtale\`，因此源码未在此路径执行那两类响应脱敏。

### 3. 输入与前置检查

- \`avtaleNr\` 必须可解析为整数；必须提供可解析的 \`innlogget-part\` Cookie 和匹配 issuer 的认证令牌。
- Repository 必须存在该编号；协议不得软删除，角色专属权限必须通过。
- 雇主、指导员、决定人的远端权限前置条件与详情查询相同；导师路径仅验证导师 FNR 匹配，未额外检查保密声明。

### 4. 公共执行链

\`hentFraAvtaleNr\` → \`InnloggingService.hentAvtalepart\` → \`Avtalepart.hentAvtaleFraAvtaleNr\` → \`AvtaleRepository.findByAvtaleNr\` → \`Avtalepart.sjekkTilgang\` → 原协议对象返回。

### 5. 分支与流程

\`\`\`yaml
branch: 编号对应协议存在且可访问
flow:
  - step: 1
    action: 解析角色并建立权限上下文
    externalEffects:
      - 依角色调用 Altinn 或 Axsys
  - step: 2
    action: 按 avtaleNr 查询协议并执行角色访问检查
    reads:
      - Avtale 当前持久化状态
    externalEffects:
      - 内部用户同步查询 ABAC
    asyncEffects:
      - 内部用户提交未等待的 Poao 对比任务
  - step: 3
    action: 返回协议对象，不执行 UUID 详情路径中的参与人/导师脱敏覆盖
outcome: SUCCESS
---
branch: 编号不存在或无权访问
flow:
  - step: 1
    action: 查询或授权失败并终止
    onFailure:
      outcome: FAILURE
      exception: RessursFinnesIkkeException、TilgangskontrollException 或外部权限异常
outcome: FAILURE
\`\`\`

### 6. 状态与数据影响汇总

无本地业务写入；内部用户权限检查会提交后台对比任务。返回内容差异来自调用基类方法而非持久化变化。

### 7. 跨服务与异步关系

角色解析可能调用 Altinn 或 Axsys；内部用户访问同步依赖 ABAC，并异步调用 Poao 做结果对比。所有请求关键身份字段来自认证令牌，候选人 FNR 来自查得协议。

### 8. 失败与部分成功

外部身份/授权或 Repository 失败均阻止返回。Poao 任务不受 HTTP 生命周期等待，失败只记录日志，构成请求完成后的独立技术效果。

### 9. 组装 Behavior 时需要人工决定的事项

- 此路径未执行参与人隐藏导师信息、导师隐藏参与人信息及导师保密声明检查，是否为预期接口差异需人工确认。
- 外部授权缓存/fallback 的运行语义。

### 10. 证据范围与置信度

已追踪到具体 Repository 和基类访问方法。因动态角色对应多种外部实现、缓存与手工线程完成语义不确定，标记 \`NEEDS_REVIEW\`。

### 11. 对象状态事实

```yaml
objectStateFacts: []
observations:
  - { objectType: Avtale, instanceRole: targetAvtale, identity: { input: path.avtaleNr, binding: Avtale.avtaleNr }, reason: 按协议号读取、授权并返回，不持久化变化 }
  - { objectType: AvtaleInnhold, instanceRole: currentAvtaleInnhold, reason: 只随协议读取 }
transaction: { boundary: NONE, committedBeforeHttpSuccess: false, rollbackOnLocalFailure: false }
asyncBoundary: SYNCHRONOUS_READ_WITH_OPTIONAL_POAO_COMPARISON
evidence:
  - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java, lines: 77-80, fact: 按 avtaleNr 委托读取并直接返回，无 save }
```

## GET /avtaler/{avtaleId}/versjoner

### 1. 基本信息

- Endpoint ID：\`avtale-controller-hentversjoner\`
- Handler：\`AvtaleController.hentVersjoner\`
- 源码入口：\`src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java:83-96\`
- 类型：\`MIXED\`
- 分析状态：\`NEEDS_REVIEW\`

### 2. 实际作用

在验证当前参与方对协议的读取权限后，返回该协议关联的全部历史 \`AvtaleInnhold\`。源码没有在该结果上做排序或角色专属字段脱敏。

### 3. 输入与前置检查

- 需要 UUID 路径参数、\`innlogget-part\` Cookie 和匹配的认证 issuer。
- 当前协议必须存在、未软删除并通过角色访问检查。
- 导师只经基础导师 FNR 检查；该路径不执行导师保密声明 guard。内部角色权限由 ABAC 决定。

### 4. 公共执行链

\`hentVersjoner\` → \`InnloggingService.hentAvtalepart\` → \`Avtalepart.hentAvtaleVersjoner\` → \`AvtaleRepository.findById\` → \`sjekkTilgang\` → \`AvtaleInnholdRepository.findAllByAvtale\` → List 返回。

### 5. 分支与流程

\`\`\`yaml
branch: 返回协议历史版本
when:
  - 协议存在且当前角色有权访问
flow:
  - step: 1
    action: 解析角色与远端权限上下文
    externalEffects:
      - 依角色调用 Altinn 或 Axsys
  - step: 2
    action: 读取当前协议并检查访问权
    externalEffects:
      - 内部用户同步查询 ABAC
    asyncEffects:
      - 内部用户提交未等待的 Poao 对比任务
  - step: 3
    action: 查询并原样返回该协议的全部 AvtaleInnhold
    reads:
      - 与协议关联的历史内容集合
outcome: SUCCESS
---
branch: 无历史版本
when:
  - 协议存在且可访问
  - AvtaleInnholdRepository 返回空集合
flow:
  - step: 1
    action: 返回空列表
outcome: SUCCESS
---
branch: 协议不存在或访问失败
flow:
  - step: 1
    action: 在历史内容查询前终止
    onFailure:
      outcome: FAILURE
      exception: RessursFinnesIkkeException、TilgangskontrollException 或外部权限异常
outcome: FAILURE
\`\`\`

### 6. 状态与数据影响汇总

只读取协议和历史内容，无显式持久化写入。内部用户授权可创建 Poao 后台对比任务。

### 7. 跨服务与异步关系

Altinn/Axsys/ABAC/Poao 关系同详情读取；历史内容查询本身是本地 Repository 调用。源码未指定 \`findAllByAvtale\` 的顺序。

### 8. 失败与部分成功

授权完成后历史查询若失败，请求整体失败；无本地写入可保留。Poao 对比任务可能在 HTTP 失败或成功后继续，其结果均不返回调用方。

### 9. 组装 Behavior 时需要人工决定的事项

- 历史版本未排序、未脱敏以及导师无需保密声明是否为预期契约。
- 后台授权对比是否作为独立技术行为记录。

### 10. 证据范围与置信度

已追踪到两个 Repository 和角色访问链。动态外部权限、缓存和后台任务生命周期不确定，标记 \`NEEDS_REVIEW\`。

### 11. 对象状态事实

```yaml
objectStateFacts: []
observations:
  - { objectType: Avtale, instanceRole: targetAvtale, identity: { input: path.avtaleId, binding: Avtale.id }, reason: 读取目标协议用于访问检查 }
  - { objectType: AvtaleInnhold, instanceRole: historicalAvtaleInnholdSet, identity: { input: path.avtaleId, binding: AvtaleInnhold.avtale.id }, reason: 返回历史版本，不修改当前或历史版本 }
transaction: { boundary: NONE, committedBeforeHttpSuccess: false, rollbackOnLocalFailure: false }
asyncBoundary: SYNCHRONOUS_READ_WITH_OPTIONAL_POAO_COMPARISON
evidence:
  - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java, lines: 83-95, fact: 读取协议版本列表，没有写入 }
```

## GET /avtaler

### 1. 基本信息

- Endpoint ID：\`avtale-controller-hentalleavtalerinnloggetbrukerhartilgangtil\`
- Handler：\`AvtaleController.hentAlleAvtalerInnloggetBrukerHarTilgangTil\`
- 源码入口：\`src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java:98-119\`
- 类型：\`MIXED\`
- 分析状态：\`NEEDS_REVIEW\`

### 2. 实际作用

按当前角色、查询条件、排序与分页返回可见协议的精简列表。结果排除误登记和访问失败项；部分角色会先按较宽条件分页再做内存权限过滤，因此返回页元素数可能小于 \`size\`，而分页统计仍来自过滤前的 Repository 页面。

### 3. 输入与前置检查

- Spring 将查询参数绑定到 \`AvtalePredicate\`：指导员、企业、参与人、措施、派生状态、未分配标志、补贴期状态、NAV 单位、协议编号。
- Cookie \`innlogget-part\` 必填；\`sorteringskolonne\` 默认 \`sistEndret\`，\`page=0\`，\`size=10\`；page/size 取绝对值。
- 已认证且角色/issuer 匹配。雇主的企业/措施访问来自 Altinn；内部角色从 Axsys 建立单位上下文。
- 指导员查询条件决定具体 Repository 方法；有 status 时先取最多 \`Integer.MAX_VALUE\` 条，再以内存派生状态过滤和分页。

### 4. 公共执行链

\`hentAlle...\` → \`InnloggingService.hentAvtalepart\` → \`PageRequest\`/排序白名单 → 角色专属 \`hentAlleAvtalerMedMuligTilgang\` → 排除 \`feilregistrert\` → \`harTilgang\` → \`AvtaleMinimalListevisning.fromAvtale\` → 返回列表与底层 Page 元数据。

### 5. 分支与流程

\`\`\`yaml
branch: 参与人或导师列表
flow:
  - step: 1
    action: 从 TokenX 身份建立参与方
  - step: 2
    action: 按参与人 FNR 或导师 FNR 分页查询
    reads:
      - 当前身份关联的协议页
  - step: 3
    action: 对导师协议做角色专属内存脱敏，再排除误登记、软删除和无权记录
  - step: 4
    action: 映射精简视图并返回底层页统计
outcome: SUCCESS
---
branch: 雇主列表
flow:
  - step: 1
    action: 查询 Altinn 组织及六类措施权限
    externalEffects:
      - Altinn 权限代理调用
  - step: 2
    action: 根据企业和措施筛选可查询范围；无任何权限时使用空页
  - step: 3
    action: 排除误登记、软删除、超出 12 周可见期或权限不匹配的记录
  - step: 4
    action: 返回精简列表和底层页统计
outcome: SUCCESS
---
branch: 指导员或决定人列表
flow:
  - step: 1
    action: 从 Axsys 取得单位并建立内部用户身份
    externalEffects:
      - Axsys GET 或缓存读取
  - step: 2
    action: 按角色和查询条件选择 Repository 查询；指导员带 status 时以内存过滤并重新分页
  - step: 3
    action: 对当前页每条协议同步执行 ABAC 访问判断
    externalEffects:
      - 每条候选协议可能调用 ABAC
    asyncEffects:
      - 每次 ABAC 判断均提交一个不等待的 Poao 对比任务
  - step: 4
    action: 排除误登记和无权项，映射精简视图并返回
outcome: SUCCESS
\`\`\`

### 6. 状态与数据影响汇总

无显式数据库写入。导师/参与人列表的脱敏赋值只可证明发生在本次对象图中。内部用户分页过滤可能创建多个后台 Poao 任务。

### 7. 跨服务与异步关系

- Altinn 结果直接限定雇主可查询企业与措施。
- Axsys 结果用于内部身份单位集合，可由 Ehcache 返回。
- ABAC 对候选协议逐项同步判权并可命中自管缓存；失败返回 false。
- Poao 查询由单线程 Executor 逐项排队，只比较 ABAC 结果；Future 未保留、未等待，HTTP 不观察失败。

### 8. 失败与部分成功

身份链或 Repository 失败时整体失败。逐项 ABAC 异常会被转换为该项无权而非请求异常；已经排队的 Poao 任务不会因后续失败回滚。无本地事务或持久化写入。

### 9. 组装 Behavior 时需要人工决定的事项

- 是否接受“分页统计来自权限过滤前页面”以及页内数量缩水。
- 指导员带状态筛选时全量加载的性能/上限是否属于行为边界。
- 脱敏实体是否可能因运行时实体管理设置产生隐藏写入。

### 10. 证据范围与置信度

已追踪角色专属查询分派、状态内存分页、过滤、映射、缓存和外部判权。外部客户端 fallback、缓存新鲜度及后台任务完成语义不确定，标记 \`NEEDS_REVIEW\`。

### 11. 对象状态事实

```yaml
objectStateFacts: []
observations:
  - { objectType: Avtale, instanceRole: accessibleAvtalePage, identity: { input: query filters、角色范围与分页, binding: Avtale.id 集合 }, reason: 只查询、授权、过滤和分页；响应脱敏不持久化 }
  - { objectType: AvtaleInnhold, instanceRole: currentAvtaleInnholdSet, reason: 只参与过滤和响应 }
transaction: { boundary: NONE, committedBeforeHttpSuccess: false, rollbackOnLocalFailure: false }
asyncBoundary: SYNCHRONOUS_READ_WITH_OPTIONAL_POAO_COMPARISONS
evidence:
  - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java, lines: 98-117, fact: 委托角色查询后返回，没有 save }
```

## GET /avtaler/sok

### 1. 基本信息

- Endpoint ID：\`avtale-controller-hentalleavtalerinnloggetbrukerhartilgangtilmedget\`
- Handler：\`AvtaleController.hentAlleAvtalerInnloggetBrukerHarTilgangTilMedGet\`
- 源码入口：\`src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java:121-166\`
- 类型：\`MIXED\`
- 分析状态：\`NEEDS_REVIEW\`

### 2. 实际作用

按已保存的搜索 ID 重放协议列表查询。搜索存在时先累计使用次数并更新时间，再按保存的筛选条件执行当前用户可见性查询；ID 不存在时返回固定空结果且不创建搜索。

### 3. 输入与前置检查

- 必填查询参数 \`sokId\` 和 Cookie \`innlogget-part\`；排序默认 \`sistEndret\`，page/size 默认 0/10 并取绝对值。
- 认证、角色解析以及列表访问规则同 \`GET /avtaler\`。
- 保存的 JSON 无法反序列化时 \`FilterSok.getAvtalePredicate\` 静默使用空 \`AvtalePredicate\`。

### 4. 公共执行链

\`...MedGet\` → 身份构建 → \`FilterSokRepository.findFilterSokBySokId\` → 若存在则更新计数/时间并 \`save\` → 反序列化 predicate → 公共角色列表链 → 附加筛选参数、搜索 ID、排序字段；若不存在直接返回固定空 Map。

### 5. 分支与流程

\`\`\`yaml
branch: 保存搜索存在
flow:
  - step: 1
    action: 解析角色并按 sokId 读取 FilterSok
    externalEffects:
      - 依角色可能调用 Altinn 或 Axsys
  - step: 2
    action: 累加使用次数并记录当前时间后保存
    stateChanges:
      - "FilterSok.antallGangerSokt：旧计数 -> 旧计数 + 1"
      - "FilterSok.sistSoktTidspunkt：旧值未知 -> 当前时间"
  - step: 3
    action: 反序列化保存的筛选条件并执行角色专属协议查询和权限过滤
    reads:
      - FilterSok.queryParametre
      - 匹配协议页
    externalEffects:
      - 内部用户逐项同步查询 ABAC
    asyncEffects:
      - 内部用户逐项提交未等待的 Poao 对比任务
  - step: 4
    action: 返回协议页、筛选条件、sokId 和请求的排序字段
outcome: SUCCESS
---
branch: 保存搜索不存在
flow:
  - step: 1
    action: 完成角色解析后按 sokId 未找到记录
  - step: 2
    action: 返回空协议列表、零分页、空搜索 ID、空 predicate 和固定 sorteringskolonne=sistEndret
outcome: SUCCESS
\`\`\`

### 6. 状态与数据影响汇总

存在分支持久化更新一条 \`FilterSok\` 的计数与最后使用时间；协议只读。内部用户过滤可能排队多个 Poao 任务。不存在分支无本地写入。

### 7. 跨服务与异步关系

身份与列表查询的 Altinn/Axsys/ABAC/Poao 关系同 \`GET /avtaler\`。FilterSok 操作是本地 JPA；没有消息发布。

### 8. 失败与部分成功

Controller 未声明统一事务；\`FilterSokRepository.save\` 自身可提交后，后续协议查询、ABAC 或响应组装仍可能失败，此时搜索计数更新可保留。Poao 任务也不随请求失败回滚。反序列化错误降级为空筛选而非报错。

### 9. 组装 Behavior 时需要人工决定的事项

- “读取搜索”同时更新使用统计是否应视为独立业务效果。
- 搜索 JSON 损坏时回退为无条件 predicate 的风险边界。
- save 后查询失败所形成的部分成功是否需单独呈现。

### 10. 证据范围与置信度

已追踪 FilterSok 序列化/反序列化、Repository save、完整列表链和返回结构。跨调用事务未覆盖整个 Handler，缓存及后台任务语义不确定，标记 \`NEEDS_REVIEW\`。

### 11. 对象状态事实

```yaml
objectStateFacts:
  - objectType: FilterSok
    instances:
      - instanceRole: existingSavedSearch
        identity: { input: query.sokId, binding: FilterSok.sokId }
        stateTransitions: []
        dataMutations:
          - { field: FilterSok.antallGangerSokt, change: 加 1, reasonNotState: 使用计数不是独立状态 }
          - { field: FilterSok.sistSoktTidspunkt, change: 更新为当前时间, reasonNotState: 使用时间不是独立状态 }
        transaction: { boundary: REPOSITORY_LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: false }
        evidence:
          - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java, lines: 121-151, fact: 找到 sokId 后先更新计数和时间并 save，再查询协议 }
observations:
  - { objectType: Avtale, instanceRole: accessibleAvtalePage, reason: 只按保存条件查询；后续查询失败不会回滚已提交的使用统计 }
failureSemantics: { outcome: PARTIAL_FAILURE, localStateResult: FILTER_USAGE_MAY_REMAIN_COMMITTED }
```

## POST /avtaler/sok

### 1. 基本信息

- Endpoint ID：\`avtale-controller-hentalleavtalerinnloggetbrukerhartilgangtilmedpost\`
- Handler：\`AvtaleController.hentAlleAvtalerInnloggetBrukerHarTilgangTilMedPost\`
- 源码入口：\`src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java:168-208\`
- 类型：\`MIXED\`
- 分析状态：\`NEEDS_REVIEW\`

### 2. 实际作用

立即执行请求给定的协议筛选，并以筛选字段的 SHA-256 作为可复用搜索 ID。相同 ID 已存在时增加使用计数和时间；不存在时创建新的保存搜索。哈希碰撞只记录错误，仍复用已有 ID。

### 3. 输入与前置检查

- JSON 请求体绑定 \`AvtalePredicate\`；必填角色 Cookie；排序/page/size 默认同列表接口并取绝对值。
- 身份、角色与可见性检查同 \`GET /avtaler\`。
- 哈希按八个字段的字符串值以分号拼接后计算 SHA-256；没有用户 ID 纳入 key，也没有源码级唯一冲突补偿。

### 4. 公共执行链

\`...MedPost\` → 身份构建 → 角色专属列表查询/权限过滤 → 计算 predicate hash → \`FilterSokRepository.find...\` → 更新已有记录或新建并保存 → 把 \`sokId\` 附加到查询结果。

### 5. 分支与流程

\`\`\`yaml
branch: 哈希对应搜索已存在且内容相同
flow:
  - step: 1
    action: 执行当前角色可见的协议查询
    externalEffects:
      - 依角色调用 Altinn/Axsys，内部用户逐项同步查询 ABAC
    asyncEffects:
      - 内部用户逐项提交未等待的 Poao 对比任务
  - step: 2
    action: 读取相同 hash 的 FilterSok，累加次数并更新时间后保存
    stateChanges:
      - "FilterSok.antallGangerSokt：旧计数 -> 旧计数 + 1"
      - "FilterSok.sistSoktTidspunkt：旧值未知 -> 当前时间"
  - step: 3
    action: 返回查询结果、请求 predicate、排序字段和已有 sokId
outcome: SUCCESS
---
branch: 哈希对应搜索不存在
flow:
  - step: 1
    action: 完成同一协议查询
  - step: 2
    action: 以 predicate JSON、当前时间、计数 1 和 SHA-256 ID 创建并保存 FilterSok
    stateChanges:
      - "FilterSok：不存在 -> 已创建"
  - step: 3
    action: 返回查询结果和新 sokId
outcome: SUCCESS
---
branch: 哈希碰撞
when:
  - 相同 sokId 的保存 JSON 与请求 predicate 不相等或无法解析
flow:
  - step: 1
    action: 仍增加已有记录计数和时间并保存
    stateChanges:
      - "已有 FilterSok.antallGangerSokt：旧计数 -> 旧计数 + 1"
      - "已有 FilterSok.sistSoktTidspunkt：旧值未知 -> 当前时间"
  - step: 2
    action: 记录碰撞错误，但把已有 sokId 返回给当前不同查询
outcome: SUCCESS
\`\`\`

### 6. 状态与数据影响汇总

每次成功到达保存阶段都会创建或更新一条 \`FilterSok\`；协议数据不修改。内部用户查询可创建多个后台 Poao 对比任务。

### 7. 跨服务与异步关系

Altinn/Axsys/ABAC/Poao 调用和字段来源同普通列表。保存搜索为本地 JPA；哈希碰撞不触发外部补偿或新 ID。

### 8. 失败与部分成功

协议查询发生在保存搜索之前，查询失败则不写 FilterSok，但已经发出的外部调用或 Poao 任务不能回滚。Controller 无整体事务；FilterSok 保存成功后响应组装失败时写入可保留。Repository 并发唯一键冲突如何呈现未在此捕获。

### 9. 组装 Behavior 时需要人工决定的事项

- 搜索 ID 跨用户复用以及碰撞时仍复用旧 ID 是否为预期。
- 非事务性“先查询、后保存”与后台权限任务如何划定部分成功。

### 10. 证据范围与置信度

已追踪查询、哈希、碰撞检测、两种持久化分支和权限调用。并发冲突、缓存、Altinn fallback 和后台任务完成语义无法由源码唯一确定，标记 \`NEEDS_REVIEW\`。

### 11. 对象状态事实

```yaml
objectStateFacts:
  - objectType: FilterSok
    instances:
      - instanceRole: existingSavedSearch
        identity: { input: body.generateHash(), binding: FilterSok.sokId }
        stateTransitions: []
        dataMutations:
          - { field: FilterSok.antallGangerSokt, change: 加 1, reasonNotState: 使用计数不是独立状态 }
          - { field: FilterSok.sistSoktTidspunkt, change: 更新为当前时间, reasonNotState: 使用时间不是独立状态 }
        evidence:
          - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java, lines: 192-200, fact: 已存在分支更新统计并保存 }
      - instanceRole: newSavedSearch
        identity: { input: body.generateHash(), binding: 新 FilterSok.sokId }
        stateTransitions:
          - stateDimension: persistenceLifecycle
            sourceMapping: { fields: [FilterSok.sokId], interpretation: 持久化记录存在性 }
            trigger: { branch: 同哈希保存搜索不存在, step: 3 }
            from: { kind: EXACT, state: NON_EXISTENT }
            to: { kind: EXACT, state: EXISTING }
            guards: [findFilterSokBySokId 返回空]
            outcome: SUCCESS
            transaction: { boundary: REPOSITORY_LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }
            asyncBoundary: SYNCHRONOUS_LOCAL
            evidence:
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java, lines: 201-205, fact: 新建 FilterSok、save 并返回 sokId }
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/FilterSok.java, lines: 26-33, fact: 构造器以查询哈希为身份并初始化统计 }
observations:
  - { objectType: Avtale, instanceRole: accessibleAvtalePage, reason: 协议只读 }
```

## GET /avtaler/beslutter-liste

### 1. 基本信息

- Endpoint ID：\`avtale-controller-finngodkjenteavtalermedtilskuddsperiodestatusognavenheterliste\`
- Handler：\`AvtaleController.finnGodkjenteAvtalerMedTilskuddsperiodestatusOgNavEnheterListe\`
- 源码入口：\`src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java:210-239\`
- 类型：\`MIXED\`
- 分析状态：\`NEEDS_REVIEW\`

### 2. 实际作用

为决定人列出其单位范围内待处理或按条件筛选的已批准协议/补贴期概览，再对当前页逐条执行候选人写权限过滤。返回的分页统计仍来自过滤前页面，可能大于实际返回列表。

### 3. 输入与前置检查

- 查询条件沿用 \`AvtalePredicate\` 中的补贴期状态、措施、企业、协议号和 NAV 单位等字段。
- 排序列默认 \`startDato\`，page=0，size=20，方向 ASC；此 Handler 不取绝对值，非法负值或非法排序枚举可直接失败。
- 必须是 AAD 决定人、具有配置的决定人 AD 组，并能从 Axsys 得到至少一个单位；空单位抛 \`NavEnhetIkkeFunnetException\`。
- 未给补贴期状态时默认 \`UBEHANDLET\`；未给措施时限定为暑期工作、长期和临时工资补贴；查询截止日是当前日期加三个月。

### 4. 公共执行链

\`finn...Liste\` → \`InnloggingService.hentBeslutter\` → Axsys/AD 组 → \`Beslutter.finn...\` → 生成排序与条件 → \`AvtaleRepository.finnGodkjenteAvtalerMedTilskuddsperiodestatusOgNavEnheter\` → 对当前页每项 \`harTilgangTilFnr\` → ABAC/Poao → 返回过滤列表及原 Page 元数据。

### 5. 分支与流程

\`\`\`yaml
branch: 使用默认决定人筛选
when:
  - 请求未指定 tilskuddPeriodeStatus
  - 请求未指定 tiltakstype
flow:
  - step: 1
    action: 验证决定人 AD 组并从 Axsys 取得单位
    externalEffects:
      - Axsys GET 或缓存读取
  - step: 2
    action: 以 UBEHANDLET、三种工资补贴/暑期措施、三个月截止日和决定人单位查询概览页
    reads:
      - 匹配的协议与补贴期投影
  - step: 3
    action: 对当前页每个参与人 FNR 同步执行 ABAC
    externalEffects:
      - 每项可能调用 ABAC
    asyncEffects:
      - 每项提交一个未等待的 Poao 授权对比任务
  - step: 4
    action: 返回通过 ABAC 的项目和过滤前 Page 元数据
outcome: SUCCESS
---
branch: 使用显式筛选
when:
  - 请求给出状态、措施、企业、协议号或 NAV 单位中的任一条件
flow:
  - step: 1
    action: 用请求值覆盖相应默认；指定 NAV 单位时用单元素集合替代决定人全部单位
  - step: 2
    action: 执行相同 Repository 查询和逐项 ABAC/Poao 过滤
  - step: 3
    action: 返回过滤列表与原始分页统计
outcome: SUCCESS
---
branch: 决定人无单位或身份无效
flow:
  - step: 1
    action: 在 Repository 查询前拒绝
    onFailure:
      outcome: FAILURE
      exception: MANGLER_AD_GRUPPE_BESLUTTER、NavEnhetIkkeFunnetException、Axsys/认证异常
outcome: FAILURE
\`\`\`

### 6. 状态与数据影响汇总

无数据库业务写入。每条候选记录的授权检查可向单线程 Executor 添加 Poao 对比任务；过滤只改变响应列表。

### 7. 跨服务与异步关系

- Axsys 返回决定人的单位集合并可命中 Ehcache。
- ABAC 同步决定每条结果是否保留；请求字段为决定人 navIdent 与投影参与人 FNR。
- Poao 使用 Azure OID 与参与人 FNR异步复核，只记录与 ABAC 的差异；Future 未等待且无重试/补偿证据。

### 8. 失败与部分成功

Repository 查询或前置身份失败使请求整体失败。单项 ABAC 异常按拒绝处理，可能返回缺项但仍成功；已提交的 Poao 任务独立继续。无本地事务写入可回滚。

### 9. 组装 Behavior 时需要人工决定的事项

- 指定 \`navEnhet\` 时源码未再次验证该单位属于决定人单位集合，只在逐项候选人 ABAC 处过滤，是否为预期需确认。
- 分页统计与实际过滤后项目数不一致是否应单独建模。
- 缓存/双轨授权差异的运维含义。

### 10. 证据范围与置信度

已追踪默认条件、排序、Repository 查询、逐项过滤、ABAC 与 Poao 实现。Axsys/ABAC/Poao 缓存新鲜度和后台 Executor 生命周期无法静态确定，标记 \`NEEDS_REVIEW\`。

### 11. 对象状态事实

```yaml
objectStateFacts: []
observations:
  - { objectType: Avtale, instanceRole: decisionCandidatePage, identity: { input: query filters 与单位范围, binding: Avtale.id 集合 }, reason: 只查询并按参与人权限过滤 }
  - { objectType: TilskuddPeriode, instanceRole: currentDecisionPeriodSet, reason: 只作为待决定 DTO 状态，不修改 }
transaction: { boundary: NONE, committedBeforeHttpSuccess: false, rollbackOnLocalFailure: false }
asyncBoundary: SYNCHRONOUS_READ_WITH_POAO_COMPARISONS
evidence:
  - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java, lines: 210-238, fact: 查询 Page 后逐项授权过滤并返回，无 save }
```

## GET /avtaler/{avtaleId}/pdf

### 1. 基本信息

- Endpoint ID：\`avtale-controller-hentavtalepdf\`
- Handler：\`AvtaleController.hentAvtalePdf\`
- 源码入口：\`src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java:241-256\`
- 类型：\`MIXED\`
- 分析状态：\`NEEDS_REVIEW\`

### 2. 实际作用

为有权查看且已经由指导员批准的协议生成 PDF，并以内联文件响应返回。生成内容按请求 Cookie 中的角色映射，费率会换算为百分数，且 PDF 中强制清除“代为批准”标志及理由。

### 3. 输入与前置检查

- 需要协议 UUID、\`innlogget-part\` Cookie 和匹配 issuer 的认证令牌。
- 复用详情读取的存在性、软删除、角色权限、导师保密声明及内部 ABAC 检查。
- 协议必须 \`erGodkjentAvVeileder()\`，否则抛 \`FeilkodeException(KAN_IKKE_LASTE_NED_PDF)\`。

### 4. 公共执行链

\`hentAvtalePdf\` → 身份/访问链 → \`AvtaleRepository.findById\` → 指导员批准 guard → \`AvtaleTilJournalfoeringMapper\` → 调整费率/清除代批字段 → Dokgen HTTP POST → 设置 PDF Content-Type、inline 文件名和长度 → 返回字节。

### 5. 分支与流程

\`\`\`yaml
branch: 生成并返回 PDF
when:
  - 协议存在且当前角色可读
  - 协议已由指导员批准
flow:
  - step: 1
    action: 完成角色权限解析并读取协议
    externalEffects:
      - 依角色调用 Altinn/Axsys/ABAC
    asyncEffects:
      - 内部用户授权提交未等待的 Poao 对比任务
  - step: 2
    action: 将当前协议内容映射为文档请求，按角色处理内容，费率乘 100，并清除代批字段
  - step: 3
    action: 向配置的 Dokgen URI 发送 HTTP POST
    externalEffects:
      - Dokgen 接收协议文档数据并返回 PDF bytes
  - step: 4
    action: 以内联 application/pdf 响应返回
outcome: SUCCESS
---
branch: 协议未由指导员批准
flow:
  - step: 1
    action: 在 Dokgen 调用前拒绝
    onFailure:
      outcome: FAILURE
      exception: FeilkodeException(KAN_IKKE_LASTE_NED_PDF)
outcome: FAILURE
---
branch: Dokgen 失败
flow:
  - step: 1
    action: 记录失败指标并传播 RestClientException
    onFailure:
      outcome: FAILURE
      retainedEffects:
        - 身份/授权远端读取以及可能已排队的 Poao 对比任务
outcome: FAILURE
\`\`\`

### 6. 状态与数据影响汇总

无业务数据库写入。成功/失败会递增内存指标；内部用户权限检查可创建后台任务，Dokgen 接收一次远端请求。

### 7. 跨服务与异步关系

除角色权限链外，\`DokgenService\` 使用新建 \`RestTemplate\` POST 到配置 URI，请求由当前 \`AvtaleInnhold\` 和角色映射而来，返回值完整作为 PDF 响应。源码没有重试、幂等键或补偿。Poao 授权对比不等待。

### 8. 失败与部分成功

Dokgen 调用前失败不会生成 PDF；Dokgen 收到请求后网络异常时，远端是否已完成生成未知。无本地事务可回滚远端调用；Poao 任务失败对 HTTP 不可见。

### 9. 组装 Behavior 时需要人工决定的事项

- Dokgen 的幂等性、超时和“远端已处理但本地收到异常”语义。
- 角色映射后的具体字段可见性是否作为独立人工边界。

### 10. 证据范围与置信度

已追踪到权限、Mapper、Dokgen transport 和响应头。远端一致性、权限缓存与后台任务完成语义无法从本仓库确认，因此为 \`NEEDS_REVIEW\`。

### 11. 对象状态事实

```yaml
objectStateFacts: []
observations:
  - { objectType: Avtale, instanceRole: targetAvtale, identity: { input: path.avtaleId, binding: Avtale.id }, reason: 读取、校验已批准并送 Dokgen，不修改协议 }
  - { objectType: AvtaleInnhold, instanceRole: currentAvtaleInnhold, reason: 只作为 PDF 数据源 }
transaction: { boundary: NONE, committedBeforeHttpSuccess: false, rollbackOnLocalFailure: false }
asyncBoundary: SYNCHRONOUS_EXTERNAL_CALL
externalEffects:
  - { effect: Dokgen 生成 PDF, retainedOnLaterFailure: true, httpGuarantee: 成功响应只说明同步生成调用成功 }
evidence:
  - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java, lines: 241-255, fact: 读取协议、检查批准、调用 Dokgen 并返回字节，无 save }
```

## PUT /avtaler/{avtaleId}

### 1. 基本信息

- Endpoint ID：\`avtale-controller-endreavtale\`
- Handler：\`AvtaleController.endreAvtale\`
- 源码入口：\`src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java:258-273\`
- 类型：\`MIXED\`
- 分析状态：\`NEEDS_REVIEW\`

### 2. 实际作用

在乐观时间戳、角色编辑权和协议状态校验通过后，用请求内容整体更新协议当前内容；对配置为具有补贴期的措施重新生成尚未处理/Arena 已处理的补贴期。保存后产生修改事件、审计/提醒记录，并在 Kafka 开启时于提交后发送协议事件。

### 3. 输入与前置检查

- UUID、必填 \`If-Unmodified-Since\`、\`EndreAvtale\` JSON 和角色 Cookie。
- 协议必须存在、未注销/中断、当前无参与人/雇主/指导员批准，且请求时间不早于 \`Avtale.sistEndret\`。
- 当前参与方必须有访问权且 \`kanEndreAvtale\`；只有雇主和指导员返回 true。雇主对未分配协议还拒绝过去的起止日期。
- 起止日期及措施专属策略执行各自校验；已签协议不能重建补贴期。

### 4. 公共执行链

\`endreAvtale\`（事务）→ 身份构建 → Repository 读取 → \`Avtalepart.endreAvtale\` → 访问/编辑/日期/并发 guard → 措施专属 \`AvtaleInnholdStrategy.endre\` → 可选 \`nyeTilskuddsperioder\` → 更新 \`sistEndret\`/注册 \`AvtaleEndret\` → \`AvtaleRepository.save\` → 同步事件监听器 → 提交后 Kafka → 返回新 Last-Modified。

### 5. 分支与流程

\`\`\`yaml
branch: 普通措施内容更新
when:
  - 当前措施不在 tilskuddsperiodeConfig.tiltakstyper
flow:
  - step: 1
    action: 完成角色权限、编辑资格、批准状态、日期和 If-Unmodified-Since 校验
    externalEffects:
      - 雇主可调用 Altinn；指导员可调用 Axsys、ABAC
    asyncEffects:
      - 指导员授权提交未等待的 Poao 对比任务
  - step: 2
    action: 由措施策略把适用的名称、电话、日期、岗位、跟进、安排及措施专属字段替换为请求值
    stateChanges:
      - "AvtaleInnhold 适用字段：旧值未知 -> 请求值"
      - "Avtale.sistEndret：旧时间 -> 当前时间"
  - step: 3
    action: 保存协议并发布 AvtaleEndret
    stateChanges:
      - "Avtale、Varsel、Sporingslogg、AvtaleMeldingEntitet：事务内新增或更新"
    asyncEffects:
      - 事务提交后向 avtale-hendelse 与 compact topic 发送消息；Future 不等待
  - step: 4
    action: 返回 200 和新 Last-Modified
outcome: SUCCESS
---
branch: 具有补贴期的措施更新
when:
  - 当前措施在 tilskuddsperiodeConfig.tiltakstyper
flow:
  - step: 1
    action: 完成相同校验并替换协议内容
  - step: 2
    action: 删除状态为 UBEHANDLET 或 BEHANDLET_I_ARENA 的旧补贴期；字段齐全时按新日期重新计算并加入补贴期
    stateChanges:
      - "旧未处理/Arena 已处理 TilskuddPeriode：已存在 -> 已删除"
      - "新 TilskuddPeriode：不存在 -> 已创建"
      - "Avtale.sistEndret：旧时间 -> 当前时间"
  - step: 3
    action: 保存并触发与普通分支相同的事件链
    asyncEffects:
      - 提交后 Kafka Future 不等待
outcome: SUCCESS
---
branch: 任一 guard 或监听器失败
flow:
  - step: 1
    action: 抛出对应访问、并发、状态、日期、校验或监听器异常
    onFailure:
      outcome: FAILURE
      retainedEffects:
        - 已完成的远端权限调用和 Poao 后台任务不能由本地事务回滚
outcome: FAILURE
\`\`\`

### 6. 状态与数据影响汇总

事务提交时持久化协议当前内容、\`sistEndret\` 和可能重建的补贴期；同步监听器保存全参与方 Varsel、Sporingslogg 及 ENDRET AvtaleMeldingEntitet。Kafka 回调成功后分别把消息实体的普通/compact 已发送标志设为 true。

### 7. 跨服务与异步关系

前置角色链可能调用 Altinn/Axsys/ABAC/Poao。协议保存注册的 Spring Domain Event 在事务内由同步监听器处理；Kafka 启用时 \`@TransactionalEventListener\` 在提交后向 \`AVTALE_HENDELSE\` 和 \`AVTALE_HENDELSE_COMPACT\` 发送，回调再保存发送标志。

### 8. 失败与部分成功

事务内策略、save 或同步监听器失败应使协议及其本地事件衍生记录回滚。远端权限调用不回滚。提交后的 Kafka 失败只记录日志，HTTP 通常已完成，消息实体保留未发送标志；Future 未等待，最终送达未知。

### 9. 组装 Behavior 时需要人工决定的事项

- \`tilskuddsperiodeConfig.tiltakstyper\` 的运行时实际集合。
- 各措施策略的字段集合是否需要按措施拆为人工边界。
- Kafka 失败后的重发是否由仓库外机制承担。

### 10. 证据范围与置信度

已追踪 Controller、角色、全部策略入口、补贴期重建、Repository 和直接事件监听器。运行配置、外部权限缓存及提交后 Kafka 完成语义不确定，标记 \`NEEDS_REVIEW\`。

### 11. 对象状态事实

```yaml
objectStateFacts:
  - objectType: Avtale
    instances:
      - instanceRole: targetAvtale
        identity: { input: path.avtaleId, binding: Avtale.id }
        stateTransitions: []
        dataMutations:
          - { field: Avtale.gjeldendeInnhold 的请求可编辑字段, change: 由 body 覆盖并按措施策略重算, reasonNotState: 普通内容字段和金额不是独立状态 }
          - { field: Avtale.sistEndret, change: 更新为当前时间, reasonNotState: 更新时间不是业务状态 }
        transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }
        evidence:
          - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java, lines: 258-271, fact: 事务内按 path ID 加载、调用角色编辑、save 后返回 }
          - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 183-200, fact: 校验前态、修改当前内容、按措施重建补贴期并更新时间 }
  - objectType: TilskuddPeriode
    instances:
      - instanceRole: previousEditableTilskuddsperiode
        identity: { input: path.avtaleId, binding: 目标协议中 UBEHANDLET/BEHANDLET_I_ARENA 旧期 }
        stateTransitions:
          - stateDimension: persistenceLifecycle
            sourceMapping: { fields: [Avtale.tilskuddPeriode membership], interpretation: orphanRemoval 集合成员关系 }
            trigger: { branch: 措施配置要求重建补贴期, step: 2 }
            from: { kind: EXACT, state: EXISTING }
            to: { kind: EXACT, state: DELETED }
            guards: [协议尚未签订, "status in [UBEHANDLET, BEHANDLET_I_ARENA]"]
            outcome: SUCCESS
            transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }
            asyncBoundary: SYNCHRONOUS_LOCAL
            evidence:
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 97-101, fact: 补贴期集合 orphanRemoval=true }
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 935-956, fact: 移除旧可编辑期并按新内容计算新期 }
      - instanceRole: newCalculatedTilskuddsperiode
        identity: { input: targetAvtale 当前日期与金额, binding: 新 UUID TilskuddPeriode.id }
        stateTransitions:
          - stateDimension: persistenceLifecycle
            sourceMapping: { fields: [TilskuddPeriode.id], interpretation: 记录存在性 }
            trigger: { branch: 重建所需日期和金额齐全, step: 3 }
            from: { kind: EXACT, state: NON_EXISTENT }
            to: { kind: EXACT, state: EXISTING }
            guards: [startDato、sluttDato、sumLonnstilskudd 非空]
            outcome: SUCCESS
            transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }
            asyncBoundary: SYNCHRONOUS_LOCAL
            evidence:
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 940-956, fact: 计算并加入默认 UBEHANDLET 或 Arena 分支 BEHANDLET_I_ARENA 新期 }
asyncContinuations:
  - possibleObjectEffects: [提交后 AvtaleMeldingEntitet 发送标志可能更新]
    httpGuarantee: 本地修改在 HTTP 成功前提交；Kafka Future 完成不受成功响应保证
```

## PUT /avtaler/{avtaleId}/dry-run

### 1. 基本信息

- Endpoint ID：\`avtale-controller-endreavtaledryrun\`
- Handler：\`AvtaleController.endreAvtaleDryRun\`
- 源码入口：\`src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java:275-286\`
- 类型：\`MIXED\`
- 分析状态：\`NEEDS_REVIEW\`

### 2. 实际作用

执行与真实通用修改相同的权限、并发、字段替换和补贴期重建逻辑，并返回修改后的协议对象，但 Controller 不声明事务也不调用 \`save\`。注册的 \`AvtaleEndret\` 因未保存聚合而不会由该 Handler 显式发布。

### 3. 输入与前置检查

输入和业务 guard 与真实 PUT 相同。区别是无 \`@Transactional\`、无 Repository save，且返回完整修改后对象。

### 4. 公共执行链

\`endreAvtaleDryRun\` → 身份/Repository → \`Avtalepart.endreAvtale\` → 同一策略与可选补贴期重建 → 返回内存中的 \`Avtale\`。

### 5. 分支与流程

\`\`\`yaml
branch: dry-run 校验和变更成功
flow:
  - step: 1
    action: 执行与真实更新相同的身份、访问、批准状态、时间戳、日期和策略校验
    externalEffects:
      - 依角色调用 Altinn/Axsys/ABAC
    asyncEffects:
      - 内部授权可能提交 Poao 对比任务
  - step: 2
    action: 在加载对象中替换适用字段、更新 sistEndret，并按配置删除/重建未处理补贴期
    stateChanges:
      - "内存 AvtaleInnhold 字段：旧值未知 -> 请求值"
      - "内存 Avtale.sistEndret：旧时间 -> 当前时间"
      - "内存补贴期集合：旧未处理/Arena 已处理项 -> 重新计算项（配置措施且字段齐全时）"
  - step: 3
    action: 返回修改后的对象，不显式保存或发布事件
outcome: SUCCESS
---
branch: 校验失败
flow:
  - step: 1
    action: 在返回前抛出与真实更新相同的 guard 异常
    onFailure:
      outcome: FAILURE
outcome: FAILURE
\`\`\`

### 6. 状态与数据影响汇总

可证明的业务变化仅是本次 Java 对象图的字段和集合变化；源码无显式持久化、事件监听器写入或 Kafka 发布。外部权限读取和 Poao 后台任务仍可能发生。

### 7. 跨服务与异步关系

角色权限链同真实更新。没有由聚合 save 触发的 Spring Event/Kafka；Poao 授权比对仍是不等待的后台任务。

### 8. 失败与部分成功

无本地事务。校验中较晚失败可能发生在内存对象部分赋值之后，但没有显式保存；远端权限调用及已提交 Poao 任务不可撤销。

### 9. 组装 Behavior 时需要人工决定的事项

- Open-Entity-Manager-in-View 或其他运行配置是否可能让无 save 的受管实体被 flush；仅靠源码无法排除。
- dry-run 更新 \`sistEndret\` 并注册未发布事件是否符合预期。

### 10. 证据范围与置信度

已追踪到与真实更新共用的全部领域入口并确认 Handler 无事务/save。运行时实体管理与权限后台线程语义不确定，标记 \`NEEDS_REVIEW\`。

### 11. 对象状态事实

```yaml
objectStateFacts: []
observations:
  - { objectType: Avtale, instanceRole: targetAvtalePreview, identity: { input: path.avtaleId, binding: Avtale.id }, reason: 在内存中执行与真实编辑相同的字段和补贴期计算，但 Handler 无事务/save，不能声明持久化 }
  - { objectType: AvtaleInnhold, instanceRole: currentAvtaleInnholdPreview, reason: 仅内存预览 }
  - { objectType: TilskuddPeriode, instanceRole: calculatedTilskuddsperiodePreview, reason: 仅对象图集合变化，不创建持久化记录 }
transaction: { boundary: NONE, committedBeforeHttpSuccess: false, rollbackOnLocalFailure: false }
asyncBoundary: SYNCHRONOUS_PREVIEW_WITH_OPTIONAL_POAO_COMPARISON
evidence:
  - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java, lines: 274-285, fact: 调用同一编辑逻辑后直接返回对象，无 @Transactional 或 save }
```

## POST /avtaler/{avtaleId}/opphev-godkjenninger

### 1. 基本信息

- Endpoint ID：\`avtale-controller-opphevgodkjenninger\`
- Handler：\`AvtaleController.opphevGodkjenninger\`
- 源码入口：\`src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java:288-298\`
- 类型：\`MIXED\`
- 分析状态：\`NEEDS_REVIEW\`

### 2. 实际作用

由雇主或指导员撤销协议上参与人、雇主和指导员的批准，清除代批信息并更新时间。保存时创建提醒/审计效果；根据撤销者与旧批准状态，可能发送 SMS 或创建雇主通知任务。

### 3. 输入与前置检查

- 需要 UUID、角色 Cookie 和匹配的认证令牌；没有并发 \`If-Unmodified-Since\`。
- 协议必须存在，至少有一个参与人/雇主/指导员批准，且尚未签订。
- 只有指导员始终具备撤销角色能力；雇主仅在指导员尚未批准时具备。参与人、导师、决定人拒绝。
- 重要：此链从 Repository 直接取协议后调用 \`opphevGodkjenninger\`，领域方法未调用 \`sjekkTilgang\`；源码没有验证当前雇主对该企业/措施或指导员对该参与人的协议级权限。

### 4. 公共执行链

\`opphevGodkjenninger\`（事务）→ 身份构建 → \`AvtaleRepository.findById\` → 角色能力/批准存在/未签订 guard → 清空批准 → 注册角色专属撤销事件 → save → Varsel/Sporingslogg/SMS/Notifikasjon监听器 → 提交。

### 5. 分支与流程

\`\`\`yaml
branch: 雇主撤销批准
when:
  - 角色为 ARBEIDSGIVER
  - 指导员尚未批准
  - 至少一方已批准且协议未签订
flow:
  - step: 1
    action: 从 Altinn 建立雇主身份，但不对目标协议执行 sjekkTilgang
    externalEffects:
      - 查询 Altinn 组织与措施权限
  - step: 2
    action: 清空三方批准、代批标志/理由、批准指导员并更新时间
    stateChanges:
      - "AvtaleInnhold.godkjentAvDeltaker：旧时间或空 -> 空"
      - "AvtaleInnhold.godkjentAvArbeidsgiver：旧时间或空 -> 空"
      - "AvtaleInnhold.godkjentAvVeileder：旧时间或空 -> 空"
      - "代批字段及 godkjentAvNavIdent：旧值未知 -> 空/false"
      - "Avtale.sistEndret：旧时间 -> 当前时间"
  - step: 3
    action: 保存并创建全参与方 Varsel 与 Sporingslogg
    asyncEffects:
      - Kafka 开启时，根据旧参与人批准状态发送参与人 SMS，并始终发送指导员 SMS；Future 不等待
outcome: SUCCESS
---
branch: 指导员撤销批准
when:
  - 角色为 VEILEDER
  - 至少一方已批准且协议未签订
flow:
  - step: 1
    action: 从 Axsys 建立指导员身份，但不对目标协议执行 ABAC/sjekkTilgang
  - step: 2
    action: 清空与雇主分支相同字段并保存
    stateChanges:
      - "三方批准和代批字段：旧值未知 -> 空/false"
      - "Avtale.sistEndret：旧时间 -> 当前时间"
  - step: 3
    action: 创建 Varsel/Sporingslogg；根据旧批准状态保存并异步发送参与人/雇主 SMS，同时创建雇主通知任务
    externalEffects:
      - NotifikasjonService 可在事务提交前调用外部通知服务
    asyncEffects:
      - SMS Kafka Future 不等待
outcome: SUCCESS
---
branch: 撤销不允许
flow:
  - step: 1
    action: 因角色、无现有批准或协议已签订而拒绝
    onFailure:
      outcome: FAILURE
      exception: KanIkkeOppheveException 或 KAN_IKKE_OPPHEVE_GODKJENNINGER_VED_INNGAATT_AVTALE
outcome: FAILURE
\`\`\`

### 6. 状态与数据影响汇总

事务内更新协议批准字段并保存 Varsel、Sporingslogg、可能的 Sms/ArbeidsgiverNotifikasjon。撤销事件没有被 \`AvtaleHendelseLytter\` 映射，因此此链不创建 AvtaleMeldingEntitet。SMS Kafka 和通知服务形成事务外不可回滚影响。

### 7. 跨服务与异步关系

雇主身份调用 Altinn；指导员身份调用 Axsys，但本操作未调用目标协议 ABAC。Kafka 开启时 \`SmsProducer\` 发往 \`TILTAK_SMS\` 且不等待。Notifikasjon 功能开启时指导员撤销会调用外部通知 GraphQL/服务，返回值用于更新通知实体的具体逻辑在服务中。

### 8. 失败与部分成功

本地 Repository/同步监听器失败应回滚协议和本地衍生记录；但事务内已成功的通知远端调用、已提交的 SMS Kafka send 和身份调用不能回滚。Kafka回调失败仅记日志。缺失协议级访问检查是源码事实，不推断其安全意图。

### 9. 组装 Behavior 时需要人工决定的事项

- 是否允许任一有效雇主/指导员按 UUID 撤销未签协议批准，需人工核对预期权限边界。
- 通知远端成功后本地事务失败的补偿/幂等性。
- SMS 失败后的重发机制。

### 10. 证据范围与置信度

已追踪角色能力、全部字段清空、事件监听器及 SMS/通知 transport。外部通知一致性、Kafka Future 和身份实现语义不确定，标记 \`NEEDS_REVIEW\`。

### 11. 对象状态事实

```yaml
objectStateFacts:
  - objectType: AvtaleInnhold
    instances:
      - instanceRole: currentAvtaleInnhold
        identity: { input: path.avtaleId, binding: Avtale.gjeldendeInnhold.id }
        stateTransitions:
          - stateDimension: participantApproval
            sourceMapping: { fields: [AvtaleInnhold.godkjentAvDeltaker], interpretation: null=UNAPPROVED，非 null=APPROVED }
            trigger: { branch: 雇主或指导员允许撤销且协议未签订, step: 2 }
            from: { kind: SET, states: [UNAPPROVED, APPROVED] }
            to: { kind: EXACT, state: UNAPPROVED }
            continuity: CONSTRAINT_BASED
            guards: [至少一方已批准, AvtaleInnhold.avtaleInngått == null]
            outcome: SUCCESS
            transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }
            asyncBoundary: SYNCHRONOUS_LOCAL_WITH_EXTERNAL_LISTENERS
            evidence: &revokeEvidence
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtalepart.java, lines: 143-158, fact: 只允许有撤销能力、至少一方已批准且未签订的协议继续 }
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 360-380, fact: 清空参与人、雇主、指导员批准和代批字段 }
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java, lines: 288-297, fact: 在本地事务内保存目标协议 }
          - stateDimension: employerApproval
            sourceMapping: { fields: [AvtaleInnhold.godkjentAvArbeidsgiver], interpretation: null=UNAPPROVED，非 null=APPROVED }
            trigger: { branch: 撤销全部批准, step: 2 }
            from: { kind: SET, states: [UNAPPROVED, APPROVED] }
            to: { kind: EXACT, state: UNAPPROVED }
            continuity: CONSTRAINT_BASED
            guards: [协议未签订]
            outcome: SUCCESS
            transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }
            asyncBoundary: SYNCHRONOUS_LOCAL_WITH_EXTERNAL_LISTENERS
            evidence: *revokeEvidence
          - stateDimension: advisorApproval
            sourceMapping: { fields: [AvtaleInnhold.godkjentAvVeileder], interpretation: null=UNAPPROVED，非 null=APPROVED }
            trigger: { branch: 撤销全部批准, step: 2 }
            from: { kind: SET, states: [UNAPPROVED, APPROVED] }
            to: { kind: EXACT, state: UNAPPROVED }
            continuity: CONSTRAINT_BASED
            guards: [协议未签订]
            outcome: SUCCESS
            transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }
            asyncBoundary: SYNCHRONOUS_LOCAL_WITH_EXTERNAL_LISTENERS
            evidence: *revokeEvidence
        dataMutations:
          - { field: 代批原因、代批人和 Avtale.sistEndret, change: 清空代批数据并更新时间, reasonNotState: 原因、操作人和更新时间为普通数据 }
externalEffects:
  - effect: 事件监听器可发送 SMS 或调用雇主通知服务
    retainedOnLaterFailure: true
    failureMode: 外部成功后本地事务失败可形成 PARTIAL_FAILURE
```

## POST /avtaler/{avtaleId}/godkjenn

### 1. 基本信息

- Endpoint ID：\`avtale-controller-godkjenn\`
- Handler：\`AvtaleController.godkjenn\`
- 源码入口：\`src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java:300-311\`
- 类型：\`MIXED\`
- 分析状态：\`NEEDS_REVIEW\`

### 2. 实际作用

让当前协议参与方记录自己的批准；导师角色在该通用入口记录的是保密声明签署。指导员作为最后批准者时，非需决定的措施会立即签订协议；保存后产生角色专属审计、提醒、通知、短信和提交后消息。

### 3. 输入与前置检查

- UUID、必填 \`If-Unmodified-Since\`、角色 Cookie、受保护认证。
- 协议必须存在、未软删除且角色专属访问通过；请求时间不得早于当前 \`sistEndret\`。
- 参与人/雇主批准要求协议未注销/中断、所有必填字段齐全、工资补贴计算齐全且已分配指导员；不可重复批准。
- 指导员还检查 PDL 严格保密、非暑期措施的 Arena 跟进状态、雇主和参与人已批准、导师措施已签保密声明、年龄限制及非未分配。
- 导师不可重复签署。决定人实现始终拒绝普通协议批准。

### 4. 公共执行链

\`godkjenn\`（事务）→ 身份 → Repository → \`Avtalepart.godkjennAvtale\` → 访问/并发 → 角色专属批准方法 → 字段更新/事件注册 → save → 同步事件监听器与可选外部通知/SMS → 提交后协议/DVH Kafka。

### 5. 分支与流程

\`\`\`yaml
branch: 参与人、雇主或导师批准
flow:
  - step: 1
    action: 完成角色身份、协议访问和 If-Unmodified-Since 校验
    externalEffects:
      - 雇主查询 Altinn 权限
  - step: 2
    action: 参与人或雇主写入各自批准时间；导师写入保密声明批准时间；统一更新 sistEndret
    stateChanges:
      - "对应批准时间：空 -> 当前时间"
      - "Avtale.sistEndret：旧时间 -> 当前时间"
  - step: 3
    action: 保存并创建角色对应 AvtaleMeldingEntitet、Varsel、Sporingslogg；参与人/雇主还保存并发送指导员 SMS
    externalEffects:
      - 雇主批准时可调用外部 NotifikasjonService 完成已有任务
    asyncEffects:
      - SMS 与提交后的两个协议事件 Kafka Future 均不等待
outcome: SUCCESS
---
branch: 指导员批准且措施仍需决定
when:
  - 措施为 SOMMERJOBB、VARIG_LONNSTILSKUDD 或 MIDLERTIDIG_LONNSTILSKUDD
flow:
  - step: 1
    action: 通过 Axsys/ABAC、PDL 保密等级、Arena 跟进状态及业务 guard
    externalEffects:
      - Axsys、ABAC、PDL；非暑期措施调用 Veilarb Arena
    asyncEffects:
      - ABAC 后提交 Poao 对比任务
  - step: 2
    action: 写入指导员批准时间、批准 NAV ident、生效时间和 sistEndret，不设置 avtaleInngått
    stateChanges:
      - "godkjentAvVeileder：空 -> 当前时间"
      - "godkjentAvNavIdent：空 -> 当前指导员"
      - "ikrafttredelsestidspunkt：旧值未知 -> 当前时间"
      - "Avtale.sistEndret：旧时间 -> 当前时间"
  - step: 3
    action: 保存并触发指导员批准的审计/提醒/通知及提交后协议事件
    asyncEffects:
      - 提交后 Kafka Future 不等待
outcome: SUCCESS
---
branch: 指导员批准并签订协议
when:
  - 措施不属于三种需决定措施
  - 所有指导员前置条件通过
flow:
  - step: 1
    action: 写入指导员批准字段并设置 avtaleInngått
    stateChanges:
      - "AvtaleInnhold.avtaleInngått：空 -> 当前时间"
      - "指导员批准、生效和 sistEndret 字段：旧值未知 -> 当前值"
    asyncEffects:
      - 注册 GodkjentAvVeileder 和 AvtaleInngått
  - step: 2
    action: 保存协议以及协议消息、DVH消息、提醒、审计、SMS/通知本地记录
    externalEffects:
      - 通知服务可同步完成任务并新建已签订消息
    asyncEffects:
      - 提交后发送协议事件、DVH 和参与人/雇主/导师适用 SMS；Future 不等待
outcome: SUCCESS
---
branch: 任一 guard 失败
flow:
  - step: 1
    action: 在保存前抛出具体访问、并发、完整性、重复批准、顺序、年龄或外部状态异常
    onFailure:
      outcome: FAILURE
      retainedEffects:
        - 已完成外部查询和已提交 Poao 任务
outcome: FAILURE
\`\`\`

### 6. 状态与数据影响汇总

提交后持久化角色批准字段及可能的签订时间，并同步创建 AvtaleMelding、Varsel、Sporingslogg、Sms/通知；签订分支还创建 DVH 消息。Kafka 成功回调更新对应消息发送状态。

### 7. 跨服务与异步关系

身份/授权可能涉及 Altinn、Axsys、ABAC/Poao；指导员批准还同步调用 PDL 和 Veilarb Arena。通知监听器可能在事务内远端调用。Kafka 开启时 SMS 立即发送 Future，协议/DVH消息在提交后发送 Future，均未等待。

### 8. 失败与部分成功

本地事务内失败回滚协议和同步本地监听器写入。外部查询、通知远端成功、已提交 SMS 或 Poao 任务不能回滚；提交后 Kafka 失败调用方不可观察。源码未证明通知或消息的幂等/补偿。

### 9. 组装 Behavior 时需要人工决定的事项

- 通用入口允许导师签保密声明，与专用导师入口的边界。
- PDL/Arena/通知/Kafka 的超时、幂等与补偿。
- 三种需决定措施何时最终签订由后续决定人流程完成，不应归入本 HTTP 已完成效果。

### 10. 证据范围与置信度

已追踪全部角色实现、领域 guard、字段更新及直接监听器。多外部系统、缓存、条件化监听器和不等待 Future 的运行语义不确定，标记 \`NEEDS_REVIEW\`。

### 11. 对象状态事实

```yaml
objectStateFacts:
  - objectType: AvtaleInnhold
    instances:
      - instanceRole: currentAvtaleInnhold
        identity: { input: path.avtaleId, binding: Avtale.gjeldendeInnhold.id }
        stateTransitions:
          - stateDimension: callerApproval
            sourceMapping:
              fields: [godkjentAvDeltaker, godkjentAvArbeidsgiver, godkjentAvVeileder, godkjentTaushetserklæringAvMentor]
              interpretation: 由 cookie.innlogget-part 选择唯一批准字段；null=UNAPPROVED，非 null=APPROVED
            trigger: { branch: 当前角色批准协议或导师保密声明, step: 2 }
            from: { kind: EXACT, state: UNAPPROVED }
            to: { kind: EXACT, state: APPROVED }
            guards: [角色专属访问通过, If-Unmodified-Since 未过期, 角色专属领域校验通过]
            outcome: SUCCESS
            transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }
            asyncBoundary: SYNCHRONOUS_LOCAL_WITH_EXTERNAL_LISTENERS
            evidence:
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java, lines: 300-310, fact: 按角色调用批准并在事务内保存 }
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 393-437, fact: 雇主或指导员分支校验前态并写批准时间 }
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 555-571, fact: 参与人或导师分支校验未批准后写对应时间 }
          - stateDimension: agreementLifecycle
            sourceMapping: { fields: [AvtaleInnhold.avtaleInngått], interpretation: null=UNSIGNED，非 null=SIGNED }
            trigger: { branch: 指导员最后批准且措施无需决定人, step: 3 }
            from: { kind: EXACT, state: UNSIGNED }
            to: { kind: EXACT, state: SIGNED }
            guards: [调用角色=VEILEDER, 参与人和雇主已批准, tiltakstype 不需要 beslutter]
            outcome: SUCCESS
            transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }
            asyncBoundary: SYNCHRONOUS_LOCAL_THEN_AFTER_COMMIT_KAFKA
            evidence:
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 405-442, fact: 指导员批准写入后，非决定措施设置 avtaleInngått }
        dataMutations:
          - { field: Avtale.sistEndret、批准人标识与生效时间, change: 写入当前操作数据, reasonNotState: 审计信息和更新时间不是独立状态 }
observations:
  - { objectType: Varsel, instanceRole: derivedApprovalVarsel, reason: 同步事件监听器创建提醒；其创建随本地事务回滚 }
asyncContinuations:
  - possibleObjectEffects: [AvtaleMeldingEntitet 发送标志或 DVH 消息发送标志在 Kafka callback 后更新]
    httpGuarantee: HTTP 成功证明本地批准已提交，不证明外部消息送达
```

## POST /avtaler/{avtaleId}/mentorGodkjennTaushetserklæring

### 1. 基本信息

- Endpoint ID：\`avtale-controller-mentorgodkjenntaushetserkl-ring\`
- Handler：\`AvtaleController.mentorGodkjennTaushetserklæring\`
- 源码入口：\`src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java:313-326\`
- 类型：\`MIXED\`
- 分析状态：\`NEEDS_REVIEW\`

### 2. 实际作用

由协议导师签署保密声明，记录签署时间并更新协议最后修改时间；随后写入协议事件、提醒和追踪记录，并可能在事务提交后发送协议 Kafka 消息。

### 3. 输入与前置检查

- UUID、必填 \`If-Unmodified-Since\` 和角色 Cookie。
- 身份必须解析为 \`MENTOR\`，否则在读取协议前抛 \`TiltaksgjennomforingException\`。
- 协议必须存在、未软删除，导师 FNR 必须匹配，时间戳不能过期，且尚未签署。该专用链调用基础 \`harTilgangTilAvtale\`，不会先要求“已经签署”。

### 4. 公共执行链

\`mentorGodkjennTaushetserklæring\`（事务）→ TokenX Mentor → 角色 guard → Repository → \`Avtalepart.godkjennAvtale\` → 访问/并发 → \`Avtale.godkjennForMentor\` → save → EventListener 本地写入 → 提交后 Kafka。

### 5. 分支与流程

\`\`\`yaml
branch: 导师首次签署
flow:
  - step: 1
    action: 验证角色为导师、协议存在且 mentorFnr 与登录 FNR 相同
  - step: 2
    action: 验证 If-Unmodified-Since 且尚未签署
  - step: 3
    action: 写入保密声明签署时间并更新 sistEndret
    stateChanges:
      - "godkjentTaushetserklæringAvMentor：空 -> 当前时间"
      - "Avtale.sistEndret：旧时间 -> 当前时间"
    asyncEffects:
      - 注册 SignertAvMentor
  - step: 4
    action: 保存协议以及 SIGNERT_AV_MENTOR AvtaleMeldingEntitet、全参与方 Varsel和 Sporingslogg
    asyncEffects:
      - 提交后向两个协议事件 topic 发送，Future 不等待
outcome: SUCCESS
---
branch: 非导师、非本协议导师、时间戳过期或重复签署
flow:
  - step: 1
    action: 在保存前拒绝
    onFailure:
      outcome: FAILURE
      exception: TiltaksgjennomforingException、TilgangskontrollException、SamtidigeEndringerException 或导师已批准 FeilkodeException
outcome: FAILURE
\`\`\`

### 6. 状态与数据影响汇总

事务内更新两项协议时间字段，并新增 AvtaleMelding、Varsel、Sporingslogg。追踪监听器将 \`SignertAvMentor\` 保存为 \`GODKJENT_AV_DELTAKER\` 类型，这是源码中的实际映射。提交后 Kafka 回调可更新消息发送标志。

### 7. 跨服务与异步关系

导师 TokenX 身份构建不调用 Altinn/Axsys/ABAC。Kafka 仅在配置开启时由提交后监听器发送到普通/compact 协议事件 topic，Future 不等待；本事件未见 SMS 或雇主通知处理器。

### 8. 失败与部分成功

保存或同步监听器失败回滚本地事务。事务提交后 Kafka 失败只记录日志并保留未发送标志，HTTP 不等待也不报告；最终送达和重发机制未知。

### 9. 组装 Behavior 时需要人工决定的事项

- 专用入口与通用 \`/godkjenn\` 导师分支是否作为同一人工行为。
- Sporingslogg 把导师签署记录为参与人批准是否为有意兼容映射。

### 10. 证据范围与置信度

已追踪导师身份、领域字段、事件监听器和 Kafka producer。条件化 Kafka 实例及 Future 完成语义不确定，标记 \`NEEDS_REVIEW\`。

### 11. 对象状态事实

```yaml
objectStateFacts:
  - objectType: AvtaleInnhold
    instances:
      - instanceRole: currentAvtaleInnhold
        identity: { input: path.avtaleId, binding: Avtale.gjeldendeInnhold.id }
        stateTransitions:
          - stateDimension: mentorConfidentialityApproval
            sourceMapping: { fields: [AvtaleInnhold.godkjentTaushetserklæringAvMentor], interpretation: null=UNAPPROVED，非 null=APPROVED }
            trigger: { branch: 调用角色为 MENTOR 且尚未签署, step: 2 }
            from: { kind: EXACT, state: UNAPPROVED }
            to: { kind: EXACT, state: APPROVED }
            guards: [cookie 角色为 MENTOR, If-Unmodified-Since 未过期, 导师匹配目标协议]
            outcome: SUCCESS
            transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }
            asyncBoundary: SYNCHRONOUS_LOCAL_THEN_AFTER_COMMIT_KAFKA
            evidence:
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java, lines: 313-325, fact: 限定导师角色并在事务中调用批准、保存 }
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 565-571, fact: 已签署则拒绝，否则写保密声明批准时间 }
        dataMutations:
          - { field: Avtale.sistEndret, change: 更新为当前时间, reasonNotState: 更新时间不是业务状态 }
observations:
  - { objectType: Varsel, instanceRole: derivedMentorApprovalVarsel, reason: 同步监听器创建提醒并随本地事务回滚 }
asyncContinuations:
  - { possibleObjectEffects: [AvtaleMeldingEntitet 发送标志在 Kafka callback 后更新], httpGuarantee: HTTP 成功不证明 Kafka 送达 }
```

## GET /avtaler/min-side-arbeidsgiver

### 1. 基本信息

- Endpoint ID：\`avtale-controller-hentalleavtalerforminsidearbeidsgiver\`
- Handler：\`AvtaleController.hentAlleAvtalerForMinSideArbeidsgiver\`
- 源码入口：\`src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java:331-335\`
- 类型：\`MIXED\`
- 分析状态：\`NEEDS_REVIEW\`

### 2. 实际作用

为已认证雇主返回指定企业的全部当前可见协议。结果排除其无措施权限、软删除或超过终止/注销/结束后 12 周可见期的协议，并从返回对象中清空中断和注销原因。

### 3. 输入与前置检查

- 必填查询参数 \`bedriftNr\`；不使用角色 Cookie，固定调用 \`hentArbeidsgiver\`。
- 必须是 TokenX 雇主身份；先取得下游 token、Altinn组织和六类措施权限。
- Repository 会先查询该企业全部协议，随后逐条以雇主权限及 12 周规则过滤。源码未在查询前单独拒绝无该企业权限，结果将为空。

### 4. 公共执行链

\`hentAlleAvtalerForMinSideArbeidsgiver\` → \`InnloggingService.hentArbeidsgiver\` → token strategy/Altinn → \`AvtaleRepository.findAllByBedriftNr\` → \`Arbeidsgiver.harTilgang\` → 清空 \`avbruttGrunn\`/\`annullertGrunn\` → List 返回。

### 5. 分支与流程

\`\`\`yaml
branch: 返回可见协议
flow:
  - step: 1
    action: 获取雇主下游 token并查询 Altinn 组织及六类措施权限
    externalEffects:
      - 多次 Altinn 权限代理调用
  - step: 2
    action: 按请求 bedriftNr 查询全部协议
    reads:
      - 指定企业的协议集合
  - step: 3
    action: 排除软删除、权限不匹配和超过 12 周可见期的协议
  - step: 4
    action: 在返回对象中清空中断原因和注销原因
    stateChanges:
      - "内存 Avtale.avbruttGrunn：旧值未知 -> 空"
      - "内存 Avtale.annullertGrunn：旧值未知 -> 空"
  - step: 5
    action: 返回过滤后的列表；无匹配时返回空列表
outcome: SUCCESS
---
branch: Altinn 或身份失败
flow:
  - step: 1
    action: 在 Repository 查询前传播身份异常或转换为 AltinnFeilException
    onFailure:
      outcome: FAILURE
outcome: FAILURE
\`\`\`

### 6. 状态与数据影响汇总

无显式 Repository 写入；清空原因是普通对象赋值，Handler 无事务/save，不能声明持久化。外部权限代理产生只读调用。

### 7. 跨服务与异步关系

\`ArbeidsgiverTokenStrategyFactory\` 按运行 profile/issuer 选择 token 实现；Altinn 客户端先查全部组织，再按六类措施逐项查权限，并可能使用客户端 fallback。无消息或后台线程。

### 8. 失败与部分成功

任一 token/Altinn 调用失败会阻止本地查询并整体失败。多次 Altinn 调用中可能已有前缀成功，但无本地状态提交；无补偿需要。无事务实体脱敏是否可能被框架 flush 无法静态确认。

### 9. 组装 Behavior 时需要人工决定的事项

- 运行时 token strategy 和 Altinn proxy/fallback 选择。
- 无权限企业返回空列表而非明确拒绝是否属于预期。
- 无事务实体原因清空的持久化风险。

### 10. 证据范围与置信度

已追踪固定雇主身份、Altinn权限、Repository、12 周过滤和字段清空。运行时 Bean/客户端 fallback 与实体管理语义不唯一，标记 \`NEEDS_REVIEW\`。

### 11. 对象状态事实

```yaml
objectStateFacts: []
observations:
  - { objectType: Avtale, instanceRole: employerDashboardAvtaleSet, identity: { input: query.bedriftNr 与登录雇主, binding: Avtale.bedriftNr }, reason: 只查询、期限过滤和响应字段清空，不 save }
  - { objectType: AvtaleInnhold, instanceRole: currentAvtaleInnholdSet, reason: 只随协议读取并可能在响应对象中脱敏 }
transaction: { boundary: NONE, committedBeforeHttpSuccess: false, rollbackOnLocalFailure: false }
asyncBoundary: SYNCHRONOUS_EXTERNAL_AUTH_READ
evidence:
  - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java, lines: 330-335, fact: 取得雇主身份并直接返回可见协议，无 save }
```

## GET /avtaler/{avtaleId}/kontonummer-arbeidsgiver

### 1. 基本信息

- Endpoint ID：\`avtale-controller-hentbedriftkontonummer\`
- Handler：\`AvtaleController.hentBedriftKontonummer\`
- 源码入口：\`src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java:337-345\`
- 类型：\`CROSS_SERVICE\`
- 分析状态：\`NEEDS_REVIEW\`

### 2. 实际作用

在验证当前协议参与方有权读取目标协议后，以协议企业号查询并返回企业银行账户。运行配置也可选择固定返回测试账户的 fake 实现。

### 3. 输入与前置检查

- UUID、角色 Cookie 和受保护认证。
- 复用协议详情的存在、软删除、角色访问及导师保密声明检查。
- 真实实现以协议 \`bedriftNr\` 查询；HTTP 404 转为 \`KontoregisterFantIkkeBedriftFeilException\`，其他 URI/HTTP 错误转为 \`KontoregisterFeilException\`。

### 4. 公共执行链

\`hentBedriftKontonummer\` → 身份/协议读取/访问检查 → \`KontoregisterService.hentKontonummer(bedriftNr)\` → real HTTP GET 或 fake 固定值 → 返回字符串。

### 5. 分支与流程

\`\`\`yaml
branch: 真实 Kontoregister 返回账户
flow:
  - step: 1
    action: 完成角色权限并读取协议企业号
    externalEffects:
      - 依角色调用 Altinn/Axsys/ABAC
    asyncEffects:
      - 内部用户授权提交 Poao 对比任务
  - step: 2
    action: GET configured-uri/{bedriftNr}，携带 consumer/call id
    externalEffects:
      - Kontoregister 查询企业账户
  - step: 3
    action: 返回响应 body 的 kontonr
outcome: SUCCESS
---
branch: fake 实现
flow:
  - step: 1
    action: 权限通过后忽略企业号并返回固定字符串 10000008162
outcome: SUCCESS
---
branch: 账户不存在或远端失败
flow:
  - step: 1
    action: 将 404 映射为未找到企业错误，其他错误映射为 KontoregisterFeilException
    onFailure:
      outcome: FAILURE
outcome: FAILURE
\`\`\`

### 6. 状态与数据影响汇总

无本地业务写入。真实分支产生远端账户查询；内部权限可产生 Poao 后台任务。

### 7. 跨服务与异步关系

\`KontoregisterServiceImpl\` 和 \`KontoregisterServiceFake\` 都通过属性条件注册，Controller 注入接口；运行配置决定是否发生 Azure \`RestTemplate\` GET。没有账户结果缓存、消息或补偿证据。

### 8. 失败与部分成功

权限或 Kontoregister 失败使 HTTP 请求失败，无本地事务。远端可能已收到查询；Poao 任务可在失败后继续，调用方不可见。

### 9. 组装 Behavior 时需要人工决定的事项

- 当前环境注入 real 还是 fake，必须查看运行配置才能确定。
- 账户字符串的掩码/展示边界不在 Controller 中处理。

### 10. 证据范围与置信度

已追踪两种接口实现、真实 HTTP 路径拼接和异常映射。运行时 Bean 选择以及权限缓存/后台线程不唯一，按规则标记 \`NEEDS_REVIEW\`。

### 11. 对象状态事实

```yaml
objectStateFacts: []
observations:
  - { objectType: Avtale, instanceRole: targetAvtale, identity: { input: path.avtaleId, binding: Avtale.id }, reason: 只读取协议和 bedriftNr，不修改 }
  - { objectType: Bedrift, instanceRole: targetBedrift, identity: { input: targetAvtale.bedriftNr, binding: 外部账户查询组织号 }, reason: 只从账户服务读取账号 }
transaction: { boundary: NONE, committedBeforeHttpSuccess: false, rollbackOnLocalFailure: false }
asyncBoundary: SYNCHRONOUS_EXTERNAL_READ_WITH_OPTIONAL_POAO_COMPARISON
evidence:
  - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java, lines: 337-345, fact: 读取目标协议后同步查询账户并返回，无 save }
```

## POST /avtaler/opprett-som-arbeidsgiver

### 1. 基本信息

- Endpoint ID：\`avtale-controller-opprettavtalesomarbeidsgiver\`
- Handler：\`AvtaleController.opprettAvtaleSomArbeidsgiver\`
- 源码入口：\`src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java:347-356\`
- 类型：\`MIXED\`
- 分析状态：\`NEEDS_REVIEW\`

### 2. 实际作用

由已认证雇主为其在 Altinn 有相应措施权限的企业创建一份空白协议，填入参与人身份/姓名及可取得的地理和跟进单位信息。保存后生成创建事件的提醒、审计与协议消息，并返回新资源 URI。

### 3. 输入与前置检查

- JSON 仅含 \`deltakerFnr\`、\`bedriftNr\`、\`tiltakstype\`；固定要求 TokenX 雇主身份。
- Altinn 权限必须包含请求企业及措施。
- 参与人和企业号非空；参与人不得未满 16 岁，暑期工作参与人在当年 1 月 1 日不得超过 30 岁。
- 创建过程中 PDL 查询参与人，随后按地址查 Norg 地理单位，并在已有跟进单位时查 Norg 名称。

### 4. 公共执行链

\`opprettAvtaleSomArbeidsgiver\`（事务）→ 雇主 token strategy/Altinn → 措施权限 guard → \`Avtale.arbeidsgiverOppretterAvtale\` → PDL/Norg 补充信息 → Repository save → 创建事件同步监听器 → 提交后 Kafka → 201 Location。

### 5. 分支与流程

\`\`\`yaml
branch: 雇主成功创建
flow:
  - step: 1
    action: 获取雇主下游 token并查询 Altinn 组织和六类措施权限
    externalEffects:
      - Altinn 权限代理调用
  - step: 2
    action: 验证请求企业/措施权限与参与人年龄，创建协议聚合和空白当前内容
    stateChanges:
      - "Avtale：不存在 -> 已在内存创建"
      - "Avtale.id/opprettetTidspunkt/sistEndret：空 -> 新 UUID/当前时间"
      - "deltakerFnr/bedriftNr/tiltakstype：空 -> 请求值"
      - "opprettetAvArbeidsgiver：false -> true"
  - step: 3
    action: 从 PDL 写入参与人姓名，并从 Norg 写入可解析的地理/跟进单位名称
    externalEffects:
      - PDL POST；按响应地址可调用 Norg GET
    stateChanges:
      - "AvtaleInnhold 参与人姓名：空 -> PDL 值"
      - "地理/跟进单位字段：空 -> 外部查询值（可取得时）"
  - step: 4
    action: 保存协议，并保存创建事件的 AvtaleMeldingEntitet、全参与方 Varsel 和 Sporingslogg
    stateChanges:
      - "Avtale 及事件衍生记录：不存在 -> 已创建"
    asyncEffects:
      - 提交后向普通/compact 协议事件 topic 发送，Future 不等待
  - step: 5
    action: 返回 201 与 /avtaler/{id}
outcome: SUCCESS
---
branch: 权限、年龄或外部查询失败
flow:
  - step: 1
    action: 在协议 save 前终止
    onFailure:
      outcome: FAILURE
      retainedEffects:
        - 已完成的 Altinn、PDL 或 Norg 查询不可回滚
outcome: FAILURE
\`\`\`

### 6. 状态与数据影响汇总

事务内创建 Avtale、当前 AvtaleInnhold、AvtaleMelding、Varsel 和 Sporingslogg。提交后 Kafka 成功回调更新消息发送标志；外部系统仅被查询。

### 7. 跨服务与异步关系

身份链按运行环境选择雇主 token strategy，并多次调用 Altinn；参与人信息来自 PDL，单位来自 Norg。协议事件提交后发送两个 Kafka topic，不等待 Future。

### 8. 失败与部分成功

本地 save/监听器失败应回滚全部本地创建；外部查询已发生。Kafka 在提交后失败不回滚协议且调用方不可观察。无外部幂等或消息重试的确定证据。

### 9. 组装 Behavior 时需要人工决定的事项

- 运行时 token strategy、Altinn fallback 和 Kafka 是否启用。
- Norg 跟进单位为空或查询返回 null 时保留哪些空字段。

### 10. 证据范围与置信度

已追踪创建工厂、权限、PDL/Norg、Repository 与监听器。运行时 Bean、缓存/fallback 和不等待消息语义不确定，标记 \`NEEDS_REVIEW\`。

### 11. 对象状态事实

```yaml
objectStateFacts:
  - objectType: Avtale
    instances:
      - instanceRole: newAvtale
        identity: { input: body.deltakerFnr、body.bedriftNr、body.tiltakstype, binding: 构造时生成的 Avtale.id }
        stateTransitions:
          - &createAvtale
            stateDimension: persistenceLifecycle
            sourceMapping: { fields: [Avtale.id], interpretation: 数据库记录存在性 }
            trigger: { branch: 雇主权限和年龄校验通过, step: 2 }
            from: { kind: EXACT, state: NON_EXISTENT }
            to: { kind: EXACT, state: EXISTING }
            guards: [登录雇主对 bedriftNr 与 tiltakstype 有权限, 参与人年龄规则通过]
            outcome: SUCCESS
            transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }
            asyncBoundary: SYNCHRONOUS_LOCAL_THEN_AFTER_COMMIT_KAFKA
            evidence:
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java, lines: 347-354, fact: 事务内由雇主构造协议并 save 后返回 201 }
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 108-126, fact: 构造新 UUID 协议和空白当前内容 }
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 169-173, fact: 雇主工厂设置 opprettetAvArbeidsgiver 并注册创建事件 }
        dataMutations:
          - { field: Avtale.opprettetAvArbeidsgiver, change: 初始化为 true, reasonNotState: 创建来源标志不单独连接协议生命周期 }
  - objectType: AvtaleInnhold
    instances:
      - instanceRole: newAvtaleInnhold
        identity: { input: newAvtale.id, binding: Avtale.gjeldendeInnhold.id }
        stateTransitions:
          - stateDimension: persistenceLifecycle
            sourceMapping: { fields: [AvtaleInnhold.id], interpretation: 级联持久化记录存在性 }
            trigger: { branch: newAvtale 构造, step: 2 }
            from: { kind: EXACT, state: NON_EXISTENT }
            to: { kind: EXACT, state: EXISTING }
            guards: [newAvtale 构造成功]
            outcome: SUCCESS
            transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }
            asyncBoundary: SYNCHRONOUS_LOCAL
            evidence:
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 118-126, fact: 构造器创建 nyttTomtInnhold 并绑定到新协议 }
  - objectType: Varsel
    instances:
      - instanceRole: createdVarselSet
        identity: { input: newAvtale.id 与创建事件, binding: Varsel.avtaleId }
        stateTransitions:
          - stateDimension: persistenceLifecycle
            sourceMapping: { fields: [Varsel.id], interpretation: 记录存在性 }
            trigger: { branch: AvtaleOpprettetAvArbeidsgiver 同步监听, step: 3 }
            from: { kind: EXACT, state: NON_EXISTENT }
            to: { kind: EXACT, state: EXISTING }
            guards: [newAvtale save 发布领域事件]
            outcome: SUCCESS
            transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }
            asyncBoundary: SYNCHRONOUS_LOCAL
            evidence:
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/varsel/LagVarselFraAvtaleHendelser.java, lines: 22-25, fact: 雇主创建事件为所有参与方生成并 save Varsel }
observations:
  - { objectType: ArenaRyddeAvtale, instanceRole: absentArenaRyddeAvtale, reason: 此雇主创建路由不创建 Arena 清理标记 }
asyncContinuations:
  - { possibleObjectEffects: [AvtaleMeldingEntitet 发送标志在 Kafka callback 后更新], httpGuarantee: HTTP 201 证明本地创建提交，不证明 Kafka 送达 }
```

## GET /avtaler/deltaker-allerede-paa-tiltak

### 1. 基本信息

- Endpoint ID：\`avtale-controller-sjekkomdeltakeralleredeerregistrertpaatiltak\`
- Handler：\`AvtaleController.sjekkOmDeltakerAlleredeErRegistrertPaaTiltak\`
- 源码入口：\`src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java:361-381\`
- 类型：\`CROSS_SERVICE\`
- 分析状态：\`NEEDS_REVIEW\`

### 2. 实际作用

查询参与人在给定日期范围内是否已有重叠措施协议，并返回重叠协议的精简详情。查询带完整 \`avtaleId + startDato + sluttDato\` 时用于批准阶段排除自身；否则使用创建阶段查询，缺省起始日为今天。

### 3. 输入与前置检查

- 必填 \`deltakerFnr\`、\`tiltakstype\`；可选 ISO 日期字符串和 UUID 字符串。
- 固定要求 AAD 指导员身份并从 Axsys加载单位，但此方法未对请求参与人调用 ABAC/Poao 权限检查。
- 仅当 \`avtaleId\`、\`startDato\`、\`sluttDato\` 三者全部非空才走批准查询；部分提供时仍走创建查询。

### 4. 公共执行链

\`sjekk...\`（只读事务）→ \`InnloggingService.hentVeileder\` → Axsys → 参数解析 → 二选一 Repository 原生重叠查询 → \`AlleredeRegistrertAvtale.filtrer...\` → DTO 列表返回。

### 5. 分支与流程

\`\`\`yaml
branch: 批准阶段重叠查询
when:
  - avtaleId、startDato、sluttDato 均提供
flow:
  - step: 1
    action: 建立指导员身份并解析 UUID/日期
    externalEffects:
      - Axsys GET 或缓存读取
  - step: 2
    action: 查询同参与人在指定完整区间重叠且排除当前 avtaleId 的协议
    reads:
      - 重叠协议集合
  - step: 3
    action: Mentor/Inkluderingstilskudd只保留同类型；其他请求类型保留四类主措施，并映射精简 DTO
outcome: SUCCESS
---
branch: 创建阶段重叠查询
when:
  - 三个批准阶段参数至少一个缺失
flow:
  - step: 1
    action: 以请求 startDato 或今天作为起点查询参与人重叠协议
  - step: 2
    action: 执行相同措施组过滤并返回；无匹配时为空列表
outcome: SUCCESS
---
branch: 参数格式或查询失败
flow:
  - step: 1
    action: UUID/日期解析或 Repository 异常导致整体失败
    onFailure:
      outcome: FAILURE
outcome: FAILURE
\`\`\`

### 6. 状态与数据影响汇总

只读取数据库并创建响应 DTO；无持久化、事件、Kafka 或后台线程。

### 7. 跨服务与异步关系

只可证明指导员身份构建调用 Axsys（可缓存）。尽管携带参与人 FNR，本 Handler 未调用 ABAC/Poao、PDL 或 Arena。

### 8. 失败与部分成功

Axsys、参数解析或数据库失败使请求整体失败；无写入与部分成功。事务注解未声明 readOnly，但方法没有写操作。

### 9. 组装 Behavior 时需要人工决定的事项

- 未对目标参与人执行 ABAC 是否为预期权限边界。
- 部分提供批准参数时静默退回创建查询是否符合调用约定。
- Axsys 缓存新鲜度。

### 10. 证据范围与置信度

已追踪两条 Repository 分派、日期缺省、措施组过滤和返回 DTO。Axsys缓存与缺失参与人授权的意图需人工确认，标记 \`NEEDS_REVIEW\`。

## POST /avtaler

### 1. 基本信息

- Endpoint ID：\`avtale-controller-opprettavtalesomveileder\`
- Handler：\`AvtaleController.opprettAvtaleSomVeileder\`
- 源码入口：\`src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java:383-402\`
- 类型：\`MIXED\`
- 分析状态：\`NEEDS_REVIEW\`

### 2. 实际作用

由指导员为有写权限的参与人创建协议，并从 PDL、Arena、Norg 和 Ereg 补齐参与人、跟进/地理单位及企业名称。可选 \`ryddeavtale=true\` 时额外创建 Arena 清理标记。

### 3. 输入与前置检查

- \`OpprettAvtale\` 请求体；可选 Boolean \`ryddeavtale\`。
- 固定 AAD 指导员，Axsys 单位加载；对参与人执行 ABAC，失败拒绝并异步提交 Poao 对比。
- 年龄/非空 guard 同雇主创建；PDL 严格保密身份被拒绝。
- Arena 跟进状态不存在时可返回 null；存在时按措施验证资格并填充状态。Ereg 拒绝法律实体/组织层并把 REST 错误映射为不存在。

### 4. 公共执行链

\`opprettAvtaleSomVeileder\`（事务）→ 指导员身份/Axsys/ABAC → 创建聚合 → PDL → Arena → Norg → Ereg → Avtale save/事件监听器 → 可选 ArenaRyddeAvtale save → 提交后 Kafka → 201。

### 5. 分支与流程

\`\`\`yaml
branch: 创建普通指导员协议
when:
  - ryddeavtale 为空或 false
flow:
  - step: 1
    action: 以指导员对参与人执行 ABAC并创建聚合
    externalEffects:
      - Axsys、ABAC
    asyncEffects:
      - 提交 Poao 对比任务
    stateChanges:
      - "Avtale：不存在 -> 已在内存创建，veilederNavIdent 为当前指导员"
  - step: 2
    action: 依次从 PDL、Arena、Norg、Ereg补齐姓名、状态、单位和企业名称
    externalEffects:
      - PDL POST、Veilarb Arena GET、Norg GET、Ereg GET
    stateChanges:
      - "参与人姓名、跟进状态、单位、企业名称：空 -> 外部查询值（可取得时）"
  - step: 3
    action: 保存协议及创建事件衍生的 AvtaleMelding、Varsel、Sporingslogg、雇主通知任务
    externalEffects:
      - NotifikasjonService 创建雇主任务
    asyncEffects:
      - 提交后协议事件 Kafka Future 不等待
  - step: 4
    action: 返回 201 Location
outcome: SUCCESS
---
branch: 创建 Arena 清理协议
when:
  - ryddeavtale 为 true
flow:
  - step: 1
    action: 完成普通创建和协议 save
  - step: 2
    action: 新建并保存关联该协议的 ArenaRyddeAvtale
    stateChanges:
      - "ArenaRyddeAvtale：不存在 -> 已创建"
  - step: 3
    action: 同一事务提交并返回 201
outcome: SUCCESS
---
branch: 外部查询或本地保存失败
flow:
  - step: 1
    action: 整体失败并回滚本地事务
    onFailure:
      outcome: PARTIAL_FAILURE
      retainedEffects:
        - 已完成的外部查询、Poao任务或通知远端效果不能由数据库事务回滚
outcome: FAILURE
\`\`\`

### 6. 状态与数据影响汇总

创建协议及内容；可选创建 ArenaRyddeAvtale；同步监听器创建协议消息、Varsel、Sporingslogg 和通知记录。提交后 Kafka 回调可更新消息发送标志。

### 7. 跨服务与异步关系

调用 Axsys、ABAC/Poao、PDL、Veilarb Arena、Norg、Ereg、可选通知服务及提交后 Kafka。各查询关键字段来自当前指导员、请求参与人/企业和外部返回的地理/单位值。

### 8. 失败与部分成功

本地事务覆盖协议、清理标记及同步本地监听器写入。外部查询/通知成功不能回滚；Kafka 提交后失败不影响 201。任何外部服务幂等、重试和补偿均未被当前源码证明。

### 9. 组装 Behavior 时需要人工决定的事项

- Arena 返回 null 时继续创建且跟进字段可能为空的业务含义。
- 通知远端成功而本地事务失败、Kafka 失败后的恢复。
- \`ryddeavtale\` 是否属于管理性而非普通创建边界。

### 10. 证据范围与置信度

已追踪全部创建、富化、可选保存和监听器。多服务缓存/一致性及异步 Future 无法静态确定，标记 \`NEEDS_REVIEW\`。

### 11. 对象状态事实

```yaml
objectStateFacts:
  - objectType: Avtale
    instances:
      - instanceRole: newAvtale
        identity: { input: body.deltakerFnr、body.bedriftNr、body.tiltakstype, binding: 构造时生成的 Avtale.id }
        stateTransitions:
          - stateDimension: persistenceLifecycle
            sourceMapping: { fields: [Avtale.id], interpretation: 数据库记录存在性 }
            trigger: { branch: 指导员权限与创建校验通过, step: 2 }
            from: { kind: EXACT, state: NON_EXISTENT }
            to: { kind: EXACT, state: EXISTING }
            guards: [指导员对参与人有权限]
            outcome: SUCCESS
            transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }
            asyncBoundary: SYNCHRONOUS_LOCAL_THEN_AFTER_COMMIT_KAFKA
            evidence:
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java, lines: 383-401, fact: 事务内创建、富化、save 并返回 201 }
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 149-153, fact: 指导员工厂绑定 veilederNavIdent 并注册创建事件 }
  - objectType: AvtaleInnhold
    instances:
      - instanceRole: newAvtaleInnhold
        identity: { input: newAvtale.id, binding: Avtale.gjeldendeInnhold.id }
        stateTransitions:
          - stateDimension: persistenceLifecycle
            sourceMapping: { fields: [AvtaleInnhold.id], interpretation: 级联持久化存在性 }
            trigger: { branch: newAvtale 构造, step: 2 }
            from: { kind: EXACT, state: NON_EXISTENT }
            to: { kind: EXACT, state: EXISTING }
            guards: [newAvtale 构造成功]
            outcome: SUCCESS
            transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }
            asyncBoundary: SYNCHRONOUS_LOCAL
            evidence:
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 118-126, fact: 构造空白当前内容并绑定新协议 }
  - objectType: ArenaRyddeAvtale
    instances:
      - instanceRole: newArenaRyddeAvtale
        identity: { input: query.ryddeavtale=true 与 newAvtale.id, binding: ArenaRyddeAvtale.avtale.id }
        stateTransitions:
          - stateDimension: persistenceLifecycle
            sourceMapping: { fields: [ArenaRyddeAvtale.avtale], interpretation: 记录存在性 }
            trigger: { branch: ryddeavtale=true, step: 3 }
            from: { kind: EXACT, state: NON_EXISTENT }
            to: { kind: EXACT, state: EXISTING }
            guards: [query.ryddeavtale == true]
            outcome: SUCCESS
            transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }
            asyncBoundary: SYNCHRONOUS_LOCAL
            evidence:
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java, lines: 394-399, fact: 可选构造并保存绑定 newAvtale 的 ArenaRyddeAvtale }
  - objectType: Varsel
    instances:
      - instanceRole: createdVarselSet
        identity: { input: newAvtale.id 与指导员创建事件, binding: Varsel.avtaleId }
        stateTransitions:
          - stateDimension: persistenceLifecycle
            sourceMapping: { fields: [Varsel.id], interpretation: 记录存在性 }
            trigger: { branch: AvtaleOpprettetAvVeileder 同步监听, step: 4 }
            from: { kind: EXACT, state: NON_EXISTENT }
            to: { kind: EXACT, state: EXISTING }
            guards: [newAvtale save 发布领域事件]
            outcome: SUCCESS
            transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }
            asyncBoundary: SYNCHRONOUS_LOCAL
            evidence:
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/varsel/LagVarselFraAvtaleHendelser.java, lines: 16-20, fact: 指导员创建事件生成并 save 全参与方 Varsel }
externalEffects:
  - effect: 指导员创建事件可能同步调用外部雇主通知服务
    retainedOnLaterFailure: true
    failureMode: 外部成功后本地事务失败可形成 PARTIAL_FAILURE
asyncContinuations:
  - { possibleObjectEffects: [AvtaleMeldingEntitet 发送标志在 Kafka callback 后更新], httpGuarantee: HTTP 201 不证明 Kafka 送达 }
```

## POST /avtaler/opprett-mentor-avtale

### 1. 基本信息

- Endpoint ID：\`avtale-controller-opprettmentoravtale\`
- Handler：\`AvtaleController.opprettMentorAvtale\`
- 源码入口：\`src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java:404-425\`
- 类型：\`MIXED\`
- 分析状态：\`NEEDS_REVIEW\`

### 2. 实际作用

按请求体声明的 VEILEDER 或 ARBEIDSGIVER 身份创建带导师 FNR 的协议，并用相应角色权限和外部资料补齐单位、参与人及企业信息。参与人和导师不得为同一 FNR。

### 3. 输入与前置检查

- 请求含参与人 FNR、导师 FNR、企业号、措施类型和 \`avtalerolle\`；Controller 未使用角色 Cookie。
- 两个 FNR 相同立即拒绝。
- VEILEDER 分支执行 Axsys、ABAC、PDL保密、Arena/Norg；ARBEIDSGIVER 分支执行 token/Altinn、企业措施权限、PDL/Norg。
- 其他或 null 角色不会选择实现，最终抛普通 \`RuntimeException\`。
- 两个角色分支都在保存前调用 Ereg；源码没有显式要求请求 \`tiltakstype == MENTOR\`。

### 4. 公共执行链

\`opprettMentorAvtale\`（事务）→ FNR guard → 请求角色分派 → 角色创建/外部富化 → Ereg 企业名 → Repository save → 角色创建事件监听器 → 提交后 Kafka → 201。

### 5. 分支与流程

\`\`\`yaml
branch: 指导员创建导师协议
when:
  - avtalerolle 为 VEILEDER
flow:
  - step: 1
    action: 完成 Axsys/ABAC和年龄校验，创建含参与人、导师、企业、措施、指导员的聚合
    externalEffects:
      - Axsys、ABAC
    asyncEffects:
      - Poao 授权对比任务
  - step: 2
    action: 用 PDL、Arena、Norg和Ereg富化字段
    externalEffects:
      - PDL、Veilarb Arena、Norg、Ereg
  - step: 3
    action: 保存协议以及指导员创建事件的消息、提醒、追踪和通知记录
    stateChanges:
      - "Avtale：不存在 -> 已创建"
    asyncEffects:
      - 提交后协议事件 Kafka Future 不等待
outcome: SUCCESS
---
branch: 雇主创建导师协议
when:
  - avtalerolle 为 ARBEIDSGIVER
flow:
  - step: 1
    action: 查询 Altinn并验证企业/措施权限，创建含导师 FNR 且标记雇主创建的聚合
    externalEffects:
      - Altinn 权限代理
  - step: 2
    action: 用 PDL/Norg/Ereg富化并保存
    externalEffects:
      - PDL、Norg、Ereg
    stateChanges:
      - "Avtale：不存在 -> 已创建，opprettetAvArbeidsgiver=true"
  - step: 3
    action: 创建雇主创建事件的消息、提醒和追踪，提交后发送协议 Kafka
outcome: SUCCESS
---
branch: 身份或输入无效
when:
  - 参与人等于导师
  - 或 avtalerolle 不是 VEILEDER/ARBEIDSGIVER
flow:
  - step: 1
    action: 在保存前拒绝
    onFailure:
      outcome: FAILURE
      exception: DELTAGER_OG_MENTOR_KAN_IKKE_HA_SAMME_FØDSELSNUMMER 或 RuntimeException
outcome: FAILURE
\`\`\`

### 6. 状态与数据影响汇总

成功时创建 Avtale、当前内容和角色对应事件衍生记录；指导员分支还可创建外部雇主通知任务。消息回调更新发送标志。

### 7. 跨服务与异步关系

分支决定 Altinn 或 Axsys/ABAC/Poao；两者都可调用 PDL/Norg/Ereg，指导员还调用 Arena和通知服务。提交后 Kafka 不等待。

### 8. 失败与部分成功

本地事务失败回滚实体；此前外部查询/通知和后台授权任务不可回滚。请求角色来自正文但实际令牌 issuer 仍由 \`InnloggingService\` 强制匹配。Kafka 失败不改变 HTTP 已提交结果。

### 9. 组装 Behavior 时需要人工决定的事项

- 未强制措施类型为 MENTOR 是否为有意复用。
- 非法角色使用普通 RuntimeException 的 API契约。
- 两种创建角色是否应拆成人工行为。

### 10. 证据范围与置信度

已追踪角色分派、两个创建实现、外部富化与事件。运行时外部语义和不等待消息仍不确定，标记 \`NEEDS_REVIEW\`。

### 11. 对象状态事实

```yaml
objectStateFacts:
  - objectType: Avtale
    instances:
      - instanceRole: newAvtale
        identity: { input: body.deltakerFnr、body.mentorFnr、body.bedriftNr 与 body.avtalerolle, binding: 构造时生成的 Avtale.id }
        stateTransitions:
          - stateDimension: persistenceLifecycle
            sourceMapping: { fields: [Avtale.id], interpretation: 数据库记录存在性 }
            trigger: { branch: VEILEDER 或 ARBEIDSGIVER 创建分支成功, step: 2 }
            from: { kind: EXACT, state: NON_EXISTENT }
            to: { kind: EXACT, state: EXISTING }
            guards: [deltakerFnr != mentorFnr, "body.avtalerolle in [VEILEDER, ARBEIDSGIVER]", 对应角色权限通过]
            outcome: SUCCESS
            transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }
            asyncBoundary: SYNCHRONOUS_LOCAL_THEN_AFTER_COMMIT_KAFKA
            evidence:
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java, lines: 404-424, fact: 按 body 角色创建导师协议、富化企业名、save 后返回 201 }
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 128-147, fact: 创建新 UUID 协议、mentorFnr 和空白当前内容 }
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 162-180, fact: 两个角色工厂分别注册对应创建事件 }
  - objectType: AvtaleInnhold
    instances:
      - instanceRole: newAvtaleInnhold
        identity: { input: newAvtale.id, binding: Avtale.gjeldendeInnhold.id }
        stateTransitions:
          - stateDimension: persistenceLifecycle
            sourceMapping: { fields: [AvtaleInnhold.id], interpretation: 级联持久化存在性 }
            trigger: { branch: newAvtale 构造, step: 2 }
            from: { kind: EXACT, state: NON_EXISTENT }
            to: { kind: EXACT, state: EXISTING }
            guards: [newAvtale 构造成功]
            outcome: SUCCESS
            transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }
            asyncBoundary: SYNCHRONOUS_LOCAL
            evidence:
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 138-146, fact: 构造空白当前内容并绑定新导师协议 }
  - objectType: Varsel
    instances:
      - instanceRole: createdVarselSet
        identity: { input: newAvtale.id 与角色创建事件, binding: Varsel.avtaleId }
        stateTransitions:
          - stateDimension: persistenceLifecycle
            sourceMapping: { fields: [Varsel.id], interpretation: 记录存在性 }
            trigger: { branch: 创建事件同步监听, step: 3 }
            from: { kind: EXACT, state: NON_EXISTENT }
            to: { kind: EXACT, state: EXISTING }
            guards: [newAvtale save 发布创建事件]
            outcome: SUCCESS
            transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }
            asyncBoundary: SYNCHRONOUS_LOCAL
            evidence:
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/varsel/LagVarselFraAvtaleHendelser.java, lines: 16-25, fact: 两类创建事件分别生成并保存 Varsel }
observations:
  - { objectType: ArenaRyddeAvtale, instanceRole: absentArenaRyddeAvtale, reason: 导师创建路由不创建 Arena 清理标记 }
externalEffects:
  - { effect: 指导员分支可能创建外部雇主通知, retainedOnLaterFailure: true, failureMode: 外部成功而本地回滚可形成 PARTIAL_FAILURE }
asyncContinuations:
  - { possibleObjectEffects: [AvtaleMeldingEntitet 发送标志在 Kafka callback 后更新], httpGuarantee: HTTP 201 不证明 Kafka 送达 }
```

## POST /avtaler/{avtaleId}/forkort

### 1. 基本信息

- Endpoint ID：\`avtale-controller-forkortavtale\`
- Handler：\`AvtaleController.forkortAvtale\`
- 源码入口：\`src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java:427-440\`
- 类型：\`MIXED\`
- 分析状态：\`NEEDS_REVIEW\`

### 2. 实际作用

由有权指导员把已批准协议的结束日期提前，创建新的已批准内容版本，调整/删除/注销受影响补贴期，并把已拒绝补贴期复制为新的未处理版本。保存后记录缩短原因并产生协议、DVH、提醒和通知效果。

### 3. 输入与前置检查

- UUID、必填但未被使用的 \`If-Unmodified-Since\`、请求结束日期、原因及“其他原因”。
- 指导员身份、Axsys和协议 ABAC 必须通过；协议不得注销/中断且已由指导员批准。
- 新结束日必须早于旧结束日并通过措施日期策略；不得早于已发送索赔/已支付/支付失败/批准负额/零额补贴期的结束日。
- 原因不能为空；选择 \`Annet\` 时其他说明不能为空。

### 4. 公共执行链

\`forkortAvtale\`（事务）→ 指导员/Axsys → Repository → ABAC/Poao → 领域 guard → 新 AvtaleInnhold 版本 → \`sendTilbakeTilBeslutter\` → 调整补贴期 → 注册 \`AvtaleForkortet\`/补贴期事件 → save → 监听器 → 提交后 Kafka。

### 5. 分支与流程

\`\`\`yaml
branch: 缩短并调整未处理补贴期
flow:
  - step: 1
    action: 验证指导员访问、协议状态、日期、已付款边界和原因；请求头时间戳不参与校验
    externalEffects:
      - Axsys、ABAC
    asyncEffects:
      - Poao 对比任务
  - step: 2
    action: 从旧内容复制新版本，类型设为 FORKORTE，并写入新结束日/生效时间
    stateChanges:
      - "当前 AvtaleInnhold：旧版本 -> 新版本（versjon + 1）"
      - "新 AvtaleInnhold.sluttDato：旧日期 -> 请求日期"
  - step: 3
    action: 将活动 AVSLÅTT 期复制为新 UBEHANDLET；删除新结束日后的 UBEHANDLET，截短跨界 UBEHANDLET并重算金额
    stateChanges:
      - "活动 AVSLÅTT TilskuddPeriode：active true -> false，并创建同内容 UBEHANDLET"
      - "结束日后 UBEHANDLET：已存在 -> 已删除"
      - "跨界 UBEHANDLET.sluttDato/beløp：旧值 -> 新结束日/重算值"
  - step: 4
    action: 更新 sistEndret，保存协议和缩短审计、消息、Varsel、可适用 DVH/通知记录
    asyncEffects:
      - 提交后协议/DVH Kafka Future 不等待
outcome: SUCCESS
---
branch: 缩短影响已批准补贴期
flow:
  - step: 1
    action: 对完全落在新结束日后的 GODKJENT 期执行注销；对跨界 GODKJENT 期截短、重算并注册 TilskuddsperiodeForkortet
    stateChanges:
      - "受影响 GODKJENT TilskuddPeriode.status：GODKJENT -> ANNULLERT（refusjonStatus 非 UTGÅTT 时）"
      - "跨界 GODKJENT.sluttDato/beløp：旧值 -> 新结束日/重算值"
    asyncEffects:
      - 提交后可发送补贴期注销/缩短消息
  - step: 2
    action: 完成与主分支相同保存和事件链
outcome: SUCCESS
---
branch: guard 失败
flow:
  - step: 1
    action: 在保存前抛出访问、状态、日期、付款边界或原因异常
    onFailure:
      outcome: FAILURE
      retainedEffects:
        - 已完成外部权限调用和 Poao任务
outcome: FAILURE
\`\`\`

### 6. 状态与数据影响汇总

事务内创建新内容版本，修改补贴期集合、金额、状态和 \`sistEndret\`；新增 \`AvtaleForkortetEntitet\`、AvtaleMelding、Varsel，以及协议已签订时的 DVH 消息和通知记录。UTGÅTT 退款的批准期不会被改为 ANNULLERT。

### 7. 跨服务与异步关系

前置 Axsys/ABAC/Poao。Notifikasjon监听器可同步远端创建“协议缩短”消息。协议/DVH及补贴期生产者在提交后发送 Kafka，Future 不等待。

### 8. 失败与部分成功

本地事务内失败回滚实体和本地监听器记录；外部通知成功、权限调用及已排队任务不可回滚。提交后多条 Kafka 可能部分成功，HTTP 不观察最终结果。请求头并未提供并发保护。

### 9. 组装 Behavior 时需要人工决定的事项

- 未使用 \`If-Unmodified-Since\` 是否为接口缺陷。
- UTGÅTT 退款期不注销但协议仍缩短的后续一致性。
- 多 topic 部分送达与补偿。

### 10. 证据范围与置信度

已追踪全部补贴期循环分支、版本创建和监听器。通知/Kafka一致性及未使用并发头需人工复核，标记 \`NEEDS_REVIEW\`。

### 11. 对象状态事实

```yaml
objectStateFacts:
  - objectType: AvtaleInnhold
    instances:
      - instanceRole: previousAvtaleInnhold
        identity: { input: path.avtaleId, binding: 调用前 Avtale.gjeldendeInnhold.id }
        stateTransitions: []
        dataMutations: []
        observations: [保留为历史版本，不被覆盖]
      - instanceRole: newAvtaleInnhold
        identity: { input: previousAvtaleInnhold 与 body.sluttDato, binding: 新 UUID AvtaleInnhold.id }
        stateTransitions:
          - stateDimension: persistenceLifecycle
            sourceMapping: { fields: [AvtaleInnhold.id], interpretation: 新版本记录存在性 }
            trigger: { branch: 缩短校验通过, step: 2 }
            from: { kind: EXACT, state: NON_EXISTENT }
            to: { kind: EXACT, state: EXISTING }
            guards: [协议已由指导员批准, 新结束日早于旧结束日, 不越过已退款期, 原因有效]
            outcome: SUCCESS
            transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }
            asyncBoundary: SYNCHRONOUS_LOCAL_THEN_AFTER_COMMIT_KAFKA
            evidence:
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java, lines: 427-438, fact: 按 path ID 在事务内调用缩短并保存 }
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 1105-1136, fact: 复制出 FORKORTE 新版本并替换 gjeldendeInnhold }
        dataMutations:
          - { field: AvtaleInnhold.sluttDato, change: 设为 body.sluttDato, reasonNotState: 日期变化本身不是状态 }
  - objectType: TilskuddPeriode
    instances:
      - instanceRole: previousRejectedTilskuddsperiode
        identity: { input: path.avtaleId, binding: 活动且 status=AVSLÅTT 的旧期 }
        stateTransitions:
          - stateDimension: activeStatus
            sourceMapping: { fields: [TilskuddPeriode.aktiv], interpretation: true=ACTIVE，false=INACTIVE }
            trigger: { branch: 缩短前回送决定人, step: 3 }
            from: { kind: EXACT, state: ACTIVE }
            to: { kind: EXACT, state: INACTIVE }
            guards: [status == AVSLÅTT]
            outcome: SUCCESS
            transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }
            asyncBoundary: SYNCHRONOUS_LOCAL
            evidence:
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 891-897, fact: 活动拒绝期调用 deaktiverOgLagNyUbehandlet }
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/TilskuddPeriode.java, lines: 74-86, fact: 明确将旧实例 aktiv=false 并创建新实例 }
      - instanceRole: newUnprocessedTilskuddsperiode
        identity: { input: previousRejectedTilskuddsperiode, binding: 新 UUID TilskuddPeriode.id }
        stateTransitions:
          - stateDimension: persistenceLifecycle
            sourceMapping: { fields: [TilskuddPeriode.id], interpretation: 记录存在性 }
            trigger: { branch: 存在活动 AVSLÅTT 旧期, step: 3 }
            from: { kind: EXACT, state: NON_EXISTENT }
            to: { kind: EXACT, state: EXISTING }
            guards: [previousRejectedTilskuddsperiode 存在]
            outcome: SUCCESS
            transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }
            asyncBoundary: SYNCHRONOUS_LOCAL
            evidence:
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/TilskuddPeriode.java, lines: 74-86, fact: 新 UUID 副本初始化 active=true、status=UBEHANDLET }
      - instanceRole: removedFutureUnprocessedPeriod
        identity: { input: body.sluttDato, binding: startDato 晚于新结束日且 status=UBEHANDLET 的旧期 }
        stateTransitions:
          - stateDimension: persistenceLifecycle
            sourceMapping: { fields: [Avtale.tilskuddPeriode membership], interpretation: orphanRemoval 集合成员关系 }
            trigger: { branch: 缩短补贴期, step: 4 }
            from: { kind: EXACT, state: EXISTING }
            to: { kind: EXACT, state: DELETED }
            guards: [startDato > 新 sluttDato, status == UBEHANDLET]
            outcome: SUCCESS
            transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }
            asyncBoundary: SYNCHRONOUS_LOCAL
            evidence:
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 864-880, fact: 删除新结束日之后的 UBEHANDLET 期；GODKJENT 期改为 ANNULLERT }
observations:
  - { objectType: Avtale, instanceRole: targetAvtale, reason: 聚合根仍存在；sistEndret 与当前版本引用为普通数据修改 }
asyncContinuations:
  - { possibleObjectEffects: [补贴期取消消息及协议消息提交后发送], httpGuarantee: HTTP 成功不证明 Kafka 送达 }
```

## POST /avtaler/{avtaleId}/forkort-dry-run

### 1. 基本信息

- Endpoint ID：\`avtale-controller-forkortavtaledryrun\`
- Handler：\`AvtaleController.forkortAvtaleDryRun\`
- 源码入口：\`src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java:442-454\`
- 类型：\`MIXED\`
- 分析状态：\`NEEDS_REVIEW\`

### 2. 实际作用

在加载对象上模拟真实缩短的版本、日期和补贴期变化并返回结果，不显式保存。请求中的缩短原因被忽略，领域调用固定使用 \`"dry run"\` 和空其他原因；\`If-Unmodified-Since\` 同样未使用。

### 3. 输入与前置检查

身份、访问、协议状态、日期及付款边界 guard 与真实缩短相同。由于固定原因非空，不会验证请求提供的 \`grunn/annetGrunn\`。

### 4. 公共执行链

\`forkortAvtaleDryRun\` → 指导员/Axsys → Repository → ABAC/Poao → \`forkortAvtale(...,"dry run","")\` → 返回内存对象，无事务/save。

### 5. 分支与流程

\`\`\`yaml
branch: dry-run 成功
flow:
  - step: 1
    action: 完成真实缩短除并发头和请求原因外的 guard
    externalEffects:
      - Axsys、ABAC
    asyncEffects:
      - Poao 对比任务
  - step: 2
    action: 在内存中创建新内容版本、缩短日期、复制拒绝期并调整/删除/注销补贴期
    stateChanges:
      - "内存当前内容和补贴期集合：旧状态 -> 与真实缩短相同的模拟状态"
  - step: 3
    action: 注册但不通过 Repository 发布领域事件，返回模拟协议
outcome: SUCCESS
---
branch: guard 失败
flow:
  - step: 1
    action: 抛出状态、日期、付款边界或访问异常
    onFailure:
      outcome: FAILURE
outcome: FAILURE
\`\`\`

### 6. 状态与数据影响汇总

仅能证明内存实体和集合变化；无显式持久化、监听器写入或 Kafka。外部权限读取和后台 Poao任务仍发生。

### 7. 跨服务与异步关系

仅有 Axsys/ABAC及 Poao授权链；不调用通知或 Kafka，因为聚合未 save。

### 8. 失败与部分成功

无事务。运行时实体是否受管并可能 flush 无法由此 Handler 证明；Poao任务可在请求失败后继续。输入原因即使无效也不导致失败。

### 9. 组装 Behavior 时需要人工决定的事项

- dry-run 忽略原因与并发头的契约。
- 无 save 的受管实体实际持久化语义。

### 10. 证据范围与置信度

已追踪共用领域逻辑并确认固定原因/无 save。实体管理和后台任务不确定，标记 \`NEEDS_REVIEW\`。

### 11. 对象状态事实

```yaml
objectStateFacts: []
observations:
  - { objectType: Avtale, instanceRole: targetAvtalePreview, identity: { input: path.avtaleId, binding: Avtale.id }, reason: 只在当前 Java 对象图执行缩短 }
  - { objectType: AvtaleInnhold, instanceRole: newAvtaleInnholdPreview, reason: 内存中新版本不持久化 }
  - { objectType: TilskuddPeriode, instanceRole: recalculatedTilskuddsperiodePreview, reason: 内存集合变化不构成已提交转移 }
transaction: { boundary: NONE, committedBeforeHttpSuccess: false, rollbackOnLocalFailure: false }
asyncBoundary: SYNCHRONOUS_PREVIEW_WITH_OPTIONAL_POAO_COMPARISON
evidence:
  - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java, lines: 441-453, fact: 调用缩短领域方法后直接返回，无事务/save }
```

## POST /avtaler/{avtaleId}/forleng

### 1. 基本信息

- Endpoint ID：\`avtale-controller-forlengavtale\`
- Handler：\`AvtaleController.forlengAvtale\`
- 源码入口：\`src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java:456-469\`
- 类型：\`MIXED\`
- 分析状态：\`NEEDS_REVIEW\`

### 2. 实际作用

由有权指导员把已批准协议的结束日期延后，先用 Arena 最新跟进状态覆盖协议相关字段，再创建新的已批准内容版本并扩展补贴期。保存后产生协议、DVH、提醒与通知效果。

### 3. 输入与前置检查

- UUID、必填但未使用的 \`If-Unmodified-Since\` 和新结束日期。
- 固定指导员，Axsys/ABAC通过；Arena必须返回可用跟进状态并符合措施资格。
- 协议不得注销/中断，必须已由指导员批准；新结束日必须晚于旧结束日并通过日期策略。

### 4. 公共执行链

\`forlengAvtale\`（事务）→ 指导员/Axsys → Repository → ABAC/Poao → Arena查询并覆盖跟进状态 → 领域 guard → 新内容版本 → 拒绝期回送 → 扩展补贴期 → save/事件监听器 → 提交后 Kafka。

### 5. 分支与流程

\`\`\`yaml
branch: 最后补贴期为 UBEHANDLET
flow:
  - step: 1
    action: 验证权限并从 Arena覆盖 enhetOppfolging、kvalifiseringsgruppe、formidlingsgruppe；请求头不参与并发校验
    externalEffects:
      - Axsys、ABAC、Veilarb Arena
    asyncEffects:
      - Poao 对比任务
  - step: 2
    action: 创建 FORLENGE 新内容版本并写入新结束日/生效时间，将活动 AVSLÅTT 复制为 UBEHANDLET
    stateChanges:
      - "当前 AvtaleInnhold：旧版本 -> 新版本（versjon + 1）"
      - "sluttDato：旧日期 -> 请求日期"
  - step: 3
    action: 删除最后 UBEHANDLET期，从其开始日到新结束日重新计算并加入补贴期
    stateChanges:
      - "旧最后 UBEHANDLET：已存在 -> 已删除"
      - "新 TilskuddPeriode：不存在 -> 已创建"
  - step: 4
    action: 保存并创建协议/DVH消息、Varsel及通知记录
    asyncEffects:
      - 提交后 Kafka Future 不等待
outcome: SUCCESS
---
branch: 最后期为月中结束且已批准、退款未批准/未支付
flow:
  - step: 1
    action: 注销最后批准期，并从其开始日重算到新结束日，起始流水号为旧号 + 1
    stateChanges:
      - "旧最后 TilskuddPeriode.status：GODKJENT -> ANNULLERT（refusjonStatus 非 UTGÅTT 时）"
      - "新 TilskuddPeriode：不存在 -> 已创建"
    asyncEffects:
      - 注册并提交后发送补贴期注销消息
  - step: 2
    action: 完成相同保存与事件链
outcome: SUCCESS
---
branch: 其他最后期或无补贴期
flow:
  - step: 1
    action: 无补贴期时只延长协议；否则从旧协议结束日次日到新结束日追加补贴期
    stateChanges:
      - "新 TilskuddPeriode：不存在 -> 已创建（存在旧集合时）"
  - step: 2
    action: 保存延长后的协议
outcome: SUCCESS
\`\`\`

### 6. 状态与数据影响汇总

事务内覆盖跟进状态、创建内容版本、更新结束/生效/\`sistEndret\`，并按分支修改补贴期。新增 AvtaleMelding、Varsel、可适用 DVH和通知记录。

### 7. 跨服务与异步关系

Axsys/ABAC/Poao 后同步调用 Veilarb Arena；通知监听器可远端发送延长消息。协议、DVH和可能的补贴期消息在提交后 Kafka发送且不等待。

### 8. 失败与部分成功

本地事务失败回滚实体；Arena/授权/通知外部效果不可回滚。多个提交后 Kafka send 可部分成功。未使用并发头，两个并发延长的保护仅取决于未展示的 JPA/数据库版本机制，源码此链未显式证明。

### 9. 组装 Behavior 时需要人工决定的事项

- 忽略 \`If-Unmodified-Since\` 的预期。
- UTGÅTT期的注销例外及流水号从旧号+1开始的下游解释。
- 远端通知和多消息部分成功。

### 10. 证据范围与置信度

已追踪 Arena覆盖、三种补贴期分支、版本和监听器。并发、外部一致性及 Kafka Future 未确定，标记 \`NEEDS_REVIEW\`。

### 11. 对象状态事实

```yaml
objectStateFacts:
  - objectType: AvtaleInnhold
    instances:
      - instanceRole: previousAvtaleInnhold
        identity: { input: path.avtaleId, binding: 调用前 Avtale.gjeldendeInnhold.id }
        stateTransitions: []
        observations: [保留为历史版本]
      - instanceRole: newAvtaleInnhold
        identity: { input: previousAvtaleInnhold 与 body.sluttDato, binding: 新 UUID AvtaleInnhold.id }
        stateTransitions:
          - stateDimension: persistenceLifecycle
            sourceMapping: { fields: [AvtaleInnhold.id], interpretation: 新版本记录存在性 }
            trigger: { branch: 延长校验通过, step: 2 }
            from: { kind: EXACT, state: NON_EXISTENT }
            to: { kind: EXACT, state: EXISTING }
            guards: [协议已由指导员批准, 新结束日晚于旧结束日]
            outcome: SUCCESS
            transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }
            asyncBoundary: SYNCHRONOUS_LOCAL_THEN_AFTER_COMMIT_KAFKA
            evidence:
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java, lines: 456-467, fact: 在事务内按 path ID 延长并保存 }
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 1139-1156, fact: 复制 FORLENGE 新版本、替换当前版本并更新结束日 }
        dataMutations:
          - { field: AvtaleInnhold.sluttDato, change: 设为 body.sluttDato, reasonNotState: 日期变化不是独立状态 }
  - objectType: TilskuddPeriode
    instances:
      - instanceRole: previousRejectedTilskuddsperiode
        identity: { input: path.avtaleId, binding: 活动且 status=AVSLÅTT 的旧期 }
        stateTransitions:
          - stateDimension: activeStatus
            sourceMapping: { fields: [TilskuddPeriode.aktiv], interpretation: true=ACTIVE，false=INACTIVE }
            trigger: { branch: 延长前回送决定人, step: 3 }
            from: { kind: EXACT, state: ACTIVE }
            to: { kind: EXACT, state: INACTIVE }
            guards: [status == AVSLÅTT]
            outcome: SUCCESS
            transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }
            asyncBoundary: SYNCHRONOUS_LOCAL
            evidence:
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 891-897, fact: 活动拒绝期被停用并复制 }
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/TilskuddPeriode.java, lines: 74-86, fact: 旧实例 aktiv=false，新实例为 UBEHANDLET }
      - instanceRole: newExtendedTilskuddsperiode
        identity: { input: 新结束日与旧期边界, binding: 新 UUID TilskuddPeriode.id }
        stateTransitions:
          - stateDimension: persistenceLifecycle
            sourceMapping: { fields: [TilskuddPeriode.id], interpretation: 新记录存在性 }
            trigger: { branch: 延长补贴期范围, step: 4 }
            from: { kind: EXACT, state: NON_EXISTENT }
            to: { kind: EXACT, state: EXISTING }
            guards: [协议包含补贴期且新结束日晚于旧结束日]
            outcome: SUCCESS
            transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }
            asyncBoundary: SYNCHRONOUS_LOCAL
            evidence:
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 820-843, fact: 按最后一期状态替换或追加默认 UBEHANDLET 新期；特定 GODKJENT 期先注销 }
observations:
  - { objectType: Avtale, instanceRole: targetAvtale, reason: 聚合根保留，仅当前版本引用和更新时间等普通数据改变 }
asyncContinuations:
  - { possibleObjectEffects: [可能的取消消息和协议消息提交后发送], httpGuarantee: HTTP 成功不证明 Kafka 送达 }
```

## POST /avtaler/{avtaleId}/forleng-dry-run

### 1. 基本信息

- Endpoint ID：\`avtale-controller-forlengavtaledryrun\`
- Handler：\`AvtaleController.forlengAvtaleDryRun\`
- 源码入口：\`src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java:471-482\`
- 类型：\`MIXED\`
- 分析状态：\`NEEDS_REVIEW\`

### 2. 实际作用

执行与真实延长相同的指导员权限、Arena 状态覆盖、内容版本与补贴期扩展逻辑并返回模拟协议，但不显式保存或发布事件。必填并发请求头未被读取。

### 3. 输入与前置检查

除无持久化外，访问、Arena、协议状态和日期 guard 与真实延长相同；\`If-Unmodified-Since\` 参数存在但不传给领域。

### 4. 公共执行链

\`forlengAvtaleDryRun\` → 指导员/Axsys → Repository → ABAC/Poao → Veilarb Arena → \`Avtale.forlengAvtale\` → 返回内存对象，无事务/save。

### 5. 分支与流程

\`\`\`yaml
branch: dry-run 成功
flow:
  - step: 1
    action: 完成权限与 Arena 查询，并在内存覆盖跟进状态
    externalEffects:
      - Axsys、ABAC、Veilarb Arena
    asyncEffects:
      - Poao 对比任务
    stateChanges:
      - "内存跟进状态字段：旧值未知 -> Arena 值"
  - step: 2
    action: 在内存创建 FORLENGE 内容版本并按真实三分支调整补贴期
    stateChanges:
      - "内存内容版本、结束日期和补贴期集合：旧状态 -> 模拟延长状态"
  - step: 3
    action: 返回对象，不显式 save/发布已注册事件
outcome: SUCCESS
---
branch: 权限、Arena或领域 guard 失败
flow:
  - step: 1
    action: 抛出异常，不返回模拟结果
    onFailure:
      outcome: FAILURE
      retainedEffects:
        - 已完成外部查询和 Poao任务
outcome: FAILURE
\`\`\`

### 6. 状态与数据影响汇总

只可证明 Java 对象图被修改；无显式数据库写入、通知或 Kafka。Arena远端读取及 Poao后台任务真实发生。

### 7. 跨服务与异步关系

调用 Axsys、ABAC、Veilarb Arena，并异步调用 Poao做授权比对。无 Repository save，因此注册的延长/补贴期事件没有由此 Handler 显式发布。

### 8. 失败与部分成功

无本地事务。外部查询可成功后领域校验失败；Poao任务仍可继续。运行时实体是否受管并可能 flush 不能静态确定。

### 9. 组装 Behavior 时需要人工决定的事项

- dry-run 实际调用 Arena且忽略并发头是否符合无副作用预期。
- 无 save 的实体管理语义。

### 10. 证据范围与置信度

已追踪共用延长和补贴期逻辑、外部查询及无 save事实。实体生命周期和后台任务不确定，标记 \`NEEDS_REVIEW\`。

### 11. 对象状态事实

```yaml
objectStateFacts: []
observations:
  - { objectType: Avtale, instanceRole: targetAvtalePreview, identity: { input: path.avtaleId, binding: Avtale.id }, reason: 只在内存对象图执行延长 }
  - { objectType: AvtaleInnhold, instanceRole: newAvtaleInnholdPreview, reason: 新版本预览不持久化 }
  - { objectType: TilskuddPeriode, instanceRole: extendedTilskuddsperiodePreview, reason: 补贴期集合预览不持久化 }
transaction: { boundary: NONE, committedBeforeHttpSuccess: false, rollbackOnLocalFailure: false }
asyncBoundary: SYNCHRONOUS_PREVIEW_WITH_EXTERNAL_ARENA_READ
evidence:
  - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java, lines: 470-481, fact: 调用延长后直接返回，无事务/save }
```

## POST /avtaler/{avtaleId}/endre-maal

### 1. 基本信息

- Endpoint ID：\`avtale-controller-endremal\`
- Handler：\`AvtaleController.endreMål\`
- 源码入口：\`src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java:484-494\`
- 类型：\`MIXED\`
- 分析状态：\`NEEDS_REVIEW\`

### 2. 实际作用

由有权指导员替换一份已由指导员批准的工作训练协议的全部目标，保留旧内容版本并创建新版本。修改还把活动的已拒绝补贴期复制为新的未处理期，并向各参与方产生修改提醒。

### 3. 输入与前置检查

- UUID 和包含 \`maal\` 列表的请求体；无并发请求头。
- 固定指导员身份，Axsys/ABAC 访问检查通过；协议不得注销/中断。
- 措施必须为 \`ARBEIDSTRENING\`，协议必须已由指导员批准；目标列表非空，每项 \`beskrivelse\` 和 \`kategori\` 非空。

### 4. 公共执行链

\`endreMål\`（事务）→ 指导员/Axsys → Repository → ABAC/Poao → 领域 guard → 复制新内容版本 → 替换目标 → 回送拒绝补贴期 → 注册 \`MålEndret\` → save → 消息/DVH/Varsel/通知监听器 → 提交后 Kafka。

### 5. 分支与流程

\`\`\`yaml
branch: 替换全部目标
flow:
  - step: 1
    action: 完成指导员身份、协议访问、措施、批准状态和目标完整性校验
    externalEffects:
      - Axsys、ABAC
    asyncEffects:
      - Poao 授权对比任务
  - step: 2
    action: 从旧内容复制 ENDRE_MÅL 新版本，清空新版本复制来的目标，并为请求每项目标分配新 UUID 后加入
    stateChanges:
      - "当前 AvtaleInnhold：旧版本 -> ENDRE_MÅL 新版本（versjon + 1）"
      - "新版本 Maal 集合：旧目标副本 -> 请求目标的新实例"
      - "新版本 ikrafttredelsestidspunkt：旧值未知 -> 当前时间"
      - "Avtale.sistEndret：旧时间 -> 当前时间"
  - step: 3
    action: 将每个活动 AVSLÅTT 补贴期停用并复制为 UBEHANDLET
    stateChanges:
      - "活动 AVSLÅTT TilskuddPeriode.active：true -> false"
      - "新 TilskuddPeriode：不存在 -> UBEHANDLET"
  - step: 4
    action: 保存协议并创建 MÅL_ENDRET 协议消息、全参与方 Varsel、已签订时的 DVH消息和雇主通知
    externalEffects:
      - NotifikasjonService 发送新消息
    asyncEffects:
      - 提交后协议/DVH Kafka Future 不等待
outcome: SUCCESS
---
branch: 类型、状态、权限或目标校验失败
flow:
  - step: 1
    action: 在创建新版本前拒绝
    onFailure:
      outcome: FAILURE
outcome: FAILURE
\`\`\`

### 6. 状态与数据影响汇总

事务内新增内容版本和目标实体，可能新增未处理补贴期并停用被修正的拒绝期；保存 AvtaleMelding、Varsel、可适用 DVH和通知记录。旧内容版本及其目标保持历史记录。

### 7. 跨服务与异步关系

Axsys/ABAC/Poao完成权限；通知监听器可在事务内调用外部服务。协议/DVH消息在提交后 Kafka发送，Future 未等待。

### 8. 失败与部分成功

本地失败回滚版本和衍生记录；外部通知成功、权限调用和 Poao任务不能回滚。提交后 Kafka 可部分失败且 HTTP不可观察。

### 9. 组装 Behavior 时需要人工决定的事项

- 工作训练通常无补贴期，但领域仍通用执行“拒绝期回送”，是否存在实际数据需人工判断。
- 通知/Kafka 幂等与补偿。

### 10. 证据范围与置信度

已追踪目标循环、版本、拒绝期处理和监听器。外部/异步一致性未知，标记 \`NEEDS_REVIEW\`。

### 11. 对象状态事实

```yaml
objectStateFacts:
  - objectType: AvtaleInnhold
    instances:
      - { instanceRole: previousAvtaleInnhold, identity: { input: path.avtaleId, binding: 调用前 Avtale.gjeldendeInnhold.id }, stateTransitions: [], observations: [作为历史版本保留] }
      - instanceRole: newAvtaleInnhold
        identity: { input: previousAvtaleInnhold 与 body.maal, binding: 新 UUID AvtaleInnhold.id }
        stateTransitions:
          - stateDimension: persistenceLifecycle
            sourceMapping: { fields: [AvtaleInnhold.id], interpretation: 新内容版本存在性 }
            trigger: { branch: ARBEIDSTRENING 目标变更校验通过, step: 2 }
            from: { kind: EXACT, state: NON_EXISTENT }
            to: { kind: EXACT, state: EXISTING }
            guards: [协议未注销/中断, 指导员已批准, body.maal 非空且每项目标字段齐全]
            outcome: SUCCESS
            transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }
            asyncBoundary: SYNCHRONOUS_LOCAL_THEN_AFTER_COMMIT_KAFKA
            evidence:
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java, lines: 484-493, fact: 在事务中加载协议、变更目标并保存 }
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 1295-1318, fact: 创建 ENDRE_MÅL 新版本并替换当前版本 }
        dataMutations:
          - { field: Avtale.sistEndret 与 AvtaleInnhold.ikrafttredelsestidspunkt, change: 更新当前时间, reasonNotState: 时间字段不是独立状态 }
  - objectType: Maal
    instances:
      - instanceRole: newMaalSet
        identity: { input: "body.maal[]", binding: 每项新 UUID Maal.id }
        stateTransitions:
          - stateDimension: persistenceLifecycle
            sourceMapping: { fields: [Maal.id], interpretation: 记录存在性 }
            trigger: { branch: 构建新内容版本目标集合, step: 3 }
            from: { kind: EXACT, state: NON_EXISTENT }
            to: { kind: EXACT, state: EXISTING }
            guards: [目标描述和类别非空]
            outcome: SUCCESS
            transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }
            asyncBoundary: SYNCHRONOUS_LOCAL
            evidence:
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 1310-1314, fact: 只清空新版本的复制集合，再为请求项生成新 UUID 并绑定新版本；旧版本目标保留 }
  - objectType: TilskuddPeriode
    instances:
      - instanceRole: previousRejectedTilskuddsperiode
        identity: { input: path.avtaleId, binding: 活动 AVSLÅTT 旧期 }
        stateTransitions:
          - stateDimension: activeStatus
            sourceMapping: { fields: [TilskuddPeriode.aktiv], interpretation: true=ACTIVE，false=INACTIVE }
            trigger: { branch: 内容变更后回送决定人, step: 4 }
            from: { kind: EXACT, state: ACTIVE }
            to: { kind: EXACT, state: INACTIVE }
            guards: [status == AVSLÅTT]
            outcome: SUCCESS
            transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }
            asyncBoundary: SYNCHRONOUS_LOCAL
            evidence:
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 891-897, fact: 停用活动拒绝期并添加新 UBEHANDLET 副本 }
      - instanceRole: newUnprocessedTilskuddsperiode
        identity: { input: previousRejectedTilskuddsperiode, binding: 新 UUID TilskuddPeriode.id }
        stateTransitions:
          - { stateDimension: persistenceLifecycle, sourceMapping: { fields: [TilskuddPeriode.id], interpretation: 记录存在性 }, trigger: { branch: 存在活动拒绝期, step: 4 }, from: { kind: EXACT, state: NON_EXISTENT }, to: { kind: EXACT, state: EXISTING }, guards: [previousRejectedTilskuddsperiode 存在], outcome: SUCCESS, transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }, asyncBoundary: SYNCHRONOUS_LOCAL, evidence: [{ path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/TilskuddPeriode.java, lines: 74-86, fact: 新 UUID 副本为 active=true、status=UBEHANDLET }] }
asyncContinuations:
  - { possibleObjectEffects: [协议与可适用 DVH 消息提交后异步发送], httpGuarantee: HTTP 成功不证明 Kafka 送达 }
```

## POST /avtaler/{avtaleId}/endre-inkluderingstilskudd

### 1. 基本信息

- Endpoint ID：\`avtale-controller-endreinkluderingstilskudd\`
- Handler：\`AvtaleController.endreInkluderingstilskudd\`
- 源码入口：\`src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java:496-504\`
- 类型：\`MIXED\`
- 分析状态：\`NEEDS_REVIEW\`

### 2. 实际作用

为已批准的纳入补助协议创建新内容版本，保留旧费用副本，并只把请求中无 ID 的新费用追加进去。它校验客户端仍携带与上一版本相同数量的已有费用 ID，并限制请求费用总额不超过 136000。

### 3. 输入与前置检查

- UUID 与费用列表；固定指导员身份和协议 ABAC。
- 协议不得注销/中断，类型必须 \`INKLUDERINGSTILSKUDD\`，且已由指导员批准。
- 列表非空、总金额 ≤136000、每项金额和类型非空。
- 请求中带 ID 项的数量必须等于当前版本费用数量；源码只比较数量，不核对具体 ID或修改已有项内容。

### 4. 公共执行链

\`endreInkluderingstilskudd\`（事务）→ 权限链 → guard/总额/数量检查 → 复制新版本 → 追加无 ID费用 → 回送拒绝期 → 事件/save → 消息/DVH/Varsel/通知 → Kafka。

### 5. 分支与流程

\`\`\`yaml
branch: 费用校验通过
flow:
  - step: 1
    action: 完成权限、类型、批准、非空、总额和已有项数量校验
    externalEffects:
      - Axsys、ABAC
    asyncEffects:
      - Poao 对比任务
  - step: 2
    action: 复制 ENDRE_INKLUDERINGSTILSKUDD 新版本；保留旧费用副本，仅将请求中 id 为空的费用以新 UUID 追加
    stateChanges:
      - "当前 AvtaleInnhold：旧版本 -> 新版本（versjon + 1）"
      - "新 Inkluderingstilskuddsutgift：不存在 -> 已追加"
      - "ikrafttredelsestidspunkt/sistEndret：旧值未知 -> 当前时间"
  - step: 3
    action: 回送活动拒绝期并保存，产生协议消息、Varsel、可适用 DVH及通知
    externalEffects:
      - NotifikasjonService 发送纳入补助修改消息
    asyncEffects:
      - 提交后协议/DVH Kafka Future 不等待
outcome: SUCCESS
---
branch: 费用校验失败
flow:
  - step: 1
    action: 因空列表、超额、缺字段或已有项数量不一致拒绝
    onFailure:
      outcome: FAILURE
      exception: 对应 FeilkodeException
outcome: FAILURE
\`\`\`

### 6. 状态与数据影响汇总

创建新内容版本和新增费用实体；旧费用以副本保留在新版本，带 ID 请求项不会直接覆盖副本。可能回送拒绝期，并创建事件衍生记录。

### 7. 跨服务与异步关系

权限使用 Axsys/ABAC/Poao；通知服务可同步远端调用；协议/DVH消息在提交后异步 Kafka。

### 8. 失败与部分成功

本地事务失败回滚；通知远端和已启动权限任务不可回滚。提交后消息可能部分成功。并发仅靠请求中已有项“数量”检测，不验证 ID集合。

### 9. 组装 Behavior 时需要人工决定的事项

- 只比较数量且不更新带 ID 项是否为预期编辑模型。
- 136000限制针对整个请求列表，而持久化新版本由旧副本加无 ID项构成，两者一致性需人工核对。

### 10. 证据范围与置信度

已追踪全部校验、Stream分支、版本和事件。并发意图与外部/异步语义不确定，标记 \`NEEDS_REVIEW\`。

### 11. 对象状态事实

```yaml
objectStateFacts:
  - objectType: AvtaleInnhold
    instances:
      - { instanceRole: previousAvtaleInnhold, identity: { input: path.avtaleId, binding: 调用前当前内容 ID }, stateTransitions: [], observations: [与旧费用一起作为历史版本保留] }
      - instanceRole: newAvtaleInnhold
        identity: { input: previousAvtaleInnhold 与 body, binding: 新 UUID AvtaleInnhold.id }
        stateTransitions:
          - stateDimension: persistenceLifecycle
            sourceMapping: { fields: [AvtaleInnhold.id], interpretation: 新内容版本存在性 }
            trigger: { branch: INKLUDERINGSTILSKUDD 请求校验通过, step: 2 }
            from: { kind: EXACT, state: NON_EXISTENT }
            to: { kind: EXACT, state: EXISTING }
            guards: [指导员已批准, 费用非空且总额不超限, 带 ID 项数与旧版本一致]
            outcome: SUCCESS
            transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }
            asyncBoundary: SYNCHRONOUS_LOCAL_THEN_AFTER_COMMIT_KAFKA
            evidence:
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java, lines: 496-503, fact: 事务内变更并保存目标协议 }
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 1321-1356, fact: 创建 ENDRE_INKLUDERINGSTILSKUDD 新版本并替换当前版本 }
  - objectType: Inkluderingstilskuddsutgift
    instances:
      - instanceRole: copiedPreviousExpenseSet
        identity: { input: previousAvtaleInnhold.expenses, binding: 新版本中的新 ID 副本 }
        stateTransitions:
          - { stateDimension: persistenceLifecycle, sourceMapping: { fields: [Inkluderingstilskuddsutgift.id], interpretation: 新版本副本存在性 }, trigger: { branch: 复制批准版本, step: 2 }, from: { kind: EXACT, state: NON_EXISTENT }, to: { kind: EXACT, state: EXISTING }, guards: [旧费用存在], outcome: SUCCESS, transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }, asyncBoundary: SYNCHRONOUS_LOCAL, evidence: [{ path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleInnhold.java, lines: 175-188, fact: 新版本复制旧费用为不同实例 }] }
      - instanceRole: newExpenseSet
        identity: { input: body 中 id=null 的费用项, binding: 每项新 UUID }
        stateTransitions:
          - { stateDimension: persistenceLifecycle, sourceMapping: { fields: [Inkluderingstilskuddsutgift.id], interpretation: 记录存在性 }, trigger: { branch: 新增请求费用, step: 3 }, from: { kind: EXACT, state: NON_EXISTENT }, to: { kind: EXACT, state: EXISTING }, guards: [request item.id == null], outcome: SUCCESS, transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }, asyncBoundary: SYNCHRONOUS_LOCAL, evidence: [{ path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 1346-1352, fact: 只为 id=null 请求项生成新费用并绑定新版本 }] }
  - objectType: TilskuddPeriode
    instances:
      - instanceRole: previousRejectedTilskuddsperiode
        identity: { input: path.avtaleId, binding: 活动 AVSLÅTT 旧期 }
        stateTransitions:
          - { stateDimension: activeStatus, sourceMapping: { fields: [TilskuddPeriode.aktiv], interpretation: true=ACTIVE，false=INACTIVE }, trigger: { branch: 内容变更回送决定人, step: 4 }, from: { kind: EXACT, state: ACTIVE }, to: { kind: EXACT, state: INACTIVE }, guards: [status == AVSLÅTT], outcome: SUCCESS, transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }, asyncBoundary: SYNCHRONOUS_LOCAL, evidence: [{ path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 891-897, fact: 停用拒绝旧实例并创建新 UBEHANDLET 实例 }] }
      - instanceRole: newUnprocessedTilskuddsperiode
        identity: { input: previousRejectedTilskuddsperiode, binding: 新 UUID TilskuddPeriode.id }
        stateTransitions:
          - { stateDimension: persistenceLifecycle, sourceMapping: { fields: [TilskuddPeriode.id], interpretation: 记录存在性 }, trigger: { branch: 存在活动拒绝期, step: 4 }, from: { kind: EXACT, state: NON_EXISTENT }, to: { kind: EXACT, state: EXISTING }, guards: [previousRejectedTilskuddsperiode 存在], outcome: SUCCESS, transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }, asyncBoundary: SYNCHRONOUS_LOCAL, evidence: [{ path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/TilskuddPeriode.java, lines: 74-86, fact: 新实例 active=true、status=UBEHANDLET }] }
```

## POST /avtaler/{avtaleId}/endre-stillingbeskrivelse

### 1. 基本信息

- Endpoint ID：\`avtale-controller-endrestillingbeskrivelse\`
- Handler：\`AvtaleController.endreStillingbeskrivelse\`
- 源码入口：\`src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java:506-516\`
- 类型：\`MIXED\`
- 分析状态：\`NEEDS_REVIEW\`

### 2. 实际作用

为已由指导员批准的协议创建新内容版本，并替换职位标题、工作任务、STYRK08、概念 ID、职位比例和每周天数。随后重新开放活动的已拒绝补贴期并通知参与方。

### 3. 输入与前置检查

- UUID 和六个岗位字段；固定指导员并执行 Axsys/ABAC。
- 协议不得注销/中断且已由指导员批准；六个字段都不得为空。
- 无措施类型限制、并发时间戳或数值范围校验。

### 4. 公共执行链

Controller事务 → 指导员/Repository/ABAC → \`Avtale.endreStillingsbeskrivelse\` → 新版本/字段替换 → 拒绝期回送 → Event/save → 消息、DVH、Varsel、通知 → Kafka。

### 5. 分支与流程

\`\`\`yaml
branch: 岗位信息更新
flow:
  - step: 1
    action: 验证权限、协议状态、指导员批准及六字段非空
    externalEffects:
      - Axsys、ABAC
    asyncEffects:
      - Poao 对比任务
  - step: 2
    action: 创建 ENDRE_STILLING 新版本并写入六个请求字段
    stateChanges:
      - "当前 AvtaleInnhold：旧版本 -> 新版本（versjon + 1）"
      - "stillingstittel/arbeidsoppgaver/stillingStyrk08/stillingKonseptId/stillingprosent/antallDagerPerUke：旧值未知 -> 请求值"
      - "ikrafttredelsestidspunkt/sistEndret：旧值未知 -> 当前时间"
  - step: 3
    action: 回送拒绝期、保存并产生岗位修改消息/提醒/DVH/通知
    externalEffects:
      - NotifikasjonService 调用
    asyncEffects:
      - 提交后协议/DVH Kafka Future 不等待
outcome: SUCCESS
---
branch: 校验失败
flow:
  - step: 1
    action: 保存前抛出访问、状态或缺字段异常
    onFailure:
      outcome: FAILURE
outcome: FAILURE
\`\`\`

### 6. 状态与数据影响汇总

持久化新版本、岗位字段、时间字段和可能的新未处理补贴期；创建 AvtaleMelding、Varsel、可适用 DVH/通知记录。

### 7. 跨服务与异步关系

Axsys/ABAC/Poao、可选通知远端和提交后协议/DVH Kafka。

### 8. 失败与部分成功

本地事务内回滚；通知成功及后台/消息发送不可由事务回滚。Kafka最终结果不返回调用方。

### 9. 组装 Behavior 时需要人工决定的事项

- 无数值范围与措施限制是否由上游保证。
- 外部通知与消息失败补偿。

### 10. 证据范围与置信度

已追踪字段赋值、新版本、补贴期回送与监听器；异步和外部一致性未知，标记 \`NEEDS_REVIEW\`。

### 11. 对象状态事实

```yaml
objectStateFacts:
  - objectType: AvtaleInnhold
    instances:
      - { instanceRole: previousAvtaleInnhold, identity: { input: path.avtaleId, binding: 调用前当前内容 ID }, stateTransitions: [], observations: [作为历史版本保留] }
      - instanceRole: newAvtaleInnhold
        identity: { input: previousAvtaleInnhold 与 body, binding: 新 UUID AvtaleInnhold.id }
        stateTransitions:
          - { stateDimension: persistenceLifecycle, sourceMapping: { fields: [AvtaleInnhold.id], interpretation: 新内容版本存在性 }, trigger: { branch: 岗位字段校验通过, step: 2 }, from: { kind: EXACT, state: NON_EXISTENT }, to: { kind: EXACT, state: EXISTING }, guards: [协议未注销/中断, 指导员已批准, 岗位字段齐全], outcome: SUCCESS, transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }, asyncBoundary: SYNCHRONOUS_LOCAL_THEN_AFTER_COMMIT_KAFKA, evidence: [{ path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java, lines: 506-515, fact: 事务内变更并保存 }, { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 1253-1273, fact: 创建 ENDRE_STILLING 新版本、写岗位字段并回送拒绝期 }] }
        dataMutations:
          - { field: 岗位描述、比例、天数、生效时间与 Avtale.sistEndret, change: 写请求值并更新时间, reasonNotState: 普通内容数据 }
  - objectType: TilskuddPeriode
    instances:
      - instanceRole: previousRejectedTilskuddsperiode
        identity: { input: path.avtaleId, binding: 活动 AVSLÅTT 旧期 }
        stateTransitions:
          - { stateDimension: activeStatus, sourceMapping: { fields: [TilskuddPeriode.aktiv], interpretation: true=ACTIVE，false=INACTIVE }, trigger: { branch: 回送决定人, step: 3 }, from: { kind: EXACT, state: ACTIVE }, to: { kind: EXACT, state: INACTIVE }, guards: [status == AVSLÅTT], outcome: SUCCESS, transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }, asyncBoundary: SYNCHRONOUS_LOCAL, evidence: [{ path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 891-897, fact: 停用旧拒绝期并复制新未处理期 }] }
      - instanceRole: newUnprocessedTilskuddsperiode
        identity: { input: previousRejectedTilskuddsperiode, binding: 新 UUID }
        stateTransitions:
          - { stateDimension: persistenceLifecycle, sourceMapping: { fields: [TilskuddPeriode.id], interpretation: 记录存在性 }, trigger: { branch: 存在活动拒绝期, step: 3 }, from: { kind: EXACT, state: NON_EXISTENT }, to: { kind: EXACT, state: EXISTING }, guards: [previousRejectedTilskuddsperiode 存在], outcome: SUCCESS, transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }, asyncBoundary: SYNCHRONOUS_LOCAL, evidence: [{ path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/TilskuddPeriode.java, lines: 74-86, fact: 新实例为 active UBEHANDLET }] }
```

## POST /avtaler/{avtaleId}/endre-oppfolging-og-tilrettelegging

### 1. 基本信息

- Endpoint ID：\`avtale-controller-endreoppf-lgingogtilrettelegging\`
- Handler：\`AvtaleController.endreOppfølgingOgTilrettelegging\`
- 源码入口：\`src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java:518-528\`
- 类型：\`MIXED\`
- 分析状态：\`NEEDS_REVIEW\`

### 2. 实际作用

为已批准协议创建新版本并替换跟进说明和安排说明，然后重新开放活动的已拒绝补贴期，并产生参与方提醒、数据共享和通知效果。

### 3. 输入与前置检查

- UUID、\`oppfolging\`、\`tilrettelegging\`；固定指导员与协议 ABAC。
- 协议不得注销/中断，必须已由指导员批准；两个字符串都不得为空。
- 无措施类型或并发时间戳限制。

### 4. 公共执行链

Controller事务 → 指导员/Axsys → Repository/ABAC → 领域 guard → 新版本与字段替换 → 拒绝期回送 → save/监听器 → Kafka。

### 5. 分支与流程

\`\`\`yaml
branch: 跟进与安排更新
flow:
  - step: 1
    action: 校验权限、协议状态、批准与两个字段
    externalEffects:
      - Axsys、ABAC
    asyncEffects:
      - Poao 对比任务
  - step: 2
    action: 创建 ENDRE_OPPFØLGING_OG_TILRETTELEGGING 新版本并替换字段
    stateChanges:
      - "当前 AvtaleInnhold：旧版本 -> 新版本（versjon + 1）"
      - "oppfolging/tilrettelegging：旧值未知 -> 请求值"
      - "ikrafttredelsestidspunkt/sistEndret：旧值未知 -> 当前时间"
  - step: 3
    action: 回送拒绝期并保存，创建协议消息、Varsel、可适用 DVH和通知
    externalEffects:
      - NotifikasjonService 调用
    asyncEffects:
      - 提交后 Kafka Future 不等待
outcome: SUCCESS
---
branch: 校验失败
flow:
  - step: 1
    action: 保存前失败
    onFailure:
      outcome: FAILURE
outcome: FAILURE
\`\`\`

### 6. 状态与数据影响汇总

创建新内容版本并写入两个请求字段，可能复制拒绝期为未处理；同步新增消息/提醒/DVH/通知记录。

### 7. 跨服务与异步关系

权限链、通知服务和提交后协议/DVH Kafka与其他专项修改相同。

### 8. 失败与部分成功

本地事务可回滚；远端通知、权限调用、Poao和提交后 Kafka不能由其回滚，可能形成部分成功。

### 9. 组装 Behavior 时需要人工决定的事项

- 无措施限制是否意味着所有措施均允许该字段变更。
- 外部通知与消息补偿。

### 10. 证据范围与置信度

已追踪字段、版本、补贴期与监听器，外部/异步完成语义未知，标记 \`NEEDS_REVIEW\`。

### 11. 对象状态事实

```yaml
objectStateFacts:
  - objectType: AvtaleInnhold
    instances:
      - { instanceRole: previousAvtaleInnhold, identity: { input: path.avtaleId, binding: 调用前当前内容 ID }, stateTransitions: [], observations: [作为历史版本保留] }
      - instanceRole: newAvtaleInnhold
        identity: { input: previousAvtaleInnhold 与 body, binding: 新 UUID AvtaleInnhold.id }
        stateTransitions:
          - { stateDimension: persistenceLifecycle, sourceMapping: { fields: [AvtaleInnhold.id], interpretation: 新内容版本存在性 }, trigger: { branch: 跟进与适配字段校验通过, step: 2 }, from: { kind: EXACT, state: NON_EXISTENT }, to: { kind: EXACT, state: EXISTING }, guards: [指导员已批准, oppfolging 和 tilrettelegging 非空], outcome: SUCCESS, transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }, asyncBoundary: SYNCHRONOUS_LOCAL_THEN_AFTER_COMMIT_KAFKA, evidence: [{ path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java, lines: 518-527, fact: 事务内变更并保存 }, { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 1276-1292, fact: 创建 ENDRE_OPPFØLGING_OG_TILRETTELEGGING 新版本并回送拒绝期 }] }
        dataMutations:
          - { field: oppfolging、tilrettelegging、生效时间与 sistEndret, change: 写请求值, reasonNotState: 普通内容数据 }
  - objectType: TilskuddPeriode
    instances:
      - instanceRole: previousRejectedTilskuddsperiode
        identity: { input: path.avtaleId, binding: 活动 AVSLÅTT 旧期 }
        stateTransitions:
          - { stateDimension: activeStatus, sourceMapping: { fields: [aktiv], interpretation: true=ACTIVE，false=INACTIVE }, trigger: { branch: 回送决定人, step: 3 }, from: { kind: EXACT, state: ACTIVE }, to: { kind: EXACT, state: INACTIVE }, guards: [status == AVSLÅTT], outcome: SUCCESS, transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }, asyncBoundary: SYNCHRONOUS_LOCAL, evidence: [{ path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 891-897, fact: 停用拒绝期并创建新未处理期 }] }
      - instanceRole: newUnprocessedTilskuddsperiode
        identity: { input: previousRejectedTilskuddsperiode, binding: 新 UUID }
        stateTransitions:
          - { stateDimension: persistenceLifecycle, sourceMapping: { fields: [id], interpretation: 记录存在性 }, trigger: { branch: 存在活动拒绝期, step: 3 }, from: { kind: EXACT, state: NON_EXISTENT }, to: { kind: EXACT, state: EXISTING }, guards: [previousRejectedTilskuddsperiode 存在], outcome: SUCCESS, transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }, asyncBoundary: SYNCHRONOUS_LOCAL, evidence: [{ path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/TilskuddPeriode.java, lines: 74-86, fact: 新实例为 active UBEHANDLET }] }
```

## POST /avtaler/{avtaleId}/endre-om-mentor

### 1. 基本信息

- Endpoint ID：\`avtale-controller-endreommentor\`
- Handler：\`AvtaleController.endreOmMentor\`
- 源码入口：\`src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java:530-540\`
- 类型：\`MIXED\`
- 分析状态：\`NEEDS_REVIEW\`

### 2. 实际作用

为已批准的导师措施协议创建新版本，并替换导师姓名、电话、任务、小时数和时薪；导师 FNR 本身不在此请求中改变。修改会重新开放被拒补贴期并通知参与方。

### 3. 输入与前置检查

- UUID及六个导师字段；固定指导员、Axsys/ABAC。
- 协议不得注销/中断，措施必须 \`MENTOR\`，且已由指导员批准；六字段均非空。
- 无并发头或数值范围校验。

### 4. 公共执行链

Controller事务 → 指导员/Repository/ABAC → Mentor类型与字段guard → 新版本/字段替换 → 拒绝期回送 → save/监听器 → Kafka。

### 5. 分支与流程

\`\`\`yaml
branch: 导师信息更新
flow:
  - step: 1
    action: 校验访问、状态、MENTOR类型、指导员批准和请求完整性
    externalEffects:
      - Axsys、ABAC
    asyncEffects:
      - Poao 对比任务
  - step: 2
    action: 创建 ENDRE_OM_MENTOR 新版本并替换六项导师展示/计算字段
    stateChanges:
      - "当前 AvtaleInnhold：旧版本 -> 新版本（versjon + 1）"
      - "mentorFornavn/Etternavn/Tlf/Oppgaver/AntallTimer/Timelonn：旧值未知 -> 请求值"
      - "ikrafttredelsestidspunkt/sistEndret：旧值未知 -> 当前时间"
  - step: 3
    action: 回送拒绝期并保存，创建消息、Varsel、可适用 DVH和通知
    externalEffects:
      - NotifikasjonService 调用
    asyncEffects:
      - 提交后 Kafka Future 不等待
outcome: SUCCESS
---
branch: 校验失败
flow:
  - step: 1
    action: 因访问、状态、类型或字段缺失拒绝
    onFailure:
      outcome: FAILURE
outcome: FAILURE
\`\`\`

### 6. 状态与数据影响汇总

创建内容版本并更新六字段，不修改 \`Avtale.mentorFnr\`；可能复制拒绝期，新增事件衍生记录。

### 7. 跨服务与异步关系

Axsys/ABAC/Poao、通知服务与提交后协议/DVH Kafka。

### 8. 失败与部分成功

本地事务可回滚，远端通知/权限与提交后消息不可回滚；Kafka结果不等待。

### 9. 组装 Behavior 时需要人工决定的事项

- 联系/报酬字段变化但导师 FNR保持不变是否符合人工边界。
- 数值范围由何处保证。

### 10. 证据范围与置信度

已追踪类型guard、六字段赋值、版本和监听器；外部/异步语义未知，标记 \`NEEDS_REVIEW\`。

### 11. 对象状态事实

```yaml
objectStateFacts:
  - objectType: AvtaleInnhold
    instances:
      - { instanceRole: previousAvtaleInnhold, identity: { input: path.avtaleId, binding: 调用前当前内容 ID }, stateTransitions: [], observations: [作为历史版本保留] }
      - instanceRole: newAvtaleInnhold
        identity: { input: previousAvtaleInnhold 与 body, binding: 新 UUID AvtaleInnhold.id }
        stateTransitions:
          - { stateDimension: persistenceLifecycle, sourceMapping: { fields: [AvtaleInnhold.id], interpretation: 新内容版本存在性 }, trigger: { branch: MENTOR 内容字段校验通过, step: 2 }, from: { kind: EXACT, state: NON_EXISTENT }, to: { kind: EXACT, state: EXISTING }, guards: [措施类型 MENTOR, 指导员已批准, 六个导师字段齐全], outcome: SUCCESS, transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }, asyncBoundary: SYNCHRONOUS_LOCAL_THEN_AFTER_COMMIT_KAFKA, evidence: [{ path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java, lines: 530-539, fact: 事务内变更并保存 }, { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 1359-1376, fact: 创建 ENDRE_OM_MENTOR 新版本并回送拒绝期；不修改 Avtale.mentorFnr }] }
        dataMutations:
          - { field: 新版本的导师姓名、电话、时薪、工时和任务, change: 写 body 值, reasonNotState: 普通内容数据 }
  - objectType: TilskuddPeriode
    instances:
      - instanceRole: previousRejectedTilskuddsperiode
        identity: { input: path.avtaleId, binding: 活动 AVSLÅTT 旧期 }
        stateTransitions:
          - { stateDimension: activeStatus, sourceMapping: { fields: [aktiv], interpretation: true=ACTIVE，false=INACTIVE }, trigger: { branch: 回送决定人, step: 3 }, from: { kind: EXACT, state: ACTIVE }, to: { kind: EXACT, state: INACTIVE }, guards: [status == AVSLÅTT], outcome: SUCCESS, transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }, asyncBoundary: SYNCHRONOUS_LOCAL, evidence: [{ path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 891-897, fact: 停用拒绝期并创建新未处理期 }] }
      - instanceRole: newUnprocessedTilskuddsperiode
        identity: { input: previousRejectedTilskuddsperiode, binding: 新 UUID }
        stateTransitions:
          - { stateDimension: persistenceLifecycle, sourceMapping: { fields: [id], interpretation: 记录存在性 }, trigger: { branch: 存在活动拒绝期, step: 3 }, from: { kind: EXACT, state: NON_EXISTENT }, to: { kind: EXACT, state: EXISTING }, guards: [previousRejectedTilskuddsperiode 存在], outcome: SUCCESS, transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }, asyncBoundary: SYNCHRONOUS_LOCAL, evidence: [{ path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/TilskuddPeriode.java, lines: 74-86, fact: 新实例为 active UBEHANDLET }] }
```

## POST /avtaler/{avtaleId}/endre-kontaktinfo

### 1. 基本信息

- Endpoint ID：\`avtale-controller-endrekontaktinfo\`
- Handler：\`AvtaleController.endreKontaktinfo\`
- 源码入口：\`src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java:542-552\`
- 类型：\`MIXED\`
- 分析状态：\`NEEDS_REVIEW\`

### 2. 实际作用

为已批准协议创建新版本，并整体替换参与人、指导员和雇主的姓名/电话以及可选退款联系人。修改后重新开放活动拒绝期，并产生联系信息变更提醒与通知。

### 3. 输入与前置检查

- UUID、九个三方姓名/电话字段及可选 \`refusjonKontaktperson\`。
- 固定指导员、Axsys/ABAC；协议不得注销/中断且必须已由指导员批准。
- 九个三方字段均非空；对电话格式没有本方法级验证，退款联系人可为 null。

### 4. 公共执行链

Controller事务 → 权限 → 联系字段guard → ENDRE_KONTAKTINFO版本 → 字段替换 → 拒绝期回送 → Event/save → 消息/DVH/Varsel/通知 → Kafka。

### 5. 分支与流程

\`\`\`yaml
branch: 联系信息更新
flow:
  - step: 1
    action: 验证访问、状态、批准和九项必填字段
    externalEffects:
      - Axsys、ABAC
    asyncEffects:
      - Poao 对比任务
  - step: 2
    action: 创建新版本并替换三方姓名/电话和退款联系人
    stateChanges:
      - "当前 AvtaleInnhold：旧版本 -> ENDRE_KONTAKTINFO 新版本"
      - "三方姓名/电话：旧值未知 -> 请求值"
      - "refusjonKontaktperson：旧值未知 -> 请求值（可为空）"
      - "ikrafttredelsestidspunkt/sistEndret：旧值未知 -> 当前时间"
  - step: 3
    action: 回送拒绝期并保存，创建联系信息变更消息、提醒、DVH和通知
    externalEffects:
      - NotifikasjonService 调用
    asyncEffects:
      - 提交后 Kafka Future 不等待
outcome: SUCCESS
---
branch: 校验失败
flow:
  - step: 1
    action: 保存前抛出访问、状态或缺字段异常
    onFailure:
      outcome: FAILURE
outcome: FAILURE
\`\`\`

### 6. 状态与数据影响汇总

创建内容版本，替换联系字段并可能回送拒绝期；新增协议消息、Varsel、可适用 DVH及通知记录。

### 7. 跨服务与异步关系

Axsys/ABAC/Poao、通知服务、提交后协议/DVH Kafka；本 Endpoint 不重新查询 PDL或企业资料。

### 8. 失败与部分成功

本地事务内失败回滚；通知/权限远端和不等待的后台/消息效果不能回滚。

### 9. 组装 Behavior 时需要人工决定的事项

- 电话格式不在此处验证的上游约束。
- null退款联系人表示清除还是调用方遗漏，源码只证明字段被设为请求值。

### 10. 证据范围与置信度

已追踪全部字段和监听器；外部/异步一致性未知，标记 \`NEEDS_REVIEW\`。

### 11. 对象状态事实

```yaml
objectStateFacts:
  - objectType: AvtaleInnhold
    instances:
      - { instanceRole: previousAvtaleInnhold, identity: { input: path.avtaleId, binding: 调用前当前内容 ID }, stateTransitions: [], observations: [作为历史版本保留] }
      - instanceRole: newAvtaleInnhold
        identity: { input: previousAvtaleInnhold 与 body, binding: 新 UUID AvtaleInnhold.id }
        stateTransitions:
          - { stateDimension: persistenceLifecycle, sourceMapping: { fields: [AvtaleInnhold.id], interpretation: 新内容版本存在性 }, trigger: { branch: 联系信息字段齐全, step: 2 }, from: { kind: EXACT, state: NON_EXISTENT }, to: { kind: EXACT, state: EXISTING }, guards: [协议未注销/中断, 指导员已批准, 九个联系字段非空], outcome: SUCCESS, transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }, asyncBoundary: SYNCHRONOUS_LOCAL_THEN_AFTER_COMMIT_KAFKA, evidence: [{ path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java, lines: 542-551, fact: 事务内变更并保存 }, { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 1227-1250, fact: 创建 ENDRE_KONTAKTINFO 新版本、写联系字段并回送拒绝期 }] }
        dataMutations:
          - { field: 三方姓名与电话、生效时间、sistEndret, change: 写 body 值并更新时间, reasonNotState: 普通内容和审计数据 }
  - objectType: TilskuddPeriode
    instances:
      - instanceRole: previousRejectedTilskuddsperiode
        identity: { input: path.avtaleId, binding: 活动 AVSLÅTT 旧期 }
        stateTransitions:
          - { stateDimension: activeStatus, sourceMapping: { fields: [aktiv], interpretation: true=ACTIVE，false=INACTIVE }, trigger: { branch: 回送决定人, step: 3 }, from: { kind: EXACT, state: ACTIVE }, to: { kind: EXACT, state: INACTIVE }, guards: [status == AVSLÅTT], outcome: SUCCESS, transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }, asyncBoundary: SYNCHRONOUS_LOCAL, evidence: [{ path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 891-897, fact: 停用拒绝期并创建新未处理期 }] }
      - instanceRole: newUnprocessedTilskuddsperiode
        identity: { input: previousRejectedTilskuddsperiode, binding: 新 UUID }
        stateTransitions:
          - { stateDimension: persistenceLifecycle, sourceMapping: { fields: [id], interpretation: 记录存在性 }, trigger: { branch: 存在活动拒绝期, step: 3 }, from: { kind: EXACT, state: NON_EXISTENT }, to: { kind: EXACT, state: EXISTING }, guards: [previousRejectedTilskuddsperiode 存在], outcome: SUCCESS, transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }, asyncBoundary: SYNCHRONOUS_LOCAL, evidence: [{ path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/TilskuddPeriode.java, lines: 74-86, fact: 新实例为 active UBEHANDLET }] }
```

## POST /avtaler/{avtaleId}/endre-tilskuddsberegning

### 1. 基本信息

- Endpoint ID：\`avtale-controller-endretilskuddsberegning\`
- Handler：\`AvtaleController.endreTilskuddsberegning\`
- 源码入口：\`src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java:554-564\`
- 类型：\`MIXED\`
- 分析状态：\`NEEDS_REVIEW\`

### 2. 实际作用

为已批准的三种工资补贴协议创建新版本，替换月薪、假期工资率、雇主税率和 OTP率，重新计算工资成本/补贴及可能的降低后补贴，并重算所有未处理补贴期金额。活动拒绝期先复制为未处理期。

### 3. 输入与前置检查

- UUID和四个计算输入；固定指导员、Axsys/ABAC。
- 协议不得注销/中断，类型必须为临时工资补贴、长期工资补贴或暑期工作，且已由指导员批准。
- 四个输入均非空；本专项方法未执行通用编辑中的 OTP 0–0.3范围校验。

### 4. 公共执行链

Controller事务 → 权限/类型/状态/input guard → 新版本 → 策略替换与重新计算 → 回送拒绝期 → 重算未处理期金额 → Event/save → 消息/DVH/Varsel/通知 → Kafka。

### 5. 分支与流程

\`\`\`yaml
branch: 补贴计算更新
flow:
  - step: 1
    action: 验证指导员访问、协议状态、三种措施及四项非空
    externalEffects:
      - Axsys、ABAC
    asyncEffects:
      - Poao 对比任务
  - step: 2
    action: 创建 ENDRE_TILSKUDDSBEREGNING 新版本，替换四项费率/工资并按具体措施策略重新计算派生金额
    stateChanges:
      - "当前 AvtaleInnhold：旧版本 -> 新版本（versjon + 1）"
      - "manedslonn/feriepengesats/arbeidsgiveravgift/otpSats：旧值未知 -> 请求值"
      - "feriepengerBelop/otpBelop/arbeidsgiveravgiftBelop/sumLonnsutgifter/sumLonnstilskudd/manedslonn100pst：旧值未知 -> 重算值"
      - "降低日期及降低后补贴：旧值未知 -> 措施策略重算值"
  - step: 3
    action: 复制活动拒绝期为未处理，并重算所有 UBEHANDLET期金额
    stateChanges:
      - "活动 AVSLÅTT期：旧实例停用并创建 UBEHANDLET"
      - "UBEHANDLET TilskuddPeriode.beløp：旧值未知 -> 重算值"
      - "ikrafttredelsestidspunkt/sistEndret：旧值未知 -> 当前时间"
  - step: 4
    action: 保存并产生计算修改消息、Varsel、已签订时的 DVH及通知
    externalEffects:
      - NotifikasjonService 调用
    asyncEffects:
      - 提交后协议/DVH Kafka Future 不等待
outcome: SUCCESS
---
branch: 类型、状态或输入失败
flow:
  - step: 1
    action: 创建新版本前拒绝
    onFailure:
      outcome: FAILURE
outcome: FAILURE
\`\`\`

### 6. 状态与数据影响汇总

持久化新内容版本、四输入、所有派生金额、未处理补贴期金额及时间字段；可能新增未处理期，并创建事件衍生记录。

### 7. 跨服务与异步关系

Axsys/ABAC/Poao、同步通知服务和提交后协议/DVH Kafka。计算本身完全本地。

### 8. 失败与部分成功

本地事务回滚计算与记录；通知远端、权限与消息提交不可回滚/不等待。多个 Kafka topic可能部分成功。

### 9. 组装 Behavior 时需要人工决定的事项

- 专项接口不验证 OTP范围是否为有意差异。
- 只重算 UBEHANDLET期，其他状态金额保持不变的业务边界。

### 10. 证据范围与置信度

已追踪策略计算、补贴期流和监听器；外部/异步最终一致性未知，标记 \`NEEDS_REVIEW\`。

### 11. 对象状态事实

```yaml
objectStateFacts:
  - objectType: AvtaleInnhold
    instances:
      - { instanceRole: previousAvtaleInnhold, identity: { input: path.avtaleId, binding: 调用前当前内容 ID }, stateTransitions: [], observations: [作为历史版本保留] }
      - instanceRole: newAvtaleInnhold
        identity: { input: previousAvtaleInnhold 与 body, binding: 新 UUID AvtaleInnhold.id }
        stateTransitions:
          - stateDimension: persistenceLifecycle
            sourceMapping: { fields: [AvtaleInnhold.id], interpretation: 新内容版本存在性 }
            trigger: { branch: 补贴计算输入校验通过, step: 2 }
            from: { kind: EXACT, state: NON_EXISTENT }
            to: { kind: EXACT, state: EXISTING }
            guards: [工资补贴措施, 指导员已批准, 四项计算输入非空]
            outcome: SUCCESS
            transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }
            asyncBoundary: SYNCHRONOUS_LOCAL_THEN_AFTER_COMMIT_KAFKA
            evidence:
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java, lines: 554-562, fact: 事务内变更补贴计算并保存 }
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 1164-1183, fact: 创建 ENDRE_TILSKUDDSBEREGNING 新版本并替换当前版本 }
        dataMutations:
          - { field: 计算输入、派生金额与生效/更新时间, change: 重算并写入, reasonNotState: 金额和时间不是独立状态 }
  - objectType: TilskuddPeriode
    instances:
      - instanceRole: previousRejectedTilskuddsperiode
        identity: { input: path.avtaleId, binding: 活动 AVSLÅTT 旧期 }
        stateTransitions:
          - { stateDimension: activeStatus, sourceMapping: { fields: [aktiv], interpretation: true=ACTIVE，false=INACTIVE }, trigger: { branch: 金额变更回送决定人, step: 3 }, from: { kind: EXACT, state: ACTIVE }, to: { kind: EXACT, state: INACTIVE }, guards: [status == AVSLÅTT], outcome: SUCCESS, transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }, asyncBoundary: SYNCHRONOUS_LOCAL, evidence: [{ path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 885-897, fact: 先回送拒绝期，再更新所有 UBEHANDLET 金额 }] }
      - instanceRole: newUnprocessedTilskuddsperiode
        identity: { input: previousRejectedTilskuddsperiode, binding: 新 UUID }
        stateTransitions:
          - { stateDimension: persistenceLifecycle, sourceMapping: { fields: [id], interpretation: 记录存在性 }, trigger: { branch: 存在活动拒绝期, step: 3 }, from: { kind: EXACT, state: NON_EXISTENT }, to: { kind: EXACT, state: EXISTING }, guards: [previousRejectedTilskuddsperiode 存在], outcome: SUCCESS, transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }, asyncBoundary: SYNCHRONOUS_LOCAL, evidence: [{ path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/TilskuddPeriode.java, lines: 74-86, fact: 创建 active UBEHANDLET 新实例 }] }
        dataMutations:
          - { field: TilskuddPeriode.beløp, change: 按新计算结果重算, reasonNotState: 金额不是独立状态 }
```

## POST /avtaler/{avtaleId}/endre-tilskuddsberegning-dry-run

### 1. 基本信息

- Endpoint ID：\`avtale-controller-endretilskuddsberegningdryrun\`
- Handler：\`AvtaleController.endreTilskuddsberegningDryRun\`
- 源码入口：\`src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java:566-576\`
- 类型：\`MIXED\`
- 分析状态：\`NEEDS_REVIEW\`

### 2. 实际作用

在加载对象上模拟真实补贴计算修改：创建新内容版本、重算派生金额并调整未处理补贴期，然后返回模拟协议；Controller 不显式保存或发布已注册事件。

### 3. 输入与前置检查

固定指导员权限、类型、已批准、未注销/中断及四项非空 guard 与真实接口相同。无事务、save或并发头。

### 4. 公共执行链

\`endreTilskuddsberegningDryRun\` → 指导员/Axsys → Repository/ABAC/Poao → 同一领域计算方法 → 返回内存 Avtale。

### 5. 分支与流程

\`\`\`yaml
branch: dry-run 计算成功
flow:
  - step: 1
    action: 完成权限和业务 guard
    externalEffects:
      - Axsys、ABAC
    asyncEffects:
      - Poao 对比任务
  - step: 2
    action: 在内存创建新版本、替换四输入、重算派生金额，复制拒绝期并重算 UBEHANDLET金额
    stateChanges:
      - "内存内容版本、计算字段和补贴期集合：旧状态 -> 模拟修改状态"
  - step: 3
    action: 返回模拟协议，不显式 save或发布事件
outcome: SUCCESS
---
branch: 校验失败
flow:
  - step: 1
    action: 抛出访问、状态、类型或输入异常
    onFailure:
      outcome: FAILURE
outcome: FAILURE
\`\`\`

### 6. 状态与数据影响汇总

只能证明内存对象图改变；无显式数据库、通知、DVH或Kafka效果。权限外部读取与Poao后台任务仍发生。

### 7. 跨服务与异步关系

Axsys/ABAC和未等待Poao；无save，注册事件不会由该Handler显式发布。

### 8. 失败与部分成功

无本地事务。运行时实体管理是否flush不能由源码确定；外部权限和后台任务不受模拟失败影响。

### 9. 组装 Behavior 时需要人工决定的事项

- dry-run 对受管实体的实际隔离。
- 专项计算缺少OTP范围校验的契约。

### 10. 证据范围与置信度

已追踪与真实接口相同的计算链并确认无save。实体生命周期和后台任务不确定，标记 \`NEEDS_REVIEW\`。

### 11. 对象状态事实

```yaml
objectStateFacts: []
observations:
  - { objectType: Avtale, instanceRole: targetAvtalePreview, identity: { input: path.avtaleId, binding: Avtale.id }, reason: 只在内存对象图重算 }
  - { objectType: AvtaleInnhold, instanceRole: newAvtaleInnholdPreview, reason: 新版本和金额不持久化 }
  - { objectType: TilskuddPeriode, instanceRole: recalculatedTilskuddsperiodePreview, reason: 停用/复制/金额变化仅存在于本次对象图 }
transaction: { boundary: NONE, committedBeforeHttpSuccess: false, rollbackOnLocalFailure: false }
asyncBoundary: SYNCHRONOUS_PREVIEW_WITH_OPTIONAL_POAO_COMPARISON
evidence:
  - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java, lines: 565-575, fact: 调用真实计算领域方法后直接返回，无事务/save }
```

## POST /avtaler/{avtaleId}/send-tilbake-til-beslutter

### 1. 基本信息

- Endpoint ID：\`avtale-controller-sendtilbaketilbeslutter\`
- Handler：\`AvtaleController.sendTilbakeTilBeslutter\`
- 源码入口：\`src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java:578-586\`
- 类型：\`MIXED\`
- 分析状态：\`NEEDS_REVIEW\`

### 2. 实际作用

由有权指导员把协议中每个活动的已拒绝补贴期停用，并基于其创建新的未处理版本，使其可再次交给决定人处理。没有符合条件的补贴期时仍成功保存且不改变业务数据。

### 3. 输入与前置检查

- 仅协议 UUID；固定 AAD指导员身份。
- 协议必须存在，Axsys身份及对协议参与人的 ABAC 写权限必须通过，软删除协议也会被 \`sjekkTilgang\` 拒绝。
- 协议不得注销或中断。无措施类型、协议批准状态或并发时间戳 guard。

### 4. 公共执行链

\`sendTilbakeTilBeslutter\`（事务）→ 指导员/Axsys → Repository → ABAC/Poao → \`Avtale.sendTilbakeTilBeslutter\` → Stream筛选活动 AVSLÅTT → \`deaktiverOgLagNyUbehandlet\` → 加入集合 → save。

### 5. 分支与流程

\`\`\`yaml
branch: 存在活动已拒绝补贴期
flow:
  - step: 1
    action: 验证指导员对协议的访问权及协议未注销/中断
    externalEffects:
      - Axsys、ABAC
    asyncEffects:
      - Poao 授权对比任务
  - step: 2
    action: 对每个 active=true 且 status=AVSLÅTT 的补贴期停用旧实例并创建同内容的 UBEHANDLET实例
    stateChanges:
      - "旧 TilskuddPeriode.active：true -> false"
      - "新 TilskuddPeriode：不存在 -> UBEHANDLET"
  - step: 3
    action: 保存协议
outcome: SUCCESS
---
branch: 无活动已拒绝补贴期
flow:
  - step: 1
    action: 通过相同访问和状态检查
  - step: 2
    action: 保存未发生业务字段变化的协议并正常返回
outcome: SUCCESS
\`\`\`

### 6. 状态与数据影响汇总

只持久化补贴期 active状态和新未处理实例；领域方法未注册事件，因此源码未证明产生 Varsel、AvtaleMelding、DVH或Kafka。

### 7. 跨服务与异步关系

Axsys/ABAC用于权限，Poao在单线程Executor中异步比较授权结果；无业务消息或通知。

### 8. 失败与部分成功

事务内异常回滚补贴期变化。Axsys/ABAC调用和已提交Poao任务不可回滚；Poao失败仅记日志。

### 9. 组装 Behavior 时需要人工决定的事项

- 无符合期时是否应返回显式结果，当前为无内容成功。
- 无领域事件是否意味着下游不应获知重新送审。

### 10. 证据范围与置信度

已追踪Stream筛选、复制和save。权限缓存及Poao线程完成语义不确定，标记 \`NEEDS_REVIEW\`。

### 11. 对象状态事实

```yaml
objectStateFacts:
  - objectType: TilskuddPeriode
    instances:
      - instanceRole: previousRejectedTilskuddsperiode
        identity: { input: path.avtaleId, binding: 目标协议中每个 aktiv=true 且 status=AVSLÅTT 的实例 }
        stateTransitions:
          - stateDimension: activeStatus
            sourceMapping: { fields: [TilskuddPeriode.aktiv], interpretation: true=ACTIVE，false=INACTIVE }
            trigger: { branch: 退回决定人, step: 2 }
            from: { kind: EXACT, state: ACTIVE }
            to: { kind: EXACT, state: INACTIVE }
            guards: [status == AVSLÅTT]
            outcome: SUCCESS
            transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }
            asyncBoundary: SYNCHRONOUS_LOCAL
            evidence:
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java, lines: 578-585, fact: 事务内加载目标协议、调用退回并保存 }
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 891-897, fact: 只筛选活动 AVSLÅTT 期并复制 }
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/TilskuddPeriode.java, lines: 74-86, fact: 旧实例明确 aktiv=false }
      - instanceRole: newUnprocessedTilskuddsperiode
        identity: { input: previousRejectedTilskuddsperiode, binding: 新 UUID TilskuddPeriode.id }
        stateTransitions:
          - { stateDimension: persistenceLifecycle, sourceMapping: { fields: [TilskuddPeriode.id], interpretation: 记录存在性 }, trigger: { branch: 每个活动拒绝期复制, step: 2 }, from: { kind: EXACT, state: NON_EXISTENT }, to: { kind: EXACT, state: EXISTING }, guards: [previousRejectedTilskuddsperiode 存在], outcome: SUCCESS, transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }, asyncBoundary: SYNCHRONOUS_LOCAL, evidence: [{ path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/TilskuddPeriode.java, lines: 74-86, fact: 新实例为 active=true、status=UBEHANDLET }] }
observations:
  - { objectType: Avtale, instanceRole: targetAvtale, reason: 作为聚合根保存集合变化，本身生命周期不变 }
```

## POST /avtaler/{avtaleId}/godkjenn-paa-vegne-av

路由别名：\`/avtaler/{avtaleId}/godkjenn-paa-vegne-av-deltaker\`

### 1. 基本信息

- Endpoint ID：\`avtale-controller-godkjennpavegneav\`
- Handler：\`AvtaleController.godkjennPaVegneAv\`
- 源码入口：\`src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java:588-598\`
- 类型：\`MIXED\`
- 分析状态：\`NEEDS_REVIEW\`

### 2. 实际作用

由指导员同时记录“指导员批准”和“代参与人批准”，保存代批原因及当前指导员身份。对不需决定人的措施，此操作还直接签订协议；两个声明的路由别名执行完全相同逻辑。

### 3. 输入与前置检查

- UUID和 \`GodkjentPaVegneGrunn\`；至少一个代批原因必须被选中。
- 指导员经 Axsys/ABAC；PDL确认非严格保密，非暑期措施还需 Arena 跟进资格。
- 协议不得注销/中断，必填内容与补贴计算齐全，已分配指导员。
- 参与人尚未批准、雇主已经批准、指导员尚未批准；导师措施须已签保密声明；执行年龄限制。

### 4. 公共执行链

Controller事务 → 指导员/Axsys → Repository/ABAC/Poao → PDL/Arena → 领域批准guard → 写入代批字段 → 可选 \`AvtaleInngått\` → save → 事件监听器/通知 → 提交后Kafka。

### 5. 分支与流程

\`\`\`yaml
branch: 代参与人批准且仍待决定
when:
  - 措施为 SOMMERJOBB、VARIG_LONNSTILSKUDD 或 MIDLERTIDIG_LONNSTILSKUDD
flow:
  - step: 1
    action: 完成指导员权限、PDL/Arena及业务顺序校验
    externalEffects:
      - Axsys、ABAC、PDL；非暑期措施调用Veilarb Arena
    asyncEffects:
      - Poao授权对比任务
  - step: 2
    action: 同时记录参与人和指导员批准、代批标志/原因、指导员ident、生效时间和sistEndret
    stateChanges:
      - "godkjentAvDeltaker：空 -> 当前时间"
      - "godkjentAvVeileder：空 -> 当前时间"
      - "godkjentPaVegneAv：false -> true"
      - "godkjentPaVegneGrunn：空 -> 请求原因"
      - "godkjentAvNavIdent/ikrafttredelsestidspunkt/sistEndret：旧值未知 -> 当前值"
  - step: 3
    action: 保存并创建代批协议消息、指导员Varsel、Sporingslogg及完成通知任务
    externalEffects:
      - NotifikasjonService 完成已有任务
    asyncEffects:
      - 提交后协议事件Kafka Future不等待
outcome: SUCCESS
---
branch: 代参与人批准并签订协议
when:
  - 措施不属于三种需决定措施
flow:
  - step: 1
    action: 写入相同批准字段并额外设置avtaleInngått
    stateChanges:
      - "AvtaleInnhold.avtaleInngått：空 -> 当前时间"
    asyncEffects:
      - 注册 GodkjentPaVegneAvDeltaker 与 AvtaleInngått
  - step: 2
    action: 保存协议消息、DVH消息、提醒、追踪、SMS和通知记录
    externalEffects:
      - NotifikasjonService 完成任务并发送签订消息
    asyncEffects:
      - 提交后协议/DVH及参与方SMS Kafka Future不等待
outcome: SUCCESS
---
branch: 任一guard失败
flow:
  - step: 1
    action: 保存前抛出权限、隐私、状态、顺序、年龄、导师声明或原因异常
    onFailure:
      outcome: FAILURE
outcome: FAILURE
\`\`\`

### 6. 状态与数据影响汇总

持久化参与人/指导员批准、代批字段及可能的签订时间；同步创建消息、Varsel、Sporingslogg、通知，签订分支另有DVH/SMS。

### 7. 跨服务与异步关系

Axsys/ABAC/Poao、PDL、Veilarb Arena、通知服务和提交后Kafka。两条路由只是同一Handler别名，不重复形成Endpoint。

### 8. 失败与部分成功

本地事务回滚字段和记录；通知远端、SMS send、权限调用与Poao不可回滚。提交后多Kafka可部分成功，HTTP不可观察。

### 9. 组装 Behavior 时需要人工决定的事项

- 两个路由别名的兼容期限。
- 非需决定措施由此直接签订的人工边界。
- 外部通知/消息补偿。

### 10. 证据范围与置信度

已追踪别名、全部guard、签订分支和监听器；外部/异步最终一致性未知，标记 \`NEEDS_REVIEW\`。

### 11. 对象状态事实

```yaml
objectStateFacts:
  - objectType: AvtaleInnhold
    instances:
      - instanceRole: currentAvtaleInnhold
        identity: { input: path.avtaleId, binding: Avtale.gjeldendeInnhold.id }
        stateTransitions:
          - { stateDimension: participantApproval, sourceMapping: { fields: [godkjentAvDeltaker], interpretation: null=UNAPPROVED，非 null=APPROVED }, trigger: { branch: 两个路由别名共同的代参与人批准, step: 2 }, from: { kind: EXACT, state: UNAPPROVED }, to: { kind: EXACT, state: APPROVED }, guards: [雇主已批准, 参与人和指导员未批准, 代批原因有效], outcome: SUCCESS, transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }, asyncBoundary: SYNCHRONOUS_LOCAL_WITH_EXTERNAL_LISTENERS, evidence: [{ path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java, lines: 588-597, fact: 两个路由别名进入同一事务 Handler }, { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 444-481, fact: 校验前态后写参与人、指导员批准及代批字段 }] }
          - { stateDimension: advisorApproval, sourceMapping: { fields: [godkjentAvVeileder], interpretation: null=UNAPPROVED，非 null=APPROVED }, trigger: { branch: 同时代指导员与参与人批准, step: 2 }, from: { kind: EXACT, state: UNAPPROVED }, to: { kind: EXACT, state: APPROVED }, guards: [指导员此前未批准], outcome: SUCCESS, transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }, asyncBoundary: SYNCHRONOUS_LOCAL_WITH_EXTERNAL_LISTENERS, evidence: [{ path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 469-481, fact: 同一实例写指导员和参与人批准时间 }] }
          - { stateDimension: agreementLifecycle, sourceMapping: { fields: [avtaleInngått], interpretation: null=UNSIGNED，非 null=SIGNED }, trigger: { branch: 措施无需决定人, step: 3 }, from: { kind: EXACT, state: UNSIGNED }, to: { kind: EXACT, state: SIGNED }, guards: [skalBesluttes() == false], outcome: SUCCESS, transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }, asyncBoundary: SYNCHRONOUS_LOCAL_THEN_AFTER_COMMIT_KAFKA, evidence: [{ path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 477-480, fact: 非决定措施设置 avtaleInngått }] }
        dataMutations:
          - { field: godkjentPaVegneAv、原因、批准人和时间, change: 写代批数据, reasonNotState: 原因、操作人和审计时间不是独立状态 }
observations:
  - { objectType: Godkjenning, instanceRole: participantProxyApprovalRecord, reason: 代批事实存储在当前 AvtaleInnhold 字段中，不创建独立 Godkjenning 实体 }
asyncContinuations:
  - { possibleObjectEffects: [协议/DVH/SMS 消息可能在提交后完成], httpGuarantee: HTTP 成功不证明外部消息送达 }
```

## POST /avtaler/{avtaleId}/godkjenn-paa-vegne-av-arbeidsgiver

### 1. 基本信息

- Endpoint ID：\`avtale-controller-godkjennpavegneavarbeidsgiver\`
- Handler：\`AvtaleController.godkjennPaVegneAvArbeidsgiver\`
- 源码入口：\`src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java:600-610\`
- 类型：\`MIXED\`
- 分析状态：\`NEEDS_REVIEW\`

### 2. 实际作用

由指导员为雇主代批，并同时记录指导员批准。仅三种需决定的工资补贴/暑期措施允许此操作，因此本Endpoint不会在该步骤签订协议，后续仍由决定人处理补贴期。

### 3. 输入与前置检查

- UUID和至少选择一项的雇主代批原因。
- 指导员Axsys/ABAC、PDL严格保密检查和非暑期措施Arena资格检查。
- 仅 SOMMERJOBB、MIDLERTIDIG_LONNSTILSKUDD、VARIG_LONNSTILSKUDD。
- 雇主尚未批准、参与人已批准、指导员尚未批准；协议完整、未注销/中断并通过暑期年龄guard。

### 4. 公共执行链

Controller事务 → 权限/PDL/Arena → 领域guard → 写指导员与雇主批准/代批字段 → save → 协议消息/Varsel/追踪/通知 → 提交后Kafka。

### 5. 分支与流程

\`\`\`yaml
branch: 代雇主批准
flow:
  - step: 1
    action: 完成外部权限、隐私、跟进资格和批准顺序校验
    externalEffects:
      - Axsys、ABAC、PDL、适用时Veilarb Arena
    asyncEffects:
      - Poao对比任务
  - step: 2
    action: 写入雇主和指导员批准、雇主代批标志/原因、指导员ident、生效时间及sistEndret
    stateChanges:
      - "godkjentAvArbeidsgiver/godkjentAvVeileder：空 -> 当前时间"
      - "godkjentPaVegneAvArbeidsgiver：false -> true"
      - "godkjentPaVegneAvArbeidsgiverGrunn：空 -> 请求原因"
      - "godkjentAvNavIdent/ikrafttredelsestidspunkt/sistEndret：旧值未知 -> 当前值"
  - step: 3
    action: 保存并创建代雇主协议消息、指导员Varsel、Sporingslogg和通知任务完成效果
    externalEffects:
      - NotifikasjonService 调用
    asyncEffects:
      - 提交后协议事件Kafka Future不等待
outcome: SUCCESS
---
branch: guard失败
flow:
  - step: 1
    action: 因措施、批准顺序、年龄、原因、权限或外部资格失败
    onFailure:
      outcome: FAILURE
outcome: FAILURE
\`\`\`

### 6. 状态与数据影响汇总

更新两方批准及雇主代批字段，不设置 \`avtaleInngått\`；创建消息、Varsel、追踪和通知记录。

### 7. 跨服务与异步关系

Axsys/ABAC/Poao、PDL、Arena、通知服务及提交后协议Kafka。

### 8. 失败与部分成功

本地事务可回滚；远端通知成功、权限查询、Poao及提交后消息不可回滚或不等待。

### 9. 组装 Behavior 时需要人工决定的事项

- 此批准完成后协议是否对外视为“已批准”仍取决于决定人后续流程。
- 外部系统幂等/补偿。

### 10. 证据范围与置信度

已追踪类型和顺序guard、字段及监听器。外部/异步语义未知，标记 \`NEEDS_REVIEW\`。

### 11. 对象状态事实

```yaml
objectStateFacts:
  - objectType: AvtaleInnhold
    instances:
      - instanceRole: currentAvtaleInnhold
        identity: { input: path.avtaleId, binding: Avtale.gjeldendeInnhold.id }
        stateTransitions:
          - { stateDimension: employerApproval, sourceMapping: { fields: [godkjentAvArbeidsgiver], interpretation: null=UNAPPROVED，非 null=APPROVED }, trigger: { branch: 代雇主批准, step: 2 }, from: { kind: EXACT, state: UNAPPROVED }, to: { kind: EXACT, state: APPROVED }, guards: [措施必须由决定人处理, 参与人已批准, 雇主和指导员未批准, 原因有效], outcome: SUCCESS, transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }, asyncBoundary: SYNCHRONOUS_LOCAL_WITH_EXTERNAL_LISTENERS, evidence: [{ path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java, lines: 600-609, fact: 事务内调用代雇主批准并保存 }, { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 484-514, fact: 校验后写雇主和指导员批准及代批字段；允许类型均需决定人，故不签订 }] }
          - { stateDimension: advisorApproval, sourceMapping: { fields: [godkjentAvVeileder], interpretation: null=UNAPPROVED，非 null=APPROVED }, trigger: { branch: 同时代指导员和雇主批准, step: 2 }, from: { kind: EXACT, state: UNAPPROVED }, to: { kind: EXACT, state: APPROVED }, guards: [指导员此前未批准], outcome: SUCCESS, transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }, asyncBoundary: SYNCHRONOUS_LOCAL_WITH_EXTERNAL_LISTENERS, evidence: [{ path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 503-514, fact: 同一实例写两方批准时间 }] }
        dataMutations:
          - { field: 雇主代批标志、原因、批准人和生效时间, change: 写请求与操作者数据, reasonNotState: 普通审计数据 }
observations:
  - { objectType: Godkjenning, instanceRole: employerProxyApprovalRecord, reason: 存储在 AvtaleInnhold 字段，不创建独立实体 }
```

## POST /avtaler/{avtaleId}/godkjenn-paa-vegne-av-deltaker-og-arbeidsgiver

### 1. 基本信息

- Endpoint ID：\`avtale-controller-godkjennpavegneavdeltakerogarbeidsgiver\`
- Handler：\`AvtaleController.godkjennPaVegneAvDeltakerOgArbeidsgiver\`
- 源码入口：\`src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java:612-622\`
- 类型：\`MIXED\`
- 分析状态：\`NEEDS_REVIEW\`

### 2. 实际作用

由指导员一次性记录参与人、雇主和指导员三方批准，并分别保存参与人和雇主代批原因。仅适用于三种需决定的措施，因而不会在本步骤设置协议签订时间。

### 3. 输入与前置检查

- UUID和含两组原因的请求；两组各自必须至少选择一项。
- 指导员Axsys/ABAC、PDL严格保密和适用的Arena资格检查。
- 仅三种工资补贴/暑期措施；三方当前都不得已批准；协议完整、未注销/中断，暑期年龄符合。

### 4. 公共执行链

Controller事务 → 权限/PDL/Arena → 三方/原因guard → 写三方批准与两组代批 → save → 消息/Varsel/追踪/通知 → Kafka。

### 5. 分支与流程

\`\`\`yaml
branch: 三方一次性批准
flow:
  - step: 1
    action: 完成权限、隐私、措施、三方未批准、年龄和两组原因校验
    externalEffects:
      - Axsys、ABAC、PDL、适用时Veilarb Arena
    asyncEffects:
      - Poao对比任务
  - step: 2
    action: 同时写入三方批准时间、两种代批标志/原因、指导员ident、生效时间和sistEndret
    stateChanges:
      - "三方批准时间：空 -> 当前时间"
      - "godkjentPaVegneAv/godkjentPaVegneAvArbeidsgiver：false -> true"
      - "两组代批原因：空 -> 请求值"
      - "godkjentAvNavIdent/ikrafttredelsestidspunkt/sistEndret：旧值未知 -> 当前值"
  - step: 3
    action: 保存并创建组合代批协议消息、指导员Varsel、Sporingslogg和通知完成效果
    externalEffects:
      - NotifikasjonService 调用
    asyncEffects:
      - 提交后协议事件Kafka Future不等待
outcome: SUCCESS
---
branch: guard失败
flow:
  - step: 1
    action: 保存前拒绝
    onFailure:
      outcome: FAILURE
outcome: FAILURE
\`\`\`

### 6. 状态与数据影响汇总

持久化三方批准与两套代批字段，不设置签订时间；新增消息、Varsel、追踪和通知记录。

### 7. 跨服务与异步关系

与其他指导员代批相同的Axsys/ABAC/Poao、PDL、Arena、通知和提交后Kafka。

### 8. 失败与部分成功

本地事务回滚；外部调用与不等待消息可能保留或部分成功。

### 9. 组装 Behavior 时需要人工决定的事项

- 三方同时批准但仍待决定的状态如何在人工边界表达。
- 两组原因的下游使用和消息幂等。

### 10. 证据范围与置信度

已追踪组合请求、全部字段及事件，外部/异步一致性未知，标记 \`NEEDS_REVIEW\`。

### 11. 对象状态事实

```yaml
objectStateFacts:
  - objectType: AvtaleInnhold
    instances:
      - instanceRole: currentAvtaleInnhold
        identity: { input: path.avtaleId, binding: Avtale.gjeldendeInnhold.id }
        stateTransitions:
          - { stateDimension: participantApproval, sourceMapping: { fields: [godkjentAvDeltaker], interpretation: null=UNAPPROVED，非 null=APPROVED }, trigger: { branch: 同时代参与人与雇主批准, step: 2 }, from: { kind: EXACT, state: UNAPPROVED }, to: { kind: EXACT, state: APPROVED }, guards: [措施需决定人, 三方此前均未批准, 两套原因有效], outcome: SUCCESS, transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }, asyncBoundary: SYNCHRONOUS_LOCAL_WITH_EXTERNAL_LISTENERS, evidence: [{ path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java, lines: 612-621, fact: 事务内执行组合代批并保存 }, { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 517-552, fact: 校验后写三方批准和两套代批字段；允许类型均需决定人，故不签订 }] }
          - { stateDimension: employerApproval, sourceMapping: { fields: [godkjentAvArbeidsgiver], interpretation: null=UNAPPROVED，非 null=APPROVED }, trigger: { branch: 组合代批, step: 2 }, from: { kind: EXACT, state: UNAPPROVED }, to: { kind: EXACT, state: APPROVED }, guards: [雇主此前未批准], outcome: SUCCESS, transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }, asyncBoundary: SYNCHRONOUS_LOCAL_WITH_EXTERNAL_LISTENERS, evidence: [{ path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 538-552, fact: 同一实例写三方批准 }] }
          - { stateDimension: advisorApproval, sourceMapping: { fields: [godkjentAvVeileder], interpretation: null=UNAPPROVED，非 null=APPROVED }, trigger: { branch: 组合代批, step: 2 }, from: { kind: EXACT, state: UNAPPROVED }, to: { kind: EXACT, state: APPROVED }, guards: [指导员此前未批准], outcome: SUCCESS, transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }, asyncBoundary: SYNCHRONOUS_LOCAL_WITH_EXTERNAL_LISTENERS, evidence: [{ path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 538-552, fact: 同一实例写三方批准 }] }
        dataMutations:
          - { field: 两套代批标志/原因、批准人和生效时间, change: 写请求与操作者数据, reasonNotState: 普通审计数据 }
observations:
  - { objectType: Godkjenning, instanceRole: combinedProxyApprovalRecord, reason: 组合代批存储在当前 AvtaleInnhold，不创建独立实体 }
```

## POST /avtaler/{avtaleId}/annuller

### 1. 基本信息

- Endpoint ID：\`avtale-controller-annuller\`
- Handler：\`AvtaleController.annuller\`
- 源码入口：\`src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java:624-635\`
- 类型：\`MIXED\`
- 分析状态：\`NEEDS_REVIEW\`

### 2. 实际作用

注销指定协议，删除未处理补贴期、注销可注销的已批准补贴期，记录注销时间/原因；未分配协议会同时分配给当前指导员。原因精确为 \`Feilregistrering\` 时还标记为误登记。

### 3. 输入与前置检查

- UUID、必填 \`If-Unmodified-Since\` 和注销原因。
- 固定指导员身份会查询Axsys，但此链未调用 \`sjekkTilgang\`/ABAC；只校验请求时间未过期。
- 协议必须存在、尚未注销/中断，且不得包含已支付或退款已批准的补贴期。
- 源码未校验注销原因非空。

### 4. 公共执行链

Controller事务 → 指导员/Axsys → Repository → 时间戳/付款/状态guard → 补贴期循环 → 注销字段 → 可选分配/误登记 → \`AnnullertAvVeileder\` → save → 消息/DVH/Varsel/通知 → 提交后Kafka。

### 5. 分支与流程

\`\`\`yaml
branch: 注销普通或已分配协议
flow:
  - step: 1
    action: 建立指导员身份并验证时间戳、付款与协议状态；不执行目标协议ABAC
    externalEffects:
      - Axsys GET或缓存
  - step: 2
    action: 删除所有UBEHANDLET期；对GODKJENT期执行注销（refusjonStatus=UTGÅTT时保持原状态且不发注销事件）
    stateChanges:
      - "UBEHANDLET TilskuddPeriode：已存在 -> 已删除"
      - "可注销 GODKJENT TilskuddPeriode.status：GODKJENT -> ANNULLERT"
  - step: 3
    action: 写入注销时间/原因并更新sistEndret
    stateChanges:
      - "Avtale.annullertTidspunkt：空 -> 当前时间"
      - "Avtale.annullertGrunn：旧值未知 -> 请求值"
      - "Avtale.sistEndret：旧时间 -> 当前时间"
  - step: 4
    when:
      - 原因等于 Feilregistrering
    action: 标记误登记
    stateChanges:
      - "Avtale.feilregistrert：false -> true"
  - step: 5
    action: 保存并创建注销协议消息、Varsel、已签订时DVH及软删除通知
    externalEffects:
      - NotifikasjonService 软删除通知
    asyncEffects:
      - 提交后协议/DVH及补贴期注销Kafka Future不等待
outcome: SUCCESS
---
branch: 注销未分配协议
when:
  - 原 veilederNavIdent 为空
flow:
  - step: 1
    action: 执行相同注销
  - step: 2
    action: 把当前指导员写为协议指导员
    stateChanges:
      - "Avtale.veilederNavIdent：空 -> 当前指导员"
outcome: SUCCESS
---
branch: 付款、状态或时间戳guard失败
flow:
  - step: 1
    action: 保存前拒绝
    onFailure:
      outcome: FAILURE
outcome: FAILURE
\`\`\`

### 6. 状态与数据影响汇总

事务内修改协议注销/误登记/指导员字段与补贴期，新增协议消息、Varsel、可适用DVH和通知记录。UTGÅTT退款的已批准期可保留GODKJENT状态。

### 7. 跨服务与异步关系

只用Axsys建立身份，未对目标协议ABAC。通知服务可同步远端软删除；提交后协议/DVH/补贴期Kafka均不等待。

### 8. 失败与部分成功

本地事务失败回滚；通知远端成功不可回滚。多个提交后消息可部分成功。缺失协议级访问检查是源码事实，权限意图需复核。

### 9. 组装 Behavior 时需要人工决定的事项

- 任一有效指导员按UUID注销的权限边界。
- 空原因和UTGÅTT已批准期保留的业务含义。
- 通知/消息补偿。

### 10. 证据范围与置信度

已追踪时间戳、补贴期循环、字段和监听器；权限意图与外部/异步一致性不确定，标记 \`NEEDS_REVIEW\`。

### 11. 对象状态事实

```yaml
objectStateFacts:
  - objectType: Avtale
    instances:
      - instanceRole: targetAvtale
        identity: { input: path.avtaleId, binding: Avtale.id }
        stateTransitions:
          - stateDimension: lifecycleStatus
            sourceMapping: { fields: [Avtale.annullertTidspunkt, Avtale.avbrutt], interpretation: annullertTidspunkt!=null 表示 ANNULLERT；avbrutt=true 表示 AVBRUTT }
            trigger: { branch: 指导员注销协议, step: 2 }
            from: { kind: PREDICATE, expression: annullertTidspunkt == null and avbrutt == false }
            to: { kind: EXACT, state: ANNULLERT }
            continuity: CONSTRAINT_BASED
            guards: [不存在已支付或已批准退款补贴期, 协议未注销/中断, If-Unmodified-Since 未过期]
            outcome: SUCCESS
            transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }
            asyncBoundary: SYNCHRONOUS_LOCAL_THEN_AFTER_COMMIT_KAFKA
            evidence:
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java, lines: 624-634, fact: 事务内按 path ID 注销并保存 }
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 623-637, fact: 校验前态后写 annullertTidspunkt/原因并注册事件 }
        dataMutations:
          - { field: annullertGrunn、feilregistrert、veilederNavIdent、sistEndret, change: 按分支写入, reasonNotState: 原因、操作者和更新时间为普通数据；feilregistrert 是独立标志但本接口只按原因初始化 }
  - objectType: TilskuddPeriode
    instances:
      - instanceRole: removedUnprocessedTilskuddsperiode
        identity: { input: path.avtaleId, binding: targetAvtale 中 status=UBEHANDLET 的旧期 }
        stateTransitions:
          - { stateDimension: persistenceLifecycle, sourceMapping: { fields: [Avtale.tilskuddPeriode membership], interpretation: orphanRemoval 集合成员关系 }, trigger: { branch: 注销协议清理补贴期, step: 2 }, from: { kind: EXACT, state: EXISTING }, to: { kind: EXACT, state: DELETED }, guards: [status == UBEHANDLET], outcome: SUCCESS, transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }, asyncBoundary: SYNCHRONOUS_LOCAL, evidence: [{ path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 97-101, fact: orphanRemoval=true }, { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 853-861, fact: 注销时移除 UBEHANDLET 期 }] }
      - instanceRole: cancelledApprovedTilskuddsperiode
        identity: { input: path.avtaleId, binding: targetAvtale 中 status=GODKJENT 的旧期 }
        stateTransitions:
          - { stateDimension: decisionStatus, sourceMapping: { fields: [TilskuddPeriode.status], interpretation: enum 状态 }, trigger: { branch: 注销协议清理已批准期, step: 2 }, from: { kind: EXACT, state: GODKJENT }, to: { kind: EXACT, state: ANNULLERT }, guards: [refusjonStatus != UTGÅTT], outcome: SUCCESS, transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }, asyncBoundary: SYNCHRONOUS_LOCAL_THEN_AFTER_COMMIT_KAFKA, evidence: [{ path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 853-861, fact: GODKJENT 期调用注销 }, { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 680-687, fact: 非 UTGÅTT 期写 ANNULLERT；UTGÅTT 保留 GODKJENT }] }
asyncContinuations:
  - { possibleObjectEffects: [协议/DVH/补贴期取消消息提交后发送], httpGuarantee: HTTP 成功不证明 Kafka 送达 }
```

## POST /avtaler/{avtaleId}/slettemerk

### 1. 基本信息

- Endpoint ID：\`avtale-controller-slettemerk\`
- Handler：\`AvtaleController.slettemerk\`
- 源码入口：\`src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java:637-644\`
- 类型：\`MIXED\`
- 分析状态：\`NEEDS_REVIEW\`

### 2. 实际作用

把协议标记为软删除，使后续公共访问检查拒绝该协议；仅配置白名单中的指导员可执行。事件还会请求软删除该协议的雇主通知。

### 3. 输入与前置检查

- UUID；固定指导员身份。
- 协议存在且当前指导员通过ABAC访问检查。
- 当前NAV ident必须出现在运行配置 \`tiltaksgjennomforing.slettemerking.tilgang.ident\` 中。
- 无协议状态、并发头或“已软删除”重复guard。

### 4. 公共执行链

Controller事务 → 指导员/Axsys → Repository → ABAC/Poao → 配置白名单 → \`Avtale.slettemerk\` → save → \`AvtaleSlettemerket\`监听器 → 通知软删除。

### 5. 分支与流程

\`\`\`yaml
branch: 白名单指导员软删除
flow:
  - step: 1
    action: 验证协议访问和指导员配置白名单
    externalEffects:
      - Axsys、ABAC
    asyncEffects:
      - Poao对比任务
  - step: 2
    action: 设置软删除标志并注册事件
    stateChanges:
      - "Avtale.slettemerket：旧值未知 -> true"
  - step: 3
    action: 保存协议；配置开启时调用通知服务软删除该协议通知
    externalEffects:
      - NotifikasjonService.softDeleteNotifikasjoner
outcome: SUCCESS
---
branch: 非白名单或无协议访问
flow:
  - step: 1
    action: 保存前拒绝
    onFailure:
      outcome: FAILURE
      exception: IkkeAdminTilgangException 或 TilgangskontrollException
outcome: FAILURE
\`\`\`

### 6. 状态与数据影响汇总

只修改 \`slettemerket\`；领域方法不更新 \`sistEndret\`。源码只发现指标和通知监听器，不创建AvtaleMelding、Varsel或Sporingslogg。

### 7. 跨服务与异步关系

Axsys/ABAC/Poao用于权限；通知功能开启时同步远端软删除。无该事件Kafka producer证据。

### 8. 失败与部分成功

本地保存失败会回滚标志，但此前通知远端若成功不能回滚；Poao任务独立。重复调用仍可再次触发通知事件。

### 9. 组装 Behavior 时需要人工决定的事项

- 运行时白名单实际内容。
- 重复软删除的幂等/通知副作用。
- 通知成功而本地失败的补偿。

### 10. 证据范围与置信度

已追踪白名单、标志和监听器。配置值、通知一致性和后台任务未知，标记 \`NEEDS_REVIEW\`。

### 11. 对象状态事实

```yaml
objectStateFacts:
  - objectType: Avtale
    instances:
      - instanceRole: targetAvtale
        identity: { input: path.avtaleId, binding: Avtale.id }
        stateTransitions:
          - stateDimension: softDeleteStatus
            sourceMapping: { fields: [Avtale.slettemerket], interpretation: false=ACTIVE，true=SOFT_DELETED }
            trigger: { branch: 白名单指导员执行软删除, step: 2 }
            from: { kind: SET, states: [ACTIVE, SOFT_DELETED] }
            to: { kind: EXACT, state: SOFT_DELETED }
            continuity: CONSTRAINT_BASED
            guards: [指导员对协议有访问权, 指导员在 slettemerkeProperties.ident 白名单]
            outcome: SUCCESS
            transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }
            asyncBoundary: SYNCHRONOUS_LOCAL_WITH_NOTIFICATION_LISTENER
            evidence:
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java, lines: 637-643, fact: 事务内加载、软删除并保存 }
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Veileder.java, lines: 400-406, fact: 访问和白名单 guard }
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 815-817, fact: 将 slettemerket 设为 true；不物理删除记录 }
        dataMutations: []
observations:
  - { objectType: Varsel, instanceRole: existingVarselSet, reason: 未创建本地 Varsel；监听器只可能处理外部通知 }
```

## POST /avtaler/{avtaleId}/del-med-avtalepart

### 1. 基本信息

- Endpoint ID：\`avtale-controller-delavtalemedavtalepart\`
- Handler：\`AvtaleController.delAvtaleMedAvtalepart\`
- 源码入口：\`src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java:646-653\`
- 类型：\`MIXED\`
- 分析状态：\`NEEDS_REVIEW\`

### 2. 实际作用

按请求角色把协议分享通知发送给雇主、参与人或导师，并保存相应提醒/追踪记录；请求VEILEDER时领域验证其电话但监听器不发送SMS，请求BESLUTTER会因无对应电话分支失败。

### 3. 输入与前置检查

- UUID及请求体中的单个 \`Avtalerolle\`。
- 固定指导员身份只加载Axsys；此链未对目标协议调用 \`sjekkTilgang\`/ABAC。
- 协议不得注销/中断；目标角色对应的协议电话必须通过移动号码校验。
- 电话选择支持 DELTAKER、ARBEIDSGIVER、VEILEDER、MENTOR；其他角色抛 \`IllegalArgumentException\`。

### 4. 公共执行链

Controller事务 → 指导员/Axsys → Repository → \`Avtale.delMedAvtalepart\` → 电话guard/事件 → save → 按角色Varsel/追踪/SMS监听器。

### 5. 分支与流程

\`\`\`yaml
branch: 分享给雇主、参与人或导师
flow:
  - step: 1
    action: 建立指导员身份并读取协议，不执行目标协议ABAC
    externalEffects:
      - Axsys GET或缓存
  - step: 2
    action: 验证协议状态和目标电话，注册分享事件
  - step: 3
    action: 保存目标方/指导员Varsel、Sporingslogg和SMS记录
    stateChanges:
      - "Varsel/Sporingslogg/Sms：不存在 -> 已创建"
    asyncEffects:
      - SmsProducer向TILTAK_SMS发送，Future不等待
outcome: SUCCESS
---
branch: 请求VEILEDER
flow:
  - step: 1
    action: 验证指导员电话并注册事件
  - step: 2
    action: 现有Varsel、Sporingslogg和SMS监听器均无VEILEDER分支，因此无这些持久化/发送效果
outcome: SUCCESS
---
branch: 无效电话、决定人角色或协议状态无效
flow:
  - step: 1
    action: 在事件/save前失败
    onFailure:
      outcome: FAILURE
      exception: UGYLDIG_TLF、IllegalArgumentException或协议状态异常
outcome: FAILURE
\`\`\`

### 6. 状态与数据影响汇总

协议业务字段不变。三种外部参与方分支新增Varsel、Sporingslogg和Sms；VEILEDER分支仅经历协议save，未发现监听器业务记录。

### 7. 跨服务与异步关系

Axsys仅建立身份；未ABAC。SMS Kafka发送不等待且失败只记日志。无AvtaleMelding/DVH/通知服务处理此事件。

### 8. 失败与部分成功

本地事务失败可回滚Sms等记录，但已提交Kafka send不能回滚。Kafka发送可能成功后事务失败，或本地提交后发送失败。缺失协议访问检查需人工复核。

### 9. 组装 Behavior 时需要人工决定的事项

- 是否只应允许三种外部参与方；VEILEDER当前静默无通知。
- 未执行协议ABAC的权限意图。
- SMS幂等与补偿。

### 10. 证据范围与置信度

已追踪角色switch、电话guard和监听器。权限意图与Kafka完成语义未知，标记 \`NEEDS_REVIEW\`。

### 11. 对象状态事实

```yaml
objectStateFacts:
  - objectType: Varsel
    instances:
      - instanceRole: createdShareVarselSet
        identity: { input: path.avtaleId 与 body Avtalerolle, binding: Varsel.avtaleId 与 mottaker }
        stateTransitions:
          - stateDimension: persistenceLifecycle
            sourceMapping: { fields: [Varsel.id], interpretation: 记录存在性 }
            trigger: { branch: body 角色为 ARBEIDSGIVER/DELTAKER/MENTOR, step: 2 }
            from: { kind: EXACT, state: NON_EXISTENT }
            to: { kind: EXACT, state: EXISTING }
            guards: [目标角色电话号码有效]
            outcome: SUCCESS
            transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }
            asyncBoundary: SYNCHRONOUS_LOCAL_THEN_ASYNC_SMS_KAFKA
            evidence:
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java, lines: 646-652, fact: 事务内对目标协议注册分享事件并保存 }
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 211-219, fact: 校验目标角色电话后注册分享事件，协议业务字段不变 }
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/varsel/LagVarselFraAvtaleHendelser.java, lines: 28-39, fact: 三个外部参与方分支各自创建并保存 Varsel }
  - objectType: Sms
    instances:
      - instanceRole: createdShareSms
        identity: { input: path.avtaleId 与 body Avtalerolle, binding: Sms.avtaleId 与目标电话 }
        stateTransitions:
          - { stateDimension: persistenceLifecycle, sourceMapping: { fields: [Sms.id], interpretation: 记录存在性 }, trigger: { branch: body 角色为 ARBEIDSGIVER/DELTAKER/MENTOR, step: 2 }, from: { kind: EXACT, state: NON_EXISTENT }, to: { kind: EXACT, state: EXISTING }, guards: [目标电话有效], outcome: SUCCESS, transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }, asyncBoundary: SYNCHRONOUS_LOCAL_THEN_ASYNC_KAFKA, evidence: [{ path: src/main/java/no/nav/tag/tiltaksgjennomforing/varsel/LagSmsFraAvtaleHendelse.java, lines: 20-26, fact: 三个外部参与方分支创建对应 SMS }, { path: src/main/java/no/nav/tag/tiltaksgjennomforing/varsel/LagSmsFraAvtaleHendelse.java, lines: 121-124, fact: 保存 SMS 后提交 Kafka send }] }
observations:
  - { objectType: Avtale, instanceRole: targetAvtale, reason: 只用于校验和事件上下文，协议业务字段不变；VEILEDER 分支不会创建 Varsel/Sms }
asyncContinuations:
  - { sourceObject: createdShareSms, possibleObjectEffects: [SMS 外部发送], httpGuarantee: HTTP 成功不证明 Kafka/下游发送完成 }
```

## PUT /avtaler/{avtaleId}/overta

### 1. 基本信息

- Endpoint ID：\`avtale-controller-settnyveilederpaavtale\`
- Handler：\`AvtaleController.settNyVeilederPåAvtale\`
- 源码入口：\`src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java:655-663\`
- 类型：\`MIXED\`
- 分析状态：\`NEEDS_REVIEW\`

### 2. 实际作用

让当前有权指导员接管协议：必要时先从Arena补齐跟进状态，再把协议指导员改为当前用户并重算工资补贴。原协议未分配时还生成补贴期并记录“已分配”；已有其他指导员时记录“新指导员”事件。

### 3. 输入与前置检查

- UUID；固定指导员身份，无并发头。
- 协议存在。若尚无任何跟进状态，先调用Arena并按措施校验；这一调用发生在协议ABAC之前。
- 随后当前指导员必须通过协议ABAC，且不能已经是协议指导员；协议不得注销/中断。

### 4. 公共执行链

Controller事务 → 指导员/Axsys → Repository → 可选Arena补齐 → \`Veileder.overtaAvtale\` → ABAC/Poao → 更换指导员/重算 → 分配或替换事件 → save → 监听器。

### 5. 分支与流程

\`\`\`yaml
branch: 接管未分配协议
when:
  - 原 veilederNavIdent 为空
flow:
  - step: 1
    action: 必要时从Arena写入跟进单位、资格组和分组，随后执行ABAC
    externalEffects:
      - Axsys、可选Veilarb Arena、ABAC
    asyncEffects:
      - Poao对比任务
  - step: 2
    action: 写入当前指导员并重新计算工资补贴派生字段
    stateChanges:
      - "Avtale.veilederNavIdent：空 -> 当前指导员"
      - "工资补贴派生字段：旧值未知 -> 重算值"
      - "Avtale.sistEndret：旧时间 -> 当前时间"
  - step: 3
    action: 删除旧未处理/Arena期并在字段齐全时生成新补贴期，注册“雇主创建协议已分配”
    stateChanges:
      - "旧 UBEHANDLET/BEHANDLET_I_ARENA期：已存在 -> 已删除"
      - "新 TilskuddPeriode：不存在 -> 已创建（字段齐全时）"
  - step: 4
    action: 保存全参与方Varsel和Sporingslogg
outcome: SUCCESS
---
branch: 接管其他指导员的协议
when:
  - 原 veilederNavIdent 非空且不同于当前用户
flow:
  - step: 1
    action: 写入当前指导员、重算并注册AvtaleNyVeileder
    stateChanges:
      - "Avtale.veilederNavIdent：旧指导员 -> 当前指导员"
      - "工资补贴派生字段/sistEndret：旧值未知 -> 重算值/当前时间"
  - step: 2
    action: 保存NY_VEILEDER AvtaleMelding、全参与方Varsel和Sporingslogg
    asyncEffects:
      - 提交后普通/compact协议事件Kafka Future不等待
outcome: SUCCESS
---
branch: 已是指导员、无权或协议状态无效
flow:
  - step: 1
    action: 在最终保存前拒绝；Arena查询/内存赋值可能已发生
    onFailure:
      outcome: FAILURE
      retainedEffects:
        - Arena/Axsys/ABAC调用及Poao任务
outcome: FAILURE
\`\`\`

### 6. 状态与数据影响汇总

持久化指导员、跟进状态、重算字段、时间和可能重建的补贴期。未分配分支新增Varsel/追踪；替换分支还新增AvtaleMelding并在提交后Kafka。

### 7. 跨服务与异步关系

Axsys、可选Arena、ABAC/Poao；替换分支提交后发送协议Kafka。未发现接管事件的通知服务、SMS或DVH处理。

### 8. 失败与部分成功

事务回滚本地赋值，但Arena查询在ABAC前已发生且不能回滚；Poao任务独立。替换分支Kafka提交后失败不影响接管成功。

### 9. 组装 Behavior 时需要人工决定的事项

- 在授权前查询Arena的隐私/调用边界。
- 未分配和已分配接管产生不同下游事件是否需分别建模。
- 无并发控制。

### 10. 证据范围与置信度

已追踪可选Arena、授权顺序、两个事件分支和补贴期重建。外部缓存、后台任务及Kafka语义未知，标记 \`NEEDS_REVIEW\`。

### 11. 对象状态事实

```yaml
objectStateFacts:
  - objectType: Avtale
    instances:
      - instanceRole: targetAvtale
        identity: { input: path.avtaleId, binding: Avtale.id }
        stateTransitions:
          - stateDimension: assignmentStatus
            sourceMapping: { fields: [Avtale.veilederNavIdent], interpretation: null=UNASSIGNED；等于当前指导员=ASSIGNED_TO_CALLER；其他非 null=ASSIGNED_TO_OTHER }
            trigger: { branch: 当前指导员接管协议, step: 3 }
            from: { kind: SET, states: [UNASSIGNED, ASSIGNED_TO_OTHER] }
            to: { kind: EXACT, state: ASSIGNED_TO_CALLER }
            continuity: CONSTRAINT_BASED
            guards: [访问检查通过, 当前指导员不是已有负责人, 协议未注销/中断]
            outcome: SUCCESS
            transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }
            asyncBoundary: SYNCHRONOUS_LOCAL_THEN_AFTER_COMMIT_KAFKA
            evidence:
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java, lines: 655-662, fact: 事务内刷新跟进状态、接管并保存 }
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Veileder.java, lines: 264-269, fact: 拒绝当前指导员重复接管并调用领域方法 }
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 647-658, fact: 将 veilederNavIdent 写为当前指导员；按原值为空/非空选择事件 }
        dataMutations:
          - { field: 跟进状态、派生补贴金额与 sistEndret, change: 外部刷新并重算, reasonNotState: 普通资料/金额/更新时间 }
  - objectType: TilskuddPeriode
    instances:
      - instanceRole: newCalculatedTilskuddsperiode
        identity: { input: targetAvtale 日期与金额, binding: 新 UUID TilskuddPeriode.id }
        stateTransitions:
          - { stateDimension: persistenceLifecycle, sourceMapping: { fields: [id], interpretation: 记录存在性 }, trigger: { branch: 原协议 UNASSIGNED, step: 4 }, from: { kind: EXACT, state: NON_EXISTENT }, to: { kind: EXACT, state: EXISTING }, guards: [旧 veilederNavIdent == null, 重建输入齐全], outcome: SUCCESS, transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }, asyncBoundary: SYNCHRONOUS_LOCAL, evidence: [{ path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 647-655, fact: 原未分配分支调用 nyeTilskuddsperioder }, { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 935-956, fact: 删除旧可编辑期并创建新期 }] }
asyncContinuations:
  - { possibleObjectEffects: [负责人替换分支协议消息提交后发送], httpGuarantee: HTTP 成功不证明 Kafka 送达 }
```

## POST /avtaler/{avtaleId}/juster-arena-migreringsdato

### 1. 基本信息

- Endpoint ID：\`avtale-controller-justerarenamigreringsdato\`
- Handler：\`AvtaleController.justerArenaMigreringsdato\`
- 源码入口：\`src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java:665-689\`
- 类型：\`MIXED\`
- 分析状态：\`NEEDS_REVIEW\`

### 2. 实际作用

为尚未签订的协议按指定 Arena迁移日期清理并重建补贴期：迁移日前的重建期标记为 \`BEHANDLET_I_ARENA\`，之后为未处理。无论是否满足重建条件，都会创建或更新关联的 \`ArenaRyddeAvtale.migreringsdato\`。

### 3. 输入与前置检查

- UUID和 \`migreringsdato\`；固定指导员身份。
- 协议必须存在、尚未签订，并通过指导员对参与人的ABAC访问检查。
- 只有起止日、工资补贴总额、比例、雇主税、月薪和OTP齐全，且协议未注销/中断时才重建补贴期；否则领域方法返回false但Controller忽略该返回值。
- 无措施类型、日期非空、并发时间戳或迁移日期范围的显式guard。

### 4. 公共执行链

Controller事务 → 指导员/Axsys → Repository → 未签订guard → ABAC/Poao → \`nyeTilskuddsperioderEtterMigreringFraArena(date,false)\` → ArenaRyddeAvtale查找并新增/更新 → Avtale save → 可选补贴期注销Kafka。

### 5. 分支与流程

\`\`\`yaml
branch: 满足补贴期重建条件
flow:
  - step: 1
    action: 验证未签订、指导员访问及计算字段完整
    externalEffects:
      - Axsys、ABAC
    asyncEffects:
      - Poao对比任务
  - step: 2
    action: 删除UBEHANDLET和BEHANDLET_I_ARENA旧期；对GODKJENT期按退款状态处理
    stateChanges:
      - "旧 UBEHANDLET/BEHANDLET_I_ARENA TilskuddPeriode：已存在 -> 已删除"
      - "可注销 GODKJENT.status：GODKJENT -> ANNULLERT"
    asyncEffects:
      - 每个实际注销期注册TilskuddsperiodeAnnullert
  - step: 3
    action: 按协议日期重算补贴期，迁移日前结束的期设为BEHANDLET_I_ARENA，设置流水号后全部加入
    stateChanges:
      - "新 TilskuddPeriode：不存在 -> BEHANDLET_I_ARENA或UBEHANDLET"
  - step: 4
    action: 创建或更新ArenaRyddeAvtale迁移日期并保存协议
    stateChanges:
      - "ArenaRyddeAvtale：不存在 -> 已创建，或 migreringsdato：旧值未知 -> 请求日期"
    asyncEffects:
      - 提交后每个注销期向TILSKUDDSPERIODE_ANNULLERT发送，Future不等待
outcome: SUCCESS
---
branch: 不满足重建条件
flow:
  - step: 1
    action: 不修改补贴期，领域返回false但Controller继续
  - step: 2
    action: 仍创建或更新ArenaRyddeAvtale迁移日期并保存协议
    stateChanges:
      - "ArenaRyddeAvtale.migreringsdato：旧值未知 -> 请求日期"
outcome: SUCCESS
---
branch: 已签订或无权
flow:
  - step: 1
    action: 在迁移记录更新前拒绝
    onFailure:
      outcome: FAILURE
outcome: FAILURE
\`\`\`

### 6. 状态与数据影响汇总

可能批量删除、注销并新建补贴期；总会upsert ArenaRyddeAvtale日期。领域方法不更新Avtale.sistEndret，也未注册迁移主事件；只有实际补贴期注销产生消息。

### 7. 跨服务与异步关系

Axsys/ABAC/Poao用于权限。Kafka启用时，事务提交后逐个发送补贴期注销消息，Future均不等待。

### 8. 失败与部分成功

本地事务覆盖协议、迁移记录和补贴期。Poao任务不可回滚；提交后多条Kafka可能仅部分成功。退款为SENDT_KRAV/UTBETALT的已批准期只记录错误并保留；其他非预期状态也保留。

### 9. 组装 Behavior 时需要人工决定的事项

- 重建失败仍保存迁移日期是否为预期。
- null/异常迁移日期及保留的已付款/未知状态补贴期。
- 多消息部分送达的修复机制。

### 10. 证据范围与置信度

已追踪完整循环、upsert和Kafka producer。异步最终送达与异常数据运行结果需人工复核，标记 \`NEEDS_REVIEW\`。

### 11. 对象状态事实

```yaml
objectStateFacts:
  - objectType: ArenaRyddeAvtale
    instances:
      - instanceRole: newArenaRyddeAvtale
        identity: { input: path.avtaleId, binding: ArenaRyddeAvtale.avtale.id }
        stateTransitions:
          - { stateDimension: persistenceLifecycle, sourceMapping: { fields: [ArenaRyddeAvtale.avtale], interpretation: 记录存在性 }, trigger: { branch: 目标协议尚无清理标记, step: 3 }, from: { kind: EXACT, state: NON_EXISTENT }, to: { kind: EXACT, state: EXISTING }, guards: [findByAvtale 返回空], outcome: SUCCESS, transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }, asyncBoundary: SYNCHRONOUS_LOCAL, evidence: [{ path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java, lines: 675-681, fact: 不存在分支创建并保存绑定目标协议的清理标记 }] }
      - instanceRole: existingArenaRyddeAvtale
        identity: { input: path.avtaleId, binding: ArenaRyddeAvtale.avtale.id }
        stateTransitions: []
        dataMutations:
          - { field: ArenaRyddeAvtale.migreringsdato, change: 更新为 body.migreringsdato, reasonNotState: 日期不是独立状态 }
        evidence:
          - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java, lines: 682-685, fact: 已存在分支更新迁移日期并保存同一实例 }
  - objectType: TilskuddPeriode
    instances:
      - instanceRole: removedRebuildPeriod
        identity: { input: path.avtaleId, binding: UBEHANDLET/BEHANDLET_I_ARENA 旧期 }
        stateTransitions:
          - { stateDimension: persistenceLifecycle, sourceMapping: { fields: [集合成员关系], interpretation: orphanRemoval }, trigger: { branch: 允许重建, step: 2 }, from: { kind: EXACT, state: EXISTING }, to: { kind: EXACT, state: DELETED }, guards: ["status in [UBEHANDLET, BEHANDLET_I_ARENA]"], outcome: SUCCESS, transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }, asyncBoundary: SYNCHRONOUS_LOCAL, evidence: [{ path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 97-101, fact: orphanRemoval=true }, { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 988-1006, fact: 删除两类旧期并按条件注销 GODKJENT 期 }] }
      - instanceRole: newMigratedTilskuddsperiode
        identity: { input: body.migreringsdato 与协议日期范围, binding: 新 UUID }
        stateTransitions:
          - { stateDimension: persistenceLifecycle, sourceMapping: { fields: [id], interpretation: 记录存在性 }, trigger: { branch: 允许重建, step: 2 }, from: { kind: EXACT, state: NON_EXISTENT }, to: { kind: EXACT, state: EXISTING }, guards: [协议未签订且重建输入齐全], outcome: SUCCESS, transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }, asyncBoundary: SYNCHRONOUS_LOCAL, evidence: [{ path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java, lines: 665-687, fact: 事务内重建、upsert 清理标记并保存协议 }, { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 1008-1019, fact: 新期按迁移日设 BEHANDLET_I_ARENA 或默认 UBEHANDLET }] }
observations:
  - { objectType: Avtale, instanceRole: targetAvtale, reason: 聚合根保存补贴期变化；自身生命周期不变 }
asyncContinuations:
  - { possibleObjectEffects: [被注销批准期的取消消息], httpGuarantee: HTTP 成功不证明 Kafka 送达 }
```

## POST /avtaler/{avtaleId}/juster-arena-migreringsdato/dry-run

### 1. 基本信息

- Endpoint ID：\`avtale-controller-justerarenamigreringsdatodryrun\`
- Handler：\`AvtaleController.justerArenaMigreringsdatoDryRun\`
- 源码入口：\`src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java:691-698\`
- 类型：\`MIXED\`
- 分析状态：\`NEEDS_REVIEW\`

### 2. 实际作用

在加载对象上模拟迁移日重建并返回协议，但实际向领域传入 \`dryRun=false\`，所以内存中会删除/注销旧期并加入新期。它不执行真实接口的“协议尚未签订”guard，也不保存ArenaRyddeAvtale。

### 3. 输入与前置检查

- UUID、迁移日期、固定指导员和协议ABAC。
- 不要求协议未签订；重建字段条件与真实领域方法相同。
- 无事务和显式save。

### 4. 公共执行链

Controller → 指导员/Axsys → Repository → ABAC/Poao → \`nyeTilskuddsperioderEtterMigreringFraArena(date,false)\` → 返回修改后内存协议。

### 5. 分支与流程

\`\`\`yaml
branch: dry-run满足重建条件
flow:
  - step: 1
    action: 验证协议访问；不检查是否已签订
    externalEffects:
      - Axsys、ABAC
    asyncEffects:
      - Poao对比任务
  - step: 2
    action: 在内存删除/注销旧期并实际加入按迁移日期标记的新期
    stateChanges:
      - "内存补贴期集合：旧集合 -> 重建集合"
    asyncEffects:
      - 仅注册注销事件；无Repository save时不会由该Handler显式发布
  - step: 3
    action: 返回模拟协议，不写ArenaRyddeAvtale
outcome: SUCCESS
---
branch: 不满足重建条件
flow:
  - step: 1
    action: 返回原协议对象，除权限外无业务变化
outcome: SUCCESS
\`\`\`

### 6. 状态与数据影响汇总

只可证明内存补贴期变化；无显式数据库、迁移记录或Kafka效果。外部权限和Poao任务真实发生。

### 7. 跨服务与异步关系

Axsys/ABAC和未等待Poao；注册的补贴期事件因无save不由此Handler显式发布。

### 8. 失败与部分成功

无事务。传入false而非true使模拟对象发生完整加入操作；运行时实体管理是否可能flush无法静态确定。Poao任务可在HTTP后继续。

### 9. 组装 Behavior 时需要人工决定的事项

- dry-run缺少已签订guard及传入false是否为缺陷。
- 无save实体与已注册事件的运行时生命周期。

### 10. 证据范围与置信度

已追踪参数值、缺失guard及领域循环。实体flush和后台任务语义不确定，标记 \`NEEDS_REVIEW\`。

### 11. 对象状态事实

```yaml
objectStateFacts: []
observations:
  - { objectType: Avtale, instanceRole: targetAvtalePreview, identity: { input: path.avtaleId, binding: Avtale.id }, reason: 只在内存中执行迁移重建 }
  - { objectType: TilskuddPeriode, instanceRole: migratedTilskuddsperiodePreview, reason: 删除/注销/创建只发生在本次对象图，无 save }
  - { objectType: ArenaRyddeAvtale, instanceRole: existingArenaRyddeAvtale, reason: dry-run 不读取或更新清理标记 }
transaction: { boundary: NONE, committedBeforeHttpSuccess: false, rollbackOnLocalFailure: false }
asyncBoundary: SYNCHRONOUS_PREVIEW_WITH_OPTIONAL_POAO_COMPARISON
evidence:
  - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java, lines: 690-697, fact: 调用迁移重建后直接返回对象，无事务/save/upsert }
```

## POST /avtaler/{avtaleId}/godkjenn-tilskuddsperiode

### 1. 基本信息

- Endpoint ID：\`avtale-controller-godkjenntilskuddsperiode\`
- Handler：\`AvtaleController.godkjennTilskuddsperiode\`
- 源码入口：\`src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java:700-711\`
- 类型：\`MIXED\`
- 分析状态：\`NEEDS_REVIEW\`

### 2. 实际作用

由决定人批准当前可处理的补贴期，记录决定人、时间和成本单位。若协议此前尚未签订，这是决定人的首次批准，同时记录决定人协议批准并签订协议；之后发布补贴期批准消息。

### 3. 输入与前置检查

- UUID和四位单位字符串。
- 必须是具有决定人AD组的AAD用户；Axsys单位加载、协议ABAC通过。
- Norg必须找到请求单位名称，但该名称不写入补贴期，只用来确认存在。
- 协议未注销/中断且已由指导员批准；请求单位四位数字；决定人不能等于协议指导员批准ident。
- 当前期按“首个活动已拒绝 → 首个可处理 → 最后批准 → 第一活动期”选择；被批准期必须为UBEHANDLET且已到可处理日期。

### 4. 公共执行链

Controller事务 → 决定人身份/Axsys/AD组 → Repository → ABAC/Poao → Norg单位验证 → 选择当前期/重发号 → \`TilskuddPeriode.godkjenn\` → 可选决定人批准和签订 → save → Varsel/追踪/签订监听器 → 提交后Kafka。

### 5. 分支与流程

\`\`\`yaml
branch: 批准补贴期且协议已签订
flow:
  - step: 1
    action: 完成决定人、ABAC、Norg及业务guard
    externalEffects:
      - Axsys、ABAC、Norg
    asyncEffects:
      - Poao对比任务
  - step: 2
    action: 计算同流水号历史注销次数作为resendingsnummer，并批准当前UBEHANDLET期
    stateChanges:
      - "TilskuddPeriode.status：UBEHANDLET -> GODKJENT"
      - "godkjentTidspunkt：空 -> 当前时间"
      - "godkjentAvNavIdent：空 -> 当前决定人"
      - "TilskuddPeriode.enhet：旧值未知 -> 请求单位"
      - "Avtale.sistEndret：旧时间 -> 当前时间"
  - step: 3
    action: 保存指导员Varsel和Sporingslogg
    asyncEffects:
      - 提交后向TILSKUDDSPERIODE_GODKJENT发送含resendingsnummer的消息，Future不等待
outcome: SUCCESS
---
branch: 首次决定并签订协议
when:
  - 批准前 avtaleInngått 为空
flow:
  - step: 1
    action: 完成补贴期批准
  - step: 2
    action: 记录决定人协议批准并设置签订时间
    stateChanges:
      - "godkjentAvBeslutter：空 -> 当前时间"
      - "godkjentAvBeslutterNavIdent：空 -> 当前决定人"
      - "avtaleInngått：空 -> 当前时间"
    asyncEffects:
      - 注册AvtaleInngått
  - step: 3
    action: 额外创建协议消息、DVH消息、全参与方Varsel、SMS和通知记录
    externalEffects:
      - NotifikasjonService完成任务并发送签订消息
    asyncEffects:
      - 提交后协议/DVH/SMS及补贴期Kafka均不等待
outcome: SUCCESS
---
branch: 任一guard失败
flow:
  - step: 1
    action: 保存前抛出身份、权限、单位、状态、过早处理或自批异常
    onFailure:
      outcome: FAILURE
outcome: FAILURE
\`\`\`

### 6. 状态与数据影响汇总

更新当前补贴期和协议时间；首次分支还写决定人批准/签订。保存补贴期Varsel/追踪，以及签订分支的协议消息、DVH、SMS、通知。

### 7. 跨服务与异步关系

Axsys/ABAC/Poao与Norg；首次签订可能同步调用通知服务。提交后补贴期Kafka必有，首次签订另有协议/DVH/SMS消息，Future均未等待。

### 8. 失败与部分成功

本地事务内失败回滚状态；Norg/授权和通知远端不可回滚。提交后多个topic可部分成功且HTTP不可观察。生产/假Kafka监听器由属性/Profile选择。

### 9. 组装 Behavior 时需要人工决定的事项

- Norg只验证单位存在而不保存名称。
- 当前期选择优先返回已拒绝期，随后 \`godkjenn\` 会以已处理拒绝；是否要求先送回决定人。
- 多消息恢复/幂等。

### 10. 证据范围与置信度

已追踪选择算法、字段、重发号、签订和监听器。运行时producer、缓存与异步完成语义未知，标记 \`NEEDS_REVIEW\`。

### 11. 对象状态事实

```yaml
objectStateFacts:
  - objectType: TilskuddPeriode
    instances:
      - instanceRole: currentTilskuddsperiode
        identity:
          input: path.avtaleId
          binding: 目标协议的活动期中优先首个 AVSLÅTT、否则首个可处理 UBEHANDLET、否则最后 GODKJENT
        stateTransitions:
          - stateDimension: decisionStatus
            sourceMapping: { fields: [TilskuddPeriode.status], interpretation: TilskuddPeriodeStatus enum }
            trigger: { branch: 决定人批准当前可处理期, step: 2 }
            from: { kind: EXACT, state: UBEHANDLET }
            to: { kind: EXACT, state: GODKJENT }
            guards: [指导员已批准协议, 当前期达到可决定日期, 决定人不是指导员, enhet 为四位数字]
            outcome: SUCCESS
            transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }
            asyncBoundary: SYNCHRONOUS_LOCAL_THEN_AFTER_COMMIT_KAFKA
            evidence:
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java, lines: 700-709, fact: 事务内按 path ID 调用决定并保存 }
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 765-791, fact: currentTilskuddsperiode 的实例选择算法 }
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/TilskuddPeriode.java, lines: 89-121, fact: 只允许 UBEHANDLET 且到期实例，写批准字段并设 GODKJENT }
        dataMutations:
          - { field: godkjentTidspunkt、godkjentAvNavIdent、enhet, change: 写决定审计数据, reasonNotState: 审计与单位字段不是独立状态 }
  - objectType: AvtaleInnhold
    instances:
      - instanceRole: currentAvtaleInnhold
        identity: { input: path.avtaleId, binding: Avtale.gjeldendeInnhold.id }
        stateTransitions:
          - stateDimension: decisionMakerApproval
            sourceMapping: { fields: [godkjentAvBeslutter], interpretation: null=UNAPPROVED，非 null=APPROVED }
            trigger: { branch: 首次批准补贴期且协议尚未签订, step: 3 }
            from: { kind: EXACT, state: UNAPPROVED }
            to: { kind: EXACT, state: APPROVED }
            guards: [avtaleInngått == null]
            outcome: SUCCESS
            transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }
            asyncBoundary: SYNCHRONOUS_LOCAL_THEN_AFTER_COMMIT_KAFKA
            evidence:
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 695-724, fact: 首次批准期写决定人批准并调用 avtaleInngått }
          - stateDimension: agreementLifecycle
            sourceMapping: { fields: [avtaleInngått], interpretation: null=UNSIGNED，非 null=SIGNED }
            trigger: { branch: 首次补贴期批准, step: 3 }
            from: { kind: EXACT, state: UNSIGNED }
            to: { kind: EXACT, state: SIGNED }
            guards: [avtaleInngått == null]
            outcome: SUCCESS
            transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }
            asyncBoundary: SYNCHRONOUS_LOCAL_THEN_AFTER_COMMIT_KAFKA
            evidence:
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 711-718, fact: 当前期批准后若协议未签订则写决定人批准和签订时间 }
observations:
  - { objectType: Avtale, instanceRole: targetAvtale, reason: 聚合根保存期和当前内容变化；sistEndret 为普通更新时间 }
  - { objectType: Varsel, instanceRole: derivedDecisionVarsel, reason: 同步监听器创建并随本地事务回滚 }
asyncContinuations:
  - { possibleObjectEffects: [批准期消息、协议/DVH/SMS消息提交后异步发送], httpGuarantee: HTTP 成功不证明 Kafka 或 SMS 下游送达 }
```

## POST /avtaler/{avtaleId}/set-om-avtalen-kan-etterregistreres

### 1. 基本信息

- Endpoint ID：\`avtale-controller-setomavtalenkanetterregistreres\`
- Handler：\`AvtaleController.setOmAvtalenKanEtterregistreres\`
- 源码入口：\`src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java:713-722\`
- 类型：\`MIXED\`
- 分析状态：\`NEEDS_REVIEW\`

### 2. 实际作用

由决定人切换协议是否允许补录：每次调用都把当前布尔值反转，并更新时间。开启或关闭分别产生指导员提醒，返回更新后的完整协议。

### 3. 输入与前置检查

- UUID，无请求体或并发头。
- 决定人AD组、Axsys和协议ABAC必须通过。
- 协议不得注销/中断且尚未签订；无措施类型限制。

### 4. 公共执行链

Controller事务 → 决定人/Axsys/AD组 → Repository → ABAC/Poao → guard → boolean反转/事件 → save → 指导员Varsel → 返回Avtale。

### 5. 分支与流程

\`\`\`yaml
branch: 开启补录
when:
  - godkjentForEtterregistrering 原为 false
flow:
  - step: 1
    action: 验证决定人权限及协议未签订/未注销中断
    externalEffects:
      - Axsys、ABAC
    asyncEffects:
      - Poao对比任务
  - step: 2
    action: 反转标志并更新时间
    stateChanges:
      - "Avtale.godkjentForEtterregistrering：false -> true"
      - "Avtale.sistEndret：旧时间 -> 当前时间"
  - step: 3
    action: 保存 GODKJENT_FOR_ETTERREGISTRERING 指导员Varsel并返回协议
outcome: SUCCESS
---
branch: 关闭补录
when:
  - godkjentForEtterregistrering 原为 true
flow:
  - step: 1
    action: 反转标志、更新时间并保存 FJERNET_ETTERREGISTRERING 指导员Varsel
    stateChanges:
      - "Avtale.godkjentForEtterregistrering：true -> false"
      - "Avtale.sistEndret：旧时间 -> 当前时间"
outcome: SUCCESS
---
branch: 已签订或无权
flow:
  - step: 1
    action: 保存前拒绝
    onFailure:
      outcome: FAILURE
outcome: FAILURE
\`\`\`

### 6. 状态与数据影响汇总

持久化布尔标志、sistEndret和一条指导员Varsel。未发现此事件的AvtaleMelding、DVH、Sporingslogg、SMS、通知服务或Kafka处理。

### 7. 跨服务与异步关系

Axsys/ABAC和Poao授权对比；无业务消息发布。

### 8. 失败与部分成功

本地事务可回滚标志/Varsel；Poao任务和远端权限调用不可回滚。无请求期望值使重试会再次反转，源码没有幂等键。

### 9. 组装 Behavior 时需要人工决定的事项

- toggle语义在客户端重试时非幂等，是否应改为显式目标值。
- 无措施限制是否预期。

### 10. 证据范围与置信度

已追踪两种事件和监听器。权限缓存、后台任务及重试语义需人工复核，标记 \`NEEDS_REVIEW\`。

### 11. 对象状态事实

```yaml
objectStateFacts:
  - objectType: Avtale
    instances:
      - instanceRole: targetAvtale
        identity: { input: path.avtaleId, binding: Avtale.id }
        stateTransitions:
          - stateDimension: afterRegistrationPermission
            sourceMapping: { fields: [Avtale.godkjentForEtterregistrering], interpretation: false=DISABLED，true=ENABLED }
            trigger: { branch: 决定人切换补录许可, step: 2 }
            from: { kind: SET, states: [DISABLED, ENABLED] }
            to: { kind: PREDICATE, expression: godkjentForEtterregistrering == not(previous.godkjentForEtterregistrering) }
            continuity: CONSTRAINT_BASED
            guards: [决定人有访问权, 协议未注销/中断, 协议尚未签订]
            outcome: SUCCESS
            transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }
            asyncBoundary: SYNCHRONOUS_LOCAL
            evidence:
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java, lines: 713-720, fact: 事务内切换并保存目标协议 }
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Beslutter.java, lines: 59-62, fact: 决定人先检查访问权 }
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 738-749, fact: 未签订 guard 后布尔取反，并按结果注册开启/移除事件 }
        dataMutations:
          - { field: Avtale.sistEndret, change: 更新为当前时间, reasonNotState: 更新时间不是业务状态 }
observations:
  - { objectType: Varsel, instanceRole: derivedAdvisorVarsel, reason: 事件监听器创建指导员提醒并随事务回滚 }
```

## POST /avtaler/{avtaleId}/endre-kostnadssted

### 1. 基本信息

- Endpoint ID：\`avtale-controller-endrekostnadssted\`
- Handler：\`AvtaleController.endreKostnadssted\`
- 源码入口：\`src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java:724-735\`
- 类型：\`MIXED\`
- 分析状态：\`NEEDS_REVIEW\`

### 2. 实际作用

为未签订协议验证并设置新的成本单位及名称，然后重新生成尚未处理或Arena已处理的补贴期，使新期继承该成本单位。返回更新后的协议。

### 3. 输入与前置检查

- UUID和单位字符串；固定指导员身份仅从Axsys加载。
- Norg必须返回该单位名称；协议必须存在、未注销/中断且尚未签订。
- 必须至少存在一个活动的UBEHANDLET或AVSLÅTT补贴期，否则拒绝。
- 重要：\`oppdatereKostnadssted\` 未调用 \`sjekkTilgang\`，因此源码没有对目标协议执行ABAC。

### 4. 公共执行链

Controller事务 → 指导员/Axsys → Repository → Norg单位查询 → 检查可改补贴期 → 领域未签订guard → 写成本单位 → \`nyeTilskuddsperioder\` → save → 返回Avtale。

### 5. 分支与流程

\`\`\`yaml
branch: 成本单位更新
flow:
  - step: 1
    action: 建立指导员身份并从Norg查询请求单位；不执行目标协议ABAC
    externalEffects:
      - Axsys、Norg
  - step: 2
    action: 验证存在活动UBEHANDLET/AVSLÅTT期以及协议未签订/未注销中断
  - step: 3
    action: 写入当前内容的成本单位和名称
    stateChanges:
      - "AvtaleInnhold.enhetKostnadssted：旧值未知 -> 请求单位"
      - "AvtaleInnhold.enhetsnavnKostnadssted：旧值未知 -> Norg名称"
  - step: 4
    action: 删除所有UBEHANDLET/BEHANDLET_I_ARENA期；字段齐全时重算并加入带新成本单位的补贴期
    stateChanges:
      - "旧 UBEHANDLET/BEHANDLET_I_ARENA期：已存在 -> 已删除"
      - "新 TilskuddPeriode：不存在 -> 已创建"
  - step: 5
    action: 保存并返回协议
outcome: SUCCESS
---
branch: 单位、补贴期或协议状态无效
flow:
  - step: 1
    action: 抛 ENHET_FINNES_IKKE、TILSKUDDSPERIODE_ER_IKKE_SATT 或协议状态异常
    onFailure:
      outcome: FAILURE
outcome: FAILURE
\`\`\`

### 6. 状态与数据影响汇总

更新当前内容成本单位并重建部分补贴期；不更新sistEndret、不创建新内容版本，也未注册领域事件，因此无可证明消息/提醒。

### 7. 跨服务与异步关系

Axsys与Norg同步读取；无ABAC/Poao、Kafka或通知服务。

### 8. 失败与部分成功

本地事务回滚字段和补贴期；Norg查询不可回滚。缺失协议级访问检查与Norg“捕获异常后返回null”的降级使失败统一表现为单位不存在。

### 9. 组装 Behavior 时需要人工决定的事项

- 任一有效指导员按UUID修改成本单位的权限意图。
- 不更新时间/不发事件是否影响下游。
- 要求存在AVSLÅTT期但重建方法不删除AVSLÅTT旧实例的组合语义。

### 10. 证据范围与置信度

已追踪Norg、补贴期存在检查、重建和无事件事实。权限与外部失败语义需人工确认，标记 \`NEEDS_REVIEW\`。

### 11. 对象状态事实

```yaml
objectStateFacts:
  - objectType: AvtaleInnhold
    instances:
      - instanceRole: currentAvtaleInnhold
        identity: { input: path.avtaleId, binding: Avtale.gjeldendeInnhold.id }
        stateTransitions: []
        dataMutations:
          - { field: enhetKostnadssted 与 enhetsnavnKostnadssted, change: 写 body.enhet 与 Norg 返回名称, reasonNotState: 成本单位资料不是独立状态 }
        evidence:
          - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Veileder.java, lines: 470-482, fact: 从 Norg 读取单位名，要求存在可编辑补贴期后更新成本单位 }
          - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 805-812, fact: 原地修改当前内容而不创建新版本，然后重建补贴期 }
  - objectType: TilskuddPeriode
    instances:
      - instanceRole: removedEditableTilskuddsperiode
        identity: { input: path.avtaleId, binding: UBEHANDLET/BEHANDLET_I_ARENA 旧期 }
        stateTransitions:
          - { stateDimension: persistenceLifecycle, sourceMapping: { fields: [集合成员关系], interpretation: orphanRemoval }, trigger: { branch: 成本单位更新后重建, step: 3 }, from: { kind: EXACT, state: EXISTING }, to: { kind: EXACT, state: DELETED }, guards: [协议未签订, "status in [UBEHANDLET, BEHANDLET_I_ARENA]"], outcome: SUCCESS, transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }, asyncBoundary: SYNCHRONOUS_LOCAL, evidence: [{ path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 97-101, fact: orphanRemoval=true }, { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 935-956, fact: 删除旧可编辑期并创建新期 }] }
      - instanceRole: newCostCenterTilskuddsperiode
        identity: { input: currentAvtaleInnhold 日期/金额和新成本单位, binding: 新 UUID }
        stateTransitions:
          - { stateDimension: persistenceLifecycle, sourceMapping: { fields: [id], interpretation: 记录存在性 }, trigger: { branch: 重建输入齐全, step: 3 }, from: { kind: EXACT, state: NON_EXISTENT }, to: { kind: EXACT, state: EXISTING }, guards: [startDato、sluttDato、sumLonnstilskudd 非空], outcome: SUCCESS, transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }, asyncBoundary: SYNCHRONOUS_LOCAL, evidence: [{ path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 920-955, fact: 新期复制新成本单位并加入集合 }] }
observations:
  - { objectType: Avtale, instanceRole: targetAvtale, identity: { input: path.avtaleId, binding: Avtale.id }, reason: 聚合根保存内容和集合；自身生命周期不变 }
evidence:
  - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java, lines: 724-734, fact: 事务内按 path ID 更新并保存 }
```

## POST /avtaler/{avtaleId}/avslag-tilskuddsperiode

### 1. 基本信息

- Endpoint ID：\`avtale-controller-avslatilskuddsperiode\`
- Handler：\`AvtaleController.avslåTilskuddsperiode\`
- 源码入口：\`src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java:737-745\`
- 类型：\`MIXED\`
- 分析状态：\`NEEDS_REVIEW\`

### 2. 实际作用

由决定人拒绝当前可处理的未处理补贴期，记录拒绝人、时间、一个或多个原因和说明，并更新协议最后修改时间。保存后给指导员生成提醒与追踪记录。

### 3. 输入与前置检查

- UUID、非空原因集合和非空白说明。
- 决定人AD组、Axsys和协议ABAC通过。
- 协议未注销/中断且已由指导员批准；当前选择的补贴期必须为UBEHANDLET并已到处理日期。
- 源码未禁止决定人拒绝自己作为指导员批准的协议。

### 4. 公共执行链

Controller事务 → 决定人/Axsys → Repository → ABAC/Poao → 选择当前期 → \`TilskuddPeriode.avslå\` → \`TilskuddsperiodeAvslått\` → save → 指导员Varsel/追踪/指标。

### 5. 分支与流程

\`\`\`yaml
branch: 拒绝当前补贴期
flow:
  - step: 1
    action: 验证决定人、协议访问/状态、当前期可处理、原因与说明
    externalEffects:
      - Axsys、ABAC
    asyncEffects:
      - Poao对比任务
  - step: 2
    action: 写入拒绝字段和状态并更新协议时间
    stateChanges:
      - "TilskuddPeriode.status：UBEHANDLET -> AVSLÅTT"
      - "avslåttTidspunkt：空 -> 当前时间"
      - "avslåttAvNavIdent：空 -> 当前决定人"
      - "avslagsårsaker：空 -> 请求集合"
      - "avslagsforklaring：空 -> 请求说明"
      - "Avtale.sistEndret：旧时间 -> 当前时间"
  - step: 3
    action: 保存指导员Varsel和Sporingslogg
outcome: SUCCESS
---
branch: 当前期不可处理或请求无原因/说明
flow:
  - step: 1
    action: 保存前抛对应FeilkodeException
    onFailure:
      outcome: FAILURE
outcome: FAILURE
\`\`\`

### 6. 状态与数据影响汇总

持久化拒绝状态/审计字段、协议sistEndret、指导员Varsel和Sporingslogg。未发现拒绝事件的Kafka、AvtaleMelding、DVH、SMS或通知服务。

### 7. 跨服务与异步关系

Axsys/ABAC和未等待的Poao授权比对；无业务消息发布。

### 8. 失败与部分成功

本地事务回滚；权限外部调用和Poao任务不可回滚。ABAC异常按无权处理。

### 9. 组装 Behavior 时需要人工决定的事项

- 拒绝不禁止“决定人等于指导员”的差异是否预期。
- 无下游Kafka是否意味着下游只通过其他渠道获知。

### 10. 证据范围与置信度

已追踪当前期选择、全部guard/字段和监听器。权限缓存及后台线程未知，标记 \`NEEDS_REVIEW\`。

### 11. 对象状态事实

```yaml
objectStateFacts:
  - objectType: TilskuddPeriode
    instances:
      - instanceRole: currentTilskuddsperiode
        identity: { input: path.avtaleId, binding: 目标协议按 current-period 算法选出的实例 }
        stateTransitions:
          - stateDimension: decisionStatus
            sourceMapping: { fields: [TilskuddPeriode.status], interpretation: TilskuddPeriodeStatus enum }
            trigger: { branch: 决定人拒绝当前可处理期, step: 2 }
            from: { kind: EXACT, state: UBEHANDLET }
            to: { kind: EXACT, state: AVSLÅTT }
            guards: [指导员已批准协议, 当前期达到可决定日期, 拒绝原因集合非空, 解释非空]
            outcome: SUCCESS
            transaction: { boundary: LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }
            asyncBoundary: SYNCHRONOUS_LOCAL
            evidence:
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java, lines: 737-743, fact: 事务内按 path ID 拒绝并保存 }
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Avtale.java, lines: 726-735, fact: 选择当前期、调用拒绝并更新时间 }
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/TilskuddPeriode.java, lines: 89-96, fact: 只有 UBEHANDLET 且到期实例可处理 }
              - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/TilskuddPeriode.java, lines: 123-137, fact: 校验原因后写拒绝审计字段并设 AVSLÅTT }
        dataMutations:
          - { field: avslagsårsaker、avslagsforklaring、avslåttAvNavIdent、avslåttTidspunkt, change: 写请求与决定人审计数据, reasonNotState: 原因和审计字段不是独立状态 }
observations:
  - { objectType: Avtale, instanceRole: targetAvtale, reason: 只更新 sistEndret 并保存补贴期变化，协议生命周期不变 }
  - { objectType: Varsel, instanceRole: derivedRejectionVarsel, reason: 同步监听器创建指导员提醒并随事务回滚 }
```

## POST /avtaler/{avtaleId}/oppdaterOppfølgingsEnhet

### 1. 基本信息

- Endpoint ID：\`avtale-controller-oppdateroppf-lgingsenhet\`
- Handler：\`AvtaleController.oppdaterOppfølgingsEnhet\`
- 源码入口：\`src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java:747-758\`
- 类型：\`MIXED\`
- 分析状态：\`NEEDS_REVIEW\`

### 2. 实际作用

重新从权威系统刷新协议的参与人姓名、Arena跟进状态、地理单位及单位名称，并保存后返回协议。尽管路由只提到跟进单位，实际更新字段范围更广。

### 3. 输入与前置检查

- UUID；固定指导员身份。
- \`veileder.hentAvtale\` 要求协议存在、未软删除并通过ABAC。
- PDL参与人不得严格保密；Arena必须返回可用于 \`settOppfølgingsStatus\` 的响应，后续Norg地理/跟进单位查询按返回值执行。
- Handler没有 \`@Transactional\`，无并发头、协议状态guard或字段变更比较。

### 4. 公共执行链

\`oppdaterOppfølgingsEnhet\` → 指导员/Axsys → \`hentAvtale\`/ABAC/Poao → PDL姓名 → Veilarb Arena状态 → Norg地理单位/跟进名称 → \`AvtaleRepository.save\` → 返回协议。

### 5. 分支与流程

\`\`\`yaml
branch: 全部刷新成功
flow:
  - step: 1
    action: 验证指导员访问
    externalEffects:
      - Axsys、ABAC
    asyncEffects:
      - Poao对比任务
  - step: 2
    action: 从PDL获取参与人姓名并检查严格保密
    externalEffects:
      - PDL POST
    stateChanges:
      - "AvtaleInnhold.deltakerFornavn/Etternavn：旧值未知 -> PDL格式化姓名"
  - step: 3
    action: 从Arena覆盖跟进单位、资格组和分组
    externalEffects:
      - Veilarb Arena GET
    stateChanges:
      - "enhetOppfolging/kvalifiseringsgruppe/formidlingsgruppe：旧值未知 -> Arena值"
  - step: 4
    action: 根据PDL地理信息和跟进单位从Norg更新单位编号/名称
    externalEffects:
      - Norg地理单位及跟进单位GET
    stateChanges:
      - "enhetGeografisk/enhetsnavnGeografisk/enhetsnavnOppfolging：旧值未知 -> Norg值（可取得时）"
  - step: 5
    action: 显式save并返回协议
outcome: SUCCESS
---
branch: Norg跟进名称返回null
flow:
  - step: 1
    action: 保留此前字段并跳过对应名称赋值，仍保存协议
outcome: SUCCESS
---
branch: 权限、PDL、Arena或其他查询失败
flow:
  - step: 1
    action: 在最终save前整体失败
    onFailure:
      outcome: FAILURE
      retainedEffects:
        - 已完成远端查询和Poao任务
outcome: FAILURE
\`\`\`

### 6. 状态与数据影响汇总

Repository save持久化参与人姓名及多项跟进/单位字段；领域方法不更新sistEndret或注册事件，因此无可证明Varsel、消息或审计记录。

### 7. 跨服务与异步关系

同步调用Axsys、ABAC、PDL、Arena、Norg；Poao在后台对比授权。请求字段来自协议参与人FNR和外部返回的地理/单位值。

### 8. 失败与部分成功

外部调用发生在Repository save前且Controller无统一事务；任一后续失败不撤销已发生查询，但因尚未save通常无显式本地提交。Repository save自身事务失败时所有内存刷新不持久化。Poao失败不可观察。

### 9. 组装 Behavior 时需要人工决定的事项

- 路由名与实际更新参与人姓名/资格分组的边界。
- Arena返回null时 \`settOppfølgingsStatus\` 可能空指针；具体异常映射。
- 不更新时间/不发布变更事件是否影响下游一致性。

### 10. 证据范围与置信度

已追踪所有外部查询、字段赋值、save及无事件事实。缓存、外部失败语义和后台任务无法静态确定，标记 \`NEEDS_REVIEW\`。

### 11. 对象状态事实

```yaml
objectStateFacts:
  - objectType: Avtale
    instances:
      - instanceRole: targetAvtale
        identity: { input: path.avtaleId, binding: Avtale.id }
        stateTransitions: []
        dataMutations:
          - { field: enhetOppfolging、enhetGeografisk、kvalifiseringsgruppe、formidlingsgruppe, change: 由 Veilarb Arena、PDL 和 Norg 查询结果刷新, reasonNotState: 权威资料字段更新不等于协议生命周期状态转移 }
        transaction: { boundary: REPOSITORY_LOCAL_TRANSACTION, committedBeforeHttpSuccess: true, rollbackOnLocalFailure: true }
        evidence:
          - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/AvtaleController.java, lines: 746-756, fact: 按 path ID 读取授权协议、刷新字段、save 并返回 }
          - { path: src/main/java/no/nav/tag/tiltaksgjennomforing/avtale/Veileder.java, lines: 430-435, fact: 从 PDL、Arena、Norg 刷新人员与单位资料 }
  - objectType: AvtaleInnhold
    instances:
      - instanceRole: currentAvtaleInnhold
        identity: { input: targetAvtale.gjeldendeInnhold.id, binding: Avtale.gjeldendeInnhold }
        stateTransitions: []
        dataMutations:
          - { field: deltakerFornavn、deltakerEtternavn 及单位名称相关字段, change: 写权威查询值, reasonNotState: 姓名和单位资料不是独立状态 }
observations: []
externalEffects:
  - { effect: PDL、Veilarb Arena 与 Norg 只读查询, retainedOnLaterFailure: true, failureMode: 外部读取完成后本地 save 失败会保留外部读取但无远端写入 }
```
