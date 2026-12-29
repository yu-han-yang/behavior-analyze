# UtenlandskPeriodebeløpController

## PUT /api/differanseberegning/utenlandskperidebeløp/{behandlingId}

- **Operation ID:** `oppdaterUtenlandskPeriodebeløp`
- **Handler:** `UtenlandskPeriodebeløpController.oppdaterUtenlandskPeriodebeløp`
- **Type:** `SYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Legger en oppdatering av utenlandsk ytelsesbeløp inn i behandlingens periode-/barn-tidslinje, omregner beløpet til månedlig verdi, tilpasser valutakurser og tilbakestiller senere behandlingsdata ved reell endring.

### 2. Input og validering

`behandlingId` og `RestUtenlandskPeriodebeløp(id, fom?, tom?, barnIdenter, beløp?, valutakode?, intervall?, kalkulertMånedligBeløp?, status)`. `@Valid` håndhever bare at oppgitt `beløp` ikke er negativt. Barnidenter må kunne løses til aktører. Krever behandlingstilgang `UPDATE`, `SAKSBEHANDLER` og redigerbar behandling. Det finnes ingen eksplisitt fom/tom-, ikke-tom-barn- eller behandlingstilhørighetsvalidering i controlleren. Request-ID-en må finnes, men kan tilhøre en annen behandling.

### 3. Felles kallkjede

Tilgang/rolle/redigerbarhet → `PersonidentService.hentAktør` per barn → `UtenlandskPeriodebeløpRepository.getById(request.id)` → DTO-konvertering som viderefører eksisterende `utbetalingsland` og beregner månedlig beløp → `UtenlandskPeriodebeløpService.oppdater...` → `PeriodeOgBarnSkjemaService.endreSkjemaer`/tidslinjedifferanse → repository deleteAll/saveAll → synkrone abonnenter tilpasser valutakurser og resetter behandling → bygg utvidet behandling.

### 4. Reelle grener

Null beløp eller intervall gir null kalkulert månedsbeløp; ellers konverteres beløpet etter intervallet, og innsendt `kalkulertMånedligBeløp` ignoreres. `utbetalingsland` tas alltid fra raden med request-ID, også om den tilhører en annen behandling. Tidslinjealgoritmen kan splitte/slå sammen/erstatte flere rader. Uten faktisk differanse kjøres ingen abonnenter. Endret valuta-/periodegrunnlag kan opprette blanke/tilpassede valutakursperioder.

### 5. Lesing

Leser behandlingstilgang, aktøridenter, eksisterende rad etter global ID, alle pathbehandlingens utenlandske periodebeløp og valutakurser samt vedtak/steg/tilbakekreving for reset.

### 6. Lokal persistensvirkning

Sletter/lagrer tidslinjedifferansen for utenlandske periodebeløp og barnkoblinger. Abonnenter kan erstatte valutakurser, slette vedtaksperioder/tilbakekreving og sette steget til `BEHANDLINGSRESULTAT`.

### 7. Kall til andre tjenester

PDL kan brukes for ukjente identreferanser; behandlingstilgang kan bruke familie-integrasjoner. Ingen øvrige eksterne klienter eller tasks.

### 8. Asynkrone ettervirkninger

Ingen; abonnentene kjøres synkront.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med oppdatert utvidet behandling. `UtenlandskPeriodebeløpService.oppdater...` mangler `@Transactional`; repository delete/save og abonnentenes egne transaksjoner har derfor ingen kildebekreftet felles atomisk grense. En senere abonnent-/reset-/responsefeil kan oppstå etter delvis commit. Eksterne tilgangs-/PDL-oppslag er uansett utenfor lokal transaksjon.

### 10. Usikkerheter

Ingen uavklart kontrollflyt. Faktisk Spring Data-transaksjonsgrense per repositorykall er rammeverksstyrt, men fraværet av en samlet servicetransaksjon er kildebekreftet.

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: UtenlandskPeriodebeløp
  instances:
  - instanceRole: targetUtenlandskPeriodebelp
    identity:
      input: path.behandlingId through repository association
      binding: UtenlandskPeriodebeløp.id or association key
    stateTransitions: []
    dataMutations:
    - field: UtenlandskPeriodebeløp persisted fields
      change: Sletter/lagrer tidslinjedifferansen for utenlandske periodebeløp og barnkoblinger. Abonnenter kan erstatte valutakurser, slette vedtaksperioder/tilbakekreving og sette steget til `BEHANDLINGSRESULTAT`.
      reasonNotState: 源码未证明这些字段构成独立有限业务状态维度
    observations: []
observations: null
sourceVerifiedPersistence:
  summary: Sletter/lagrer tidslinjedifferansen for utenlandske periodebeløp og barnkoblinger. Abonnenter kan erstatte valutakurser, slette vedtaksperioder/tilbakekreving og sette steget til `BEHANDLINGSRESULTAT`.
  evidence:
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/eøs/utenlandskperiodebeløp/UtenlandskPeriodebeløpController.kt
    lines: 37-57
    fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/personident/PersonidentService.kt
    lines: 76-96
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/eøs/felles/PeriodeOgBarnSkjemaService.kt
    lines: 21-41
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
transactionFacts:
  boundary: LOCAL_TRANSACTION
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: true
  partialSuccessPossible: true
  detail: Ingen; abonnentene kjøres synkront. HTTP 200 med oppdatert utvidet behandling. `UtenlandskPeriodebeløpService.oppdater...` mangler `@Transactional`; repository delete/save og abonnentenes egne transaksjoner har derfor ingen kildebekreftet felles atomisk grense. En senere abonnent-/reset-/responsefeil kan oppstå etter delvis commit. Eksterne tilgangs-/PDL-oppslag er uansett utenfor lokal transaksjon.
asyncContinuations: []
unresolvedPreStates: []
```

