# Endpoint Source Fact Card 格式

## 目标

Endpoint Source Fact Card 只回答一个问题：**从某个 HTTP Endpoint 进入后，源码中实际有哪些分支，每个分支会读取什么、改变什么、调用什么，最后产生什么可观察结果？**

它不生成 Business Behavior，不把多个 Endpoint 自动合并，也不为了形成连续状态链而补充源码中不存在的状态。

使用者可以根据多张事实卡，自行决定：

- 哪些 Endpoint 属于同一 Business Behavior；
- 哪些异步 Task 或外部服务调用应纳入 Behavior；
- 哪些分支需要合并为 Scenario；
- Behavior 的业务边界应在哪里结束。

## 输出组织

```text
endpoint-facts/
├── index.yaml
└── controllers/
    ├── BehandlingController.md
    ├── FagsakController.md
    └── ...
```

每个 Controller 一个 Markdown 文件，每个 HTTP Endpoint 一个独立章节。`index.yaml` 是覆盖清单，不承载业务语义。

## 单个 Endpoint 的固定结构

```markdown
## POST /api/example/{id}

### 1. 基本信息

- Operation ID：...
- Handler：ExampleController.handle
- 源码入口：src/.../ExampleController.kt:42
- 类型：LOCAL_STATE_CHANGE | CROSS_SERVICE | ASYNC_TRIGGER | READ_ONLY | MIXED | TECHNICAL
- 分析状态：SOURCE_TRACED | PARTIAL | NEEDS_REVIEW

### 2. 实际作用

用 1–3 句话说明该 Endpoint 对业务真正做了什么，不复述方法名。

### 3. 输入与前置检查

- 路径、请求体、Header、认证主体等输入。
- 权限检查、参数校验、业务 guard。
- 每项说明失败结果和源码证据。

### 4. 公共执行链

Controller → Service → Repository/Client/Task/Event 的实际顺序。

### 5. 分支

#### B1：分支名称

- 条件：源码中的真实条件。
- 条件来源：请求值、Repository 读取、远程返回或前序计算。
- 执行路径：按顺序列出关键方法。
- 读取：读取的业务对象和用途。
- 本地持久化影响：创建、更新、删除；无法证明前态时明确说明。
- 外部影响：HTTP/RPC/Kafka 等真实边界调用。
- 异步后续：创建的 Task、发布的事件及后续 Handler。
- 返回结果：HTTP response 或异常。
- 事务可见性：COMMITTED、ROLLED_BACK、REMOTE_EFFECT_REMAINS、UNKNOWN 等，并说明证据。
- 源码证据：精确路径、行号、symbol。

### 6. 状态与数据影响汇总

只汇总各分支已证明的事实，区分：

- 本地持久化状态；
- 仅内存赋值；
- 外部系统状态；
- 持久化 Task/Event；
- 未知或依赖框架合同的效果。

### 7. 跨服务与异步关系

列出目标服务、endpoint/topic、请求关键字段、correlation、返回值用途，以及异步后续入口。

### 8. 失败与部分成功

列出：

- 写入前失败；
- 事务内失败；
- 本地提交后失败；
- 远程成功但本地失败；
- 重试、幂等和补偿的不确定性。

### 9. 组装 Behavior 时需要人工决定的事项

只列出边界选择和未知项，不替使用者做 Behavior 合并。

### 10. 证据范围与置信度

- 已追踪到的最深调用点。
- 未进入源码或依赖外部合同的部分。
- HIGH | MEDIUM | LOW。
```

## 分支划分规则

一个分支必须对应至少一种可观察差异：

- 是否创建、修改或删除本地持久化对象；
- 是否调用外部系统；
- 外部请求内容或目标不同，并影响业务处理；
- 是否创建 Task 或发布 Event；
- 返回值、异常或 HTTP 状态不同；
- 已提交效果不同；
- 循环失败位置造成已完成前缀不同。

仅日志文本、局部变量名或不影响任何后续计算的技术差异不单独划分分支。

多个正交条件不能为了减少数量而错误合并。例如：

- 是否存在旧实例；
- 是否创建 Task；
- 是否调用外部服务；

三者必须分别说明，必要时使用分支矩阵，而不是编造一个包含全部效果的“成功分支”。

## 状态事实规则

1. 只记录源码可证明的状态。
2. 新对象使用 `不存在 → 创建/持久化`。
3. 查询 guard 可以证明前态时，记录具体前态。
4. 请求值覆盖写入但旧值未知时，写成“旧值未知 → 请求值”，不伪造 `CURRENT_*`。
5. 同类型不同实例必须区分，例如 `newBehandling` 和 `previousActiveBehandling`。
6. 只发生内存赋值时不能写成持久化状态变化。
7. 事务回滚后的本地写入不能列为最终可见效果。

## Interaction 规则

每个真实跨进程调用至少说明：

- 调用方组件；
- Client/Producer；
- 目标服务或 Topic；
- 方法、endpoint 或消息类型；
- 请求关键字段从哪里来；
- 返回值如何影响后续执行；
- 失败如何传播或恢复；
- correlation、幂等和重试是否可证明。

本地方法调用和 Spring application event 不作为跨服务 Interaction。

## 异步关系规则

Endpoint 创建 Task/Event 时，事实卡至少列出：

- Task/Event 类型；
- payload 中的业务标识；
- 持久化或发布位置；
- 对应 Handler/Consumer；
- Endpoint 是否等待其执行；
- 后续成功或失败是否会改变当前 HTTP 返回。

后续 Handler 的内部行为不强行展开到当前卡片中；如果它对手工组装 Behavior 很重要，使用独立 Continuation Card 或直接引用其源码入口。

## 只读 Endpoint

只读不等于没有业务意义。READ_ONLY 卡片仍需说明：

- 查询条件和权限边界；
- Repository 或跨服务读取；
- 结果过滤、聚合和转换分支；
- NOT_FOUND、空结果或远程失败；
- 是否有隐藏的缓存、审计或其他写入。

## 不确定性

以下内容没有源码或框架合同证据时必须标为 `NEEDS_REVIEW`：

- Spring proxy 的精确提交时点；
- 外部 Task 框架的持久化、重试和回调语义；
- 远端服务的幂等和一致性；
- 动态分派无法唯一解析；
- 配置决定的实际目标；
- Feature Flag 下无法确定的运行分支。

不确定项不会阻止事实卡交付，但必须显式展示，不能补成确定事实。

## 禁止内容

Endpoint Fact Card 中禁止生成：

- Behavior ID；
- 自动合并后的跨 Endpoint Scenario；
- 为保持状态连续而虚构的 from/to；
- 根据方法名猜测的业务结果；
- “当前 Behavior 未引用”之类循环排除理由；
- 没有源码证据的事务提交、幂等或补偿结论。
