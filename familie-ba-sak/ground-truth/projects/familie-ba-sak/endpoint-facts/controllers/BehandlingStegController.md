# BehandlingStegController

## PUT /api/behandlinger/{behandlingId}/steg/henlegg

- **Operation ID:** `henleggBehandlingOgSendBrev`
- **Handler:** `BehandlingStegController.henleggBehandlingOgSendBrev`
- **Type:** `SYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Henlegger en behandling med valgt årsak, ferdigstiller eller frigjør tilhørende oppgaver, sletter eventuell migreringsdato og avslutter behandlingen. Ved trukket søknad journalføres henleggelsesbrev og det planlegges distribusjon.

### 2. Input og validering

`behandlingId: Long` og `RestHenleggBehandlingInfo(årsak, begrunnelse)`. Krever først minst `SAKSBEHANDLER`. `TEKNISK_VEDLIKEHOLD` krever egen toggle; teknisk behandling krever `TEKNISK_ENDRING`-toggle. Behandling som allerede har utført økonomi-, journalførings- eller distribusjonssteg kan ikke henlegges. `StegService` validerer i tillegg behandlingstilgang (`UPDATE`), stegrolle, vent/lås, avsluttet tilstand, stegrekkefølge samt stegspesifikke pre-/postkrav.

### 3. Felles kallkjede

Rolle → hent behandling → toggle-/eksternstegvalidering → transaksjonell `StegService.håndterHenleggBehandling` → `HenleggBehandling.utførStegOgAngiNeste` → eventuelt `DokumentService.sendManueltBrev` → `OppgaveService` ferdigstill/frigi oppgaver → `LoggService` → oppdater resultat/henleggsteg/behandling og slett migreringsdato → `FerdigstillBehandling` → oppdater behandling/fagsak/aktiv behandling → eventuelt reaktiver maskinelt ventet behandling → bygg `RestUtvidetBehandling`.

### 4. Reelle grener

`SØKNAD_TRUKKET` sender brev; øvrige årsaker gjør ikke det. Ved teknisk vedlikehold med begrunnelse nøyaktig `Satsendring` frigjøres bestemte oppgavetyper fra applikasjonen i stedet for å ferdigstilles; andre oppgaver ferdigstilles. Er dette fagsakens eneste behandling, avsluttes fagsaken; ellers deaktiveres henlagt behandling og siste vedtatte behandling kan reaktiveres. En behandling på maskinell vent kan reaktiveres etter avslutningen. Alle validerings-/stegfeil stopper flyten.

### 5. Lesing

Leser behandling, toggles, utførte steg, persongrunnlag/arbeidsfordeling og brevmottakere ved brev, lokale og eksterne oppgaver, fagsakens behandlinger, siste vedtatte behandling og eventuell maskinelt ventet behandling.

### 6. Lokal persistensvirkning

Lagrer henleggelseslogg, behandlingsresultat og henlegg-/avslutningssteg, setter status `AVSLUTTET`, oppdaterer aktiv-flagg/fagsakstatus, sletter migreringsdato og oppdaterer lokale oppgavestatusreferanser. Brevgrenen lagrer journalpostreferanser og distribusjonstasks. Reaktivering kan endre status/aktivitet og logg på en tidligere maskinelt ventet behandling.

### 7. Kall til andre tjenester

Trukket søknad genererer dokument og journalfører utgående brev; senere distribusjon går via dokumentdistribusjon. Oppgaver hentes og ferdigstilles eller får `behandlesAvApplikasjon` fjernet via familie-integrasjoner/Oppgave. Brevmottakerbygging kan bruke person-/organisasjonsoppslag.

### 8. Asynkrone ettervirkninger

Trukket-søknad-grenen lagrer én distribusjonstask per journalført mottaker. Ingen egen henleggelsestask opprettes av dette HTTP-kallet.

### 9. Retur, feil og transaksjonssynlighet

Suksess gir HTTP 200 med oppdatert `RestUtvidetBehandling`. Alle funksjonelle, feature-, steg-, dokument-, oppgave- og repositoryfeil propageres. Lokale steg-/logg-/behandling-/taskendringer er omfattet av stegtransaksjonen. Ekstern journalføring og oppgaveendring kan ikke rulles tilbake hvis en senere lokal eller ekstern operasjon feiler. Responsen bygges etter servicetransaksjonen og kan feile etter lokal commit.

### 10. Usikkerheter

Ingen uavklart kildekodegren; aktive toggles, mottakere og oppgavestatus er runtime-data.

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: Behandling
  instances:
  - instanceRole: targetBehandling
    identity:
      input: path.behandlingId
      binding: Behandling.id
    stateTransitions:
    - stateDimension: lifecycleStatus
      sourceMapping:
        fields:
        - Behandling.status
        interpretation: 源码枚举字段表示业务生命周期
      trigger:
        branch: 第 4 节对应的成功持久化分支
        step: 1
      from:
        kind: PREDICATE
        expression: status != AVSLUTTET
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
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/BehandlingStegController.kt
        lines: 165-185
        fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/StegService.kt
        lines: 336-356
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/HenleggBehandling.kt
        lines: 36-56
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/brev/DokumentService.kt
        lines: 74-94
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
    dataMutations: []
    observations: []
observations: null
sourceVerifiedPersistence:
  summary: Lagrer henleggelseslogg, behandlingsresultat og henlegg-/avslutningssteg, setter status `AVSLUTTET`, oppdaterer aktiv-flagg/fagsakstatus, sletter migreringsdato og oppdaterer lokale oppgavestatusreferanser. Brevgrenen lagrer journalpostreferanser og distribusjonstasks. Reaktivering kan endre status/aktivitet og logg på en tidligere maskinelt ventet behandling.
  evidence: *id001
transactionFacts:
  boundary: LOCAL_TRANSACTION
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: true
  partialSuccessPossible: true
  detail: Trukket-søknad-grenen lagrer én distribusjonstask per journalført mottaker. Ingen egen henleggelsestask opprettes av dette HTTP-kallet. Suksess gir HTTP 200 med oppdatert `RestUtvidetBehandling`. Alle funksjonelle, feature-, steg-, dokument-, oppgave- og repositoryfeil propageres. Lokale steg-/logg-/behandling-/taskendringer er omfattet av stegtransaksjonen. Ekstern journalføring og oppgaveendring kan ikke rulles tilbake hvis en senere lokal eller ekstern operasjon feiler. Responsen bygges etter servicetransaksjonen og kan feile etter lokal commit.
asyncContinuations:
- boundary: SYNCHRONOUS_OR_EXTERNAL_CONTINUATION
  facts: Trukket-søknad-grenen lagrer én distribusjonstask per journalført mottaker. Ingen egen henleggelsestask opprettes av dette HTTP-kallet.
  endpointCommittedEffectsOnly: true
unresolvedPreStates: []
```

