# KonsistensavstemmingController

## POST /api/konsistensavstemming/run

- **Operation ID:** `kjørKonsistensavstemming`
- **Handler:** `KonsistensavstemmingController.kjørKonsistensavstemming`
- **Type:** `ASYNC_WRITE_CROSS_SERVICE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Planlegger en manuell konsistensavstemming av BA sine løpende utbetalingsperioder mot familie-oppdrag. HTTP-kallet oppretter batch og starttask; selve avstemmingen utføres senere asynkront.

### 2. Input og validering

- Body er `StartKonsistensavstemming(triggerTid: LocalDateTime)` uten `@Valid` eller eksplisitt tidsvalidering.
- Både fortidige og fremtidige tidspunkt kan lagres som taskens `triggerTid`.
- Azure AD-token kreves; ingen eksplisitt behandlerrolle kontrolleres.

### 3. Felles kallkjede

`KonsistensavstemmingController.kjørKonsistensavstemming` → privat `opprettKonsistensavstemMotOppdragStartTask(sendTilØkonomi=true)` → generer UUID → `BatchRepository.saveAndFlush` → `TaskService.save` av `KonsistensavstemMotOppdragStartTask`.

Senere: starttask → `AvstemmingService` → startmelding til økonomi → lokale behandlinger/ytelsesandeler chunkes → finn-perioder-tasker → datatasker → datameldinger → avslutttask → avsluttmelding og batchstatus `FERDIG`.

### 4. Reelle grener

- HTTP-fasen oppretter alltid ny transaksjons-ID og ny `MANUELL` batch.
- Starttask bruker `LocalDateTime.now()` ved faktisk kjøring som avstemmingstidspunkt; requestens tidspunkt styrer taskens kjøring, men payloadens opprinnelige dato erstattes i beregningen.
- Er batch allerede `FERDIG`, stopper starttasken.
- Startmelding sendes bare dersom ingen `DataChunk` finnes for transaksjons-ID-en.
- Siste iverksatte behandlinger på løpende fagsaker dedupliseres, sorteres og deles i chunker på 500. Allerede opprettet chunk hoppes over.
- Finn-perioder-task hopper over allerede sendt chunk; ellers leses perioder og en datatask opprettes.
- Datatask hopper over `erSendt=true`; ellers sender den til økonomi og markerer chunken sendt.
- Avslutttask rekjøres 15 minutter senere dersom en chunk ikke er sendt, stopper ved ferdig batch, ellers sender avsluttmelding og setter batch `FERDIG`.

### 5. Lesing

- HTTP-fasen leser ingen domenegrunnlag utover sekvens-/repositorymekanismen ved lagring.
- Async leses `BatchRepository`, `DataChunkRepository`, siste iverksatte behandlinger fra løpende fagsaker, løpende `TilkjentYtelse`-andeler/utbetalingsperioder, aktive fødselsnumre og institusjoners TSS-ekstern-ID.

### 6. Lokal persistensvirkning

- I HTTP-transaksjonen lagres én `Batch(kjøreDato=i dag, status=MANUELL)` og én starttask med transaksjons-ID, batch-ID, requestens triggerdato og `sendTilØkonomi=true`.
- Async lagres én `DataChunk` og finn-perioder-task per chunk, deretter datatasker og én avslutttask.
- Datatask setter `DataChunk.erSendt=true`; avslutttask setter batchstatus `FERDIG`.

### 7. Kall til andre tjenester

Ingen eksterntjeneste kalles synkront av HTTP-handleren. Async sender POST til `${FAMILIE_OPPDRAG_API_URL}/v2/konsistensavstemming` med samme transaksjons-ID:

- start: `sendStartmelding=true`, tom periodeliste;
- data: begge meldingsflagg `false`, beregnede perioder;
- avslutt: `sendAvsluttmelding=true`, tom periodeliste.

### 8. Asynkrone ettervirkninger

Hele domenearbeidet skjer i taskkjeden `konsistensavstemMotOppdragStart` → `konsistensavstemMotOppdragFinnPerioderForRelevanteBehandlinger` → `konsistensavstemMotOppdragData`, samt `konsistensavstemMotOppdragAvslutt`.

Starttask har maksimalt ett feilforsøk og går til manuell oppfølging. Finn-/data-tasker har maksimalt tre feil. Avslutttask har inntil ti feilforsøk og bruker eksplisitt 15-minutters rekjøring når data ikke er klare.

### 9. Retur, feil og transaksjonssynlighet

- Returnerer HTTP 200 med tekst som inneholder generert `transaksjonsId` og starttaskens `callId`.
- Serialiserings- og repository/task-lagringsfeil propageres; da rulles HTTP-transaksjonens batch og starttask normalt tilbake samlet.
- Responsen betyr bare at jobben er planlagt. Etter commit er batch/task synlige; senere taskfeil endrer ikke det opprinnelige HTTP-svaret.
- Async `REQUIRES_NEW`-opprettelse av chunk/tasker committer separat. Eksterne økonomimeldinger og lokale flagg/status er ikke atomiske på tvers av tjenestene.

### 10. Usikkerheter

Ingen uavklart kildekodegren. Nøyaktig leverings-/idempotenssemantikk etter en ekstern økonomisuksess fulgt av lokal lagringsfeil bestemmes av task- og familie-oppdrag-integrasjonen.

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: KonsistensavstemMotOppdragStartTask
  instances:
  - instanceRole: createdTask
    identity:
      input: generated task id; payload/properties carry correlation
      binding: KonsistensavstemMotOppdragStartTask.id and payload/properties
    stateTransitions:
    - stateDimension: executionLifecycle
      sourceMapping:
        fields:
        - KonsistensavstemMotOppdragStartTask.id
        - KonsistensavstemMotOppdragStartTask.type
        - KonsistensavstemMotOppdragStartTask.triggerTid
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
      - path: src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/økonomi/KonsistensavstemmingController.kt
        lines: 41-61
        fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
    dataMutations: []
    observations: []
observations:
- objectType: TilkjentYtelse
  instanceRole: observedTilkjentYtelse
  identity:
    input: validated request and repository association
    binding: TilkjentYtelse.id 或查询关联键
  reason: 本 Endpoint 对该对象只读取、校验、构造响应或关联异步后续，未确认同步本地状态转移
  evidence: *id001
- objectType: Batch
  instanceRole: observedBatch
  identity:
    input: validated request and repository association
    binding: Batch.id 或查询关联键
  reason: 本 Endpoint 对该对象只读取、校验、构造响应或关联异步后续，未确认同步本地状态转移
  evidence: *id001
- objectType: DataChunk
  instanceRole: observedDataChunk
  identity:
    input: validated request and repository association
    binding: DataChunk.id 或查询关联键
  reason: 本 Endpoint 对该对象只读取、校验、构造响应或关联异步后续，未确认同步本地状态转移
  evidence: *id001
sourceVerifiedPersistence:
  summary: '- I HTTP-transaksjonen lagres én `Batch(kjøreDato=i dag, status=MANUELL)` og én starttask med transaksjons-ID, batch-ID, requestens triggerdato og `sendTilØkonomi=true`. - Async lagres én `DataChunk` og finn-perioder-task per chunk, deretter datatasker og én avslutttask. - Datatask setter `DataChunk.erSendt=true`; avslutttask setter batchstatus `FERDIG`.'
  evidence: *id001
transactionFacts:
  boundary: LOCAL_TRANSACTION
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: true
  partialSuccessPossible: true
  detail: Hele domenearbeidet skjer i taskkjeden `konsistensavstemMotOppdragStart` → `konsistensavstemMotOppdragFinnPerioderForRelevanteBehandlinger` → `konsistensavstemMotOppdragData`, samt `konsistensavstemMotOppdragAvslutt`. Starttask har maksimalt ett feilforsøk og går til manuell oppfølging. Finn-/data-tasker har maksimalt tre feil. Avslutttask har inntil ti feilforsøk og bruker eksplisitt 15-minutters rekjøring når data ikke er klare. - Returnerer HTTP 200 med tekst som inneholder generert `transaksjonsId` og starttaskens `callId`. - Serialiserings- og repository/task-lagringsfeil propageres; da rulles HTTP-transaksjonens batch og starttask normalt tilbake samlet. - Responsen betyr bare at jobben er planlagt. Etter commit er batch/task synlige; senere taskfeil endrer ikke det opprinnelige HTTP-svaret. - Async `REQUIRES_NEW`-opprettelse av chunk/tasker committer separat. Eksterne økonomimeldinger og lokale flagg/status er ikke atomiske på tvers av tjenestene.
asyncContinuations:
- boundary: SYNCHRONOUS_OR_EXTERNAL_CONTINUATION
  facts: Hele domenearbeidet skjer i taskkjeden `konsistensavstemMotOppdragStart` → `konsistensavstemMotOppdragFinnPerioderForRelevanteBehandlinger` → `konsistensavstemMotOppdragData`, samt `konsistensavstemMotOppdragAvslutt`. Starttask har maksimalt ett feilforsøk og går til manuell oppfølging. Finn-/data-tasker har maksimalt tre feil. Avslutttask har inntil ti feilforsøk og bruker eksplisitt 15-minutters rekjøring når data ikke er klare.
  endpointCommittedEffectsOnly: true
unresolvedPreStates: []
```

