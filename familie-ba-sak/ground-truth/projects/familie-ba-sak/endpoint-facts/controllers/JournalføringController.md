# JournalføringController

## GET /api/journalpost/{journalpostId}/hent/{dokumentInfoId}

- **Operation ID:** `hentDokument`
- **Handler:** `JournalføringController.hentDokument`
- **Type:** `CROSS_SERVICE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Henter rå dokumentbytes for et dokument i en journalpost fra dokarkiv via familie-integrasjoner, og pakker byte-arrayet i `Ressurs.success`.

### 2. Input og validering

- Path-parametrene `journalpostId` og `dokumentInfoId` er påkrevde strenger.
- Ingen eksplisitt format-, tomstreng-, rolle- eller persontilgangsvalidering finnes i handleren.
- Azure AD-token kreves av Controller-klassen.

### 3. Felles kallkjede

`JournalføringController.hentDokument` → `InnkommendeJournalføringService.hentDokument` → `IntegrasjonClient.hentDokument` → `kallEksternTjenesteRessurs` → HTTP GET.

### 4. Reelle grener

Koden har ingen domenebetingede grener. Ekstern klient returnerer bytes ved suksess eller propagerer feil gjennom den felles eksterntjeneste-wrapperen.

### 5. Lesing

Ingen lokal database leses. Dokumentinnholdet leses fra dokarkivintegrasjonen.

### 6. Lokal persistensvirkning

Ingen lokal skriving, cacheoppdatering eller sletting.

### 7. Kall til andre tjenester

HTTP GET til `${FAMILIE_INTEGRASJONER_API_URL}/journalpost/hentdokument/{journalpostId}/{dokumentInfoId}`.

### 8. Asynkrone ettervirkninger

Ingen Producer-, Task- eller Event-effekt ble funnet.

### 9. Retur, feil og transaksjonssynlighet

- Returnerer HTTP 200 med `Ressurs.success(ByteArray)`.
- Feil fra familie-integrasjoner/dokarkiv propageres; metoden har ingen lokal feilomskriving og ingen retry-annotasjon.
- Ingen transaksjon eller lokal tilstandsendring finnes.

### 10. Usikkerheter

Ingen uavklart kildekodegren ble funnet. Autorisasjonen som eventuelt håndheves nedstrøms er ikke del av denne handlerens eksplisitte kontrollflyt.

## GET /api/journalpost/{journalpostId}/dokument/{dokumentInfoId}

- **Operation ID:** `hentDokumentBytearray`
- **Handler:** `JournalføringController.hentDokumentBytearray`
- **Type:** `CROSS_SERVICE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Henter samme rå dokumentbytes som det andre dokumentendepunktet, men returnerer byte-arrayet direkte med responsens media type satt til PDF.

### 2. Input og validering

- `journalpostId` og `dokumentInfoId` er påkrevde path-strenger uten eksplisitt format- eller tomstrengvalidering.
- Azure AD-token kreves; ingen egen rolle-/persontilgangssjekk utføres.

### 3. Felles kallkjede

`JournalføringController.hentDokumentBytearray` → `InnkommendeJournalføringService.hentDokument` → `IntegrasjonClient.hentDokument` → HTTP GET mot familie-integrasjoner.

### 4. Reelle grener

Ingen domenebetingede grener. Selv om responsen deklareres som PDF, inspiserer eller konverterer koden ikke byteinnholdet.

### 5. Lesing

Kun ekstern dokumentlesing; ingen lokal repository-lesing.

### 6. Lokal persistensvirkning

Ingen.

### 7. Kall til andre tjenester

HTTP GET til `${FAMILIE_INTEGRASJONER_API_URL}/journalpost/hentdokument/{journalpostId}/{dokumentInfoId}`.

### 8. Asynkrone ettervirkninger

Ingen.

### 9. Retur, feil og transaksjonssynlighet

- Returnerer HTTP 200 med direkte `ByteArray` og `application/pdf` som produsert media type.
- Eksterne feil propageres uten lokal retry eller feilfangst i denne kjeden.
- Ingen transaksjon eller lokal endring finnes.

### 10. Usikkerheter

Ingen uavklart kildekodegren. Det er ikke kildekodevalidering av at de returnerte bytes faktisk er et PDF-dokument.