## POST /api/behandlinger/{behandlingId}/steg/iverksett-vedtak

- **Operation ID:** `iverksettVedtak`
- **Handler:** `BehandlingStegController.iverksettVedtak`
- **Type:** `ASYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Registrerer beslutters godkjenning eller underkjenning. Godkjenning oppdaterer vedtak og planlegger neste iverksett-, journalførings- eller ferdigstillingssteg; underkjenning kopierer vilkårsvurdering/vedtak og sender saken tilbake med ny oppgave.

### 2. Input og validering

`behandlingId` og `RestBeslutningPåVedtak(beslutning: GODKJENT|UNDERKJENT, begrunnelse?, kontrollerteSider=[])`. Krever `BESLUTTER` i controlleren, men manuell migrering tillater `SAKSBEHANDLER` i stegets særregel. `StegService` validerer behandlingstilgang, vent/lås, rekkefølge og status. Allerede iverksatt/avsluttet behandling avvises; korreksjon/teknisk behandling krever respektive toggles. Postvalidering forbyr utbetaling over 100 prosent.

### 3. Felles kallkjede

Rolle → hent behandling → transaksjonell `StegService.håndterBeslutningForVedtak` → `BeslutteVedtak` → `TotrinnskontrollService.besluttTotrinnskontroll` → beslutningslogg + task for ferdigstilling av godkjenningsoppgave → godkjent/underkjent gren → oppdater steg → bygg utvidet behandling.

### 4. Reelle grener

Automatisk beslutning bruker systemidentitet, ellers innlogget beslutter. Godkjent vedtak får dato/brev og neste steg utledes av utbetalingsendring: task til Oppdrag, journalføring eller – bare for støttede tekniske/migreringssaker – ferdigstilling. Underkjent vedtak kopierer aktiv vilkårsvurdering, oppretter nytt aktivt vedtak med kopierte begrunnelser, lager `BehandleUnderkjentVedtak`-task til opprinnelig saksbehandler og går tilbake til `SEND_TIL_BESLUTTER`.

### 5. Lesing

Leser behandling/steg, totrinnskontroll, aktivt vedtak og vilkårsvurdering, beregnede endringer i utbetaling, feature toggles og identiteten til beslutter.

### 6. Lokal persistensvirkning

Oppdaterer totrinnskontroll og beslutningslogg/steg. Godkjent gren oppdaterer vedtaksdato og brev samt lagrer videre task. Underkjent gren deaktiverer/kopierer vilkårsvurdering, oppretter nytt vedtak og oppgavetask. Task for ferdigstilling av `GodkjenneVedtak` lagres med unntak av automatisk besluttet manuell migrering.

### 7. Kall til andre tjenester

Ingen direkte ekstern write i HTTP-transaksjonen. Senere tasks kan ferdigstille Oppgave, sende vedtak til Oppdrag eller journalføre/distribuere brev.

### 8. Asynkrone ettervirkninger

Kan opprette `IverksettMotOppdragTask`, `JournalførVedtaksbrevTask`, `FerdigstillBehandlingTask`, `OpprettOppgaveTask` og/eller `FerdigstillOppgaver`. Disse utfører de faktiske eksterne/neste stegene etter responsen.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med oppdatert behandling etter lokal beslutning/tasklagring. Validerings-, manglende grunnlag-, ugyldig neste steg- og persistensfeil propageres. Totrinnskontroll, vedtak, kopier, logger, steg og tasks lagres atomisk i stegtransaksjonen; taskenes senere effekter ligger utenfor. Responsbygging skjer etter commit.

### 10. Usikkerheter

Ingen uavklart kildekodegren; neste steg bestemmes av behandlingstype, resultat og beregnede utbetalingsendringer.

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
      change: Oppdaterer totrinnskontroll og beslutningslogg/steg. Godkjent gren oppdaterer vedtaksdato og brev samt lagrer videre task. Underkjent gren deaktiverer/kopierer vilkårsvurdering, oppretter nytt vedtak og oppgavetask. Task for ferdigstilling av `GodkjenneVedtak` lagres med unntak av automatisk besluttet manuell migrering.
      reasonNotState: 源码未证明这些字段构成独立有限业务状态维度
    observations: []
observations:
- objectType: Vedtak
  instanceRole: observedVedtak
  identity:
    input: path.behandlingId
    binding: Vedtak.id 或查询关联键
  reason: 本 Endpoint 对该对象只读取、校验、构造响应或关联异步后续，未确认同步本地状态转移
  evidence: &id001
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/BehandlingStegController.kt
    lines: 149-169
    fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/StegService.kt
    lines: 323-343
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/totrinnskontroll/TotrinnskontrollService.kt
    lines: 40-60
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
- objectType: Task
  instanceRole: observedTask
  identity:
    input: generated task id; payload/properties carry correlation
    binding: Task.id 或查询关联键
  reason: 本 Endpoint 对该对象只读取、校验、构造响应或关联异步后续，未确认同步本地状态转移
  evidence: *id001
sourceVerifiedPersistence:
  summary: Oppdaterer totrinnskontroll og beslutningslogg/steg. Godkjent gren oppdaterer vedtaksdato og brev samt lagrer videre task. Underkjent gren deaktiverer/kopierer vilkårsvurdering, oppretter nytt vedtak og oppgavetask. Task for ferdigstilling av `GodkjenneVedtak` lagres med unntak av automatisk besluttet manuell migrering.
  evidence: *id001
transactionFacts:
  boundary: LOCAL_TRANSACTION
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: true
  partialSuccessPossible: true
  detail: Kan opprette `IverksettMotOppdragTask`, `JournalførVedtaksbrevTask`, `FerdigstillBehandlingTask`, `OpprettOppgaveTask` og/eller `FerdigstillOppgaver`. Disse utfører de faktiske eksterne/neste stegene etter responsen. HTTP 200 med oppdatert behandling etter lokal beslutning/tasklagring. Validerings-, manglende grunnlag-, ugyldig neste steg- og persistensfeil propageres. Totrinnskontroll, vedtak, kopier, logger, steg og tasks lagres atomisk i stegtransaksjonen; taskenes senere effekter ligger utenfor. Responsbygging skjer etter commit.
asyncContinuations:
- boundary: SYNCHRONOUS_OR_EXTERNAL_CONTINUATION
  facts: Kan opprette `IverksettMotOppdragTask`, `JournalførVedtaksbrevTask`, `FerdigstillBehandlingTask`, `OpprettOppgaveTask` og/eller `FerdigstillOppgaver`. Disse utfører de faktiske eksterne/neste stegene etter responsen.
  endpointCommittedEffectsOnly: true
unresolvedPreStates: []
```

