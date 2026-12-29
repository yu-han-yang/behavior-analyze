# InternalAvtaleHendelseController Endpoint Source Fact Cards

该 Controller 仅在 Spring profile `dev-fss` 下注册。

## POST /avtale-hendelse/fnr

### 1. 基本信息

- Endpoint ID：`internalavtalehendelse-controller-hentsistehendelseforfnr`
- Handler：`InternalAvtaleHendelseController.hentSisteHendelseForFnr`
- 源码入口：`src/main/java/no/nav/tag/tiltaksgjennomforing/datadeling/InternalAvtaleHendelseController.java:42-58`
- 类型：`TECHNICAL`
- 分析状态：`SOURCE_TRACED`

### 2. 实际作用

在开发 FSS 环境中，按参与者身份证号查出其全部协议，并为每个协议返回数据库中时间戳最新的一条数据共享 JSON 消息。无效身份证号返回空列表。

### 3. 输入与前置检查

- 请求体 `{"fnr":"..." }`；源码未使用 Bean Validation。
- 类级 `@ProtectedWithClaims(issuer="aad")` 要求 AAD token。
- 方法额外要求 token 的 AAD `roles` 包含 `access_as_application`，否则 HTTP 403。
- `Fnr.erGyldigFnr` 只校验恰好 11 位数字；不校验控制位。

### 4. 公共执行链

Controller role guard → FNR 格式判断 → `AvtaleRepository.findAllByDeltakerFnr` → 对每个协议调用 `AvtaleMeldingEntitetRepository.findAllByAvtaleId` → 内存按 `tidspunkt` 取最大值 → 收集 `json` 返回。

### 5. 分支与流程

```yaml
branch: FNR 无效
when:
  - fnr 不是恰好 11 位数字
flow:
  - step: 1
    action: 返回空列表，不查询协议
outcome: SUCCESS
---
branch: FNR 有效且每个协议均有消息
when:
  - fnr 为 11 位数字
  - 每个查到的协议至少有一条 avtale_melding
flow:
  - step: 1
    action: 查询该参与者的全部协议
    reads:
      - Avtale.deltakerFnr
  - step: 2
    action: 对每个协议读取全部消息并按 tidspunkt 选出最新项
    reads:
      - AvtaleMeldingEntitet.avtaleId
      - AvtaleMeldingEntitet.tidspunkt
      - AvtaleMeldingEntitet.json
  - step: 3
    action: 按协议遍历顺序返回各最新 JSON 字符串
outcome: SUCCESS
---
branch: 某协议没有消息
when:
  - 协议查询已返回该协议
  - 该协议的 avtale_melding 列表为空
flow:
  - step: 1
    action: 对空 Optional 调用 orElseGet(null)
    onFailure:
      outcome: FAILURE
      retainedEffects:
        - 此前数据库读取已发生，已收集的内存结果不会作为响应返回
outcome: 未捕获的 NullPointerException
```

### 6. 状态与数据影响汇总

全部为数据库读取和内存列表组装；不修改协议或消息。

### 7. 跨服务与异步关系

无跨服务、事件、Kafka 或后台处理。

### 8. 失败与部分成功

AAD role guard 失败时返回 403。循环中任一无消息协议触发空 supplier 的空指针异常并使整体请求失败；此前只发生读取，无持久化部分成功。数据库异常原样传播。

### 9. 组装 Behavior 时需要人工决定的事项

- 无效 FNR 被视为成功空结果还是应作为校验失败。
- 多协议结果没有显式排序，人工消费方是否依赖当前数据库返回顺序。
- `orElseGet(null)` 的空列表失败看起来可能是缺陷，但事实卡只记录源码行为。

### 10. 证据范围与置信度

已追踪 profile、AAD role guard、两个 Repository 查询及 Optional/Stream 逻辑至返回；置信度高。

## GET /avtale-hendelse/{avtaleId}

### 1. 基本信息

- Endpoint ID：`internalavtalehendelse-controller-hentsistehendelse`
- Handler：`InternalAvtaleHendelseController.hentSisteHendelse`
- 源码入口：`src/main/java/no/nav/tag/tiltaksgjennomforing/datadeling/InternalAvtaleHendelseController.java:60-66`
- 类型：`TECHNICAL`
- 分析状态：`SOURCE_TRACED`

