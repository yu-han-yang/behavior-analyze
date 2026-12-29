# ForvalterController

## POST /api/forvalter/ferdigstill-oppgaver

- **Operation ID:** `ferdigstillListeMedOppgaver`
- **Handler:** `ForvalterController.ferdigstillListeMedOppgaver`
- **Type:** `WRITE_CROSS_SERVICE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Forsøker å ferdigstille hver innsendte oppgave i Oppgave og markerer en eventuell tilsvarende lokal oppgaverad som ferdigstilt.

### 2. Input og validering

Body er `List<Long>` uten `@Valid`, størrelsesgrense eller duplikatkontroll. Azure AD-token kreves, men ingen behandlerrolle kontrolleres.

### 3. Felles kallkjede

Per ID: `IntegrasjonClient.ferdigstillOppgave` → `OppgaveRepository.findByGsakId` → dersom lokal rad finnes og er åpen, sett `erFerdigstilt=true` og `saveAndFlush`.

### 4. Reelle grener

- Ekstern ferdigstilling lykkes: lokal rad oppdateres bare hvis den finnes og ikke allerede er ferdig.
- Enhver feil per ID fanges, logges og øker feiltelleren; neste ID behandles.
- Duplikater kjøres flere ganger. Hvis ekstern tjeneste ikke godtar gjentatt ferdigstilling, telles senere forsøk som feil.

### 5. Lesing

Leser lokal `OppgaveRepository` etter vellykket eksternt kall.

### 6. Lokal persistensvirkning

Oppdaterer `DbOppgave.erFerdigstilt` og flusher per vellykket, lokalt kjent oppgave. Ingen samlet transaksjon finnes.

### 7. Kall til andre tjenester

PATCH `${FAMILIE_INTEGRASJONER_API_URL}/oppgave/{id}/ferdigstill` per listeelement.

### 8. Asynkrone ettervirkninger

Ingen task/event; løkken kjøres synkront.

### 9. Retur, feil og transaksjonssynlighet

Returnerer alltid HTTP 200 etter løkken med antall feil. Ekstern suksess kan være synlig selv om lokal flush feiler; dette telles da som feil uten å reversere ekstern ferdigstilling.

### 10. Usikkerheter

Ingen uavklart lokal gren. Ekstern idempotens ved duplikater bestemmes av Oppgave.

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: Behandling
  instances:
  - instanceRole: targetBehandling
    identity:
      input: validated request business key
      binding: Behandling.id or association key
    stateTransitions: []
    dataMutations:
    - field: Behandling persisted fields
      change: Oppdaterer `DbOppgave.erFerdigstilt` og flusher per vellykket, lokalt kjent oppgave. Ingen samlet transaksjon finnes.
      reasonNotState: 源码未证明这些字段构成独立有限业务状态维度
    observations: []
observations:
- objectType: Oppgave
  instanceRole: observedOppgave
  identity:
    input: validated request and repository association
    binding: Oppgave.id 或查询关联键
  reason: 本 Endpoint 对该对象只读取、校验、构造响应或关联异步后续，未确认同步本地状态转移
  evidence: &id001
  - path: src/main/kotlin/no/nav/familie/ba/sak/internal/ForvalterController.kt
    lines: 44-64
    fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
  - path: src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/familieintegrasjoner/IntegrasjonClient.kt
    lines: 181-201
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/oppgave/domene/OppgaveRepository.kt
    lines: 24-44
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
- objectType: DbOppgave
  instanceRole: observedDbOppgave
  identity:
    input: validated request and repository association
    binding: DbOppgave.id 或查询关联键
  reason: 本 Endpoint 对该对象只读取、校验、构造响应或关联异步后续，未确认同步本地状态转移
  evidence: *id001
sourceVerifiedPersistence:
  summary: Oppdaterer `DbOppgave.erFerdigstilt` og flusher per vellykket, lokalt kjent oppgave. Ingen samlet transaksjon finnes.
  evidence: *id001
transactionFacts:
  boundary: LOCAL_TRANSACTION
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: true
  partialSuccessPossible: true
  detail: Ingen task/event; løkken kjøres synkront. Returnerer alltid HTTP 200 etter løkken med antall feil. Ekstern suksess kan være synlig selv om lokal flush feiler; dette telles da som feil uten å reversere ekstern ferdigstilling.
asyncContinuations: []
unresolvedPreStates: []
```

## GET /api/forvalter/finnFagsakerSomSkalAvsluttes

- **Operation ID:** `finnFagsakerSomSkalAvsluttes`
- **Handler:** `ForvalterController.finnFagsakerSomSkalAvsluttes`
- **Type:** `READ_ONLY`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Lister løpende, ikke-arkiverte fagsaker der siste behandling med tilkjent ytelse har `stønadTom` før inneværende måned.

### 2. Input og validering

Ingen parametere. Azure AD kreves; ingen eksplisitt rollevalidering.

### 3. Felles kallkjede

Controller → `FagsakRepository.finnFagsakerSomSkalAvsluttes` → native SQL med `DISTINCT ON` siste behandling per fagsak.

### 4. Reelle grener

Matchende ID-er returneres; ingen treff gir tom liste. Endepunktet endrer ikke status.

### 5. Lesing

Leser `fagsak`, `behandling` og `tilkjent_ytelse`, filtrert på `LØPENDE`, ikke arkivert og utløpt `stønadTom`.

### 6. Lokal persistensvirkning

Ingen.

### 7. Kall til andre tjenester

Ingen.

### 8. Asynkrone ettervirkninger