## POST /api/behandlinger/{behandlingId}/steg/tilbakekreving

- **Operation ID:** `lagreTilbakekrevingOgGåVidereTilNesteSteg`
- **Handler:** `BehandlingStegController.lagreTilbakekrevingOgGåVidereTilNesteSteg`
- **Type:** `SYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Vurderer og eventuelt lagrer valgt tilbakekrevingsstrategi før behandlingen flyttes videre i stegflyten.

### 2. Input og validering

`behandlingId` og nullable `RestTilbakekreving(valg, varsel?, begrunnelse, tilbakekrevingsbehandlingId?)`. Krever minst `SAKSBEHANDLER`; stegkjeden validerer behandlingstilgang, rolle, vent/lås og stegrekkefølge. Hvis simuleringen har feilutbetaling må body finnes; uten feilutbetaling må body være null.

### 3. Felles kallkjede

Rolle → hent behandling → `StegService.håndterVurderTilbakekreving` → `TilbakekrevingKlient.harÅpenTilbakekrevingsbehandling` → hvis ingen åpen sak: les simulert feilutbetaling, valider body, eventuelt erstatt lokal `Tilbakekreving` → oppdater behandlingssteg → bygg utvidet behandling.

### 4. Reelle grener

Finnes åpen tilbakekrevingsbehandling eksternt, hoppes både bodyvalidering og lokal lagring over, men steget fullføres. Uten åpen sak må null/ikke-null samsvare med om feilutbetaling er null. Gyldig ikke-null body erstatter eventuell eksisterende rad; null med null feilutbetaling skriver ingen tilbakekrevingsrad.

### 5. Lesing

Leser behandling, ekstern status i familie-tilbake, lokal simulering og eventuell eksisterende tilbakekrevingsrad, deretter alle data som inngår i utvidet respons.

### 6. Lokal persistensvirkning

Kan slette eksisterende tilbakekrevingsrad og lagre ny med valg, begrunnelse, varsel og videreført ekstern behandlings-ID. Behandlingssteg/tilstand oppdateres.

### 7. Kall til andre tjenester

Kaller familie-tilbake for å spørre om søker/fagsak har åpen tilbakekrevingsbehandling. Ingen ekstern opprettelse skjer i dette endpointet.

### 8. Asynkrone ettervirkninger

Ingen task opprettes direkte. Valget kan styre senere iverksetting mot familie-tilbake i den videre behandlingskjeden.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med oppdatert behandling. Tilgangs-, steg-, validerings-, klient- og repositoryfeil propageres. Lokal rad/stegendring er atomisk i stegtransaksjonen; ekstern statuslesing er ikke et transaksjonelt snapshot. Responsbyggingen skjer etter commit.

### 10. Usikkerheter

Ingen uavklart kildekodegren; den eksterne åpne-sak-statusen er runtime-data.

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
      change: Kan slette eksisterende tilbakekrevingsrad og lagre ny med valg, begrunnelse, varsel og videreført ekstern behandlings-ID. Behandlingssteg/tilstand oppdateres.
      reasonNotState: 源码未证明这些字段构成独立有限业务状态维度
    observations: []
observations: null
sourceVerifiedPersistence:
  summary: Kan slette eksisterende tilbakekrevingsrad og lagre ny med valg, begrunnelse, varsel og videreført ekstern behandlings-ID. Behandlingssteg/tilstand oppdateres.
  evidence:
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/BehandlingStegController.kt
    lines: 117-137
    fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/StegService.kt
    lines: 293-313
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/tilbakekreving/TilbakekrevingKlient.kt
    lines: 62-82
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
transactionFacts:
  boundary: LOCAL_TRANSACTION
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: true
  partialSuccessPossible: true
  detail: Ingen task opprettes direkte. Valget kan styre senere iverksetting mot familie-tilbake i den videre behandlingskjeden. HTTP 200 med oppdatert behandling. Tilgangs-, steg-, validerings-, klient- og repositoryfeil propageres. Lokal rad/stegendring er atomisk i stegtransaksjonen; ekstern statuslesing er ikke et transaksjonelt snapshot. Responsbyggingen skjer etter commit.
asyncContinuations: []
unresolvedPreStates: []
```

