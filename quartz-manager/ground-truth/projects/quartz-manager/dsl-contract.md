# Quartz Manager · 模型约定

模型沿用 familie-ba-sak 的 0.2.8 嵌套流程和 multi-call-v1 的调用记录语义。项目配置为 `qm-source-v1`。本版使用 FORM、过滤器入口、条件引用和命名谓词，消费端须支持这些约定。行为 YAML 是流程定义，文档和活动图仅供阅读。

## 文件与身份

- 文件路径相对于 quartz-manager。source-manifest.yaml 同时标识本地 Git HEAD、WFD 上游版本和实际工作树。目录链接按目标字符串计入摘要，不跟随链接重复计算文件。auxiliary 对 OpenAPI、类清单和生成测试另存摘要。
- endpoint-facts/index.yaml 中的 definitionRef 相对索引所在目录。CORE 为管理 OpenAPI 组，SUPPORT 为隐藏的身份或过滤器操作，DEMO 为示例路由。ANY 表示匹配器未显式指定 HTTP 方法，不代表已验证所有动词。WebSocket 另列于 excludedTransports。
- [证据表](assembled-behaviors/evidence.yaml) 的 anchors 以首尾均包含的一基行号定位，区分生产代码、原生测试源码和生成测试源码。dependencyEvidence 给出依赖版本依据。review.structure 表示本版脚本检查范围，external 单独表示独立复审状态。
- Endpoint 描述单次请求。flow 只展开本项目中可见的步骤与关键条件，exceptions 适用于步骤抛错的路径。认证、绑定失败会在业务调用前终止。没有明确映射时保留 UNKNOWN。后台执行有独立的 [fire 定义](endpoint-facts/continuations/fire.yaml)，不作为同步成功的组成条件。

## 参数和执行规则

1. 输入来源为 HEADER、PATH、BODY 或 FORM。config 表示整个请求对象，其余 BODY 项为子字段。Authorization 的 requiredForProfile 表示本版测试策略。access 使用表单及本次令牌，其他目标的授权头来自可信夹具。所有示例凭据均为占位符。
2. ready 在发起请求前检查测试环境声明和输入。运行环境必须兑现 requires.meaning 里的隔离条件，离线 isolated 只代表夹具声明。失败走 precondition，零调用。关闭场景必须使用可销毁的独立上下文。所有控制 GET 都禁止缓存、预取和自动重发。
3. 流程列表按顺序执行。DECISION 只进入一个分支，空分支表示无额外动作。END 终结整个流程。CALL 只绑定请求、引用端点并处理响应。ACTION.COMPUTE 负责类型投影和唯一选择。没有需要循环的工作流，不用等待或重复请求推断触发次数。
4. $behavior.inputs、$calls.<步骤>.outputs、$steps.<步骤>.result 分别表示外部输入、已解码的调用输出和已执行动作的结果。常量用 literal。唯一有条件跨分支引用的是 revise.seed。prepare 和 seeded 使用同一个不可变布尔输入，只有首次分支成功且条件为真才能访问 seed 的 JobKey。
5. acceptedResource 对控制命令要求 204 与空体，对创建要求 201 与可解码触发器，对其余纳入目标的请求要求 200 与对应载荷。调度快照必须含 triggerKeys，显式 null 与空数组严格区分。PUT 可仅提供父类身份投影，重复参数必须由独立 GET 验证。
6. confirmedFailure 覆盖明确的 HTTP 4xx、5xx 及已确认传输超时。PROPAGATE_FAILURE 终点写作调用 ID 加 Failure。响应缺席、无法解码和未知成功码由 default 立即终止。保留所有到达的调用及原始响应，包括失败或缺席尝试。不得推断跨请求回滚。离线原始响应是合成夹具，实际运行如需持久化必须移除凭据。
7. expected.verdict 是测试路径判定，business 是业务结论。BLOCKED 表示前置拦截，ASSERTION_FAILED 表示观察值不符合预期。两者分别对应 NOT_EVALUATED 与 UNKNOWN。注入的 400 和 404 按明确业务拒绝处理，技术失败和远端效果不确定时保留 UNKNOWN。

## 本版约束与场景

- matchesPhase 检查预置的调度器 name 和 instanceId。FRESH 要求 STOPPED 和存在的键集合，CLOSED 要求 STOPPED 和显式 null。LIVE 表示运行或待机。这些是隔离环境的联合断言，不能仅靠 DTO 确定实例代次。
- uniqueClass 要求目录中唯一目标，uniqueDefault 按完整默认组键唯一选择。matchesPlan 核对 TriggerKey、JobKey、JobDetail 类名、重复次数与毫秒间隔、数据映射、misfire 数值和零次触发。正向见证固定未运行的 scheduler 和 FIRE_NOW 枚举，其他策略只在端点层记录。新建作业键取实际响应，不从触发器名称构造。现有计划重排以第一次 GET 为归属基线。
- offlineFixture 使用 [fixtures.yaml](assembled-behaviors/fixtures.yaml) 的命名请求和合成响应。请求模板独立于实际 flow 绑定。每次回放从输入和前序结果重新构造请求，比较方法、路径、头、表单与 JSON。flowRefs 为已核对的路径回归记录，httpCallSequence 和 skippedCalls 区分实际请求与未走分支。
- 控制器校验的正常输入与故障注入分开。beanCases 只复现固定日期形状的字段约束子集，日期相等表示通过前置校验，不承诺 Quartz 一定能生成首次触发时间。
- 精确谓词和离线解释器见 [check.py](tools/check.py)。它不执行 Java、认证、调度存储或消息传递。
