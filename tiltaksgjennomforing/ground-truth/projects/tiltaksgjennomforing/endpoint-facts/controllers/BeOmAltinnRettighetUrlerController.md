# BeOmAltinnRettighetUrlerController Endpoint Source Fact Cards

## GET /be-om-altinn-rettighet-urler

### 1. 基本信息

- Endpoint ID：`beomaltinnrettigheturler-controller-beomrettigheturler`
- Handler：`BeOmAltinnRettighetUrlerController.beOmRettighetUrler`
- 源码入口：`src/main/java/no/nav/tag/tiltaksgjennomforing/autorisasjon/altinntilgangsstyring/BeOmAltinnRettighetUrlerController.java:20-29`
- 类型：`READ_ONLY`
- 分析状态：`SOURCE_TRACED`

### 2. 实际作用

为指定企业组织号生成“申请 Altinn 权限”的前端跳转地址，并以六种支持的措施类型为键返回地址映射。当前实现对六种类型生成完全相同的 URL。

### 3. 输入与前置检查

- 必填查询参数 `orgNr`：原样拼接到 URL 的 `bedrift` 参数。
- Controller 标注 `@Unprotected`，源码未要求认证主体、角色或权限。
- 源码不校验组织号格式、长度、是否存在，也不进行 URL 编码。
- 基础地址来自 `tiltaksgjennomforing.altinn-tilgangsstyring.beOmRettighetBaseUrl` 配置。

### 4. 公共执行链

`BeOmAltinnRettighetUrlerController.beOmRettighetUrler` → 对每个固定的 `Tiltakstype` 调用私有 `beOmRettighetUrl` → 配置基础地址拼接 `"&bedrift=" + orgNr` → 返回 Map。

### 5. 分支与流程

```yaml
branch: 生成六种措施类型的申请权限地址
flow:
  - step: 1
    action: 读取运行环境中的申请权限基础地址
    reads:
      - tiltaksgjennomforing.altinn-tilgangsstyring.beOmRettighetBaseUrl
  - step: 2
    action: 将 orgNr 原样拼接为 bedrift 查询参数
    reads:
      - 请求查询参数 orgNr
  - step: 3
    action: 为六种措施类型分别放入同一个生成结果
    reads:
      - ARBEIDSTRENING
      - INKLUDERINGSTILSKUDD
      - MENTOR
      - MIDLERTIDIG_LONNSTILSKUDD
      - VARIG_LONNSTILSKUDD
      - SOMMERJOBB
  - step: 4
    action: 返回措施类型到 URL 的映射
outcome: SUCCESS
```

源码没有按措施类型选择不同地址的业务分支。

### 6. 状态与数据影响汇总

仅创建响应 Map 和字符串；不查询或修改本地业务数据，不向 Altinn 或其他服务发请求。

### 7. 跨服务与异步关系

返回值指向外部“Min side arbeidsgiver”页面，但本 Endpoint 自身不调用该服务。生产配置的基础域名为 `https://arbeidsgiver.nav.no/min-side-arbeidsgiver/?fragment=be-om-tilgang`，开发环境使用相应开发域名。无消息、事件或后台处理。

### 8. 失败与部分成功

缺少必填查询参数时由 Spring 在进入 handler 前拒绝请求。若基础地址配置为 null，Java 字符串拼接会生成以 `null` 开头的字符串而不是显式抛错；源码没有额外校验。无写入和部分成功。

### 9. 组装 Behavior 时需要人工决定的事项

- 是否把“返回跳转 URL”视为权限申请流程的一部分，还是纯导航辅助。
- 下游是否允许未经 URL 编码的 `orgNr`；源码不能证明外部页面的校验行为。

### 10. 证据范围与置信度

已追踪 Controller、配置属性类和生产/开发配置中的基础 URL；未调用外部 transport。对当前仓库行为置信度高，外部页面接收后的行为未知。
