# Stage 4 独立复审交接

复审对象为当前 [Behavior](../assembled-behaviors/behaviors.yaml) 和 [逐项处置](stage-4-disposition.yaml)。Stage 3 的独立外审于 2026-11-13 14:33:37（UTC+08:00）正式登记为 `PASSED`。受审候选 SHA-256 为 `d9b4a0627396f375373b3b00c1f0ad4e70ea8fc08b314134a5e55b456240da05`。源码 revision 为 `07df01fce9192507bb9114e052e086fd794a44dc`，源码树 SHA-256 为 `3ac3aa95c947378a5ee3623610307950b465e60bab97c5fcfcc8e46b3f9fa4a7`。源码及依赖元数据基线通过。 [外审证据](stage-3-external-review-2026-11-13-143337.md) · [候选](../behavior-candidates.yaml) · [契约 v0.2.8](../dsl-contract.md)

## 校准与全量组装

校准使用案件与处理、等待维护、身份变更三个候选。六个 HTTP 入口归入四个 Behavior，覆盖独立入口拆分、独立请求的当前状态关联、Task 保存和异步激活。随后扩展到全量候选。原受审范围为 142 个 Behavior 和 145 个 HTTP CALL。整改后为 141 个 Behavior 和 144 个 HTTP CALL。逐项记录覆盖 148 次 Endpoint 用途（147 次组装、1 次冻结）和 46 次 continuation 用途，其中两个 continuation 仅保留受限片段。另有一个定位定义。

共享定义使用各自声明版本。逐用途引用 Stage 2 个人记录和允许的路径、输入、输出、可用条件、未决项及禁止依赖结论。Behavior 直接引用实际共享 Endpoint，源根内部的循环、分支、事务与捕获仍从共享定义读取。后台根以其自身的共享定义建模，在处置文件索引触发、输入、终点与关联边界。 [组装摘要](../assembled-behaviors/assembly-summary.md)

## 优先复审路径

| 路径 | 观察与反例 |
| --- | --- |
| 暂停、更新与恢复 | 同一可信 `Long behandlingId` 由调用者提供。更新和恢复独立重查活跃记录并执行自己的守卫。缺少记录、选中不同处理、更新内容无变化或状态不可恢复时，条件关联不成立。 |
| 正式与 dry-run 对账 | 两个替代入口分别安排 start。finder 分块和 close 的保存点按共享 start 根追踪。close 独立查询同一 UUID 下实际读到的块，并检查与 data 相同的 chunkNr、`erSendt=true`、无未发送块及 Batch 尚未 FERDIG。空查询可进入 close 自身后续分支，data 到 close 的关联仍跳过。 |
| Task、线程与回调 | 构造和保存按生产节点定位。仅观察到 Task 保存时，后台开始及完成仍未知。实际引擎传入同一 Task 后进入独立 worker。框架 onCompletion 需要实际回调。内存派发按原闭包捕获与实际开始、返回分别判定。 |
| 决定、信件与到期恢复 | 三个直接服务调用留在原根。自动决定四处保存继续继承对应 worker 绑定阻塞。人工信的暂停发生在原发送根，到期恢复保留当前迭代的真实等待记录和 ID。 |
| 效果身份 | 复审实际 CALL id 与共享效果 id，以及归档 Map、分发和批量保存的外层到内层迭代顺序。后台执行关联缺席时仅保留生产侧效果及实际可证处置。 |

## 待证范围

- 19 条阻塞关系和 4 条源码观察留在逐项处置。生产出生入口、诊断协程、支付回执统计投递、超期撤销的根绑定各有单独定位。超期撤销的额外 payload 根输入需与实际 Task 内解码统一。支付统计 worker 的 payload 投影需保留实际 Task metadata 写回。两处目前仅登记独立源码片段。
- 年龄自动信件继续只作定位，税务测试继续冻结独立组装。9 条历史 outbox 裸 ID 维持 `NOT_ADOPTED`。独立 outbox 轮询须实际读到目标行才可断言该行的后续效果。
- 按名称查询业务伙伴的共享定义在第 1846、1969 行重复声明 `pageRead`，原信封和失败传播也涉及歧义身份。该入口整体冻结组装。共享定义及其原始信封保留为审计证据。 [共享定义](../endpoint-facts/definitions/op.http.samhandler-controller.sok-samhandlerinfo-fra-navn.yaml)
- v0.2.8 没有通用的跨 CALL 失败和效果信封集合投影，也没有可把独立 continuation 当作 Behavior CALL 的路由/输入语义。原调用信封和独立后台根保留各自的失败及效果身份。Behavior END 的失败列表只记录该编排新增的失败。三个源定义允许 nullable body 且缺席行为未定，本轮采用显式 body，保留可声明的 null。
- 本轮核验基于固定源码和离线反例。运行时的数据库可见性、任务引擎完成、外部投递及依赖 wire 仍需相应证据。

## 2026-11-14 首次发布的内部核验

- 逐候选核对 194 次用途与 70 条关系。候选 `stage4Scope.conditionalRelationshipIds` 包含 44 条条件关系和 3 条原根直接服务关系。检查器按受审 `stage4Use.mode` 对两类分别核验。
- 暂停 Behavior 补齐人工信发送、到期恢复、统计 outbox 三个候选的独立用途引用。已复核每条用途的共享定义版本、源码路径、方法、路由及现有 CALL。人工信暂停与到期恢复仍在各自原执行根，outbox 关联继续阻塞。
- Stage 2 登记后清单逐字节复核了 256 个文件。历史契约和台账采用 Stage 3 已记录的迁移例外。只有匹配登记后清单哈希的 `stage-2-batch-0.yaml` 至 `stage-2-batch-3.yaml` 的 `/records/<index>` 引用沿用 Stage 2 的 `CSafeLoader`。批次 1 第 55517 行的重复键在根层，`task.konsistensavstem-data` 使用正式 `/records/61`。批次 3 同样存在根层重复键，批次 0 的历史记录 `/records/13`、`25`、`26`、`31` 有重复字段。按有效记录复核 ID、定义引用、审查状态和用途。新交付 YAML 保持严格重复键检查。
- 离线检查通过 1,204 个 CALL 和输入反例、19 个暂停和对账反例、214 个条件关系门槛反例，并核对 36 条仅保存 Task 的边界。外审待独立复审。

