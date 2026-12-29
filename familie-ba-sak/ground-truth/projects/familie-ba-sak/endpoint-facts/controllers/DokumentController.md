# DokumentController

## POST /api/dokument/vedtaksbrev/{vedtakId}

- **Operation ID:** `genererVedtaksbrev`
- **Handler:** `DokumentController.genererVedtaksbrev`
- **Type:** `SYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Regenererer vedtaksbrevet for et vedtak, lagrer PDF-bytene på vedtaket og returnerer samme PDF.

### 2. Input og validering

`vedtakId: Long`. Krever minst `SAKSBEHANDLER` og behandlingstilgang med audit-event `UPDATE` etter at vedtaket er hentet. For manuell behandling er generering ikke tillatt når steget er senere enn `BESLUTTE_VEDTAK`. Brevdata/-mal kan stille ytterligere krav til vedtak og grunnlag.

### 3. Felles kallkjede

Rolle → `VedtakService.hent` → behandlingstilgang → `DokumentGenereringService.genererBrevForVedtak` → målform/person-/vedtaksgrunnlag → velg dødsfall-, korreksjons- eller ordinært vedtaksbrev → `BrevKlient.genererBrev` → sett `Vedtak.stønadBrevPdF` → `VedtakService.oppdater`.

### 4. Reelle grener

Opprettelsesårsak `DØDSFALL_BRUKER`, `KORREKSJON_VEDTAKSBREV` og øvrige årsaker bruker ulike brevdatabyggere. Automatisk behandling kan generere etter besluttersteget; manuell kan ikke. Manglende vedtak, målform, brevgrunnlag eller ekstern generering gir feil.

### 5. Lesing

Leser vedtak/behandling, tilgangs- og persongrunnlag, målform, vedtaksperioder/begrunnelser og øvrige data brevbyggeren trenger.

### 6. Lokal persistensvirkning

Erstatter `stønadBrevPdF` på vedtaket med de nygenererte byteverdiene.

### 7. Kall til andre tjenester

Kaller ekstern brev-/dokgen-klient for PDF-generering; enkelte brevdata kan hente landkoder gjennom familie-integrasjoner. Tilgang kan også bruke familie-integrasjoner ved cache-miss.

### 8. Asynkrone ettervirkninger

Ingen; brevet journalføres eller distribueres ikke her.

### 9. Retur, feil og transaksjonssynlighet

Returnerer `Ressurs<ByteArray>` med PDF. `FunksjonellFeil` bevares; øvrige genereringsfeil pakkes i HTTP 500-`Feil` med frontendmelding. PDF-generering skjer før repositoryoppdateringen og er ikke del av databasearbeidet; kun den etterfølgende vedtaksoppdateringen persisterer resultatet.

### 10. Usikkerheter

Ingen uavklart kontrollflyt; konkret brevinnhold bestemmes av vedtaksgrunnlaget.

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: Vedtak
  instances:
  - instanceRole: targetVedtak
    identity:
      input: path.vedtakId
      binding: Vedtak.id
    stateTransitions: []
    dataMutations:
    - field: Vedtak persisted fields
      change: Erstatter `stønadBrevPdF` på vedtaket med de nygenererte byteverdiene.
      reasonNotState: 源码未证明这些字段构成独立有限业务状态维度
    observations: []
observations: null
sourceVerifiedPersistence:
  summary: Erstatter `stønadBrevPdF` på vedtaket med de nygenererte byteverdiene.
  evidence:
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/brev/DokumentController.kt
    lines: 47-67
    fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/vedtak/VedtakService.kt
    lines: 16-36
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/brev/DokumentGenereringService.kt
    lines: 27-47
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/brev/BrevKlient.kt
    lines: 22-42
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/vedtak/VedtakService.kt
    lines: 33-53
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
transactionFacts:
  boundary: LOCAL_TRANSACTION
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: true
  partialSuccessPossible: false
  detail: Ingen; brevet journalføres eller distribueres ikke her. Returnerer `Ressurs<ByteArray>` med PDF. `FunksjonellFeil` bevares; øvrige genereringsfeil pakkes i HTTP 500-`Feil` med frontendmelding. PDF-generering skjer før repositoryoppdateringen og er ikke del av databasearbeidet; kun den etterfølgende vedtaksoppdateringen persisterer resultatet.
asyncContinuations: []
unresolvedPreStates: []
```

