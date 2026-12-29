# LoggController Endpoint Source Facts

## GET /api/logg/{behandlingId}

### 1. 基本信息

- Operation ID：`op.http.logg-controller.hent-logg-for-behandling`
- Handler：`LoggController.hentLoggForBehandling`
- 源码入口：[LoggController.kt:24](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/kjerne/logg/LoggController.kt:24)
- 类型：`READ_ONLY`
- 分析状态：`SOURCE_TRACED`

### 2. 实际作用

验证操作者可访问指定 behandling 后，返回该 behandling 的全部本地日志，按创建时间倒序、同一时间再按 id 倒序排列。日志查询失败会被转换为 HTTP bad request，而不是让原异常直接传播。

### 3. 输入与前置检查

- 路径参数 `behandlingId: Long`；类型转换失败时不会进入 handler。
- 类级 Azure AD 认证。
- `validerTilgangTilBehandling(ACCESS)`：从人员基础或 behandling 读取相关 ident、逐项审计；非系统上下文在缓存未命中时 POST familie-integrasjoner `/tilgang/v2/personer`。无权或权限调用失败发生在 `runCatching` 之外，因此不会转成“日志读取失败”的 bad request。
- 本 Endpoint 没有额外最低角色检查。

### 4. 公共执行链

```text
Controller
→ TilgangService.validerTilgangTilBehandling
→ runCatching { LoggService.hentLoggForBehandling }
→ LoggRepository.hentLoggForBehandling
→ success: HTTP 200 / failure: badRequest
```

### 5. 分支

#### B1：权限拒绝或权限检查失败

- 条件：相关 ident 任一无权，或权限链读取/外部调用抛错。
- 返回：原权限异常交由全局处理；不会进入日志 Repository。
- 影响：无业务持久化；ACCESS 审计可能已输出。

#### B2：日志查询成功且为空

- Repository JPQL：`WHERE behandlingId = :behandlingId ORDER BY opprettetTidspunkt DESC, id DESC`。
- 该查询不先验证 behandling 是否存在；不存在的 id 与“存在但无日志”均返回空列表。
- 返回：HTTP 200，成功资源 data 为 `[]`。

#### B3：日志查询成功且非空

- 返回全部匹配 `Logg`，按创建时间、id 双重倒序；Controller 不再过滤、分页或转换。
- 返回：HTTP 200 成功资源。
- 证据：[LoggService.kt:632](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/kjerne/logg/LoggService.kt:632)、[LoggRepository.kt:6](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/kjerne/logg/LoggRepository.kt:6)。

#### B4：日志 Service/Repository 抛异常

- `runCatching` 捕获 `Throwable`，fold 到 `badRequest("Henting av logg feilet", it)`。
- 返回具体 HTTP/body 由 `RessursUtils.badRequest` 定义；Controller 明确不重新抛出该读取异常。
- 无部分列表响应。

### 6. 状态与数据影响汇总

- 本地业务写入：无。
- 本地读取：访问校验所需人员/处理数据；随后读取 `Logg` 表。
- 仅副作用：ACCESS 审计记录；不等同于 `Logg` 业务表写入。
- Task/Event：无。

### 7. 跨服务与异步关系

- 非系统上下文、权限缓存未命中时调用 familie-integrasjoner `POST ${FAMILIE_INTEGRASJONER_API_URL}/tilgang/v2/personer`，body 为相关 ident，header `Nav-Tema: BAR`。
- 日志查询本身无跨服务调用、Task 或异步后续。

### 8. 失败与部分成功

- 权限失败：在捕获块外，按权限异常处理。
- Repository 失败：转换为 bad request；无持久化需要回滚。
- 查询非事务化；单条 SQL 的数据库可见性由运行时隔离级别决定，源码无进一步证据。

### 9. 组装 Behavior 时需要人工决定的事项

- 是否将访问审计与权限远程读取包含在只读边界内。
- “不存在 behandling”和“无日志”在 Repository 结果上不可区分，若业务上需区分必须人工决定是否补充其他证据。

### 10. 证据范围与置信度

- 已追踪到权限链、真实 Repository 查询、排序和异常映射。
- 未进入外部权限服务及 `badRequest` 的共享 HTTP 序列化细节。
- 置信度：`HIGH`。
