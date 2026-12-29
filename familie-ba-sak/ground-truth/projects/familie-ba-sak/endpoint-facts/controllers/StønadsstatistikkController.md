# StønadsstatistikkController

## POST /api/stonadsstatistikk/ettersend-manuell-migrering/{dryRun}

- **Operation ID:** `op.http.stonadsstatistikk-controller.ettersend-manuell-migrereringer`
- **Handler:** `StønadsstatistikkController.ettersendManuellMigrereringer`
- **Type:** `ASYNC_TRIGGER`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Finner manuelt migrerte behandlinger som er iverksatt og ikke registrert sendt til statistikk, og oppretter ved `dryRun=false` publiseringstasker for dem.

### 2. Input og validering

Path-boolean `dryRun` (Kotlin-defaulten `true` brukes normalt ikke fordi path-segmentet er påkrevd). Azure-token kreves, uten eksplisitt rolle eller objekttilgang. Kandidater begrenses til årsak `ENDRE_MIGRERINGSDATO` eller `HELMANUELL_MIGRERING`.

### 3. Felles kallkjede

Repository finner kandidat-ID-er → per ID: `StatistikkClient.harSendtVedtaksmeldingForBehandling` → finn tilkjent ytelse og krev ikke-null utbetalingsoppdrag → bygg `VedtakDVHV2` → ved ikke-dry-run: `PubliserVedtakV2Task.opprettTask` → `TaskRepositoryWrapper.save`. Senere task → bygg kontrakten på nytt → `KafkaProducer.sendMessageForTopicVedtakV2` → lagre Kafka-offset i taskmetadata.

### 4. Reelle grener

Allerede sendt eller ikke iverksatt kandidat hoppes over. Kvalifisert kandidat logges og mappes også i dry-run, men task opprettes bare når `dryRun=false`. Manglende tilkjent ytelse eller utbetalingsoppdrag betyr ikke iverksatt. Én feil avbryter videre sekvensiell behandling.

### 5. Lesing

Leser behandling-ID-er etter årsak, ekstern sendestatus, tilkjent ytelse/utbetalingsoppdrag og for kvalifiserte kandidater hele vedtakskontraktgrunnlaget: behandling, vedtak, personer, andeler/endringer og kompetanse.

### 6. Lokal persistensvirkning

Ved `dryRun=false` opprettes én taskrad per kvalifisert behandling. Ved `true` ingen writes. Ingen dedupliseringskontroll mot eksisterende task er synlig i endpointet.

### 7. Kall til andre tjenester

Synkront GET-kall til familie-statistikk for hver kandidat. PDL kan brukes under kontraktbygging. Kafka kalles først når tasken senere utføres.

### 8. Asynkrone ettervirkninger

Lagrede `publiserVedtakV2Task` kjøres asynkront, bygger kontrakten på nytt, publiserer til VedtakV2-topic og setter offset i taskmetadata. Taskplattformens retryregler gjelder ved feil.

### 9. Retur, feil og transaksjonssynlighet

Tom HTTP-respons ved suksess. Ingen ytre transaksjon over listen; tidligere tasklagringer består hvis et senere element feiler. Ekstern statistikk-, mapping- eller databasefeil propageres.

### 10. Usikkerheter

Familie-statistikks sendestatus og Kafka-levering ligger utenfor repositoriet; lokal kvalifisering og taskopprettelse er avklart.

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: PubliserVedtakV2Task
  instances:
  - instanceRole: createdTask
    identity:
      input: generated task id; payload/properties carry correlation
      binding: PubliserVedtakV2Task.id and payload/properties
    stateTransitions:
    - stateDimension: executionLifecycle
      sourceMapping:
        fields:
        - PubliserVedtakV2Task.id
        - PubliserVedtakV2Task.type
        - PubliserVedtakV2Task.triggerTid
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
      - path: src/main/kotlin/no/nav/familie/ba/sak/statistikk/stønadsstatistikk/StønadsstatistikkController.kt
        lines: 63-83
        fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
      - path: src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/statistikk/StatistikkClient.kt
        lines: 22-42
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/task/PubliserVedtakV2Task.kt
        lines: 33-53
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/config/TaskRepositoryWrapper.kt
        lines: 17-37
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/statistikk/producer/KafkaProducer.kt
        lines: 28-48
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
    dataMutations: []
    observations: []
