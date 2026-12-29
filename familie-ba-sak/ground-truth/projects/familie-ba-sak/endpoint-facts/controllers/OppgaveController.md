# OppgaveController

## GET /api/oppgave/{oppgaveId}/ferdigstill

- **Operation ID:** `ferdigstillOppgave`
- **Handler:** `OppgaveController.ferdigstillOppgave`
- **Type:** `WRITE_CROSS_SERVICE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Henter en oppgave fra oppgavesystemet og ferdigstiller den eksternt.

### 2. Input og validering

- `oppgaveId` er en `Long` path-parameter; ikke-numerisk verdi avvises av Spring før handleren.
- Azure AD-token kreves.
- `TilgangService.verifiserHarTilgangTilHandling` krever minst `SAKSBEHANDLER` for handlingen «ferdigstill oppgave».
- Den hentede oppgaven må ha ikke-null `id`; ellers feiler `require` før ferdigstillingskallet.

### 3. Felles kallkjede

`OppgaveController.ferdigstillOppgave` → rollekontroll → `OppgaveService.hentOppgave` → `IntegrasjonClient.finnOppgaveMedId` → `OppgaveService.ferdigstillOppgave` → `IntegrasjonClient.ferdigstillOppgave`.

### 4. Reelle grener

- Oppgave finnes med ID: den eksterne ferdigstillingen utføres.
- Oppslag feiler eller returnerer oppgave uten ID: ingen ferdigstilling utføres.
- Ferdigstillingsfeil propageres; det finnes ingen lokal retry eller idempotensgren i denne kjeden.

### 5. Lesing

Leser oppgaven eksternt med ID. Ingen lokal repository-lesing.

### 6. Lokal persistensvirkning

Ingen lokal `DbOppgave` oppdateres; lokal ferdigstatus endres ikke av dette endepunktet.

### 7. Kall til andre tjenester

- GET `${FAMILIE_INTEGRASJONER_API_URL}/oppgave/{oppgaveId}`.
- PATCH `${FAMILIE_INTEGRASJONER_API_URL}/oppgave/{oppgaveId}/ferdigstill` med tom body.

### 8. Asynkrone ettervirkninger

Ingen Producer-, Task- eller Event-effekt ble funnet.

### 9. Retur, feil og transaksjonssynlighet

- Returnerer HTTP 200 med `Ressurs.success("Oppgaven lukket")` når begge eksterne kall lykkes.
- Rollefeil, oppslagsfeil, manglende oppgave-ID og ferdigstillingsfeil propageres.
- Ingen lokal transaksjon finnes. Ekstern ferdigstilling er synlig uavhengig av lokal database, som ikke endres.

### 10. Usikkerheter

Ingen uavklart lokal kildekodegren. Oppgavesystemets behandling av gjentatt ferdigstilling bestemmes eksternt.

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: Oppgave
  instances:
  - instanceRole: targetOppgave
    identity:
      input: path.oppgaveId
      binding: Oppgave.id
    stateTransitions:
    - stateDimension: completionStatus
      sourceMapping:
        fields:
        - Oppgave persisted fields
        interpretation: 由源码 guard、实体字段和 repository 写入共同确定
      trigger:
        branch: 第 4 节对应的成功持久化分支
        step: 1
      from:
        kind: EXACT
        state: OPEN
      to:
        kind: EXACT
        state: COMPLETED
      guards:
      - 第 2、4 节列出的权限、存在性、可编辑性和业务校验
      outcome: SUCCESS
      transaction:
        boundary: EXTERNAL_SYSTEM
        committedBeforeHttpSuccess: true
        rollbackOnLocalFailure: false
      asyncBoundary: SYNCHRONOUS_EXTERNAL
      evidence: &id001
      - path: src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/oppgave/OppgaveController.kt
        lines: 131-151
        fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
      - path: src/main/kotlin/no/nav/familie/ba/sak/sikkerhet/TilgangService.kt
        lines: 33-53
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/oppgave/OppgaveService.kt
        lines: 221-241
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/familieintegrasjoner/IntegrasjonClient.kt
        lines: 315-335
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/oppgave/OppgaveService.kt
        lines: 328-348
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/familieintegrasjoner/IntegrasjonClient.kt
        lines: 181-201
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
    dataMutations: []
    observations: []
observations:
- objectType: DbOppgave
  instanceRole: observedDbOppgave
  identity:
    input: path.oppgaveId
    binding: DbOppgave.id 或查询关联键
  reason: 本 Endpoint 对该对象只读取、校验、构造响应或关联异步后续，未确认同步本地状态转移
  evidence: *id001
sourceVerifiedPersistence:
  summary: Ingen lokal `DbOppgave` oppdateres; lokal ferdigstatus endres ikke av dette endepunktet.
  evidence: *id001
transactionFacts:
  boundary: READ_ONLY_OR_EXTERNAL_BOUNDARY
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: false
  partialSuccessPossible: true
  detail: Ingen Producer-, Task- eller Event-effekt ble funnet. - Returnerer HTTP 200 med `Ressurs.success("Oppgaven lukket")` når begge eksterne kall lykkes. - Rollefeil, oppslagsfeil, manglende oppgave-ID og ferdigstillingsfeil propageres. - Ingen lokal transaksjon finnes. Ekstern ferdigstilling er synlig uavhengig av lokal database, som ikke endres.
asyncContinuations: []
unresolvedPreStates: []
```

