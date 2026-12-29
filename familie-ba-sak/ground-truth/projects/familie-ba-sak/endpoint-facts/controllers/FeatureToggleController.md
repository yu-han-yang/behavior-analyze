# FeatureToggleController Endpoint Source Facts

源码入口：`src/main/kotlin/no/nav/familie/ba/sak/config/featureToggle/FeatureToggleController.kt`

本文件描述该 Controller 的一个 HTTP Endpoint，不定义或合并 Business Behavior。

## POST /api/feature

### 1. 基本信息

- Operation ID：`op.http.feature-toggle-controller.hent-toggles`
- Handler：`FeatureToggleController.hentToggles`
- 源码入口：[FeatureToggleController.kt:23](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/config/featureToggle/FeatureToggleController.kt:23)
- 类型：`TECHNICAL`
- 分析状态：`SOURCE_TRACED`

### 2. 实际作用

按请求给出的 toggle id 顺序逐项求值，返回每个 id 当前是否启用的映射。该请求不修改本地业务实体；实际值来自运行时选择的 Unleash 实现或 Dummy 实现。

### 3. 输入与前置检查

- 请求体：`List<String>`；源码未声明 Bean Validation 约束，也未限制空列表、空字符串、重复 id 或未知 id。
- 类级认证：`@ProtectedWithClaims(issuer = "azuread")`；本方法没有额外角色或业务权限检查。
- JSON 反序列化或认证失败发生在方法执行前，源码未在本 Controller 捕获。

### 4. 公共执行链

```text
FeatureToggleController.hentToggles
→ 对请求列表 fold
→ FeatureToggleService.isEnabled(toggleId)
→ isEnabled(toggleId, false)
→ UnleashFeatureToggleService 或 DummyFeatureToggleService
→ RessursUtils.ok(Map<String, Boolean>)
```

实现由 `FeatureToggleInitializer` 在启动时选择：`funksjonsbrytere.enabled` 为 true 或 profile 为 `DevPostgresPreprod` 时使用 Unleash，否则使用 Dummy。证据：[FeatureToggleInitializer.kt:17](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/config/featureToggle/FeatureToggleInitializer.kt:17)。

### 5. 分支

#### B1：请求列表为空

- 条件：`toggles` 没有元素。
- 读取/写入/外部影响：不调用 FeatureToggleService；无本地写入。
- 返回：HTTP 200 的成功资源，data 为空 map。
- 事务可见性：无事务、无持久化影响。

#### B2：Unleash 实现

- 条件：启动配置启用功能开关，或 profile 为 `DevPostgresPreprod`。
- 每个 id 调用 `DefaultUnleash.isEnabled(toggleId, false)`；默认值为 false。Unleash client 以配置的 URI、applicationName、cluster 和三种策略初始化。
- 相同 id 重复出现时会重复求值，但 mutable map 只保留最后一次结果；由于 `GradualRolloutRandomStrategy` 存在，两次求值是否稳定由外部库合同决定，仓库源码不能证明。
- 当前方法没有 try/catch；求值异常向上传播，不能返回部分 map。
- 证据：[FeatureToggleService.kt:33](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/config/featureToggle/FeatureToggleConfig.kt:33)、[UnleashFeatureToggleService.kt:10](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/config/featureToggle/UnleashFeatureToggleService.kt:10)。

#### B3：Dummy 实现且 cluster 为 lokalutvikling

- 条件：启动时选择 Dummy，且 `unleash.cluster == "lokalutvikling"`。
- 每个 id 都返回 true，包括未知 id。
- 返回 map 的 key 为请求中的唯一字符串，值均为 true。

#### B4：Dummy 实现且 cluster 不是 lokalutvikling

- `overstyrteBrytere` 当前仅把 `TEKNISK_VEDLIKEHOLD_HENLEGGELSE` 显式配置为 true；其他 id 通过 `getOrDefault(toggleId, true)` 同样返回 true。
- 因此当前源码中此 Dummy 分支对所有输入 id 返回 true；传入的 `defaultValue=false` 没有被使用。
- 证据：[DummyFeatureToggleService.kt:6](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/config/featureToggle/DummyFeatureToggleService.kt:6)。

#### B5：非空列表成功或中途异常

- 全部求值成功：返回 HTTP 200，`Ressurs.success` 中是 id 到 Boolean 的 map；map 的插入顺序对应各 id 首次出现顺序，重复 id 不产生重复 key。
- 某次求值抛异常：fold 中止，异常传播；已写入的 map 仅是方法内存状态，不会作为响应返回，也不持久化。

### 6. 状态与数据影响汇总

- 本地持久化状态：无。
- 仅内存赋值：构造可变 map 并逐项写入 Boolean。
- 外部系统状态：当前调用点只调用 FeatureToggleService；Unleash SDK 的缓存刷新/网络时序在依赖库内，仓库源码未证明当前请求会发起网络调用或修改远端状态。
- Task/Event：无。

### 7. 跨服务与异步关系

- Unleash 实现配置了 `funksjonsbrytere.unleash.uri`，但本仓库只见 `DefaultUnleash.isEnabled`；是否使用本地缓存、何时轮询以及本次请求是否触发 transport 由外部 SDK 决定。
- 无 Task、Kafka、Spring event 或后续 Handler。

### 8. 失败与部分成功

- 认证/反序列化失败：进入 handler 前失败。
- 单项求值异常：整个请求失败，没有业务持久化，也没有部分成功响应。
- 重复 id 的中间求值不会形成可观察的部分结果；只有最后成功完成的 map 才返回。

### 9. 组装 Behavior 时需要人工决定的事项

- 是否把该技术性查询纳入人工业务边界。
- 若需要精确说明 Unleash transport、缓存一致性或随机策略稳定性，需结合外部 SDK 版本与运行配置复核；本卡不推断这些合同。

### 10. 证据范围与置信度

- 已追踪到 Controller、接口默认方法、启动时实现选择、Unleash wrapper 和 Dummy 实现。
- 未进入源码：`DefaultUnleash` 依赖库内部缓存、轮询、异常和网络语义。
- 置信度：`HIGH`（本仓库控制流与返回）；SDK 内部行为为 `UNKNOWN`。
