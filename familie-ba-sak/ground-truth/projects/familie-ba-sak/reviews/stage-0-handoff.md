# 步骤 0 交接：执行基线与最小 DSL 契约

日期：2026-10-22（Asia/Shanghai）。执行状态：**步骤 0 已完成；步骤 1 未执行**。
结构检查通过；完成本阶段内部语义自查。后续外部审查结论为 **CHANGES_REQUESTED**，已获用户授权局部修正；修正及复检见 stage-0-review.md，外部复审通过状态不由修正者自行授予。

本文以下盘点和初次检查结果保留为步骤 0 初次交接记录。当前契约已从 0.1.0 修订为 **0.2.0**，最新规则以 dsl-contract.md、reconstruction-progress.yaml 及 stage-0-review.md 为准。后续提示词补充见 follow-up-prompt-adjustments.md。

## 范围与事实来源

项目根目录：`/Users/yangyuhan/behavior-analyze/familie-ba-sak`。
源码范围：该项目下全部 `src`，包括 main、test 和资源；GT 根目录为 `ground-truth/projects/familie-ba-sak`。
Git 仓库根目录实际为 `/Users/yangyuhan/behavior-analyze`，不等于项目根目录。

已完整阅读 `ground-truth/BUSINESS_BEHAVIOR_ACTIVITY_HANDOFF.md`；其校验值保存在 manifest。
已检查 `/`、`/Users`、用户目录、Git 根、项目根和项目子树中的 AGENTS.md，未发现磁盘文件；遵循用户在本对话提供的 AGENTS.md。
本次五个新增文件的每次内容写入/修正均执行了 beforeEditFile/afterEditFile 成对记录。

当前用户设计覆盖历史交接中的冲突：使用共享 Endpoint + CALL 引用的 DSL；不新增 activityModel，不复制内部 flow，不固定旧 Behavior 边界或覆盖数量。
旧 annotations、Skill 结果、旧对象状态链均不作为事实来源。
对旧产物仅做目录/哈希盘点；旧 Behavior YAML 只读取集合数量，未使用其中业务描述推导事实。
Controller 卡仅核对标题、元信息、章节与 handler 关联，没有以其内容完成新调用链提取。

## 实际统计

从当前源码的 Spring 映射独立扫描，再与 index/census 对照；不是照抄历史数量。

| 项目 | 本次核对结果 |
|---|---:|
| HTTP Endpoint（operation/handler 身份） | 170 |
| method-route 组合 | 180 |
| 多路由 handler | 10 |
| 因路由别名增加的组合 | 10 |
| Controller 源文件 / 旧 Controller 卡文件 | 53 / 53 |
| src/main HTTP handler | 163 |
| src/test HTTP handler | 7 |
| 旧事实卡 Endpoint 区块 | 170 |
| 新 DSL Endpoint 定义 / 新 Behavior | 0 / 0 |

| 分类 | operation | method-route | 是否保留提取范围 |
|---|---:|---:|---|
| 业务/集成 BUSINESS_INTEGRATION | 115 | 115 | 是 |
| 管理维护 ADMIN_MAINTENANCE | 24 | 24 | 是 |
| 统计 STATISTICS | 9 | 9 | 是 |
| 测试 TEST | 20 | 30 | 是 |
| 技术 TECHNICAL | 2 | 2 | 是 |

分类规则和逐 handler 依据保存在 manifest：Forvalter、Konsistensavstemming、Satsendring 归管理维护；三个统计 Controller 归统计；src/test、TestVerktøy、Preprod 及 Skatteetaten 的两条显式 /test 入口归测试；FeatureToggle 和 Tilgang 归技术；其余业务/集成。
这是用于批次与范围的分类，不是最终业务目标边界，也不表示测试入口一定只在非生产环境注册。

旧 census 共 228 个 operation：HTTP 170、TASK_HANDLER 35、SCHEDULED_JOB 17、TASK_COMPLETION 4、EVENT_CONSUMER 1、IN_PROCESS_EVENT 1。
非 HTTP 的 58 项只核对现有源码文件、入口锚点/接口和 handler，作为后续 continuation 导航；本轮未重做非 HTTP 全量完整性普查或内部流程提取。
依赖库生成的管理路由、框架生成 HEAD/OPTIONS、运行时注册表不属于本次源码 handler 统计。

## 索引、census 和事实卡差异