## POST /api/oppgave/{oppgaveId}/ferdigstillOgKnyttjournalpost

- **Operation ID:** `ferdigstillOppgaveOgKnyttJournalpostTilBehandling`
- **Handler:** `OppgaveController.ferdigstillOppgaveOgKnyttJournalpostTilBehandling`
- **Type:** `WRITE_CROSS_SERVICE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Knytter en journalpost til eksisterende behandlinger eller en ny normal fagsak/behandling, lagrer lokale journalpostkoblinger og ferdigstiller deretter oppgaven eksternt.

### 2. Input og validering

- `oppgaveId: Long` er path-parameter. Body er `@Valid RestFerdigstillOppgaveKnyttJournalpost`.
- DTO-en har ingen synlige Bean Validation-annotasjoner; ikke-nullbare Kotlin-felt håndheves ved deserialisering.
- Krever minst `SAKSBEHANDLER` for «ferdigstill oppgave og knytt journalpost».
- Oppgaven hentes først for å validere at den finnes, men innholdet brukes ikke videre.
- Behandlings-ID-er konverteres med `toLong()`; ugyldige verdier feiler.

### 3. Felles kallkjede

Rollekontroll → `OppgaveService.hentOppgave` → `InnkommendeJournalføringService.knyttJournalpostTilFagsakOgFerdigstillOppgave` → hent journalpost → eventuell `FagsakService.hentEllerOpprettFagsak` og `StegService.håndterNyBehandlingOgSendInfotrygdFeed` → `lagreJournalpostOgKnyttFagsakTilJournalpost` → `IntegrasjonClient.ferdigstillOppgave`.

### 4. Reelle grener

- `opprettOgKnyttTilNyBehandling=true`: journalpostens første brevkode brukes eventuelt som søknadsinfo; normal fagsak hentes/opprettes, behandling opprettes/restartes og ID-en legges til koblingslisten.
- `false`: bare innsendte behandlings-ID-er brukes.
- Én lokal journalpostkobling lagres per behandling. Tom liste gir generell sak og tom fagsak-ID.
- Ved flere behandlinger velger implementasjonen første fagsak fra et sett; den verifiserer ikke faktisk at alle tilhører samme fagsak.
- Ny behandling kan avvises ved aktiv behandling eller åpen/løpende Infotrygd-sak.
- Oppgaven ferdigstilles først etter lokale koblinger og eventuell behandlingsoppretting.

### 5. Lesing

- Leser oppgave eksternt to validate eksistens og journalpost eksternt.
- Leser lokale behandlinger, fagsaker og journalposttype.
- Ny-behandling-grenen leser aktør/ident, eksisterende fagsak, behandling/grunnlag og kan lese PDL, Infotrygd og arbeidsfordeling.

### 6. Lokal persistensvirkning

- Lagrer `DbJournalpost` for hver koblet behandling.
- Ny-behandling-grenen kan lagre aktør/personident, fagsak, skyggesak-køinnslag, behandling, søknadsinfo, vedtak, logger, behandlende enhet, personopplysningsgrunnlag, vilkårsvurdering og EØS-kopier.
- Metoden `knyttJournalpostTilFagsakOgFerdigstillOppgave` har ingen ytre `@Transactional`; de transaksjonelle underkallene og repository-kallene kan derfor committe før en senere ekstern feil.

### 7. Kall til andre tjenester

- Oppgave GET og senere PATCH `/oppgave/{oppgaveId}/ferdigstill` via familie-integrasjoner.
- Journalpost GET via familie-integrasjoner/dokarkiv.
- Ved ny behandling kan PDL, Infotrygd og arbeidsfordeling kalles. Skyggesak sendes senere av scheduler.

### 8. Asynkrone ettervirkninger

- Ny fagsak lagrer skyggesak-køinnslag og publiserer saksstatistikk.
- Ny behandling publiserer behandlingsstatistikk og kan lagre `OpprettOppgaveTask`.
- Førstegangsbehandling lagrer `SendStartBehandlingTilInfotrygdTask`.

### 9. Retur, feil og transaksjonssynlighet

- Returnerer HTTP 200 med fagsak-ID og meldingen «Oppgaven {id} er lukket»; uten fagsak er ID-en tom streng.
- Rolle-, deserialiserings-, konverterings-, oppslags-, domeneregels- og eksterne feil propageres.
- Det finnes ingen samlet transaksjon rundt hele kjeden. Lokale fagsak-/behandlings-/koblingsdata kan være committet selv om ekstern oppgaveferdigstilling feiler; eksterne kall kan tilsvarende være synlige uten atomisitet.

### 10. Usikkerheter

Ingen uavklart kildekodegren. Nedstrøms idempotens ved gjentatte oppgave- eller journalpostkall er ikke spesifisert lokalt.

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: Oppgave
  instances:
  - instanceRole: targetOppgave
    identity:
      input: path.oppgaveId
      binding: Oppgave.id
    stateTransitions:
    - stateDimension: completionStatus
      sourceMapping:
        fields:
        - Oppgave persisted fields
        interpretation: 由源码 guard、实体字段和 repository 写入共同确定
      trigger:
        branch: 第 4 节对应的成功持久化分支
        step: 1
      from:
        kind: EXACT
        state: OPEN
      to:
        kind: EXACT
        state: COMPLETED
      guards:
      - 第 2、4 节列出的权限、存在性、可编辑性和业务校验
      outcome: SUCCESS
      transaction:
        boundary: EXTERNAL_SYSTEM
        committedBeforeHttpSuccess: true
        rollbackOnLocalFailure: false
      asyncBoundary: SYNCHRONOUS_EXTERNAL
      evidence: &id001
      - path: src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/oppgave/OppgaveController.kt
        lines: 143-163
        fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
      - path: src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/oppgave/OppgaveService.kt
        lines: 221-241
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/journalføring/InnkommendeJournalføringService.kt
        lines: 208-228
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/fagsak/FagsakService.kt
        lines: 84-104
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/StegService.kt
        lines: 73-93
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/familieintegrasjoner/IntegrasjonClient.kt
        lines: 181-201
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
    dataMutations: []
    observations: []
observations:
- objectType: Fagsak
  instanceRole: observedFagsak
  identity:
    input: path.oppgaveId
    binding: Fagsak.id 或查询关联键
  reason: 本 Endpoint 对该对象只读取、校验、构造响应或关联异步后续，未确认同步本地状态转移
  evidence: *id001
- objectType: DbJournalpost
  instanceRole: observedDbJournalpost
  identity:
    input: path.oppgaveId
    binding: DbJournalpost.id 或查询关联键
  reason: 本 Endpoint 对该对象只读取、校验、构造响应或关联异步后续，未确认同步本地状态转移
  evidence: *id001
sourceVerifiedPersistence:
  summary: '- Lagrer `DbJournalpost` for hver koblet behandling. - Ny-behandling-grenen kan lagre aktør/personident, fagsak, skyggesak-køinnslag, behandling, søknadsinfo, vedtak, logger, behandlende enhet, personopplysningsgrunnlag, vilkårsvurdering og EØS-kopier. - Metoden `knyttJournalpostTilFagsakOgFerdigstillOppgave` har ingen ytre `@Transactional`; de transaksjonelle underkallene og repository-kallene kan derfor committe før en senere ekstern feil.'
  evidence: *id001
transactionFacts:
  boundary: READ_ONLY_OR_EXTERNAL_BOUNDARY
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: false
  partialSuccessPossible: true
  detail: '- Ny fagsak lagrer skyggesak-køinnslag og publiserer saksstatistikk. - Ny behandling publiserer behandlingsstatistikk og kan lagre `OpprettOppgaveTask`. - Førstegangsbehandling lagrer `SendStartBehandlingTilInfotrygdTask`. - Returnerer HTTP 200 med fagsak-ID og meldingen «Oppgaven {id} er lukket»; uten fagsak er ID-en tom streng. - Rolle-, deserialiserings-, konverterings-, oppslags-, domeneregels- og eksterne feil propageres. - Det finnes ingen samlet transaksjon rundt hele kjeden. Lokale fagsak-/behandlings-/koblingsdata kan være committet selv om ekstern oppgaveferdigstilling feiler; eksterne kall kan tilsvarende være synlige uten atomisitet.'
asyncContinuations:
- boundary: SYNCHRONOUS_OR_EXTERNAL_CONTINUATION
  facts: '- Ny fagsak lagrer skyggesak-køinnslag og publiserer saksstatistikk. - Ny behandling publiserer behandlingsstatistikk og kan lagre `OpprettOppgaveTask`. - Førstegangsbehandling lagrer `SendStartBehandlingTilInfotrygdTask`.'
  endpointCommittedEffectsOnly: true
unresolvedPreStates: []
```

