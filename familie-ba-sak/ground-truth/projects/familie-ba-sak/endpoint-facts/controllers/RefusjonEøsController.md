# RefusjonEøsController

## DELETE /api/refusjon-eøs/behandlinger/{behandlingId}/perioder/{id}

- **Operation ID:** `fjernRefusjonEøsPeriode`
- **Handler:** `RefusjonEøsController.fjernRefusjonEøsPeriode`
- **Type:** `SYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Sletter én refusjon-EØS-periode og logger den slettede periodens faktiske behandlingstilknytning.

### 2. Input og validering

Tar path `behandlingId` og global periode-`id`. Krever minst `SAKSBEHANDLER` og at pathbehandlingens status er redigerbar. `validerKanRedigereBehandling` utfører ikke person-/behandlingstilgang eller auditlogging. Service validerer bare at global id finnes, ikke at raden tilhører pathbehandlingen.

### 3. Felles kallkjede

Rolle → hent pathbehandlingsstatus/redigerbarhet → `RefusjonEøsService.fjernRefusjonEøsPeriode` (`@Transactional`) → repositoryoppslag kun på id → logg radens data og radens egen behandlingId → `deleteById(id)` → bygg utvidet pathbehandling.

### 4. Reelle grener

Manglende id gir `Feil`. Treff slettes uavhengig av path-ID. Ved fremmed id slettes og logges raden på dens faktiske behandling, mens responsen bygges for pathbehandlingen. Ingen eierskapsgren hindrer dette.

### 5. Lesing

Leser pathbehandlingens status, global refusjonsrad og responsdata for pathbehandlingen.

### 6. Lokal persistensvirkning

Lagrer `REFUSJON_EØS_FJERNET`-logg på radens behandling og sletter `REFUSJON_EOS`-raden. Ingen behandlingssteg, vedtak eller beregning resettes.

### 7. Kall til andre tjenester

Ingen domenespesifikk ekstern write; responsbygging kan gjøre eksterne lesekall. Denne controllerkjeden gjør ingen eksplisitt tilgangstjenestekall.

### 8. Asynkrone ettervirkninger

Ingen. Senere vedtaks-/brevtekst vil ikke inkludere den slettede perioden.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med utvidet pathbehandling. Logg og sletting er atomiske i servicetransaksjonen; respons bygges etter commit. Feil propageres.

### 10. Usikkerheter

Ingen uavklart kontrollflyt. Manglende tilgangs- og eierskapsvalidering er kildebekreftet.

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: RefusjonEøs
  instances:
  - instanceRole: targetRefusjonEs
    identity:
      input: path.id
      binding: RefusjonEøs.id
    stateTransitions:
    - stateDimension: persistenceLifecycle
      sourceMapping:
        fields:
        - repository existence for RefusjonEøs.id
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
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/vedtak/refusjonEøs/RefusjonEøsController.kt
        lines: 77-97
        fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/vedtak/refusjonEøs/RefusjonEøsService.kt
        lines: 41-61
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
    dataMutations: []
    observations: []
observations: null
sourceVerifiedPersistence:
  summary: Lagrer `REFUSJON_EØS_FJERNET`-logg på radens behandling og sletter `REFUSJON_EOS`-raden. Ingen behandlingssteg, vedtak eller beregning resettes.
  evidence: *id001
transactionFacts:
  boundary: LOCAL_TRANSACTION
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: true
  partialSuccessPossible: true
  detail: Ingen. Senere vedtaks-/brevtekst vil ikke inkludere den slettede perioden. HTTP 200 med utvidet pathbehandling. Logg og sletting er atomiske i servicetransaksjonen; respons bygges etter commit. Feil propageres.
asyncContinuations: []
unresolvedPreStates: []
```

## GET /api/refusjon-eøs/behandlinger/{behandlingId}

- **Operation ID:** `hentRefusjonEøsPerioder`
- **Handler:** `RefusjonEøsController.hentRefusjonEøsPerioder`
- **Type:** `SYNC_READ`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Returnerer alle refusjon-EØS-perioder for behandling-ID, sortert stigende på fra-dato.

### 2. Input og validering

Tar `behandlingId` og krever minst `VEILEDER`. Metoden gjør ingen eksplisitt behandlingstilgang, auditlogging, eksistenskontroll eller statusvalidering før repositoryqueryen.