## POST /api/behandlinger/{behandlingId}/steg/registrer-institusjon-og-verge

- **Operation ID:** `registerInstitusjonOgVerge`
- **Handler:** `BehandlingStegController.registerInstitusjonOgVerge`
- **Type:** `SYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Registrerer verge på behandlingen og/eller knytter en institusjon til fagsaken, før stegflyten fortsetter.

### 2. Input og validering

`RestRegistrerInstitusjonOgVerge(vergeInfo?, institusjonInfo?)`. Verge krever at `vergeInfo` finnes; institusjon opprettes bare når `orgNummer` ikke er null. Hvis begge konverteringer gir null, returneres HTTP 200 med `Ressurs.failure("Ugydig verge info")` før steg-/tilgangskontroll. For gyldig input validerer `StegService` behandlingstilgang, minimum stegrolle, vent/lås og rekkefølge. Controlleren har ingen egen rollevalidering.

### 3. Felles kallkjede

Hent behandling → DTO-konvertering → ved gyldig input `StegService.håndterRegistrerVerge` → `RegistrerInstitusjonOgVerge` → `VergeService.oppdaterVergeForBehandling` og/eller `InstitusjonService.hentEllerOpprettInstitusjon` + `FagsakService.lagre` → logger → stegoppdatering → bygg utvidet behandling.

### 4. Reelle grener

Begge felter ugyldige gir failure uten write. Bare verge oppdaterer behandlingen og vergellogg. Bare gyldig institusjons-orgnummer finner/oppretter institusjon, knytter den til fagsaken og logger. Begge gyldige utfører begge. `tssEksternId` uten orgnummer regnes ikke som institusjon.

### 5. Lesing

Leser behandling, eksisterende institusjon etter organisasjonsnummer og steg-/tilgangsgrunnlag.

### 6. Lokal persistensvirkning

Oppdaterer behandlingens verge og/eller finner/oppretter institusjonsrad og fagsakstilknytning; lagrer respektive behandlingslogger og stegtilstand.

### 7. Kall til andre tjenester

Ingen i den fulgte endpointkjeden; `hentEllerOpprettInstitusjon` bruker lokalt repository og kaller ikke Samhandler.

### 8. Asynkrone ettervirkninger

Ingen.

### 9. Retur, feil og transaksjonssynlighet

Ugyldig DTO gir HTTP 200 failure; gyldig flyt gir HTTP 200 success med utvidet behandling. Steg-/tilgangs-/persistensfeil propageres. Gyldige endringer er samlet i stegtransaksjonen; responsbygging skjer etter commit.

### 10. Usikkerheter

Ingen.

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
      change: Oppdaterer behandlingens verge og/eller finner/oppretter institusjonsrad og fagsakstilknytning; lagrer respektive behandlingslogger og stegtilstand.
      reasonNotState: 源码未证明这些字段构成独立有限业务状态维度
    observations: []
observations: null
sourceVerifiedPersistence:
  summary: Oppdaterer behandlingens verge og/eller finner/oppretter institusjonsrad og fagsakstilknytning; lagrer respektive behandlingslogger og stegtilstand.
  evidence:
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/BehandlingStegController.kt
    lines: 203-223
    fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/StegService.kt
    lines: 426-446
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/verge/VergeService.kt
    lines: 13-33
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/institusjon/InstitusjonService.kt
    lines: 15-35
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/fagsak/FagsakService.kt
    lines: 137-157
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
transactionFacts:
  boundary: LOCAL_TRANSACTION
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: true
  partialSuccessPossible: true
  detail: Ingen. Ugyldig DTO gir HTTP 200 failure; gyldig flyt gir HTTP 200 success med utvidet behandling. Steg-/tilgangs-/persistensfeil propageres. Gyldige endringer er samlet i stegtransaksjonen; responsbygging skjer etter commit.
asyncContinuations: []
unresolvedPreStates: []
```

## POST /api/behandlinger/{behandlingId}/steg/registrer-søknad

