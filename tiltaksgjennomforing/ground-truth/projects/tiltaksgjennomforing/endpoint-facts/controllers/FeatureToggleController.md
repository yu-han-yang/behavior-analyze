# FeatureToggleController Endpoint Source Fact Cards

## GET /feature

### 1. 基本信息

- Endpoint ID：`featuretoggle-controller-feature`
- Handler：`FeatureToggleController.feature`
- 源码入口：`src/main/java/no/nav/tag/tiltaksgjennomforing/featuretoggles/FeatureToggleController.java:24-27`
- 类型：`TECHNICAL`
- 分析状态：`NEEDS_REVIEW`

### 2. 实际作用

为请求的每个 feature 名称计算当前调用上下文中的启用状态，并返回名称到布尔值的映射。生产配置使用 Unleash，计算上下文在可获得身份时带入当前用户标识。

### 3. 输入与前置检查

- 必填、可重复查询参数 `feature`，绑定为 `List<String>`。
- Controller 标注 `@Unprotected`；没有强制认证，但若请求上下文含有效 token，按优先级使用 system `sub`、AAD `NAVident` 或 Level4 TokenX `pid` 作为 Unleash `userId`。
- 源码不限制 feature 数量或名称。
- 重复 feature 名会在 `Collectors.toMap` 组装时产生重复键异常，没有 merge 策略。

### 4. 公共执行链

`FeatureToggleController.feature` → `FeatureToggleService.hentFeatureToggles` → 对每个名称调用 `isEnabled` → `TokenUtils.hentBrukerOgIssuer` 构造 `UnleashContext` → 生产环境 `DefaultUnleash.isEnabled` → Map 返回。

### 5. 分支与流程

```yaml
branch: 请求上下文可解析用户身份
when:
  - system sub、AAD NAVident 或 Level4 TokenX pid 至少一个可用
flow:
  - step: 1
    action: 按 system、AAD、TokenX 的优先级选择第一个用户标识
    reads:
      - 已验证 token claims
  - step: 2
    action: 以用户标识构造 UnleashContext
  - step: 3
    action: 对每个 feature 查询启用状态
    externalEffects:
      - 读取 Unleash 客户端当前持有的动态开关状态
  - step: 4
    action: 返回 feature 到布尔值的映射
outcome: SUCCESS
---
branch: 请求上下文没有可用用户身份
when:
  - 三类支持的 token claim 均不可用
flow:
  - step: 1
    action: 构造不含 userId 的 UnleashContext
  - step: 2
    action: 对每个 feature 查询启用状态
    externalEffects:
      - 读取 Unleash 客户端当前持有的动态开关状态
  - step: 3
    action: 返回 feature 到布尔值的映射
outcome: SUCCESS
---
branch: feature 名称重复
when:
  - 请求列表中至少两个字符串相同
flow:
  - step: 1
    action: 收集查询结果到没有 merge 函数的 Map
    onFailure:
      outcome: EXCEPTION
      retainedEffects:
        - 无业务写入
outcome: FAILURE
```

### 6. 状态与数据影响汇总

Endpoint 不修改业务数据。它读取 Unleash 客户端的运行时状态并创建响应 Map；客户端内部缓存/拉取状态不由当前调用直接控制。

### 7. 跨服务与异步关系

生产配置创建 `DefaultUnleash`，API 地址来自 `UNLEASH_SERVER_API_URL + "/api"`。本 handler 调用客户端查询 API，但该库是否同步访问远端、使用何种缓存和刷新线程不在当前仓库源码中，不能把一次 HTTP 请求等同于一次远程调用。无本仓库显式发布的事件或消息。

### 8. 失败与部分成功

缺少 `feature` 参数会在 handler 前失败；重复名称在 Map 收集阶段失败。Unleash 客户端的远程失败、缓存回退和默认值语义由外部库决定，当前源码没有 catch；无法从仓库证明具体 HTTP 失败表现。没有本地写入或部分业务成功。

### 9. 组装 Behavior 时需要人工决定的事项

