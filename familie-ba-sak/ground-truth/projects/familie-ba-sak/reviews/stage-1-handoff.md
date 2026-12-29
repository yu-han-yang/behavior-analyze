# 步骤 1 交接：共享 Endpoint 定义

日期：2026-10-23。执行状态：COMPLETED；原提取后的外审为 CHANGES_REQUESTED，确认问题已定向修正，内部复检及待复审范围见 reviews/stage-1-remediation.yaml、reviews/stage-1-review.md。未自行授予 PASSED。未执行步骤 2，未新增 Business Behavior、CALL 编排或 activityModel。

本阶段覆盖 53 个 Controller、170 个稳定 Endpoint ID、180 条声明路由（别名不另计完成量），全部定义已保存至 endpoint-facts/definitions/。39 份共享后台定义保存至 endpoint-facts/continuations/，入口保留各自传入数据、调度条件和执行上下文。每个 Endpoint 仅在对应定义文件维护权威 flow；reviews 为证据及共享服务追踪材料。

| 类别 | 索引总量 | 本阶段提取并检查 | 未处理/未追完 |
|---|---:|---:|---:|
| BUSINESS_INTEGRATION | 115 | 115 | 0 |
| ADMIN_MAINTENANCE | 24 | 24 | 0 |
| TEST | 20 | 20 | 0 |
| STATISTICS | 9 | 9 | 0 |
| TECHNICAL | 2 | 2 | 0 |
| 合计 | 170 | 170 | 0 |

170 个 Endpoint 和 39 个 continuation 均为 SOURCE_TRACED、structure=PASS，已有内部源码检查记录。209 份定义的 semantics 均保留 NEEDS_REVIEW；这不表示仍有未追完调用链，而表示尚有依赖、wire 或运行时边界证据缺口。396 项 OPEN 问题逐定义列于 stage-1-unresolved.yaml；原有阻塞性没有为完成统计而清除。完全语义清除数及外审通过数均为 0。

源码基线仍为 07df01fce9192507bb9114e052e086fd794a44dc，树 SHA256 为 3ac3aa95c947378a5ee3623610307950b465e60bab97c5fcfcc8e46b3f9fa4a7。最终 --verify-source 通过；构建元数据基线一致，但固定依赖版本仍 UNKNOWN，未建立运行构建可复现性。--verify-preserved 确认最初保护的 271 个旧文件未变，旧索引/事实卡/46 个历史组装 Behavior 未迁移，也未作为事实推导来源。

步骤 0 的真实外部状态仍为 CHANGES_REQUESTED。本次进入步骤 1 使用用户明确授权的单次门槛豁免；没有将内部复检改写成外部 PASSED，也没有将豁免扩展到步骤 2。

**控制流、循环和效果边界**

定义保留角色与对象访问顺序、存在性与归属校验的实际范围、短路 when/Elvis、两侧分支、默认分支、提前返回及源码 catch 类型。请求中的 ID 没有被当成响应 ID；要求前置记录存在没有被改造成必须先调用某个创建入口。

循环按源码记录零项、首项、中间项、末项及中途失败；顺序循环、分页、分块、并发协程的启动/等待/失败边界分别表达。原批次全量实例检查核对 28,250 条结果效果引用；本轮补充拒绝路径后为 28,445 条，完整外围循环顺序均匹配，所有产生效果的 ID 均有结果引用。未知后台执行关联保持 UNKNOWN/unresolved，不将多个重试合并成一次效果。

HTTP 保存 Task、统计 outbox 和实际 worker/Kafka 处理分别定义。后台结果没有 HTTP 响应。出生事件保留系统选择优先级、两次子女扩展选择、原始子女用于筛选而选中子女用于建案/决定的差异、13 条筛选规则及首失败后保存 IKKE_VURDERT；REQUIRES_NEW 退出后才由 worker 外层捕获特定业务异常。Infotrygd 逐子女发送保留此前远端效果及后续重执行可能重复的问题。