## POST /api/oppgave/fjern-behandles-av-applikasjon

- **Operation ID:** `fjernBehandlesAvApplikasjonFor`
- **Handler:** `OppgaveController.fjernBehandlesAvApplikasjonFor`
- **Type:** `WRITE_CROSS_SERVICE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Fjerner feltet `behandlesAvApplikasjon` i oppgavesystemet for innsendte oppgave-ID-er som også finnes i lokal `Oppgave`-tabell.

### 2. Input og validering

- Body er `List<Long>` uten `@Valid`, størrelseskrav eller duplikatkontroll.
- Azure AD-token kreves, men det utføres ingen eksplisitt behandlerrollekontroll.

### 3. Felles kallkjede

`OppgaveController.fjernBehandlesAvApplikasjonFor` → `OppgaveService.fjernBehandlesAvApplikasjon` → per ID `OppgaveRepository.findByGsakId` → ved lokalt treff `IntegrasjonClient.fjernBehandlesAvApplikasjon` → først eksternt oppslag, eventuelt patch.

### 4. Reelle grener

- Ingen lokal `DbOppgave`: ID-en ignoreres uten eksternt kall og uten resultatoppføring.
- Lokalt treff og eksternt felt allerede `null`: ingen patch; ID-en regnes likevel som behandlet.
- Lokalt treff og felt satt: patch med oppgavens aktuelle versjon.
- Duplikate input-ID-er behandles gjentatte ganger eksternt, mens retursettet inneholder ID-en én gang.
- Klientmetoden retries inntil tre ganger ved exception; hvert forsøk gjør nytt GET før eventuell patch.

### 5. Lesing

- Leser `OppgaveRepository` per innsendt ID.
- Leser oppgaven eksternt per lokalt treff for å finne `behandlesAvApplikasjon` og versjon.

### 6. Lokal persistensvirkning

Ingen lokal oppdatering eller sletting; den lokale oppgaveraden endres ikke.

### 7. Kall til andre tjenester

- GET `${FAMILIE_INTEGRASJONER_API_URL}/oppgave/{oppgaveId}`.
- Ved behov PATCH `${FAMILIE_INTEGRASJONER_API_URL}/oppgave/{oppgaveId}/fjern-behandles-av-applikasjon?versjon={versjon}`.

### 8. Asynkrone ettervirkninger

Ingen task/event/producer. Operasjonene utføres sekvensielt i requesttråden.

### 9. Retur, feil og transaksjonssynlighet

- Returnerer HTTP 200 med tekst som lister det ordnede settet av lokalt kjente ID-er som ble behandlet.
- Tom liste eller bare ukjente ID-er gir tomt sett i teksten.
- Etter uttømte retries propageres feilen og senere ID-er behandles ikke. Tidligere eksterne patcher forblir synlige.
- Ingen samlet transaksjon eller rollback av eksterne endringer.

### 10. Usikkerheter

Ingen uavklart lokal kontrollflyt. Ekstern versjonskonflikt og idempotens håndteres av oppgavesystemet/wrapperen.

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: Oppgave
  instances:
  - instanceRole: targetOppgave
    identity:
      input: validated request business key
      binding: Oppgave.id or association key
    stateTransitions: []
    dataMutations:
    - field: Oppgave persisted fields
      change: Ingen lokal oppdatering eller sletting; den lokale oppgaveraden endres ikke.
      reasonNotState: 源码未证明这些字段构成独立有限业务状态维度
    observations: []
observations: null
sourceVerifiedPersistence:
  summary: Ingen lokal oppdatering eller sletting; den lokale oppgaveraden endres ikke.
  evidence:
  - path: src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/oppgave/OppgaveController.kt
    lines: 168-188
    fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
  - path: src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/oppgave/OppgaveService.kt
    lines: 333-353
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/oppgave/domene/OppgaveRepository.kt
    lines: 24-44
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/familieintegrasjoner/IntegrasjonClient.kt
    lines: 292-312
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
transactionFacts:
  boundary: MULTIPLE_LOCAL_TRANSACTIONS
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: false
  partialSuccessPossible: true
  detail: Ingen task/event/producer. Operasjonene utføres sekvensielt i requesttråden. - Returnerer HTTP 200 med tekst som lister det ordnede settet av lokalt kjente ID-er som ble behandlet. - Tom liste eller bare ukjente ID-er gir tomt sett i teksten. - Etter uttømte retries propageres feilen og senere ID-er behandles ikke. Tidligere eksterne patcher forblir synlige. - Ingen samlet transaksjon eller rollback av eksterne endringer.
asyncContinuations: []
unresolvedPreStates: []
```

