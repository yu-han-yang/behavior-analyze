# FeilutbetaltValutaController

## DELETE /api/feilutbetalt-valuta/behandling/{behandlingId}/periode/{id}

- **Operation ID:** `fjernFeilutbetaltValutaPeriode`
- **Handler:** `FeilutbetaltValutaController.fjernFeilutbetaltValutaPeriode`
- **Type:** `SYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Sletter én lagret periode med feilutbetalt valuta og skriver en slettelogg.

### 2. Input og validering

Tar pathverdiene `behandlingId` og global `id`. Krever tilgang til pathbehandlingen med `DELETE` og minst `SAKSBEHANDLER`. Det gjøres ingen redigerbarhetskontroll og ingen kontroll av at raden med `id` tilhører `behandlingId`; bare radens eksistens valideres.

### 3. Felles kallkjede

Tilgang/rolle på behandlingId → `FeilutbetaltValutaService.fjernFeilutbetaltValutaPeriode` (`@Transactional`) → repositoryoppslag kun på id → skriv logg med pathens behandlingId og radens data → `deleteById(id)` → bygg utvidet pathbehandling.

### 4. Reelle grener

Manglende global id gir `Feil`. Treff slettes uavhengig av radens faktiske `behandlingId`. Ved kryssbehandlings-id blir loggen knyttet til pathbehandlingen mens en annen behandlings rad slettes; koden har ingen eierskapsgren som hindrer dette.

### 5. Lesing

Leser tilgangsgrunnlag og `FEILUTBETALT_VALUTA` på global id; responsen leser utvidet behandling for path-ID.

### 6. Lokal persistensvirkning

Lagrer `FEILUTBETALT_VALUTA_FJERNET`-logg på pathens behandling og sletter raden med global id. Ingen behandling-, vedtak-, steg- eller periodereset utføres.

### 7. Kall til andre tjenester

Ingen domenespesifikk ekstern write; tilgang og responsbygging kan gjøre eksterne lesekall.

### 8. Asynkrone ettervirkninger

Ingen. Senere vedtaksperiode-/brevtekst vil ikke lenger beskrive den slettede raden.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med utvidet pathbehandling. Logg og sletting er atomiske i servicetransaksjonen. Respons bygges etter commit. Manglende rad og repositoryfeil propageres.

### 10. Usikkerheter

Ingen uavklart kontrollflyt. Manglende eierskapsvalidering er eksplisitt synlig i kildekjeden og er ikke antatt bort.

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: FeilutbetaltValuta
  instances:
  - instanceRole: targetFeilutbetaltValuta
    identity:
      input: path.id
      binding: FeilutbetaltValuta.id
    stateTransitions:
    - stateDimension: persistenceLifecycle
      sourceMapping:
        fields:
        - repository existence for FeilutbetaltValuta.id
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
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/vedtak/feilutbetaltValuta/FeilutbetaltValutaController.kt
        lines: 77-97
        fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/vedtak/feilutbetaltValuta/FeilutbetaltValutaService.kt
        lines: 45-65
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
    dataMutations: []
    observations: []
observations: null
sourceVerifiedPersistence:
  summary: Lagrer `FEILUTBETALT_VALUTA_FJERNET`-logg på pathens behandling og sletter raden med global id. Ingen behandling-, vedtak-, steg- eller periodereset utføres.
  evidence: *id001
transactionFacts:
  boundary: LOCAL_TRANSACTION
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: true
  partialSuccessPossible: true
  detail: Ingen. Senere vedtaksperiode-/brevtekst vil ikke lenger beskrive den slettede raden. HTTP 200 med utvidet pathbehandling. Logg og sletting er atomiske i servicetransaksjonen. Respons bygges etter commit. Manglende rad og repositoryfeil propageres.
asyncContinuations: []
unresolvedPreStates: []
```

## GET /api/feilutbetalt-valuta/behandling/{behandlingId}

- **Operation ID:** `hentFeilutbetaltValutaPerioder`
- **Handler:** `FeilutbetaltValutaController.hentFeilutbetaltValutaPerioder`
- **Type:** `SYNC_READ`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Returnerer alle perioder med feilutbetalt valuta for behandlingen, sortert stigende på fra-dato.

### 2. Input og validering

Tar `behandlingId`; krever behandlingstilgang `ACCESS` og minst `VEILEDER`.

### 3. Felles kallkjede

