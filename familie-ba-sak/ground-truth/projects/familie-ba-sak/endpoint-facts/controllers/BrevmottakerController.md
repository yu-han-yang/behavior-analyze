# BrevmottakerController

## DELETE /api/brevmottaker/{behandlingId}/{mottakerId}

- **Operation ID:** `fjernBrevmottaker`
- **Handler:** `BrevmottakerController.fjernBrevmottaker`
- **Type:** `SYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Sletter én manuelt registrert brevmottaker og lagrer logg om fjerningen, før oppdatert behandling returneres.

### 2. Input og validering

`behandlingId: Long` og `mottakerId: Long`. Krever tilgang til den oppgitte behandlingen med audit-event `DELETE`, minst `SAKSBEHANDLER` og at behandlingen kan redigeres. Mottaker-ID-en må eksistere. Koden validerer ikke at mottakeren faktisk tilhører pathens `behandlingId`.

### 3. Felles kallkjede

Behandlingstilgang/rolle/redigerbarhet → transaksjonell `BrevmottakerService.fjernBrevmottaker(mottakerId)` → `BrevmottakerRepository.findByIdOrNull` → `LoggService.opprettBrevmottakerLogg` → `BrevmottakerRepository.deleteById` → `UtvidetBehandlingService.lagRestUtvidetBehandling(behandlingId)`.

### 4. Reelle grener

Tilgang eller ikke-redigerbar behandling stopper før sletting. Manglende mottaker gir `Feil`. Eksisterende mottaker slettes uavhengig av hvilken behandling den er knyttet til; responsen bygges alltid for pathens behandling.

### 5. Lesing

Leser tilgangs-/behandlingsgrunnlag, brevmottakeren etter global ID og utvidet responsgrunnlag.

### 6. Lokal persistensvirkning

Lagrer «brevmottaker fjernet»-logg knyttet etter mottakerens egne data og sletter mottakerraden.

### 7. Kall til andre tjenester

Bare eventuell ekstern tilgangskontroll ved cache-miss; ingen dokument- eller distribusjonskall.

### 8. Asynkrone ettervirkninger

Ingen.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med utvidet behandling. Logg og sletting er én transaksjon; responsbygging skjer etter commit og kan feile etter at slettingen er varig.

### 10. Usikkerheter

Ingen uavklart kildekodegren. Manglende koblingsvalidering mellom `mottakerId` og `behandlingId` er eksplisitt kildebekreftet.

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: Brevmottaker
  instances:
  - instanceRole: targetBrevmottaker
    identity:
      input: path.mottakerId
      binding: Brevmottaker.id
    stateTransitions:
    - stateDimension: persistenceLifecycle
      sourceMapping:
        fields:
        - repository existence for Brevmottaker.id
        interpretation: repository 保存、查询或删除证明持久化存在性
      trigger:
        branch: 第 4 节对应的成功持久化分支
        step: 1
      from:
        kind: EXACT
        state: EXISTING
      to:
        kind: EXACT
        state: DELETED
      guards:
      - 第 2、4 节列出的权限、存在性、可编辑性和业务校验
      outcome: SUCCESS
      transaction:
        boundary: LOCAL_TRANSACTION
        committedBeforeHttpSuccess: true
        rollbackOnLocalFailure: true
      asyncBoundary: SYNCHRONOUS_LOCAL
      evidence: &id001
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/brev/mottaker/BrevmottakerController.kt
        lines: 48-68
        fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/brev/mottaker/BrevmottakerService.kt
        lines: 44-64
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/logg/LoggService.kt
        lines: 518-538
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/UtvidetBehandlingService.kt
        lines: 68-88
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
    dataMutations: []
    observations: []
observations: null
sourceVerifiedPersistence:
  summary: Lagrer «brevmottaker fjernet»-logg knyttet etter mottakerens egne data og sletter mottakerraden.
  evidence: *id001
transactionFacts:
  boundary: LOCAL_TRANSACTION
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: true
  partialSuccessPossible: true
  detail: Ingen. HTTP 200 med utvidet behandling. Logg og sletting er én transaksjon; responsbygging skjer etter commit og kan feile etter at slettingen er varig.
asyncContinuations: []
unresolvedPreStates: []
```

## GET /api/brevmottaker/{behandlingId}

- **Operation ID:** `hentBrevmottakere`
- **Handler:** `BrevmottakerController.hentBrevmottakere`
- **Type:** `READ_ONLY`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Returnerer alle manuelt registrerte brevmottakere for en behandling som REST-DTO-er.

### 2. Input og validering

`behandlingId: Long`. Krever behandlingstilgang med audit-event `ACCESS` og minst `VEILEDER`.

### 3. Felles kallkjede

