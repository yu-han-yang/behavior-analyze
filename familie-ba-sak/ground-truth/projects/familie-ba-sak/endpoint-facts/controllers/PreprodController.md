# PreprodController Endpoint Source Facts

## PUT /api/preprod/{behandlingId}/fyll-ut-vilkarsvurdering

### 1. 基本信息

- Operation ID：`op.http.preprod-controller.sett-fom-pa-tomme-vilkar-til-fodselsdato`
- Handler：[PreprodController.settFomPåTommeVilkårTilFødselsdato](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/internal/PreprodController.kt:25)
- 类型：`LOCAL_STATE_CHANGE`
- 分析状态：`SOURCE_TRACED`

### 2. 实际作用

仅在允许的非生产运行 profile 中，把指定 behandling 活动规则评估里所有 `IKKE_VURDERT` 结果改为 `OPPFYLT`，以同一 Aktør 在活动人员基础中的出生日期作为起始日，并写入固定自动说明；其他规则结果保持不变。

### 3. 输入与前置检查

- 路径 `behandlingId: Long`；类级 Azure AD 认证。
- profile guard 顺序：只要 activeProfiles 含 `Prod` 就拒绝；否则必须含 `DevPostgresPreprod` 或 `Preprod`，不满足则拒绝。错误均为 `Feil`，写入前发生。
- 通过后调用 `validerTilgangTilBehandling(CREATE)`；非系统上下文可能通过 familie-integrasjoner `/tilgang/v2/personer` 校验相关 ident，并输出 CREATE 审计。
- 无额外最低角色或“可编辑 behandling”检查。

### 4. 公共执行链

`Controller profile guard → TilgangService → TestVerktøyService.oppdaterVilkårUtenFomTilFødselsdato(@Transactional) → VilkårService/PersonopplysningGrunnlagRepository → 受管实体修改 → HTTP 200`。

### 5. 分支

#### B1：Prod 或非允许 profile

- Prod 优先拒绝，即便同时存在允许 profile。
- 无权限调用、Repository 读取或本地写入；异常传播。

#### B2：权限拒绝

- 读取人员/处理 ident 并可能完成部分审计/远程权限读取后抛异常；不调用更新 Service。

#### B3：活动规则评估为空

- `hentVilkårsvurdering` 返回 null 时 safe-call 使循环跳过；仍读取活动人员基础，随后事务正常返回。
- 返回 HTTP 200 文本 `Oppdaterte vilkårsvurdering`，即使实际没有修改。

#### B4：规则结果不是 IKKE_VURDERT

- 保持 `periodeFom`、resultat、begrunnelse 不变。

#### B5：规则结果为 IKKE_VURDERT

- `periodeFom`：在活动人员基础中查找 Aktør 相同的 Person；找到则设其 fødselsdato，找不到或人员基础为空则设为 null。
- `resultat: IKKE_VURDERT → OPPFYLT`。
- `begrunnelse: 旧值未知 → 固定自动说明`。
- 对所有 personResultat/规则结果执行，无 early return。
- 方法未显式调用 VilkårsvurderingRepository.save；在 `@Transactional` 内修改已由 Repository 读取的实体，持久化依赖 JPA 受管实体 dirty checking。证据：[TestVerktøyService.kt:30](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/internal/TestVerktøyService.kt:30)。

#### B6：循环中途失败

- 任一读取或实体访问异常向外传播；事务是否回滚由 Spring 异常/代理合同决定。源码循环无外部调用和显式 flush，不能认定部分前缀已提交。

### 6. 状态与数据影响汇总

- 本地：条件性更新活动 Vilkårsvurdering 下的多个 VilkårResultat，依赖 dirty checking。
- 读取：活动规则评估、活动人员基础及 Aktør/出生日期。
- 外部：仅权限校验可能调用 familie-integrasjoner；无业务远程写入。
- Task/Event：无。

### 7. 跨服务与异步关系

- 权限缓存未命中时 POST `/tilgang/v2/personer`；结果只决定是否继续。
- 无 Task、消息、事件或后续 Handler。

### 8. 失败与部分成功

- 所有业务修改位于 `TestVerktøyService` 事务内；RuntimeException 通常触发回滚，但精确规则依赖 Spring 配置。
- Controller 在事务方法成功返回后只构造固定响应；该阶段失败概率仅来自框架序列化，若发生则事务可能已经提交，精确提交时点未知。

### 9. 组装 Behavior 时需要人工决定的事项

- 该非生产测试工具是否进入人工业务边界。
- 人员基础找不到匹配 Aktør 时仍把规则标为满足但起始日设 null，需人工关注是否为预期测试语义。

### 10. 证据范围与置信度

- 已追踪 profile、权限、两层循环、字段赋值与事务位置。
- JPA dirty checking/commit 精确时点依赖框架。
- 置信度：`HIGH`（控制流和实体变更）。
