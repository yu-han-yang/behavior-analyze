# SatsendringController

## POST /api/satsendring/saker-uten-sats

- **Operation ID:** `finnSakerUtenSisteSats`
- **Handler:** `SatsendringController.finnSakerUtenSisteSats`
- **Type:** `ASYNC_READ`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Starter et ikke-durabelt bakgrunnssøk etter løpende fagsaker som ikke er oppdatert med siste satser, og skriver de funne fagsak-ID-ene til applikasjonsloggen i grupper på opptil 1000.

### 2. Input og validering

Ingen request-body eller path-parametre. Controlleren krever Azure-token, men metoden gjør ingen eksplisitt rolle-, handling- eller fagsakstilgangskontroll. Den genererer en tilfeldig `callId`.

### 3. Felles kallkjede

Generer UUID → opprett `CoroutineScope(SupervisorJob())` → `launch` → `SatsendringService.finnLøpendeFagsakerUtenSisteSats(callId)` → sidevis `FagsakRepository.finnLøpendeFagsaker` → parallelt per fagsak `BehandlingHentOgPersisterService.hentSisteBehandlingSomErVedtatt` og `AndelerTilkjentYtelseOgEndreteUtbetalingerService.finnAndelerTilkjentYtelseMedEndreteUtbetalinger` → `erOppdatertMedSisteSatser` → logg resultat.

### 4. Reelle grener

Fagsak uten siste vedtatte behandling regnes som oppdatert og tas ikke med. Ellers tas saken med når beregnede andeler/endringer ikke dekker siste satser. Repository-slices leses til det ikke finnes flere; tomt resultat gir bare overskriftsloggen og ingen ID-gruppe.

### 5. Lesing

Leser alle løpende fagsak-ID-er sidevis med 10 000 per slice, siste vedtatte behandling og tilkjente/endret-utbetaling-andeler for hver aktuell behandling.

### 6. Lokal persistensvirkning

Ingen databaseendring; resultatet finnes bare i logger.

### 7. Kall til andre tjenester

Ingen; søket er repository-basert.

### 8. Asynkrone ettervirkninger

Arbeidet kjører i en ny in-process coroutine uten persistert task. Det overlever ikke nødvendigvis prosessstans, og `SupervisorJob` gjør ikke utfallet tilgjengelig for HTTP-kallet. MDC settes til generert `callId` i bakgrunnsjobben.

### 9. Retur, feil og transaksjonssynlighet

Returnerer umiddelbart HTTP 200 med `Pair("callId", callId)`; det bekrefter oppstart, ikke ferdig søk. Feil før `launch` kan påvirke responsen, mens repository-/beregningsfeil i coroutinen skjer etter responsen og blir ikke returnert. Lesingene har ingen felles eksplisitt transaksjon eller snapshot.

### 10. Usikkerheter

Ingen uavklart kildekodegren; konkret resultat og om bakgrunnsjobben rekker å fullføre avhenger av runtime-data og prosesslevetid.

## POST /api/satsendring/henleggBehandlingerMedLangFristSenereEnn/{valideringsdato}