## POST /api/dokument/forhaandsvis-brev/{behandlingId}

- **Operation ID:** `hentForhåndsvisning`
- **Handler:** `DokumentController.hentForhåndsvisning`
- **Type:** `READ_ONLY`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Genererer en PDF-forhåndsvisning av et manuelt brev knyttet til en behandling, uten journalføring eller utsending.

### 2. Input og validering

`behandlingId` og `ManueltBrevRequest` med brevmal, mottakerident og malspesifikke valg. Krever behandlingstilgang `ACCESS` og `SAKSBEHANDLER`. `byggMottakerdata` krever at oppgitt mottaker finnes entydig i behandlingens persongrunnlag, eller – for institusjonsbrev – at søker kan finnes. Malene validerer blant annet påkrevde datoer, svarfrist, EØS-land og enhet.

### 3. Felles kallkjede

Tilgang/rolle → hent behandling → `ManueltBrevRequest.byggMottakerdata` → les person/målform/navn og arbeidsfordelingsenhet → `DokumentGenereringService.genererManueltBrev(erForhåndsvisning=true)` → request `tilBrev` → eventuelt hent landkoder → `BrevKlient.genererBrev`.

### 4. Reelle grener

Institusjonsbrev setter `vedrørende` til fagsakens søker og bruker arbeidsfordelingsenhet; personbrev fyller mottakers navn/målform fra behandlingen. Valgt brevmal bestemmer obligatoriske felter og databygging. Ugyldig/manglende maldata eller mottaker gir feil før/under generering.

### 5. Lesing

Leser behandling, person-/mottakergrunnlag og arbeidsfordeling samt eventuelle landkoder.

### 6. Lokal persistensvirkning

Ingen domeneskriving; auditlogging skjer gjennom tilgangskontrollen.

### 7. Kall til andre tjenester

Kaller brev-/dokgen-klient og ved aktuelle maler familie-integrasjoner for landkoder.

### 8. Asynkrone ettervirkninger

Ingen.

### 9. Retur, feil og transaksjonssynlighet

Returnerer PDF som `Ressurs<ByteArray>`. Forhåndsvisningsfeil pakkes med frontendtekst uten «brevet er ikke sendt». Ingen lokal transaksjonell write.

### 10. Usikkerheter

Ingen.

### 11. 对象状态事实

```yaml
objectStateFacts: []
observations:
- objectType: Vedtak
  instanceRole: observedVedtak
  identity:
    input: path.behandlingId
    binding: Vedtak.id 或查询关联键
  reason: 本 Endpoint 对该对象只读取、校验、构造响应或关联异步后续，未确认同步本地状态转移
  evidence: &id001
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/brev/DokumentController.kt
    lines: 80-100
    fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/brev/DokumentGenereringService.kt
    lines: 53-73
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/brev/BrevKlient.kt
    lines: 22-42
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
sourceVerifiedPersistence:
  summary: Ingen domeneskriving; auditlogging skjer gjennom tilgangskontrollen.
  evidence: *id001
transactionFacts:
  boundary: READ_ONLY_OR_EXTERNAL_BOUNDARY
  committedBeforeHttpSuccess: false
  rollbackOnLocalFailure: false
  partialSuccessPossible: false
  detail: Ingen. Returnerer PDF som `Ressurs<ByteArray>`. Forhåndsvisningsfeil pakkes med frontendtekst uten «brevet er ikke sendt». Ingen lokal transaksjonell write.
asyncContinuations: []
unresolvedPreStates: []
```

## POST /api/dokument/fagsak/{fagsakId}/forhaandsvis-brev

