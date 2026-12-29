# OrganisasjonController Endpoint Source Fact Cards

## GET /organisasjoner

### 1. 基本信息

- Endpoint ID：`organisasjon-controller-hentvirksomhet`
- Handler：`OrganisasjonController.hentVirksomhet`
- 源码入口：`src/main/java/no/nav/tag/tiltaksgjennomforing/orgenhet/OrganisasjonController.java:20-23`
- 类型：`CROSS_SERVICE`
- 分析状态：`SOURCE_TRACED`

### 2. 实际作用

查询 Enhetsregisteret 的指定组织，并仅接受可作为业务“virksomhet”的组织类型；成功时返回组织号和组合名称。法律实体和组织层级被明确拒绝。

### 3. 输入与前置检查

- 必填查询参数 `bedriftNr`，由 Spring 绑定为 `BedriftNr`。
- `BedriftNr`/其父类只保存字符串，源码未校验长度、校验位或格式。
- Controller 标注 `@Protected`，需要通过应用的受保护端点认证；方法内没有进一步角色、所属关系或 ABAC 检查。
- 远端返回类型不得为 `JuridiskEnhet` 或 `Organisasjonsledd`。

### 4. 公共执行链

`OrganisasjonController.hentVirksomhet` → `EregService.hentVirksomhet` → 基础 URI 追加组织号 path segment → 新建的 `RestTemplate.getForObject` → Ereg `GET /api/v2/organisasjon/{bedriftNr}` → 类型 guard → `EregEnhet.konverterTilDomeneObjekt` → 返回 `Organisasjon`。

### 5. 分支与流程

```yaml
branch: Ereg 返回可接受的 virksomhet
when:
  - 远端调用成功
  - 返回 type 既不是 JuridiskEnhet 也不是 Organisasjonsledd
flow:
  - step: 1
    action: 将 bedriftNr 作为单独 path segment 追加到 Ereg 基础 URI
    reads:
      - 请求 bedriftNr
      - tiltaksgjennomforing.ereg.uri
  - step: 2
    action: 向 Ereg 查询组织详情
    externalEffects:
      - "GET https://ereg-services.intern.nav.no/api/v2/organisasjon/{bedriftNr}（生产配置）"
  - step: 3
    action: 将远端 organisasjonsnummer 与 navn.sammensattnavn 转为本地域对象并返回
outcome: SUCCESS
---
branch: 远端对象是法律实体
when:
  - EregEnhet.type 等于 JuridiskEnhet
flow:
  - step: 1
    action: 拒绝作为 virksomhet 返回
    onFailure:
      outcome: FAILURE
      retainedEffects:
        - 已发生一次 Ereg 只读查询
outcome: "HTTP 400，响应头 feilkode=ENHET_ER_JURIDISK"
---
branch: 远端对象是组织层级
when:
  - EregEnhet.type 等于 Organisasjonsledd
flow:
  - step: 1
    action: 拒绝作为 virksomhet 返回
    onFailure:
      outcome: FAILURE
      retainedEffects:
        - 已发生一次 Ereg 只读查询
outcome: "HTTP 400，响应头 feilkode=ENHET_ER_ORGLEDD"
---
branch: Ereg HTTP/传输或响应转换失败
when:
  - RestTemplate 抛出 RestClientException
flow:
  - step: 1
    action: 将远端客户端异常统一转换为“单位不存在”
    onFailure:
      outcome: FAILURE
      retainedEffects:
        - 远端是否收到查询请求取决于失败位置
outcome: "HTTP 400，响应头 feilkode=ENHET_FINNES_IKKE"
```

### 6. 状态与数据影响汇总

无本地持久化或缓存写入。远端操作为组织数据只读查询；返回对象仅在内存中创建。

### 7. 跨服务与异步关系

- 调用方：`EregService`。
- 目标：生产 `https://ereg-services.intern.nav.no/api/v2/organisasjon/{bedriftNr}`。
- 方法：HTTP GET。
- 请求关键字段：路径中的 `bedriftNr.asString()`。
- 返回用途：检查 `type`，并取组织号与组合名称形成响应。
- 失败：`RestClientException` 被捕获并降级为本地 `ENHET_FINNES_IKKE` 业务错误；无重试、补偿或幂等标识代码。
- 无异步处理。

### 8. 失败与部分成功

远端查询前的认证/参数绑定失败不会调用 Ereg。远端请求成功但返回被类型 guard 拒绝时，只保留外部只读查询；没有本地写入。若 `getForObject` 返回 null 或响应缺少嵌套名称，后续可能产生未被 catch 的空指针异常；具体 HTTP 状态由 Spring 默认处理决定。

### 9. 组装 Behavior 时需要人工决定的事项

- `RestClientException` 被统一表示为“单位不存在”，人工组装时需决定是否把真实不存在与 Ereg 不可用视为同一业务失败。
- Ereg 对组织号的格式、鉴权、缓存和一致性保证不在当前仓库中。

### 10. 证据范围与置信度

已追踪 Controller、`EregService`、DTO/域转换、配置和本地异常映射至实际 HTTP transport。Ereg 内部行为未知；对本仓库可观察结果置信度高。

### 11. 对象状态事实

```yaml
objectStateFacts: []
observations:
  - objectType: Organisasjon
    instanceRole: targetOrganization
    identity:
      input: query.bedriftNr
      binding: Ereg virksomhet.organisasjonsnummer
    reason: 当前 Endpoint 只从 Ereg 读取并映射企业资料，不修改本地或远端业务状态
transaction:
  boundary: NONE
  committedBeforeHttpSuccess: false
  rollbackOnLocalFailure: false
asyncBoundary: SYNCHRONOUS_EXTERNAL_READ
evidence:
  - path: src/main/java/no/nav/tag/tiltaksgjennomforing/orgenhet/OrganisasjonController.java
    lines: 20-23
    fact: Handler 将 bedriftNr 传给 EregService 并直接返回读取结果
```
