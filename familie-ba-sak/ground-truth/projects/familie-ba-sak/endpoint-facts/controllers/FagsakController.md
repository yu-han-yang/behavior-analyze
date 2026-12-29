# FagsakController

## GET /api/fagsaker/{fagsakId}/har-apen-tilbakekreving

- **Operation ID:** `harÅpenTilbakekreving`
- **Handler:** `FagsakController.harÅpenTilbakekreving`
- **Type:** `SYNC_READ`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Spør familie-tilbake om den angitte BA-fagsaken har en åpen tilbakekrevingsbehandling.

### 2. Input og validering

Tar `fagsakId` som path-parameter. Controlleren har Azure-beskyttelse, men metoden gjør verken eksplisitt fagsakstilgangs-, rolle- eller eksistensvalidering lokalt.

### 3. Felles kallkjede

Controller → `TilbakekrevingService.søkerHarÅpenTilbakekreving` → `TilbakekrevingKlient.harÅpenTilbakekrevingsbehandling` → GET mot familie-tilbake.

### 4. Reelle grener

Ingen lokal domenegren; klientens `FinnesBehandlingsresponsDto.finnesÅpenBehandling` returneres direkte som boolsk verdi.

### 5. Lesing

Ingen lokal database leses. Opplysningen leses fra familie-tilbake for fagsystem BA og ekstern fagsak-ID.

### 6. Lokal persistensvirkning

Ingen.

### 7. Kall til andre tjenester

GET `${familieTilbakeUri}/fagsystem/BA/fagsak/{fagsakId}/finnesApenBehandling/v1` via felles eksternkall-håndtering.

### 8. Asynkrone ettervirkninger

Ingen kildebekreftede.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med `Ressurs.success(Boolean)`. Ekstern klient-/HTTP-feil propageres gjennom klientens felles feilmekanisme. Ingen lokal transaksjon eller lokal tilstandsendring.

### 10. Usikkerheter

Ingen uavklart kontrollflyt; familie-tilbakes interne leseregler ligger utenfor dette repositoriet.

## POST /api/fagsaker

