# KorrigertEtterbetalingController

## GET /api/korrigertetterbetaling/behandling/{behandlingId}

- **Operation ID:** `hentAlleKorrigerteEtterbetalingPåBehandling`
- **Handler:** `KorrigertEtterbetalingController.hentAlleKorrigerteEtterbetalingPåBehandling`
- **Type:** `SYNC_READ`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Returnerer hele historikken av korrigerte etterbetalinger på behandlingen, både aktive og inaktive.

### 2. Input og validering

Tar `behandlingId`; krever behandlingstilgang `ACCESS` og minst `VEILEDER`. Ingen redigerbarhetskontroll fordi operasjonen er lesende.

### 3. Felles kallkjede

Tilgang/rolle → `KorrigertEtterbetalingService.finnAlleKorrigeringerPåBehandling` → repository-query på behandling-ID → map hver entitet til `RestKorrigertEtterbetaling` → suksessressurs.

### 4. Reelle grener

Ingen treff gir tom suksessliste. Queryen filtrerer ikke på `aktiv`, og har ingen eksplisitt sortering; alle versjoner returneres i databasens uspesifiserte rekkefølge.

### 5. Lesing

Leser `KORRIGERT_ETTERBETALING` koblet til behandlingen, i tillegg til tilgangsgrunnlaget.

### 6. Lokal persistensvirkning

Ingen.

### 7. Kall til andre tjenester

Ingen domenespesifikke eksterne kall; tilgangskontroll kan bruke familie-integrasjoner.

### 8. Asynkrone ettervirkninger

Ingen.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med `Ressurs.success(List<RestKorrigertEtterbetaling>)`. Tilgangs- og repositoryfeil propageres. Ingen eksplisitt servicetransaksjon; ett repositoryoppslag utgjør lesingen.

### 10. Usikkerheter

Ingen uavklart kontrollflyt; rekkefølgen er bevisst ikke utledet uten `ORDER BY`.

## POST /api/korrigertetterbetaling/behandling/{behandlingId}