Ingen.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med `List<Long>`. Repository-feil propageres. En enkelt SQL-lesing gir databasens snapshot for spørringen.

### 10. Usikkerheter

Ingen uavklart kildekodegren.

## GET /api/forvalter/finnÅpneFagsakerMedFlereMigreringsbehandlinger

- **Operation ID:** `finnÅpneFagsakerMedFlereMigreringsbehandlinger`
- **Handler:** `ForvalterController.finnÅpneFagsakerMedFlereMigreringsbehandlinger`
- **Type:** `READ_ONLY`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Lister løpende fagsaker med minst to ikke-henlagte migreringsbehandlinger, som par av fagsak-ID og aktivt fødselsnummer.

### 2. Input og validering

Ingen parametere; Azure AD uten ekstra rolle-/persontilgangskontroll.

### 3. Felles kallkjede

Controller → `ForvalterService.finnÅpneFagsakerMedFlereMigreringsbehandlinger` → `FagsakRepository.finnFagsakerMedFlereMigreringsbehandlinger` → mapping til `(id, aktivFødselsnummer)`.

### 4. Reelle grener

Repository-spørringen teller behandlinger med årsak `HELMANUELL_MIGRERING` eller `MIGRERING`, ekskluderer fire henleggelsesresultater og krever minst to. Tomt treff gir tom liste.

### 5. Lesing

Leser `Fagsak`, `Behandling` og aktørens aktive personident.

### 6. Lokal persistensvirkning

Ingen.

### 7. Kall til andre tjenester

Ingen.

### 8. Asynkrone ettervirkninger

Ingen.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med liste; repository- eller manglende-aktiv-ident-feil propageres. Ingen transaksjonell skriving.

### 10. Usikkerheter

Ingen uavklart kildekodegren.

## GET /api/forvalter/finnÅpneFagsakerMedFlereMigreringsbehandlingerOgLøpendeSakIInfotrygd

- **Operation ID:** `finnÅpneFagsakerMedFlereMigreringsbehandlingerOgLøpendeSakIInfotrygd`
- **Handler:** `ForvalterController.finnÅpneFagsakerMedFlereMigreringsbehandlingerOgLøpendeSakIInfotrygd`
- **Type:** `CROSS_SERVICE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Tar samme fagsakskandidater som endepunktet over og beholder bare dem Infotrygd oppgir har løpende barnetrygd.

### 2. Input og validering

Ingen parametere; Azure AD uten ekstra rolle-/persontilgangskontroll.

### 3. Felles kallkjede

Repository-kandidatspørring → per fagsak `InfotrygdService.harLøpendeSakIInfotrygd` → `InfotrygdBarnetrygdClient` → filter og mapping til par.

### 4. Reelle grener

Infotrygd `true` beholder fagsaken; `false` filtrerer den bort. Ett eksternt unntak avbryter hele sekvensen; det finnes ingen per-fagsak-feilfangst.

### 5. Lesing

Leser migreringsfagsaker lokalt og løpende-status fra Infotrygd per kandidat.

### 6. Lokal persistensvirkning

Ingen.

### 7. Kall til andre tjenester

POST `${FAMILIE_BA_INFOTRYGD_API_URL}/infotrygd/barnetrygd/lopende-barnetrygd` per kandidat, med aktiv ident som eneste søkerident.

### 8. Asynkrone ettervirkninger

Ingen; kallene skjer sekvensielt.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med filtrert liste. Infotrygd-feil logges av klienten og propageres. Lokal og ekstern lesing har ikke felles snapshot.

### 10. Usikkerheter

Ingen uavklart lokal kontrollflyt.

## POST /api/forvalter/finnBehandlingerMedPotensieltFeilUtbetalingsoppdrag

- **Operation ID:** `identifiserBehandlingerSomKanKrevePatching`
- **Handler:** `ForvalterController.identifiserBehandlingerSomKanKrevePatching`
- **Type:** `READ_ONLY`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Finner et historisk avgrenset sett tilkjente ytelser med mulig feil opphørsdato, rekonstruerer forventede opphør fra nåværende og forrige iverksatte behandling og returnerer behandlingene med avvik.

### 2. Input og validering

Ingen body; Azure AD uten ekstra rollevalidering.

### 3. Felles kallkjede

`TilkjentYtelseRepository.findTilkjentYtelseMedFeilUtbetalingsoppdrag` → per ytelse `validerOpphørsdatoIUtbetalingsoppdrag` → andel-/behandlingsrepositories og `ØkonomiUtils` → `BehandlingerMedFeilIUtbetalingsoppdrag`.

### 4. Reelle grener

- Repository-spørringen er hardkodet til endringsdato etter 2023-08-22 og før 2023-08-25, med oppdrag og `opphørFom`.
- Manglende oppdrag regnes som korrekt.
- Korrekte opphør utelates. Avvik gir gammelt/nytt oppdrag og periodepar når de kan beregnes.
- Enhver exception i valideringen fanges og returneres som `harKorrekteOpphørsdatoer=false`, men uten nødvendigvis korrigert oppdrag; teknisk feil blir dermed et feilflagg.

### 5. Lesing

Leser tilkjent ytelse, andeler med utbetaling, tidligere iverksatte behandlinger og eventuell migreringsdato.

### 6. Lokal persistensvirkning

Ingen; nye oppdragsobjekter konstrueres kun i minnet.

### 7. Kall til andre tjenester

Ingen.

### 8. Asynkrone ettervirkninger

Ingen.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med ID-liste og valideringsdetaljer. Ytre repository-feil propageres; interne per-ytelse-beregningsfeil maskeres som avvik. Flere separate lesinger er ikke samlet i eksplisitt transaksjon.

### 10. Usikkerheter

Ingen uavklart kildekodegren; et `false`-resultat uten korrigeringsdata kan skyldes fanget teknisk feil, noe responsmodellen ikke skiller fra faglig avvik.

## POST /api/forvalter/identifiser-utbetalinger-over-100-prosent

- **Operation ID:** `identifiserUtbetalingerOver100Prosent`
- **Handler:** `ForvalterController.identifiserUtbetalingerOver100Prosent`
- **Type:** `ASYNC_READ`
- **Status:** `NEEDS_REVIEW`

### 1. Faktisk formål

Starter en bakgrunnsskanning som logger løpende fagsaker der barn kan ha overlappende utbetalinger over 100 prosent på tvers av fagsaker.

### 2. Input og validering

Ingen body. Azure AD uten rollevalidering. En tilfeldig UUID-streng opprettes som call-ID.

### 3. Felles kallkjede

Rå Kotlin `thread` → `ForvalterService.identifiserUtbetalingerOver100Prosent` → `runBlocking` → paginert `FagsakRepository.finnLøpendeFagsaker` → coroutines med parallellisme 10 → siste iverksatte behandling → `TilkjentYtelseValideringService` → eventuell arbeidsfordelingslesing og secure-logg.

### 4. Reelle grener

- Manglende siste iverksatte behandling logges og hoppes over.
- Ingen overlapp: ingen funnlogg.
- `UtbetalingsikkerhetFeil`: behandlende enhet leses og funnet logges; andre feil propagerer til bakgrunnstråden.
- Kansellerte deferred-jobber logges før `await`, som fortsatt kan kaste.

### 5. Lesing

Leser løpende, ikke-arkiverte fagsak-ID-er i sider på 10 000, siste iverksatte behandling, person-/ytelsesgrunnlag på andre fagsaker og arbeidsfordeling.

### 6. Lokal persistensvirkning

Ingen domeneskriving; resultatet finnes kun i logger.

### 7. Kall til andre tjenester

Ingen direkte eksterne klientkall i den sporede skanningen.

### 8. Asynkrone ettervirkninger

Arbeidet kjøres i en uforvaltet JVM-tråd og videre i coroutines på `Dispatchers.Default`; det opprettes ingen persistent Task-rad.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 returneres straks med call-ID, før resultat eller feil er kjent. Bakgrunnsfeil endrer ikke HTTP-responsen og er ikke persistert for retry. Lesingene har ingen samlet transaksjon.

### 10. Usikkerheter

Prosessnedstenging, trådtap og hvordan ukontrollerte bakgrunnsunntak overvåkes/retryes kan ikke bekreftes fra denne koden; derfor `NEEDS_REVIEW`.

## POST /api/forvalter/kjor-satsendring-uten-validering

- **Operation ID:** `kjørSatsendringFor`
- **Handler:** `ForvalterController.kjørSatsendringFor`
- **Type:** `ASYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Kjører forenklet automatisk satsendring for hver innsendt fagsak uten den ordinære forhåndsvalideringen, og planlegger iverksettelse mot økonomi.