## POST /api/oppgave/{oppgaveId}/fordel

- **Operation ID:** `fordelOppgave`
- **Handler:** `OppgaveController.fordelOppgave`
- **Type:** `WRITE_CROSS_SERVICE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Fordeler en hittil ufordelt oppgave til saksbehandleren angitt i query-parameteren.

### 2. Input og validering

- `oppgaveId: Long` i path og påkrevd `saksbehandler: String` i query.
- Ingen eksplisitt kontroll av tom saksbehandlerstreng.
- Krever minst `SAKSBEHANDLER` for «fordele oppgave».
- Controlleren sender `overstyrFordeling=false`, så eksisterende tildeling kan ikke overstyres.

### 3. Felles kallkjede

Rollekontroll → `OppgaveService.fordelOppgave` → `IntegrasjonClient.finnOppgaveMedId` → kontroll av `tilordnetRessurs` → `IntegrasjonClient.fordelOppgave`.

### 4. Reelle grener

- `tilordnetRessurs != null`: kaster `FunksjonellFeil` med eksisterende ressurs i frontendmeldingen; ingen fordeling.
- Ufordelt: POST-er fordelingen og returnerer oppgave-ID fra responsen.
- Den generelle serviceparameteren `overstyrFordeling` har en gren som hopper over oppslaget, men denne handleren bruker alltid `false`.

### 5. Lesing

Leser oppgaven eksternt for å kontrollere eksisterende fordeling. Ingen lokal lesing.

### 6. Lokal persistensvirkning

Ingen lokal databaseendring.

### 7. Kall til andre tjenester

- GET `/oppgave/{oppgaveId}`.
- POST `/oppgave/{oppgaveId}/fordel?saksbehandler={saksbehandler}` via familie-integrasjoner.

### 8. Asynkrone ettervirkninger

Ingen.

### 9. Retur, feil og transaksjonssynlighet

- HTTP 200 med `Ressurs.success(oppgaveIdFraRespons)` ved suksess.
- Rollefeil, «allerede fordelt»-feil og eksterne feil propageres.
- Ingen transaksjon; ekstern fordeling er den eneste skriveeffekten.

### 10. Usikkerheter

Ingen uavklart kildekodegren. Konkurrerende fordeling mellom GET og POST må håndteres av ekstern tjeneste.

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: Oppgave
  instances:
  - instanceRole: targetOppgave
    identity:
      input: path.oppgaveId
      binding: Oppgave.id
    stateTransitions:
    - stateDimension: assignmentStatus
      sourceMapping:
        fields:
        - Oppgave persisted fields
        interpretation: 由源码 guard、实体字段和 repository 写入共同确定
      trigger:
        branch: 第 4 节对应的成功持久化分支
        step: 1
      from:
        kind: EXACT
        state: UNASSIGNED
      to:
        kind: EXACT
        state: ASSIGNED
      guards:
      - 第 2、4 节列出的权限、存在性、可编辑性和业务校验
      outcome: SUCCESS
      transaction:
        boundary: EXTERNAL_SYSTEM
        committedBeforeHttpSuccess: true
        rollbackOnLocalFailure: false
      asyncBoundary: SYNCHRONOUS_EXTERNAL
      evidence: &id001
      - path: src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/oppgave/OppgaveController.kt
        lines: 63-83
        fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
      - path: src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/oppgave/OppgaveService.kt
        lines: 194-214
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/familieintegrasjoner/IntegrasjonClient.kt
        lines: 315-335
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/familieintegrasjoner/IntegrasjonClient.kt
        lines: 250-270
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
    dataMutations: []
    observations: []
observations: null
sourceVerifiedPersistence:
  summary: Ingen lokal databaseendring.
  evidence: *id001
transactionFacts:
  boundary: READ_ONLY_OR_EXTERNAL_BOUNDARY
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: false
  partialSuccessPossible: true
  detail: Ingen. - HTTP 200 med `Ressurs.success(oppgaveIdFraRespons)` ved suksess. - Rollefeil, «allerede fordelt»-feil og eksterne feil propageres. - Ingen transaksjon; ekstern fordeling er den eneste skriveeffekten.
asyncContinuations: []
unresolvedPreStates: []
```