- **Operation ID:** `hentForhåndsvisningPåFagsak`
- **Handler:** `DokumentController.hentForhåndsvisningPåFagsak`
- **Type:** `READ_ONLY`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Genererer forhåndsvisning av et manuelt brev uten behandling. Enheten utledes fra identene i requesten; pathens `fagsakId` brukes ikke til dataoppslag.

### 2. Input og validering

`fagsakId: Long` og `ManueltBrevRequest`. Krever `SAKSBEHANDLER`, men gjør ingen fagsak-/persontilgangskontroll. `fagsakId` brukes bare i loggmeldingen. `leggTilEnhet` bruker `mottakerIdent` som søker og `barnIBrev` som barn; alle må kunne vurderes for arbeidsfordeling. Malspesifikke felter valideres under generering.

### 3. Felles kallkjede

Rolle → `ManueltBrevRequest.leggTilEnhet` → `ArbeidsfordelingService.hentArbeidsfordelingsenhetPåIdenter` → person-/adressebeskyttelsesoppslag → familie-integrasjoner arbeidsfordeling → `DokumentGenereringService.genererManueltBrev` → brev-/dokgen-klient.

### 4. Reelle grener

Strengeste adressebeskyttelse blant identene styrer arbeidsfordelingsidenten. Nøyaktig én returnert enhet kreves. Brevmalen styrer videre validering/generering. Ingen gren kontrollerer at requestidentene tilhører `fagsakId`.

### 5. Lesing

Leser lokale identdata ved behov, PDL-personinformasjon/adressebeskyttelse og eksternt arbeidsfordelingsresultat; ingen fagsak leses.

### 6. Lokal persistensvirkning

Ingen.

### 7. Kall til andre tjenester

Kan kalle PDL, familie-integrasjoner arbeidsfordeling og brev-/dokgen-tjenesten; enkelte maler henter også landkoder.

### 8. Asynkrone ettervirkninger

Ingen.

### 9. Retur, feil og transaksjonssynlighet

Returnerer PDF i `Ressurs`. Ident-, arbeidsfordelings-, mal- og genereringsfeil propageres/pakkes. Ingen lokal write eller transaksjon.

### 10. Usikkerheter

Ingen uavklart kildekodegren. At `fagsakId` ikke brukes utover logging er eksplisitt kildebekreftet.

### 11. 对象状态事实

```yaml
objectStateFacts: []
observations:
- objectType: Vedtak
  instanceRole: observedVedtak
  identity:
    input: path.fagsakId
    binding: Vedtak.id 或查询关联键
  reason: 本 Endpoint 对该对象只读取、校验、构造响应或关联异步后续，未确认同步本地状态转移
  evidence: &id001
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/brev/DokumentController.kt
    lines: 138-158
    fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/arbeidsfordeling/ArbeidsfordelingService.kt
    lines: 199-219
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/brev/DokumentGenereringService.kt
    lines: 53-73
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
sourceVerifiedPersistence:
  summary: Ingen.
  evidence: *id001
transactionFacts:
  boundary: READ_ONLY_OR_EXTERNAL_BOUNDARY
  committedBeforeHttpSuccess: false
  rollbackOnLocalFailure: false
  partialSuccessPossible: false
  detail: Ingen. Returnerer PDF i `Ressurs`. Ident-, arbeidsfordelings-, mal- og genereringsfeil propageres/pakkes. Ingen lokal write eller transaksjon.
asyncContinuations: []
unresolvedPreStates: []
```

## GET /api/dokument/vedtaksbrev/{vedtakId}

- **Operation ID:** `hentVedtaksbrev`
- **Handler:** `DokumentController.hentVedtaksbrev`
- **Type:** `READ_ONLY`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Returnerer den allerede lagrede vedtaksbrev-PDF-en; genererer ikke nytt brev.

### 2. Input og validering

`vedtakId: Long`. Krever minst `VEILEDER` og behandlingstilgang med audit-event `ACCESS`. Hvis innloggets høyeste rolle er nøyaktig `VEILEDER` og PDF mangler, gis funksjonell feil; for øvrige roller gir manglende PDF teknisk `Feil`.