observations: null
sourceVerifiedPersistence:
  summary: Ved `dryRun=false` opprettes én taskrad per kvalifisert behandling. Ved `true` ingen writes. Ingen dedupliseringskontroll mot eksisterende task er synlig i endpointet.
  evidence: *id001
transactionFacts:
  boundary: MULTIPLE_LOCAL_TRANSACTIONS
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: false
  partialSuccessPossible: true
  detail: Lagrede `publiserVedtakV2Task` kjøres asynkront, bygger kontrakten på nytt, publiserer til VedtakV2-topic og setter offset i taskmetadata. Taskplattformens retryregler gjelder ved feil. Tom HTTP-respons ved suksess. Ingen ytre transaksjon over listen; tidligere tasklagringer består hvis et senere element feiler. Ekstern statistikk-, mapping- eller databasefeil propageres.
asyncContinuations:
- boundary: SYNCHRONOUS_OR_EXTERNAL_CONTINUATION
  facts: Lagrede `publiserVedtakV2Task` kjøres asynkront, bygger kontrakten på nytt, publiserer til VedtakV2-topic og setter offset i taskmetadata. Taskplattformens retryregler gjelder ved feil.
  endpointCommittedEffectsOnly: true
unresolvedPreStates: []
```

## POST /api/stonadsstatistikk/vedtakV2

- **Operation ID:** `op.http.stonadsstatistikk-controller.hent-vedtak-dvh-v2`
- **Handler:** `StønadsstatistikkController.hentVedtakDvhV2`
- **Type:** `SYNC_READ`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Bygger og returnerer `VedtakDVHV2` for hver innsendt behandling, uten å publisere eller lagre dem.

### 2. Input og validering

Påkrevd JSON-liste med behandling-ID-er. Azure-token kreves; ingen eksplisitt rolle/tilgang, Bean Validation, maksimal listestørrelse eller deduplisering. Hver behandling må ha aktivt persongrunnlag og en vedtaksdato fra aktivt eller entydig lagret vedtak.

### 3. Felles kallkjede

Sekvensiell `map` per ID → aktivt vedtak eller behandling → aktivt persongrunnlag → vedtaksdato → søker/persondata → tilkjente andeler/endringer til utbetalingsperioder → kompetanser → kontrakt med ny funksjonell UUID → liste.

### 4. Reelle grener

Aktivt vedtak foretrekkes; uten dette kreves nøyaktig ett lagret vedtak med dato. Tomme andeler gir tomme utbetalingsperioder og `ensligForsørger=false`. Kompetanser uten resultat filtreres bort. Utenlandske adresser kan kreve PDL-data. Duplikate ID-er gir duplikate, separat genererte kontrakter.

### 5. Lesing

Leser behandling/fagsak/vedtak, aktivt persongrunnlag, tilkjente andeler og endrede utbetalinger samt kompetanser.

### 6. Lokal persistensvirkning

Ingen.

### 7. Kall til andre tjenester

PDL/personopplysningstjenesten kan brukes under personmapping. Ingen statistikkclient eller Kafka-kall.

### 8. Asynkrone ettervirkninger

Ingen.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med rå liste. En feil for én ID logger warning og avbryter hele responsen; ingen delresultatliste returneres. Kallene ligger ikke i én eksplisitt transaksjon/snapshot.

### 10. Usikkerheter

Personopplysninger fra PDL og runtime-tidssone kan variere; lokal mapping er avklart.

## POST /api/stonadsstatistikk/send-til-dvh

- **Operation ID:** `op.http.stonadsstatistikk-controller.send-til-stonadsstatistikk`
- **Handler:** `StønadsstatistikkController.sendTilStønadsstatistikk`
- **Type:** `ASYNC_TRIGGER`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Oppretter publiseringstask for hver innsendt behandling som familie-statistikk sier ikke allerede har sendt vedtaksmelding.

### 2. Input og validering

Påkrevd JSON-liste med behandling-ID-er. Azure-token kreves, uten eksplisitt rolle/tilgang eller listevalidering. For en usendt behandling må `VedtakDVHV2` kunne bygges.

### 3. Felles kallkjede

Per ID → `StatistikkClient.harSendtVedtaksmeldingForBehandling` → hvis false: bygg `VedtakDVHV2` for å hente søkerident → opprett `publiserVedtakV2Task` med behandling som payload og ident/ID som properties → lagre task. Tasken bygger senere kontrakten på nytt og publiserer via KafkaProducer.

### 4. Reelle grener

`true` fra statistikk hopper over ID-en; `false` oppretter task. Duplikate ID-er og samtidige kall kan opprette flere tasker fordi endpointet ikke sjekker eksisterende task. Én feil avbryter resten av listen, men tidligere lagrede tasker beholdes.

### 5. Lesing

Leser ekstern sendestatus per ID og, for usendte, behandling/vedtak/personer/ytelser/kompetanse for kontrakten.

### 6. Lokal persistensvirkning

Oppretter taskrader for usendte behandlinger. Ingen behandlingsdata endres.

### 7. Kall til andre tjenester

Synkront GET-kall til familie-statistikk; PDL kan kalles ved mapping. Kafka brukes ikke i requesten, men av tasken.

### 8. Asynkrone ettervirkninger

Tasken publiserer en nyberegnet `VedtakDVHV2` til Kafka og lagrer producer-offset i taskmetadata; feil håndteres av taskplattformens retry.

### 9. Retur, feil og transaksjonssynlighet

Tom HTTP-respons ved suksess. Ingen samlet transaksjon over listen eller ekstern sjekk/tasklagring; race mellom sjekk og taskopprettelse er mulig. Tidligere tasker består ved senere feil.

### 10. Usikkerheter

Ekstern sendestatus kan endres mellom sjekk og taskutførelse; ingen kildekodebekreftet idempotensnøkkel finnes her.

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: PubliserVedtakV2Task
  instances:
  - instanceRole: createdTask
    identity:
      input: generated task id; payload/properties carry correlation
      binding: PubliserVedtakV2Task.id and payload/properties
    stateTransitions:
    - stateDimension: executionLifecycle
      sourceMapping:
        fields:
        - PubliserVedtakV2Task.id
        - PubliserVedtakV2Task.type
        - PubliserVedtakV2Task.triggerTid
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
      - path: src/main/kotlin/no/nav/familie/ba/sak/statistikk/stønadsstatistikk/StønadsstatistikkController.kt
        lines: 43-63
        fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
      - path: src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/statistikk/StatistikkClient.kt
        lines: 22-42
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
    dataMutations: []
    observations: []
observations: null
sourceVerifiedPersistence:
  summary: Oppretter taskrader for usendte behandlinger. Ingen behandlingsdata endres.
  evidence: *id001
transactionFacts:
  boundary: MULTIPLE_LOCAL_TRANSACTIONS
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: false
  partialSuccessPossible: true
  detail: Tasken publiserer en nyberegnet `VedtakDVHV2` til Kafka og lagrer producer-offset i taskmetadata; feil håndteres av taskplattformens retry. Tom HTTP-respons ved suksess. Ingen samlet transaksjon over listen eller ekstern sjekk/tasklagring; race mellom sjekk og taskopprettelse er mulig. Tidligere tasker består ved senere feil.
asyncContinuations:
- boundary: AFTER_HTTP_COMMIT
  facts: Tasken publiserer en nyberegnet `VedtakDVHV2` til Kafka og lagrer producer-offset i taskmetadata; feil håndteres av taskplattformens retry.
  endpointCommittedEffectsOnly: true
unresolvedPreStates: []
```