- **Operation ID:** `henleggBehandlingerMedLangLiggetid`
- **Handler:** `SatsendringController.henleggBehandlingerMedLangLiggetid`
- **Type:** `ASYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Planlegger teknisk henleggelse av oppgitte behandlinger, men den senere tasken henlegger bare dersom behandlingens eneste uferdige `BehandleSak`-oppgave har ferdigstillingsfrist etter angitt kontroll-dato.

### 2. Input og validering

Body er `Set<String>` med behandlings-ID-er; hver streng konverteres med `toLong()` under iterasjonen. `valideringsdato` parses som ISO-`LocalDate`. Koden bruker `assert(dato.isAfter(now.plusMonths(1)))`; denne fremtidskontrollen utføres bare når JVM assertions er aktivert. Parse-/assert-feil gir bad request «Ugyldig dato». Ingen eksplisitt rolle- eller behandlingstilgang utover Azure-beskyttelsen.

### 3. Felles kallkjede

Parse dato → per body-verdi `OpprettTaskService.opprettHenleggBehandlingTask` → `TaskRepositoryWrapper.save` av `HenleggBehandlingTaskDTO(TEKNISK_VEDLIKEHOLD, "Satsendring", dato)` → senere `HenleggBehandlingTask.doTask` → hent behandling → finn én uferdig lokal `BehandleSak`-oppgave → hent ekstern oppgavefrist → eventuelt `StegService.håndterHenleggBehandling` → `HenleggBehandling`/`FerdigstillBehandling`-steg og arbeidsfordelingsoppslag.

### 4. Reelle grener

Ugyldig dato avvises før tasks. Tomt sett gir null tasks og suksess. En allerede avsluttet behandling gir task-resultat «allerede avsluttet». Manglende eller flere enn én aktuell oppgave, manglende/ugyldig frist eller oppslagsfeil feiler tasken. Frist lik eller før kontroll-dato stopper uten henleggelse; bare frist etter dato gjennomfører henleggelse. Konverterings-/lagringsfeil midt i inputsettet kan inntreffe etter at tidligere tasks er lagret.

### 5. Lesing

HTTP-fasen leser bare dato/input. Tasken leser behandling, lokale oppgaver, ekstern oppgave med frist og arbeidsfordeling; henleggelses-/ferdigstillingsstegene leser nødvendig behandlings-, vedtaks- og oppgavegrunnlag.

### 6. Lokal persistensvirkning

HTTP-fasen lagrer én `HenleggBehandling`-task per gyldig behandlings-ID. Ved utførelse kan tasken henlegge og avslutte behandlingen, oppdatere steg/status/resultat/logg og utføre de øvrige lokale virkningene i ferdigstillingskjeden. Taskmetadata fylles med fagsak, behandlende enhet og resultat.

### 7. Kall til andre tjenester

Tasken henter oppgaven fra familie-integrasjoner/Oppgave. Henleggelses- og ferdigstillingskjeden kan ferdigstille oppgaver og gjennomføre øvrige integrasjonskall som er knyttet til behandlingsstegene.

### 8. Asynkrone ettervirkninger

Hver task er av type `HenleggBehandling`, har `maxAntallFeil=1`, og validerer status og oppgavefrist først ved senere kjøring. HTTP-responsen inneholder ikke taskutfallet.

### 9. Retur, feil og transaksjonssynlighet

Ved planlegging returneres HTTP 200 med antall inputbehandlinger. Datoavvisning returnerer bad request. `opprettHenleggBehandlingTask` er transaksjonell per kall, men controllerløkken har ingen samlet transaksjon; tidligere tasks kan derfor være committet dersom en senere ID eller lagring feiler. Senere tasktransaksjon og eksterne oppgavevirkninger er adskilt fra HTTP-kallet.

### 10. Usikkerheter

Det kan ikke avgjøres fra koden alene om JVM assertions er aktivert i aktuell runtime; derfor kan kravet om dato senere enn én måned være aktivt eller effektivt ute av kraft. Selve parse- og taskgrenene er kildebekreftet.

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: HenleggBehandlingTask
  instances:
  - instanceRole: createdTask
    identity:
      input: generated task id; payload/properties carry correlation
      binding: HenleggBehandlingTask.id and payload/properties
    stateTransitions:
    - stateDimension: executionLifecycle
      sourceMapping:
        fields:
        - HenleggBehandlingTask.id
        - HenleggBehandlingTask.type
        - HenleggBehandlingTask.triggerTid
        interpretation: Task 行及类型、payload/属性、触发时间证明已排队
      trigger:
        branch: 第 4 节对应的成功持久化分支
        step: 1
      from:
        kind: EXACT
        state: NON_EXISTENT
      to:
        kind: EXACT
        state: SCHEDULED
      guards:
      - 第 2、4 节列出的权限、存在性、可编辑性和业务校验
      outcome: SUCCESS
      transaction:
        boundary: MULTIPLE_LOCAL_TRANSACTIONS
        committedBeforeHttpSuccess: true
        rollbackOnLocalFailure: false
      asyncBoundary: TASK_SCHEDULED_ONLY
      evidence: &id001
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/autovedtak/satsendring/SatsendringController.kt
        lines: 78-98
        fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
      - path: src/main/kotlin/no/nav/familie/ba/sak/task/OpprettTaskService.kt
        lines: 134-154
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/config/TaskRepositoryWrapper.kt
        lines: 17-37
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/task/HenleggBehandlingTask.kt
        lines: 31-51
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/StegService.kt
        lines: 336-356
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
    dataMutations: []
    observations: []
observations:
- objectType: Behandling
  instanceRole: observedBehandling
  identity:
    input: path.valideringsdato
    binding: Behandling.id 或查询关联键
  reason: 本 Endpoint 对该对象只读取、校验、构造响应或关联异步后续，未确认同步本地状态转移
  evidence: *id001
- objectType: Task
  instanceRole: observedTask
  identity:
    input: generated task id; payload/properties carry correlation
    binding: Task.id 或查询关联键
  reason: 本 Endpoint 对该对象只读取、校验、构造响应或关联异步后续，未确认同步本地状态转移
  evidence: *id001
sourceVerifiedPersistence:
  summary: HTTP-fasen lagrer én `HenleggBehandling`-task per gyldig behandlings-ID. Ved utførelse kan tasken henlegge og avslutte behandlingen, oppdatere steg/status/resultat/logg og utføre de øvrige lokale virkningene i ferdigstillingskjeden. Taskmetadata fylles med fagsak, behandlende enhet og resultat.
  evidence: *id001
transactionFacts:
  boundary: MULTIPLE_LOCAL_TRANSACTIONS
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: false
  partialSuccessPossible: true
  detail: Hver task er av type `HenleggBehandling`, har `maxAntallFeil=1`, og validerer status og oppgavefrist først ved senere kjøring. HTTP-responsen inneholder ikke taskutfallet. Ved planlegging returneres HTTP 200 med antall inputbehandlinger. Datoavvisning returnerer bad request. `opprettHenleggBehandlingTask` er transaksjonell per kall, men controllerløkken har ingen samlet transaksjon; tidligere tasks kan derfor være committet dersom en senere ID eller lagring feiler. Senere tasktransaksjon og eksterne oppgavevirkninger er adskilt fra HTTP-kallet.
asyncContinuations:
- boundary: AFTER_HTTP_COMMIT
  facts: Hver task er av type `HenleggBehandling`, har `maxAntallFeil=1`, og validerer status og oppgavefrist først ved senere kjøring. HTTP-responsen inneholder ikke taskutfallet.
  endpointCommittedEffectsOnly: true
unresolvedPreStates: []
```

