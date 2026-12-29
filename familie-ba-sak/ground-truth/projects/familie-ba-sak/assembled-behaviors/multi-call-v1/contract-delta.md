# 多 CALL Behavior 的版本内契约补充

共享 Endpoint 延用其声明版本和已有审查许可。本版本沿用 v0.2.8 的执行语义，增加下述可审查的结果记录约定。实现端须声明支持此约定，才能消费整条业务结果。本目录的离线检查器只执行有限的编排见证。

## CALL 原始记录与末端快照

`result.callTrace: {mode: REACHED_PREFIX, rawEnvelopes: PRESERVE, aggregate: BY_CALL_INSTANCE}` 声明从当前 Behavior 根进入到对应终点的按序调用记录。CALL 的 `PROPAGATE_FAILURE` 在传播时隐含同一快照语义，传播源继续指向当前的终止失败。

1. 每当 CALL 开始，写入本次 Behavior 运行身份和独立尝试记录。记录包括 `callId`、`endpointRef`、实际 route、外围循环的 `{loopId, index}` 链。循环序号以零起始，失败的当前项仍记录。跳过的调用没有尝试记录。
2. 收到信封后原样引用或不可变保存。没有信封时保留尝试并标记缺席；传输确认失败可使用适配器生成的技术失败信封，并注明本地记录和远端响应是否缺席。禁止用空成功信封替换缺席信封。
3. 末端的失败与效果视图逐个投影原始信封。前缀至少保留调用身份、源 Endpoint、Endpoint 内部发生/迭代身份、原始状态与传播来源。效果既未出现又无法确认时不得提升为未执行；保留未知。后台仍按其原执行根及实际任务执行身份关联。
4. Behavior 的 `failures` 和 `effectDisposition` 数组只装本编排本身已知的新发生或显式投影；本版本的上游/后续发生查询使用 `callTrace`。同一个步骤在不同迭代出现的信封不能合并成最后一项。外部结果消费端不支持该字段时，应按原 CALL 记录评估，不能视作扁平失败或效果数组已验收。

此补充解决有无信封、上游已提交后下游失败、以及循环第 n 项失败时的保真歧义。它不添加事务、重试或 worker 执行。现行 DSL 缺少跨 CALL 任意 FailureCollection 和 effectDisposition 的通用投影，保留原信封是本版的验收边界。

## 已解码值和只读测试探针

- `evidence.yaml#/typedAdapters` 声明所使用的共享输出和已证 typed DTO 选择。所在 HTTP 请求必须已确认业务成功。先用 exists 检查生产输出，再经命名 ACTION 投影并检查非空字段。找不到真实值、类型不合、重复选择或解码失败时，该值缺席。禁止向后续 CALL 传缺席字段。
- `response` 是共享定义的完整响应体输出。typed client 证据以对应测试的 `Ressurs<T>` 及 DTO 属性为准。完整信封必须匹配 HTTP 状态及业务成功。未证的原始 JSON pointer 不作为本版读取规则。一些测试只证明客户端正确解码，未单独断言所有属性；其余断言须有 DTO 和业务源码、相符夹具，并由后续 HTTP 用例显式重查。
- `confirmedTerminalFailure` 只识别已确认且应终止的业务拒绝、框架或技术失败；源码内部已处理失败而业务结果仍已确认时，沿源信封留下该失败并继续。
- `evidence.yaml#/runtimeProbes` 的等待检查只由测试进程执行。实际实现以独立事务调用 `BehandlingRepository.finnBehandling` 与 `SettPåVentRepository.findByBehandlingIdAndAktiv`，按捕获的等待行 ID 用 repository 读回失活及日期。探针只能确认观测到的事实。失败、缺席或结果不符时，本 Behavior 不能继续执行后序 HTTP。
- `distinctAuthorizedReviewActors` 是人工批准路径的可执行夹具闸。测试执行器从可信的授权夹具/已验证 claims 取得两名有效参与者及其角色，按与 `SikkerhetContext.hentSaksbehandler()` 一致的身份语义核对；要求分别具备经办和复核权限，且有效身份不同。无法确认则终止。它不替代 Endpoint 的真实鉴权。
- `testFixtureReady` 与 `fixtureCorrelation` 记录测试前置验证，包括归属、角色、依赖与隔离条件。它们不产生 HTTP。检查器的测试 token、DTO 和探针联机结果均为控制夹具，不证明 HTTP JSON、真实授权或数据库运行。