## POST /api/konsistensavstemming/dryrun

- **Operation ID:** `kjørKonsistensavstemmingUtenSendingTilØkonomi`
- **Handler:** `KonsistensavstemmingController.kjørKonsistensavstemmingUtenSendingTilØkonomi`
- **Type:** `ASYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Planlegger samme konsistensavstemmingsberegning og lokale task-/batchflyt som ordinær kjøring, men uten å sende start-, data- eller avsluttmeldinger til familie-oppdrag.

### 2. Input og validering

- Ingen body eller parametere.
- Trigger-tid settes til `LocalDateTime.now()` av controlleren.
- Azure AD-token kreves; ingen eksplisitt behandlerrolle kontrolleres.

### 3. Felles kallkjede

`kjørKonsistensavstemmingUtenSendingTilØkonomi` → `opprettKonsistensavstemMotOppdragStartTask(sendTilØkonomi=false, now)` → ny UUID → lagre `Batch` → lagre starttask.

Taskkjeden og datagrunnlagsberegningen er den samme som for `/run`, men `sendTilØkonomi=false` følger alle DTO-ene.

### 4. Reelle grener

- Batch ferdig: start/avslutttask stopper etter idempotenssjekk.
- Ingen tidligere chunks: startfasen logger simulert start; relevante behandlinger chunkes og tasks opprettes.
- Datafasen beregner perioder, men logger simulert sending i stedet for å kalle økonomi; chunken markeres likevel `erSendt=true`.
- Avslutttask venter dersom noen chunks ikke er sendt; ellers logger den simulert avslutning og setter batch `FERDIG`.
- Null relevante behandlinger gir ingen finn-/datatasker, men avslutttask opprettes og kan ferdigstille batchen.

### 5. Lesing

Async leses samme lokale batch-, chunk-, behandling-, fagsak-, personident-, institusjons- og ytelsesgrunnlag som i ordinær kjøring.

### 6. Lokal persistensvirkning

- Synkront lagres `MANUELL` batch og starttask atomisk.
- Async lagres chunkrader, finn-perioder-/data-/avslutttasker; chunks markeres sendt selv uten ekstern sending, og batchen settes `FERDIG`.

### 7. Kall til andre tjenester

Ingen familie-oppdrag-kall utføres fordi `sendTilØkonomi=false`. De kartlagte async dataoppslagene er lokale repositories.

### 8. Asynkrone ettervirkninger

Samme fire tasktyper som `/run` opprettes og kjøres, med samme retry-/manuell-oppfølgingsregler. Forskjellen er at økonomikallene erstattes med logging.

### 9. Retur, feil og transaksjonssynlighet

- Returnerer HTTP 200 med «Testkjører …» samt transaksjons-ID og call-ID.
- Feil ved batch/task-opprettelse ruller normalt begge tilbake i controllertransaksjonen.
- Responsen bekrefter planlegging, ikke ferdig beregning. Etterfølgende tasktransaksjoner committer uavhengig og kan feile eller stå til manuell oppfølging.

### 10. Usikkerheter

Ingen uavklart kildekodegren. Taskmotorens konkrete køtid kan ikke utledes, men taskenes lagrede trigger- og retryregler er eksplisitte.

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: KonsistensavstemMotOppdragStartTask
  instances:
  - instanceRole: createdTask
    identity:
      input: generated task id; payload/properties carry correlation
      binding: KonsistensavstemMotOppdragStartTask.id and payload/properties
    stateTransitions:
    - stateDimension: executionLifecycle
      sourceMapping:
        fields:
        - KonsistensavstemMotOppdragStartTask.id
        - KonsistensavstemMotOppdragStartTask.type
        - KonsistensavstemMotOppdragStartTask.triggerTid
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
      - path: src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/økonomi/KonsistensavstemmingController.kt
        lines: 33-53
        fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
    dataMutations: []
    observations: []
observations: null
sourceVerifiedPersistence:
  summary: '- Synkront lagres `MANUELL` batch og starttask atomisk. - Async lagres chunkrader, finn-perioder-/data-/avslutttasker; chunks markeres sendt selv uten ekstern sending, og batchen settes `FERDIG`.'
  evidence: *id001
transactionFacts:
  boundary: LOCAL_TRANSACTION
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: true
  partialSuccessPossible: false
  detail: Samme fire tasktyper som `/run` opprettes og kjøres, med samme retry-/manuell-oppfølgingsregler. Forskjellen er at økonomikallene erstattes med logging. - Returnerer HTTP 200 med «Testkjører …» samt transaksjons-ID og call-ID. - Feil ved batch/task-opprettelse ruller normalt begge tilbake i controllertransaksjonen. - Responsen bekrefter planlegging, ikke ferdig beregning. Etterfølgende tasktransaksjoner committer uavhengig og kan feile eller stå til manuell oppfølging.
asyncContinuations:
- boundary: SYNCHRONOUS_OR_EXTERNAL_CONTINUATION
  facts: Samme fire tasktyper som `/run` opprettes og kjøres, med samme retry-/manuell-oppfølgingsregler. Forskjellen er at økonomikallene erstattes med logging.
  endpointCommittedEffectsOnly: true
unresolvedPreStates: []
```