## GET /api/satsendring/{fagsakId}/kan-kjore-satsendring

- **Operation ID:** `kanKjøreSatsendringPåFagsak`
- **Handler:** `SatsendringController.kanKjøreSatsendringPåFagsak`
- **Type:** `READ_ONLY`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Svar på om en manuell satsendring kan kjøres, definert utelukkende som at fagsaken ennå ikke er oppdatert med siste satser.

### 2. Input og validering

`fagsakId: Long`. Metoden er Azure-beskyttet, men har ingen eksplisitt rolle-, audit- eller fagsakstilgangskontroll.

### 3. Felles kallkjede

`StartSatsendring.kanGjennomføreSatsendringManuelt` → `SatsendringService.erFagsakOppdatertMedSisteSatser` → hent siste vedtatte behandling → eventuelt hent andeler med endrede utbetalinger → `erOppdatertMedSisteSatser` → neger resultatet.

### 4. Reelle grener

Ingen siste vedtatte behandling regnes som «oppdatert» og gir derfor `false`. Eksisterende behandling gir `true` bare når andelene ikke er på siste sats; eksisterende `Satskjøring` eller åpen behandling inngår ikke i denne sjekken.

### 5. Lesing

Leser siste vedtatte behandling og dens tilkjente/endret-utbetaling-andeler.

### 6. Lokal persistensvirkning

Ingen.

### 7. Kall til andre tjenester

Ingen.

### 8. Asynkrone ettervirkninger

Ingen.

### 9. Retur, feil og transaksjonssynlighet

Returnerer HTTP 200 med `Ressurs<Boolean>`. Repository-/beregningsfeil propageres; separate lesinger har ingen eksplisitt felles transaksjon.

### 10. Usikkerheter

Ingen uavklart kildekodegren; vurderingen er datadrevet på lagrede andeler.

### 11. 对象状态事实

```yaml
objectStateFacts: []
observations:
- objectType: Satskjøring
  instanceRole: observedSatskjring
  identity:
    input: path.fagsakId
    binding: Satskjøring.id 或查询关联键
  reason: 本 Endpoint 对该对象只读取、校验、构造响应或关联异步后续，未确认同步本地状态转移
  evidence: &id001
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/autovedtak/satsendring/SatsendringController.kt
    lines: 65-85
    fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/autovedtak/satsendring/StartSatsendring.kt
    lines: 137-157
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/autovedtak/satsendring/SatsendringService.kt
    lines: 21-41
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
sourceVerifiedPersistence:
  summary: Ingen.
  evidence: *id001
transactionFacts:
  boundary: READ_ONLY_OR_EXTERNAL_BOUNDARY
  committedBeforeHttpSuccess: false
  rollbackOnLocalFailure: false
  partialSuccessPossible: false
  detail: Ingen. Returnerer HTTP 200 med `Ressurs<Boolean>`. Repository-/beregningsfeil propageres; separate lesinger har ingen eksplisitt felles transaksjon.
asyncContinuations: []
unresolvedPreStates: []
```

## GET /api/satsendring/kjorsatsendring/{fagsakId}