## POST /api/stonadsstatistikk/send-til-dvh-manuell

- **Operation ID:** `op.http.stonadsstatistikk-controller.send-til-stonadsstatistikk-manuell`
- **Handler:** `StønadsstatistikkController.sendTilStønadsstatistikkManuell`
- **Type:** `ASYNC_TRIGGER`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Tvinger opprettelse av publiseringstask for alle innsendte behandlinger uten å kontrollere om de allerede er sendt.

### 2. Input og validering

Påkrevd JSON-liste med behandling-ID-er. Azure-token kreves; ingen eksplisitt rolle/tilgang, Bean Validation, deduplisering eller sendestatuskontroll. Hver kontrakt må kunne bygges.

### 3. Felles kallkjede

Per ID → `StønadsstatistikkService.hentVedtakV2` → hent søkerident → `PubliserVedtakV2Task.opprettTask` → `TaskRepositoryWrapper.save`. Senere task → bygg kontrakten igjen → KafkaProducer → offset i metadata.

### 4. Reelle grener

Alle listeelementer forsøkes publisert; duplikater gir flere tasker. Tom liste gjør ingenting. Første mapping-/lagringsfeil avbryter resterende elementer.

### 5. Lesing

Leser vedtakskontraktgrunnlag for hver behandling: behandling, vedtak, person, andeler/endringer og kompetanse.

