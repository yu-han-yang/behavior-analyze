# 阶段 0–3 · 源码和端点复核

## 0 · 版本

固定 [WFD 后端](https://github.com/WebFuzzing/Dataset/tree/bd46ede4283ab63fe2a2c887e29d8cb6c7c2fab5/jdk_8_maven/cs/rest/original/spring-batch-rest)。已使用该提交的 Git blob 标识逐个复核 84 个文件。原工作树中的 util 由两个目录链接映射，计算摘要时记录链接目标且只读一次物理文件。仅用本地 HEAD 无法恢复补全后的内容。请同时保留工作树和 source-manifest.yaml。

## 1 · 路由与部署

从生产源码注解得到 7 个操作。example/api 依赖 Core API，自动配置由 spring.factories 加载。默认 enabled 缺省为启用，关闭后的 404 由 RestDisabledTest 覆盖。随附 OpenAPI 中的 5 个 method/path 与 Core 一致。reports/report.csv 的类名含 SpringBatchRestCoreSampleApplication，未把覆盖率值用于判断。Quartz 另有 example/quartz-api 和条件自动配置，两个 /jobDetails 操作保留定义，不进入本次 Core 组装。

## 2–3 · 检查及修订

证据代号可在 [evidence.yaml](../assembled-behaviors/evidence.yaml) 定位。

| 检查点 | 源码复核与最终处理 | 证据 |
|---|---|---|
| 作业目录和详情 | 目录读注册表并投影为集合。详情直接 new Job，未查询注册表。保留回显入口，删除用详情确认注册的前置关系。 | catalog、echo、emEcho |
| 启动作业 | 方法名是 put，注解是 POST。实际调用 start(JobConfig)，不走默认 async 的 start(Job)。空属性映射和显式参数分别处理。默认会写入 uuid。 | launch、request、starter、params、executors |
| 响应和错误 | 控制器检查 exitCode.equals(FAILED)，未用 status 判 HTTP。500 可能仍是有 ID 的执行资源。未注册作业映射与通用 500 分开。 | launch、httpCode、batchError、errorTest、emNoJob |
| 执行详情 | 直读 JobExplorer。不存在时是 javax.batch 的专用异常。ID 零是可用反例，删除正数假设。 | explore、noExecution、execTest、emZero |
| 缓存和回源 | 严格大于容量才回源。缓存只接收非运行状态通知，切面在 update 之前。回源先按实例截取，再展开执行并过滤。不能把两条路径当等价的分页。 | lookup、fallback、accept、aspect、cacheTest |
| 过滤细节 | 作业名是全串正则。未命中作业可得空集，命中作业但缺少退出码队列时可能空指针。负上限只有进入 limit 时才触发异常。时间比较会使并列项折叠。 | lookup、queues、emMissingQueue、emNegLimit、order |
| 输出结构 | 在 HAL 中按实际资源名提取。执行主键和实例主键分别建模。日期允许为空。 | wire、projection、emJobs、emHistory、clock |
| 扩展查询 | 详情只取首触发器。enabled 按下次触发时间与一年后比较，筛选可触发空值异常。 | quartzLookup、quartzFilter、quartzTest |

对照索引逐项检查了 handler、方法、路径、路由参数和证据区间。运行时代理、框架绑定异常和后台执行保留明确限制。