事务说明区分注入代理、同类内部调用、REQUIRED 加入与 REQUIRES_NEW、Repository 删除边界、flush 与提交，以及 catch 后正常退出和 rollback-only。模拟 GET 的服务内部调用不自动形成整体事务；Repository 删除可先完成，后续映射/saveAll 失败仍可能留下删除结果。远端确认和超时未知不会被本地回滚抹除；未套用重置、补偿或重试模板。

**检验与直接修正**

stage-1-validation.yaml 保存最终结果：基础检查 --require-complete、契约/证据/引用检查、效果实例循环归属及覆盖检查全部 PASS、0 错误。检查覆盖 YAML、稳定 ID/路由映射、证据范围、kind/字段、分支默认值、结果引用、循环绑定、效果唯一性、量化作用域、后台 HTTP 隔离和未完成源码标记。源码顺序、响应字段、事务/远端/后台边界及循环失败路径另有批次内部检查；这些工具没有证明完整路径支配关系、并发交错或实际部署行为。

普通错误均定向修改 GT 后复检：包括 ASCII 逻辑输入及结果绑定、实际子查询输出、证据越界、共享片段效果重名、遗漏默认分支的容器形状、后台误带 HTTP 信封，以及 57 份定义在后代整合后缺少的 640 个产生效果的结果实例引用。出生事件 HTTP 的 catch 实际通过 RessursUtils.illegalState 返回 500，且 ok 构造也在 try 内，已修正原错误的 200/IllegalStateException 推断。eligTheme 已修正为自动流程提前返回，其他路径同步 GET/PATCH 任务与本地完成标记，不再虚构异步 Task。模拟、返还预览的 first/BigDecimal/覆盖结束日期及包装字节响应均有定向核验。

契约最小兼容扩展为 0.2.1（真实同步复合 ACTION.flow/catch 作用域）和 0.2.2（已发生循环效果的显式量化）；分别列明实际采用的 35、101 份定义及迁移复检范围。未采用新字段的旧版本定义继续有效，稳定 Endpoint ID 不变，没有迁移或创建 Behavior 视图。详见两份 contract-migration 文件。

**未知项、剩余工作和外审重点**

本阶段没有尚未处理或未追完的 Endpoint/后台子链。剩余缺口是固定依赖/框架实现与真实包装 wire 位置、部署 profile/Feature Flag/cache/时钟、实际事务代理与提交观察、任务引擎重试/执行身份，以及远端超时后的实际生效情况。需要这些结论的后续用途必须先补证据；某用途非阻塞不代表另一用途可直接依赖。

待外部审查重点：真实调用链与分支顺序；响应相对字段与未知包装层；父子归属校验是否确由源码执行；共享后台入口数据差异；循环中途失败和实例选择；代理/self-call/独立提交及远端保留效果；未解决项的范围和用途相关阻塞性。内部交叉核对不视为外部审查。

修改文件的完整路径、用途和 SHA256 清单见 stage-1-file-inventory.yaml。主要输入为 source-manifest.yaml、dsl-contract.md、reconstruction-progress.yaml、170 份 definitions、39 份 continuations、A/BADMIN/C/D-final 批次记录、共享源码证据、stage-1-validation.yaml、stage-1-unresolved.yaml 及两份契约迁移记录。旧索引状态仅保留为历史导航，不代表新定义状态。

步骤 2 需要上述输入、当前源码基线以及步骤 1 的外部审查结果，还须读取 reviews/stage-1-review.md、stage-1-remediation.yaml 和更新后的 follow-up-prompt-adjustments.md。当前外审结论为 CHANGES_REQUESTED，定向修正与内部复检不自动构成 PASSED；本次仍到步骤 1 为止。

本轮修正 38 份 Endpoint、1 份 continuation：69 个权限/角色节点结构化，创建与更新默认值绑定，恢复处理期限统一计算，以及两条任务异常的结果信封。实际采用的兼容版本及受影响清单见 remediation；原迁移记录的 35/101 份是原批次范围，不是修正后的动态版本统计。旧批次记录保留为历史证据。其它说明型辅助流程尚不在本轮全量语义背书范围内，不能因权限修复或工具 PASS 而自动放行。
