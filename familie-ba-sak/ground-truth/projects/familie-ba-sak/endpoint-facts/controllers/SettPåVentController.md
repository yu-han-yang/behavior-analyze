# SettPåVentController

## PUT /api/sett-på-vent/{behandlingId}/fortsettbehandling

- **Operation ID:** `gjenopptaBehandling`
- **Handler:** `SettPåVentController.gjenopptaBehandling`
- **Type:** `SYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Tar en manuelt ventende behandling av vent, setter åpne oppgavefrister til neste dag og setter behandlingsstatus tilbake til `UTREDES`.

### 2. Input og validering

`behandlingId: Long`. Krever behandlingstilgang med audit-event `UPDATE` og minst `SAKSBEHANDLER` for handlingen «Sett behandling på vent». Det må finnes en aktiv `SettPåVent`-rad, og behandlingsstatus må være `SATT_PÅ_VENT`; maskinell vent og andre statuser avvises med egne feil.

### 3. Felles kallkjede

Tilgang/rolle → transaksjonell `SettPåVentService.gjenopptaBehandling` → hent behandling og aktiv vent-rad → valider status → logg → marker vent-rad inaktiv/tid tatt av vent → `SaksstatistikkEventPublisher`/synkron listener → lagre vent-rad → `OppgaveService.settFristÅpneOppgaverPåBehandlingTil` → sett status `UTREDES` og flush → `UtvidetBehandlingService.lagRestUtvidetBehandling`.

### 4. Reelle grener

Manglende aktiv vent-rad gir funksjonell feil. `SATT_PÅ_MASKINELL_VENT` gir melding om senere gjenopptak; alle andre feilstatuser gir generell statusfeil. For hver lokal uferdig oppgave ignoreres ekstern avsluttet oppgave, manglende ekstern ID logges, og øvrige får frist i morgen.

### 5. Lesing

Leser tilgangsgrunnlag, behandling, aktiv vent-rad, lokale uferdige oppgaver og hver ekstern oppgave; responsen leser hele utvidet behandlingsgrunnlag.

### 6. Lokal persistensvirkning

Lagrer gjenopptakelseslogg, setter vent-raden `aktiv=false` og `tidTattAvVent=LocalDate.now()`, lagrer saksstatistikkmellomlagring og endrer behandlingens status til `UTREDES`.

### 7. Kall til andre tjenester

Henter og PATCH-er åpne oppgaver via familie-integrasjoner/Oppgave. Tilgang kan kalle familie-integrasjoner ved cache-miss.

### 8. Asynkrone ettervirkninger

Ingen task eller producer. Saksstatistikk-eventet håndteres synkront.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med oppdatert utvidet behandling. Lokale vent-/behandling-/logg-/statistikkendringer inngår i én transaksjon. Eksterne oppgavepatcher er ikke rollbackbare dersom et senere kall eller lokal commit feiler. Statistikkeventet publiseres etter at vent-objektet er gjort inaktivt, men før status settes til `UTREDES`, så den synkrone mappingen kan representere denne mellomtilstanden. Responsbyggingen skjer etter commit.

### 10. Usikkerheter

Ingen uavklart kildekodegren; konkret oppgaveutfall avhenger av ekstern status.

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: SettPåVent
  instances:
  - instanceRole: currentSettPåVent
    identity:
      input: path.behandlingId through repository association
      binding: SettPåVent.id or association key
    stateTransitions:
    - stateDimension: activeStatus
      sourceMapping:
        fields:
        - SettPåVent.aktiv
        interpretation: true/ACTIVE 表示活动，false/INACTIVE 表示保留历史但不再活动
      trigger:
        branch: 第 4 节对应的成功持久化分支
        step: 1
      from:
        kind: EXACT
        state: ACTIVE
      to:
        kind: EXACT
        state: INACTIVE
      guards:
      - 第 2、4 节列出的权限、存在性、可编辑性和业务校验
      outcome: SUCCESS
      transaction:
        boundary: LOCAL_TRANSACTION
        committedBeforeHttpSuccess: true
        rollbackOnLocalFailure: true
      asyncBoundary: SYNCHRONOUS_LOCAL
      evidence: &id001
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/settpåvent/SettPåVentController.kt
        lines: 58-78
        fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/settpåvent/SettPåVentService.kt
        lines: 93-113
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/oppgave/OppgaveService.kt
        lines: 296-316
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/UtvidetBehandlingService.kt
        lines: 68-88
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
    dataMutations: []
    observations: []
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
        kind: EXACT
        state: SATT_PÅ_VENT
      to:
        kind: EXACT
        state: UTREDES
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
  summary: Lagrer gjenopptakelseslogg, setter vent-raden `aktiv=false` og `tidTattAvVent=LocalDate.now()`, lagrer saksstatistikkmellomlagring og endrer behandlingens status til `UTREDES`.
  evidence: *id001
transactionFacts:
  boundary: LOCAL_TRANSACTION
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: true
  partialSuccessPossible: true
  detail: Ingen task eller producer. Saksstatistikk-eventet håndteres synkront. HTTP 200 med oppdatert utvidet behandling. Lokale vent-/behandling-/logg-/statistikkendringer inngår i én transaksjon. Eksterne oppgavepatcher er ikke rollbackbare dersom et senere kall eller lokal commit feiler. Statistikkeventet publiseres etter at vent-objektet er gjort inaktivt, men før status settes til `UTREDES`, så den synkrone mappingen kan representere denne mellomtilstanden. Responsbyggingen skjer etter commit.
asyncContinuations: []
unresolvedPreStates: []
```