- **Operation ID:** `hentEllerOpprettFagsak`
- **Handler:** `FagsakController.hentEllerOpprettFagsak`
- **Type:** `SYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Henter eksisterende, ikke-arkivert fagsak for personen og typen, eller oppretter en ny fagsak. For institusjonssak inngår organisasjonsnummer i oppslaget og en lokal institusjonsrad kan opprettes.

### 2. Input og validering

`FagsakRequest(personIdent, fagsakType?, institusjon?)`; null type blir `NORMAL`. Krever persontilgang med audit-event `CREATE` og minst `SAKSBEHANDLER`. `INSTITUSJON` krever `institusjon.orgNummer`, ellers kastes `FunksjonellFeil`. Ingen Bean Validation på ident, orgnummer eller TSS-ID.

### 3. Felles kallkjede

Tilgang/rolle → `FagsakService.hentEllerOpprettFagsak` (`@Transactional`) → `PersonidentService.hentOgLagreAktør(..., true)` → repositoryoppslag → ved behov institusjon saveAndFlush → `FagsakRepository.save` → synkront saksstatistikk-event → `SkyggesakRepository.save` → bygg minimal fagsak med behandlinger, vedtak, løpende tema/perioder og familie-tilbake-data.

### 4. Reelle grener

For `INSTITUSJON` søkes aktiv, ikke-arkivert sak på aktør og orgnummer; andre typer søkes på aktør/type. Treff returneres uten ny fagsak/skyggesak. Ved manglende treff opprettes sak; institusjonsgrenen kobler en eksisterende eller ny `Institusjon`. PDL-oppslag skjer bare når ident/aktør ikke finnes lokalt. Responsbyggingen har egne grener for aktiv/sist vedtatt behandling og institusjonsnavn.

### 5. Lesing

Leser personident/aktør, eventuell institusjon og fagsak, behandlinger og siste vedtak, behandlingstema, vedtaksperioder og migreringsdato. Minimalresponsen henter også tilbakekrevingsbehandlinger fra familie-tilbake; institusjonsrespons henter organisasjonsnavn eksternt.

### 6. Lokal persistensvirkning

Ved behov lagres aktør/personident, institusjon, ny `Fagsak`, saksstatistikk-mellomlagring og en `Skyggesak`-rad uten sendt-tidspunkt. Eksisterende fagsak gir ingen slik skriving. Oppretting øker en prosesslokal Micrometer-teller.

### 7. Kall til andre tjenester

PDL kan kalles ved ukjent ident; tilgang kan bruke familie-integrasjoner. Responsbygging kaller familie-tilbake, og for institusjonssak organisasjonstjenesten. Ingen ekstern skyggesak opprettes i request-tråden.

### 8. Asynkrone ettervirkninger

`SkyggesakScheduler` plukker usendte rader hvert minutt på leader, POST-er skyggesak via integrasjonstjenesten og setter `sendtTidspunkt`; feil logges og raden blir liggende for nytt forsøk. Sendte rader eldre enn 14 dager slettes av daglig jobb.

### 9. Retur, feil og transaksjonssynlighet

HTTP 201 med `Ressurs<RestMinimalFagsak>`; controllerens `runCatching` kaster feil videre. Service-metoden er transaksjonell, så lokale writes og den synkrone eventlistenerens mellomlagring deltar i request-transaksjonen. Eksterne lesekall under responsbygging skjer før commit; feil ruller den lokale opprettingen tilbake, men eksterne sideeffekter kan ikke rulles tilbake. Pessimistisk force-increment brukes på fagsak-save.

### 10. Usikkerheter

Det er ikke kildebekreftet i dette repositoriet om eksterne tilgangs-/PDL-/familie-tilbake-kall er idempotente; den lokale kontrollflyten er avklart.

### 11. 对象状态事实

```yaml
objectStateFacts:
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
      evidence: &id001
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/fagsak/FagsakController.kt
        lines: 47-67
        fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/fagsak/FagsakService.kt
        lines: 84-104
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/personident/PersonidentService.kt
        lines: 87-107
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/fagsak/FagsakRepository.kt
        lines: 23-43
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
    dataMutations: []
    observations: []
- objectType: Institusjon
  instances:
  - instanceRole: newInstitusjon
    identity:
      input: generated id from repository save
      binding: Institusjon.id
    stateTransitions:
    - stateDimension: persistenceLifecycle
      sourceMapping:
        fields:
        - repository existence for Institusjon.id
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
- objectType: Skyggesak
  instances:
  - instanceRole: newSkyggesak
    identity:
      input: generated id from repository save
      binding: Skyggesak.id
    stateTransitions:
    - stateDimension: deliveryLifecycle
      sourceMapping:
        fields:
        - Skyggesak persisted fields
        interpretation: 由源码 guard、实体字段和 repository 写入共同确定
      trigger:
        branch: 第 4 节对应的成功持久化分支
        step: 1
      from:
        kind: EXACT
        state: NON_EXISTENT
      to:
        kind: EXACT
        state: PENDING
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
  summary: Ved behov lagres aktør/personident, institusjon, ny `Fagsak`, saksstatistikk-mellomlagring og en `Skyggesak`-rad uten sendt-tidspunkt. Eksisterende fagsak gir ingen slik skriving. Oppretting øker en prosesslokal Micrometer-teller.
  evidence: *id001
