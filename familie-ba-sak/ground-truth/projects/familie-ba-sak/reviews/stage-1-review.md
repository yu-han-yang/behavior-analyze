# 步骤 1 外部审查与定向修正

日期：2026-10-23。原外审结论：CHANGES_REQUESTED。本轮修正不自行授予 PASSED，不执行步骤 2。

## 审查依据与范围

读取 stage-1-handoff.md、实际共享定义及必要源码；复跑源码基线、旧文件保护、完整性、契约和效果实例检查。全量结构扫描覆盖 170 个 Endpoint 与 39 个 continuation；源码语义抽查覆盖权限/角色、错误币种期间、等待恢复及后台撤销。不是 209 份定义的逐路径语义认证。

## 确认问题及本轮修正

1. P1：33 个 personAccess、36 个 role ACTION 将关键分支藏在 branches 文字。改为复合 ACTION.flow：系统上下文、缓存命中/加载、投影缺失回退、非空权限查询、拒绝访问、角色优先级及最低角色判断均可遍历。拒绝通过真实源异常传播，不新增 catch；403 失败保留先前已产生的权限查询效果。原 Endpoint/效果 ID 保持不变。
2. P1：创建/更新错误币种期间，默认布尔值未绑定写入。增加 resolvedPerMonth 有条件合流；显式 false 不触发默认值，null 才读取 toggle。保存/更新覆盖 erPerMåned；不把 provider/runtime UNKNOWN 改成固定值。provider 选择说明归入配置元数据，不冒充请求分支。
3. P1：task.henlegg-behandling 的 cardinalityFailure/deadlineMissingFailure 将 throw 标成 NO_OP 且缺少当前失败。保留 raise，补充无条件当前 TECHNICAL/IllegalStateException，当前 doTask 为 FAILED；任务引擎持久化、重试和最终结果仍 UNKNOWN。真正正常返回的 deadlineStop 仍为 NO_OP；既有效果处置不清空。
4. P2：恢复处理期限错误地逐项计算且混入旧期限解析失败。newDeadline 移到 queryTasks/任务循环前，只求值一次；每次 PATCH 显式引用同一个日期。不再声明该方法不存在的旧日期解析失败。
5. P2：后续提示词仍强制 0.2.0。改为按实际 0.2.0/0.2.1/0.2.2 兼容规则检查，并加入本次反例和复审门槛。不要求全量升级或重生成。
6. P2：fullCoverageGate 仍保留 30 缺失/11 未完成的旧值。按真实 170/170 更新；修复阶段外审状态的共享 YAML alias，避免步骤 1 的 CHANGES_REQUESTED 泄漏到步骤 2—6。

补充：--require-complete 现在同时要求 continuation 为 SOURCE_TRACED。新增只读定向回归检查，防止已确认错误重新出现；它不等于完整路径、类型或源码语义证明。

## 源码定位

- sikkerhet/TilgangService.kt:33–42、64–85、141–148；SikkerhetContext.kt:71–91；CacheConfig.kt:70–96。
- kjerne/vedtak/feilutbetaltValuta/FeilutbetaltValutaService.kt:29–41、65–74。
- kjerne/behandling/settpåvent/SettPåVentService.kt:111–114；integrasjoner/oppgave/OppgaveService.kt:296–312。
- task/HenleggBehandlingTask.kt:37–51。上述均相对于 src/main/kotlin/no/nav/familie/ba/sak/。

## 复检与未背书范围

实测结果与变更清单见 stage-1-remediation.yaml；原批次审查材料是历史证据，不因本轮修正自动变为新的全量审查。

原扫描发现的 54 份、118 个说明型 ACTION 不等于 118 个已确认错误。本轮改正已确认的 69 个权限/角色节点及 2 个 provider 配置说明。剩余辅助流程说明（身份解析、响应关联/映射、人员查询和统计）仍需在步骤 2 按源码判定是否缺少可执行分支，不能从它们的 SOURCE_TRACED 或结构 PASS 推导语义已验证。本轮不借修复之名执行步骤 2 的全量审查。

固定依赖、wire 包装、部署 profile/cache、事务代理、后台执行身份和远端超时结果仍有既有 UNKNOWN。普通事实错误与这些未知项分开处理。

修正后等待外部复审；未生成或修改 Business Behavior，步骤 2—6 保持 NOT_STARTED。