## GET /api/journalpost/{journalpostId}/hent

- **Operation ID:** `hentJournalpost`
- **Handler:** `JournalføringController.hentJournalpost`
- **Type:** `CROSS_SERVICE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Henter metadata og dokumentoversikt for én journalpost fra dokarkiv via familie-integrasjoner.

### 2. Input og validering

- `journalpostId` er en påkrevd path-streng uten eksplisitt format-/tomstrengvalidering.
- Azure AD-token kreves; ingen separat rolle- eller persontilgangssjekk finnes i metoden.

### 3. Felles kallkjede

`JournalføringController.hentJournalpost` → `InnkommendeJournalføringService.hentJournalpost` → `IntegrasjonClient.hentJournalpost` → `kallEksternTjenesteRessurs`.

### 4. Reelle grener

- Vellykket kall returnerer journalposten uendret fra integrasjonen.
- Enhver exception omfattes av `@Retryable`: maksimalt tre forsøk med konfigurert 5000 ms backoff før feilen propageres.

### 5. Lesing

Leser journalpost fra ekstern dokarkivintegrasjon; ingen lokal database.

### 6. Lokal persistensvirkning

Ingen.

### 7. Kall til andre tjenester

HTTP GET til `${FAMILIE_INTEGRASJONER_API_URL}/journalpost?journalpostId={journalpostId}`, med inntil tre forsøk ved exception.

### 8. Asynkrone ettervirkninger

Ingen.

### 9. Retur, feil og transaksjonssynlighet

- Returnerer HTTP 200 med `Ressurs.success(Journalpost)`.
- Etter uttømte retry-forsøk propageres integrasjonsfeilen.
- Ingen transaksjon eller lokal tilstandsendring finnes.

### 10. Usikkerheter

Ingen uavklart kildekodegren ble funnet.

## POST /api/journalpost/for-bruker

- **Operation ID:** `hentJournalposterForBruker`
- **Handler:** `JournalføringController.hentJournalposterForBruker`
- **Type:** `CROSS_SERVICE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Henter inntil 1000 journalposter på tema barnetrygd for fødselsnummeret i requesten.

### 2. Input og validering

- Request body er ekstern `PersonIdent`; handleren bruker `ident`.
- Handleren har ikke `@Valid` og utfører ingen egen fødselsnummer-, tomstreng-, rolle- eller persontilgangskontroll.
- Azure AD-token kreves.

### 3. Felles kallkjede

`JournalføringController.hentJournalposterForBruker` → `InnkommendeJournalføringService.hentJournalposterForBruker` → bygger `JournalposterForBrukerRequest(antall=1000, bruker=FNR, tema=[BAR])` → `IntegrasjonClient.hentJournalposterForBruker`.

### 4. Reelle grener

- Vellykket ekstern respons returneres som liste, også når den er tom.
- Exceptions retries maksimalt tre ganger med 5000 ms backoff før de propageres.

### 5. Lesing

Leser bare eksterne journalposter. Ingen lokal repository-lesing.

### 6. Lokal persistensvirkning

Ingen.

### 7. Kall til andre tjenester

HTTP POST til `${FAMILIE_INTEGRASJONER_API_URL}/journalpost` med bruker-ID-type `FNR`, tema `BAR` og grense 1000.

### 8. Asynkrone ettervirkninger

Ingen.

### 9. Retur, feil og transaksjonssynlighet

- Returnerer HTTP 200 med `Ressurs.success(List<Journalpost>)`.
- Deserialiseringsfeil skjer før handleren; eksterne feil propageres etter maksimalt tre forsøk.
- Ingen transaksjon eller lokal endring finnes.

### 10. Usikkerheter

Ingen uavklart kildekodegren. Eventuell autorisasjon/validering i familie-integrasjoner er en nedstrøms egenskap, ikke synlig som lokal kontroll.

## POST /api/journalpost/{journalpostId}/journalfør/{oppgaveId}

