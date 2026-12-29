# InnloggetBrukerController Endpoint Source Fact Cards

## GET /innlogget-bruker

### 1. 基本信息

- Endpoint ID：`innloggetbruker-controller-hentinnloggetbruker`
- Handler：`InnloggetBrukerController.hentInnloggetBruker`
- 源码入口：`src/main/java/no/nav/tag/tiltaksgjennomforing/autorisasjon/InnloggetBrukerController.java:26-29`
- 类型：`MIXED`
- 分析状态：`NEEDS_REVIEW`

### 2. 实际作用

根据调用者选择的协议角色和 token issuer，返回前端可用的当前用户身份视图。参与者/导师只返回本人身份；雇主还返回 Altinn 组织及各组织可用措施权限；NAV 指导员/审批人还返回其可访问的 NAV 单位和审批资格。

### 3. 输入与前置检查

- Cookie `innlogget-part` 绑定为可选 `Avtalerolle`；缺失时抛出 `IKKE_VALGT_PART`。
- Controller 标注 `@Protected`，并要求 `TokenUtils` 能从已验证上下文按顺序解析 system `sub`、AAD `NAVident` 或 Level4 TokenX `pid`。
- 允许组合：
  - TokenX + `DELTAKER` 或 `MENTOR`；
  - TokenX + `ARBEIDSGIVER`；
  - AAD + `VEILEDER`；
  - AAD + `BESLUTTER`，且必须属于配置的审批人 AD 组。
- 其他 issuer/角色组合被拒绝；system issuer 没有本 Endpoint 支持的角色组合。
- AAD 指导员和审批人的 Azure `oid` 可能为 null；构造当前用户响应本身不校验该值。

### 4. 公共执行链

`InnloggetBrukerController.hentInnloggetBruker` → Cookie guard → `InnloggingService.hentInnloggetBruker` → `hentAvtalepart` 按 issuer/角色分派 → 可选的 token exchange、Altinn 或 Axsys 查询 → 具体 `Avtalepart.innloggetBruker()` → `ResponseEntity.ok`。

### 5. 分支与流程

```yaml
branch: TokenX 参与者
when:
  - issuer 为 tokenx
  - innlogget-part 为 DELTAKER
flow:
  - step: 1
    action: 从 Level4 TokenX pid 构造参与者身份
    reads:
      - tokenx.pid
  - step: 2
    action: 返回角色 DELTAKER、本人标识和 erNavAnsatt=false
outcome: SUCCESS
---
branch: TokenX 导师
when:
  - issuer 为 tokenx
  - innlogget-part 为 MENTOR
flow:
  - step: 1
    action: 从 Level4 TokenX pid 构造导师身份
  - step: 2
    action: 返回角色 MENTOR、本人标识和 erNavAnsatt=false
outcome: SUCCESS
---
branch: TokenX 雇主
when:
  - issuer 为 tokenx
  - innlogget-part 为 ARBEIDSGIVER
flow:
  - step: 1
    action: 通过 OAuth2 token exchange 生成面向 Altinn 权限代理的雇主 token
    externalEffects:
      - 调用配置的 tokenx-altinn OAuth2 客户端
  - step: 2
    action: 查询调用者可代表的全部 Altinn 组织
    externalEffects:
      - Altinn 权限代理查询；subject 来自 tokenx.pid
  - step: 3
    action: 依次按六种措施的 serviceCode/serviceEdition 查询组织权限并合并
    externalEffects:
      - 六次 Altinn 权限代理查询
    onFailure:
      outcome: FAILURE
      retainedEffects:
        - 此前已完成的远端只读查询不会回滚，但响应 Map 尚未返回
  - step: 4
    action: 返回雇主标识、Altinn 组织集合、组织到措施类型的权限映射和 erNavAnsatt=false
outcome: SUCCESS
---
branch: AAD 指导员
when:
  - issuer 为 aad
  - innlogget-part 为 VEILEDER
flow:
  - step: 1
    action: 查询或从缓存取得该 NAVident 可访问的 NAV 单位
    externalEffects:
      - "GET Axsys /api/v1/tilgang/{NAVident}?inkluderAlleEnheter=false，携带 Nav-Call-Id 和 Nav-Consumer-Id"
  - step: 2
    action: 检查 token groups 是否包含审批人 AD 组
  - step: 3
    action: 返回指导员标识、单位集合、kanVæreBeslutter 和 erNavAnsatt=true
outcome: SUCCESS
---
branch: AAD 审批人
when:
  - issuer 为 aad
  - innlogget-part 为 BESLUTTER
  - token groups 包含配置的审批人 AD 组
flow:
  - step: 1
    action: 查询或从缓存取得该 NAVident 可访问的 NAV 单位
    externalEffects:
      - "GET Axsys /api/v1/tilgang/{NAVident}?inkluderAlleEnheter=false，或命中本地 AXSYS_CACHE"
  - step: 2
    action: 返回审批人标识、单位集合和 erNavAnsatt=true
outcome: SUCCESS
---
branch: AAD 用户缺少审批组
when:
  - issuer 为 aad
  - innlogget-part 为 BESLUTTER
  - token groups 不含配置的审批人 AD 组
flow:
  - step: 1
    action: 拒绝构造审批人身份
    onFailure:
      outcome: FAILURE
      retainedEffects:
        - 无业务写入或远端调用
outcome: "HTTP 400，feilkode=MANGLER_AD_GRUPPE_BESLUTTER"
---
branch: issuer 与角色组合无效
when:
  - 不符合任一支持组合
flow:
  - step: 1
    action: 拒绝所选角色
outcome: "HTTP 400，feilkode=UGYLDIG_KOMBINASJON_AV_ISSUER_OG_ROLLE"
---
branch: 未选择角色
when:
  - innlogget-part Cookie 缺失
flow:
  - step: 1
    action: 在调用 InnloggingService 前拒绝请求
outcome: "HTTP 400，feilkode=IKKE_VALGT_PART"
```