Behandlingstilgang/rolle → `BrevmottakerService.hentRestBrevmottakere` → `BrevmottakerRepository.finnBrevMottakereForBehandling` → map alle felt til `RestBrevmottaker`.

### 4. Reelle grener

Ingen rader gir tom liste. Tilgangsavslag eller repositoryfeil propageres.

### 5. Lesing

Leser tilgangsgrunnlag og brevmottakerrader filtrert på behandlingId.

### 6. Lokal persistensvirkning

Ingen domeneskriving; tilgangskontrollen produserer auditspor.

### 7. Kall til andre tjenester

Bare eventuell ekstern tilgangskontroll.

### 8. Asynkrone ettervirkninger

Ingen.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med `Ressurs<List<RestBrevmottaker>>`. Kun lesing, uten eksplisitt tjenestetransaksjon.

### 10. Usikkerheter

Ingen.

## POST /api/brevmottaker/{behandlingId}

- **Operation ID:** `leggTilBrevmottaker`
- **Handler:** `BrevmottakerController.leggTilBrevmottaker`
- **Type:** `SYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Registrerer en manuell postmottaker på behandlingen og logger opprettelsen, slik at senere manuelle brev kan bruke adressen.

### 2. Input og validering

`behandlingId` og `RestBrevmottaker(id?, type, navn, adresselinje1, adresselinje2?, postnummer, poststed, landkode)`. Requestens `id` ignoreres ved konvertering; postnummer/poststed trimmes. Det finnes ingen Bean Validation-annotasjoner; databasekolonner håndhever null og makslengder. Krever behandlingstilgang `UPDATE`, `SAKSBEHANDLER` og redigerbar behandling. Manuell mottaker tillates ikke når behandlingens søker/barn har strengt fortrolig adressebeskyttelse.

### 3. Felles kallkjede

Tilgang/rolle/redigerbarhet → transaksjonell `BrevmottakerService.leggTilBrevmottaker` → DTO til ny `Brevmottaker(behandlingId)` → les eksisterende mottakere/personer → familie-integrasjoner tilgangskontroll for strengt fortrolige identer → `LoggService.opprettBrevmottakerLogg` → `BrevmottakerRepository.save` → bygg utvidet behandling.

### 4. Reelle grener

Har behandlingen ingen manuelle mottakere etter tillegg, intet aktivt persongrunnlag eller ingen personer, returnerer adressebeskyttelsesvalideringen tidlig. Ellers avvises dersom minst én ident er strengt fortrolig. Koden validerer ikke duplikater eller ulovlige kombinasjoner av mottakertyper ved lagring; slike kombinasjoner kan først feile når brevets mottakerliste bygges.

### 5. Lesing

Leser behandlingstilgang/redigerbarhet, eksisterende mottakere, aktivt persongrunnlag og personidenter samt utvidet responsgrunnlag.

### 6. Lokal persistensvirkning

Lagrer opprettelseslogg og ny `BREVMOTTAKER`-rad knyttet til behandlingId.

### 7. Kall til andre tjenester

Familie-integrasjoner tilgangskontroll brukes til å finne identer med strengt fortrolig adressebeskyttelse; vanlig tilgangskontroll kan også kalle samme tjeneste.

### 8. Asynkrone ettervirkninger

Ingen; mottakeren brukes først av senere brevutsending.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med oppdatert utvidet behandling. Logg og mottakerrad lagres atomisk; ekstern adressebeskyttelseslesing er ikke et transaksjonelt snapshot. Responsbygging skjer etter commit.

### 10. Usikkerheter

Ingen uavklart kildekodegren; konkret adressebeskyttelse kommer fra ekstern runtime-data.

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: Brevmottaker
  instances:
  - instanceRole: newBrevmottaker
    identity:
      input: generated id; association from path.behandlingId
      binding: Brevmottaker.id
    stateTransitions:
    - stateDimension: persistenceLifecycle
      sourceMapping:
        fields:
        - repository existence for Brevmottaker.id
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
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/brev/mottaker/BrevmottakerController.kt
        lines: 32-52
        fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/brev/mottaker/BrevmottakerService.kt
        lines: 30-50
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/logg/LoggService.kt
        lines: 518-538
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
    dataMutations: []
    observations: []
observations: null
sourceVerifiedPersistence:
  summary: Lagrer opprettelseslogg og ny `BREVMOTTAKER`-rad knyttet til behandlingId.
  evidence: *id001
transactionFacts:
  boundary: LOCAL_TRANSACTION
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: true
  partialSuccessPossible: true
  detail: Ingen; mottakeren brukes først av senere brevutsending. HTTP 200 med oppdatert utvidet behandling. Logg og mottakerrad lagres atomisk; ekstern adressebeskyttelseslesing er ikke et transaksjonelt snapshot. Responsbygging skjer etter commit.
asyncContinuations: []
unresolvedPreStates: []
```