Tilgang/rolle → `FeilutbetaltValutaService.hentFeilutbetaltValutaPerioder` → repository-query med `ORDER BY fom ASC` → map entiteter til REST DTO → suksessressurs.

### 4. Reelle grener

Ingen treff gir tom liste. `erPerMåned` returneres som lagret boolsk verdi; ingen toggle anvendes ved lesing.

### 5. Lesing

Leser alle `FEILUTBETALT_VALUTA`-rader for behandling-ID samt tilgangsgrunnlag.

### 6. Lokal persistensvirkning

Ingen.

### 7. Kall til andre tjenester

Ingen domenespesifikke eksterne kall; tilgang kan bruke familie-integrasjoner.

### 8. Asynkrone ettervirkninger

Ingen.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med suksessliste (controllerens nullable listetype endrer ikke at service returnerer en konkret liste). Repository-/tilgangsfeil propageres. Ingen eksplisitt samlet transaksjon; ett sortert repositoryoppslag utføres.

### 10. Usikkerheter

Ingen uavklart kontrollflyt.

## POST /api/feilutbetalt-valuta/behandling/{behandlingId}

- **Operation ID:** `leggTilFeilutbetaltValutaPeriode`
- **Handler:** `FeilutbetaltValutaController.leggTilFeilutbetaltValutaPeriode`
- **Type:** `SYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Lagrer en ny beskrivende periode for feilutbetaling i valuta på behandlingen, brukt i utvidet behandling og senere vedtaks-/brevtekst.

### 2. Input og validering

Tar `behandlingId` og `RestFeilutbetaltValuta(id?, fom, tom, feilutbetaltBeløp, erPerMåned?)`. Krever behandlingstilgang `UPDATE` og minst `SAKSBEHANDLER`. Body-id ignoreres. Ingen redigerbarhets-, datoorden-, overlapp-, beløps- eller Bean Validation utføres.

### 3. Felles kallkjede

Tilgang/rolle → `FeilutbetaltValutaService.leggTilFeilutbetaltValutaPeriode` (`@Transactional`) → bygg entitet med pathbehandling → bestem `erPerMåned` fra request eller feature toggle → repository save → skriv lagt-til-logg → bygg utvidet behandling.

### 4. Reelle grener

Innsendt `erPerMåned` brukes direkte. Ved null brukes `FEILUTBETALT_VALUTA_PR_MND`-toggle. Alle dato-/beløpsverdier som deserialiseres lagres, inkludert tom før fom, negative beløp og overlappende perioder.

### 5. Lesing

Leser tilgang og feature toggle ved null flagg. Responsbygging leser utvidet behandling.

### 6. Lokal persistensvirkning

Oppretter `FEILUTBETALT_VALUTA` og logg `FEILUTBETALT_VALUTA_LAGT_TIL`. Ingen beregning, simulering, vedtak eller behandlingssteg endres/resettes.

### 7. Kall til andre tjenester

Unleash ved behov for defaultflagget. Tilgang/respons kan gjøre eksterne lesekall; ingen ekstern write.

### 8. Asynkrone ettervirkninger

Ingen. Senere vedtaksperiode-/brevbygging leser radene og formaterer måneds- eller datoperiodetekst avhengig av `erPerMåned`.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med utvidet behandling. Ny rad og logg er atomiske i servicetransaksjonen; respons bygges etter commit. Deserialiserings-, toggle- og repositoryfeil propageres.

### 10. Usikkerheter

Ingen uavklart kontrollflyt; manglende domenevalidering beskrives som faktisk kodeatferd.

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: FeilutbetaltValuta
  instances:
  - instanceRole: newFeilutbetaltValuta
    identity:
      input: generated id; association from path.behandlingId
      binding: FeilutbetaltValuta.id
    stateTransitions:
    - stateDimension: persistenceLifecycle
      sourceMapping:
        fields:
        - repository existence for FeilutbetaltValuta.id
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
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/vedtak/feilutbetaltValuta/FeilutbetaltValutaController.kt
        lines: 37-57
        fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/vedtak/feilutbetaltValuta/FeilutbetaltValutaService.kt
        lines: 30-50
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
    dataMutations: []
    observations: []
observations: null
sourceVerifiedPersistence:
  summary: Oppretter `FEILUTBETALT_VALUTA` og logg `FEILUTBETALT_VALUTA_LAGT_TIL`. Ingen beregning, simulering, vedtak eller behandlingssteg endres/resettes.
  evidence: *id001
transactionFacts:
  boundary: LOCAL_TRANSACTION
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: true
  partialSuccessPossible: true
  detail: Ingen. Senere vedtaksperiode-/brevbygging leser radene og formaterer måneds- eller datoperiodetekst avhengig av `erPerMåned`. HTTP 200 med utvidet behandling. Ny rad og logg er atomiske i servicetransaksjonen; respons bygges etter commit. Deserialiserings-, toggle- og repositoryfeil propageres.
asyncContinuations: []
unresolvedPreStates: []
```