### 6. Lokal persistensvirkning

Oppretter én taskrad per behandlet listeelement frem til eventuell feil. Ingen domenedata endres.

### 7. Kall til andre tjenester

PDL kan brukes under kontraktbygging. Ingen familie-statistikk-sjekk. Kafka kalles senere av tasken.

### 8. Asynkrone ettervirkninger

Hver task publiserer VedtakV2 til Kafka, lagrer offset og kan retries av taskrammeverket.

### 9. Retur, feil og transaksjonssynlighet

Tom HTTP-respons ved suksess. Hver tasklagring har repository-/wrappergrensen sin; ingen samlet transaksjon over listen, og tidligere tasks består ved senere feil.

### 10. Usikkerheter

Kafkaens og taskplattformens konkrete idempotens/retrykonfigurasjon er runtimekonfigurasjon; endpointet selv dedupliserer ikke.

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: PubliserVedtakV2Task
  instances:
  - instanceRole: createdTask
    identity:
      input: generated task id; payload/properties carry correlation
      binding: PubliserVedtakV2Task.id and payload/properties
    stateTransitions:
    - stateDimension: executionLifecycle
      sourceMapping:
        fields:
        - PubliserVedtakV2Task.id
        - PubliserVedtakV2Task.type
        - PubliserVedtakV2Task.triggerTid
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
      - path: src/main/kotlin/no/nav/familie/ba/sak/statistikk/stønadsstatistikk/StønadsstatistikkController.kt
        lines: 54-74
        fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
      - path: src/main/kotlin/no/nav/familie/ba/sak/statistikk/stønadsstatistikk/StønadsstatistikkService.kt
        lines: 55-75
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/task/PubliserVedtakV2Task.kt
        lines: 33-53
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/config/TaskRepositoryWrapper.kt
        lines: 17-37
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
    dataMutations: []
    observations: []
observations: null
sourceVerifiedPersistence:
  summary: Oppretter én taskrad per behandlet listeelement frem til eventuell feil. Ingen domenedata endres.
  evidence: *id001
transactionFacts:
  boundary: MULTIPLE_LOCAL_TRANSACTIONS
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: false
  partialSuccessPossible: true
  detail: Hver task publiserer VedtakV2 til Kafka, lagrer offset og kan retries av taskrammeverket. Tom HTTP-respons ved suksess. Hver tasklagring har repository-/wrappergrensen sin; ingen samlet transaksjon over listen, og tidligere tasks består ved senere feil.
asyncContinuations:
- boundary: AFTER_HTTP_COMMIT
  facts: Hver task publiserer VedtakV2 til Kafka, lagrer offset og kan retries av taskrammeverket.
  endpointCommittedEffectsOnly: true
unresolvedPreStates: []
```