transactionFacts:
  boundary: LOCAL_TRANSACTION
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: true
  partialSuccessPossible: true
  detail: '`SkyggesakScheduler` plukker usendte rader hvert minutt på leader, POST-er skyggesak via integrasjonstjenesten og setter `sendtTidspunkt`; feil logges og raden blir liggende for nytt forsøk. Sendte rader eldre enn 14 dager slettes av daglig jobb. HTTP 201 med `Ressurs<RestMinimalFagsak>`; controllerens `runCatching` kaster feil videre. Service-metoden er transaksjonell, så lokale writes og den synkrone eventlistenerens mellomlagring deltar i request-transaksjonen. Eksterne lesekall under responsbygging skjer før commit; feil ruller den lokale opprettingen tilbake, men eksterne sideeffekter kan ikke rulles tilbake. Pessimistisk force-increment brukes på fagsak-save.'
asyncContinuations:
- boundary: AFTER_HTTP_COMMIT
  facts: '`SkyggesakScheduler` plukker usendte rader hvert minutt på leader, POST-er skyggesak via integrasjonstjenesten og setter `sendtTidspunkt`; feil logges og raden blir liggende for nytt forsøk. Sendte rader eldre enn 14 dager slettes av daglig jobb.'
  endpointCommittedEffectsOnly: true