## PUT /api/feilutbetalt-valuta/behandling/{behandlingId}/periode/{id}

- **Operation ID:** `oppdaterFeilutbetaltValutaPeriode`
- **Handler:** `FeilutbetaltValutaController.oppdaterFeilutbetaltValutaPeriode`
- **Type:** `SYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Overskriver datoer, beløp og månedsflagg på en eksisterende feilutbetalt-valuta-rad.

### 2. Input og validering

Tar path `behandlingId`, global path `id` og samme REST DTO. Krever tilgang til pathbehandlingen med `UPDATE` og minst `SAKSBEHANDLER`. Body-id brukes bare i manglende-rad-feilmeldingen. Ingen redigerbarhets-, dato-, beløps-, overlapp- eller eierskapsvalidering; pathbehandlingId sendes ikke til service.

### 3. Felles kallkjede

Tilgang/rolle på pathbehandling → `FeilutbetaltValutaService.oppdatertFeilutbetaltValutaPeriode` (`@Transactional`) → `findById(global id)` → sett felter → requestflagget eller toggle-default → JPA dirty checking → bygg utvidet pathbehandling.

### 4. Reelle grener

Manglende global id gir `Feil` som refererer til nullable body-id, ikke path-id. `erPerMåned=null` leser toggle; ellers brukes requestverdien. Treffer id en rad på annen behandling, oppdateres den likevel mens responsen gjelder pathbehandlingen. Ingen logg skrives ved oppdatering.

### 5. Lesing

Leser tilgang, global valutafeilrad og eventuelt feature toggle; responsen leser pathbehandlingen.

### 6. Lokal persistensvirkning

Oppdaterer `fom`, `tom`, `feilutbetaltBeløp` og `erPerMåned` via dirty checking. `behandlingId` kan ikke endres. Ingen logg, reset eller annen domenewrite.

### 7. Kall til andre tjenester

Unleash ved null flagg; ellers bare eventuell ekstern tilgang/responslesing.

### 8. Asynkrone ettervirkninger

Ingen. Senere vedtaks-/brevtekst leser de oppdaterte verdiene.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med utvidet pathbehandling. Feltendringene committes i én servicetransaksjon; respons bygges etter commit. Feil propageres.

### 10. Usikkerheter

Ingen uavklart kontrollflyt. Manglende eierskapskontroll og manglende oppdateringslogg er kildebekreftet.

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: FeilutbetaltValuta
  instances:
  - instanceRole: targetFeilutbetaltValuta
    identity:
      input: path.id
      binding: FeilutbetaltValuta.id
    stateTransitions: []
    dataMutations:
    - field: FeilutbetaltValuta persisted fields
      change: Oppdaterer `fom`, `tom`, `feilutbetaltBeløp` og `erPerMåned` via dirty checking. `behandlingId` kan ikke endres. Ingen logg, reset eller annen domenewrite.
      reasonNotState: 源码未证明这些字段构成独立有限业务状态维度
    observations: []
observations: null
sourceVerifiedPersistence:
  summary: Oppdaterer `fom`, `tom`, `feilutbetaltBeløp` og `erPerMåned` via dirty checking. `behandlingId` kan ikke endres. Ingen logg, reset eller annen domenewrite.
  evidence:
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/vedtak/feilutbetaltValuta/FeilutbetaltValutaController.kt
    lines: 60-80
    fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/vedtak/feilutbetaltValuta/FeilutbetaltValutaService.kt
    lines: 66-86
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
transactionFacts:
  boundary: LOCAL_TRANSACTION
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: true
  partialSuccessPossible: true
  detail: Ingen. Senere vedtaks-/brevtekst leser de oppdaterte verdiene. HTTP 200 med utvidet pathbehandling. Feltendringene committes i én servicetransaksjon; respons bygges etter commit. Feil propageres.
asyncContinuations: []
unresolvedPreStates: []
```