### 2. 实际作用

在开发 FSS 环境中返回指定协议最新的一条数据共享 JSON 消息。

### 3. 输入与前置检查

- 路径参数 `avtaleId` 必须可绑定为 UUID。
- 需要类级 AAD 认证；本方法不调用 `sjekkTilgang`，因此不要求 `access_as_application` role，也不检查调用者与协议的关系。
- 消息必须至少存在一条，否则返回 404。

### 4. 公共执行链

Controller → `AvtaleMeldingEntitetRepository.findAllByAvtaleId` → Stream 以 `tidspunkt` 取最大值 → 返回其 `json`。

### 5. 分支与流程

```yaml
branch: 存在消息
flow:
  - step: 1
    action: 读取协议的全部 avtale_melding
  - step: 2
    action: 按 tidspunkt 选择最新消息
  - step: 3
    action: 返回该消息的原始 JSON 字符串
outcome: SUCCESS
---
branch: 不存在消息
flow:
  - step: 1
    action: 空集合无法选出最大时间项
outcome: HTTP 404
```

### 6. 状态与数据影响汇总

仅数据库读取；无写入、缓存或远端影响。

### 7. 跨服务与异步关系

无。

### 8. 失败与部分成功

UUID 绑定失败发生在 handler 前；空结果抛出标注 404 的 `RessursFinnesIkkeException`。数据库或 JSON 字段访问异常未捕获；无部分成功。

### 9. 组装 Behavior 时需要人工决定的事项

- 类级 AAD 认证但没有应用 role/协议级授权是否符合此开发接口的预期边界。
- 同一最大时间戳存在多条消息时，Stream `max` 的选择没有稳定 tie-breaker。

### 10. 证据范围与置信度

已追踪到 Repository 与最终 JSON 返回；置信度高。

## GET /avtale-hendelse/skjema

### 1. 基本信息

- Endpoint ID：`internalavtalehendelse-controller-hentjsonskjema`
- Handler：`InternalAvtaleHendelseController.hentJsonSkjema`
- 源码入口：`src/main/java/no/nav/tag/tiltaksgjennomforing/datadeling/InternalAvtaleHendelseController.java:68-77`
- 类型：`TECHNICAL`
- 分析状态：`SOURCE_TRACED`

### 2. 实际作用

在开发 FSS 环境中根据当前 `AvtaleMelding` Java 类型动态生成 Draft 2020-12 JSON Schema，并以格式化字符串返回。

### 3. 输入与前置检查

- 无输入参数。
- 方法标注 `@Unprotected`，覆盖类级保护意图；无需 token 或 role。
- 仅在 `dev-fss` profile 注册。

### 4. 公共执行链

Controller → victools `SchemaGeneratorConfigBuilder`（Draft 2020-12、PLAIN_JSON、关闭 definitions-for-all-objects）→ 为 `AvtaleMelding.class` 生成 schema → `toPrettyString` 返回。

### 5. 分支与流程

```yaml
branch: 生成当前消息类型的 JSON Schema
flow:
  - step: 1
    action: 创建 Draft 2020-12 schema 配置并关闭全对象 definitions
  - step: 2
    action: 反射分析 AvtaleMelding 类型
  - step: 3
    action: 返回格式化 schema 字符串
outcome: SUCCESS
```

### 6. 状态与数据影响汇总

只创建内存 schema 对象；无数据库、缓存或业务状态影响。

### 7. 跨服务与异步关系

无。

### 8. 失败与部分成功

第三方 schema 生成器或序列化异常未捕获，整体请求失败；无副作用、事务或部分成功。

### 9. 组装 Behavior 时需要人工决定的事项

- 该开发期技术 schema 是否完全排除在业务 Behavior 边界之外。
- 生成器第三方库版本对 schema 细节的影响不在事实卡中展开。

### 10. 证据范围与置信度

已追踪到 schema 生成配置和最终返回；对业务副作用不存在这一结论置信度高。