## PUT /api/sett-på-vent/{behandlingId}

- **Operation ID:** `oppdaterSettBehandlingPåVent`
- **Handler:** `SettPåVentController.oppdaterSettBehandlingPåVent`
- **Type:** `SYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Endrer frist og/eller årsak på en aktiv venting og forskyver fristen på alle åpne oppgaver med samme differanse som ventefristen ble endret.

### 2. Input og validering

`behandlingId` og `RestSettPåVent(frist: LocalDate, årsak: AVVENTER_DOKUMENTASJON)`. Krever behandlingstilgang `UPDATE` og `SAKSBEHANDLER`. Aktiv vent-rad må finnes. Identisk frist/årsak avvises; frist før dagens dato avvises. Koden krever ikke eksplisitt at behandlingens status fortsatt er `SATT_PÅ_VENT`.

### 3. Felles kallkjede

Tilgang/rolle → `SettPåVentService.oppdaterSettBehandlingPåVent` → hent behandling/aktiv vent-rad → valider → endringslogg → muter frist/årsak → synkron saksstatistikkmapping → repository-save → beregn `Period.between(gammelFrist, nyFrist)` → hent og oppdater eksterne oppgaver → bygg utvidet behandling.

### 4. Reelle grener

Lik input gir funksjonell feil. Loggen inkluderer bare feltene som faktisk endres. Frist kan flyttes både frem og tilbake så lenge ny dato ikke er før i dag; samme positive/negative periode anvendes på hver oppgaves eksisterende frist. Oppgaver uten ID/fristrad logges, avsluttede oppgaver ignoreres, resten PATCH-es.

### 5. Lesing

Leser behandling, aktiv vent-rad, lokale uferdige oppgaver, eksterne oppgaver og utvidet responsgrunnlag.

### 6. Lokal persistensvirkning

Oppdaterer aktiv vent-rad, oppretter endringslogg og lagrer ny saksstatistikkmellomlagring. Behandlingsstatus endres ikke.

### 7. Kall til andre tjenester

Henter/PATCH-er oppgaver gjennom familie-integrasjoner/Oppgave; tilgang kan også bruke familie-integrasjoner.

### 8. Asynkrone ettervirkninger

Ingen; saksstatistikklisteneren er synkron.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med utvidet behandling. Lokale endringer er transaksjonelle; eksterne oppgaveoppdateringer består muligvis ved senere rollback. Statistikken mappes etter at den managed vent-entiteten er mutert og før eksplisitt save; samme persistence context kan derfor se de nye verdiene. Responsbyggingen skjer etter commit.

### 10. Usikkerheter

Ingen uavklart kontrollflyt; ekstern oppgavebeholdning bestemmer antall patcher.

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: SettPåVent
  instances:
  - instanceRole: targetSettPVent
    identity:
      input: path.behandlingId through repository association
      binding: SettPåVent.id or association key
    stateTransitions: []
    dataMutations:
    - field: SettPåVent persisted fields
      change: Oppdaterer aktiv vent-rad, oppretter endringslogg og lagrer ny saksstatistikkmellomlagring. Behandlingsstatus endres ikke.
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
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/settpåvent/SettPåVentController.kt
    lines: 43-63
    fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/settpåvent/SettPåVentService.kt
    lines: 63-83
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
sourceVerifiedPersistence:
  summary: Oppdaterer aktiv vent-rad, oppretter endringslogg og lagrer ny saksstatistikkmellomlagring. Behandlingsstatus endres ikke.
  evidence: *id001
transactionFacts:
  boundary: LOCAL_TRANSACTION
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: true
  partialSuccessPossible: true
  detail: Ingen; saksstatistikklisteneren er synkron. HTTP 200 med utvidet behandling. Lokale endringer er transaksjonelle; eksterne oppgaveoppdateringer består muligvis ved senere rollback. Statistikken mappes etter at den managed vent-entiteten er mutert og før eksplisitt save; samme persistence context kan derfor se de nye verdiene. Responsbyggingen skjer etter commit.
asyncContinuations: []
unresolvedPreStates: []
```