### 3. Felles kallkjede

Rolle → `RefusjonEøsService.hentRefusjonEøsPerioder` → repository-query på behandling-ID med `ORDER BY fom ASC` → map til REST DTO → suksessressurs.

### 4. Reelle grener

Ingen treff, inkludert ukjent behandling-ID, gir tom suksessliste. Alle rader returneres uavhengig av `refusjonAvklart`.

### 5. Lesing

Leser `REFUSJON_EOS` for angitt behandling-ID.

### 6. Lokal persistensvirkning

Ingen.

### 7. Kall til andre tjenester

Ingen.

### 8. Asynkrone ettervirkninger

Ingen.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med suksessliste. Repositoryfeil propageres. Ingen eksplisitt servicetransaksjon; ett sortert repositoryoppslag utføres.

### 10. Usikkerheter

Ingen uavklart kontrollflyt; fraværet av person-/behandlingstilgang i metoden er eksplisitt i koden.

## POST /api/refusjon-eøs/behandlinger/{behandlingId}

- **Operation ID:** `leggTilRefusjonEøsPeriode`
- **Handler:** `RefusjonEøsController.leggTilRefusjonEøsPeriode`
- **Type:** `SYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Oppretter en refusjon-EØS-periode på behandlingen for senere visning og vedtaks-/brevtekst, og logger tillegget.

### 2. Input og validering

Tar `behandlingId` og `RestRefusjonEøs(id?, fom, tom, refusjonsbeløp, land, refusjonAvklart)`. Krever minst `SAKSBEHANDLER` og redigerbar pathbehandlingsstatus. Body-id ignoreres. Ingen eksplisitt person-/behandlingstilgang, auditlogging, datoorden, overlapp, positivt beløp eller landkodevalidering.

### 3. Felles kallkjede

Rolle → pathstatus/redigerbarhet → `RefusjonEøsService.leggTilRefusjonEøsPeriode` (`@Transactional`) → map DTO med pathbehandlingId → repository save → lagt-til-logg på samme behandling → bygg utvidet behandling.

### 4. Reelle grener

Ingen domeneforgrening etter redigerbarhet; alle deserialiserbare feltverdier lagres, inkludert tom før fom, negative beløp, vilkårlig landstreng og overlappende perioder. `refusjonAvklart` lagres direkte.

### 5. Lesing

Leser pathbehandlingens status og responsens utvidede behandlingsgrunnlag.

### 6. Lokal persistensvirkning

Oppretter `REFUSJON_EOS` og logg `REFUSJON_EØS_LAGT_TIL`. Ingen beregning, vedtak eller behandlingssteg resettes.

### 7. Kall til andre tjenester

Ingen domenespesifikk ekstern write. Responsbygging kan gjøre eksterne lesekall; controlleren gjør ikke tilgangsklientkall.

### 8. Asynkrone ettervirkninger

Ingen. Senere vedtaksperiode-/brevbygging grupperer perioder etter `refusjonAvklart`, slår opp landnavn via kodeverk og lager målformtilpasset tekst.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med utvidet behandling. Rad og logg er atomiske i servicetransaksjonen; respons bygges etter commit. Status-/repositoryfeil propageres.

### 10. Usikkerheter

Ingen uavklart kontrollflyt; landkodens gyldighet verifiseres først eventuelt når senere tekstgenerering slår den opp.

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: RefusjonEøs
  instances:
  - instanceRole: newRefusjonEs
    identity:
      input: generated id; association from path.behandlingId
      binding: RefusjonEøs.id
    stateTransitions:
    - stateDimension: persistenceLifecycle
      sourceMapping:
        fields:
        - repository existence for RefusjonEøs.id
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
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/vedtak/refusjonEøs/RefusjonEøsController.kt
        lines: 36-56
        fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/vedtak/refusjonEøs/RefusjonEøsService.kt
        lines: 25-45
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
    dataMutations: []
    observations: []
observations: null
sourceVerifiedPersistence:
  summary: Oppretter `REFUSJON_EOS` og logg `REFUSJON_EØS_LAGT_TIL`. Ingen beregning, vedtak eller behandlingssteg resettes.
  evidence: *id001
transactionFacts:
  boundary: LOCAL_TRANSACTION
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: true
  partialSuccessPossible: true
  detail: Ingen. Senere vedtaksperiode-/brevbygging grupperer perioder etter `refusjonAvklart`, slår opp landnavn via kodeverk og lager målformtilpasset tekst. HTTP 200 med utvidet behandling. Rad og logg er atomiske i servicetransaksjonen; respons bygges etter commit. Status-/repositoryfeil propageres.
asyncContinuations: []
unresolvedPreStates: []
```