- **Operation ID:** `utførSatsendringITaskPåFagsak`
- **Handler:** `SatsendringController.utførSatsendringITaskPåFagsak`
- **Type:** `ASYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Tvinger frem planlegging av ordinær satsendring for én fagsak ved å opprette satskjøring og `satsendring`-task for det hardkodede aktive tidspunktet juli 2023.

### 2. Input og validering

`fagsakId: Long`. Bare Azure-token kreves; det gjøres ingen rolle-, fagsakstilgangs-, eksistens-, status-, «allerede oppdatert»- eller duplikatsjekk før lagring.

### 3. Felles kallkjede

`StartSatsendring.opprettSatsendringForFagsak` → `hentAktivSatsendringstidspunkt` (`2023-07`) → `OpprettTaskService.opprettSatsendringTask` (`REQUIRES_NEW`) → `SatskjøringRepository.save` → `TaskRepositoryWrapper.save` → senere `SatsendringTask.doTask` → `AutovedtakSatsendringService.kjørBehandling`.

### 4. Reelle grener

HTTP-fasen har ingen funksjonell gren. Fordi `satskjoering.fk_fagsak_id` er unik, eksisterende satskjøring for samme fagsak kan gi databasefeil i stedet for ny task. Tasken kan konstatere allerede oppdatert sats, avvise/utsette på grunn av åpen behandling, sette en behandling på maskinell vent når snike-toggle tillater det, eller opprette og føre en automatisk revurdering frem til iverksett-/ferdigstillingspunktet.

### 5. Lesing

Ingen domenelesing før planlegging. Tasken leser satskjøring, siste vedtatte og eventuell åpen behandling, logg, andeler/utbetalinger og alt person-, vilkårs-, beregnings-, vedtaks- og arbeidsfordelingsgrunnlag som autovedtakstegene krever.

### 6. Lokal persistensvirkning

Lagrer `Satskjøring` og task atomisk i en ny transaksjon. Senere kan den markere satskjøring ferdig/feilet, sette eksisterende behandling maskinelt på vent, opprette revurdering med årsak `SATSENDRING`, kopiere/beregne grunnlag, opprette vedtak, automatisk totrinnskontroll og logger samt lagre videre task.

### 7. Kall til andre tjenester

Ingen i HTTP-fasen. Autovedtaksstegene kan kalle PDL, Infotrygd og familie-integrasjoner/arbeidsfordeling; en senere `IverksettMotOppdragTask` sender vedtaket mot Oppdrag.

### 8. Asynkrone ettervirkninger

`SatsendringTask` har `maxAntallFeil=1`. Ved vellykket behandling lagres enten `IverksettMotOppdragTask` eller `FerdigstillBehandlingTask`; iverksett-taskens completion oppretter status-fra-Oppdrag- og Bisys-tasks.

### 9. Retur, feil og transaksjonssynlighet

Returnerer HTTP 200 med «Trigget satsendring …» først etter at satskjøring og task er committet. Planleggingsfeil propageres. Senere behandling skjer i egen tasktransaksjon og påvirker ikke HTTP-responsen; eksterne sideeffekter kan ikke rulles tilbake med lokale data.

### 10. Usikkerheter

Ingen uavklart kildekodegren. Konkret taskutfall avhenger av fagsakens runtime-tilstand og eksterne svar.

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: SatsendringTask
  instances:
  - instanceRole: createdTask
    identity:
      input: generated task id; payload/properties carry correlation
      binding: SatsendringTask.id and payload/properties
    stateTransitions:
    - stateDimension: executionLifecycle
      sourceMapping:
        fields:
        - SatsendringTask.id
        - SatsendringTask.type
        - SatsendringTask.triggerTid
        interpretation: Task 行及类型、payload/属性、触发时间证明已排队
      trigger:
        branch: 第 4 节对应的成功持久化分支
        step: 1
      from:
        kind: EXACT
        state: NON_EXISTENT
      to:
        kind: EXACT
        state: SCHEDULED
      guards:
      - 第 2、4 节列出的权限、存在性、可编辑性和业务校验
      outcome: SUCCESS
      transaction:
        boundary: LOCAL_TRANSACTION
        committedBeforeHttpSuccess: true
        rollbackOnLocalFailure: true
      asyncBoundary: TASK_SCHEDULED_ONLY
      evidence: &id001
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/autovedtak/satsendring/SatsendringController.kt
        lines: 40-60
        fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/autovedtak/satsendring/StartSatsendring.kt
        lines: 169-189
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/task/OpprettTaskService.kt
        lines: 118-138
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/config/TaskRepositoryWrapper.kt
        lines: 17-37
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/task/SatsendringTask.kt
        lines: 21-41
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/autovedtak/satsendring/AutovedtakSatsendringService.kt
        lines: 60-80
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
    dataMutations: []
    observations: []
observations:
- objectType: Task
  instanceRole: observedTask
  identity:
    input: generated task id; payload/properties carry correlation
    binding: Task.id 或查询关联键
  reason: 本 Endpoint 对该对象只读取、校验、构造响应或关联异步后续，未确认同步本地状态转移
  evidence: *id001
- objectType: Satskjøring
  instanceRole: observedSatskjring
  identity:
    input: path.fagsakId
    binding: Satskjøring.id 或查询关联键
  reason: 本 Endpoint 对该对象只读取、校验、构造响应或关联异步后续，未确认同步本地状态转移
  evidence: *id001
sourceVerifiedPersistence:
  summary: Lagrer `Satskjøring` og task atomisk i en ny transaksjon. Senere kan den markere satskjøring ferdig/feilet, sette eksisterende behandling maskinelt på vent, opprette revurdering med årsak `SATSENDRING`, kopiere/beregne grunnlag, opprette vedtak, automatisk totrinnskontroll og logger samt lagre videre task.
  evidence: *id001
transactionFacts:
  boundary: LOCAL_TRANSACTION
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: true
  partialSuccessPossible: true
  detail: '`SatsendringTask` har `maxAntallFeil=1`. Ved vellykket behandling lagres enten `IverksettMotOppdragTask` eller `FerdigstillBehandlingTask`; iverksett-taskens completion oppretter status-fra-Oppdrag- og Bisys-tasks. Returnerer HTTP 200 med «Trigget satsendring …» først etter at satskjøring og task er committet. Planleggingsfeil propageres. Senere behandling skjer i egen tasktransaksjon og påvirker ikke HTTP-responsen; eksterne sideeffekter kan ikke rulles tilbake med lokale data.'
asyncContinuations:
- boundary: SYNCHRONOUS_OR_EXTERNAL_CONTINUATION
  facts: '`SatsendringTask` har `maxAntallFeil=1`. Ved vellykket behandling lagres enten `IverksettMotOppdragTask` eller `FerdigstillBehandlingTask`; iverksett-taskens completion oppretter status-fra-Oppdrag- og Bisys-tasks.'
  endpointCommittedEffectsOnly: true
unresolvedPreStates: []
```