- **Operation ID:** `opprettKorrigertEtterbetalingPåBehandling`
- **Handler:** `KorrigertEtterbetalingController.opprettKorrigertEtterbetalingPåBehandling`
- **Type:** `SYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Oppretter en ny aktiv korrigert etterbetaling på behandlingen og gjør en eventuell tidligere aktiv korrigering inaktiv, slik at historikken beholdes.

### 2. Input og validering

Tar `behandlingId` og `KorrigertEtterbetalingRequest(årsak, begrunnelse?, beløp)`. Krever behandlingstilgang `CREATE`, minst `SAKSBEHANDLER` og redigerbar behandling. Enum må kunne deserialiseres, men det finnes ingen Bean Validation eller lokal kontroll av positivt beløp, begrunnelseslengde eller årsak/begrunnelse-kombinasjon.

### 3. Felles kallkjede

Tilgang/rolle → hent behandling → redigerbarhet → map request til aktiv entitet → `KorrigertEtterbetalingService.lagreKorrigertEtterbetaling` (`@Transactional`) → finn aktiv → eventuelt sett inaktiv/saveAndFlush → skriv korrigeringslogg for ny aktiv verdi → save ny rad → bygg utvidet behandling.

### 4. Reelle grener

Finnes en aktiv korrigering, deaktiveres den før ny lagres; ellers opprettes bare ny. Loggen beskriver alltid den nye aktive korrigeringens årsak, beløp og begrunnelse, med «Ingen begrunnelse» ved null. Negativt eller null beløp avvises ikke av denne kjeden.

### 5. Lesing

Leser behandling/redigerbarhet og eventuell aktiv korrigering. Responsbygging leser utvidet behandlingsgrunnlag.

### 6. Lokal persistensvirkning

Oppdaterer eventuell gammel rad til `aktiv=false`, lagrer en ny `aktiv=true`-rad og oppretter `KORRIGERT_ETTERBETALING`-logg. Ingen senere beregnings-, vedtaks- eller stegresett utføres her.

### 7. Kall til andre tjenester

Ingen domenespesifikke eksterne write-kall; tilgang og responsbygging kan gjøre eksterne lesekall.

### 8. Asynkrone ettervirkninger

Ingen event, task eller producer.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med utvidet behandling. Gammel deaktivering, logg og ny rad ligger i én servicetransaksjon og rulles tilbake samlet ved feil. Responsen bygges etter service-retur; responsfeil kan derfor skje etter commit.

### 10. Usikkerheter

Ingen uavklart kontrollflyt. Koden har ingen eksplisitt unik databasegaranti vist her for maksimalt én aktiv rad ved samtidige requests.

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: KorrigertEtterbetaling
  instances:
  - instanceRole: previousActiveKorrigertEtterbetaling
    identity:
      input: path.behandlingId through repository association
      binding: KorrigertEtterbetaling.id or association key
    stateTransitions:
    - stateDimension: activeStatus
      sourceMapping:
        fields:
        - KorrigertEtterbetaling.aktiv
        interpretation: true/ACTIVE 表示活动，false/INACTIVE 表示保留历史但不再活动
      trigger:
        branch: 第 4 节对应的成功持久化分支
        step: 1
      from:
        kind: EXACT
        state: ACTIVE
      to:
        kind: EXACT
        state: INACTIVE
      guards:
      - 第 2、4 节列出的权限、存在性、可编辑性和业务校验
      outcome: SUCCESS
      transaction:
        boundary: LOCAL_TRANSACTION
        committedBeforeHttpSuccess: true
        rollbackOnLocalFailure: true
      asyncBoundary: SYNCHRONOUS_LOCAL
      evidence: &id001
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/korrigertetterbetaling/KorrigertEtterbetalingController.kt
        lines: 36-56
        fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/korrigertetterbetaling/KorrigertEtterbetalingService.kt
        lines: 21-41
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
    dataMutations: []
    observations: []
- objectType: KorrigertEtterbetaling
  instances:
  - instanceRole: newKorrigertEtterbetaling
    identity:
      input: generated id; association from path.behandlingId
      binding: KorrigertEtterbetaling.id
    stateTransitions:
    - stateDimension: persistenceLifecycle
      sourceMapping:
        fields:
        - repository existence for KorrigertEtterbetaling.id
        interpretation: repository 保存、查询或删除证明持久化存在性
      trigger:
        branch: 第 4 节对应的成功持久化分支
        step: 1
      from:
        kind: EXACT
        state: NON_EXISTENT
      to:
        kind: EXACT
        state: EXISTING
      guards:
      - 第 2、4 节列出的权限、存在性、可编辑性和业务校验
      outcome: SUCCESS
      transaction:
        boundary: LOCAL_TRANSACTION
        committedBeforeHttpSuccess: true
        rollbackOnLocalFailure: true
      asyncBoundary: SYNCHRONOUS_LOCAL
      evidence: *id001
    dataMutations: []
    observations: []
observations: null
sourceVerifiedPersistence:
  summary: Oppdaterer eventuell gammel rad til `aktiv=false`, lagrer en ny `aktiv=true`-rad og oppretter `KORRIGERT_ETTERBETALING`-logg. Ingen senere beregnings-, vedtaks- eller stegresett utføres her.
  evidence: *id001
transactionFacts:
  boundary: LOCAL_TRANSACTION
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: true
  partialSuccessPossible: true
  detail: Ingen event, task eller producer. HTTP 200 med utvidet behandling. Gammel deaktivering, logg og ny rad ligger i én servicetransaksjon og rulles tilbake samlet ved feil. Responsen bygges etter service-retur; responsfeil kan derfor skje etter commit.
asyncContinuations: []
unresolvedPreStates: []
```

## PATCH /api/korrigertetterbetaling/behandling/{behandlingId}

