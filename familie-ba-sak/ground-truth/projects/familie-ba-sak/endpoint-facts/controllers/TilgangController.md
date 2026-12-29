# TilgangController Endpoint Source Facts

## POST /api/tilgang

### 1. 基本信息

- Operation ID：`op.http.tilgang-controller.hent-tilgang-og-diskresjonskode`
- Handler：[TilgangController.hentTilgangOgDiskresjonskode](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/sikkerhet/TilgangController.kt:25)
- 类型：`CROSS_SERVICE`
- 分析状态：`SOURCE_TRACED`

### 2. 实际作用

把请求 ident 解析为本地/PDL Aktør，以系统凭证从 PDL 读取地址保护等级，并判断当前操作者是否可访问该 ident；将“有无访问权”和地址保护等级一并返回。访问被拒绝不是 HTTP 异常，而是响应字段 `saksbehandlerHarTilgang=false`。

### 3. 输入与前置检查

- 请求体 `TilgangRequestDTO.brukerIdent: String`；源码没有非空、格式或 Bean Validation 约束。
- 类级 Azure AD 认证；本方法没有角色检查，也不先要求对该 person 有访问权，因为它本身就是权限查询。
- ident 解析必须最终得到具有活动 fødselsnummer 的 Aktør，否则抛 `Feil`。

### 4. 公共执行链

`Controller → PersonidentService.hentAktør → 可选 PDL hentIdenter → SystemOnlyPdlRestClient.hentAdressebeskyttelse → FamilieIntegrasjonerTilgangskontrollService.sjekkTilgangTilPerson → HTTP 200`。

### 5. 分支

#### B1：ident 已在本地 Personident/AktørId

- 直接返回对应 Aktør，不调用 ident 查询；若 Aktør 没有活动 Personident 则抛 `Feil`。
- 随后仍读取地址保护和访问结果。

#### B2：ident 本地未命中

- POST PDL `${PDL_URL}/graphql` 执行 `hentIdenter`，从活动结果提取 fødselsnummer 与 AktørId。
- 因 `hentAktør` 传 `lagre=false`：完全不存在时只在内存构造 Aktør/Personident；已有 AktørId 但缺新 ident时，对实体的内存关系可能赋值，但本路径不显式 save。不能把它写成持久化更新。
- 无活动 ident 时抛 `Feil`。

#### B3：读取地址保护

- 使用 client-credentials POST PDL `/graphql`，query `hent-adressebeskyttelse`，变量为 Aktør 的活动 fødselsnummer。
- 列表第一项的 gradering 作为结果；空列表映射为 `UGRADERT`。结果受 `shortCache` 缓存。
- 证据：[SystemOnlyPdlRestClient.kt:29](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/pdl/SystemOnlyPdlRestClient.kt:29)。

#### B4：检查操作者访问权

- 系统上下文：不调用外部权限服务，直接得到 `harTilgang=true`。
- 非系统上下文：按操作者和 ident 列表查缓存；未命中时 POST `${FAMILIE_INTEGRASJONER_API_URL}/tilgang/v2/personer`，body 为单元素 ident 列表，header `Nav-Tema: BAR`。
- 无权不是异常；仍以 HTTP 200 返回 `saksbehandlerHarTilgang=false` 和 B3 的地址保护等级。
- 证据：[FamilieIntegrasjonerTilgangskontrollClient.kt:25](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/familieintegrasjoner/FamilieIntegrasjonerTilgangskontrollClient.kt:25)。

#### B5：任一解析或远程调用失败

- Controller 无 catch；异常传播，不返回部分 `TilgangDTO`。

### 6. 状态与数据影响汇总

- 明确的本地持久化：无。
- `lagre=false` 的 Aktør/Personident 构造只认定为内存效果；若 JPA 已加载实体被脏检查意外写入，当前方法无事务证据，不能认定。
- 外部调用均为读取；无 Task/Event。

### 7. 跨服务与异步关系

- PDL `/graphql`：可选 `hentIdenter` 和必需/可缓存的 `hent-adressebeskyttelse`。
- familie-integrasjoner `/tilgang/v2/personer`：非系统上下文且缓存未命中时调用，返回值直接进入 DTO。
- 无异步后续。

### 8. 失败与部分成功

- 地址保护先于访问查询；若之后权限调用失败，先前 PDL 读取已发生但无远端写效果。
- 任一失败均无成功 body，无本地事务或补偿。

### 9. 组装 Behavior 时需要人工决定的事项

- 是否将系统上下文绕过访问服务视为独立人工场景。
- 外部缓存时效与 PDL/权限结果一致性不在仓库内保证。

### 10. 证据范围与置信度

- 已追踪到 ident 解析、两个 PDL query、权限 endpoint、缓存分支和 DTO 返回。
- 未进入外部服务及缓存配置细节。
- 置信度：`HIGH`。