### 2. Input og validering

Body er `List<Long>` uten validering/duplikatkontroll. Azure AD uten rollevalidering.

### 3. Felles kallkjede

`parallelStream` per fagsak → `ForvalterService.kjørForenkletSatsendringFor(REQUIRES_NEW)` → hent fagsak → `StegService.håndterNyBehandling` → vilkårsvurdering → autovedtak/to-trinn/brev → status `IVERKSETTER_VEDTAK` → lagre `IverksettMotOppdragTask`.

### 4. Reelle grener

Hver fagsak kjøres uavhengig og feil fanges/logges. Vanlige behandlingsregler kan fortsatt avvise aktiv behandling eller ugyldig tilstand, selv om satsendringens særskilte validering omgås.

### 5. Lesing

Leser fagsak, behandlinger, person-/vilkårs-/beregningsgrunnlag, vedtak og arbeidsfordeling gjennom stegkjeden.

### 6. Lokal persistensvirkning

Per vellykket `REQUIRES_NEW`: oppretter/reoppstarter behandling, vedtak, logg, grunnlag/vilkår og statusendring, samt persistent iverksett-task. Statistikkmellomlagring kan opprettes via Spring-eventer.

### 7. Kall til andre tjenester

Stegopprettelsen kan bruke PDL, Infotrygd og arbeidsfordeling. Selve økonomikallet skjer senere i tasken.

### 8. Asynkrone ettervirkninger

`IverksettMotOppdragTask` fortsetter med økonomi-iverksettelse. Controllerens parallelle arbeid er ikke en persistent kø, men hvert vellykket servicekall lagrer tasken transaksjonelt.

### 9. Retur, feil og transaksjonssynlighet

Metoden har tom 200-respons etter at parallellstrømmen er ferdig. Per-fagsak-feil skjules fra klienten. Arbeidertrådenes `REQUIRES_NEW`-transaksjoner committer separat; tidligere suksesser rulles ikke tilbake ved senere feil.

### 10. Usikkerheter

