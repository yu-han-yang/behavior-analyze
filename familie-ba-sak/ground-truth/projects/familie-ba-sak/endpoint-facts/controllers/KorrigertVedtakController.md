# KorrigertVedtakController

## POST /api/korrigertvedtak/behandling/{behandlingId}

- **Operation ID:** `opprettKorrigertVedtakPåBehandling`
- **Handler:** `KorrigertVedtakController.opprettKorrigertVedtakPåBehandling`
- **Type:** `SYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Registrerer en ny aktiv § 35-korrigering av vedtaksdato på behandlingen og beholder eventuell tidligere korrigering som inaktiv historikk. Den aktive korrigeringen brukes senere i utvidet behandling og vedtaksbrev.

### 2. Input og validering

Tar `behandlingId` og `KorrigerVedtakRequest(vedtaksdato, begrunnelse?)`. Krever behandlingstilgang `CREATE`, minst `SAKSBEHANDLER` og redigerbar behandling. Datoen må kunne deserialiseres, men koden validerer ikke forholdet til dagens dato, opprinnelig vedtak eller behandlingens perioder; begrunnelse kan være null og har ingen lokal lengdekontroll.

### 3. Felles kallkjede

Tilgang/rolle → hent behandling → redigerbarhet → map til aktiv `KorrigertVedtak` → `KorrigertVedtakService.lagreKorrigertVedtak` (`@Transactional`) → finn aktiv → eventuelt sett gammel inaktiv/saveAndFlush → skriv logg for ny aktiv korrigering → save ny rad → bygg utvidet behandling.

### 4. Reelle grener

Ved eksisterende aktiv rad deaktiveres den før ny opprettes; uten treff opprettes bare ny. Loggen bruker tittelen «Vedtaket er korrigert etter § 35» og viser dato samt begrunnelse eller «Ingen begrunnelse». Ingen datoavvisningsgren finnes i denne kjeden.

### 5. Lesing

Leser behandling/redigerbarhet og eventuell aktiv korrigering. Responsen leser hele utvidet behandling, inkludert den nye aktive korrigeringen.

### 6. Lokal persistensvirkning

Oppdaterer eventuell gammel `KORRIGERT_VEDTAK` til `aktiv=false`, lagrer ny aktiv rad og oppretter logg av type `KORRIGERT_VEDTAK`. Selve ordinære vedtakets vedtaksdato endres ikke, og det utføres ingen reset av steg eller vedtaksperioder.

### 7. Kall til andre tjenester

Ingen domenespesifikke eksterne write-kall. Tilgang og bygging av utvidet behandling kan gjøre eksterne lesekall.

### 8. Asynkrone ettervirkninger

Ingen event/task. Den aktive raden leses senere av `BrevService`, som setter korrigert-vedtak-hjemmel og dato i relevante vedtaksbrev; dette endpointet starter ikke brevproduksjon.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med utvidet behandling. Gammel deaktivering, logg og ny rad er atomiske i servicetransaksjonen. Responsbygging skjer etter service-retur, så responsfeil kan oppstå etter commit.

### 10. Usikkerheter

Ingen uavklart kontrollflyt. Databasens eventuelle unike garanti mot samtidige aktive rader er ikke synlig i repository-/entitetskoden.

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: KorrigertVedtak
  instances:
  - instanceRole: previousActiveKorrigertVedtak
    identity:
      input: path.behandlingId through repository association
      binding: KorrigertVedtak.id or association key
    stateTransitions:
    - stateDimension: activeStatus
      sourceMapping:
        fields:
        - KorrigertVedtak.aktiv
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
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/korrigertvedtak/KorrigertVedtakController.kt
        lines: 34-54
        fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/korrigertvedtak/KorrigertVedtakService.kt
        lines: 18-38
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
    dataMutations: []
    observations: []
- objectType: KorrigertVedtak
  instances:
  - instanceRole: newKorrigertVedtak
    identity:
      input: generated id; association from path.behandlingId
      binding: KorrigertVedtak.id
    stateTransitions:
    - stateDimension: persistenceLifecycle
      sourceMapping:
        fields:
        - repository existence for KorrigertVedtak.id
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
observations: null
sourceVerifiedPersistence:
  summary: Oppdaterer eventuell gammel `KORRIGERT_VEDTAK` til `aktiv=false`, lagrer ny aktiv rad og oppretter logg av type `KORRIGERT_VEDTAK`. Selve ordinære vedtakets vedtaksdato endres ikke, og det utføres ingen reset av steg eller vedtaksperioder.
  evidence: *id001
transactionFacts:
  boundary: LOCAL_TRANSACTION
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: true
  partialSuccessPossible: true
  detail: Ingen event/task. Den aktive raden leses senere av `BrevService`, som setter korrigert-vedtak-hjemmel og dato i relevante vedtaksbrev; dette endpointet starter ikke brevproduksjon. HTTP 200 med utvidet behandling. Gammel deaktivering, logg og ny rad er atomiske i servicetransaksjonen. Responsbygging skjer etter service-retur, så responsfeil kan oppstå etter commit.
asyncContinuations: []
unresolvedPreStates: []
```

