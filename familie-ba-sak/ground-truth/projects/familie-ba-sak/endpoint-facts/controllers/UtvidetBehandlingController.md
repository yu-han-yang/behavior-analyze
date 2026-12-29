# UtvidetBehandlingController Endpoint Source Facts

## GET /api/behandlinger/{behandlingId}

### 1. 基本信息

- Operation ID：`op.http.utvidet-behandling-controller.hent-utvidet-behandling`
- Handler：`UtvidetBehandlingController.hentUtvidetBehandling`
- 源码入口：[UtvidetBehandlingController.kt:24](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/UtvidetBehandlingController.kt:24)
- 类型：`READ_ONLY`（含权限外部读取与审计）
- 分析状态：`SOURCE_TRACED`

### 2. 实际作用

在验证操作者可以访问且至少具有 VEILEDER 角色后，读取一个 behandling 及其申请、人员、处理单位、决定、规则评估、支付和 EØS 等关联数据，组装为完整的 `RestUtvidetBehandling` 返回；不修改 behandling 业务状态。

### 3. 输入与前置检查

- 路径参数 `behandlingId: Long`；无法转换为 Long 时 handler 前失败。
- 类级 Azure AD 认证。
- 访问校验先从活动人员基础取申请人和儿童 ident；没有人员基础时回退到 behandling 的申请人。每个 ident 写 ACCESS 审计记录。非系统上下文通过带用户缓存的 familie-integrasjoner `POST /tilgang/v2/personer` 校验全部 ident；系统上下文直接允许。任一无权结果抛 `RolleTilgangskontrollFeil`。
- 随后要求最低 `VEILEDER`；角色不足抛 `RolleTilgangskontrollFeil`。
- 证据：[TilgangService.kt:64](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/sikkerhet/TilgangService.kt:64)、[FamilieIntegrasjonerTilgangskontrollClient.kt:25](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/familieintegrasjoner/FamilieIntegrasjonerTilgangskontrollClient.kt:25)。

### 4. 公共执行链

```text
Controller
→ TilgangService.validerTilgangTilBehandling
→ TilgangService.verifiserHarTilgangTilHandling(VEILEDER)
→ UtvidetBehandlingService.lagRestUtvidetBehandling
→ 多个本地 Repository/Service 读取与 DTO 转换
→ HTTP 200 Ressurs.success
```

### 5. 分支

#### B1：访问或角色拒绝

- 权限检查在业务聚合读取前执行；访问检查自身会读取人员基础或 behandling，并可能调用权限服务。
- 返回：异常交由全局异常处理；Controller 不捕获。
- 本地影响：无业务写入；审计输出可能已经产生。

#### B2：主体 behandling 或必需处理单位缺失

- `BehandlingHentOgPersisterService.hent` 无结果时按其合同抛异常。
- behandling 存在但没有 `ArbeidsfordelingPåBehandling` 时，`hentArbeidsfordelingPåBehandling` 调用 `error`；不返回部分 DTO。

#### B3：可选关联为空

- 申请基础、人员基础、规则评估、双人复核、追回、决定、等待、修正支付、修正决定等可选对象为空时映射为 null 或空列表，具体字段仍返回。
- 人员基础为空时，人员和“有支付份额的人员”为空列表；规则评估为空时 personResultater 为空列表。

#### B4：成功组装

- 读取：Behandling、活动 Søknadsgrunnlag、活动 PersonopplysningGrunnlag、Arbeidsfordeling、活动 Vedtak、活动 Vilkårsvurdering、AndelTilkjentYtelse、Totrinnskontroll、Tilbakekreving、Kompetanse、Valutakurs、UtenlandskPeriodebeløp、EndretUtbetaling、FeilutbetaltValuta、RefusjonEøs、Brevmottaker、Fødselshendelsefiltrering、SettPåVent、迁移日期、修正支付和修正决定。
- DTO 计算：包含支付期间计算、人员国籍映射及各关联对象的 REST 映射；这些转换本身不视作业务写入。
- 返回：HTTP 200，`Ressurs.success(RestUtvidetBehandling)`。
- 证据：[UtvidetBehandlingService.kt:68](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/UtvidetBehandlingService.kt:68)。

#### B5：任一读取或转换异常

- Controller 无 catch；异常中止组装并传播，不返回部分对象。
- 无事务注解；各次读取之间没有本仓库可证明的同一快照保证，并发更新时字段组合的一致性未知。

### 6. 状态与数据影响汇总

- 本地业务持久化：无。
- 读取：见 B4；全部用于访问判断或响应组装。
- 审计：访问校验逐 ident 调用 `auditLogger.log`；其落地机制不是业务实体写入。
- Task/Event：无。

### 7. 跨服务与异步关系

- 非系统上下文且缓存未命中时，familie-integrasjoner `POST ${FAMILIE_INTEGRASJONER_API_URL}/tilgang/v2/personer`，body 为 ident 列表，header `Nav-Tema: BAR`；返回值决定允许/拒绝。
- 响应组装链在所追踪方法中只读本地 Repository/Service；无 Task 或异步 Handler。

### 8. 失败与部分成功

- 权限远程调用失败、无权、角色不足、数据缺失或转换失败都会使 HTTP 请求失败。
- 没有本地业务写入可回滚；无“部分 DTO”成功响应。
- 多 Repository 读取缺乏显式事务快照，响应可能观察到并发状态的组合；源码不能进一步确认隔离级别。

### 9. 组装 Behavior 时需要人工决定的事项

- 是否把权限服务调用和审计纳入该只读业务边界。
- 是否需要把支付期间等派生计算拆为独立人工分析对象。

### 10. 证据范围与置信度

- 已追踪到权限数据来源、真实权限 endpoint、全部顶层响应读取和返回映射。
- 未进入外部权限服务、审计后端及数据库隔离配置。
- 置信度：`HIGH`。