Ingen uavklart kontrollflyt. Rekkefølge ved duplikate eller samme-fagsak-elementer er ikke deterministisk på grunn av `parallelStream`.

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: Satskjøring
  instances:
  - instanceRole: targetSatskjring
    identity:
      input: validated request business key
      binding: Satskjøring.id or association key
    stateTransitions: []
    dataMutations:
    - field: Satskjøring persisted fields
      change: 'Per vellykket `REQUIRES_NEW`: oppretter/reoppstarter behandling, vedtak, logg, grunnlag/vilkår og statusendring, samt persistent iverksett-task. Statistikkmellomlagring kan opprettes via Spring-eventer.'
      reasonNotState: 源码未证明这些字段构成独立有限业务状态维度
    observations: []
observations: null
sourceVerifiedPersistence:
  summary: 'Per vellykket `REQUIRES_NEW`: oppretter/reoppstarter behandling, vedtak, logg, grunnlag/vilkår og statusendring, samt persistent iverksett-task. Statistikkmellomlagring kan opprettes via Spring-eventer.'
  evidence:
  - path: src/main/kotlin/no/nav/familie/ba/sak/internal/ForvalterController.kt
    lines: 100-120
    fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
  - path: src/main/kotlin/no/nav/familie/ba/sak/internal/ForvalterService.kt
    lines: 117-137
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/StegService.kt
    lines: 84-104
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
transactionFacts:
  boundary: LOCAL_TRANSACTION
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: true
  partialSuccessPossible: false
  detail: '`IverksettMotOppdragTask` fortsetter med økonomi-iverksettelse. Controllerens parallelle arbeid er ikke en persistent kø, men hvert vellykket servicekall lagrer tasken transaksjonelt. Metoden har tom 200-respons etter at parallellstrømmen er ferdig. Per-fagsak-feil skjules fra klienten. Arbeidertrådenes `REQUIRES_NEW`-transaksjoner committer separat; tidligere suksesser rulles ikke tilbake ved senere feil.'
asyncContinuations:
- boundary: SYNCHRONOUS_OR_EXTERNAL_CONTINUATION
  facts: '`IverksettMotOppdragTask` fortsetter med økonomi-iverksettelse. Controllerens parallelle arbeid er ikke en persistent kø, men hvert vellykket servicekall lagrer tasken transaksjonelt.'
  endpointCommittedEffectsOnly: true
unresolvedPreStates: []
```

## POST /api/forvalter/lag-og-send-utbetalingsoppdrag-til-økonomi

- **Operation ID:** `lagOgSendUtbetalingsoppdragTilØkonomi`
- **Handler:** `ForvalterController.lagOgSendUtbetalingsoppdragTilØkonomi`
- **Type:** `WRITE_CROSS_SERVICE`
- **Status:** `NEEDS_REVIEW`

### 1. Faktisk formål

Genererer manglende utbetalingsoppdrag for angitte behandlinger, lagrer oppdraget på tilkjent ytelse og iverksetter det mot familie-oppdrag.

### 2. Input og validering

Body er `Set<Long>` uten `@Valid`. Azure AD uten rollevalidering. Service avviser behandling med eksisterende oppdrag eller når en senere behandling allerede er sendt til økonomi.

### 3. Felles kallkjede

Per ID → transaksjonell `ForvalterService.lagOgSend...` → hent tilkjent ytelse/behandling/forrige iverksatte/aktivt vedtak → `ØkonomiService.oppdaterTilkjentYtelseMedUtbetalingsoppdragOgIverksett` → generatorvalg → validering → `ØkonomiKlient.iverksettOppdrag`.

### 4. Reelle grener

- Feature toggle `BRUK_NY_UTBETALINGSGENERATOR` velger ny eller gammel generator. Ved gammel gren kjøres også kontrollgenerator og eksplisitt `BeregningService`-lagring.
- Oppdrag uten perioder sendes ikke eksternt.
- HTTP 409 fra økonomi behandles som allerede sendt og svelges; øvrige feil propagerer til controllerens per-ID catch.
- Controlleren fortsetter etter feil og returnerer alltid «OK» uten feiloversikt.

### 5. Lesing

Leser tilkjent ytelse/andeler, behandling, forrige iverksatte behandling, aktivt vedtak, person-/beregningsgrunnlag og toggleverdi.

### 6. Lokal persistensvirkning

Generatoren oppdaterer/lager utbetalingsoppdrag på tilkjent ytelse innen service-transaksjonen. Ved propagert feil rulles lokale endringer normalt tilbake.

### 7. Kall til andre tjenester

POST `${FAMILIE_OPPDRAG_API_URL}/oppdrag` når oppdraget har perioder. Toggleverdien kommer fra Unleash-runtime.

### 8. Asynkrone ettervirkninger

Ingen task; behandlingene kjøres synkront og sekvensielt.

### 9. Retur, feil og transaksjonssynlighet

Alltid HTTP 200 «OK». Ekstern økonomisuksess kan ikke rulles tilbake dersom en senere lokal commit feiler. Hver behandling har egen transaksjon; delvis listesuksess er mulig.

### 10. Usikkerheter

Aktiv generatorgren kan ikke bestemmes fra kildekoden fordi den styres av Unleash per fagsak. Generatorene har ulik kontroll-/lagringsbane; derfor `NEEDS_REVIEW`.

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: Behandling
  instances:
  - instanceRole: targetBehandling
    identity:
      input: validated request business key
      binding: Behandling.id or association key
    stateTransitions: []
    dataMutations:
    - field: Behandling persisted fields
      change: Generatoren oppdaterer/lager utbetalingsoppdrag på tilkjent ytelse innen service-transaksjonen. Ved propagert feil rulles lokale endringer normalt tilbake.
      reasonNotState: 源码未证明这些字段构成独立有限业务状态维度
    observations: []
observations: null
sourceVerifiedPersistence:
  summary: Generatoren oppdaterer/lager utbetalingsoppdrag på tilkjent ytelse innen service-transaksjonen. Ved propagert feil rulles lokale endringer normalt tilbake.
  evidence:
  - path: src/main/kotlin/no/nav/familie/ba/sak/internal/ForvalterController.kt
    lines: 83-103
    fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
  - path: src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/økonomi/ØkonomiService.kt
    lines: 35-55
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/økonomi/ØkonomiKlient.kt
    lines: 31-51
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
transactionFacts:
  boundary: LOCAL_TRANSACTION
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: true
  partialSuccessPossible: true
  detail: Ingen task; behandlingene kjøres synkront og sekvensielt. Alltid HTTP 200 «OK». Ekstern økonomisuksess kan ikke rulles tilbake dersom en senere lokal commit feiler. Hver behandling har egen transaksjon; delvis listesuksess er mulig.
asyncContinuations: []
unresolvedPreStates: []
```

