# KompetanseController

## PUT /api/kompetanse/{behandlingId}

- **Operation ID:** `oppdaterKompetanse`
- **Handler:** `KompetanseController.oppdaterKompetanse`
- **Type:** `SYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Legger en kompetanseoppdatering inn i behandlingens periode-/barn-tidslinjer, splitter/slår sammen eksisterende kompetanser, tilpasser utenlandske periodebeløp og tilbakestiller behandlingen til behandlingsresultat ved reell endring.

### 2. Input og validering

`behandlingId` og `RestKompetanse(id, fom, tom?, barnIdenter, aktiviteter/land/resultat, erAnnenForelderOmfattet...)`. Requestens `id` overføres ikke til domenet og styrer ikke hvilken rad som oppdateres; oppdateringen anvendes som periode-/barn-overlegg. Krever behandlingstilgang `UPDATE`, `SAKSBEHANDLER` og redigerbar behandling. Alle barnidenter må kunne løses til aktører. `fom` og minst ett barn kreves, `fom≤tom`, og valgte aktiviteter må være gyldige for søker/annen forelder gitt lovgivningsflagget. Det valideres ikke her at aktørene er barn i behandlingens persongrunnlag.

### 3. Felles kallkjede

Tilgang/rolle/redigerbarhet → per ident `PersonidentService.hentAktør` → `RestKompetanse.tilKompetanse` → controllervalidering → transaksjonell `KompetanseService.oppdaterKompetanse` → `PeriodeOgBarnSkjemaService.endreSkjemaer` → beregn invers/rekursiv tidslinjeoppdatering og slå sammen → repository deleteAll/saveAll av differansen → synkrone abonnenter: tilpass utenlandske periodebeløp og reset behandling → bygg utvidet behandling.

### 4. Reelle grener

Ugyldig periode, tom barneliste eller aktivitet/lovgivningskombinasjon avvises. Ident kan løses lokalt eller via PDL. Oppdateringen kan være en normal eller beregnet invers oppdatering, og kan splitte, erstatte, fjerne eller slå sammen flere rader. Hvis beregnet differanse er tom, kalles ingen abonnenter og behandlingen resettes ikke. Ved endring tilpasses bare utenlandske periodebeløp som følger sekundærlandskompetanse.

### 5. Lesing

Leser tilgang/redigerbarhet, personident/aktør, alle eksisterende kompetanser for behandlingen, utenlandske periodebeløp og behandlingens aktive vedtak/steg/tilbakekreving ved reset; responsen leser utvidet grunnlag.

### 6. Lokal persistensvirkning

Sletter og lagrer kompetanser som utgjør tidslinjedifferansen, inkludert barnas koblingstabell. Abonnenten kan erstatte/splitte utenlandske periodebeløp og deres koblinger; dens abonnent kan slette vedtaksperioder/tilbakekreving og sette steget til `BEHANDLINGSRESULTAT`.

### 7. Kall til andre tjenester

PDL kan kalles for ident som ikke finnes lokalt; behandlingstilgang kan bruke familie-integrasjoner. Ingen annen ekstern tjeneste, producer eller task brukes.

### 8. Asynkrone ettervirkninger

Ingen; hele abonnentkjeden utføres synkront.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med oppdatert utvidet behandling. Kompetansedifferanse, utenlandske beløp og reset deltar i `KompetanseService`-transaksjonen og rulles tilbake samlet ved feil. PDL-/tilgangsoppslag er eksterne. Responsbygging skjer etter commit.

### 10. Usikkerheter

Ingen uavklart kontrollflyt. At requestens `id` ignoreres og at barnemedlemskap ikke valideres i denne kjeden er kildebekreftet.

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: Kompetanse
  instances:
  - instanceRole: targetKompetanse
    identity:
      input: path.behandlingId through repository association
      binding: Kompetanse.id or association key
    stateTransitions: []
    dataMutations:
    - field: Kompetanse persisted fields
      change: Sletter og lagrer kompetanser som utgjør tidslinjedifferansen, inkludert barnas koblingstabell. Abonnenten kan erstatte/splitte utenlandske periodebeløp og deres koblinger; dens abonnent kan slette vedtaksperioder/tilbakekreving og sette steget til `BEHANDLINGSRESULTAT`.
      reasonNotState: 源码未证明这些字段构成独立有限业务状态维度
    observations: []
observations: null
sourceVerifiedPersistence:
  summary: Sletter og lagrer kompetanser som utgjør tidslinjedifferansen, inkludert barnas koblingstabell. Abonnenten kan erstatte/splitte utenlandske periodebeløp og deres koblinger; dens abonnent kan slette vedtaksperioder/tilbakekreving og sette steget til `BEHANDLINGSRESULTAT`.
  evidence:
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/eøs/kompetanse/KompetanseController.kt
    lines: 39-59
    fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/personident/PersonidentService.kt
    lines: 76-96
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/eøs/kompetanse/KompetanseService.kt
    lines: 28-48
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/eøs/felles/PeriodeOgBarnSkjemaService.kt
    lines: 21-41
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
transactionFacts:
  boundary: LOCAL_TRANSACTION
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: true
  partialSuccessPossible: true
  detail: Ingen; hele abonnentkjeden utføres synkront. HTTP 200 med oppdatert utvidet behandling. Kompetansedifferanse, utenlandske beløp og reset deltar i `KompetanseService`-transaksjonen og rulles tilbake samlet ved feil. PDL-/tilgangsoppslag er eksterne. Responsbygging skjer etter commit.
asyncContinuations: []
unresolvedPreStates: []
```