- **Operation ID:** `registrereSøknadOgHentPersongrunnlag`
- **Handler:** `BehandlingStegController.registrereSøknadOgHentPersongrunnlag`
- **Type:** `SYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Lagrer eller erstatter behandlingssøknaden, registrerer søker/barn og oppdatert personregistergrunnlag, justerer behandlingstema og tilbakestiller behandlingen til vilkårsvurdering.

### 2. Input og validering

Body inneholder `RestRegistrerSøknad(søknad, bekreftEndringerViaFrontend)` med underkategori, søkerident/målform, barneliste og endringsbegrunnelse; ingen Bean Validation-annotasjoner. Krever minst `SAKSBEHANDLER`. Ved faktisk stegutførelse valideres behandlingstilgang, rolle, vent/lås og rekkefølge. En byte-for-byte lik JSON-representasjon som aktiv søknad returneres som no-op før `håndterSteg` og dermed før dens behandlingstilgang/auditvalidering.

### 3. Felles kallkjede

Rolle → hent behandling → `StegService.håndterSøknad` → sammenlign serialisert søknad med aktivt grunnlag → ved endring `RegistrereSøknad` → eventuelt `BehandlingstemaService` → søknadslogg + `SøknadGrunnlagService.lagreOgDeaktiverGammel` → `PersongrunnlagService.registrerBarnFraSøknad`/`PersonidentService`/PDL → tilbakestill vilkårsdata/steg → oppdater aktivt vedtak → bygg utvidet behandling.

### 4. Reelle grener

Identisk aktiv søknad gjør ingen write. Endret underkategori oppdaterer behandlingstema. Bare barn med `inkludertISøknaden && erFolkeregistrert` slås opp; avhengig av behandlingstype tas også barn med tidligere tilkjent ytelse med. Første søknad og endring får forskjellig loggtittel. Ident-/PDL-/stegvalideringsfeil ruller tilbake den endrede flyten.

### 5. Lesing

Leser behandling, aktiv søknad, tidligere vedtatt behandling og dens barn/andeler, personidenter og PDL-personopplysninger samt vilkårs-/vedtaksdata som tilbakestilles.

### 6. Lokal persistensvirkning

Deaktiverer gammelt og lagrer nytt søknadsgrunnlag, oppdaterer underkategori ved behov, lagrer søknadslogg, personident/aktør ved behov, erstatter aktivt persongrunnlag og persondata, tilbakestiller senere behandlingsdata/steg og oppdaterer aktivt vedtak.

### 7. Kall til andre tjenester

Kan hente ident- og persondata fra PDL samt arbeidsforhold for automatisk behandling. Ingen egen producer brukes.

### 8. Asynkrone ettervirkninger

Ingen task opprettes direkte.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med utvidet behandling også ved identisk no-op. Endringsflytens lokale writes er samlet i `håndterSøknad`-transaksjonen; PDL-kall er ikke rollbackbare. Responsbygging skjer etter commit, eller uten stegtransaksjon i no-op-grenen.

### 10. Usikkerheter

Ingen uavklart kontrollflyt; konkrete PDL-oppslag og hvilke tidligere barn som videreføres er datadrevet.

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
      change: Deaktiverer gammelt og lagrer nytt søknadsgrunnlag, oppdaterer underkategori ved behov, lagrer søknadslogg, personident/aktør ved behov, erstatter aktivt persongrunnlag og persondata, tilbakestiller senere behandlingsdata/steg og oppdaterer aktivt vedtak.
      reasonNotState: 源码未证明这些字段构成独立有限业务状态维度
    observations: []
observations: null
sourceVerifiedPersistence:
  summary: Deaktiverer gammelt og lagrer nytt søknadsgrunnlag, oppdaterer underkategori ved behov, lagrer søknadslogg, personident/aktør ved behov, erstatter aktivt persongrunnlag og persondata, tilbakestiller senere behandlingsdata/steg og oppdaterer aktivt vedtak.
  evidence:
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/BehandlingStegController.kt
    lines: 52-72
    fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/StegService.kt
    lines: 205-225
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/grunnlag/søknad/SøknadGrunnlagService.kt
    lines: 12-32
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/grunnlag/personopplysninger/PersongrunnlagService.kt
    lines: 166-186
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
transactionFacts:
  boundary: LOCAL_TRANSACTION
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: true
  partialSuccessPossible: true
  detail: Ingen task opprettes direkte. HTTP 200 med utvidet behandling også ved identisk no-op. Endringsflytens lokale writes er samlet i `håndterSøknad`-transaksjonen; PDL-kall er ikke rollbackbare. Responsbygging skjer etter commit, eller uten stegtransaksjon i no-op-grenen.
asyncContinuations: []
unresolvedPreStates: []
```

## POST /api/behandlinger/{behandlingId}/steg/send-til-beslutter