## POST /api/forvalter/oppdaterLøpendeStatusPåFagsaker

- **Operation ID:** `oppdaterLøpendeStatusPåFagsaker`
- **Handler:** `ForvalterController.oppdaterLøpendeStatusPåFagsaker`
- **Type:** `WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Setter alle fagsaker identifisert som utløpt til status `AVSLUTTET`.

### 2. Input og validering

Ingen input; Azure AD uten rollevalidering.

### 3. Felles kallkjede

Controller → transaksjonell `FagsakService.oppdaterLøpendeStatusPåFagsaker` → kandidatspørring → `getById` → `oppdaterStatus` → `FagsakRepository.save` → saksstatistikk-event.

### 4. Reelle grener

Ingen kandidater gir ingen endring. Hver kandidat settes til `AVSLUTTET`; en propagert feil avbryter og ruller normalt hele servicetransaksjonen tilbake.

### 5. Lesing

Samme native kandidatspørring som listeendepunktet, deretter fagsak per ID.

### 6. Lokal persistensvirkning

Oppdaterer fagsakstatus. For hver lagring publiseres synkront `SaksstatistikkEvent`, som kan lagre `SaksstatistikkMellomlagring`.

### 7. Kall til andre tjenester

Ingen direkte eksterne kall.

### 8. Asynkrone ettervirkninger

Spring-eventlisteneren kjøres ved publisering; ingen persistent task opprettes av denne metoden.

### 9. Retur, feil og transaksjonssynlighet

Tom HTTP 200-respons ved suksess. Service returnerer antall, men controlleren ignorerer det. Lokale endringer blir synlige ved commit.

### 10. Usikkerheter

Ingen uavklart kildekodegren.

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: Fagsak
  instances:
  - instanceRole: expiredFagsak
    identity:
      input: validated request business key
      binding: Fagsak.id or association key
    stateTransitions:
    - stateDimension: lifecycleStatus
      sourceMapping:
        fields:
        - Fagsak.status
        interpretation: 源码枚举字段表示业务生命周期
      trigger:
        branch: 第 4 节对应的成功持久化分支
        step: 1
      from:
        kind: PREDICATE
        expression: status != AVSLUTTET and expiry predicate holds
      continuity: CONSTRAINT_BASED
      to:
        kind: EXACT
        state: AVSLUTTET
      guards:
      - 第 2、4 节列出的权限、存在性、可编辑性和业务校验
      outcome: SUCCESS
      transaction:
        boundary: LOCAL_TRANSACTION
        committedBeforeHttpSuccess: true
        rollbackOnLocalFailure: true
      asyncBoundary: SYNCHRONOUS_LOCAL
      evidence: &id001
      - path: src/main/kotlin/no/nav/familie/ba/sak/internal/ForvalterController.kt
        lines: 218-238
        fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/fagsak/FagsakService.kt
        lines: 74-94
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/fagsak/FagsakRepository.kt
        lines: 23-43
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
    dataMutations: []
    observations: []
observations:
- objectType: Behandling
  instanceRole: observedBehandling
  identity:
    input: validated request and repository association
    binding: Behandling.id 或查询关联键
  reason: 本 Endpoint 对该对象只读取、校验、构造响应或关联异步后续，未确认同步本地状态转移
  evidence: *id001
sourceVerifiedPersistence:
  summary: Oppdaterer fagsakstatus. For hver lagring publiseres synkront `SaksstatistikkEvent`, som kan lagre `SaksstatistikkMellomlagring`.
  evidence: *id001
transactionFacts:
  boundary: LOCAL_TRANSACTION
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: true
  partialSuccessPossible: false
  detail: Spring-eventlisteneren kjøres ved publisering; ingen persistent task opprettes av denne metoden. Tom HTTP 200-respons ved suksess. Service returnerer antall, men controlleren ignorerer det. Lokale endringer blir synlige ved commit.
asyncContinuations:
- boundary: AFTER_HTTP_COMMIT
  facts: Spring-eventlisteneren kjøres ved publisering; ingen persistent task opprettes av denne metoden.
  endpointCommittedEffectsOnly: true
unresolvedPreStates: []
```

## POST /api/forvalter/populer-stonad-fom-tom-alle/{limit}