## POST /api/satsendring/kjorsatsendring

- **Operation ID:** `utførSatsendringITaskPåFagsaker`
- **Handler:** `SatsendringController.utførSatsendringITaskPåFagsaker`
- **Type:** `ASYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Planlegger samme ordinære satsendring som enkeltendepunktet, én gang for hver unik fagsak-ID i requestsettet.

### 2. Input og validering

Body er `Set<Long>`. Tomt sett godtas. Bare Azure-token kreves; ingen eksplisitt rolle-/fagsakstilgang eller funksjonell forhåndsvalidering utføres.

### 3. Felles kallkjede

Per ID: `StartSatsendring.opprettSatsendringForFagsak` → aktivt tidspunkt `2023-07` → `OpprettTaskService.opprettSatsendringTask` (`REQUIRES_NEW`) → lagre `Satskjøring` og `satsendring`-task → senere samme `SatsendringTask`/autovedtakskjede som for enkeltendepunktet.

### 4. Reelle grener

Tomt sett returnerer suksess uten writes. Hver ID forsøkes uten status-/duplikatsjekk. Feil på én ID avbryter videre iterasjon, men allerede behandlede ID-er er committet. Senere taskgrener er allerede-utført, åpen-behandling-grenene og vellykket automatisk revurdering.

### 5. Lesing

Ingen domenelesing i HTTP-fasen; de senere taskene leser de samme fagsak-, behandling-, sats-, logg-, beregnings- og vedtaksgrunnlagene som enkeltvarianten.

### 6. Lokal persistensvirkning

Lagrer inntil én `Satskjøring` og én task per ID. Hver ID har selvstendig `REQUIRES_NEW`-transaksjon. Senere persistensvirkninger tilsvarer enkeltvarianten og omfatter behandling, grunnlag, vedtak, kontroll, logger og videre tasks.

### 7. Kall til andre tjenester

Ingen synkront i HTTP-fasen; senere taskkjeder kan bruke PDL, Infotrygd, familie-integrasjoner og Oppdrag.

### 8. Asynkrone ettervirkninger

Én uavhengig `SatsendringTask` per vellykket planlagt ID, med mulig videre iverksett-/ferdigstillingskjede.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 inneholder det innsendte settet når alle planlegginger lykkes. Fordi hver task opprettes i ny transaksjon finnes ingen batch-atomisitet; en feilrespons kan forekomme etter delvis commit. Taskresultater er adskilt fra responsen.

### 10. Usikkerheter

Ingen uavklart kildekodegren; hvilke ID-er som rekker å bli committet før eventuell feil følger iterasjonsrekkefølgen til runtime-settet.

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: SatsendringTask
  instances:
  - instanceRole: createdTask
    identity:
      input: generated task id; payload/properties carry correlation
      binding: SatsendringTask.id and payload/properties
    stateTransitions:
    - stateDimension: executionLifecycle
      sourceMapping:
        fields:
        - SatsendringTask.id
        - SatsendringTask.type
        - SatsendringTask.triggerTid
        interpretation: Task 行及类型、payload/属性、触发时间证明已排队
      trigger:
        branch: 第 4 节对应的成功持久化分支
        step: 1
      from:
        kind: EXACT
        state: NON_EXISTENT
      to:
        kind: EXACT
        state: SCHEDULED
      guards:
      - 第 2、4 节列出的权限、存在性、可编辑性和业务校验
      outcome: SUCCESS
      transaction:
        boundary: LOCAL_TRANSACTION
        committedBeforeHttpSuccess: true
        rollbackOnLocalFailure: true
      asyncBoundary: TASK_SCHEDULED_ONLY
      evidence: &id001
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/autovedtak/satsendring/SatsendringController.kt
        lines: 46-66
        fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/autovedtak/satsendring/StartSatsendring.kt
        lines: 169-189
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/task/OpprettTaskService.kt
        lines: 118-138
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
    dataMutations: []
    observations: []
observations:
- objectType: Satskjøring
  instanceRole: observedSatskjring
  identity:
    input: validated request and repository association
    binding: Satskjøring.id 或查询关联键
  reason: 本 Endpoint 对该对象只读取、校验、构造响应或关联异步后续，未确认同步本地状态转移
  evidence: *id001
sourceVerifiedPersistence:
  summary: Lagrer inntil én `Satskjøring` og én task per ID. Hver ID har selvstendig `REQUIRES_NEW`-transaksjon. Senere persistensvirkninger tilsvarer enkeltvarianten og omfatter behandling, grunnlag, vedtak, kontroll, logger og videre tasks.
  evidence: *id001
transactionFacts:
  boundary: LOCAL_TRANSACTION
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: true
  partialSuccessPossible: true
  detail: Én uavhengig `SatsendringTask` per vellykket planlagt ID, med mulig videre iverksett-/ferdigstillingskjede. HTTP 200 inneholder det innsendte settet når alle planlegginger lykkes. Fordi hver task opprettes i ny transaksjon finnes ingen batch-atomisitet; en feilrespons kan forekomme etter delvis commit. Taskresultater er adskilt fra responsen.
asyncContinuations:
- boundary: SYNCHRONOUS_OR_EXTERNAL_CONTINUATION
  facts: Én uavhengig `SatsendringTask` per vellykket planlagt ID, med mulig videre iverksett-/ferdigstillingskjede.
  endpointCommittedEffectsOnly: true
unresolvedPreStates: []
```