- **Operation ID:** `settKorrigertEtterbetalingTilInaktivPåBehandling`
- **Handler:** `KorrigertEtterbetalingController.settKorrigertEtterbetalingTilInaktivPåBehandling`
- **Type:** `SYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Angrer gjeldende korrigert etterbetaling ved å sette den aktive raden inaktiv og skrive en angrelogg.

### 2. Input og validering

Tar `behandlingId`; krever behandlingstilgang `UPDATE`, minst `SAKSBEHANDLER` og redigerbar behandling. Det kreves ikke at en aktiv korrigering finnes.

### 3. Felles kallkjede

Tilgang/rolle → hent behandling → redigerbarhet → `KorrigertEtterbetalingService.settKorrigeringPåBehandlingTilInaktiv` (`@Transactional`) → finn aktiv → ved treff sett `aktiv=false` og logg → JPA dirty checking → bygg utvidet behandling.

### 4. Reelle grener

Aktiv rad gir deaktivering og loggtittel «Korrigert etterbetaling er angret» med tom tekst. Ingen aktiv rad gir null fra service, ingen logg og fortsatt vellykket endpointrespons.

### 5. Lesing

Leser behandling/redigerbarhet og aktiv korrigering; deretter utvidet behandlingsdata.

### 6. Lokal persistensvirkning

Ved treff oppdateres `aktiv=false` gjennom dirty checking og en `KORRIGERT_ETTERBETALING`-logg lagres. Ingen rad slettes og ingen beregning/vedtak/steg resettes.

### 7. Kall til andre tjenester

Ingen domenespesifikke eksterne write-kall; tilgang og responsbygging kan gjøre eksterne lesekall.

### 8. Asynkrone ettervirkninger

Ingen.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med utvidet behandling også ved no-op. Deaktivering og logg er atomiske i servicetransaksjonen. Respons bygges etter commit, så senere responsfeil reverserer ikke angreoperasjonen.

### 10. Usikkerheter

Ingen uavklart kontrollflyt; manglende eksplisitt save er kildebekreftet JPA dirty checking innen transaksjonen.

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: KorrigertEtterbetaling
  instances:
  - instanceRole: currentKorrigertEtterbetaling
    identity:
      input: path.behandlingId through repository association
      binding: KorrigertEtterbetaling.id or association key
    stateTransitions:
    - stateDimension: activeStatus
      sourceMapping:
        fields:
        - KorrigertEtterbetaling.aktiv
        interpretation: true/ACTIVE 表示活动，false/INACTIVE 表示保留历史但不再活动
      trigger:
        branch: 第 4 节对应的成功持久化分支
        step: 1
      from:
        kind: EXACT
        state: ACTIVE
      to:
        kind: EXACT
        state: INACTIVE
      guards:
      - 第 2、4 节列出的权限、存在性、可编辑性和业务校验
      outcome: SUCCESS
      transaction:
        boundary: LOCAL_TRANSACTION
        committedBeforeHttpSuccess: true
        rollbackOnLocalFailure: true
      asyncBoundary: SYNCHRONOUS_LOCAL
      evidence: &id001
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/korrigertetterbetaling/KorrigertEtterbetalingController.kt
        lines: 72-92
        fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/korrigertetterbetaling/KorrigertEtterbetalingService.kt
        lines: 34-54
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
    dataMutations: []
    observations: []
observations: null
sourceVerifiedPersistence:
  summary: Ved treff oppdateres `aktiv=false` gjennom dirty checking og en `KORRIGERT_ETTERBETALING`-logg lagres. Ingen rad slettes og ingen beregning/vedtak/steg resettes.
  evidence: *id001
transactionFacts:
  boundary: LOCAL_TRANSACTION
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: true
  partialSuccessPossible: true
  detail: Ingen. HTTP 200 med utvidet behandling også ved no-op. Deaktivering og logg er atomiske i servicetransaksjonen. Respons bygges etter commit, så senere responsfeil reverserer ikke angreoperasjonen.
asyncContinuations: []
unresolvedPreStates: []
```