unresolvedPreStates: []
```

## GET /api/fagsaker/minimal/{fagsakId}

- **Operation ID:** `hentMinimalFagsak`
- **Handler:** `FagsakController.hentMinimalFagsak`
- **Type:** `SYNC_READ`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Returnerer en komprimert fagsakvisning med basisdata, visningsbehandlinger, tilbakekrevingsbehandlinger og migreringsdato.

### 2. Input og validering

Tar `fagsakId`; krever fagsakstilgang med audit-event `ACCESS`. `hentPåFagsakId` avviser manglende eller arkivert fagsak med `FunksjonellFeil`.

### 3. Felles kallkjede

Tilgang → `FagsakService.hentRestMinimalFagsak` → `lagRestBaseFagsak` → repository/serviceoppslag → familie-tilbake → map lokale behandlinger og vedtaksdatoer → migreringsdato → `RestMinimalFagsak`.

### 4. Reelle grener

`underBehandling` avhenger av aktiv behandling, status og steg. Utbetalingsperioder leses bare når sist vedtatt behandling finnes. Institusjonsnavn hentes bare for institusjonstilknyttet sak. Manglende behandlinger/tilbakekrevinger gir tomme lister etter underliggende tjenester.

### 5. Lesing

Leser fagsak/aktør/institusjon, aktiv og sist vedtatt behandling, vedtaksperioder, løpende kategori/underkategori, alle behandlinger og deres vedtaksdatoer samt migreringsdato.

### 6. Lokal persistensvirkning

Ingen eksplisitt skriving.

### 7. Kall til andre tjenester

Familie-tilbake for tilbakekrevingsbehandlinger; organisasjonstjenesten når fagsaken har institusjon; tilgangskontroll kan bruke familie-integrasjoner.

### 8. Asynkrone ettervirkninger

Ingen.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med suksessressurs. Manglende fagsak og underliggende repository-/klientfeil propageres. Ingen samlet `@Transactional`; dette er en sammensatt lesing og kan observere endringer mellom enkeltoppslag.

### 10. Usikkerheter

Ingen uavklart kontrollflyt; lesekonsistens utover repositorykallenes standardgrenser er ikke garantert i koden.

## POST /api/fagsaker/hent-fagsak-paa-person

- **Operation ID:** `hentMinimalFagsakForPerson`
- **Handler:** `FagsakController.hentMinimalFagsakForPerson`
- **Type:** `SYNC_READ`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Finner én ikke-arkivert fagsak for en person og valgt type og returnerer minimalvisningen, primært brukt ved manuell journalføring.

### 2. Input og validering

`RestHentFagsakForPerson(personIdent, fagsakType= NORMAL)`. Krever persontilgang `ACCESS`; ingen eksplisitt behandlerrolle eller Bean Validation. Identen må kunne løses til aktør med aktiv personident.

### 3. Felles kallkjede

Persontilgang → `PersonidentService.hentAktør` → `FagsakRepository.finnFagsakForAktør` → ved treff samme minimale responskjede som `/minimal/{fagsakId}`.

### 4. Reelle grener

Treff gir suksessressurs. Manglende fagsak gir `Ressurs.failure("Fant ikke fagsak på person")` med HTTP 200. Ukjent lokal ident kan utløse PDL-oppslag; `lagre=false` gjør en ny aktør transient.

### 5. Lesing

Leser aktør/personident og fagsak; ved treff leses alle data og eksterne kilder som inngår i minimalvisningen.

### 6. Lokal persistensvirkning

Ingen tilsiktet skriving; `hentAktør` bruker `lagre=false` når identen ikke finnes lokalt.

### 7. Kall til andre tjenester

PDL kan kalles for identoppløsning; ved treff familie-tilbake og eventuelt organisasjonstjenesten. Tilgang kan bruke familie-integrasjoner.

### 8. Asynkrone ettervirkninger

Ingen.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med suksess- eller failure-`Ressurs`. Kastede feil fanges og sendes videre som `illegalState("Ukjent feil ved henting data for manuell journalføring.", cause)`. Ingen samlet transaksjon; sammensatt lesing kan se mellomliggende endringer.

### 10. Usikkerheter

Ingen uavklart kontrollflyt.

## POST /api/fagsaker/hent-fagsaker-paa-person

- **Operation ID:** `hentMinimalFagsakerForPerson`
- **Handler:** `FagsakController.hentMinimalFagsakerForPerson`
- **Type:** `SYNC_READ`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Finner alle ikke-arkiverte fagsaker for en person innenfor et sett av fagsaktyper og returnerer minimalvisning for hver.

### 2. Input og validering

`RestHentFagsakerForPerson(personIdent, fagsakTyper=alle enumverdier)`. Krever persontilgang `ACCESS`; ingen eksplisitt rolle, Bean Validation eller kontroll for tom typeliste.

### 3. Felles kallkjede

Persontilgang → `PersonidentService.hentAktør` → `FagsakRepository.finnFagsakerForAktør` → filtrering på requestens typer → `lagRestMinimalFagsaker` for hvert treff.

### 4. Reelle grener

Minst ett treff gir suksessliste. Ingen treff, inkludert tom typeliste, gir `Ressurs.failure("Fant ikke fagsaker på person")` med HTTP 200. Hver sak bygger respons uavhengig og kan ha/ikke ha aktiv behandling, vedtak eller institusjon.

### 5. Lesing

Leser aktør/personident, personens fagsaker og for hvert treff hele minimalvisningens lokale og eksterne datagrunnlag.

### 6. Lokal persistensvirkning

Ingen tilsiktet skriving; identoppløsning lagrer ikke nye aktører.

### 7. Kall til andre tjenester

PDL kan brukes ved ukjent ident. For hvert treff kalles familie-tilbake og eventuelt organisasjonstjenesten; tilgang kan bruke familie-integrasjoner.

### 8. Asynkrone ettervirkninger

Ingen.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med suksess- eller failure-`Ressurs`. Kastede feil konverteres til `illegalState` med meldingen for manuell journalføring. Ingen samlet lesetransaksjon; delvis bygd liste returneres ikke dersom et senere oppslag feiler.

### 10. Usikkerheter

Ingen uavklart kontrollflyt.

## GET /api/fagsaker/{fagsakId}

- **Operation ID:** `hentRestFagsak`
- **Handler:** `FagsakController.hentRestFagsak`
- **Type:** `SYNC_READ`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Returnerer full fagsakvisning med basisdata, alle utvidede behandlinger og tilbakekrevingsbehandlinger.

### 2. Input og validering

Tar `fagsakId`; krever fagsakstilgang `ACCESS`. Manglende eller arkivert fagsak avvises av `hentPåFagsakId`.

### 3. Felles kallkjede

Tilgang → `FagsakService.hentRestFagsak` → `lagRestBaseFagsak` → familie-tilbake → hent alle lokale behandlinger → `UtvidetBehandlingService.lagRestUtvidetBehandling` per behandling → `RestFagsak`.

### 4. Reelle grener

Basisdata følger samme aktiv-/vedtatt-/institusjonsgrener som minimalvisningen. Null behandlinger gir tom utvidet liste. Feil i én utvidet behandling avbryter hele responsen.

### 5. Lesing

Leser fagsakens basis-, behandling-, steg-, resultat-, vilkårs-, beregnings-, vedtaks- og øvrige data som utvidet behandlingsmapping krever, samt tilbakekrevingsdata.

### 6. Lokal persistensvirkning

Ingen eksplisitt skriving.

### 7. Kall til andre tjenester

Familie-tilbake, eventuelt organisasjonstjenesten og eventuell ekstern tilgangskontroll. Utvidet behandlingsmapping kan også gjøre de eksterne lesekallene som er implementert i dens underliggende tjenester.

### 8. Asynkrone ettervirkninger

Ingen.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med `Ressurs<RestFagsak>`. Feil propageres. Ingen samlet `@Transactional`; den store sammensatte responsen er ikke et kildebekreftet database-snapshot.

### 10. Usikkerheter

Alle direkte kontrollgrener er avklart; den eksakte mengden lazy-loadede relasjoner bestemmes av JPA-runtime og mappingene.

## POST /api/fagsaker/sok/fagsakdeltagere

- **Operation ID:** `oppgiFagsakdeltagere`
- **Handler:** `FagsakController.oppgiFagsakdeltagere`
- **Type:** `SYNC_READ`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Returnerer fagsaker hvor den oppgitte personen er søker på normal sak og hvor eksplisitt oppgitte barn har fagsaker; resultatet merkes med FORELDER/BARN.

### 2. Input og validering

`RestSøkParam(personIdent, barnasIdenter=[])`. Azure-beskyttelse finnes på controlleren, men metoden gjør ingen eksplisitt person-/fagsakstilgang, rolle- eller relasjonsvalidering. Alle identer må kunne løses til aktører med aktiv ident.

### 3. Felles kallkjede

`PersonidentService.hentAktør` for søker → `hentAktørIder` for barn → `FagsakService.oppgiFagsakdeltagere` → normal fagsak for søker + alle ikke-arkiverte fagsaker for hvert oppgitt barn → map til deltakerrespons.

### 4. Reelle grener

Søker tas bare med dersom en `NORMAL`-fagsak finnes. Hvert barn kan gi null, én eller flere fagsaker; duplikate fagsaker per barn fjernes med `toSet`, men duplikate barn i requesten kan fortsatt gi duplikate responsobjekter. Tom barneliste er tillatt.

### 5. Lesing

Leser ident/aktør og ikke-arkiverte fagsaker fra lokale repositories.

### 6. Lokal persistensvirkning

Ingen tilsiktet skriving; identoppløsningen bruker `lagre=false`.

### 7. Kall til andre tjenester

PDL kan kalles for hver ukjent ident. Ingen eksplisitt tilgangsklient eller annen ekstern tjeneste brukes av metoden.

### 8. Asynkrone ettervirkninger

Ingen.

### 9. Retur, feil og transaksjonssynlighet

Ved suksess HTTP 200 med liste. Feil blir en failure-`Ressurs`; HTTP-status er `Feil.httpStatus` for `Feil`, men ellers bevisst HTTP 200. Ingen samlet transaksjon; flere repositorylesninger kan se ulikt tidspunkt.

### 10. Usikkerheter

Ingen uavklart kontrollflyt. At oppgitte barn faktisk er barn av søker valideres ikke i denne kjeden.

## GET /api/fagsaker/{fagsakId}/opprett-tilbakekreving

- **Operation ID:** `opprettTilbakekrevingsbehandling`
- **Handler:** `FagsakController.opprettTilbakekrevingsbehandling`
- **Type:** `SYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Ber familie-tilbake om å opprette en manuell tilbakekrevingsbehandling for fagsaken, men bare når familie-tilbake tillater det og kravgrunnlagsreferansen peker på en lokalt avsluttet behandling.