## POST /api/satsendring/kjorsatsendringForListeMedIdenter

- **Operation ID:** `utførSatsendringPåListeIdenter`
- **Handler:** `SatsendringController.utførSatsendringPåListeIdenter`
- **Type:** `ASYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Slår opp hver ident, finner aktørens ikke-arkiverte løpende fagsaker og planlegger satsendring bare for saker som verken har registrert satskjøring for aktivt tidspunkt eller allerede bruker siste satser.

### 2. Input og validering

Body er `Set<String>` uten formatvalidering. Tomt sett godtas. Azure-token kreves, men ingen eksplisitt rolle- eller persontilgangskontroll utføres. Identen må kunne kobles til en aktør med aktiv ident.

### 3. Felles kallkjede

Per ident `PersonidentService.hentAktør` → lokale ident-/aktørrepositories, eventuelt `PdlIdentRestClient.hentIdenter` → `FagsakRepository.finnFagsakerForAktør` → filtrer `!arkivert && status=LØPENDE` → per sak `SatskjøringRepository.findByFagsakIdAndSatsTidspunkt` og `SatsendringService.erFagsakOppdatertMedSisteSatser` → ved behov `OpprettTaskService.opprettSatsendringTask` → senere ordinær taskkjede.

### 4. Reelle grener

Ingen fagsaker eller bare arkiverte/ikke-løpende saker gir ingen task. Eksisterende satskjøring kortslutter uten satskontroll. Uten satskjøring opprettes task bare når siste vedtatte behandling finnes og andelene ikke er oppdatert; manglende vedtatt behandling regnes som oppdatert. Ident-/PDL-/repository-/lagringsfeil avbryter resten av iterasjonen etter eventuelle tidligere commits.

### 5. Lesing

Leser personident/aktør lokalt og ved behov i PDL, aktørens fagsaker, satskjøring, siste vedtatte behandling og tilkjente/endret-utbetaling-andeler.

### 6. Lokal persistensvirkning

Identoppslaget kalles med `lagre=false`, så en helt ukjent aktør bygges ikke varig her. For hver kvalifisert fagsak lagres `Satskjøring` og `satsendring`-task i en ny transaksjon; senere virkninger følger ordinær satsendringskjede.

### 7. Kall til andre tjenester

PDL kalles dersom ident/aktør ikke allerede kan løses lokalt. Ingen andre eksterne kall i HTTP-fasen; senere tasks kan kalle de samme integrasjonene som øvrig satsendring.

### 8. Asynkrone ettervirkninger

Hver kvalifisert sak får en `SatsendringTask`, som kan opprette automatisk revurdering og videre iverksett-/ferdigstillingstasks.

### 9. Retur, feil og transaksjonssynlighet

Returnerer HTTP 200 med antall innsendte identer, ikke antall opprettede tasks. Det finnes ingen samlet transaksjon over identsettet; tidligere `REQUIRES_NEW`-opprettelser består ved senere feil. Taskutfall kommer etter responsen.

### 10. Usikkerheter

Ingen uavklart kildekodegren; PDL-behov og antall kvalifiserte fagsaker er datadrevet.

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: SatsendringTask
  instances:
  - instanceRole: createdTask
    identity:
      input: generated task id; payload/properties carry correlation
      binding: SatsendringTask.id and payload/properties
    stateTransitions:
    - stateDimension: executionLifecycle
      sourceMapping:
        fields:
        - SatsendringTask.id
        - SatsendringTask.type
        - SatsendringTask.triggerTid
        interpretation: Task 行及类型、payload/属性、触发时间证明已排队
      trigger:
        branch: 第 4 节对应的成功持久化分支
        step: 1
      from:
        kind: EXACT
        state: NON_EXISTENT
      to:
        kind: EXACT
        state: SCHEDULED
      guards:
      - 第 2、4 节列出的权限、存在性、可编辑性和业务校验
      outcome: SUCCESS
      transaction:
        boundary: MULTIPLE_LOCAL_TRANSACTIONS
        committedBeforeHttpSuccess: true
        rollbackOnLocalFailure: false
      asyncBoundary: TASK_SCHEDULED_ONLY
      evidence: &id001
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/autovedtak/satsendring/SatsendringController.kt
        lines: 70-90
        fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/personident/PersonidentService.kt
        lines: 76-96
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/pdl/PdlIdentRestClient.kt
        lines: 32-52
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/fagsak/FagsakRepository.kt
        lines: 42-62
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/autovedtak/satsendring/domene/SatskjøringRepository.kt
        lines: 12-32
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/autovedtak/satsendring/SatsendringService.kt
        lines: 21-41
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
    dataMutations: []
    observations: []
observations:
- objectType: Satskjøring
  instanceRole: observedSatskjring
  identity:
    input: validated request and repository association
    binding: Satskjøring.id 或查询关联键
  reason: 本 Endpoint 对该对象只读取、校验、构造响应或关联异步后续，未确认同步本地状态转移
  evidence: *id001
sourceVerifiedPersistence:
  summary: Identoppslaget kalles med `lagre=false`, så en helt ukjent aktør bygges ikke varig her. For hver kvalifisert fagsak lagres `Satskjøring` og `satsendring`-task i en ny transaksjon; senere virkninger følger ordinær satsendringskjede.
  evidence: *id001
transactionFacts:
  boundary: MULTIPLE_LOCAL_TRANSACTIONS
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: false
  partialSuccessPossible: true
  detail: Hver kvalifisert sak får en `SatsendringTask`, som kan opprette automatisk revurdering og videre iverksett-/ferdigstillingstasks. Returnerer HTTP 200 med antall innsendte identer, ikke antall opprettede tasks. Det finnes ingen samlet transaksjon over identsettet; tidligere `REQUIRES_NEW`-opprettelser består ved senere feil. Taskutfall kommer etter responsen.
asyncContinuations:
- boundary: SYNCHRONOUS_OR_EXTERNAL_CONTINUATION
  facts: Hver kvalifisert sak får en `SatsendringTask`, som kan opprette automatisk revurdering og videre iverksett-/ferdigstillingstasks.
  endpointCommittedEffectsOnly: true
unresolvedPreStates: []
```

