# ArbeidsfordelingController

## PUT /api/arbeidsfordeling/{behandlingId}

- **Operation ID:** `endreBehandlendeEnhet`
- **Handler:** `ArbeidsfordelingController.endreBehandlendeEnhet`
- **Type:** `SYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Overstyrer behandlende NAV-enhet manuelt på én behandling. Ved reell endring av enhetsnummer opprettes behandlingslogg og alle ikke lokalt ferdigstilte oppgaver forsøkes flyttet til den nye enheten. Behandlingsstatistikk mellomlagres på nytt, og oppdatert utvidet behandling returneres.

### 2. Input og validering

Path-parameteren er `behandlingId: Long`. Body er `RestEndreBehandlendeEnhet(enhetId: String, begrunnelse: String)` uten Bean Validation-annotasjoner. Kallet krever minst `SAKSBEHANDLER`, handlingstilgang for «Endre behandlende enhet» og behandlingstilgang med audit-event `UPDATE`. Tom eller blank begrunnelse gir `FunksjonellFeil` med frontendmeldingen «Du må skrive en begrunnelse for endring av enhet». `enhetId` har ingen lokal format- eller blankvalidering; gyldighet avklares indirekte når enheten hentes eksternt.

### 3. Felles kallkjede

`TilgangService.verifiserHarTilgangTilHandling` → `TilgangService.validerTilgangTilBehandling` → `BehandlingHentOgPersisterService.hent` → transaksjonell `ArbeidsfordelingService.manueltOppdaterBehandlendeEnhet` → `ArbeidsfordelingPåBehandlingRepository.finnArbeidsfordelingPåBehandling` → `IntegrasjonClient.hentEnhet` → `ArbeidsfordelingPåBehandlingRepository.save` → ved endret enhet `LoggService.opprettBehandlendeEnhetEndret` og `OppgaveService.endreTilordnetEnhetPåOppgaverForBehandling` → `SaksstatistikkEventPublisher.publiserBehandlingsstatistikk` → synkron `SaksstatistikkEventListener`/`SaksstatistikkMellomlagringRepository.save` → etter servicekallet `UtvidetBehandlingService.lagRestUtvidetBehandling`.

### 4. Reelle grener

Tilgangsavslag, blank begrunnelse, manglende behandling eller manglende arbeidsfordelingsrad stopper kallet. Når gammelt og nytt enhetsnummer er likt, lagres likevel enhetsnavn og `manueltOverstyrt=true`, og statistikk oppdateres, men det opprettes ingen endringslogg og ingen oppgaver flyttes. Ved forskjellig enhetsnummer opprettes logg og hver uferdige lokale oppgave behandles: en eksternt ferdigstilt `VurderLivshendelse` markeres lokalt ferdigstilt; alle andre, også andre eksternt ferdigstilte oppgavetyper, sendes til ekstern endring av enhet. Statistikklagring uteblir bare dersom mappingen returnerer `null` eller en tidligere feil avbryter flyten.

### 5. Lesing

Leser rolle-/behandlingstilgang, behandling, eksisterende `ArbeidsfordelingPåBehandling`, enhetsnavn via familie-integrasjoner, lokale ikke-ferdigstilte `DbOppgave`-rader og hver tilsvarende eksterne oppgave. Saksstatistikkmappingen og den avsluttende responsbyggingen leser omfattende lokale behandlingsdata, blant annet person-, søknads-, vilkårs-, vedtaks-, ytelses-, EØS-, tilbakekrevings-, vent-, brev- og arbeidsfordelingsgrunnlag.

### 6. Lokal persistensvirkning

Oppdaterer arbeidsfordelingsraden med nytt enhetsnummer/navn og `manueltOverstyrt=true`. Ved reell enhetsendring lagres en `BEHANDLENDE_ENHET_ENDRET`-logg med fra-/til-enhet, rolle og begrunnelse. Eksternt ferdigstilte `VurderLivshendelse`-oppgaver får `DbOppgave.erFerdigstilt=true`; entiteten er hentet i samme transaksjon og endringen flushes ved commit. Den synkrone statistikklisteneren kan lagre en ny `SaksstatistikkMellomlagring` av type `BEHANDLING`.

### 7. Kall til andre tjenester

`IntegrasjonClient.hentEnhet` gjør ved cache-miss GET mot familie-integrasjoner `/arbeidsfordeling/nav-kontor/{enhetId}`. For hver aktuell oppgave hentes ekstern oppgavestatus; oppgaver som skal flyttes PATCH-es via `/oppgave/{oppgaveId}/enhet/{nyEnhet}?fjernMappeFraOppgave=true`. Tilgangskontrollen kan også bruke familie-integrasjoner ved cache-miss. Responsbyggingen er repository-basert i den fulgte kjeden.

### 8. Asynkrone ettervirkninger

Ingen task eller producer opprettes. Spring-applikasjonseventet for saksstatistikk håndteres synkront av `ApplicationListener`; det er derfor del av samme servicekall og transaksjon, ikke en senere asynkron effekt.

### 9. Retur, feil og transaksjonssynlighet

Ved suksess returneres HTTP 200 med `Ressurs.success(RestUtvidetBehandling)`. Tilgangsfeil, den eksplisitte begrunnelsesfeilen, `Feil` ved manglende arbeidsfordeling, ekstern enhets-/oppgavefeil og repository-/mappingfeil propageres. Arbeidsfordeling, logg, managed oppgavestatus og statistikk skjer i `manueltOppdaterBehandlendeEnhet` sin transaksjon og rulles tilbake samlet ved feil. Eksterne oppgaveendringer er ikke transaksjonelle med databasen og kan allerede være utført hvis et senere kall feiler. `lagRestUtvidetBehandling` kjøres etter at servicetransaksjonen er returnert; feil under responsbyggingen kan derfor gi feilrespons etter at lokale endringer er committet.

### 10. Usikkerheter

Ingen uavklart kildekodegren. Resultatet av eksterne tilgangs-, enhets- og oppgavekall avhenger av runtime-data, men kallested og lokal håndtering er kildebekreftet.

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: Arbeidsfordeling
  instances:
  - instanceRole: targetArbeidsfordeling
    identity:
      input: path.behandlingId through repository association
      binding: Arbeidsfordeling.id or association key
    stateTransitions: []
    dataMutations:
    - field: Arbeidsfordeling persisted fields
      change: Oppdaterer arbeidsfordelingsraden med nytt enhetsnummer/navn og `manueltOverstyrt=true`. Ved reell enhetsendring lagres en `BEHANDLENDE_ENHET_ENDRET`-logg med fra-/til-enhet, rolle og begrunnelse. Eksternt ferdigstilte `VurderLivshendelse`-oppgaver får `DbOppgave.erFerdigstilt=true`; entiteten er hentet i samme transaksjon og endringen flushes ved commit. Den synkrone statistikklisteneren kan lagre en ny `SaksstatistikkMellomlagring` av type `BEHANDLING`.
      reasonNotState: 源码未证明这些字段构成独立有限业务状态维度
    observations: []
observations:
- objectType: Behandling
  instanceRole: observedBehandling
  identity:
    input: path.behandlingId
    binding: Behandling.id 或查询关联键
  reason: 本 Endpoint 对该对象只读取、校验、构造响应或关联异步后续，未确认同步本地状态转移
  evidence: &id001
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/arbeidsfordeling/ArbeidsfordelingController.kt
    lines: 33-53
    fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
  - path: src/main/kotlin/no/nav/familie/ba/sak/sikkerhet/TilgangService.kt
    lines: 33-53
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/sikkerhet/TilgangService.kt
    lines: 64-84
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/BehandlingHentOgPersisterService.kt
    lines: 39-59
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/arbeidsfordeling/ArbeidsfordelingService.kt
    lines: 37-57
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/arbeidsfordeling/domene/ArbeidsfordelingPåBehandlingRepository.kt
    lines: 8-28
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
- objectType: Oppgave
  instanceRole: observedOppgave
  identity:
    input: path.behandlingId
    binding: Oppgave.id 或查询关联键
  reason: 本 Endpoint 对该对象只读取、校验、构造响应或关联异步后续，未确认同步本地状态转移
  evidence: *id001
- objectType: DbOppgave
  instanceRole: observedDbOppgave
  identity:
    input: path.behandlingId
    binding: DbOppgave.id 或查询关联键
  reason: 本 Endpoint 对该对象只读取、校验、构造响应或关联异步后续，未确认同步本地状态转移
  evidence: *id001
sourceVerifiedPersistence:
  summary: Oppdaterer arbeidsfordelingsraden med nytt enhetsnummer/navn og `manueltOverstyrt=true`. Ved reell enhetsendring lagres en `BEHANDLENDE_ENHET_ENDRET`-logg med fra-/til-enhet, rolle og begrunnelse. Eksternt ferdigstilte `VurderLivshendelse`-oppgaver får `DbOppgave.erFerdigstilt=true`; entiteten er hentet i samme transaksjon og endringen flushes ved commit. Den synkrone statistikklisteneren kan lagre en ny `SaksstatistikkMellomlagring` av type `BEHANDLING`.
  evidence: *id001
transactionFacts:
  boundary: LOCAL_TRANSACTION
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: true
  partialSuccessPossible: false
  detail: Ingen task eller producer opprettes. Spring-applikasjonseventet for saksstatistikk håndteres synkront av `ApplicationListener`; det er derfor del av samme servicekall og transaksjon, ikke en senere asynkron effekt. Ved suksess returneres HTTP 200 med `Ressurs.success(RestUtvidetBehandling)`. Tilgangsfeil, den eksplisitte begrunnelsesfeilen, `Feil` ved manglende arbeidsfordeling, ekstern enhets-/oppgavefeil og repository-/mappingfeil propageres. Arbeidsfordeling, logg, managed oppgavestatus og statistikk skjer i `manueltOppdaterBehandlendeEnhet` sin transaksjon og rulles tilbake samlet ved feil. Eksterne oppgaveendringer er ikke transaksjonelle med databasen og kan allerede være utført hvis et senere kall feiler. `lagRestUtvidetBehandling` kjøres etter at servicetransaksjonen er returnert; feil under responsbyggingen kan derfor gi feilrespons etter at lokale endringer er committet.
asyncContinuations: []
unresolvedPreStates: []
```