- **Operation ID:** `populerStønadFomTom`
- **Handler:** `ForvalterController.populerStønadFomTom`
- **Type:** `WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Finner opptil `limit` aktive, avsluttede/løpende behandlinger med andeler, manglende `stønadTom` og uten utbetalingsoppdrag, og forsøker å fylle ytelsens samlede fom/tom.

### 2. Input og validering

`limit: Int` er path-parameter uten positivitetssjekk. Azure AD uten rollevalidering.

### 3. Felles kallkjede

`BehandlingRepository.finnAktiveBehandlingerSomManglerStønadTom(limit)` → per ID `ForvalterService.oppdaterStønadFomTomForBehandling(REQUIRES_NEW)` → `TilkjentYtelseRepository.findByBehandling/save`.

### 4. Reelle grener

- Både fom/tom null, oppdrag null og andeler finnes: sett min `stønadFom` og maks `stønadTom`, returner true.
- Samme, men ingen andeler: logg og returner false.
- Alle andre tilstander: ingen endring, false.
- Per-ID-feil fanges og neste fortsetter.

### 5. Lesing

Native kandidatspørring med `LIMIT`, deretter tilkjent ytelse og andeler per behandling.

### 6. Lokal persistensvirkning

Oppdaterer `TilkjentYtelse.stønadFom/stønadTom` i separat `REQUIRES_NEW`-transaksjon per behandling.

### 7. Kall til andre tjenester

Ingen.

### 8. Asynkrone ettervirkninger

Ingen.

### 9. Retur, feil og transaksjonssynlighet

Returnerer alltid HTTP 200 «ok» etter kandidatspørringen. Per-elementfeil skjules i responsen; tidligere commits består.

### 10. Usikkerheter

Ingen uavklart gren. Databaseoppførsel ved negativ `LIMIT` avhenger av PostgreSQL og valideres ikke lokalt.

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: TilkjentYtelse
  instances:
  - instanceRole: targetTilkjentYtelse
    identity:
      input: path.limit through repository association
      binding: TilkjentYtelse.id or association key
    stateTransitions: []
    dataMutations:
    - field: TilkjentYtelse persisted fields
      change: Oppdaterer `TilkjentYtelse.stønadFom/stønadTom` i separat `REQUIRES_NEW`-transaksjon per behandling.
      reasonNotState: 源码未证明这些字段构成独立有限业务状态维度
    observations: []
observations: null
sourceVerifiedPersistence:
  summary: Oppdaterer `TilkjentYtelse.stønadFom/stønadTom` i separat `REQUIRES_NEW`-transaksjon per behandling.
  evidence:
  - path: src/main/kotlin/no/nav/familie/ba/sak/internal/ForvalterController.kt
    lines: 199-219
    fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/domene/BehandlingRepository.kt
    lines: 171-191
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/internal/ForvalterService.kt
    lines: 406-426
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/beregning/domene/TilkjentYtelseRepository.kt
    lines: 14-34
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
transactionFacts:
  boundary: LOCAL_TRANSACTION
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: true
  partialSuccessPossible: true
  detail: Ingen. Returnerer alltid HTTP 200 «ok» etter kandidatspørringen. Per-elementfeil skjules i responsen; tidligere commits består.
asyncContinuations: []
unresolvedPreStates: []
```

## POST /api/forvalter/populer-stonad-fom-tom/{behandlingId}

- **Operation ID:** `populerStønadFomTomForBehandling`
- **Handler:** `ForvalterController.populerStønadFomTomForBehandling`
- **Type:** `WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Fyller samlet stønad-fom/tom på én tilkjent ytelse fra dens tidligste/seneste andel når feltene og utbetalingsoppdraget mangler.

### 2. Input og validering

`behandlingId: Long`; Azure AD uten rollevalidering.

### 3. Felles kallkjede

Controller → `ForvalterService.oppdaterStønadFomTomForBehandling(REQUIRES_NEW)` → `TilkjentYtelseRepository.findByBehandling` → betinget `save`.

### 4. Reelle grener

Andeler + begge felt null + oppdrag null gir oppdatering/true. Tomme andeler eller andre tilstander gir false uten write.

### 5. Lesing

Leser tilkjent ytelse og dens andeler.

### 6. Lokal persistensvirkning

Kan oppdatere fom/tom i egen transaksjon.

### 7. Kall til andre tjenester

Ingen.

### 8. Asynkrone ettervirkninger

Ingen.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med boolean. Manglende ytelse/repository-feil propageres. Endring er synlig etter `REQUIRES_NEW`-commit.

### 10. Usikkerheter

Ingen.

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: TilkjentYtelse
  instances:
  - instanceRole: targetTilkjentYtelse
    identity:
      input: path.behandlingId through repository association
      binding: TilkjentYtelse.id or association key
    stateTransitions: []
    dataMutations:
    - field: TilkjentYtelse persisted fields
      change: Kan oppdatere fom/tom i egen transaksjon.
      reasonNotState: 源码未证明这些字段构成独立有限业务状态维度
    observations: []
observations: null
sourceVerifiedPersistence:
  summary: Kan oppdatere fom/tom i egen transaksjon.
  evidence:
  - path: src/main/kotlin/no/nav/familie/ba/sak/internal/ForvalterController.kt
    lines: 194-214
    fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
  - path: src/main/kotlin/no/nav/familie/ba/sak/internal/ForvalterService.kt
    lines: 406-426
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/beregning/domene/TilkjentYtelseRepository.kt
    lines: 14-34
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
transactionFacts:
  boundary: LOCAL_TRANSACTION
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: true
  partialSuccessPossible: false
  detail: Ingen. HTTP 200 med boolean. Manglende ytelse/repository-feil propageres. Endring er synlig etter `REQUIRES_NEW`-commit.
asyncContinuations: []
unresolvedPreStates: []
```