## GET /api/oppgave/{oppgaveId}

- **Operation ID:** `hentDataForManuellJournalføring`
- **Handler:** `OppgaveController.hentDataForManuellJournalføring`
- **Type:** `CROSS_SERVICE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Bygger skjermgrunnlag for manuell journalføring med oppgave, eventuell person med relasjoner, eventuell normal fagsak og eventuell journalpost.

### 2. Input og validering

- `oppgaveId: Long` er path-parameter.
- Azure AD-token kreves; handleren utfører ingen eksplisitt rolle- eller samlet persontilgangskontroll.
- Relasjoners tilgang kontrolleres inne i `PersonopplysningerService`; utilgjengelige relasjoner maskeres.

### 3. Felles kallkjede

`OppgaveService.hentOppgave` → eventuelt `PersonidentService.hentAktør(aktoerId)` → `PersonopplysningerService.hentPersoninfoMedRelasjonerOgRegisterinformasjon` → `FagsakService.hentMinimalFagsakForPerson` → eventuelt `IntegrasjonClient.hentJournalpost`.

Minimal fagsak bygger visningsdata fra lokale fagsak-, behandling-, vedtak-, ytelses- og grunnlagsrepositories og henter tilbakekrevingsbehandlinger eksternt.

### 4. Reelle grener

- Manglende `aktoerId`: `person` og `minimalFagsak` blir `null`; ingen PDL-/fagsakflyt.
- Aktør-ID finnes: aktør løses lokalt eller via PDL. Persondata og relasjoner hentes; relasjoner uten tilgang maskeres med systemautorisert adressebeskyttelse.
- Ingen normal fagsak: `hentMinimalFagsakForPerson` returnerer failure-ressurs, men controlleren bruker `.data`, slik at `minimalFagsak` blir `null`.
- `journalpostId == null`: respons uten journalpost. Ellers hentes journalpost og kopieres inn.
- PDL-relasjon som ikke kan behandles i fagsystemet logges og utelates.

### 5. Lesing

- Leser oppgave eksternt.
- Ved aktør-ID leses lokale personident-/aktørdata, eventuelt PDL, og omfattende lokale fagsak-/behandlings-/vedtaks-/ytelsesdata.
- Leser relasjonstilgang fra cache/familie-integrasjoner og PDL-person-/adressebeskyttelsesdata.
- Leser tilbakekrevingsbehandlinger fra familie-tilbake og eventuell journalpost fra dokarkiv.

### 6. Lokal persistensvirkning

Ingen eksplisitt domeneskriving. `hentAktør` bruker `lagre=false` når lokal aktør mangler. PDL- og tilgangsresultater kan caches.

### 7. Kall til andre tjenester

- Familie-integrasjoner Oppgave GET.
- PDL GraphQL for ident/person/relasjoner og eventuelt systemautorisert adressebeskyttelse.
- Familie-integrasjoner tilgangskontroll for relasjoner ved cache-miss.
- Familie-tilbake for tilbakekrevingsbehandlinger når fagsak finnes.
- Familie-integrasjoner dokarkiv GET når oppgaven har journalpost-ID; institusjonssak kan også hente organisasjonsnavn.

### 8. Asynkrone ettervirkninger

Ingen Task-, Producer- eller Event-effekt.

### 9. Retur, feil og transaksjonssynlighet

- Returnerer HTTP 200 med `Ressurs.success(DataForManuellJournalføring)`.
- Manglende valgfri aktør, fagsak eller journalpost-ID representeres med `null` som beskrevet; oppslags- og integrasjonsfeil ellers propageres.
- Ingen felles transaksjon omfatter de lokale og eksterne lesingene; data kan representere ulike tidspunkter.

### 10. Usikkerheter

Ingen uavklart kontrollflyt. Cachetilstand avgjør om enkelte PDL-/tilgangskall faktisk utføres for et konkret request.

## POST /api/oppgave/hent-frister-for-apne-utvidet-barnetrygd-behandlinger

- **Operation ID:** `hentFristerForÅpneUtvidetBarnetrygdBehandlinger`
- **Handler:** `OppgaveController.hentFristerForÅpneUtvidetBarnetrygdBehandlinger`
- **Type:** `CROSS_SERVICE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Produserer en semikolonseparert tekstoversikt over åpne, ikke-arkiverte behandlinger med underkategori utvidet, med eventuell BehandleSak-oppgave og frist.

