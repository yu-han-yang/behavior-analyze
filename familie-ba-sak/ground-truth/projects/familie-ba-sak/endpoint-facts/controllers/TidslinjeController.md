# TidslinjeController Endpoint Source Facts

## GET /api/tidslinjer/{behandlingId}

### 1. 基本信息

- Operation ID：`op.http.tidslinje-controller.hent-tidslinjer`
- Handler：[TidslinjeController.hentTidslinjer](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/kjerne/eøs/vilkårsvurdering/rest/TidslinjeController.kt:27)
- 类型：`READ_ONLY`
- 分析状态：`SOURCE_TRACED`

### 2. 实际作用

在校验访问权和 VEILEDER 角色后，把活动规则评估与活动人员基础计算成申请人及各儿童的月度规则、满足结果和适用规则体系时间线，并按儿童年龄时间线裁剪后返回。

### 3. 输入与前置检查

- 路径 `behandlingId: Long`；类级 Azure AD 认证。
- `validerTilgangTilBehandling(ACCESS)`：读取相关 ident、输出审计；非系统上下文缓存未命中时 POST familie-integrasjoner `/tilgang/v2/personer`。无权抛异常。
- 要求最低 `VEILEDER`；角色不足抛 `RolleTilgangskontrollFeil`。

### 4. 公共执行链

`Controller → TilgangService → VilkårsvurderingRepository.findByBehandlingAndAktiv → PersongrunnlagService.hentSøkerOgBarnPåBehandlingThrows → VilkårsvurderingTidslinjer → tilRestTidslinjer → HTTP 200`。

### 5. 分支

#### B1：访问或角色拒绝

- 不读取活动规则评估；异常交由全局处理。无业务写入，ACCESS 审计可能已产生。

#### B2：缺少活动规则评估或人员基础

- 活动规则评估用 `!!` 解包，缺失触发 NullPointerException；该 Endpoint 调用 `hentTidslinjerThrows`，不会像可空包装方法那样捕获。
- 人员基础读取的 throws 版本失败也直接传播；不返回空时间线。

#### B3：零个儿童

- 儿童 map 为空；“任一儿童 0–18 岁”由空时间线集合组合得到，申请人时间线仍按该空组合执行裁剪。具体空组合边界由仓库时间线实现决定，但无额外 Repository/Client 调用。

#### B4：一个或多个儿童

- 为每个儿童用活动 fødselsnummer 作为响应 map key。
- 各儿童的规则结果时间线和组合结果/规则体系时间线按其“未满 18 岁”时间线裁剪。
- 申请人规则与满足结果时间线按“任一儿童处于 0–18 岁”的合并时间线裁剪；null 时间线内容被过滤，每个期间转换为月首 `fraOgMed`、月末/无穷结束 `tilOgMed`。
- 证据：[VilkårsvurderingTidslinjeService.kt:22](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/kjerne/eøs/vilkårsvurdering/VilkårsvurderingTidslinjeService.kt:22)、[RestTidslinjer.kt:20](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/kjerne/eøs/vilkårsvurdering/rest/RestTidslinjer.kt:20)。

#### B5：重复活动 fødselsnummer 或转换异常

- `associate` 以 ident 为 key；若不同儿童产生同一活动 ident，后项覆盖前项，源码无显式冲突校验。
- 时间线构造/裁剪/DTO 转换任一异常直接传播，不返回部分 map。

### 6. 状态与数据影响汇总

- 本地持久化：无。
- 读取：权限所需人员/处理信息、活动 Vilkårsvurdering、活动人员基础。
- 仅内存：生成和裁剪时间线、按 ident 组装响应。
- Task/Event：无。

### 7. 跨服务与异步关系

- 仅权限校验可能调用 familie-integrasjoner `POST /tilgang/v2/personer`；时间线业务读取均在本地。
- 无 Task、Event 或后续 Handler。

### 8. 失败与部分成功

- 权限失败、数据缺失或时间线计算错误导致整体失败。
- 无业务写入；多次本地读取无显式事务快照保证。

### 9. 组装 Behavior 时需要人工决定的事项

- 是否将权限调用包含在该只读边界。
- 空儿童集合的时间线库精确裁剪语义若对使用方重要，需要结合通用时间线实现进一步人工验证。

### 10. 证据范围与置信度

- 已追踪到权限、活动实体读取、儿童/申请人组合、裁剪和 REST 期间映射。
- 未展开通用 `Tidslinje` 算子的所有内部边界实现。
- 置信度：`HIGH`（Endpoint 控制流）；空组合细节为 `MEDIUM`。