### 2. Input og validering

Tar `fagsakId`; krever minst `SAKSBEHANDLER`. Det gjøres ingen eksplisitt fagsakstilgang. Familie-tilbake validerer om oppretting er mulig; returnert kravgrunnlagsreferanse må kunne parses som lokal behandlings-ID, finnes og ha status `AVSLUTTET`.

### 3. Felles kallkjede

Rolle → `TilbakekrevingService.opprettTilbakekrevingsbehandlingManuelt` → GET kan-opprettes fra familie-tilbake → eventuell lokal behandlingslesing → POST manuell task til familie-tilbake.

### 4. Reelle grener

`kanBehandlingOpprettes=false` gir funksjonell failure med ekstern melding. Manglende/ikke-numerisk referanse, manglende behandling eller ikke-avsluttet behandling gir teknisk funksjonell failure. Gyldig avsluttet behandling utløser ekstern oppretting. `hent`-feil ved numerisk, ukjent ID kan kastes før failure-grenen nås.

### 5. Lesing

Leser familie-tilbakes tillatelsesrespons og deretter lokal behandling med ID fra `kravgrunnlagsreferanse`.

### 6. Lokal persistensvirkning

Ingen.

### 7. Kall til andre tjenester

GET `${familieTilbakeUri}/ytelsestype/BARNETRYGD/fagsak/{fagsakId}/kanBehandlingOpprettesManuelt/v1`; ved godkjent lokal kontroll POST `${familieTilbakeUri}/behandling/manuelt/task/v1` med ekstern fagsak-ID, ytelsestype og ekstern behandlings-ID.