## POST /api/forvalter/sendKorrigertUtbetalingsoppdragForBehandling/{behandlingId}/{versjon}

- **Operation ID:** `sendKorrigertUtbetalingsoppdragForBehandling`
- **Handler:** `ForvalterController.sendKorrigertUtbetalingsoppdragForBehandling`
- **Type:** `WRITE_CROSS_SERVICE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Rekonstruerer og sender korrigerte opphørsperioder for én aktiv behandling på nytt til økonomi med angitt versjon, og lagrer korrigert oppdrag lokalt.

### 2. Input og validering

`behandlingId: Long`, `versjon: Int`; ingen intervallvalidering. Azure AD uten rollevalidering. Inaktiv behandling avvises.

### 3. Felles kallkjede

`ForvalterService.lagKorrigertUtbetalingsoppdragOgIverksettMotØkonomi(REQUIRES_NEW)` → tilkjent ytelse → opphørsvalidering → samsvarskontroll av feil/korrigerte perioder → `ØkonomiKlient.iverksettOppdragPåNytt` → `BeregningService.oppdaterTilkjentYtelseMedUtbetalingsoppdrag`.

### 4. Reelle grener

Sender bare når opphør er feil, nytt oppdrag finnes og korrigerte perioder matcher feilperiodene én-til-én på periode-ID. Ellers kastes exception. Controlleren fanger alle feil og legger behandling/melding i `harFeil`.

### 5. Lesing

Leser tilkjent ytelse, nye og tidligere iverksatte andeler/behandlinger og migreringsdato.

### 6. Lokal persistensvirkning

Ved ekstern suksess lagres korrigert utbetalingsoppdrag på tilkjent ytelse i `REQUIRES_NEW`-transaksjonen.

### 7. Kall til andre tjenester

POST `${FAMILIE_OPPDRAG_API_URL}/oppdragPaaNytt/{versjon}`.

### 8. Asynkrone ettervirkninger

Ingen task.

### 9. Retur, feil og transaksjonssynlighet

Alltid HTTP 200 med enten ID i `iverksattOk` eller `(ID, melding)` i `harFeil`. Ekstern suksess før lokal lagrings-/commitfeil kan gi varig økonomieffekt samtidig som responsen rapporterer feil.

### 10. Usikkerheter

Ingen uavklart lokal gren; ekstern idempotens for oppdrag/versjon ligger hos familie-oppdrag.

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: Behandling
  instances:
  - instanceRole: targetBehandling
    identity:
      input: path.behandlingId
      binding: Behandling.id
    stateTransitions: []
    dataMutations:
    - field: Behandling persisted fields
      change: Ved ekstern suksess lagres korrigert utbetalingsoppdrag på tilkjent ytelse i `REQUIRES_NEW`-transaksjonen.
      reasonNotState: 源码未证明这些字段构成独立有限业务状态维度
    observations: []
observations: null
sourceVerifiedPersistence:
  summary: Ved ekstern suksess lagres korrigert utbetalingsoppdrag på tilkjent ytelse i `REQUIRES_NEW`-transaksjonen.
  evidence:
  - path: src/main/kotlin/no/nav/familie/ba/sak/internal/ForvalterController.kt
    lines: 171-191
    fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
  - path: src/main/kotlin/no/nav/familie/ba/sak/internal/ForvalterService.kt
    lines: 211-231
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/økonomi/ØkonomiKlient.kt
    lines: 42-62
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/beregning/BeregningService.kt
    lines: 231-251
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
transactionFacts:
  boundary: LOCAL_TRANSACTION
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: true
  partialSuccessPossible: false
  detail: Ingen task. Alltid HTTP 200 med enten ID i `iverksattOk` eller `(ID, melding)` i `harFeil`. Ekstern suksess før lokal lagrings-/commitfeil kan gi varig økonomieffekt samtidig som responsen rapporterer feil.
asyncContinuations: []
unresolvedPreStates: []
```

## POST /api/forvalter/sendKorrigertUtbetalingsoppdragForBehandlinger

- **Operation ID:** `sendKorrigertUtbetalingsoppdragForBehandlinger`
- **Handler:** `ForvalterController.sendKorrigertUtbetalingsoppdragForBehandlinger`
- **Type:** `WRITE_CROSS_SERVICE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Utfører samme korrigerte resend for en liste behandlinger, med standardversjon 1 og samlet suksess-/feilresultat.

### 2. Input og validering

Body `List<Long>` uten validering/duplikatfjerning; Azure AD uten rollevalidering.

### 3. Felles kallkjede

Sekvensiell løkke → samme `REQUIRES_NEW` servicekjede som enkeltendepunktet → familie-oppdrag → lokal lagring.

### 4. Reelle grener

Hver ID klassifiseres som vellykket eller feil. Duplikate ID-er kan kalles flere ganger, mens retursettene dedupliserer identiske elementer. En feil stopper ikke senere elementer.

### 5. Lesing

Per ID samme tilkjent-ytelse-, andel-, behandling- og migreringslesinger som enkeltendepunktet.

### 6. Lokal persistensvirkning

Korrigert oppdrag lagres per vellykket ID i separate transaksjoner; ingen samlet rollback.

### 7. Kall til andre tjenester

POST `/oppdragPaaNytt/1` per behandling som består valideringen.

### 8. Asynkrone ettervirkninger

Ingen.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med `iverksattOk` og `harFeil`. Delvis suksess og ekstern/lokal divergens ved sen commitfeil er mulig.

### 10. Usikkerheter

Ingen uavklart lokal kontrollflyt.

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: Behandling
  instances:
  - instanceRole: targetBehandling
    identity:
      input: validated request business key
      binding: Behandling.id or association key
    stateTransitions: []
    dataMutations:
    - field: Behandling persisted fields
      change: Korrigert oppdrag lagres per vellykket ID i separate transaksjoner; ingen samlet rollback.
      reasonNotState: 源码未证明这些字段构成独立有限业务状态维度
    observations: []
observations: null
sourceVerifiedPersistence:
  summary: Korrigert oppdrag lagres per vellykket ID i separate transaksjoner; ingen samlet rollback.
  evidence:
  - path: src/main/kotlin/no/nav/familie/ba/sak/internal/ForvalterController.kt
    lines: 150-170
    fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
transactionFacts:
  boundary: LOCAL_TRANSACTION
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: true
  partialSuccessPossible: true
  detail: Ingen. HTTP 200 med `iverksattOk` og `harFeil`. Delvis suksess og ekstern/lokal divergens ved sen commitfeil er mulig.
asyncContinuations: []
unresolvedPreStates: []
```

