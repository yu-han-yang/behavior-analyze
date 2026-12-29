# Spring Batch REST · Ground Truth

本版以 Core 示例 `example/api` 为边界，评估跨调用提取时使用前五项。最后四项独立评估单次调用。端点共用同一套定义。所有场景均为离线规格。

| 行为 | 业务目标 | 类别 | 场景 | 正向 |
|---|---|---|---:|---:|
| [discover](behaviors.yaml#L7) | 从注册表中选择目标并同步执行 | MULTI | 6 | 1 |
| [track](behaviors.yaml#L523) | 按新执行 ID 核实终态 | MULTI | 20 | 4 |
| [history](behaviors.yaml#L1855) | 在按退出码筛选的历史中确认本次执行 | MULTI | 7 | 2 |
| [inspect](behaviors.yaml#L2463) | 从失败历史定位一条失败执行并核对详情 | MULTI | 5 | 1 |
| [contrast](behaviors.yaml#L2960) | 同一人员作业分批使用不同参数，验证结果隔离 | MULTI | 7 | 1 |
| [catalog](behaviors.yaml#L3853) | 查看注册作业清单 | SINGLE | 2 | 1 |
| [submit](behaviors.yaml#L4081) | 启动已知人员作业 | SINGLE | 3 | 2 |
| [snapshot](behaviors.yaml#L4416) | 查看已知执行的当前状态 | SINGLE | 2 | 1 |
| [filter](behaviors.yaml#L4683) | 按作业、退出码和每作业上限查看执行记录 | SINGLE | 3 | 2 |

## 如何使用

1. 从 [活动图](../views/activities/core.md) 查看流程，或直接读取 [behaviors.yaml](behaviors.yaml) 中的 inputs、requires、constraints、flow、scenarios。
2. 通过 endpointRef 定位 [端点索引](../endpoint-facts/index.yaml)。从 [证据表](evidence.yaml) 的 anchors 追到原始源码和原生测试。每个引用都标注了来源种类。
3. 对照 [候选清单](../behavior-candidates.yaml)、[操作映射](operation-mapping.yaml) 和 [待证项](pending.yaml) 判定适用范围。阅读 [项目契约](../dsl-contract.md) 了解类型、调用记录和终止规则。
4. 按 [验收记录](../reviews/acceptance.md) 复跑。源码复核分别记录在 [端点审查](../reviews/endpoint-review.md) 和 [业务审查](../reviews/behavior-review.md)。

## 计数和限制

MULTI 的正向路径至少执行两次 HTTP 调用。其中 contrast 两次使用相同 POST，其余四项使用不同端点。若实验严格要求不同端点，仅统计后者。同步与异步、缓存与回源、不同失败条件均按场景计，不新增目标。

5 个多调用目标共 45 个场景。发现与启动、完成确认、历史可见性、失败定位和跨批参数隔离具有不同的最终断言。inspect 和 filter 需要预置失败执行，contrast 需要同 JVM 只读探针，均不保证仅靠默认部署的外部 HTTP 即可复现。
