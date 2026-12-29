# Stage 4 Behavior 组装摘要

| 项目 | 组装结果 |
| --- | ---: |
| 已处置候选 | 62 |
| Behavior | 141 |
| HTTP 调用实例和去重 Endpoint | 144 |
| 冻结组装的 HTTP 入口 | 1 |
| 独立 continuation 执行根 | 36 |
| 保留受限源码片段的 continuation | 2 |
| 仅供源码定位的 continuation | 1 |
| Stage 3 单列定义 | 25 |

一次请求有可独立观察的业务结果时，以该结果为 Behavior 边界。暂停维护的三个操作，以及正式与 dry-run 对账入口，分别用一个 Behavior 内的互斥选择表示。业务选择由调用者提供，后续请求各自运行共享定义的认证、权限和状态检查。待证的跨请求关联保留独立入口。两个路由并存时，CALL 选用首条源码声明路由，逐候选记录保留同一 handler 的其他路由。

| Stage 3 关系范围 | 数量 | Stage 4 处置 |
| --- | ---: | --- |
| CONDITIONAL_WITH_EVIDENCE | 44 | 36 条 Task 保存与独立派发边界，3 条内存派发边界，2 条独立引擎回调，2 条独立请求条件关联，1 条实际读取状态关联 |
| DIRECT_SERVICE_IN_ORIGINAL_ROOT | 3 | 留在原执行根，人工 HTTP 仅作源码定位 |
| BLOCKED | 19 | 保留具体阻塞原因和解除条件 |
| SOURCE_OBSERVATION_ONLY | 4 | 保留生产侧源码观察和目标输入限制 |

[权威 Behavior](behaviors.yaml) · [62 个候选及 70 条关系逐项处置](../reviews/stage-4-disposition.yaml) · [独立复审交接](../reviews/stage-4-handoff.md)

## 外审整改

现行交付的 144 个 CALL 均按首匹配结果生成互斥场景。默认 UNKNOWN 区分有信封和无信封，效果条件先检查信封及其效果字段。原受审范围的第 145 个 CALL 为业务伙伴按名称查询。该入口冻结组装，候选仍保留按组织号查询。共享定义及原始信封可用于定向审计，现行 Behavior 无按名称查询的调用、传播、场景或效果消费。 [外审原报告](../reviews/stage-4-external-review-2026-11-14-123856.md) · [整改与复审路径](../reviews/stage-4-handoff.md)

## 旧文件迁移

| 历史路径与现行权威路径 | 历史字节归档 | 原 SHA-256 |
| --- | --- | --- |
| `assembled-behaviors/behaviors.yaml` | [legacy/behaviors.yaml](legacy/behaviors.yaml) | `432428b7aee228be45ed4dd8e9513c84d86c19d95965abbfb4ca0e8e7cc896c7` |
| `assembled-behaviors/assembly-summary.md` | [legacy/assembly-summary.md](legacy/assembly-summary.md) | `fb3a4555697dd076828d3466f89cd955d1e71e1b75af031bd1bbe613e696a797` |

46 个旧条目保存在归档中。旧路径由新权威文件接替。源码清单继续记录原路径的历史摘要，可按表中路径重核归档。