## DELETE /api/differanseberegning/utenlandskperidebeløp/{behandlingId}/{utenlandskPeriodebeløpId}

- **Operation ID:** `slettUtenlandskPeriodebeløp`
- **Handler:** `UtenlandskPeriodebeløpController.slettUtenlandskPeriodebeløp`
- **Type:** `SYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Fjerner innholdet i én utenlandsk-beløpsperiode, normaliserer behandlingens tidslinje og kjører valutakurs-/reset-abonnenter ved endring.

### 2. Input og validering

`behandlingId` og `utenlandskPeriodebeløpId`. Krever behandlingstilgang `DELETE`, `SAKSBEHANDLER` og redigerbar behandling. Skjemaet må eksistere og må være knyttet til pathens behandling; eierskapet valideres i `slettSkjema`.

### 3. Felles kallkjede

Tilgang/rolle/redigerbarhet → `UtenlandskPeriodebeløpService.slett...` → `PeriodeOgBarnSkjemaService.slettSkjema` → `getById`/eierskapskontroll → erstatt valgt periode med `utenInnhold` → slå sammen/lagre differanse → abonnenter tilpasser valutakurs og resetter behandlingen → bygg utvidet behandling.

### 4. Reelle grener

Manglende eller fremmed behandlingsrad avvises. «Sletting» blanker beløp/valuta/intervall/månedsbeløp over periodens barn og normaliserer deretter hele tidslinjen, så flere rader kan slettes/lagres. `utbetalingsland` beholdes av `utenInnhold`. Ingen differanse gir ingen abonnentkall.

### 5. Lesing

Leser valgt og øvrige utenlandske perioder, valutakurser og reset-/responsgrunnlag.

### 6. Lokal persistensvirkning

Oppdaterer utenlandsk-beløpstidslinjen og barnkoblinger, kan tilpasse valutakurstidslinjen og slette senere vedtaks-/tilbakekrevingsdata samt reset steg.

### 7. Kall til andre tjenester

Ingen utover eventuell ekstern behandlingstilgang.

### 8. Asynkrone ettervirkninger

Ingen.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med utvidet behandling. Også slettemetoden mangler samlet `@Transactional`; differanselagring og abonnenttransaksjoner kan derfor være delvis committet ved senere feil. Responsbygging skjer til slutt.

### 10. Usikkerheter

Ingen uavklart domenegren; rammeverksstyrte enkelrepository-transaksjoner er eneste transaksjonsdetalj som ikke uttrykkes eksplisitt i koden.

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: UtenlandskPeriodebeløp
  instances:
  - instanceRole: targetUtenlandskPeriodebelp
    identity:
      input: path.utenlandskPeriodebeløpId
      binding: UtenlandskPeriodebeløp.id
    stateTransitions:
    - stateDimension: persistenceLifecycle
      sourceMapping:
        fields:
        - repository existence for UtenlandskPeriodebeløp.id
        interpretation: repository 保存、查询或删除证明持久化存在性
      trigger:
        branch: 第 4 节对应的成功持久化分支
        step: 1
      from:
        kind: EXACT
        state: EXISTING
      to:
        kind: EXACT
        state: DELETED
      guards:
      - 第 2、4 节列出的权限、存在性、可编辑性和业务校验
      outcome: SUCCESS
      transaction:
        boundary: MULTIPLE_LOCAL_TRANSACTIONS
        committedBeforeHttpSuccess: true
        rollbackOnLocalFailure: false
      asyncBoundary: SYNCHRONOUS_LOCAL
      evidence: &id001
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/eøs/utenlandskperiodebeløp/UtenlandskPeriodebeløpController.kt
        lines: 63-83
        fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/eøs/felles/PeriodeOgBarnSkjemaService.kt
        lines: 34-54
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
    dataMutations: []
    observations: []
observations: null
sourceVerifiedPersistence:
  summary: Oppdaterer utenlandsk-beløpstidslinjen og barnkoblinger, kan tilpasse valutakurstidslinjen og slette senere vedtaks-/tilbakekrevingsdata samt reset steg.
  evidence: *id001
transactionFacts:
  boundary: MULTIPLE_LOCAL_TRANSACTIONS
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: false
  partialSuccessPossible: true
  detail: Ingen. HTTP 200 med utvidet behandling. Også slettemetoden mangler samlet `@Transactional`; differanselagring og abonnenttransaksjoner kan derfor være delvis committet ved senere feil. Responsbygging skjer til slutt.
asyncContinuations: []
unresolvedPreStates: []
```