## DELETE /api/kompetanse/{behandlingId}/{kompetanseId}

- **Operation ID:** `slettKompetanse`
- **Handler:** `KompetanseController.slettKompetanse`
- **Type:** `SYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Fjerner innholdet i en valgt kompetanseperiode fra behandlingens kompetansetidslinje, normaliserer gjenværende perioder og kjører samme tilpasning/reset-abonnenter som ved oppdatering.

### 2. Input og validering

`behandlingId` og `kompetanseId`. Krever behandlingstilgang `DELETE`, `SAKSBEHANDLER` og redigerbar behandling. Skjemaet må eksistere og `skjemaTilSletting.behandlingId` må være lik pathens behandlingId; ellers feil.

### 3. Felles kallkjede

Tilgang/rolle/redigerbarhet → transaksjonell `KompetanseService.slettKompetanse` → `PeriodeOgBarnSkjemaService.slettSkjema` → `getById` + eierskapskontroll → erstatt valgt skjema med `utenInnhold`, slå sammen/normaliser → lagre differanse → abonnenter for utenlandske periodebeløp og behandlingsreset → bygg utvidet behandling.

### 4. Reelle grener

Manglende/annen behandlings kompetanse avvises. «Sletting» bygger først et blankt skjema over samme periode/barn og normaliserer tidslinjen; resultatet kan innebære flere repository deletes/saves enn én direkte rad-sletting. Uten faktisk differanse kalles ingen abonnenter.

### 5. Lesing

Leser valgt og alle behandlingens kompetanseskjemaer, utenlandske periodebeløp og reset-/responsgrunnlag.

### 6. Lokal persistensvirkning

Oppdaterer kompetansetidslinjen via differanse-delete/save, kan tilpasse utenlandske periodebeløp, og kan slette vedtaksperioder/tilbakekreving og reset behandlingssteg.

### 7. Kall til andre tjenester

Ingen utover eventuell ekstern behandlingstilgang.

### 8. Asynkrone ettervirkninger

Ingen; abonnenter er synkrone.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med utvidet behandling. Alle lokale kompetanse-, periodebeløp- og resetendringer er atomiske i servicetransaksjonen. Responsbygging skjer etter commit.

### 10. Usikkerheter

Ingen.

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: Kompetanse
  instances:
  - instanceRole: targetKompetanse
    identity:
      input: path.kompetanseId
      binding: Kompetanse.id
    stateTransitions:
    - stateDimension: persistenceLifecycle
      sourceMapping:
        fields:
        - repository existence for Kompetanse.id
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
        boundary: LOCAL_TRANSACTION
        committedBeforeHttpSuccess: true
        rollbackOnLocalFailure: true
      asyncBoundary: SYNCHRONOUS_LOCAL
      evidence: &id001
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/eøs/kompetanse/KompetanseController.kt
        lines: 61-81
        fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/eøs/kompetanse/KompetanseService.kt
        lines: 32-52
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/eøs/felles/PeriodeOgBarnSkjemaService.kt
        lines: 34-54
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
    dataMutations: []
    observations: []
observations: null
sourceVerifiedPersistence:
  summary: Oppdaterer kompetansetidslinjen via differanse-delete/save, kan tilpasse utenlandske periodebeløp, og kan slette vedtaksperioder/tilbakekreving og reset behandlingssteg.
  evidence: *id001
transactionFacts:
  boundary: LOCAL_TRANSACTION
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: true
  partialSuccessPossible: true
  detail: Ingen; abonnenter er synkrone. HTTP 200 med utvidet behandling. Alle lokale kompetanse-, periodebeløp- og resetendringer er atomiske i servicetransaksjonen. Responsbygging skjer etter commit.
asyncContinuations: []
unresolvedPreStates: []
```