### 2. Input og validering

- Ingen request body eller parametere.
- Azure AD-token kreves; ingen eksplisitt behandlerrollekontroll.

### 3. Felles kallkjede

`OppgaveController` → `OppgaveService.hentFristerForÅpneUtvidetBarnetrygdBehandlinger` → `BehandlingRepository.finnÅpneUtvidetBarnetrygdBehandlinger` → per behandling `OppgaveRepository.findByOppgavetypeAndBehandlingAndIkkeFerdigstilt` → eventuelt eksternt oppgaveoppslag → CSV-lignende streng.

### 4. Reelle grener

- Lokal BehandleSak-oppgave finnes og eksternt oppslag lykkes: ID og frist fylles ut.
- Ingen lokal oppgave eller eksternt oppslag feiler: raden inneholder `null;null`; feilen logges til secure logg og behandlingen fortsetter.
- Ingen åpne utvidede behandlinger: `.reduce` på tom liste kaster exception i stedet for å returnere bare header.

### 5. Lesing

- Leser åpne behandlinger der status ikke er `AVSLUTTET`, underkategori er `UTVIDET`, og fagsaken ikke er arkivert.
- Leser lokal uferdig `BehandleSak`-oppgave og deretter ekstern oppgave per behandling når lokal rad finnes.