## PATCH /api/korrigertvedtak/behandling/{behandlingId}

- **Operation ID:** `settKorrigertVedtakTilInaktivPåBehandling`
- **Handler:** `KorrigertVedtakController.settKorrigertVedtakTilInaktivPåBehandling`
- **Type:** `SYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Fjerner gjeldende § 35-korrigering fra aktiv bruk ved å gjøre den aktive korrigert-vedtak-raden inaktiv og logge fjerningen.

### 2. Input og validering

Tar `behandlingId`; krever behandlingstilgang `UPDATE`, minst `SAKSBEHANDLER` og redigerbar behandling. Aktiv korrigering er ikke påkrevd.

### 3. Felles kallkjede

Tilgang/rolle → hent behandling → redigerbarhet → `KorrigertVedtakService.settKorrigertVedtakPåBehandlingTilInaktiv` (`@Transactional`) → finn aktiv → ved treff sett inaktiv og skriv logg → JPA dirty checking → bygg utvidet behandling.

### 4. Reelle grener

Aktiv rad gir `aktiv=false` og loggtittel «Korrigering av vedtaket etter § 35 er fjernet» med tom tekst. Ingen aktiv rad gir null/no-op og endpointet svarer likevel med suksess.

### 5. Lesing

Leser behandling/redigerbarhet og aktiv korrigering, deretter utvidet behandlingsgrunnlag.

### 6. Lokal persistensvirkning

Ved treff oppdateres korrigeringen via dirty checking og en `KORRIGERT_VEDTAK`-logg lagres. Ordinært vedtak, steg og vedtaksperioder endres ikke.

### 7. Kall til andre tjenester

Ingen domenespesifikke eksterne write-kall; tilgang og responsbygging kan gjøre eksterne lesekall.

### 8. Asynkrone ettervirkninger

Ingen. Senere brevbygging finner ikke lenger en aktiv korrigering og inkluderer derfor ikke dens korrigeringsdata.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med utvidet behandling, også ved no-op. Deaktivering og logg er atomiske i servicetransaksjonen; responsfeil etter service-retur reverserer ikke commit.

### 10. Usikkerheter

Ingen uavklart kontrollflyt.

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: KorrigertVedtak
  instances:
  - instanceRole: currentKorrigertVedtak
    identity:
      input: path.behandlingId through repository association
      binding: KorrigertVedtak.id or association key
    stateTransitions:
    - stateDimension: activeStatus
      sourceMapping:
        fields:
        - KorrigertVedtak.aktiv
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
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/korrigertvedtak/KorrigertVedtakController.kt
        lines: 55-75
        fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/korrigertvedtak/KorrigertVedtakService.kt
        lines: 31-51
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
    dataMutations: []
    observations: []
observations: null
sourceVerifiedPersistence:
  summary: Ved treff oppdateres korrigeringen via dirty checking og en `KORRIGERT_VEDTAK`-logg lagres. Ordinært vedtak, steg og vedtaksperioder endres ikke.
  evidence: *id001
transactionFacts:
  boundary: LOCAL_TRANSACTION
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: true
  partialSuccessPossible: false
  detail: Ingen. Senere brevbygging finner ikke lenger en aktiv korrigering og inkluderer derfor ikke dens korrigeringsdata. HTTP 200 med utvidet behandling, også ved no-op. Deaktivering og logg er atomiske i servicetransaksjonen; responsfeil etter service-retur reverserer ikke commit.
asyncContinuations: []
unresolvedPreStates: []
```