- **Operation ID:** `sendTilBeslutter`
- **Handler:** `BehandlingStegController.sendTilBeslutter`
- **Type:** `ASYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Validerer at behandlingen er beslutningsklar, oppretter totrinnskontroll og flytter den til beslutter. Det planlegges opprettelse av godkjenningsoppgave og ferdigstilling av tidligere oppgaver; behandlinger som skal automatisk besluttes godkjennes videre i samme transaksjon.

### 2. Input og validering

`behandlingId` og obligatorisk queryparameter `behandlendeEnhet: String` (verdien sendes inn i steget, men `SendTilBeslutter.utførStegOgAngiNeste` bruker den ikke). Krever `SAKSBEHANDLER`, behandlingstilgang og normale steg-/vent-/låsvalideringer. Prevalidering kontrollerer strengt fortrolige/manuelle brevmottakere, andre vurderinger, hele behandlingsresultatgrunnlaget, stegrekkefølge og begrunnelser i vedtaksperioder.

### 3. Felles kallkjede

Rolle → behandling → `StegService.håndterSendTilBeslutter` → `SendTilBeslutter.preValiderSteg` → `TotrinnskontrollService.opprettTotrinnskontrollMedSaksbehandler` → logger/tasks → `BehandlingService.sendBehandlingTilBeslutter` → ved automatisk beslutning `håndterBeslutningForVedtak(GODKJENT)` → bygg utvidet behandling.

### 4. Reelle grener

Manuell beslutning lagrer `GodkjenneVedtak`-oppgavetask og «sendt til beslutter»-logg; automatisk beslutning logger uten denne oppgaven og går direkte gjennom godkjenningsgrenene beskrevet for iverksett-endepunktet. For hver av `BehandleSak`, `BehandleUnderkjentVedtak` og `VurderLivshendelse` opprettes ferdigstillingstask bare når lokal uferdig oppgave finnes.

### 5. Lesing

Leser behandling/steg, brevmottakere og graderinger, aktiv vilkårsvurdering, person-/beregnings-/endret-utbetaling-grunnlag, vedtak og begrunnede perioder samt lokale oppgaver.

### 6. Lokal persistensvirkning

Oppretter totrinnskontroll, logg, steg/status `FATTER_VEDTAK` og relevante Oppgave-tasks. Automatisk gren kan i tillegg oppdatere vedtak/beslutning og lagre iverksett-, journalførings- eller ferdigstillingstask.

### 7. Kall til andre tjenester

Ingen direkte oppgaveendring; lagrede tasks oppretter/ferdigstiller senere oppgaver gjennom familie-integrasjoner. Automatisk gren kan planlegge senere Oppdrag eller dokumenttjenester.

### 8. Asynkrone ettervirkninger

`OpprettOppgaveTask` og `FerdigstillOppgaver` utfører Oppgave-operasjonene senere. Automatisk beslutning kan også opprette videre økonomi-/brev-/ferdigstillingstask.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med utvidet behandling etter at lokale steg og tasks er committet. Alle validerings-/persistensfeil ruller tilbake denne transaksjonen. Taskresultater og eksterne effekter kommer senere; responsbygging kan feile etter commit.

### 10. Usikkerheter

Ingen uavklart gren. Queryparameteren er kildebekreftet som videresendt, men ikke lest av den konkrete stegimplementasjonen.

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: Behandling
  instances:
  - instanceRole: targetBehandling
    identity:
      input: path.behandlingId
      binding: Behandling.id
    stateTransitions:
    - stateDimension: lifecycleStatus
      sourceMapping:
        fields:
        - Behandling.status
        interpretation: 源码枚举字段表示业务生命周期
      trigger:
        branch: 第 4 节对应的成功持久化分支
        step: 1
      from:
        kind: PREDICATE
        expression: status == UTREDES and decision guards pass
      continuity: CONSTRAINT_BASED
      to:
        kind: EXACT
        state: FATTER_VEDTAK
      guards:
      - 第 2、4 节列出的权限、存在性、可编辑性和业务校验
      outcome: SUCCESS
      transaction:
        boundary: LOCAL_TRANSACTION
        committedBeforeHttpSuccess: true
        rollbackOnLocalFailure: true
      asyncBoundary: SYNCHRONOUS_LOCAL
      evidence: &id001
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/BehandlingStegController.kt
        lines: 133-153
        fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/SendTilBeslutter.kt
        lines: 67-87
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/StegService.kt
        lines: 306-326
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/SendTilBeslutter.kt
        lines: 42-62
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/totrinnskontroll/TotrinnskontrollService.kt
        lines: 26-46
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/BehandlingService.kt
        lines: 223-243
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
    dataMutations: []
    observations: []
observations:
- objectType: Oppgave
  instanceRole: observedOppgave
  identity:
    input: path.behandlingId
    binding: Oppgave.id 或查询关联键
  reason: 本 Endpoint 对该对象只读取、校验、构造响应或关联异步后续，未确认同步本地状态转移
  evidence: *id001
sourceVerifiedPersistence:
  summary: Oppretter totrinnskontroll, logg, steg/status `FATTER_VEDTAK` og relevante Oppgave-tasks. Automatisk gren kan i tillegg oppdatere vedtak/beslutning og lagre iverksett-, journalførings- eller ferdigstillingstask.
  evidence: *id001
transactionFacts:
  boundary: LOCAL_TRANSACTION
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: true
  partialSuccessPossible: true
  detail: '`OpprettOppgaveTask` og `FerdigstillOppgaver` utfører Oppgave-operasjonene senere. Automatisk beslutning kan også opprette videre økonomi-/brev-/ferdigstillingstask. HTTP 200 med utvidet behandling etter at lokale steg og tasks er committet. Alle validerings-/persistensfeil ruller tilbake denne transaksjonen. Taskresultater og eksterne effekter kommer senere; responsbygging kan feile etter commit.'
asyncContinuations:
- boundary: SYNCHRONOUS_OR_EXTERNAL_CONTINUATION
  facts: '`OpprettOppgaveTask` og `FerdigstillOppgaver` utfører Oppgave-operasjonene senere. Automatisk beslutning kan også opprette videre økonomi-/brev-/ferdigstillingstask.'
  endpointCommittedEffectsOnly: true
unresolvedPreStates: []
```

## POST /api/behandlinger/{behandlingId}/steg/behandlingsresultat