1. operationId、source-path/handler 身份、method-route 组合均唯一；源码、索引和 census 的 HTTP operation 集合一致。未发现索引缺失或源码已删除的 operation。
2. 10 个多路由 handler 全部位于 TestVerktøyController：类级 `/internal`、`/testverktoy` 各与同一方法路径组合。manifest 保留每个 operation 的两条 route；只计一个 Endpoint。
3. `EksternKlageController.opprettRevurderingKlage` 源码为 `POST /api/klage/fagsaker/{fagsakId}/opprett-revurdering-klage/`，旧索引/census 去掉了尾斜杠。本次 manifest 保留真实声明并单列差异；不自动补出另一个运行时别名。旧索引不在本阶段重写。
4. census.sourceScope.scannedRoot 写 `src/main`，实际还包括 src/test 的 7 个 handler。新 manifest 已修正有效范围为 `src` 并保留原声明供审查；旧 census 原文保留。
5. 所有 HTTP 注解行、handler 行与当前源码相符。非 HTTP 的 IN_PROCESS_EVENT 使用 `ApplicationListener<SaksstatistikkEvent>`，旧 annotationLine 指向 override handler，并非注解；审计工具按接口锚点处理。
6. 事实卡有五种实际标题配置：挪威语 1—10 节 63 个、挪威语 1—11 节 89 个、中文常规 1—10 节 9 个、中文常规 1—11 节 8 个、中文“决策分支”变体 1 个（含第 11 节）。合计有第 11 节 98 个，缺第 11 节 72 个。
7. 第 11 节的 98 个标题均为旧“对象状态事实”，不代表新 flow 已存在。章节编号不能统一解读：常见挪威语第 3/4 节为调用链/分支，而中文格式第 4/5 节才是调用链/分支。完整标题配置及对应 id 在 manifest。
8. 卡片 Operation ID 还混用 40 个 `op.http.*` 与 130 个局部 handler 名。匹配本次以 source/handler 为准，不盲用卡片局部 id。Handler 本身还混用代码文本与 Markdown 链接、元信息前置与第 1 节内置格式。

## 实际源码基线

- Git revision：`07df01fce9192507bb9114e052e086fd794a44dc`。
- `src` 已跟踪文件 1,532 个；工作树实际文件 1,532 个（包含资源/测试，Kotlin 文件 1,089 个）。
- `src` 已暂存、未暂存、未跟踪、被忽略文件均未发现改动/新增；具体变更范围为空，不仅凭 HEAD 推定干净。
- 工作树树 SHA256：`3ac3aa95c947378a5ee3623610307950b465e60bab97c5fcfcc8e46b3f9fa4a7`。
- manifest 保存全部 1,532 个文件的项目相对路径、字节数、SHA256，以及空 staged/unstaged diff 的 SHA256、Git 状态和摘要算法。
- 摘要算法：按项目相对路径排序，将每个文件的 `path + NUL + lowercase SHA256 + LF` 用 UTF-8 拼接后计算 SHA256。包括资源、测试及实际存在的未跟踪/忽略文件，不只是 Git blob。

开始前项目中已有许多未跟踪产物（包括整个 ground-truth），不属于本次新增的源码改动。保留用户已有内容；manifest 记录本 GT 项目内 271 个既有产物文件的校验值（不含 `.DS_Store`），复检全部未变化。
后续若 src 变化，须重新固定实际工作树基线并定位受影响定义；不能继续沿用本次 revision/摘要冒充当前版本。

## 契约已确定内容

`dsl-contract.md` 版本 0.1.0 已约定：

- Endpoint 的稳定 id、声明路由、真实输入/响应位置、flow、continuation、证据、审查及未解决项。
- Behavior 的目标、输入/前提/一致性约束、跨 Endpoint flow、只描述路径条件与预期的 scenarios。
- ACTION、DECISION、SWITCH、LOOP、TRANSACTION、ASYNC_SCHEDULE、END、CALL，以及同级顺序、分支合流、当前执行根终止、循环退出和异常传播作用域。
- 每次 CALL 独立实例；显式 endpointRef、路径/查询/body/header 绑定、结果处理；重复调用/循环实例和输出可用条件。
- behavior/endpoint/continuation 输入、先前 CALL 输出、步骤结果、循环变量引用；类型、支配条件、循环 collect 与分支结果合并规则。
- 同值、父子归属、版本与必要转换；HTTP 状态、业务结论、后台状态分别记录，HTTP 200 不自动继续。
- local/external/async 效果按产生步骤记录，提交/回滚/保留/未执行/UNKNOWN 明确；技术失败与部分已生效效果同时保留。
- onFailure 描述事实路径，不自动意味着存在 catch；不推断跨 HTTP 共享事务；持久化任务安排与实际启动分开。
- 旧状态不继承；新 Endpoint 检验门槛通过后才允许组装；契约调整须记录版本、影响及迁移。

待实例验证：真实 wire 类型/包装输出、框架异常映射、分支合流值、嵌套循环 collect、并行取消/单项失败、不同事务传播/提交失败、任务提交与启动竞态、后续结果相关联、跨 CALL 的失败/版本约束。
目前是最小 Markdown 规范，尚无完整 DSL schema、执行器或自动语义验证器；没有把语法示例解析等同于真实业务审查。

## 修改文件与检验结果

本次新增以下五个文件，未修改/删除旧产物：