### 6. Lokal persistensvirkning

Ingen lokal skriving.

### 7. Kall til andre tjenester

GET `/oppgave/{id}` via familie-integrasjoner per lokalt funnet oppgave. Feil fanges per behandling.

### 8. Asynkrone ettervirkninger

Ingen.

### 9. Retur, feil og transaksjonssynlighet

- HTTP 200 med `Ressurs.success(String)`; teksten starter med `behandlingId;oppgaveId;frist`.
- Per-oppgavefeil maskeres som nullverdier. Tom behandlingsliste og lokal repository-feil propageres.
- Ingen transaksjon; rapporten kombinerer lokale og eksterne lesinger uten snapshotgaranti.

### 10. Usikkerheter

Ingen uavklart kildekodegren. Fristformat og øvrige oppgavefelt kommer fra ekstern kontrakt.

## POST /api/oppgave/hent-oppgaver

- **Operation ID:** `hentOppgaver`
- **Handler:** `OppgaveController.hentOppgaver`
- **Type:** `CROSS_SERVICE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Søker etter barnetrygdoppgaver i oppgavesystemet med valgfrie filtre og paginering.

### 2. Input og validering

- Body er `RestFinnOppgaveRequest`; alle filterfelt er nullable og har ingen `@Valid`-regler.
- Tema overstyres alltid til `BAR`.
- Strenger for behandlingstema, behandlingstype og oppgavetype mappes ved eksakt treff på enumenes `value`; ukjent verdi blir `null` og filteret faller bort.
- Azure AD-token kreves; ingen eksplisitt rolle- eller persontilgangskontroll.

### 3. Felles kallkjede

`RestFinnOppgaveRequest.tilFinnOppgaveRequest` → `OppgaveService.hentOppgaver` → `IntegrasjonClient.hentOppgaver` → HTTP POST til oppgaveintegrasjonen.

### 4. Reelle grener

- Hvert nullable felt sendes videre som verdi eller `null`.
- Ukjente enumverdier avvises ikke, men blir fraværende filter.
- Hele handleren er omgitt av `try/catch(Throwable)`; enhver kastet feil konverteres til en HTTP 500 failure-ressurs.

### 5. Lesing

Ingen lokal database. Oppgaver leses eksternt etter de konverterte filtrene.

### 6. Lokal persistensvirkning

Ingen.

### 7. Kall til andre tjenester

HTTP POST `${FAMILIE_INTEGRASJONER_API_URL}/oppgave/v4` med `FinnOppgaveRequest` og JSON-header.

### 8. Asynkrone ettervirkninger

Ingen.

### 9. Retur, feil og transaksjonssynlighet

- Suksess: HTTP 200 med `Ressurs.success(FinnOppgaveResponseDto, "Finn oppgaver OK")`.
- Alle `Throwable`, inkludert mapping- og integrasjonsfeil, logges, sendes til Sentry og returneres som HTTP 500 med «Henting av oppgaver feilet».
- Ingen transaksjon eller lokal tilstandsendring.

### 10. Usikkerheter

Ingen uavklart lokal kildekodegren. Den eksterne tjenestens semantikk for nullfiltre, limit og offset ligger utenfor repoet.

## POST /api/oppgave/{oppgaveId}/tilbakestill

- **Operation ID:** `tilbakestillFordelingPåOppgave`
- **Handler:** `OppgaveController.tilbakestillFordelingPåOppgave`
- **Type:** `WRITE_CROSS_SERVICE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Fjerner saksbehandlertildelingen på en oppgave og henter deretter den oppdaterte oppgaven.