### 8. Asynkrone ettervirkninger

POST-en oppretter uttrykkelig en task hos familie-tilbake; videre behandling av tasken skjer utenfor dette repositoriet.

### 9. Retur, feil og transaksjonssynlighet

Returnerer `Ressurs.success("Tilbakekreving opprettet")` eller funksjonell failure; kastede klient-/parse-/repositoryfeil propageres. Ingen lokal transaksjon eller write. Ekstern task kan være opprettet selv om svarhåndtering senere feiler, og kan ikke rulles tilbake lokalt.

### 10. Usikkerheter

Familie-tilbakes task-idempotens og videre persistens er ikke synlig i dette repositoriet.

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: TilbakekrevingTask
  instances:
  - instanceRole: targetTilbakekrevingTask
    identity:
      input: generated task id; payload/properties carry correlation
      binding: TilbakekrevingTask.id and payload/properties
    stateTransitions:
    - stateDimension: executionLifecycle
      sourceMapping:
        fields:
        - TilbakekrevingTask.id
        - TilbakekrevingTask.type
        - TilbakekrevingTask.triggerTid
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
        boundary: EXTERNAL_SYSTEM
        committedBeforeHttpSuccess: true
        rollbackOnLocalFailure: false
      asyncBoundary: TASK_SCHEDULED_ONLY
      evidence: &id001
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/fagsak/FagsakController.kt
        lines: 203-223
        fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/tilbakekreving/TilbakekrevingService.kt
        lines: 205-225
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
    dataMutations: []
    observations: []
observations:
- objectType: Fagsak
  instanceRole: observedFagsak
  identity:
    input: path.fagsakId
    binding: Fagsak.id 或查询关联键
  reason: 本 Endpoint 对该对象只读取、校验、构造响应或关联异步后续，未确认同步本地状态转移
  evidence: *id001
sourceVerifiedPersistence:
  summary: Ingen.
  evidence: *id001