## POST /api/sett-på-vent/{behandlingId}

- **Operation ID:** `settBehandlingPåVent`
- **Handler:** `SettPåVentController.settBehandlingPåVent`
- **Type:** `SYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Setter en aktiv behandling med status `UTREDES` på manuell vent til valgt dato og forlenger fristene på åpne oppgaver med perioden fra i dag til ventefristen.

### 2. Input og validering

`behandlingId` og `RestSettPåVent(frist, årsak)`. Krever behandlingstilgang `UPDATE` og `SAKSBEHANDLER`. Det kan ikke allerede finnes aktiv vent-rad; frist kan være i dag, men ikke før i dag; behandlingen må være aktiv og ha status `UTREDES`.

### 3. Felles kallkjede

Tilgang/rolle → transaksjonell `SettPåVentService.settBehandlingPåVent` → hent behandling/aktiv vent → valider → logg → opprett `SettPåVent` → publiser/map saksstatistikk → save → sett status `SATT_PÅ_VENT` og flush → `OppgaveService.forlengFristÅpneOppgaverPåBehandling` → bygg utvidet behandling.

### 4. Reelle grener

Eksisterende aktiv vent, fortidsfrist, feil status eller inaktiv behandling avvises. Frist i dag gir null-dagers forskyvning. Per oppgave logges og hoppes manglende ID/frister over; avsluttede oppgaver ignoreres; øvrige oppdateres med gammel frist pluss beregnet periode.

### 5. Lesing

Leser behandling/aktiv vent, lokale uferdige og eksterne oppgaver, tilgangsgrunnlag og hele utvidet responsgrunnlag.

### 6. Lokal persistensvirkning

Oppretter vent-rad og logg, setter behandlingens status `SATT_PÅ_VENT` og lagrer saksstatistikkmellomlagring.

### 7. Kall til andre tjenester

Henter og PATCH-er oppgaver via familie-integrasjoner/Oppgave; tilgang kan kalle familie-integrasjoner.

### 8. Asynkrone ettervirkninger

Ingen; saksstatistikk-eventet er synkront.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med utvidet behandling. Lokale writes er én transaksjon, mens eksterne oppgavepatcher ikke kan rulles tilbake. `lagreEllerOppdater` publiserer statistikkeventet før den nye vent-raden lagres og før status endres; den synkrone statistikkmappingen kan derfor mellomlagre tilstanden fra før ventingen. Responsbygging skjer etter commit.

### 10. Usikkerheter

Ingen uavklart kildekodegren; konkrete oppgavefrister og integrasjonssvar er runtime-data.

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: SettPåVent
  instances:
  - instanceRole: newSettPåVent
    identity:
      input: generated id; association from path.behandlingId
      binding: SettPåVent.id
    stateTransitions:
    - stateDimension: activeStatus
      sourceMapping:
        fields:
        - SettPåVent.aktiv
        interpretation: true/ACTIVE 表示活动，false/INACTIVE 表示保留历史但不再活动
      trigger:
        branch: 第 4 节对应的成功持久化分支
        step: 1
      from:
        kind: EXACT
        state: NON_EXISTENT
      to:
        kind: EXACT
        state: ACTIVE
      guards:
      - 第 2、4 节列出的权限、存在性、可编辑性和业务校验
      outcome: SUCCESS
      transaction:
        boundary: LOCAL_TRANSACTION
        committedBeforeHttpSuccess: true
        rollbackOnLocalFailure: true
      asyncBoundary: SYNCHRONOUS_LOCAL
      evidence: &id001
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/settpåvent/SettPåVentController.kt
        lines: 28-48
        fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/settpåvent/SettPåVentService.kt
        lines: 42-62
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/oppgave/OppgaveService.kt
        lines: 253-273
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
    dataMutations: []
    observations: []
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
        kind: EXACT
        state: UTREDES
      to:
        kind: EXACT
        state: SATT_PÅ_VENT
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
  summary: Oppretter vent-rad og logg, setter behandlingens status `SATT_PÅ_VENT` og lagrer saksstatistikkmellomlagring.
  evidence: *id001
transactionFacts:
  boundary: LOCAL_TRANSACTION
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: true
  partialSuccessPossible: true
  detail: Ingen; saksstatistikk-eventet er synkront. HTTP 200 med utvidet behandling. Lokale writes er én transaksjon, mens eksterne oppgavepatcher ikke kan rulles tilbake. `lagreEllerOppdater` publiserer statistikkeventet før den nye vent-raden lagres og før status endres; den synkrone statistikkmappingen kan derfor mellomlagre tilstanden fra før ventingen. Responsbygging skjer etter commit.
asyncContinuations: []
unresolvedPreStates: []
```