| 文件 | 用途 |
|---|---|
| `source-manifest.yaml` | 实际基线、逐文件摘要、Endpoint 路由清单、分类、卡片配置、旧产物校验和迁移边界 |
| `dsl-contract.md` | 0.1.0 最小共享定义与编排契约 |
| `reconstruction-progress.yaml` | 阶段状态及全部 170 个新 Endpoint 的 PENDING 进度 |
| `reviews/stage-0-handoff.md` | 本交接 |
| `reviews/stage-0-audit.py` | 可复跑只读核验工具（Python 3 + PyYAML） |

从项目根目录执行：

```sh
python3 ground-truth/projects/familie-ba-sak/reviews/stage-0-audit.py --verify
```

修订后的 --verify 仍仅检查步骤 0 零新定义快照。后续阶段的源码基线检查使用 --verify-source；只检查原有产物是否变化使用 --verify-preserved，允许新增审查和 GT 文件。--verify 不再锁死外部审查必须为 PENDING，也不锁死示意 YAML 数量。

核验结果：

- 两个新 YAML 可解析；契约中 5 段 YAML 示意可解析。
- 170 个 operation id/source-handler 唯一，180 个 method-route 唯一；别名归属正确。
- 索引/census/源码的 HTTP 集合、handler、method、规范化路由一致；一处尾斜杠差异已明示；注解/handler 行及已有 census 锚点校验通过。
- manifest 的实际 src 文件摘要、Git 状态、总数与复扫一致。
- 271 个既有产物校验值完全一致，原 Behavior 和对象状态链保留。
- 170 个新 Endpoint 全部 PENDING；新 SOURCE_TRACED=0、定义=0、Behavior=0；旧 164 SOURCE_TRACED 和 6 NEEDS_REVIEW 仅记录历史状态。
- 未创建新 endpoint definitions、behavior candidates 或 views；未执行真实 Endpoint flow 语义验证和 Behavior 组装。

语义自查只覆盖本阶段的计数单位、路由声明、元信息差异、字段分工、引用作用域、结果/控制/效果区分、事务和异步边界约定、迁移及进度门槛；不声称核验了 170 条内部调用链。
工具支持当前快照的字面量 Spring Mapping；并非通用 Kotlin 解析器或运行时路由注册验证器。修改/补充源码语法后应先复核扫描器覆盖范围。

## 剩余问题与外部审查

1. 外部审查人需确认统计范围、分类归属和最小契约是否满足后续实例验证；本轮没有外部审查证据。
2. 尾斜杠实际匹配行为、profile 注册、框架/依赖库自带技术路由，须结合真实依赖版本及运行配置确认。当前源码快照未证明这些运行时事实。
3. 旧卡片章节及 id 格式差异只能作为迁移线索，不能批量改名后认定提取完成。
4. continuation 的跨入口复用、并行循环、库事务规则等可能暴露真实结构缺口；出现时小范围调整版本和迁移记录。
5. 候选业务目标、跨 Endpoint 关系证据及最终 Behavior 数量尚未建立；旧 46 个 Behavior 只是盘点值，不是答案或目标。

## 后续输入与建议批次（本轮不执行）

后续输入：本 manifest 与实际 src、契约、进度和本交接；旧 index/census/Controller 卡只供定位。不要从旧 annotations、Skill、Behavior 或对象状态链生成事实。

1. 小批 Endpoint 契约试验：FeatureToggleController 的 1 个入口与 SettPåVentController 的 3 个入口。逐一从源码提取、检查真实返回/循环/事务/外部失败，不提前生成其 Behavior。
2. 小批异步/批处理试验：从 Pensjon、Forvalter、Satsendring 选少数入口，验证持久化任务、线程/协程启动、集合中途失败和效果保留。
3. 契约经实例修正后，按共享 service 与事务边界分组，每批约 10—20 个 handler，逐批提取并检验其他业务/集成入口。
4. 其余管理维护、统计、测试、技术入口同样完成；测试 srcSet 与部署可用性分开，不因分类排除。
5. 新 Endpoint 定义通过门槛后才建立 behavior-candidates，再组装 CALL flow、审查参数与约束，最后生成可再生成视图。

全部后续批次在进度中标为未执行。步骤 0 的完成不代表上述提取、实例验证或外部审查已经完成。

## 外部审查后的衔接修正

- 七个阶段已单列 stage0…stage6，每个阶段记录执行状态、外部审查与交接位置。
- CALL 未知结果不默认等同确认失败；效果引用区分定义、调用、迭代及后台执行实例。
- 已完成追踪但有非阻塞未知项的定义可以按具体用途受限使用，不能计为完全语义通过；未完成追踪不能借 NEEDS_REVIEW 放行。
- 当前快照缺少已检查的 Maven/Gradle 元数据；具体依赖版本为 UNKNOWN。相关框架、SDK 及事务断言保留版本限制，不能由源码树摘要推断运行时版本。
- 外部审查意见、局部修正与内部复检分别留痕；下一阶段仍依据外部复审证据放行。本轮未执行任何后续阶段。