- **Operation ID:** `utledBehandlingsresultat`
- **Handler:** `BehandlingStegController.utledBehandlingsresultat`
- **Type:** `SYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Validerer beregningsgrunnlaget, utleder og lagrer behandlingsresultat/vedtaksperioder, og enten oppdaterer økonomisimulering eller markerer behandlingen klar for direkte iverksetting. Manuelt avslag går automatisk gjennom tilbakekrevingssteget.

### 2. Input og validering

Bare `behandlingId`; minst `SAKSBEHANDLER`. StegService validerer tilgang, rolle, vent/lås og rekkefølge. Prevalideringen kontrollerer blant annet barns vilkår, regelverk, satser, perioder/beløp, endrede utbetalinger og særkrav for migrering; enkelte ikke-sats automatiske behandlinger hopper over prevalideringen.

### 3. Felles kallkjede

Rolle → behandling → `StegService.håndterBehandlingsresultat` → `BehandlingsresultatSteg.preValiderSteg` → utled/lagre resultat → oppdater vedtaksperioder → beregn endring mot forrige økonomigrunnlag → direkte iverksetting eller `SimuleringService.oppdaterSimuleringPåBehandling` → neste steg → ved manuelt `AVSLÅTT` også `VurderTilbakekrevingSteg` → bygg utvidet behandling.

### 4. Reelle grener

Automatisk migrering settes direkte `INNVILGET`; øvrige utleder resultat. Behandlinger uten vedtaksbrev hopper over vedtaksperioder. Direkte-iverksettbare resultat/småbarnstillegg setter status `IVERKSETTER_VEDTAK`; ellers hentes og lagres ny simulering. Manuelt avslag vurderer tilbakekreving umiddelbart. Omregningssak som ikke blir `FORTSATT_INNVILGET` og ugyldige migreringsresultat avvises.

### 5. Lesing

Leser person-/vilkårs-/tilkjent-ytelse-/endret-utbetaling-grunnlag, forrige iverksatte behandling, aktivt vedtak/perioder, eksisterende simulering og eventuell ekstern tilbakekrevingsstatus.

### 6. Lokal persistensvirkning

Oppdaterer behandlingsresultat, endringstidspunkt, vedtaksperioder, status og steg. Simuleringsgrenen erstatter lokale økonomisimuleringsmottakere. Avslagsgrenen kan erstatte tilbakekrevingsrad.

### 7. Kall til andre tjenester

Simuleringsgrenen kaller familie-oppdrag for simulering. Automatisk tilbakekrevingsvurdering kan spørre familie-tilbake om åpen behandling.

### 8. Asynkrone ettervirkninger

Ingen task opprettes direkte i dette steget.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med oppdatert behandling. Hele lokale resultat-/periode-/simulerings-/tilbakekrevings- og stegendringen deltar i stegtransaksjonen. Ekstern simulering/statuslesing kan ikke rulles tilbake; responsbygging skjer etter commit.

### 10. Usikkerheter

Ingen uavklart kontrollflyt; konkret resultat og neste steg er datadrevet.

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
      change: Oppdaterer behandlingsresultat, endringstidspunkt, vedtaksperioder, status og steg. Simuleringsgrenen erstatter lokale økonomisimuleringsmottakere. Avslagsgrenen kan erstatte tilbakekrevingsrad.
      reasonNotState: 源码未证明这些字段构成独立有限业务状态维度
    observations: []
observations: null
sourceVerifiedPersistence:
  summary: Oppdaterer behandlingsresultat, endringstidspunkt, vedtaksperioder, status og steg. Simuleringsgrenen erstatter lokale økonomisimuleringsmottakere. Avslagsgrenen kan erstatte tilbakekrevingsrad.
  evidence:
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/BehandlingStegController.kt
    lines: 104-124
    fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/StegService.kt
    lines: 273-293
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandlingsresultat/BehandlingsresultatSteg.kt
    lines: 57-77
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/simulering/SimuleringService.kt
    lines: 150-170
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
transactionFacts:
  boundary: LOCAL_TRANSACTION
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: true
  partialSuccessPossible: true
  detail: Ingen task opprettes direkte i dette steget. HTTP 200 med oppdatert behandling. Hele lokale resultat-/periode-/simulerings-/tilbakekrevings- og stegendringen deltar i stegtransaksjonen. Ekstern simulering/statuslesing kan ikke rulles tilbake; responsbygging skjer etter commit.
asyncContinuations: []
unresolvedPreStates: []
```

## GET /api/behandlinger/{behandlingId}/steg/behandlingsresultat/valider

- **Operation ID:** `validerBehandlingsresultat`
- **Handler:** `BehandlingStegController.validerBehandlingsresultat`
- **Type:** `READ_ONLY`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Kjører bare `BehandlingsresultatSteg` sin prevalidering og svarer `true` dersom alle kontroller passerer; det utleder eller lagrer ikke resultat.

### 2. Input og validering

`behandlingId`; krever minst `VEILEDER`. Metoden kaller stegets `preValiderSteg` direkte og går ikke gjennom `StegService.håndterSteg`; den utfører derfor ikke behandlingstilgang/audit, vent-, lås-, stegrekkefølge- eller stegets ordinære rollevalidering. Domenevalideringene er de samme som før resultatutledning, med samme tidlige retur for ikke-sats automatisk behandling.

### 3. Felles kallkjede

Rolle → `BehandlingHentOgPersisterService.hent` → hent `BehandlingsresultatSteg` → `preValiderSteg` → person/vilkår/tilkjent ytelse/endret utbetaling/migreringskontroller → `Ressurs.success(true)`.

### 4. Reelle grener

Ikke-sats automatisk behandling returnerer fra prevalideringen uten de øvrige domenekontrollene og gir `true`. Andre behandlinger gir `true` bare hvis alle relevante vilkårs-, sats-, periode-, beløps- og endringskontroller passerer; første feil avbryter.

### 5. Lesing

Leser behandling, person- og vilkårsgrunnlag, tilkjent ytelse og endrede utbetalinger samt forrige behandling ved migreringskontroll.

### 6. Lokal persistensvirkning

Ingen domeneskriving.

### 7. Kall til andre tjenester

Ingen; valideringene er repository-/minnebaserte.

### 8. Asynkrone ettervirkninger

Ingen.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med `true` ved passering; funksjonelle/tekniske valideringsfeil propageres. Lesingene har ingen eksplisitt felles transaksjon.