### 3. Felles kallkjede

Rolle → `VedtakService.hent` → behandlingstilgang → `DokumentService.hentBrevForVedtak` → les `stønadBrevPdF`.

### 4. Reelle grener

Lagret PDF returneres. Manglende PDF skiller mellom høyeste rolle `VEILEDER` og andre roller som beskrevet. Manglende vedtak eller tilgangsavslag stopper tidligere.

### 5. Lesing

Leser vedtak/behandling, lagret PDF og tilgangsgrunnlag.

### 6. Lokal persistensvirkning

Ingen domeneskriving; auditspor produseres.

### 7. Kall til andre tjenester

Bare eventuell ekstern tilgangskontroll ved cache-miss; ingen dokumenttjeneste kalles.

### 8. Asynkrone ettervirkninger

Ingen.

### 9. Retur, feil og transaksjonssynlighet

Returnerer `Ressurs<ByteArray>` eller propagert tilgang/manglende-data-feil. Kun lesing.

### 10. Usikkerheter

Ingen.

## POST /api/dokument/send-brev/{behandlingId}

- **Operation ID:** `sendBrev`
- **Handler:** `DokumentController.sendBrev`
- **Type:** `ASYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Genererer og journalfører et manuelt brev for behandlingens faktiske mottakere, lagrer journalpostreferanser, planlegger distribusjon og kan oppdatere vilkårsvurdering og sette behandlingen på vent avhengig av brevmal.

### 2. Input og validering

`behandlingId` og `ManueltBrevRequest`. Krever behandlingstilgang `UPDATE` og `SAKSBEHANDLER`. Requesten berikes fra behandlingen; mottaker må finnes entydig eller institusjonsdata være gyldig. Før sending valideres at strengt fortrolige personer ikke kombineres med manuelle brevmottakere. Malspesifikke krav gjelder.

### 3. Felles kallkjede

Tilgang/rolle → hent behandling → `byggMottakerdata` → transaksjonell `DokumentService.sendManueltBrev` → valider mottakere → `DokumentGenereringService.genererManueltBrev` → utled mottakere → per mottaker `UtgåendeJournalføringService.journalførManueltBrev` + `JournalføringRepository.save` → eventuelt legg til opplysningsplikt → lag `DistribuerDokumentTask` → eventuelt `SettPåVentService.settBehandlingPåVent` → bygg utvidet behandling.

### 4. Reelle grener

Institusjonsbrev går til fagsakens institusjon; ellers brukes eksplisitte brevmottakere når de finnes, ellers søker. Enkelte maler får førsteside, opplysningsplikt eller ventefrist. Én journalpost/task opprettes per mottaker. Feil midt i mottakerlisten kan oppstå etter at tidligere journalposter er opprettet eksternt.

### 5. Lesing

Leser behandling/fagsak, person- og arbeidsfordelingsgrunnlag, brevmottakere, eventuell institusjon/verge, vilkårsvurdering og ventstatus samt organisasjonsnavn ved behov.

### 6. Lokal persistensvirkning

Lagrer utgående `DbJournalpost` per mottaker og distribusjonstasks. Malen kan initialisere/endre vilkårsvurdering med blank `OPPLYSNINGSPLIKT`, samt opprette vent-rad/logg/statistikk og endre status/oppgavefrister gjennom ventetjenesten.

### 7. Kall til andre tjenester

Kaller brev-/dokgen, dokarkiv/journalføring, eventuelt organisasjonsoppslag og landkoder. Ventemal kan også PATCH-e oppgavefrister via familie-integrasjoner.

### 8. Asynkrone ettervirkninger

`DistribuerDokumentTask` med `maxAntallFeil=3` planlegges til neste gyldige hverdag per journalpost og distribuerer senere via Dokdist med logghendelse.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med utvidet behandling etter journalføring og lokal tasklagring. Lokale journalpost-/vilkår-/task-/ventendringer inngår i `sendManueltBrev`-transaksjonen. Allerede opprettede eksterne journalposter og eventuelle oppgavepatcher kan ikke rulles tilbake ved senere feil; distribusjon skjer etter commit. Responsbygging kan feile etter commit.

### 10. Usikkerheter

Ingen uavklart kontrollflyt; konkrete malvirkninger og mottakere følger enum-/runtime-data.

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: DbJournalpost
  instances:
  - instanceRole: newDbJournalpost
    identity:
      input: generated id; association from path.behandlingId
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
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/brev/DokumentController.kt
        lines: 107-127
        fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/brev/DokumentService.kt
        lines: 74-94
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/brev/DokumentGenereringService.kt
        lines: 53-73
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/journalføring/UtgåendeJournalføringService.kt
        lines: 25-45
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/settpåvent/SettPåVentService.kt
        lines: 42-62
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
    dataMutations: []
    observations: []
- objectType: DistribuerDokumentTask
  instances:
  - instanceRole: createdDistributionTask
    identity:
      input: generated task id; payload/properties carry correlation
      binding: DistribuerDokumentTask.id and payload/properties
    stateTransitions:
    - stateDimension: executionLifecycle
      sourceMapping:
        fields:
        - DistribuerDokumentTask.id
        - DistribuerDokumentTask.type
        - DistribuerDokumentTask.triggerTid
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
observations:
- objectType: Vedtak
  instanceRole: observedVedtak
  identity:
    input: path.behandlingId
    binding: Vedtak.id 或查询关联键
  reason: 本 Endpoint 对该对象只读取、校验、构造响应或关联异步后续，未确认同步本地状态转移
  evidence: *id001
sourceVerifiedPersistence:
  summary: Lagrer utgående `DbJournalpost` per mottaker og distribusjonstasks. Malen kan initialisere/endre vilkårsvurdering med blank `OPPLYSNINGSPLIKT`, samt opprette vent-rad/logg/statistikk og endre status/oppgavefrister gjennom ventetjenesten.
  evidence: *id001
transactionFacts:
  boundary: LOCAL_TRANSACTION
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: true
  partialSuccessPossible: true
  detail: '`DistribuerDokumentTask` med `maxAntallFeil=3` planlegges til neste gyldige hverdag per journalpost og distribuerer senere via Dokdist med logghendelse. HTTP 200 med utvidet behandling etter journalføring og lokal tasklagring. Lokale journalpost-/vilkår-/task-/ventendringer inngår i `sendManueltBrev`-transaksjonen. Allerede opprettede eksterne journalposter og eventuelle oppgavepatcher kan ikke rulles tilbake ved senere feil; distribusjon skjer etter commit. Responsbygging kan feile etter commit.'
asyncContinuations:
- boundary: SYNCHRONOUS_OR_EXTERNAL_CONTINUATION
  facts: '`DistribuerDokumentTask` med `maxAntallFeil=3` planlegges til neste gyldige hverdag per journalpost og distribuerer senere via Dokdist med logghendelse.'
  endpointCommittedEffectsOnly: true
unresolvedPreStates: []
```