## POST /api/forvalter/sjekkOmTilkjentYtelseForBehandlingHarUkorrektOpphørsdato

- **Operation ID:** `sjekkOmTilkjentYtelseForBehandlingHarUkorrektOpphørsdato`
- **Handler:** `ForvalterController.sjekkOmTilkjentYtelseForBehandlingHarUkorrektOpphørsdato`
- **Type:** `READ_ONLY`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Validerer opphørsdatoene i lagrede utbetalingsoppdrag for eksplisitt angitte behandlinger og returnerer bare dem som ikke kan bekreftes korrekte.

### 2. Input og validering

Body `List<Long>` uten `@Valid`; Azure AD uten rollevalidering.

### 3. Felles kallkjede

Fold over ID-er → `TilkjentYtelseRepository.findByBehandling` → `validerOpphørsdatoIUtbetalingsoppdrag` → andeler/tidligere behandling/migreringsdato → resultatsett.

### 4. Reelle grener

Korrekt eller manglende oppdrag utelates. Avvik legges til. Interne valideringsexceptions fanges og representeres som ukorrekt uten korrigeringsdetaljer. Feil før den private catchen, som manglende tilkjent ytelse, avbryter hele requesten.

### 5. Lesing

Leser tilkjent ytelse, andeler, tidligere iverksatte behandlinger og migreringsinformasjon.

### 6. Lokal persistensvirkning

Ingen.

### 7. Kall til andre tjenester

Ingen.

### 8. Asynkrone ettervirkninger

Ingen.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med ID-er og valideringsobjekter for avvik. Sekvensielle repository-lesinger har ikke felles eksplisitt snapshot.

### 10. Usikkerheter

Ingen uavklart gren; responsen skiller ikke sikkert mellom beregnet avvik og fanget teknisk valideringsfeil.

## POST /api/forvalter/start-manuell-restart-av-smaabarnstillegg-jobb/skalOppretteOppgaver/{skalOppretteOppgaver}

- **Operation ID:** `triggManuellStartAvSmåbarnstillegg`
- **Handler:** `ForvalterController.triggManuellStartAvSmåbarnstillegg`
- **Type:** `ASYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Kjører manuelt søket etter fagsaker der småbarnstillegg starter igjen inneværende måned og oppretter eventuelt VurderLivshendelse-task for siste iverksatte behandling.

### 2. Input og validering

Påkrevd boolean path-parameter `skalOppretteOppgaver`; deklarert default `true` brukes ikke når path-segmentet mangler. Mappingen krever JSON content type selv om ingen body brukes. Azure AD uten rollevalidering.

### 3. Felles kallkjede

`RestartAvSmåbarnstilleggService.finn...` → partitionerte iverksatte/løpende behandlinger → `FagsakRepository.finnAlleFagsakerMedOppstartSmåbarnstilleggIMåned` → migrerings-/andel-/vedtak-/begrunnelsesfiltre → siste iverksatte behandling → eventuelt `OpprettTaskService.opprettOppgaveTask`.

### 4. Reelle grener

- Filtrerer bort migrering fra forrige måned og perioder allerede begrunnet med `INNVILGET_SMÅBARNSTILLEGG`.
- Når siste sats starter denne måneden, filtreres også saker med småbarnstillegg forrige måned.
- Manglende siste iverksatte behandling gir ingen task.
- `skalOppretteOppgaver=false` er dry-run med logging; `true` lagrer task.

### 5. Lesing

Leser fagsaker/behandlinger, migreringsinfo, tilkjente andeler, aktive vedtak, vedtaksperioder og begrunnelser.

### 6. Lokal persistensvirkning

Ved `true` lagres `OpprettOppgaveTask` per treff med type `VurderLivshendelse`, dagens frist og forklarende tekst. Ingen ytre samlet transaksjon; tidligere tasks består ved senere feil.

### 7. Kall til andre tjenester

Ingen synkrone eksterne kall. Tasken vil senere bruke Oppgave-integrasjonen for å opprette oppgaven.

### 8. Asynkrone ettervirkninger

Persistente `OpprettOppgaveTask` behandles senere og kan opprette GOSYS-oppgave samt lokal `DbOppgave`. Dry-run oppretter ingen task.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 «OK» etter fullført søk/tasklagring. Ufanget repository-/taskfeil propageres. Uten samlet transaksjon kan delvis taskopprettelse være synlig.

### 10. Usikkerheter

Ingen uavklart kildekodegren. Treffmengden avhenger av inneværende måned og satsdata ved runtime.