- **Operation ID:** `journalførV2`
- **Handler:** `JournalføringController.journalførV2`
- **Type:** `WRITE_CROSS_SERVICE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Manuelt journalfører en innkommende journalpost: den kan opprette/velge behandling og fagsak, lagrer lokale koblinger og søknads-/loggdata, synkroniserer logiske vedlegg, oppdaterer og ferdigstiller journalposten i dokarkiv og ferdigstiller tilhørende oppgave.

### 2. Input og validering

- Path: `journalpostId: String`, `oppgaveId: String`; query: påkrevd `journalfoerendeEnhet: String`; body: `@Valid RestJournalføring`.
- `RestJournalføring` har ikke synlige Bean Validation-annotasjoner på feltene; Kotlin/Jackson håndhever de ikke-nullbare feltene ved deserialisering.
- Krever minst `SAKSBEHANDLER` gjennom `TilgangService.verifiserHarTilgangTilHandling("journalføre")`.
- Alle dokumenter må ha ikke-null og ikke-tom `dokumentTittel`; ellers `FunksjonellFeil` før servicekallet. Blank tittel med bare whitespace aksepteres.
- Behandlings-ID-er konverteres med `toLong()`, og `oppgaveId` konverteres sent med `toLong()`; ugyldige tall gir konverteringsfeil.
- Requestfeltet `knyttTilFagsak` leses ikke i denne implementasjonen.

### 3. Felles kallkjede

`JournalføringController.journalførV2` → rolle- og dokumenttittelkontroll → transaksjonell `InnkommendeJournalføringService.journalfør` → hent journalpost → eventuell `FagsakService.hentEllerOpprettFagsak` og `StegService.håndterNyBehandlingOgSendInfotrygdFeed` → `lagreJournalpostOgKnyttFagsakTilJournalpost` → eventuell lagring av søknadsinfo → `oppdaterLogiskeVedlegg` → `oppdaterOgFerdigstill` → metrikk → fagsak-ID tilbake.

`oppdaterOgFerdigstill` gjør: oppdater journalpost eksternt → hent journalpost igjen og lag lokale dokumentmottatt-logger → ferdigstill journalpost eksternt → ferdigstill oppgave eksternt.

### 4. Reelle grener

- `opprettOgKnyttTilNyBehandling=true`: bruker requestens person, behandlingsfelter, eventuell mottaksdato/institusjon og journalpostens første ikke-null brevkode til å hente/opprette fagsak og behandling; ny behandlings-ID legges til koblingslisten.
- Ved ny fagsak opprettes lokale aktør-/ident-/fagsak-/skyggesakdata. Institusjonssak krever organisasjonsnummer. Eksisterende fagsak gjenbrukes.
- Behandlingsoppretting avvises blant annet ved uforenlig aktiv behandling eller aktiv/løpende Infotrygd-sak; ellers opprettes eller restartes behandling, behandlende enhet fastsettes, vedtak/logg/grunnlag/vilkår/EØS-data initieres eller kopieres.
- Hvis journalpostens brevkode er ordinær eller utvidet søknad og det ikke opprettes ny behandling, lagres søknadsinfo for hver tilknyttet behandling; manglende mottaksdato erstattes da med dagens dato.
- For hvert dokument slettes logiske vedlegg som bare finnes i `eksisterendeLogiskeVedlegg`, og nye vedlegg legges til. Uendrede vedlegg berøres ikke.
- Én `DbJournalpost` lagres per behandling. Tom behandlingsliste gir generell sak og tom retur-ID. Ved flere behandlinger velger koden første fagsak fra et sett; den verifiserer ikke faktisk at alle behandlingene tilhører samme fagsak, til tross for feilmeldingen i nullgrenen.
- Hvis sekvensen oppdater/ferdigstill feiler, hentes journalposten på nytt. Er den allerede `FERDIGSTILT`, forsøkes oppgaven ferdigstilt og den opprinnelige feilen svelges; ellers kastes feilen videre.

### 5. Lesing

- Henter journalpost minst to ganger via familie-integrasjoner: først for brevkode, senere i koblings-/loggflyten; feilgrenen kan hente den enda en gang. Hvert journalpostoppslag har inntil tre retry-forsøk.
- Leser behandlinger og deres fagsaker fra lokal database, samt eksisterende fagsak/aktør, aktiv og tidligere behandling, grunnlag, vedtak og oppgave-/arbeidsfordelingsdata i ny-behandling-grenen.
- Ny-behandling-grenen kan lese PDL-ident/persondata, Infotrygd åpen/løpende sak og arbeidsfordelingsdata fra eksterne tjenester.

### 6. Lokal persistensvirkning

- Lagrer `DbJournalpost`-kobling per tilknyttet behandling.
- For søknadsbrev uten ny behandling lagres `BehandlingSøknadsinfo` per behandling.
- Lagrer `DOKUMENT_MOTTATT`-logg per behandling etter at journalposten er oppdatert og lest på nytt.
- Ny-behandling-grenen kan lagre aktør/personident, fagsak, institusjon, skyggesak-køinnslag, behandling og deaktivering/restart av tidligere behandling, behandlingssteg, behandlende enhet, søknadsinfo, vedtak, logg, personopplysningsgrunnlag, vilkårsvurdering og kopierte EØS-skjemaer.
- Metrikker inkrementeres, men er ikke domenedata.

### 7. Kall til andre tjenester

- Familie-integrasjoner/dokarkiv: hent journalpost; slett/legg til logiske vedlegg; PUT `/arkiv/v2/{journalpostId}`; PUT `/arkiv/v2/{journalpostId}/ferdigstill?journalfoerendeEnhet=...`.
- Familie-integrasjoner/oppgave: PATCH `/oppgave/{oppgaveId}/ferdigstill`.
- Ved ny behandling kan kjeden kalle PDL, Infotrygd og arbeidsfordeling. Ny fagsak oppretter et lokalt skyggesak-køinnslag; det eksterne skyggesakkallet gjøres senere av scheduler.

### 8. Asynkrone ettervirkninger

- Ny fagsak publiserer saksstatistikk og lagrer skyggesak som scheduler senere sender til familie-integrasjoner.
- Ny behandling publiserer behandlingsstatistikk og kan persistere `OpprettOppgaveTask` for `BehandleSak`.
- Hvis den nye behandlingen er førstegangsbehandling, persisteres `SendStartBehandlingTilInfotrygdTask`.
- Den avsluttende private `opprettOppgaveFor`-grenen i `ferdigstill` gjelder ikke dette `journalfør`-kallet. Det finnes derfor ikke et ekstra task-kall fra denne delen av `journalførV2` utover effektene fra eventuell behandlingsoppretting.

### 9. Retur, feil og transaksjonssynlighet

- Returnerer HTTP 200 med `Ressurs.success(fagsakId, "Journalpost {id} Journalført")`; uten tilknyttet fagsak er data tom streng.
- Rolle-/tittelfeil skjer før transaksjonen. Funksjonelle valideringsfeil, konverteringsfeil, manglende lokale objekter og eksterne feil propageres, med særregelen for journalpost som allerede er ferdigstilt.
- `journalfør` er transaksjonell: ukontrollert feil som propageres ruller normalt lokale writes og taskrader tilbake. Hvis feilen svelges fordi journalposten allerede er ferdigstilt, kan transaksjonen committe.
- Eksterne Joark-/oppgave-/PDL-/Infotrygd-effekter er ikke del av databasetransaksjonen og kan være synlige selv om en senere feil ruller tilbake lokale data. Rekkefølgen kan derfor gi delvis ekstern effekt.

### 10. Usikkerheter

- Ingen uavklart kildekodegren ble funnet for lokal kontrollflyt. Resultatene fra eksterne systemer og om en retry treffer etter en delvis gjennomført ekstern operasjon kan ikke bestemmes fra lokal kode.
- Den annoterte `@Valid` gir ingen ekstra synlig regel på den lokale DTO-en; eventuelle Jackson-/global-validatorinnstillinger utover dette er runtime-konfigurasjon.

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: DbJournalpost
  instances:
  - instanceRole: newDbJournalpost
    identity:
      input: path.journalpostId
      binding: DbJournalpost.id
    stateTransitions:
    - stateDimension: persistenceLifecycle
      sourceMapping:
        fields:
        - repository existence for DbJournalpost.id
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
      evidence: &id001
      - path: src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/journalføring/JournalføringController.kt
        lines: 75-95
        fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
      - path: src/main/kotlin/no/nav/familie/ba/sak/sikkerhet/TilgangService.kt
        lines: 33-53
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/journalføring/InnkommendeJournalføringService.kt
        lines: 151-171
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/fagsak/FagsakService.kt
        lines: 84-104
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/StegService.kt
        lines: 73-93
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
    dataMutations: []
    observations: []
- objectType: Fagsak
  instances:
  - instanceRole: newFagsak
    identity:
      input: generated id from repository save
      binding: Fagsak.id
    stateTransitions:
    - stateDimension: persistenceLifecycle
      sourceMapping:
        fields:
        - repository existence for Fagsak.id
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
- objectType: Behandling
  instances:
  - instanceRole: newBehandling
    identity:
      input: generated id from repository save
      binding: Behandling.id
    stateTransitions:
    - stateDimension: persistenceLifecycle
      sourceMapping:
        fields:
        - repository existence for Behandling.id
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
- objectType: Task
  instances:
  - instanceRole: createdTask
    identity:
      input: generated task id; payload/properties carry correlation
      binding: Task.id and payload/properties
    stateTransitions:
    - stateDimension: executionLifecycle
      sourceMapping:
        fields:
        - Task.id
        - Task.type
        - Task.triggerTid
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
      evidence: *id001
    dataMutations: []
    observations: []
observations: null
sourceVerifiedPersistence:
  summary: '- Lagrer `DbJournalpost`-kobling per tilknyttet behandling. - For søknadsbrev uten ny behandling lagres `BehandlingSøknadsinfo` per behandling. - Lagrer `DOKUMENT_MOTTATT`-logg per behandling etter at journalposten er oppdatert og lest på nytt. - Ny-behandling-grenen kan lagre aktør/personident, fagsak, institusjon, skyggesak-køinnslag, behandling og deaktivering/restart av tidligere behandling, behandlingssteg, behandlende enhet, søknadsinfo, vedtak, logg, personopplysningsgrunnlag, vilkårsvurdering og kopierte EØS-skjemaer. - Metrikker inkrementeres, men er ikke domenedata.'
  evidence: *id001
transactionFacts:
  boundary: LOCAL_TRANSACTION
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: true
  partialSuccessPossible: true
  detail: '- Ny fagsak publiserer saksstatistikk og lagrer skyggesak som scheduler senere sender til familie-integrasjoner. - Ny behandling publiserer behandlingsstatistikk og kan persistere `OpprettOppgaveTask` for `BehandleSak`. - Hvis den nye behandlingen er førstegangsbehandling, persisteres `SendStartBehandlingTilInfotrygdTask`. - Den avsluttende private `opprettOppgaveFor`-grenen i `ferdigstill` gjelder ikke dette `journalfør`-kallet. Det finnes derfor ikke et ekstra task-kall fra denne delen av `journalførV2` utover effektene fra eventuell behandlingsoppretting. - Returnerer HTTP 200 med `Ressurs.success(fagsakId, "Journalpost {id} Journalført")`; uten tilknyttet fagsak er data tom streng. - Rolle-/tittelfeil skjer før transaksjonen. Funksjonelle valideringsfeil, konverteringsfeil, manglende lokale objekter og eksterne feil propageres, med særregelen for journalpost som allerede er ferdigstilt. - `journalfør` er transaksjonell: ukontrollert feil som propageres ruller normalt lokale writes og taskrader tilbake. Hvis feilen svelges fordi journalposten allerede er ferdigstilt, kan transaksjonen committe. - Eksterne Joark-/oppgave-/PDL-/Infotrygd-effekter er ikke del av databasetransaksjonen og kan være synlige selv om en senere feil ruller tilbake lokale data. Rekkefølgen kan derfor gi delvis ekstern effekt.'
asyncContinuations:
- boundary: AFTER_HTTP_COMMIT
  facts: '- Ny fagsak publiserer saksstatistikk og lagrer skyggesak som scheduler senere sender til familie-integrasjoner. - Ny behandling publiserer behandlingsstatistikk og kan persistere `OpprettOppgaveTask` for `BehandleSak`. - Hvis den nye behandlingen er førstegangsbehandling, persisteres `SendStartBehandlingTilInfotrygdTask`. - Den avsluttende private `opprettOppgaveFor`-grenen i `ferdigstill` gjelder ikke dette `journalfør`-kallet. Det finnes derfor ikke et ekstra task-kall fra denne delen av `journalførV2` utover effektene fra eventuell behandlingsoppretting.'
  endpointCommittedEffectsOnly: true
unresolvedPreStates: []
```
