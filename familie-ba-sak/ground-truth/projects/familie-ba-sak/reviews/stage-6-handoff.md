# Stage 6 业务流程视图独立外审交接

内部核验范围为源码基线 `07df01fce9192507bb9114e052e086fd794a44dc`、契约 v0.2.8 及 Stage 5 独立外审登记的清册许可。共享定义沿用各自声明的 DSL 版本。Stage 5 的受审清册 SHA-256 为 `0e187f3ff897764a0505aa69119226709493e8c8c815add221e78e6db78a9413`。进度台账保存 Stage 6 内部结果和本轮改动的文件回执。断电前已有的生成器、检查器、入口记录与交接页经核对后复用，四者当时的编辑回执均未确认。 [Stage 5 独立外审](stage-5-external-review-2026-11-16-112344.md) · [逐项生成许可](stage-5-acceptance.yaml#/stage6Generation) · [阶段台账](../reconstruction-progress.yaml#/stages/stage6)

## 阅读顺序

| 入口 | 覆盖与用途 |
| --- | --- |
| [视图索引](../views/README.md) | 141 个 Behavior、144 个 HTTP CALL 对应的共享 Endpoint 展开和 36 个受限独立 continuation 根。编排按编号和缩进保留顺序、守卫、分支及终点。展开沿用实际定义的内部流程、事务、失败和效果。 |
| [关系说明](../views/relationships.md) | 3 条原根同步服务调用的源码定位，44 条带守卫和参数可用条件的关联说明，19 条阻塞和 4 条观察。生产根内只展示已声明的执行路径。 |
| [源码导航](../views/source-catalog.md) | 29 个未展开的定义，含名称查询、税务测试和年龄自动信件。9 条历史 outbox 裸 ID 保持 `NOT_ADOPTED`。 |
| [生成清单](../views/manifest.json) | Markdown 输出逐文件 SHA-256、覆盖 ID、源定义引用及许可引用。清单自身的 SHA-256 见台账。 |

视图使用分卷 Markdown。较大的 Endpoint 分卷继续按完整执行根细分，便于逐卷核验。编号标明同一流程列表中的顺序，缩进展示守卫和作用域。关系链接供对照证据。YAML 链接片段为 JSON Pointer，查看器若只打开文件，可沿片段定位到具体条目。效果定义显示 CALL ID 或独立触发关联及迭代索引。共享根信封的详细条件处置仍由其 DSL 条目解释。

## 定向复验

| 路径 | 核验要点 |
| --- | --- |
| 暂停、更新、恢复 | 每次请求使用自己的守卫。更新和恢复绑定本次可信处理 ID。到期恢复使用当前活跃记录的 ID，期限严格早于当日。按受审条件核验选错记录、缺记录与值不可用。 |
| 人工和自动决定 | 自动决定在提交正常返回后另求值，使用实际返回的处理对象与源码批准 DTO，保留同步服务节点。四处 worker 保存观察保留相应分支，绑定继续阻塞。 |
| 对账 | data 投影限入口、载荷绑定、按 UUID 和块号查块、已发送 `NO_OP`、dry-run 及本地写入源码边界。finder 的保存与 data 独立收到并解码同一 Task 分别举证。close 必须实际读到匹配行且通过未发送块和 Batch 守卫。匹配行的来源、data 失败信封及正式发送效果仍留在待审边界。Stage 5 修订补丁继续作为候选证据。 |
| Task 保存与回调 | 保留实际执行根、任务或闭包相关键，证明保存、提交可见、收到并解码、调度与回调各自所需的证据。运行时投递单独举证。 |
| CALL 结果 | 三项显式 body 范围包含声明允许的 null。结果取首匹配，缺席信封为 `UNKNOWN` 且不投影效果；信封已观察但结论未知时保留可用失败和效果。三个显式 body 路径的缺席 wire 仍未知。 |

## 复跑

在项目根目录运行。

```sh
python3 -B ground-truth/projects/familie-ba-sak/reviews/stage-6-generate.py
python3 -B ground-truth/projects/familie-ba-sak/reviews/stage-6-check.py
```

生成器也接受 `--output-dir`，可生成到干净的临时目录供独立对照。检查器重算许可与上游哈希、重新生成并逐字节比对、解析所有生成导航与节点链接、核对执行根和效果身份，并重跑有序源码定位与有限离线用例。反例覆盖条件关联成为执行边、被冻结的名称查询进入展开、对账正式发送效果进入 data 视图及默认 UNKNOWN 改写为成功。

两条入口命令在台账仍为 `NOT_STARTED` 时复跑，均退出 0，结构化输出与已有入口记录一致。正式视图发布后，先以 `--before-registration` 核验，再登记台账并用普通模式复验。Stage 5 的受审检查器仍要求 Stage 6 为 `NOT_STARTED`。登记后，现行视图与复审证据由 Stage 6 检查器验证。 [入口检查实际结果](stage-6-entry-checks.json) · [Stage 5 交接](stage-5-handoff.md)

静态和离线结果仅覆盖已审路径。实际 HTTP wire、事务提交与跨请求可见、任务激活和回调、外部投递及引擎完成仍需实际证据。Stage 6 交独立外审，结论及证据待审查方登记。
