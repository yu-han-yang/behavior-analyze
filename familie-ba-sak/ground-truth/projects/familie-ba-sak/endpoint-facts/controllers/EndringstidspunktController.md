# EndringstidspunktController Endpoint Source Facts

## GET /api/behandlinger/{behandlingId}/endringstidspunkt

### 1. 基本信息

- Operation ID：`op.http.endringstidspunkt-controller.hent-endringstidspunkt`
- Handler：[EndringstidspunktController.hentEndringstidspunkt](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/kjerne/beregning/endringstidspunkt/EndringstidspunktController.kt:21)
- 类型：`READ_ONLY`
- 分析状态：`SOURCE_TRACED`

### 2. 实际作用

返回指定 behandling 的生效变化日期：若人工覆盖日期已保存则直接返回该值；否则比较当前处理与上一已决定处理的规则、EØS 能力、支付调整、支付份额、过渡补贴和未登记儿童等月度基础，返回最早差异日。

### 3. 输入与前置检查

- 路径 `behandlingId: Long`；类级 Azure AD 认证。
- 无 Controller 级访问权限或角色检查；源码仅依赖已认证 token。
- behandling 不存在、计算所需活动人员基础不存在或其他读取失败时异常直接传播。

### 4. 公共执行链

`Controller → BehandlingHentOgPersisterService.hent → overstyrtEndringstidspunkt ?: VedtaksperiodeService.finnEndringstidspunktForBehandling → 当前/上一处理基础读取 → utledEndringstidspunkt → HTTP 200`。

### 5. 分支

#### B1：存在人工覆盖日期

- 条件：`behandling.overstyrtEndringstidspunkt != null`。
- Elvis 短路：不读取上一 behandling，也不组装比较基础。
- 返回：HTTP 200 成功资源，值为已保存覆盖日期。

#### B2：无覆盖日期且存在上一已决定 behandling

- 对当前与上一处理分别读取活动 PersonopplysningGrunnlag、活动 Vilkårsvurdering（可为空集）、fagsak type、Kompetanse、EndretUtbetalingAndel、AndelTilkjentYtelse、完整过渡补贴期间和活动申请中的未登记儿童。
- 只保留满足的规则结果，生成每人月度基础并 outer join；返回第一个不相等月份对应的日期。
- 差异维度包括规则、Kompetanse、变更支付、过渡补贴、支付份额和获批/未获批状态；详细差异只写日志，不改变返回。
- 证据：[VedtaksperiodeService.kt:114](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/kjerne/vedtak/vedtaksperiode/VedtaksperiodeService.kt:114)、[VedtaksperiodeService.kt:313](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/kjerne/vedtak/vedtaksperiode/VedtaksperiodeService.kt:313)。

#### B3：无覆盖日期且没有上一已决定 behandling

- 上一基础使用空 map；当前基础与空基础比较。
- 若能找到差异，返回最早差异；若没有任何差异，使用 `TIDENES_ENDE`。

#### B4：比较未找到任何差异

- `finnTidligsteForskjell()` 返回 null 时，源码返回 `TIDENES_ENDE`，而不是 null 或 NOT_FOUND。
- 证据：[EndringsTidspunktUtil.kt:22](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/kjerne/vedtak/vedtaksperiode/EndringsTidspunktUtil.kt:22)。

#### B5：读取或时间线计算失败

- Controller 无 catch；不返回部分日期，异常交由全局处理。

### 6. 状态与数据影响汇总

- 本地持久化：无。
- 读取：Behandling 及覆盖日期；计算分支读取当前/上一处理的人员、规则、Kompetanse、支付调整/份额、过渡补贴和申请基础。
- 仅日志：变化原因诊断；不算业务写入。
- Task/Event：无。

### 7. 跨服务与异步关系

- 所追踪链路只见本地 Repository/实体读取和内存时间线计算；无 Client、Producer、Task 或 Event。

### 8. 失败与部分成功

- 该读取无事务注解；多个 Repository 读取之间没有源码可证明的共同快照，并发更新下计算一致性取决于数据库/会话配置。
- 任一失败使整个请求失败，无持久化效果需要回滚。

### 9. 组装 Behavior 时需要人工决定的事项

- 人工覆盖日期与计算日期是否作为两个独立人工场景。
- `TIDENES_ENDE` 是否应在使用侧解释为“无差异”，本卡只记录源码返回值。

### 10. 证据范围与置信度

- 已追踪到 Elvis 分支、全部顶层比较输入和最早差异算法。
- 未展开各领域时间线构造器的每个内部等价规则；其输出已在比较入口被明确列出。
- 置信度：`HIGH`。