## PUT /api/refusjon-eøs/behandlinger/{behandlingId}/perioder/{id}

- **Operation ID:** `oppdaterRefusjonEøsPeriode`
- **Handler:** `RefusjonEøsController.oppdaterRefusjonEøsPeriode`
- **Type:** `SYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Overskriver periode, refusjonsbeløp, land og avklart-status på en eksisterende refusjon-EØS-rad.

### 2. Input og validering

Tar path `behandlingId`, global `id` og samme REST DTO. Krever minst `SAKSBEHANDLER` og at pathbehandlingen er redigerbar. Ingen person-/behandlingstilgang, auditlogging, domenevalidering eller kontroll av at global id tilhører pathbehandlingen; body-id ignoreres.

### 3. Felles kallkjede

Rolle → pathstatus/redigerbarhet → `RefusjonEøsService.oppdaterRefusjonEøsPeriode` (`@Transactional`) → repositoryoppslag global id → sett fem mutable felt → JPA dirty checking → bygg utvidet pathbehandling.

### 4. Reelle grener

Manglende id gir `Feil`; treff oppdateres med alle requestverdier. Fremmed id kan oppdateres selv om bare pathbehandlingens redigerbarhet er validert. Ingen logg skrives ved oppdatering.

### 5. Lesing

Leser pathbehandlingsstatus, global refusjonsrad og responsdata for pathbehandlingen.

### 6. Lokal persistensvirkning

Oppdaterer `fom`, `tom`, `refusjonsbeløp`, `land` og `refusjonAvklart` via dirty checking. Radenes `behandlingId` endres ikke. Ingen logg eller reset.

### 7. Kall til andre tjenester

Ingen domenespesifikk ekstern write; bare eventuelle eksterne lesekall under responsbygging.

### 8. Asynkrone ettervirkninger

Ingen. Senere vedtaks-/brevtekst bruker de oppdaterte dataene og kan feile ved ukjent landkode.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med utvidet pathbehandling. Feltendringene committes i én servicetransaksjon; respons bygges etter commit. Feil propageres.

### 10. Usikkerheter

Ingen uavklart kontrollflyt. Manglende tilgangs-, eierskaps- og oppdateringslogg er eksplisitt synlig.

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: RefusjonEøs
  instances:
  - instanceRole: targetRefusjonEs
    identity:
      input: path.id
      binding: RefusjonEøs.id
    stateTransitions: []
    dataMutations:
    - field: RefusjonEøs persisted fields
      change: Oppdaterer `fom`, `tom`, `refusjonsbeløp`, `land` og `refusjonAvklart` via dirty checking. Radenes `behandlingId` endres ikke. Ingen logg eller reset.
      reasonNotState: 源码未证明这些字段构成独立有限业务状态维度
    observations: []
observations: null
sourceVerifiedPersistence:
  summary: Oppdaterer `fom`, `tom`, `refusjonsbeløp`, `land` og `refusjonAvklart` via dirty checking. Radenes `behandlingId` endres ikke. Ingen logg eller reset.
  evidence:
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/vedtak/refusjonEøs/RefusjonEøsController.kt
    lines: 59-79
    fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/vedtak/refusjonEøs/RefusjonEøsService.kt
    lines: 63-83
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
transactionFacts:
  boundary: LOCAL_TRANSACTION
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: true
  partialSuccessPossible: true
  detail: Ingen. Senere vedtaks-/brevtekst bruker de oppdaterte dataene og kan feile ved ukjent landkode. HTTP 200 med utvidet pathbehandling. Feltendringene committes i én servicetransaksjon; respons bygges etter commit. Feil propageres.
asyncContinuations: []
unresolvedPreStates: []
```