## POST /api/dokument/fagsak/{fagsakId}/send-brev

- **Operation ID:** `sendBrevPåFagsak`
- **Handler:** `DokumentController.sendBrevPåFagsak`
- **Type:** `ASYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Genererer, journalfører og planlegger distribusjon av et manuelt brev på en fagsak uten behandlingstilknytning.

### 2. Input og validering

`fagsakId` og `ManueltBrevRequest`. Krever `SAKSBEHANDLER`, men gjør ingen eksplisitt fagsak-/persontilgangskontroll. Enhet utledes fra requestens `mottakerIdent`/`barnIBrev`, mens faktisk journal-/distribusjonsmottaker senere settes til fagsakens søker. Fagsaken må eksistere; maldata må være gyldige.

### 3. Felles kallkjede

Rolle → request `leggTilEnhet` via PDL/arbeidsfordeling → transaksjonell `DokumentService.sendManueltBrev(behandling=null, fagsakId)` → generer brev → `FagsakRepository.finnFagsak` → én søker-mottaker → journalfør eksternt → lag én `DistribuerDokumentTask` uten behandlingId → `FagsakService.lagRestMinimalFagsak`.

### 4. Reelle grener

Arbeidsfordelingen styres av requestidentene, mens utsending alltid bruker fagsakens søkerident. Ingen lokal journalpostrad lagres fordi behandling er null; ingen opplysningsplikt eller venting utføres. Institusjonsflagget kan påvirke brevets avsender/mottakerinformasjon, men mottakerlisten i denne grenen består av søker.

### 5. Lesing

Leser ident/adressebeskyttelse og arbeidsfordeling, fagsak/søker samt minimal fagsakrespons. Ingen behandling eller behandlingsgrunnlag leses.

### 6. Lokal persistensvirkning

Lagrer distribusjonstask, men ingen `DbJournalpost`, vilkårsendring eller vent-rad.

### 7. Kall til andre tjenester

Kan kalle PDL og familie-integrasjoner for enhet, brev-/dokgen for PDF, Dokarkiv for journalpost og organisasjons-/landkodeoppslag ved relevante maler.

### 8. Asynkrone ettervirkninger

Én `DistribuerDokumentTask` distribuerer journalposten senere via Dokdist og logger hendelsen på fagsakskontekst uten behandling.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med `RestMinimalFagsak` etter ekstern journalføring og lokal tasklagring. Tasklagringen er transaksjonell, men ekstern journalpost kan bestå dersom senere lagring/responsebygging feiler. Manglende fagsak, ident-/mal-/journalføringsfeil propageres.

### 10. Usikkerheter

Ingen uavklart kildekodegren. Forskjellen mellom requestident for enhetsutledning og fagsakens søker som faktisk mottaker er eksplisitt kildebekreftet.

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: DistribuerDokumentTask
  instances:
  - instanceRole: createdTask
    identity:
      input: generated task id; payload/properties carry correlation
      binding: DistribuerDokumentTask.id and payload/properties
    stateTransitions:
    - stateDimension: executionLifecycle
      sourceMapping:
        fields:
        - DistribuerDokumentTask.id
        - DistribuerDokumentTask.type
        - DistribuerDokumentTask.triggerTid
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
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/brev/DokumentController.kt
        lines: 158-178
        fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/brev/DokumentService.kt
        lines: 74-94
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/fagsak/FagsakRepository.kt
        lines: 30-50
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/fagsak/FagsakService.kt
        lines: 189-209
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
    dataMutations: []
    observations: []
observations:
- objectType: DbJournalpost
  instanceRole: observedDbJournalpost
  identity:
    input: path.fagsakId
    binding: DbJournalpost.id 或查询关联键
  reason: 本 Endpoint 对该对象只读取、校验、构造响应或关联异步后续，未确认同步本地状态转移
  evidence: *id001
sourceVerifiedPersistence:
  summary: Lagrer distribusjonstask, men ingen `DbJournalpost`, vilkårsendring eller vent-rad.
  evidence: *id001
transactionFacts:
  boundary: LOCAL_TRANSACTION
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: true
  partialSuccessPossible: false
  detail: Én `DistribuerDokumentTask` distribuerer journalposten senere via Dokdist og logger hendelsen på fagsakskontekst uten behandling. HTTP 200 med `RestMinimalFagsak` etter ekstern journalføring og lokal tasklagring. Tasklagringen er transaksjonell, men ekstern journalpost kan bestå dersom senere lagring/responsebygging feiler. Manglende fagsak, ident-/mal-/journalføringsfeil propageres.
asyncContinuations:
- boundary: SYNCHRONOUS_OR_EXTERNAL_CONTINUATION
  facts: Én `DistribuerDokumentTask` distribuerer journalposten senere via Dokdist og logger hendelsen på fagsakskontekst uten behandling.
  endpointCommittedEffectsOnly: true
unresolvedPreStates: []
```