### 10. Usikkerheter

Ingen.

### 11. 对象状态事实

```yaml
objectStateFacts: []
observations:
- objectType: Behandling
  instanceRole: observedBehandling
  identity:
    input: path.behandlingId
    binding: Behandling.id 或查询关联键
  reason: 本 Endpoint 对该对象只读取、校验、构造响应或关联异步后续，未确认同步本地状态转移
  evidence: &id001
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/BehandlingStegController.kt
    lines: 81-101
    fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/StegService.kt
    lines: 436-456
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/BehandlingHentOgPersisterService.kt
    lines: 39-59
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
sourceVerifiedPersistence:
  summary: Ingen domeneskriving.
  evidence: *id001
transactionFacts:
  boundary: READ_ONLY_OR_EXTERNAL_BOUNDARY
  committedBeforeHttpSuccess: false
  rollbackOnLocalFailure: false
  partialSuccessPossible: false
  detail: Ingen. HTTP 200 med `true` ved passering; funksjonelle/tekniske valideringsfeil propageres. Lesingene har ingen eksplisitt felles transaksjon.
asyncContinuations: []
unresolvedPreStates: []
```

## POST /api/behandlinger/{behandlingId}/steg/vilkårsvurdering

- **Operation ID:** `validerVilkårsvurdering`
- **Handler:** `BehandlingStegController.validerVilkårsvurdering`
- **Type:** `SYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Validerer vilkårsvurderingen, regenererer tilkjent ytelse, tilpasser EØS-kompetanser og behandlingstema, og flytter behandlingen til resultatsteget. Automatisk behandling fortsetter også gjennom behandlingsresultat i samme kall.

### 2. Input og validering

Bare `behandlingId`; krever `SAKSBEHANDLER`. StegService validerer behandlingstilgang, rolle, vent/lås og rekkefølge. Prevalidering kontrollerer dødsfallsdato, blandet regelverk og 18-årsvilkår mot aktivt person-/vilkårsgrunnlag.

### 3. Felles kallkjede

Rolle → behandling → transaksjonell `StegService.håndterVilkårsvurdering` → `VilkårsvurderingSteg.preValiderSteg` → eventuelt initier vilkår for fødselshendelse → tilbakestill senere data → `BeregningService.genererTilkjentYtelseFraVilkårsvurdering` → `TilpassKompetanserTilRegelverkService` → oppdater behandlingstema/steg → automatisk gren `håndterBehandlingsresultat` → bygg utvidet behandling.

### 4. Reelle grener

Dødsfallsårsak utløser ekstra kontroll. Fødselshendelse initierer vilkårsvurdering fra forrige vedtatte behandling. Automatisk behandling kjører videre gjennom resultatutledning/simulering; manuell behandling stopper på neste steg. Regelverks-/vilkårs-/beregningsfeil avbryter alt.

### 5. Lesing

Leser behandling, aktivt person- og vilkårsgrunnlag, forrige vedtatte behandling, kompetanser, beregningsgrunnlag og behandlingstema. Automatisk gren leser i tillegg hele behandlingsresultat- og simuleringsgrunnlaget.

### 6. Lokal persistensvirkning

Kan initialisere/erstatte vilkårsvurdering, tilbakestille senere behandlingsdata, regenerere tilkjent ytelse, justere kompetanser og behandlingstema samt oppdatere steg. Automatisk gren lagrer også resultat, vedtaksperioder/status og eventuell simulering/tilbakekreving.

### 7. Kall til andre tjenester

Den direkte vilkårsgrenen er basert på lagret grunnlag. Automatisk resultatsgren kan kalle familie-oppdrag for simulering og familie-tilbake for åpen tilbakekreving.

### 8. Asynkrone ettervirkninger

Ingen task opprettes direkte.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med utvidet behandling. Alle lokale endringer i vilkårs- og eventuell resultatkjede skjer i samme transaksjon og rulles tilbake ved feil; eksterne lesninger/simulering er ikke rollbackbare. Responsbygging skjer etter commit.

### 10. Usikkerheter

Ingen uavklart kildekodegren; automatisk videreføring avhenger av behandlingsflagget og grunnlaget.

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
      change: Kan initialisere/erstatte vilkårsvurdering, tilbakestille senere behandlingsdata, regenerere tilkjent ytelse, justere kompetanser og behandlingstema samt oppdatere steg. Automatisk gren lagrer også resultat, vedtaksperioder/status og eventuell simulering/tilbakekreving.
      reasonNotState: 源码未证明这些字段构成独立有限业务状态维度
    observations: []
observations: null
sourceVerifiedPersistence:
  summary: Kan initialisere/erstatte vilkårsvurdering, tilbakestille senere behandlingsdata, regenerere tilkjent ytelse, justere kompetanser og behandlingstema samt oppdatere steg. Automatisk gren lagrer også resultat, vedtaksperioder/status og eventuell simulering/tilbakekreving.
  evidence:
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/BehandlingStegController.kt
    lines: 68-88
    fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/StegService.kt
    lines: 257-277
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/VilkårsvurderingSteg.kt
    lines: 31-51
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/beregning/BeregningService.kt
    lines: 216-236
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
transactionFacts:
  boundary: LOCAL_TRANSACTION
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: true
  partialSuccessPossible: true
  detail: Ingen task opprettes direkte. HTTP 200 med utvidet behandling. Alle lokale endringer i vilkårs- og eventuell resultatkjede skjer i samme transaksjon og rulles tilbake ved feil; eksterne lesninger/simulering er ikke rollbackbare. Responsbygging skjer etter commit.
asyncContinuations: []
unresolvedPreStates: []
```
