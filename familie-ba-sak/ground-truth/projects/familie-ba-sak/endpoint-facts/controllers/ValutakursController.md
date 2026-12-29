# ValutakursController

## PUT /api/differanseberegning/valutakurs/{behandlingId}

- **Operation ID:** `oppdaterValutakurs`
- **Handler:** `ValutakursController.oppdaterValutakurs`
- **Type:** `SYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Legger en valutakursoppdatering inn i behandlingens periode-/barn-tidslinje. Ved endret valutakode/dato hentes normalt kurs fra ECB; islandske kroner før 1. februar 2018 settes manuelt. Reell endring tilbakestiller senere behandlingsdata.

### 2. Input og validering

`behandlingId` og `RestValutakurs(id, fom?, tom?, barnIdenter, valutakursdato?, valutakode?, kurs?, status)`. Ingen Bean Validation-feltkrav eller lokal positivitet/periodevalidering. Krever behandlingstilgang `UPDATE`, `SAKSBEHANDLER` og redigerbar behandling. Barnidenter må kunne løses, men medlemskap i behandlingens persongrunnlag valideres ikke her. I vanlig ECB-gren må request-ID-en finnes for sammenligning; eierskap til pathbehandlingen valideres ikke.

### 3. Felles kallkjede

Tilgang/rolle/redigerbarhet → `PersonidentService.hentAktør` → DTO til ny `Valutakurs` → manuell ISK-gren eller `ValutakursService.hentValutakurs(request.id)` → ved endret kode/dato `ECBService.hentValutakurs`/`ValutakursRestClient` → `ValutakursService.oppdaterValutakurs` → `PeriodeOgBarnSkjemaService.endreSkjemaer`/tidslinjedifferanse → repository deleteAll/saveAll → reset-abonnent → bygg utvidet behandling.

### 4. Reelle grener

`valutakode=ISK` og dato før 2018-02-01 bruker innsendt kurs uten ECB og uten oppslag av eksisterende ID. Ellers hentes eksisterende rad globalt: hvis både kode/dato finnes og én av dem er endret, erstattes requestkurs med ECB-beregnet valuta→NOK-kurs; uendret eller ufullstendig kode/dato beholder innsendt kurs. Dermed kan kurs endres manuelt når dato/kode er uendret. Tidslinjeoppdateringen kan splitte/slå sammen flere rader; ingen differanse gir ingen reset.

### 5. Lesing

Leser tilgang/redigerbarhet, aktøridenter, eventuell eksisterende valutakurs etter global ID, alle pathbehandlingens valutakurser og behandling/vedtak/steg/tilbakekreving for reset.

### 6. Lokal persistensvirkning

Sletter/lagrer valutakurstidslinjens differanse og barnkoblinger. Ved endring kan reset-abonnenten slette vedtaksperioder/tilbakekreving og sette behandlingen til `BEHANDLINGSRESULTAT`.

### 7. Kall til andre tjenester

ECB/valutakurstjenesten kalles når kode eller dato er endret i ordinær gren; den henter NOK og valgt valuta mot EUR og beregner kursen. PDL kan kalles for ukjente identer, og tilgang kan bruke familie-integrasjoner.

### 8. Asynkrone ettervirkninger

Ingen; reset-abonnenten kjøres synkront.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med utvidet behandling. `ValutakursService.oppdaterValutakurs` har ingen `@Transactional`; differansens repositorykall og reset-abonnentens transaksjon mangler derfor en kildebekreftet felles atomisk grense. ECB-validerings-/klientfeil oppstår før lagring; senere feil kan gi delvis lokal commit. Responsbygging skjer til slutt.

### 10. Usikkerheter

Ingen uavklart domenegren. Enkelrepository-transaksjoner håndteres av Spring Data, men en samlet servicetransaksjon finnes ikke i koden.

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: Valutakurs
  instances:
  - instanceRole: targetValutakurs
    identity:
      input: path.behandlingId through repository association
      binding: Valutakurs.id or association key
    stateTransitions: []
    dataMutations:
    - field: Valutakurs persisted fields
      change: Sletter/lagrer valutakurstidslinjens differanse og barnkoblinger. Ved endring kan reset-abonnenten slette vedtaksperioder/tilbakekreving og sette behandlingen til `BEHANDLINGSRESULTAT`.
      reasonNotState: 源码未证明这些字段构成独立有限业务状态维度
    observations: []
observations: null
sourceVerifiedPersistence:
  summary: Sletter/lagrer valutakurstidslinjens differanse og barnkoblinger. Ved endring kan reset-abonnenten slette vedtaksperioder/tilbakekreving og sette behandlingen til `BEHANDLINGSRESULTAT`.
  evidence:
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/eøs/valutakurs/ValutakursController.kt
    lines: 38-58
    fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/personident/PersonidentService.kt
    lines: 76-96
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/eøs/valutakurs/ValutakursService.kt
    lines: 20-40
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/ecb/ECBService.kt
    lines: 25-45
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/eøs/valutakurs/ValutakursService.kt
    lines: 25-45
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/eøs/felles/PeriodeOgBarnSkjemaService.kt
    lines: 21-41
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
transactionFacts:
  boundary: LOCAL_TRANSACTION
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: true
  partialSuccessPossible: true
  detail: Ingen; reset-abonnenten kjøres synkront. HTTP 200 med utvidet behandling. `ValutakursService.oppdaterValutakurs` har ingen `@Transactional`; differansens repositorykall og reset-abonnentens transaksjon mangler derfor en kildebekreftet felles atomisk grense. ECB-validerings-/klientfeil oppstår før lagring; senere feil kan gi delvis lokal commit. Responsbygging skjer til slutt.
asyncContinuations: []
unresolvedPreStates: []
```

