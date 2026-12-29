# Quartz Manager · Ground truth behavior model

本版基于 Web Showcase 4.0.9 的[固定源码](../source-manifest.yaml)。[机器可读模型](behaviors.yaml)采用 [0.2.8 与项目约定 qm-source-v1](../dsl-contract.md)，已完成源码复核和离线场景检查。尚未进行真实服务联跑和独立审定。

## 行为与场景

[活动图](../views/activities/core.md)展示主要分支。下表的 ID 均省略 behavior. 前缀。

| ID | 业务目标 | 分类 | 场景 | 正向 |
|---|---|---|---:|---:|
| [access](behaviors.yaml#L7) | 登录并验证管理端访问权 | MULTI | 6 | 1 |
| [start](behaviors.yaml#L531) | 首次启动并核对调度器 | MULTI | 8 | 1 |
| [maintenance](behaviors.yaml#L1232) | 暂停并恢复调度 | MULTI | 10 | 2 |
| [shutdown](behaviors.yaml#L2375) | 关闭并确认终态 | MULTI | 7 | 2 |
| [create](behaviors.yaml#L3047) | 创建简单触发器并读回绑定 | MULTI | 11 | 2 |
| [revise](behaviors.yaml#L4386) | 调整既有触发器的重复计划 | MULTI | 14 | 2 |
| [inspect](behaviors.yaml#L5905) | 从跨组清单定位简单触发器 | MULTI | 5 | 1 |
| [status](behaviors.yaml#L6510) | 查看调度器状态 | SINGLE | 5 | 4 |
| [catalog](behaviors.yaml#L6887) | 发现作业类 | SINGLE | 3 | 2 |
| [inventory](behaviors.yaml#L7174) | 列举触发器键 | SINGLE | 3 | 2 |
| [snapshot](behaviors.yaml#L7464) | 查看已知简单触发器 | SINGLE | 3 | 1 |

- 按管理 API 统计有 7 个多调用目标。只统计调度器和触发器时有 6 个，另一个是 access。其他目标独立提供授权夹具。
- 多调用目标含 61 条场景，11 条正向、10 条条件拦截、40 条反例。按离线请求轨迹计，其中 45 条到达至少两次调用。其余路径提前结束。
- 单调用目标含 14 条场景，9 条正向、5 条反例。合计 75 条场景，20 条正向、10 条条件拦截、45 条反例。输入约束检查和模型变异检查另计。场景数量不代表线上执行次数或成功率。

## 复核过程

1. [端点清单](../endpoint-facts/index.yaml)保留 14 个 HTTP 处理方法和 2 个过滤器入口。按随附 OpenAPI 纳入 11 个管理操作，另有 2 个辅助和 3 个演示操作。后台执行单列在 [fire](../endpoint-facts/continuations/fire.yaml)。[端点复核](../reviews/endpoint-review.md)记录路由、参数、状态投影及依赖语义的修正。
2. [候选决策](../behavior-candidates.yaml)逐项记录取舍。共接受 11 项，合并 3 项，拒绝 6 项，待证 2 项，范围外 2 项。[操作映射](operation-mapping.yaml)列出各目标共享的端点。
3. [证据表](evidence.yaml)定位实现与测试源码。[行为复核](../reviews/behavior-review.md)解释如何根据实现和反例修正流程。例如首次启动与关闭都会遇到 STOPPED，须结合实例前提和 triggerKeys 区分。重排后须重新查询原作业和新计划。
4. 用[合成夹具](fixtures.yaml)离线回放模型，见[验收记录](../reviews/acceptance.md)。[待核验清单](pending.yaml)包括运行环境假设和两个待证候选。执行次数与旧键缺失时的 PUT 结果均未作为已确认目标。