## PUT /api/satsendring/{fagsakId}/kjor-satsendring-synkront

- **Operation ID:** `utførSatsendringSynkrontPåFagsak`
- **Handler:** `SatsendringController.utførSatsendringSynkrontPåFagsak`
- **Type:** `SYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Gjennomfører satsendringsautovedtak synkront for én fagsak frem til et vedtak er klargjort og en separat iverksett- eller ferdigstill-task er lagret.

### 2. Input og validering

`fagsakId: Long`. Krever minst `SAKSBEHANDLER` og `TilgangService.validerTilgangTilHandlingOgFagsak` med handlingsteksten «Valider vi kan kjøre satsendring» og audit-event `UPDATE`. Før kjøring kreves at fagsaken ikke allerede er oppdatert med siste satser. Videre kreves siste vedtatte behandling og løpende fagsak.

### 3. Felles kallkjede

Tilgangskontroll → transaksjonell `StartSatsendring.gjennomførSatsendringManuelt` → satskontroll → `AutovedtakSatsendringService.kjørBehandling(SatsendringTaskDto(fagsakId, 2023-07))` → finn/opprett `Satskjøring` → siste vedtatte og åpen behandling → eventuell `SnikeIKøenService` → `AutovedtakService.opprettAutomatiskBehandlingOgKjørTilBehandlingsresultat` → `StegService` ny behandling/vilkår/beregning → automatisk totrinnskontroll, beslutningslogg og stønadsbrev → lagre `IverksettMotOppdragTask` eller `FerdigstillBehandlingTask`.

### 4. Reelle grener

Allerede siste sats avvises før kjøring. Inne i autovedtaket kan en samtidig/datamessig allerede-utført sats gi egen funksjonell feil. Åpen behandling: låst status eller behandling som ikke kan settes på vent gir felles brukerfeil; en gammel nok `UTREDES`/`SATT_PÅ_VENT` kan snikes forbi bare når feature-toggle er på, ellers returneres `BEHANDLING_KAN_SNIKES_FORBI` og dens spesifikke melding. Over 100 prosent utbetaling logges, men stopper ikke kjøringen. Neste steg må være `IVERKSETT_MOT_OPPDRAG` eller `FERDIGSTILLE_BEHANDLING`, ellers feil.

### 5. Lesing

Leser tilgangsgrunnlag, satskjøring, siste vedtatte/åpen behandling, behandlingslogg og andeler for satskontroll/utbetalingssikkerhet. Autovedtakskjeden leser fagsak, personer, tidligere behandling, vilkår, beregning, arbeidsfordeling og vedtaksgrunnlag.

### 6. Lokal persistensvirkning

Kan opprette eller oppdatere `Satskjøring`; eventuelt deaktivere og maskinelt vente en åpen behandling med logg; opprette automatisk revurdering med årsak `SATSENDRING`; persistere steg, kopierte/nyberegnede grunnlag, vedtak, automatisk totrinnskontroll, beslutningslogg og stønadsbrev; markere satskjøringen ferdig og lagre én videre task. Ved åpen behandling som ikke kan passeres lagres `feiltype`, men fordi den manuelle wrapperen deretter kaster `FunksjonellFeil` i samme transaksjon, rulles denne lokale endringen tilbake.

### 7. Kall til andre tjenester

Tilgangskontrollen kan kalle familie-integrasjoner ved cache-miss. Behandlingsstegene kan kalle PDL, Infotrygd og familie-integrasjoner/arbeidsfordeling. Oppdrag kalles ikke før den eventuelle senere `IverksettMotOppdragTask` kjører.

### 8. Asynkrone ettervirkninger

Selve autovedtaksbyggingen skjer før HTTP-responsen. Den lagrede `IverksettMotOppdragTask` sender senere vedtak til økonomi og oppretter status-/Bisys-tasks ved completion; alternativt avslutter `FerdigstillBehandlingTask` behandlingen senere.

### 9. Retur, feil og transaksjonssynlighet

Ved suksess returneres HTTP 200 med `Ressurs<Unit>`. Tilgangs-, manglende-data-, fagsakstatus-, steg-, integrasjons- og de eksplisitte funksjonelle satsendringsfeilene propageres. `gjennomførSatsendringManuelt` omfatter den lokale satsendringskjeden i én transaksjon, slik at behandling/vedtak/satskjøring/videre task rulles tilbake samlet ved feil. Eksterne lesninger eller eventuelle sideeffekter i stegkjeden kan ikke inngå i database-rollback. Den videre tasken kjører i en senere transaksjon.

### 10. Usikkerheter

Ingen uavklart kontrollflyt. Hvilke datadrevne behandlingssteg og eksterne oppslag som faktisk aktiveres bestemmes av fagsakens grunnlag og feature-toggle ved runtime.

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: Satskjøring
  instances:
  - instanceRole: targetSatskjring
    identity:
      input: path.fagsakId through repository association
      binding: Satskjøring.id or association key
    stateTransitions: []
    dataMutations:
    - field: Satskjøring persisted fields
      change: Kan opprette eller oppdatere `Satskjøring`; eventuelt deaktivere og maskinelt vente en åpen behandling med logg; opprette automatisk revurdering med årsak `SATSENDRING`; persistere steg, kopierte/nyberegnede grunnlag, vedtak, automatisk totrinnskontroll, beslutningslogg og stønadsbrev; markere satskjøringen ferdig og lagre én videre task. Ved åpen behandling som ikke kan passeres lagres `feiltype`, men fordi den manuelle wrapperen deretter kaster `FunksjonellFeil` i samme transaksjon, rulles denne lokale endringen tilbake.
      reasonNotState: 源码未证明这些字段构成独立有限业务状态维度
    observations: []
observations: null
sourceVerifiedPersistence:
  summary: Kan opprette eller oppdatere `Satskjøring`; eventuelt deaktivere og maskinelt vente en åpen behandling med logg; opprette automatisk revurdering med årsak `SATSENDRING`; persistere steg, kopierte/nyberegnede grunnlag, vedtak, automatisk totrinnskontroll, beslutningslogg og stønadsbrev; markere satskjøringen ferdig og lagre én videre task. Ved åpen behandling som ikke kan passeres lagres `feiltype`, men fordi den manuelle wrapperen deretter kaster `FunksjonellFeil` i samme transaksjon, rulles denne lokale endringen tilbake.
  evidence:
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/autovedtak/satsendring/SatsendringController.kt
    lines: 52-72
    fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
  - path: src/main/kotlin/no/nav/familie/ba/sak/sikkerhet/TilgangService.kt
    lines: 121-141
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/autovedtak/satsendring/StartSatsendring.kt
    lines: 141-161
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/autovedtak/satsendring/AutovedtakSatsendringService.kt
    lines: 60-80
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/autovedtak/AutovedtakService.kt
    lines: 30-50
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
transactionFacts:
  boundary: LOCAL_TRANSACTION
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: true
  partialSuccessPossible: false
  detail: Selve autovedtaksbyggingen skjer før HTTP-responsen. Den lagrede `IverksettMotOppdragTask` sender senere vedtak til økonomi og oppretter status-/Bisys-tasks ved completion; alternativt avslutter `FerdigstillBehandlingTask` behandlingen senere. Ved suksess returneres HTTP 200 med `Ressurs<Unit>`. Tilgangs-, manglende-data-, fagsakstatus-, steg-, integrasjons- og de eksplisitte funksjonelle satsendringsfeilene propageres. `gjennomførSatsendringManuelt` omfatter den lokale satsendringskjeden i én transaksjon, slik at behandling/vedtak/satskjøring/videre task rulles tilbake samlet ved feil. Eksterne lesninger eller eventuelle sideeffekter i stegkjeden kan ikke inngå i database-rollback. Den videre tasken kjører i en senere transaksjon.
asyncContinuations:
- boundary: SYNCHRONOUS_OR_EXTERNAL_CONTINUATION
  facts: Selve autovedtaksbyggingen skjer før HTTP-responsen. Den lagrede `IverksettMotOppdragTask` sender senere vedtak til økonomi og oppretter status-/Bisys-tasks ved completion; alternativt avslutter `FerdigstillBehandlingTask` behandlingen senere.
  endpointCommittedEffectsOnly: true
unresolvedPreStates: []
```