## 2026-11-14 12:38:56 外审整改及定向复审

原外审为 `CHANGES_REQUESTED`。原文按附件字节保存，受审哈希原表及正式发布回执保留。Stage 4 整改登记为 `VERIFIED_INTERNAL`，等待独立定向复审。 [原外审报告](stage-4-external-review-2026-11-14-123856.md) · [台账及发布哈希](../reconstruction-progress.yaml)

| 发现 | 整改及关闭证据 |
| --- | --- |
| 缺席信封的默认引用 | 每个在用 CALL 的默认场景拆为有信封与无信封，均使用契约条件。无信封场景只断言 UNKNOWN。效果 `when` 依次检查信封和 `effectDisposition` 的存在性，再按 CALL id 和实际迭代选择效果实例。有效信封保留原失败与效果。 |
| 成功与传播场景冲突 | 场景条件由实际入口保护条件及有序 `resultHandling` 分支派生。较晚分支排除所有更早命中。成功字段与终止技术失败同现时唯一命中传播。已处理局部失败随正常结果时唯一命中正常场景，保留同一原信封。追缴预览绑定为必需的非空 DTO，`fritekst` 是非空 String。 |
| `pageRead` 原信封的歧义身份 | 冻结按名称查询的组装用途。删除该 Behavior 和 `invoke` 后，从权威 Behavior 与所有在用处置中检查引用，禁止其响应、传播、场景或效果作为 Stage 4 消费。逐项处置保留审计定位。按组织号查询仍可独立组装。 |

### 按名称查询的源码边界

| 定向对照 | 可观察边界 |
| --- | --- |
| 三个搜索条件均缺席 | 控制器拒绝，未进入分页。 |
| URI 创建失败或前置日志失败 | 已进入外层 `page`，当前页仍未到实际 `pageHttpRequest`。 |
| POST 超时 | 当前索引的请求结果未知，不能推断远端是否收到。 |
| 收到响应后转换或成功日志失败 | 当前索引的响应已观察，业务路径失败。 |
| 前页成功、当前页失败 | 前页观察保留其索引，当前页按失败位置记录，后续页未执行，聚合结果未返回。 |

源码定位为 `SamhandlerController.kt:45–61`、`InstitusjonService.kt:28–37`、`SamhandlerKlient.kt:35–44`、`EksternTjenesteKaller.kt:35–49,74–80`。共享定义中 17 处效果引用展开为 14 个独立条目。定向修复应只保留真实 POST 的生产身份，逐条校对成功、失败、传播及量化引用，保留实际页索引并独立复审。以上为源码顺序和有限输入对照，冻结入口的原信封仅作证据。

### 核验范围

正式范围为 62 个候选、141 个 Behavior、144 个 HTTP CALL、194 次用途（含 1 次冻结）和 70 条关系。检查器按实际首匹配求值选中终点的效果条件和场景断言，并核对唯一命中的结果场景。变异对照检出移除信封保护、恢复冲突成功场景及重新消费歧义效果。新交付 YAML 拒绝合并键。受审历史定义可读取单一合并键，历史批次的哈希及精确记录兼容规则沿用。

## 复验

从项目根目录运行以下命令。运行结果、文件摘要及外审状态以台账 Stage 4 记录为准。

```sh
python3 -B ground-truth/projects/familie-ba-sak/reviews/stage-0-audit.py --verify-source
python3 -B ground-truth/projects/familie-ba-sak/reviews/stage-4-check.py
```

[阶段台账](../reconstruction-progress.yaml)

## 2026-11-14 18:23:01 独立复审登记与 Stage 5 交接

Stage 4 独立定向复审正式登记为 `PASSED`。本节为外审后的登记补充，前文保留各历史时点的状态。受审 Behavior SHA-256 为 `b4f6b6ca6d6a29617e4a49086063d1ef4d60f1cf0e4355073bc21a2927aff948`。本页受审版本 SHA-256 为 `ae275dc6adfe913e1ff11a7c17bc0bcb61dabe69e47595e9a2d5a6b5514bc4fc`，登记后版本哈希见台账。 [定向复审登记](stage-4-external-review-2026-11-14-182301.md) · [台账](../reconstruction-progress.yaml)

| Stage 5 可验证范围 | 数量 |
| --- | ---: |
| Behavior | 141 |
| HTTP CALL | 144 |
| 独立 continuation 根 | 36 |
| 条件关系 | 44 |
| 原执行根内直接服务调用 | 3 |

继续继承 19 条阻塞关系、4 条仅源码观察及自动决定四处 worker 绑定阻塞。业务伙伴按名称查询和税务测试保持冻结，年龄自动信件仅作源码定位，9 条历史 outbox 裸 ID 维持 `NOT_ADOPTED`。超期撤销及支付统计投递仍限已审源码片段。缺席 body 的 wire 行为、跨 CALL 信封汇总、数据库提交可见性、实际派发及外部投递沿用现有证据限制。Stage 5 与 Stage 6 均为 `NOT_STARTED`，Stage 5 由后续对话单独启动。 [逐项处置](stage-4-disposition.yaml)
