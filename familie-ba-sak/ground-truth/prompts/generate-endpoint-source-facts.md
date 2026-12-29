# 从源码生成 Endpoint Source Fact Cards

## 项目参数

```text
PROJECT_ROOT=/Users/yangyuhan/behavior-analyze/familie-ba-sak
SOURCE_ROOT=/Users/yangyuhan/behavior-analyze/familie-ba-sak/src
HTTP_CENSUS=/Users/yangyuhan/behavior-analyze/familie-ba-sak/ground-truth/projects/familie-ba-sak/census/operations.yaml
FORMAT=/Users/yangyuhan/behavior-analyze/familie-ba-sak/ground-truth/spec/endpoint-source-fact-format.md
OUTPUT_ROOT=/Users/yangyuhan/behavior-analyze/familie-ba-sak/ground-truth/projects/familie-ba-sak/endpoint-facts
```

## 任务

从当前固定的 `src/` 中，为 Operation census 的全部 HTTP Endpoint 生成易读、可人工复核的 Endpoint Source Fact Card。

每张卡只描述一个 Endpoint 的源码事实：入口、实际作用、输入、权限与校验、公共调用链、分支、读取、本地持久化影响、跨服务调用、异步后续、返回、异常、事务可见性和不确定项。

不要生成 Business Behavior，不自动合并多个 Endpoint，不生成跨 Endpoint Scenario。使用者会根据这些事实卡手工组装 Behavior。

## 输入边界

允许读取：

```text
src/
ground-truth/projects/familie-ba-sak/census/operations.yaml
ground-truth/spec/endpoint-source-fact-format.md
```

禁止读取：

```text
任何 Business Behavior 提取 Skill
business-behavior/
annotations/
calibration*/
source-oracle*/
历史 Ground Truth 和审查报告
待评价 DSL、Behavior、Scenario 或覆盖率输出
```

源码是唯一业务事实来源；census 只提供 Endpoint 分母和入口位置。

## 输出方式

按 Controller 分批分析和输出：

```text
endpoint-facts/controllers/<Controller>.md
```

`endpoint-facts/index.yaml` 中每个 HTTP Operation 必须有一条记录，状态只能是：

```text
PENDING
SOURCE_TRACED
PARTIAL
NEEDS_REVIEW
```

完成一个 Controller 后立即更新对应索引项。不得先批量生成空洞模板后将状态标为完成。

## 分析步骤

对每个 Endpoint：

1. 阅读 Controller 方法、类级路由、方法路由、参数、返回类型和异常处理。
2. 追踪每个直接调用到 Service、Repository、Client、Producer、Task/Event 创建点。
3. 对接口分派、扩展函数、scope function、重载和动态调用进行源码核实；无法唯一解析时写入不确定项。
4. 独立枚举 if、when、Elvis、early return、throw、catch 和业务循环。
5. 只保留会改变业务效果、请求内容、返回、失败方式或已完成前缀的分支。
6. 对每个分支分别记录读取、写入、外部调用、Task/Event、返回和事务结果。
7. 区分持久化写入、内存赋值、远程效果和框架未知效果。
8. 检查 Service 事务返回后 Controller 是否仍可能失败。
9. 检查远程成功、本地失败、部分成功、重试和幂等风险。
10. 按 `endpoint-source-fact-format.md` 写成中文事实卡。

## 分支完整性

不能只写 MAIN/FAILURE。至少检查：

- 输入合法/非法；
- 权限允许/拒绝；
- 查询为空/单个/多个；
- 已存在/不存在；
- active/inactive 或真实状态枚举分支；
- Feature Flag 开/关；
- 远程成功/业务失败/技术失败；
- Task/Event 创建/不创建；
- 循环 zero/first/middle/last 在效果不同时的路径；
- 事务内失败与事务提交后失败。

只有源码真实存在且影响可观察结果时才记录。

## 实际作用的写法

“实际作用”必须回答业务结果，例如：

```text
为给定 fagsak 创建或复用一个 behandling；创建新 behandling 时同时建立初始 vedtak，可能停用旧实例并创建后续任务。
```

不要写成：

```text
调用 BehandlingService.opprettBehandling 并返回结果。
```

## 状态影响

- 新实体：`不存在 → 持久化`。
- 有 guard 的更新：使用真实 guard 值作为前态。
- 旧值未知：`旧值未知 → 请求/计算结果`。
- 删除：说明是否先验证存在。
- JPA dirty checking：只有加载受管实体且事务证据充分时才能认定。
- Task metadata 等普通对象赋值默认只算内存赋值，除非框架持久化可证明。

不要为了方便手工组装 Behavior 而虚构连续状态链。

## 跨服务调用

沿 wrapper 追到实际 Client/Producer，记录真实 endpoint/topic、request value-flow、response 用途和异常处理。wrapper 和 transport 是同一次 Interaction，不重复计数。

本地 Spring event、普通 Service 调用不是跨服务 Interaction。

## 异步后续

Endpoint 创建 Task/Event 时，列出类型、payload 业务标识、持久化/发布点、对应 Handler 和是否影响当前 HTTP 返回。不要自动把 Handler 内部流程并入当前 Endpoint；可以在“人工决定事项”中建议关联。

## 事务

只记录源码和本仓库可证明的事务边界。以下情况显式标记未知：

- Spring proxy 的精确 commit 时点；
- 外部 Task 框架事务；
- 远端一致性和补偿；
- retry 后 correlation 是否稳定。

远程 HTTP 成功不能被本地数据库 rollback 撤销。

## 质量门槛

每个 `SOURCE_TRACED` Endpoint 必须满足：

- 路由、方法和 handler 与 census/source 一致。
- 至少给出入口和最深效果点两端的源码证据。
- 所有改变可观察效果的分支均有记录或明确说明无法解析。
- 每个持久化影响都有 Repository、实体管理或框架证据。
- 每个 Interaction 有真实 Client/endpoint/topic 证据。
- 没有 Behavior ID 或自动合并 Scenario。
- 没有 `CURRENT_*`、`REQUESTED_*` 等占位状态。
- 事实卡可由不了解源码的使用者直接阅读。

无法满足时使用 `PARTIAL` 或 `NEEDS_REVIEW`，并具体说明缺口。

## 每批完成后的自查

1. Controller 中所有映射方法是否都已进入索引。
2. 是否遗漏类级路由。
3. 是否把日志或 DTO 转换误写为业务效果。
4. 是否把请求值误当成已知前态。
5. 是否遗漏远程调用或 Task/Event。
6. 是否将多项正交条件错误合并。
7. 是否存在事务提交后仍可能失败的代码。
8. 是否为每条关键事实提供可点击的源码位置。

## 最终报告

全部 HTTP Endpoint 完成后报告：

- Census HTTP 总数。
- SOURCE_TRACED、PARTIAL、NEEDS_REVIEW、PENDING 数量。
- Controller 文件数量。
- 本地写 Endpoint、跨服务 Endpoint、异步触发 Endpoint、只读 Endpoint 数量。
- 所有 NEEDS_REVIEW 的具体原因。
- 未覆盖 Endpoint 必须为 0；无法完成的也要以 NEEDS_REVIEW 占位，不能从索引消失。

最终结论只能说明 Endpoint 事实卡已经可供人工组装 Behavior，不能宣称 Business Behavior Ground Truth 已完成。