transactionFacts:
  boundary: READ_ONLY_OR_EXTERNAL_BOUNDARY
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: false
  partialSuccessPossible: true
  detail: POST-en oppretter uttrykkelig en task hos familie-tilbake; videre behandling av tasken skjer utenfor dette repositoriet. Returnerer `Ressurs.success("Tilbakekreving opprettet")` eller funksjonell failure; kastede klient-/parse-/repositoryfeil propageres. Ingen lokal transaksjon eller write. Ekstern task kan være opprettet selv om svarhåndtering senere feiler, og kan ikke rulles tilbake lokalt.
asyncContinuations:
- boundary: AFTER_HTTP_COMMIT
  facts: POST-en oppretter uttrykkelig en task hos familie-tilbake; videre behandling av tasken skjer utenfor dette repositoriet.
  endpointCommittedEffectsOnly: true
unresolvedPreStates: []
```

## POST /api/fagsaker/sok

- **Operation ID:** `søkFagsak`
- **Handler:** `FagsakController.søkFagsak`
- **Type:** `SYNC_READ`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Søker bredt etter fagsakdeltakelse for en person: egne fagsaker, aktive ikke-arkiverte behandlinger der personen finnes i persongrunnlaget, og for barn også foreldre fra PDL, med maskering ved manglende tilgang.

### 2. Input og validering

Bruker `RestSøkParam.personIdent`; `barnasIdenter` ignoreres. Azure-beskyttet controller, men ingen eksplisitt metodekall for tilgang eller rolle. Identen må kunne løses; tjenesten prøver selv maskert tilgangsoppslag før persondata hentes.

### 3. Felles kallkjede

`FagsakService.hentFagsakDeltager` → `PersonidentService.hentAktør` → tilgangsmaskering → PDL person/relasjoner/registerinfo → lokale person-/grunnlag-/behandling-/fagsakoppslag → eventuelle foreldreoppslag/maskering → deltakerliste.

### 4. Reelle grener

Hvis søkepersonen er skjermet for brukeren, returneres kun ett maskert objekt. PDL 404 eller melding med «Fant ikke person» gir tom liste; andre feil kastes. Personen klassifiseres som barn ved alder under 18. Egne fagsaker legges til, eller ett objekt uten fagsak. For barn suppleres mor/far/medmor, maskert eller med PDL-navn, og hver forelders fagsaker; duplikater undertrykkes delvis etter ident/fagsak.

### 5. Lesing

Leser aktør/ident, lokal person og aktivt persongrunnlag, aktive behandlinger, ikke-arkiverte fagsaker og relaterte fagsaker.

### 6. Lokal persistensvirkning

Ingen tilsiktet skriving; identoppløsning bruker `lagre=false`.

### 7. Kall til andre tjenester

PDL for ident, personinfo, relasjoner og eventuelle foreldre. Familie-integrasjonens tilgangstjeneste brukes for maskert personinfo ved manglende tilgang.

### 8. Asynkrone ettervirkninger

Ingen.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med `Ressurs.success(list)`, også når listen er tom. Ikke-404-feil propageres; enkelte foreldre-PDL-feil pakkes i `IllegalStateException`. Ingen samlet transaksjon, så resultatet bygges fra flere lokale/eksterne lesetidspunkt.

### 10. Usikkerheter

Ingen uavklart lokal gren. Den eksterne tilgangstjenestens kriterier for maskering ligger utenfor repositoriet.

## POST /api/fagsaker/sok/fagsaker-hvor-person-er-deltaker

- **Operation ID:** `søkFagsakerHvorPersonErSøkerEllerMottarOrdinærBarnetrygd`
- **Handler:** `FagsakController.søkFagsakerHvorPersonErSøkerEllerMottarOrdinærBarnetrygd`
- **Type:** `SYNC_READ`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Returnerer fagsaker der personen enten er søker på en løpende fagsak eller mottar en løpende andel ordinær barnetrygd i sakens siste vedtatte behandling.

### 2. Input og validering

`RestSøkFagsakRequest(personIdent)`. Krever persontilgang `ACCESS`; ingen eksplisitt rolle eller Bean Validation. Identen må kunne løses til aktør med aktiv ident.

### 3. Felles kallkjede

Tilgang → `PersonidentService.hentAktør` → lokale løpende fagsaker for aktør + `AndelTilkjentYtelseRepository.finnAndelerTilkjentYtelseForAktør` → filtrer ordinær/løpende → behandlinger → behold bare siste vedtatte per fagsak → union/distinct → map fagsak-ID og sakens aktør-ID.

### 4. Reelle grener

En sak tas med direkte når personen er søker og fagsakstatus er `LØPENDE`. Mottakergrenen krever type `ORDINÆR_BARNETRYGD`, løpende periode og at behandling er lik siste vedtatte. Samme sak i begge grener dedupliseres.

### 5. Lesing

Leser ident/aktør, personens fagsaker, tilkjente andeler, behandlinger og siste vedtatte behandling per berørt fagsak.

### 6. Lokal persistensvirkning

Ingen tilsiktet skriving.

### 7. Kall til andre tjenester

Tilgang kan bruke familie-integrasjoner; PDL kan brukes for ukjent ident. Resten er lokal database.

### 8. Asynkrone ettervirkninger

Ingen.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med suksessliste av `RestFagsakIdOgTilknyttetAktørId`; tom liste er suksess. Feil propageres. Ingen samlet transaksjon; andel-, behandling- og siste-vedtak-oppslag kan se ulike commits.

### 10. Usikkerheter

Ingen uavklart kontrollflyt.

## POST /api/fagsaker/sok/fagsaker-hvor-person-mottar-lopende-ytelse

- **Operation ID:** `søkFagsakerHvorPersonMottarLøpendeYtelse`
- **Handler:** `FagsakController.søkFagsakerHvorPersonMottarLøpendeYtelse`
- **Type:** `SYNC_READ`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Returnerer fagsaker hvor personen mottar en løpende ordinær eller utvidet barnetrygdandel i sakens siste vedtatte behandling.

### 2. Input og validering

`RestSøkFagsakRequest(personIdent)`. Krever persontilgang `ACCESS`; ingen eksplisitt rolle eller Bean Validation. Identen må kunne løses med aktiv ident.

### 3. Felles kallkjede

Tilgang → `PersonidentService.hentAktør` → `AndelTilkjentYtelseRepository.finnAndelerTilkjentYtelseForAktør` → filter type og `erLøpende()` → last unike behandlinger → behold behandling som er siste vedtatte på fagsaken → map fagsak-ID og fagsakens aktør-ID.

### 4. Reelle grener

Bare `ORDINÆR_BARNETRYGD` og `UTVIDET_BARNETRYGD` tas med. Utgåtte/fremtidige ikke-løpende andeler og andeler i behandling som ikke er siste vedtatte filtreres bort. Flere kvalifiserende andeler i samme behandling dedupliseres via behandlings-ID; tjenesten dedupliserer ikke eksplisitt fagsaker etterpå.

### 5. Lesing

Leser ident/aktør, personens tilkjente andeler, tilhørende behandlinger/fagsaker og siste vedtatte behandling per sak.

### 6. Lokal persistensvirkning

Ingen tilsiktet skriving.

### 7. Kall til andre tjenester

Tilgang kan bruke familie-integrasjoner og PDL kan brukes ved ukjent ident; ytelsesutvalget leses lokalt.

### 8. Asynkrone ettervirkninger

Ingen.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med suksessliste; tom liste er suksess. Feil propageres. Ingen samlet transaksjon, så de sekvensielle repositoryoppslagene utgjør ikke et eksplisitt konsistent snapshot.

### 10. Usikkerheter

Ingen uavklart kontrollflyt.