### 6. 状态与数据影响汇总

不修改本地业务数据库。雇主分支执行 token exchange 与多次权限只读查询；NAV 分支读取 Axsys（可能命中 `AXSYS_CACHE`）。其余对象赋值只创建响应身份视图，不是持久化状态变化。

### 7. 跨服务与异步关系

- 雇主：`ArbeidsgiverTokenStrategyFactoryImpl` 创建 TokenX OAuth2 token exchange 策略；`AltinnTilgangsstyringService` 使用第三方客户端调用 Altinn 权限代理，并配置直接 Altinn fallback URL。一次“全部组织”查询后，再对六种措施分别查询。
- NAV：`AxsysService` 向生产 `https://axsys.nais.adeo.no/api/v1/tilgang/{NAVident}` GET；返回单位列表用于响应。
- Altinn 客户端仅捕获 `AltinnrettigheterProxyKlientFallbackException` 并转为 `AltinnFeilException`；Axsys 的 `RestClientException` 原样重抛。
- 没有显式事件、Kafka、Future 或手工线程。第三方客户端/缓存是否含后台刷新不由本仓库证明。

### 8. 失败与部分成功

认证或 Cookie guard 失败时没有远端调用。雇主分支为顺序多次只读调用：后续调用失败时，此前查询已发生但没有返回部分响应；无写事务可回滚。Axsys 失败原样传播。所有 `FeilkodeException` 由全局 handler 映射为 HTTP 400 和 `feilkode` Header；其他异常的 HTTP 映射由 Spring 决定。

### 9. 组装 Behavior 时需要人工决定的事项

- Axsys `@Cacheable(AXSYS_CACHE)` 的命中、新鲜度和失效时机需要运行时人工确认。
- 第三方 Altinn 客户端究竟何时使用代理与 fallback、是否重试，以及 token exchange 的幂等/缓存语义不在当前仓库源码中。
- 四种角色身份视图是否在后续人工 Behavior 中拆为独立边界。

### 10. 证据范围与置信度

已追踪 Controller、`InnloggingService`、全部角色分派、身份 DTO、TokenUtils、生产 profile 的 token factory、Altinn service 和 Axsys transport。由于 Axsys 缓存与第三方 Altinn/OAuth 客户端运行语义无法静态确定，状态为 `NEEDS_REVIEW`；本地分支和返回字段置信度高。

### 11. 对象状态事实

```yaml
objectStateFacts: []
observations:
  - objectType: InnloggetBruker
    instanceRole: responseIdentityView
    identity:
      input: cookie.innlogget-part 与认证令牌主体
      binding: 按 Avtalerolle 构造的非持久化响应对象
    reason: 当前 Endpoint 只构造登录用户身份视图，不写入本地业务数据库
  - objectType: Avtalepart
    instanceRole: selectedRole
    identity:
      input: cookie.innlogget-part
      binding: Avtalerolle
    reason: 仅用于选择身份分支和读取权限
  - objectType: Organisasjon
    instanceRole: accessibleOrganization
    identity:
      input: 认证令牌中的 FNR
      binding: Altinn 返回的组织权限
    reason: 雇主分支只从外部系统读取组织权限
  - objectType: NavEnhet
    instanceRole: accessibleNavUnit
    identity:
      input: 认证令牌中的 NAV-ident
      binding: Axsys 返回的 enheter
    reason: NAV 分支只读取单位范围
transaction:
  boundary: NONE
  committedBeforeHttpSuccess: false
  rollbackOnLocalFailure: false
asyncBoundary: SYNCHRONOUS_READ_ONLY
evidence:
  - path: src/main/java/no/nav/tag/tiltaksgjennomforing/autorisasjon/InnloggetBrukerController.java
    lines: 26-29
    fact: Handler 仅按 Cookie 角色委托身份查询并返回响应，没有 Repository 写入
```