- Unleash SDK 的缓存、刷新、离线与远程失败语义需要结合实际依赖版本或运行配置人工确认。
- 未认证调用是否应允许获得按全局规则计算的开关状态属于边界/安全决策。

### 10. 证据范围与置信度

已追踪 Controller、Service、TokenUtils、Unleash Bean 的生产与 mock 选择以及生产配置。未进入第三方 Unleash SDK；因此对本地输入/上下文组装置信度高，对实时性、缓存和故障语义标记 `NEEDS_REVIEW`。

## GET /feature/variant

### 1. 基本信息

- Endpoint ID：`featuretoggle-controller-variant`
- Handler：`FeatureToggleController.variant`
- 源码入口：`src/main/java/no/nav/tag/tiltaksgjennomforing/featuretoggles/FeatureToggleController.java:29-32`
- 类型：`TECHNICAL`
- 分析状态：`NEEDS_REVIEW`

### 2. 实际作用

为请求的每个 feature 名称计算当前调用上下文中的 Unleash variant，并返回名称到 variant 对象的映射；结果可能随用户标识和运行时开关配置而不同。

### 3. 输入与前置检查

- 必填、可重复查询参数 `feature`，绑定为字符串列表。
- `@Unprotected`；没有认证要求，但可用 token 身份会进入 Unleash `userId`。
- system、AAD、TokenX 身份选择及 TokenX Level4 要求与 `GET /feature` 相同。
- 重复 feature 名会触发 Map 重复键异常。

### 4. 公共执行链

`FeatureToggleController.variant` → `FeatureToggleService.hentVarianter` → 为每项构造含或不含 userId 的 `UnleashContext` → 生产环境 `DefaultUnleash.getVariant` → Map 返回。

### 5. 分支与流程

```yaml
branch: 有可用用户身份
when:
  - TokenUtils 能按优先级解析出用户标识
flow:
  - step: 1
    action: 为当前 feature 构造带 userId 的上下文
  - step: 2
    action: 查询该 feature 的运行时 variant
    externalEffects:
      - 读取 Unleash 客户端当前持有的 variant 状态
  - step: 3
    action: 收集所有名称和 variant 并返回
outcome: SUCCESS
---
branch: 无可用用户身份
when:
  - TokenUtils 返回空
flow:
  - step: 1
    action: 为当前 feature 构造不带 userId 的上下文
  - step: 2
    action: 查询运行时 variant 并收集返回
    externalEffects:
      - 读取 Unleash 客户端当前持有的 variant 状态
outcome: SUCCESS
---
branch: feature 名称重复
when:
  - 请求列表包含重复字符串
flow:
  - step: 1
    action: 将结果收集到没有 merge 函数的 Map
    onFailure:
      outcome: EXCEPTION
      retainedEffects:
        - 无业务写入
outcome: FAILURE
```

### 6. 状态与数据影响汇总

不修改业务数据；只读取运行时 feature/variant 状态并构造响应。第三方客户端可能有内部缓存或后台刷新，但本仓库不能证明其当前状态变化。

### 7. 跨服务与异步关系

生产 Bean 为 `DefaultUnleash`，目标 API 基址由环境变量提供。实际查询是本地缓存命中还是触发网络、variant 数据的新鲜度及刷新线程语义均属于 SDK 实现，当前仓库无法确认。无本仓库显式消息或事件。

### 8. 失败与部分成功

缺参和重复键导致整体失败。SDK 查询异常没有在 Service/Controller 捕获；具体传播与降级取决于 SDK。无持久化副作用，因此无事务回滚或部分业务成功。

### 9. 组装 Behavior 时需要人工决定的事项

- 需人工确认部署所用 Unleash SDK 的 variant 默认值、缓存和故障语义。
- 是否把 variant 查询视为技术配置能力而非业务行为边界。

### 10. 证据范围与置信度

本地调用链、身份上下文和 Bean 配置已追踪；第三方 SDK 的实时与失败语义未由当前源码证明，故为 `NEEDS_REVIEW`。