## DELETE /api/differanseberegning/valutakurs/{behandlingId}/{valutakursId}

- **Operation ID:** `slettValutakurs`
- **Handler:** `ValutakursController.slettValutakurs`
- **Type:** `SYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Fjerner dato/kursinnholdet fra en valgt valutakursperiode, normaliserer tidslinjen og tilbakestiller senere behandlingsdata ved endring.

### 2. Input og validering

`behandlingId` og `valutakursId`. Krever behandlingstilgang `DELETE`, `SAKSBEHANDLER` og redigerbar behandling. Valutakursen må eksistere og være knyttet til pathens behandling; dette valideres i felles skjematjeneste.

### 3. Felles kallkjede

Tilgang/rolle/redigerbarhet → `ValutakursService.slettValutakurs` → `PeriodeOgBarnSkjemaService.slettSkjema` → getById/eierskapskontroll → `utenInnhold` → slå sammen og lagre differanse → reset-abonnent → bygg utvidet behandling.

### 4. Reelle grener

Manglende/fremmed rad avvises. `utenInnhold` nuller valutakursdato og kurs, men beholder valutakode, periode og barn før tidslinjen normaliseres. Flere rader kan derfor slettes/lagres. Ingen differanse gir ingen reset.

### 5. Lesing

Leser valgt og alle behandlingens valutakurser samt reset-/responsgrunnlag.

### 6. Lokal persistensvirkning

Oppdaterer valutakurstidslinjen og koblinger; kan slette vedtaksperioder/tilbakekreving og reset behandlingssteg.

### 7. Kall til andre tjenester

Ingen ECB-kall ved sletting; bare eventuell ekstern behandlingstilgang.

### 8. Asynkrone ettervirkninger

Ingen.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med utvidet behandling. Slettemetoden har ingen samlet `@Transactional`; repositorydifferanse og abonnentreset kan derfor committes delvis ved senere feil. Responsbygging skjer etterpå.

### 10. Usikkerheter

Ingen uavklart kontrollflyt; transaksjonsusikkerheten er begrenset til Spring Datas per-kall-grenser.

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: Valutakurs
  instances:
  - instanceRole: targetValutakurs
    identity:
      input: path.valutakursId
      binding: Valutakurs.id
    stateTransitions:
    - stateDimension: persistenceLifecycle
      sourceMapping:
        fields:
        - repository existence for Valutakurs.id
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
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/eøs/valutakurs/ValutakursController.kt
        lines: 63-83
        fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/eøs/valutakurs/ValutakursService.kt
        lines: 28-48
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/eøs/felles/PeriodeOgBarnSkjemaService.kt
        lines: 34-54
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
    dataMutations: []
    observations: []
observations: null
sourceVerifiedPersistence:
  summary: Oppdaterer valutakurstidslinjen og koblinger; kan slette vedtaksperioder/tilbakekreving og reset behandlingssteg.
  evidence: *id001
transactionFacts:
  boundary: LOCAL_TRANSACTION
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: true
  partialSuccessPossible: true
  detail: Ingen. HTTP 200 med utvidet behandling. Slettemetoden har ingen samlet `@Transactional`; repositorydifferanse og abonnentreset kan derfor committes delvis ved senere feil. Responsbygging skjer etterpå.
asyncContinuations: []
unresolvedPreStates: []
```
