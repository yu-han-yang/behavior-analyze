# VedtakOmOvergangsstønadController

## POST /api/overgangsstonad

- **Operation ID:** `håndterVedtakOmOvergangsstønad`
- **Handler:** `VedtakOmOvergangsstønadController.håndterVedtakOmOvergangsstønad`
- **Type:** `ASYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Tar imot varsel for én person om endret vedtak om overgangsstønad og lagrer en task som senere undersøker om endringen påvirker småbarnstillegg i barnetrygd. Ved påvirkning forsøker taskkjeden å opprette og behandle en automatisk revurdering; enkelte grener oppretter i stedet manuell oppgave.

### 2. Input og validering

Body er `Personident(ident: String)`. Klassen og feltet har ingen Bean Validation-annotasjoner, så blank ident stoppes ikke i controlleren. Endepunktet krever Azure-token, men gjør ingen eksplisitt rolle-, handling- eller persontilgangskontroll. Identen valideres indirekte først når tasken senere forsøker å finne en aktør med aktiv ident.

### 3. Felles kallkjede

`VedtakOmOvergangsstønadTask.opprettTask(personIdent.ident)` → `TaskRepositoryWrapper.save` → senere `VedtakOmOvergangsstønadTask.doTask` → `PersonidentService.hentAktør` → `AutovedtakStegService.kjørBehandlingSmåbarnstillegg` → `AutovedtakSmåbarnstilleggService.skalAutovedtakBehandles` → normal fagsak/siste iverksatte behandling/lokale ytelsesgrunnlag → `EfSakRestClient.hentPerioderMedFullOvergangsstønad` → sammenlign småbarnstillegg → håndter eventuell åpen behandling → ved videre behandling transaksjonell `AutovedtakSmåbarnstilleggService.kjørBehandling` → `AutovedtakService`/`StegService` → manuell oppgave eller vedtak/totrinnskontroll/`IverksettMotOppdragTask`.

### 4. Reelle grener

Mangler personen normal fagsak, eller mangler fagsaken siste iverksatte behandling, behandles ikke varselet videre. Nye EF-perioder som ikke endrer småbarnstillegg gir samme no-op. En åpen behandling i `UTREDES`, `FATTER_VEDTAK` eller `SATT_PÅ_VENT` får manuell oppgave og stopper autovedtaket; `IVERKSETTER_VEDTAK` eller `SATT_PÅ_MASKINELL_VENT` kaster `RekjørSenereException` med én time; andre statuser gir `Feil`. Ved ny revurdering blir et behandlingsresultat som ikke står i `IVERKSETTER_VEDTAK`, eller manglende entydig vedtaksbegrunnelse, omgjort til manuell behandling med oppgave. Bare den automatiske suksessgrenen oppretter totrinnskontroll, stønadsbrev og iverksett-task.

### 5. Lesing

HTTP-fasen leser ingen domeneinformasjon. Tasken leser personident/aktør, normal fagsak, siste iverksatte og eventuell åpen behandling, person- og tilkjent-ytelsesgrunnlag, endrede utbetalinger, tidligere og nye småbarnstilleggandeler, aktive vedtak og vedtaksperioder. Behandlingskjeden leser i tillegg vilkårs-, beregnings-, arbeidsfordelings- og øvrig grunnlag for revurderingen.

### 6. Lokal persistensvirkning

HTTP-fasen lagrer én task av type `vedtakOmOvergangsstønadTask` med ident som payload og metadata. Tasken kan opprette en automatisk revurdering med årsak `SMÅBARNSTILLEGG`, lagre person-/overgangsstønad-, vilkårs-, beregnings-, vedtaks- og stegdata, oppdatere begrunnelse, opprette logger og automatisk totrinnskontroll samt lagre `IverksettMotOppdragTask`. Manuelle grener omgjør behandlingen til manuell, tilbakestiller steg og lagrer lokal oppgavereferanse/logg gjennom oppgavetjenesten.

### 7. Kall til andre tjenester

Ved manglende lokalt identoppslag kan `PersonidentService` hente identer fra PDL. `EfSakRestClient` POST-er identen til EF-sak `/ekstern/perioder/full-overgangsstonad`. Nye behandlingssteg kan bruke PDL, Infotrygd og familie-integrasjoner/arbeidsfordeling. Manuelle grener oppretter oppgave gjennom familie-integrasjoner/Oppgave. Den senere iverksett-tasken sender vedtak til Oppdrag.

### 8. Asynkrone ettervirkninger

Første task har `maxAntallFeil=3`; midlertidig åpen behandling kan eksplisitt flytte neste forsøk én time frem. Automatisk suksess lagrer `IverksettMotOppdragTask`, som senere venter på økonomistatus og ved completion oppretter status-fra-Oppdrag- og Bisys-tasks. Manuelle grener etterlater behandling og oppgave til saksbehandling.

### 9. Retur, feil og transaksjonssynlighet

Når første task er lagret returnerer controlleren `Ressurs.success("Ok", "Ok")`; senere beslutning eller feil vises ikke i responsen. Tasklagringsfeil propageres synkront. Ident-, PDL-, EF-, repository-, behandlings- og oppgavefeil oppstår senere og håndteres av taskrammeverket/retry-reglene. Den automatiske behandlingsdelen kjøres i `AutovedtakSmåbarnstilleggService.kjørBehandling` sin transaksjon, slik at dens lokale behandling/vedtak/videre task rulles tilbake samlet ved feil. Eksterne EF-/PDL-lesninger og oppgave-/senere Oppdrag-kall er ikke atomiske med lokal database, og HTTP-transaksjonen er helt adskilt fra taskkjøringen.

### 10. Usikkerheter

Ingen uavklart kildekodegren. Om identen må slås opp i PDL, om EF-endringen påvirker ytelsen, og hvilken automatisk/manuell gren som velges, bestemmes av runtime-data og eksterne svar.

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: VedtakOmOvergangsstønadTask
  instances:
  - instanceRole: createdTask
    identity:
      input: generated task id; payload/properties carry correlation
      binding: VedtakOmOvergangsstønadTask.id and payload/properties
    stateTransitions:
    - stateDimension: executionLifecycle
      sourceMapping:
        fields:
        - VedtakOmOvergangsstønadTask.id
        - VedtakOmOvergangsstønadTask.type
        - VedtakOmOvergangsstønadTask.triggerTid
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
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/autovedtak/småbarnstillegg/VedtakOmOvergangsstønadController.kt
        lines: 21-41
        fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
      - path: src/main/kotlin/no/nav/familie/ba/sak/task/VedtakOmOvergangsstønadTask.kt
        lines: 43-63
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/config/TaskRepositoryWrapper.kt
        lines: 17-37
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/task/VedtakOmOvergangsstønadTask.kt
        lines: 24-44
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/personident/PersonidentService.kt
        lines: 76-96
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/autovedtak/AutovedtakStegService.kt
        lines: 94-114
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
- objectType: Task
  instanceRole: observedTask
  identity:
    input: generated task id; payload/properties carry correlation
    binding: Task.id 或查询关联键
  reason: 本 Endpoint 对该对象只读取、校验、构造响应或关联异步后续，未确认同步本地状态转移
  evidence: *id001
sourceVerifiedPersistence:
  summary: HTTP-fasen lagrer én task av type `vedtakOmOvergangsstønadTask` med ident som payload og metadata. Tasken kan opprette en automatisk revurdering med årsak `SMÅBARNSTILLEGG`, lagre person-/overgangsstønad-, vilkårs-, beregnings-, vedtaks- og stegdata, oppdatere begrunnelse, opprette logger og automatisk totrinnskontroll samt lagre `IverksettMotOppdragTask`. Manuelle grener omgjør behandlingen til manuell, tilbakestiller steg og lagrer lokal oppgavereferanse/logg gjennom oppgavetjenesten.
  evidence: *id001
transactionFacts:
  boundary: LOCAL_TRANSACTION
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: true
  partialSuccessPossible: false
  detail: Første task har `maxAntallFeil=3`; midlertidig åpen behandling kan eksplisitt flytte neste forsøk én time frem. Automatisk suksess lagrer `IverksettMotOppdragTask`, som senere venter på økonomistatus og ved completion oppretter status-fra-Oppdrag- og Bisys-tasks. Manuelle grener etterlater behandling og oppgave til saksbehandling. Når første task er lagret returnerer controlleren `Ressurs.success("Ok", "Ok")`; senere beslutning eller feil vises ikke i responsen. Tasklagringsfeil propageres synkront. Ident-, PDL-, EF-, repository-, behandlings- og oppgavefeil oppstår senere og håndteres av taskrammeverket/retry-reglene. Den automatiske behandlingsdelen kjøres i `AutovedtakSmåbarnstilleggService.kjørBehandling` sin transaksjon, slik at dens lokale behandling/vedtak/videre task rulles tilbake samlet ved feil. Eksterne EF-/PDL-lesninger og oppgave-/senere Oppdrag-kall er ikke atomiske med lokal database, og HTTP-transaksjonen er helt adskilt fra taskkjøringen.
asyncContinuations:
- boundary: AFTER_HTTP_COMMIT
  facts: Første task har `maxAntallFeil=3`; midlertidig åpen behandling kan eksplisitt flytte neste forsøk én time frem. Automatisk suksess lagrer `IverksettMotOppdragTask`, som senere venter på økonomistatus og ved completion oppretter status-fra-Oppdrag- og Bisys-tasks. Manuelle grener etterlater behandling og oppgave til saksbehandling.
  endpointCommittedEffectsOnly: true
unresolvedPreStates: []
```
