# 阶段 0–3 · 源码与端点复核

## 0 · 固定基线

核对 [WFD 固定提交](https://github.com/WebFuzzing/Dataset/tree/bd46ede4283ab63fe2a2c887e29d8cb6c7c2fab5/jdk_11_maven/cs/rest-gui/quartz-manager) 中的 151 份后端文件。两个目录链接将 common 模块的 main 和 test 指向已存在的源码。仅检出本地 Git HEAD 无法重建已补全的未跟踪文件，复现须保留 [清单](../source-manifest.yaml) 中的实际文件。

Web Showcase 4.0.9 引入 API、UI 与安全模块。其 POM 中持久化 starter 被注释，配置里即使有数据源项也不能据此断言数据库落盘。managed-quartz.properties 在模块配置之后合并，示例名为 example，线程数为 1。未提供 isAutoStartup=true 时，源码调用 setAutoStartup(false)。覆盖报告只核对类名。未使用历史行为报告及中期报告的进度或实验数据。

## 1 · 路由审查

检查 14 个生产 HTTP handler 和 2 个安全过滤器操作。10 个管理 handler 加 POST 表单登录与随附 OpenAPI 的 method/path 一一对应。whoami、logout、根健康检查和两个 session 路由另存定义。登出匹配器没有指定 HTTP 方法。SockJS、STOMP 和测试 Controller 不进入 REST 行为清单。

## 2–3 · 源码修订记录

下列定位短名引用 [证据表](../assembled-behaviors/evidence.yaml) 的精确文件与行号。

| 复核点 | 修订后的模型 | 定位 |
|---|---|---|
| 登录和凭据 | 默认表单优先于未启用的自定义登录过滤器。登录接受表单，返回 UserTokenState。整个管理组要求认证。Header 为本版选定的载体，服务可读取其他已配置载体。 | strategy、loginChoice、login、token、bearer、auth、loginTest |
| 目录 | GET /jobs 返回部署包扫描得到的类名清单，允许为空。测试模块的 api.jobs.SampleJob 和部署模块的 jobs.myjobs.SampleJob 属于不同包。JobControllerTest 的 WebMvcTest 指向 SimpleTriggerController，未当作真实目录集成见证。 | packages、sample、scan、listJobsTest、emEmpty |
| 调度快照 | shutdown 与未启动均映射 STOPPED，仅未关闭时访问 triggerKeys。比较时要求字段存在。示例生成测试中的 null 不能当作新部署初始值。 | state、factory、activeTest、closedTest、emStopped |
| 四个控制操作 | 它们均为有副作用的 GET。run 和 resume 同调 start，pause 调 standby，stop 调 shutdown(true)。204 不能提供状态字段。 | control、httpRunTest、httpResumeTest、httpPauseTest、httpStopTest |
| 输入验证 | POST 和 PUT 都要求非空白 jobClass。间隔为正，次数和间隔同时有值或同时为空。未见 repeatCount 正数注解。日期可相等。 | input、repeat、pair、dates、invalid、invalidTest、equalDateTest |
| 写后投影 | 创建调用 Class.forName 后构造非持久作业并提交。作业详情转换还会按 JobKey 查询调度器。投影失败不排除调度已经发生。 | schedule、build、projection、jobLookup、realCreate |
| 重排 | 只构造新计划并调用 rescheduleJob，未加载请求中的新类，也未消费返回值。PUT 的声明类型为 TriggerDTO，核心测试只要求可识别回执，实际参数由 GET 核对。 | update、reschedule、servicePut、putTest、simpleFields |
| 键和异常 | 清单跨组，简单触发器查询仅按默认组名称。GET 缺键显式映射 404。冲突 Advice 的测试不能证明重复创建必然抛 ResourceConflictException。 | keys、getKey、notFound、missingTest、conflict、conflictTest |
| 异步 | doIt、日志通知、进度通知与同步提交解耦。消息中的 jobKey 仅使用名称，进度的重复次数会加一，不能替代 GET 中的原始字段。 | fire、topic、notify、simpleFields |

## 上游依赖核对

本地父 POM 使用 Spring Boot 2.5.6，API 模块没有单独声明 Quartz 版本。按 [Spring Boot 依赖表](https://docs.spring.io/spring-boot/docs/2.5.6/reference/html/dependency-versions.html) 选择 Quartz 2.3.2 源码核验。未实测 Maven 的最终依赖解析。

- [start](https://github.com/quartz-scheduler/quartz/blob/v2.3.2/quartz-core/src/main/java/org/quartz/core/QuartzScheduler.java#L491-L514) 拒绝关闭中或已关闭的同一调度器。
- [scheduleJob](https://github.com/quartz-scheduler/quartz/blob/v2.3.2/quartz-core/src/main/java/org/quartz/core/QuartzScheduler.java#L760-L803) 为未绑定的触发器关联作业键，计算首次执行时间后存储。
- [rescheduleJob](https://github.com/quartz-scheduler/quartz/blob/v2.3.2/quartz-core/src/main/java/org/quartz/core/QuartzScheduler.java#L1012-L1047) 在旧键存在时沿用 JobKey，未找到或替换失败可返回 null。本地 Controller 并无相应的缺失映射。
- [TriggerBuilder](https://github.com/quartz-scheduler/quartz/blob/v2.3.2/quartz-core/src/main/java/org/quartz/TriggerBuilder.java#L99-L102) 的仅名称重载与 [默认组常量](https://www.quartz-scheduler.org/api/2.3.0/constant-values.html) 支持本版按 DEFAULT 选择。
