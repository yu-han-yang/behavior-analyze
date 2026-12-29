# 源码导航与冻结位置

[返回索引](README.md)

由受审 DSL 和 Stage 5 许可生成。节点链接中的片段按 YAML 路径定位。

此目录用于回查源码。覆盖从未进入展开视图的定义，并列出未采用的历史 outbox 声明。

## op.http.ekstern-klage-controller.hent-vedtak

Endpoint

[源定义](../endpoint-facts/definitions/op.http.ekstern-klage-controller.hent-vedtak.yaml) · [逐项许可](../reviews/stage-5-acceptance.yaml#/definitions/30)

**OBSERVATION_ONLY** · 单独源码目录和导航。
  外部投诉侧独立获取决定摘要；无需作为创建复议的强制前置。

- [源码位置](../../../../src/main/kotlin/no/nav/familie/ba/sak/ekstern/EksternKlageController.kt#L70-L82)

## op.http.feature-toggle-controller.hent-toggles

Endpoint

[源定义](../endpoint-facts/definitions/op.http.feature-toggle-controller.hent-toggles.yaml) · [逐项许可](../reviews/stage-5-acceptance.yaml#/definitions/49)

**OBSERVATION_ONLY** · 单独源码目录和导航。
  独立技术查询，读取本次上下文或输入并返回本次结果；不加入业务状态链。

- [源码位置](../../../../src/main/kotlin/no/nav/familie/ba/sak/config/featureToggle/FeatureToggleController.kt#L15-L32)

## op.http.forvalter-controller.trigg-manuell-start-av-smabarnstillegg

Endpoint

[源定义](../endpoint-facts/definitions/op.http.forvalter-controller.trigg-manuell-start-av-smabarnstillegg.yaml) · [逐项许可](../reviews/stage-5-acceptance.yaml#/definitions/68)

**OBSERVATION_ONLY** · 单独源码目录和导航。
  独立运维动作，实际可选创建 VurderLivshendelse；与过渡补贴事件分别触发。

- [源码位置](../../../../src/main/kotlin/no/nav/familie/ba/sak/internal/ForvalterController.kt#L60-L70)

## op.http.intern-statistikk-controller.hent-antall-fagsaker-opprettet

Endpoint

[源定义](../endpoint-facts/definitions/op.http.intern-statistikk-controller.hent-antall-fagsaker-opprettet.yaml) · [逐项许可](../reviews/stage-5-acceptance.yaml#/definitions/74)

**OBSERVATION_ONLY** · 单独源码目录和导航。
  统计/诊断独立入口，按实际查询或写入范围处置；未作为业务编排步骤。

- [源码位置](../../../../src/main/kotlin/no/nav/familie/ba/sak/statistikk/internstatistikk/InternStatistikkController.kt#L31-L41)

## op.http.intern-statistikk-controller.hent-soknadsstatistikk-for-periode

Endpoint

[源定义](../endpoint-facts/definitions/op.http.intern-statistikk-controller.hent-soknadsstatistikk-for-periode.yaml) · [逐项许可](../reviews/stage-5-acceptance.yaml#/definitions/75)

**OBSERVATION_ONLY** · 单独源码目录和导航。
  统计/诊断独立入口，按实际查询或写入范围处置；未作为业务编排步骤。

- [源码位置](../../../../src/main/kotlin/no/nav/familie/ba/sak/statistikk/internstatistikk/InternStatistikkController.kt#L43-L52)

## op.http.kompetanse-test-controller.endre-kompetanser

Endpoint

[源定义](../endpoint-facts/definitions/op.http.kompetanse-test-controller.endre-kompetanser.yaml) · [逐项许可](../reviews/stage-5-acceptance.yaml#/definitions/85)

**OBSERVATION_ONLY** · 单独源码目录和导航。
  测试或诊断专用；仅在实际源码可用条件下独立使用。没有生产流程依赖证据。

- [源码位置](../../../../src/test/integrasjonstester/kotlin/no/nav/familie/ba/sak/kjerne/e%C3%B8s/kompetanse/KompetanseTestController.kt#L37-L61)

## op.http.preprod-controller.sett-fom-pa-tomme-vilkar-til-fodselsdato

Endpoint

[源定义](../endpoint-facts/definitions/op.http.preprod-controller.sett-fom-pa-tomme-vilkar-til-fodselsdato.yaml) · [逐项许可](../reviews/stage-5-acceptance.yaml#/definitions/109)

**OBSERVATION_ONLY** · 单独源码目录和导航。
  测试或诊断专用；仅在实际源码可用条件下独立使用。没有生产流程依赖证据。

- [源码位置](../../../../src/main/kotlin/no/nav/familie/ba/sak/internal/PreprodController.kt#L25-L42)

## op.http.rolletilgang-database-test-controller.opprett-behandling

Endpoint

[源定义](../endpoint-facts/definitions/op.http.rolletilgang-database-test-controller.opprett-behandling.yaml) · [逐项许可](../reviews/stage-5-acceptance.yaml#/definitions/114)

**OBSERVATION_ONLY** · 单独源码目录和导航。
  测试或诊断专用；仅在实际源码可用条件下独立使用。没有生产流程依赖证据。

- [源码位置](../../../../src/test/enhetstester/kotlin/no/nav/familie/ba/sak/sikkerhet/RolletilgangDatabaseTestController.kt#L30-L37)

## op.http.saksstatistikk-controller.hent-behandling-dvh

Endpoint

[源定义](../endpoint-facts/definitions/op.http.saksstatistikk-controller.hent-behandling-dvh.yaml) · [逐项许可](../reviews/stage-5-acceptance.yaml#/definitions/115)

**OBSERVATION_ONLY** · 单独源码目录和导航。
  统计/诊断独立入口，按实际查询或写入范围处置；未作为业务编排步骤。

- [源码位置](../../../../src/main/kotlin/no/nav/familie/ba/sak/statistikk/saksstatistikk/SaksstatistikkController.kt#L30-L38)

## op.http.saksstatistikk-controller.hent-sak-dvh

Endpoint

[源定义](../endpoint-facts/definitions/op.http.saksstatistikk-controller.hent-sak-dvh.yaml) · [逐项许可](../reviews/stage-5-acceptance.yaml#/definitions/116)

**OBSERVATION_ONLY** · 单独源码目录和导航。
  统计/诊断独立入口，按实际查询或写入范围处置；未作为业务编排步骤。

- [源码位置](../../../../src/main/kotlin/no/nav/familie/ba/sak/statistikk/saksstatistikk/SaksstatistikkController.kt#L40-L48)

## op.http.saksstatistikk-controller.registrer-sendt-fra-statistikk

Endpoint

[源定义](../endpoint-facts/definitions/op.http.saksstatistikk-controller.registrer-sendt-fra-statistikk.yaml) · [逐项许可](../reviews/stage-5-acceptance.yaml#/definitions/117)

**OBSERVATION_ONLY** · 单独源码目录和导航。
  统计/诊断独立入口，按实际查询或写入范围处置；未作为业务编排步骤。

- [源码位置](../../../../src/main/kotlin/no/nav/familie/ba/sak/statistikk/saksstatistikk/SaksstatistikkController.kt#L53-L88)

## op.http.samhandler-controller.sok-samhandlerinfo-fra-navn

Endpoint

[源定义](../endpoint-facts/definitions/op.http.samhandler-controller.sok-samhandlerinfo-fra-navn.yaml) · [逐项许可](../reviews/stage-5-acceptance.yaml#/definitions/119)

**BLOCKED** · 仅保留历史源码和定义定位。
  pageRead 同时在 page 与 pageHttpRequest 声明，冻结整个 HTTP CALL。

- [源码位置](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/institusjon/SamhandlerController.kt#L17-L69)

## op.http.skatteetaten-controller.finn-personer-med-utvidet-barnetrygd-test

Endpoint

[源定义](../endpoint-facts/definitions/op.http.skatteetaten-controller.finn-personer-med-utvidet-barnetrygd-test.yaml) · [逐项许可](../reviews/stage-5-acceptance.yaml#/definitions/132)

**BLOCKED** · 仅保留历史源码和定义定位。
  历史定义字节保留，STANDALONE 仅供定位。同一 effectDisposition 的 evidence 键重复，宽松加载覆盖前值。合并证据键并严格复验前冻结独立组装。

- [源码位置](../../../../src/main/kotlin/no/nav/familie/ba/sak/ekstern/skatteetaten/SkatteetatenController.kt#L60-L68)

## op.http.skatteetaten-controller.hent-perioder-med-utvidet-barnetrygd-for-midlertidig-test

Endpoint

[源定义](../endpoint-facts/definitions/op.http.skatteetaten-controller.hent-perioder-med-utvidet-barnetrygd-for-midlertidig-test.yaml) · [逐项许可](../reviews/stage-5-acceptance.yaml#/definitions/134)

**OBSERVATION_ONLY** · 单独源码目录和导航。
  测试或诊断专用；仅在实际源码可用条件下独立使用。没有生产流程依赖证据。

- [源码位置](../../../../src/main/kotlin/no/nav/familie/ba/sak/ekstern/skatteetaten/SkatteetatenController.kt#L96-L108)

## op.http.test-verktoy-controller.hent-begrunnelsetest-pa-behandling

Endpoint

[源定义](../endpoint-facts/definitions/op.http.test-verktoy-controller.hent-begrunnelsetest-pa-behandling.yaml) · [逐项许可](../reviews/stage-5-acceptance.yaml#/definitions/141)

**OBSERVATION_ONLY** · 单独源码目录和导航。
  测试或诊断专用；仅在实际源码可用条件下独立使用。没有生产流程依赖证据。

- [源码位置](../../../../src/main/kotlin/no/nav/familie/ba/sak/internal/TestVerkt%C3%B8yController.kt#L133-L145)

## op.http.test-verktoy-controller.hent-simulering-pa-behandling

Endpoint

[源定义](../endpoint-facts/definitions/op.http.test-verktoy-controller.hent-simulering-pa-behandling.yaml) · [逐项许可](../reviews/stage-5-acceptance.yaml#/definitions/142)

**OBSERVATION_ONLY** · 单独源码目录和导航。
  测试或诊断专用；仅在实际源码可用条件下独立使用。没有生产流程依赖证据。

- [源码位置](../../../../src/main/kotlin/no/nav/familie/ba/sak/internal/TestVerkt%C3%B8yController.kt#L126-L131)

## op.http.test-verktoy-controller.hent-vedtaksperioder-test-pa-behandling

Endpoint

[源定义](../endpoint-facts/definitions/op.http.test-verktoy-controller.hent-vedtaksperioder-test-pa-behandling.yaml) · [逐项许可](../reviews/stage-5-acceptance.yaml#/definitions/143)

**OBSERVATION_ONLY** · 单独源码目录和导航。
  测试或诊断专用；仅在实际源码可用条件下独立使用。没有生产流程依赖证据。

- [源码位置](../../../../src/main/kotlin/no/nav/familie/ba/sak/internal/TestVerkt%C3%B8yController.kt#L147-L159)

## op.http.test-verktoy-controller.motta-hendelse-om-vedtak-om-overgangsstonad

Endpoint

[源定义](../endpoint-facts/definitions/op.http.test-verktoy-controller.motta-hendelse-om-vedtak-om-overgangsstonad.yaml) · [逐项许可](../reviews/stage-5-acceptance.yaml#/definitions/147)

**OBSERVATION_ONLY** · 单独源码目录和导航。
  测试或诊断专用；仅在实际源码可用条件下独立使用。没有生产流程依赖证据。

- [源码位置](../../../../src/main/kotlin/no/nav/familie/ba/sak/internal/TestVerkt%C3%B8yController.kt#L75-L88)

## op.http.test-verktoy-controller.redirect-til-barnetrygd

Endpoint

[源定义](../endpoint-facts/definitions/op.http.test-verktoy-controller.redirect-til-barnetrygd.yaml) · [逐项许可](../reviews/stage-5-acceptance.yaml#/definitions/148)

**OBSERVATION_ONLY** · 单独源码目录和导航。
  测试或诊断专用；仅在实际源码可用条件下独立使用。没有生产流程依赖证据。

- [源码位置](../../../../src/main/kotlin/no/nav/familie/ba/sak/internal/TestVerkt%C3%B8yController.kt#L161-L177)

## op.http.tilgang-controller.hent-tilgang-og-diskresjonskode

Endpoint

[源定义](../endpoint-facts/definitions/op.http.tilgang-controller.hent-tilgang-og-diskresjonskode.yaml) · [逐项许可](../reviews/stage-5-acceptance.yaml#/definitions/153)

**OBSERVATION_ONLY** · 单独源码目录和导航。
  独立技术查询，读取本次上下文或输入并返回本次结果；不加入业务状态链。

- [源码位置](../../../../src/main/kotlin/no/nav/familie/ba/sak/sikkerhet/TilgangController.kt#L16-L42)

## op.http.tilkjent-ytelse-test-controller.oppdater-endret-utebetaling-andeler

Endpoint

[源定义](../endpoint-facts/definitions/op.http.tilkjent-ytelse-test-controller.oppdater-endret-utebetaling-andeler.yaml) · [逐项许可](../reviews/stage-5-acceptance.yaml#/definitions/154)

**OBSERVATION_ONLY** · 单独源码目录和导航。
  测试或诊断专用；仅在实际源码可用条件下独立使用。没有生产流程依赖证据。

- [源码位置](../../../../src/test/integrasjonstester/kotlin/no/nav/familie/ba/sak/kjerne/e%C3%B8s/differanseberegning/TilkjentYtelseTestController.kt#L41-L65)

## op.http.utenlandsk-periodebelop-test-controller.endre-utenlandske-periodebelop

Endpoint

[源定义](../endpoint-facts/definitions/op.http.utenlandsk-periodebelop-test-controller.endre-utenlandske-periodebelop.yaml) · [逐项许可](../reviews/stage-5-acceptance.yaml#/definitions/157)

**OBSERVATION_ONLY** · 单独源码目录和导航。
  测试或诊断专用；仅在实际源码可用条件下独立使用。没有生产流程依赖证据。

- [源码位置](../../../../src/test/integrasjonstester/kotlin/no/nav/familie/ba/sak/kjerne/e%C3%B8s/utenlandskperiodebel%C3%B8p/UtenlandskPeriodebel%C3%B8pTestController.kt#L36-L60)

## op.http.valutakurs-test-controller.endre-valutakurser

Endpoint

[源定义](../endpoint-facts/definitions/op.http.valutakurs-test-controller.endre-valutakurser.yaml) · [逐项许可](../reviews/stage-5-acceptance.yaml#/definitions/161)

**OBSERVATION_ONLY** · 单独源码目录和导航。
  测试或诊断专用；仅在实际源码可用条件下独立使用。没有生产流程依赖证据。

- [源码位置](../../../../src/test/integrasjonstester/kotlin/no/nav/familie/ba/sak/kjerne/e%C3%B8s/valutakurs/ValutakursTestController.kt#L36-L60)

## op.http.vilkar-controller.hent-tekster-for-vilkarsbegrunnelser

Endpoint

[源定义](../endpoint-facts/definitions/op.http.vilkar-controller.hent-tekster-for-vilkarsbegrunnelser.yaml) · [逐项许可](../reviews/stage-5-acceptance.yaml#/definitions/170)

**OBSERVATION_ONLY** · 单独源码目录和导航。
  独立读取 Sanity 理由选项；候选没有证据要求先读选项再写资格。

- [源码位置](../../../../src/main/kotlin/no/nav/familie/ba/sak/kjerne/vilk%C3%A5rsvurdering/Vilk%C3%A5rController.kt#L151-L154)

## op.http.vilkarsvurdering-test-controller.oppdater-vilkarsvurdering-ibehandling

Endpoint

[源定义](../endpoint-facts/definitions/op.http.vilkarsvurdering-test-controller.oppdater-vilkarsvurdering-ibehandling.yaml) · [逐项许可](../reviews/stage-5-acceptance.yaml#/definitions/174)

**OBSERVATION_ONLY** · 单独源码目录和导航。
  测试或诊断专用；仅在实际源码可用条件下独立使用。没有生产流程依赖证据。

- [源码位置](../../../../src/test/integrasjonstester/kotlin/no/nav/familie/ba/sak/kjerne/vilk%C3%A5rsvurdering/Vilk%C3%A5rsvurderingTestController.kt#L109-L133)

## op.http.vilkarsvurdering-test-controller.opprett-behandling-med-vilkarsvurdering

Endpoint

[源定义](../endpoint-facts/definitions/op.http.vilkarsvurdering-test-controller.opprett-behandling-med-vilkarsvurdering.yaml) · [逐项许可](../reviews/stage-5-acceptance.yaml#/definitions/175)

**OBSERVATION_ONLY** · 单独源码目录和导航。
  测试或诊断专用；仅在实际源码可用条件下独立使用。没有生产流程依赖证据。

- [源码位置](../../../../src/test/integrasjonstester/kotlin/no/nav/familie/ba/sak/kjerne/vilk%C3%A5rsvurdering/Vilk%C3%A5rsvurderingTestController.kt#L64-L88)

## task.henlegg-behandling

Continuation

[源定义](../endpoint-facts/continuations/task.henlegg-behandling.yaml) · [逐项许可](../reviews/stage-5-acceptance.yaml#/definitions/183)

**OBSERVATION_ONLY** · 仅保留源码片段或位置。
  实际根只收到 Task；额外 payload 根绑定与内部解码冲突。保留 readValue 失败，等待 S3-DEF-AGED-DISMISSAL-TASK-INPUT 定向修复。

- [源码位置](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/HenleggBehandlingTask.kt#L31-L75)
- [片段观察许可](../reviews/stage-5-acceptance.yaml#/definitionUses/66) · 仅标题所指源码片段和阻塞说明。
  - `allowedPaths` `["HenleggBehandling task payload guards and dismissal step execution; no HTTP-controller toggle/externally-sent guards are invoked by this task."]`
  - `restrictionOrNonAdoptionReason` `实际根只收到 Task；额外 payload 根绑定与内部解码冲突。保留 readValue 失败，等待 S3-DEF-AGED-DISMISSAL-TASK-INPUT 定向修复。`

## task.publiser-vedtak-v2

Continuation

[源定义](../endpoint-facts/continuations/task.publiser-vedtak-v2.yaml) · [逐项许可](../reviews/stage-5-acceptance.yaml#/definitions/197)

**OBSERVATION_ONLY** · 仅保留源码片段或位置。
  共享定义只声明 payload，实际 doTask 接收 Task 并可能写回 metadata。保留独立已审源码片段，等待 S3-DEF-PUBLISH-DECISION-INPUT 解决边界投影。

- [源码位置](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/PubliserVedtakV2Task.kt#L16-L40)
- [片段观察许可](../reviews/stage-5-acceptance.yaml#/definitionUses/41) · 仅标题所指源码片段和阻塞说明。
  - `allowedPaths` `["Re-read committed treatment and map source VedtakV2 DTO, publish through selected Kafka producer, then record offset in Task metadata"]`
  - `restrictionOrNonAdoptionReason` `共享定义只声明 payload，实际 doTask 接收 Task 并可能写回 metadata。保留独立已审源码片段，等待 S3-DEF-PUBLISH-DECISION-INPUT 解决边界投影。`

## task.send-autobrev-6-18

Continuation

[源定义](../endpoint-facts/continuations/task.send-autobrev-6-18.yaml) · [逐项许可](../reviews/stage-5-acceptance.yaml#/definitions/199)

**OBSERVATION_ONLY** · 仅保留源码片段或位置。
  定义 review.extraction 仍为 IN_PROGRESS，候选引用仅保留定位；第 7 节门槛阻塞。

- [源码位置](../../../../src/main/kotlin/no/nav/familie/ba/sak/task/SendAutobrev6og18%C3%85rTask.kt#L25-L34)
- [仅定位许可](../reviews/stage-5-acceptance.yaml#/locationOnlyUses/0) · 源码定位。

## 历史 outbox 声明

- [`endpoint-facts/definitions/op.http.kompetanse-controller.oppdater-kompetanse.yaml#/continuations/0`](../endpoint-facts/definitions/op.http.kompetanse-controller.oppdater-kompetanse.yaml#/continuations/0) · [NOT_ADOPTED](../reviews/stage-5-acceptance.yaml#/historicalBareOutboxDeclarations/0) · 未验证该关系的实际触发路径与消费参数，或属于独立 outbox 轮询；不得由定义注册项默认推出顺序。
- [`endpoint-facts/definitions/op.http.kompetanse-controller.slett-kompetanse.yaml#/continuations/0`](../endpoint-facts/definitions/op.http.kompetanse-controller.slett-kompetanse.yaml#/continuations/0) · [NOT_ADOPTED](../reviews/stage-5-acceptance.yaml#/historicalBareOutboxDeclarations/1) · 未验证该关系的实际触发路径与消费参数，或属于独立 outbox 轮询；不得由定义注册项默认推出顺序。
- [`endpoint-facts/definitions/op.http.kompetanse-test-controller.endre-kompetanser.yaml#/continuations/0`](../endpoint-facts/definitions/op.http.kompetanse-test-controller.endre-kompetanser.yaml#/continuations/0) · [NOT_ADOPTED](../reviews/stage-5-acceptance.yaml#/historicalBareOutboxDeclarations/2) · 未验证该关系的实际触发路径与消费参数，或属于独立 outbox 轮询；不得由定义注册项默认推出顺序。
- [`endpoint-facts/definitions/op.http.utenlandsk-periodebelop-controller.oppdater-utenlandsk-periodebelop.yaml#/continuations/0`](../endpoint-facts/definitions/op.http.utenlandsk-periodebelop-controller.oppdater-utenlandsk-periodebelop.yaml#/continuations/0) · [NOT_ADOPTED](../reviews/stage-5-acceptance.yaml#/historicalBareOutboxDeclarations/3) · 未验证该关系的实际触发路径与消费参数，或属于独立 outbox 轮询；不得由定义注册项默认推出顺序。
- [`endpoint-facts/definitions/op.http.utenlandsk-periodebelop-controller.slett-utenlandsk-periodebelop.yaml#/continuations/0`](../endpoint-facts/definitions/op.http.utenlandsk-periodebelop-controller.slett-utenlandsk-periodebelop.yaml#/continuations/0) · [NOT_ADOPTED](../reviews/stage-5-acceptance.yaml#/historicalBareOutboxDeclarations/4) · 未验证该关系的实际触发路径与消费参数，或属于独立 outbox 轮询；不得由定义注册项默认推出顺序。
- [`endpoint-facts/definitions/op.http.utenlandsk-periodebelop-test-controller.endre-utenlandske-periodebelop.yaml#/continuations/0`](../endpoint-facts/definitions/op.http.utenlandsk-periodebelop-test-controller.endre-utenlandske-periodebelop.yaml#/continuations/0) · [NOT_ADOPTED](../reviews/stage-5-acceptance.yaml#/historicalBareOutboxDeclarations/5) · 未验证该关系的实际触发路径与消费参数，或属于独立 outbox 轮询；不得由定义注册项默认推出顺序。
- [`endpoint-facts/definitions/op.http.valutakurs-controller.oppdater-valutakurs.yaml#/continuations/0`](../endpoint-facts/definitions/op.http.valutakurs-controller.oppdater-valutakurs.yaml#/continuations/0) · [NOT_ADOPTED](../reviews/stage-5-acceptance.yaml#/historicalBareOutboxDeclarations/6) · 未验证该关系的实际触发路径与消费参数，或属于独立 outbox 轮询；不得由定义注册项默认推出顺序。
- [`endpoint-facts/definitions/op.http.valutakurs-controller.slett-valutakurs.yaml#/continuations/0`](../endpoint-facts/definitions/op.http.valutakurs-controller.slett-valutakurs.yaml#/continuations/0) · [NOT_ADOPTED](../reviews/stage-5-acceptance.yaml#/historicalBareOutboxDeclarations/7) · 未验证该关系的实际触发路径与消费参数，或属于独立 outbox 轮询；不得由定义注册项默认推出顺序。
- [`endpoint-facts/definitions/op.http.valutakurs-test-controller.endre-valutakurser.yaml#/continuations/0`](../endpoint-facts/definitions/op.http.valutakurs-test-controller.endre-valutakurser.yaml#/continuations/0) · [NOT_ADOPTED](../reviews/stage-5-acceptance.yaml#/historicalBareOutboxDeclarations/8) · 未验证该关系的实际触发路径与消费参数，或属于独立 outbox 轮询；不得由定义注册项默认推出顺序。