### 2. Input og validering

- `oppgaveId: Long` er path-parameter.
- Krever Azure AD og minst `SAKSBEHANDLER` for «tilbakestille fordeling på oppgave».

### 3. Felles kallkjede

Rollekontroll → `OppgaveService.tilbakestillFordelingPåOppgave` → `IntegrasjonClient.fordelOppgave(oppgaveId, null)` → `IntegrasjonClient.finnOppgaveMedId` → Controllerens `Result.fold`.

### 4. Reelle grener

- Begge eksterne kall lykkes: den nyhentede oppgaven returneres.
- Fordeling eller etterfølgende GET feiler: `onFailure` lager HTTP 500 failure-respons.
- Hvis POST lykkes og GET feiler, er tildelingen allerede fjernet selv om endpointet svarer 500.

### 5. Lesing

Leser oppgaven eksternt etter skrivekallet. Ingen lokal lesing.

### 6. Lokal persistensvirkning

Ingen lokal databaseendring.

### 7. Kall til andre tjenester

- POST `${FAMILIE_INTEGRASJONER_API_URL}/oppgave/{oppgaveId}/fordel` uten `saksbehandler` query-parameter.
- GET `${FAMILIE_INTEGRASJONER_API_URL}/oppgave/{oppgaveId}`.

### 8. Asynkrone ettervirkninger

Ingen.

### 9. Retur, feil og transaksjonssynlighet

- Suksess: HTTP 200 med den oppdaterte `Oppgave` i `Ressurs.success`.
- Rollefeil propageres før `runCatching`. Feil i servicekjeden logges/Sentry-rapporteres og returneres som HTTP 500 med «Feil ved tilbakestilling av tildeling på oppgave».
- Ingen transaksjon; ekstern POST kan være synlig selv om den etterfølgende lesingen feiler.

### 10. Usikkerheter

Ingen uavklart kildekodegren. Den eksterne tjenestens konkrete nullstilling og samtidighetskontroll er ikke implementert lokalt.

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: Oppgave
  instances:
  - instanceRole: targetOppgave
    identity:
      input: path.oppgaveId
      binding: Oppgave.id
    stateTransitions:
    - stateDimension: assignmentStatus
      sourceMapping:
        fields:
        - Oppgave persisted fields
        interpretation: 由源码 guard、实体字段和 repository 写入共同确定
      trigger:
        branch: 第 4 节对应的成功持久化分支
        step: 1
      from:
        kind: EXACT
        state: ASSIGNED
      to:
        kind: EXACT
        state: UNASSIGNED
      guards:
      - 第 2、4 节列出的权限、存在性、可编辑性和业务校验
      outcome: SUCCESS
      transaction:
        boundary: EXTERNAL_SYSTEM
        committedBeforeHttpSuccess: true
        rollbackOnLocalFailure: false
      asyncBoundary: SYNCHRONOUS_EXTERNAL
      evidence: &id001
      - path: src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/oppgave/OppgaveController.kt
        lines: 83-103
        fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
      - path: src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/oppgave/OppgaveService.kt
        lines: 208-228
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/familieintegrasjoner/IntegrasjonClient.kt
        lines: 250-270
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/familieintegrasjoner/IntegrasjonClient.kt
        lines: 315-335
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
    dataMutations: []
    observations: []
observations: null
sourceVerifiedPersistence:
  summary: Ingen lokal databaseendring.
  evidence: *id001
transactionFacts:
  boundary: READ_ONLY_OR_EXTERNAL_BOUNDARY
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: false
  partialSuccessPossible: true
  detail: 'Ingen. - Suksess: HTTP 200 med den oppdaterte `Oppgave` i `Ressurs.success`. - Rollefeil propageres før `runCatching`. Feil i servicekjeden logges/Sentry-rapporteres og returneres som HTTP 500 med «Feil ved tilbakestilling av tildeling på oppgave». - Ingen transaksjon; ekstern POST kan være synlig selv om den etterfølgende lesingen feiler.'
asyncContinuations: []
unresolvedPreStates: []
```
