# HealthCheckController Endpoint Source Fact Cards

## GET /internal/healthcheck

### 1. 基本信息

- Endpoint ID：`healthcheck-controller-healthcheck`
- Handler：`HealthCheckController.healthcheck`
- 源码入口：`src/main/java/no/nav/tag/tiltaksgjennomforing/infrastruktur/HealthCheckController.java:18-21`
- 类型：`TECHNICAL`
- 分析状态：`SOURCE_TRACED`

### 2. 实际作用

通过应用配置的数据源执行常量 SQL 查询，验证 HTTP 进程能够访问数据库；查询成功时返回字符串 `ok`。

### 3. 输入与前置检查

- 无路径、查询、Header、Cookie 或请求体参数。
- Controller 标注 `@Unprotected`，源码未要求认证、角色或业务权限。
- 除数据库查询能否执行外无业务 guard。

### 4. 公共执行链

`HealthCheckController.healthcheck` → Spring `JdbcTemplate.queryForObject("select 'ok'", String.class)` → 数据库 → 字符串响应。

### 5. 分支与流程

```yaml
branch: 数据库查询成功
flow:
  - step: 1
    action: 通过配置的数据源执行常量查询 select 'ok'
    externalEffects:
      - 对数据库执行只读 SQL；不读取业务表
  - step: 2
    action: 将单个查询结果作为响应返回
outcome: SUCCESS
---
branch: 数据库查询失败或结果不符合单值映射
flow:
  - step: 1
    action: 执行或映射数据库查询
    onFailure:
      outcome: FAILURE
      retainedEffects:
        - 无业务写入
outcome: EXCEPTION
```

### 6. 状态与数据影响汇总

无业务数据持久化。唯一系统交互是一次数据库只读查询。

### 7. 跨服务与异步关系

不调用其他 HTTP 服务或消息系统。数据库连接属于本应用基础设施依赖；无异步处理。

### 8. 失败与部分成功

源码没有 catch 或事务声明。数据库连接、SQL 执行或结果映射异常向 Spring 传播，请求失败；查询无写入，因此不存在部分成功或回滚事项。

### 9. 组装 Behavior 时需要人工决定的事项

- 该技术健康检查是否排除在后续人工业务边界之外。
- HTTP 失败状态的具体映射由 Spring 异常处理链决定，当前 Controller 源码未固定。

### 10. 证据范围与置信度

已追踪至 `JdbcTemplate` 调用和最终返回。数据库驱动及 Spring 的具体异常到 HTTP 状态映射不在当前生产源码中；对业务效果置信度高。
