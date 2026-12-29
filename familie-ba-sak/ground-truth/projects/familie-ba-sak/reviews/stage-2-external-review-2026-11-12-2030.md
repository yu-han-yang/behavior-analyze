# Stage 2 独立外审报告

| 登记证据 | 值 |
|---|---|
| 审查人 | Codex |
| 审查时间 | 2026-11-12 20:30（UTC+08:00） |
| 审查结论 | `PASSED` |
| 源码 revision | `07df01fce9192507bb9114e052e086fd794a44dc` |
| 现行契约 | `0.2.7` |
| 登记前受审清单 SHA-256 | `2045b593a3af156f63b1720de697d149321517e4d96ab61a993d476d75bc0e36` |
| 原审查对话 | Stage 2 外审结论，`6af558e6-d668-83ec-966a-19e0f48f3737` |
| 原审查消息 | `43dbc8a8-03cc-510a-ad2c-279ef8b5c657` |

以下为独立复验报告正文，保留其复验时点的状态描述。正式登记见项目进度台账。此前的 `CHANGES_REQUESTED` 建议、各次复验与修复证据继续保留。 [正式登记](../reconstruction-progress.yaml)

## 20:30 独立复验原文

**Stage 2 独立外审建议 `PASSED`，可供正式登记。** 2026-11-12 18:01 确认的唯一剩余阻塞已关闭。本轮定向复验未发现新的实际语义阻塞。此前已关闭的发现沿用原复验证据。

| 登记项 | 内容 |
|---|---|
| 审查人、时间 | Codex，2026-11-12 20:30（UTC+08:00） |
| 源码 revision | `07df01fce9192507bb9114e052e086fd794a44dc` |
| DSL 版本 | 现行契约 `0.2.7`，本轮 15 个定义均为 `0.2.4` |
| 复验范围 | 最新检查点列出的 15 个定义及个人记录、120 个出口比较、15 个反例、42 条既有诊断、最终清单与全量门禁 |

### 阻塞关闭证据

逐项核对了实际 `flow`。`UtvidetBehandlingService.kt:95–106` 先取得 `responseLinks` 的正常返回，完成后续读取，再求值 `behandling.steg`。若步骤状态为空，`Behandling.kt:94–95` 的 `last()` 抛出 `NoSuchElementException`。15 个 `responseStegFailure` 现在都读取该路径上已可用的 `$steps.responseLinks.result.linkedFailures`，并保留本次终止失败、原 HTTP 500 映射及各调用者此前已达效果的处置。正常 HTTP 200 终点和 `outputs` 声明也逐项通过。 [响应构造源码](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/UtvidetBehandlingService.kt) · [步骤状态源码](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/domene/Behandling.kt) · [代表性定义，`responseStegFailure` 第 3080 行](../endpoint-facts/definitions/op.http.feilutbetalt-valuta-controller.fjern-feilutbetalt-valuta-periode.yaml)

| 实际定义上的有限路径 | 正常信封失败数 | 异常信封失败数 |
|---|---:|---:|
| 零次捕获 | 0 | 1 |
| 仅期间校验捕获 | 1 | 2 |
| 仅理由校验捕获 | 1 | 2 |
| 两次均捕获 | 2 | 3 |

**120 个出口比较全部通过。** 两次均捕获时，`linkedRangeCheckedValidate`、`linkedReasonCheckedValidate` 和 `responseStegFailure` 各保留独立发生身份。对每个定义在内存中删除异常终点的收集引用后，信封均从 3 条降为 1 条，15 个反例全部检出。

### 诊断与发布核验

- **42 条 `END_ORIGIN_WITHOUT_RAISE`** 按定义和节点与 18:01 记录一致，新增、消失和变化均为 0。对应节点仍有顶层 `raise` 和匹配的结构化失败。有限检查器读取 `result.raise`，并要求显式异常构造，因此这些诊断属于既有识别限制。离线归并使用实际终点的结构化失败和源码 `last()` 证据。 [检查器](stage-2-failure-collection-check.py)
- **发布证据一致。** 15 个定义及对应批次记录的哈希均与清单一致。独立复算清单得到 **257 条**，含 200 项修改、57 项新增、0 项删除。清单 SHA-256 为 `2045b593a3af156f63b1720de697d149321517e4d96ab61a993d476d75bc0e36`。源码基线、98 个离线用例、209 项全量契约检查和联合门禁均通过。联合门禁覆盖 **209 个定义、209 条记录，0 错误**，四份派生为 **209 / 402 / 712 / 2,306**。 [复验检查点](../reconstruction-progress.yaml) · [最终清单](stage-2-file-inventory.yaml)

`PASSED` 适用于固定源码及已验证的有限控制流、失败和效果观测。运行时代理、事务提交与回滚、持久化、线程调度与取消、任务投递和 HTTP 序列化仍受既有用途限制。

本轮为只读复验。正式外审登记仍为 `NOT_REQUESTED`，Stage 3–6 仍为 `NOT_STARTED`。Stage 3 入口以正式登记且附有证据的 Stage 2 外审 `PASSED` 为准。
