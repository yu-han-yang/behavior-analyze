# Spring Batch REST 的模型约定

以 familie-ba-sak 的 0.2.8 嵌套控制流及 multi-call-v1 的调用记录语义为基础。本项目使用受限配置 `sbr-source-v1`。需要本项目的谓词和夹具适配器。没有声明能由其他项目的检查器直接执行。

## 文件与引用

- 根目录为 spring-batch-rest。所有证据的 path 相对此根。source-manifest.yaml 中的 revision 是本地仓库 HEAD，包含未跟踪模块的实际基线由 treeSha256、files 和 links 确定。auxiliary 只用来交叉核对，没有并入生产树。
- 证据短名在 assembled-behaviors/evidence.yaml 的 anchors 解析，行号从 1 起且包含两端。生产实现、原生测试源码和已生成测试源码分开标记。测试源码只能证明编写了哪些断言。
- endpoint-facts/index.yaml 的 definitionRef 相对于索引目录。每个端点只有一个权威定义。端点 flow 按源码顺序阅读，异常从实际发生处退出到匹配的 exceptions 或默认框架边界。对未确定的框架行为不补造状态码。Endpoint 是静态语义模型，检查器不模拟 Java 内部执行。
- 可选输入缺省依照 default。显式 null 与未提供不同。JobConfig 的 config 是请求体，name、properties、asynchronous 是其中的字段，不重复发送。非空 HAL 集合和类型转换规则见 evidence.yaml 的 adapters。对缺失的集合字段不自行补空数组。
- behaviors.yaml 的 classification 区分 MULTI 与 SINGLE。只按目标计数。behavior-candidates.yaml 保存每个候选的去向。pending.yaml 的标识用于引用受限用途或未纳入的候选。
- CALL 的 stage2Assessment 传递端点用途和待证项。结构 PASS 只对应 tools/check.py 覆盖的约束，semantics 为本轮内部源码复核，external 单独记录。没有独立人工审定。

## 执行顺序

1. ready 检查每个目标声明的夹具和已知输入。isolatedCore 是离线测试环境声明，不证明真实隔离。实际执行前须先验证对应 requires.meaning 条件。失败的前置检查走 precondition，零次 HTTP。
2. 同级步骤顺序执行。DECISION 的空分支表示无额外动作，合流到下一步。END 结束整个行为，包括所在循环。ACTION.READ 是测试端观测，HTTP 查询始终写成 CALL。ACTION.COMPUTE 只做选择、投影和等待控制。
3. 只解析字面量和具名引用。$behavior.inputs 取已声明输入，$calls.<id>.outputs 取已解码响应，$steps.<id>.result 取本路径的 ACTION 结果，$loop.poll.item 取当前项。读回前不得把实例 jobId 当作 execution id。body.fields 以 JSON Pointer 组装。
4. 每次 CALL 先保留尝试、路由、循环位置与原始响应。acceptedResource 要求 HTTP 200 和可解码的目标资源，执行对象要求两个有符号 64 位整型主键，以及非空作业名、状态、退出码。POST 资源的退出码不得是 FAILED。GET 读到失败作业仍可能是成功查询。
5. confirmedFailure 识别本版 HTTP 4xx、5xx 与明确传输超时，转入 PROPAGATE_FAILURE。场景以调用 ID 加 Failure 表示该隐式终点。默认分支停止于 UNKNOWN，包括无信封或无法安全使用输出。没有请求重发。记录模式为 REACHED_PREFIX，保留每次尝试，未知效果不推断为回滚。
6. readDelaysMs 在进入循环时按同步或异步选择 [0] 或 [0, 250, 250]。毫秒数是测试策略。离线只检查序列，无实际等待。仅异步 STARTING 或 STARTED 配合 UNKNOWN 或 EXECUTING 才允许重读。status 和 exitCode 同为 COMPLETED 才认定完成，同为 FAILED 才认定跟踪失败，冲突值停止并保留未知。
7. writerSnapshot 在同 JVM、独占写入的前提下读取列表副本。只比较值与次序。探针缺失时停止。禁止通过再次启动来补齐观测。

## 离线证据与结果

每个 scenario 用 offlineFixture.inputs、events 和 probes 选择合成数据。events 中的 request 是独立请求预期，不能替代流程中的绑定。responses 只保存本版判定所需的字段。检查器实际走 flow 并比对每次请求、完整 flowRefs、到达和跳过的调用、状态序列和执行 ID。flowRefs 包含每次迭代到达的节点，隐式传播由 terminal 说明。

expected.verdict 是路径判定，business 是业务结论。BLOCKED 对应 NOT_EVALUATED。ASSERTION_FAILED 表示观测与规格不符，业务效果仍用 UNKNOWN。传播失败时保留原始调用。失败执行资源、确定业务拒绝和技术错误按场景分开判定。retainedExecutionIds 只统计直接返回的执行资源中可解码的主键，不推断历史列举项都由本次行为创建。

本项目谓词、选择器和断言的精确定义见 tools/check.py。场景描述的是测试预期，离线结果不能作为 HTTP 实测、方法覆盖率或自动提取准确率。
