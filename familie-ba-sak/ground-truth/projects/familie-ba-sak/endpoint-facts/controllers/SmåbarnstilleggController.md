# SmåbarnstilleggController

## DELETE /api/småbarnstilleggkorrigering/behandling/{behandlingId}

- **Operation ID:** `fjernSmåbarnstilleggFraMåned`
- **Handler:** `SmåbarnstilleggController.fjernSmåbarnstilleggFraMåned`
- **Type:** `SYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Fjerner småbarnstillegg for én valgt måned fra behandlingens tilkjente ytelse, splitter/normaliserer eventuelle omkringliggende perioder og logger den manuelle justeringen.

### 2. Input og validering

Tar `behandlingId` og body `SmåbarnstilleggKorrigeringRequest(årMåned)` i `YearMonth`-format. Krever behandlingstilgang `DELETE`, minst `SAKSBEHANDLER` og redigerbar behandling. Tilkjent ytelse må finnes, og valgt måned må overlappe søkerens småbarnstilleggstidslinje; ellers `FunksjonellFeil`.

### 3. Felles kallkjede

Tilgang/rolle → hent behandling → redigerbarhet → `SmåbarnstilleggKorrigeringService.fjernSmåbarnstilleggPåBehandling` (`@Transactional`) → hent tilkjent ytelse/andeler → bygg småbarnstilleggstidslinje → overlappkontroll → null ut valgt måned → map tilbake til andeler → behold øvrige ytelsestyper → repository-util diff/saveAndFlush → skriv logg → bygg utvidet behandling.

### 4. Reelle grener

Ingen overlapp gir funksjonell feil uten write. Ved overlapp fjernes bare måneden; en lengre periode kan bli to andeler på hver side. Repository-util returnerer uten save hvis resultatet er funksjonelt likt, men den forutgående overlappgrenen skal normalt gi differanse. Duplikat-/overlapptidslinje etter mapping kaster `IllegalStateException`.

### 5. Lesing

Leser behandling/redigerbarhet, behandlingens `TilkjentYtelse` og alle andeler; responsen leser utvidet behandlingsgrunnlag.

### 6. Lokal persistensvirkning

Erstatter småbarnstilleggsandelene med tidslinjen uten valgt måned, beholder andre ytelsestyper og bruker orphan removal/cascade for slettede/nye andeler. Lagrer logg av type `MANUELT_SMÅBARNSTILLEGG_JUSTERING`. Stønadssammendrag, behandlingens steg, vedtak og simulering resettes ikke eksplisitt her.

### 7. Kall til andre tjenester

Ingen domenespesifikke eksterne write-kall; tilgang og responsbygging kan gjøre eksterne lesekall.

### 8. Asynkrone ettervirkninger

Ingen event/task. En senere simulering eller iverksetting vil lese de endrede andelene, men endpointet starter ikke dette.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med utvidet behandling. Andelendring og logg er atomiske i servicetransaksjonen. Responsen bygges etter commit; responsfeil reverserer ikke fjerningen.

### 10. Usikkerheter

Ingen uavklart kontrollflyt. Det er ikke kildebekreftet her om annen kode forventer at `TilkjentYtelse.stønadFom/stønadTom` oppdateres samtidig; denne metoden gjør det ikke eksplisitt.

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: AndelTilkjentYtelse
  instances:
  - instanceRole: targetAndelTilkjentYtelse
    identity:
      input: path.behandlingId through repository association
      binding: AndelTilkjentYtelse.id or association key
    stateTransitions:
    - stateDimension: persistenceLifecycle
      sourceMapping:
        fields:
        - repository existence for AndelTilkjentYtelse.id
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
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/småbarnstilleggkorrigering/SmåbarnstilleggKorrigeringController.kt
        lines: 53-73
        fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/småbarnstilleggkorrigering/SmåbarnstilleggKorrigeringService.kt
        lines: 62-82
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
    dataMutations: []
    observations: []
observations:
- objectType: TilkjentYtelse
  instanceRole: observedTilkjentYtelse
  identity:
    input: path.behandlingId
    binding: TilkjentYtelse.id 或查询关联键
  reason: 本 Endpoint 对该对象只读取、校验、构造响应或关联异步后续，未确认同步本地状态转移
  evidence: *id001
sourceVerifiedPersistence:
  summary: Erstatter småbarnstilleggsandelene med tidslinjen uten valgt måned, beholder andre ytelsestyper og bruker orphan removal/cascade for slettede/nye andeler. Lagrer logg av type `MANUELT_SMÅBARNSTILLEGG_JUSTERING`. Stønadssammendrag, behandlingens steg, vedtak og simulering resettes ikke eksplisitt her.
  evidence: *id001
transactionFacts:
  boundary: LOCAL_TRANSACTION
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: true
  partialSuccessPossible: true
  detail: Ingen event/task. En senere simulering eller iverksetting vil lese de endrede andelene, men endpointet starter ikke dette. HTTP 200 med utvidet behandling. Andelendring og logg er atomiske i servicetransaksjonen. Responsen bygges etter commit; responsfeil reverserer ikke fjerningen.
asyncContinuations: []
unresolvedPreStates: []
```

## POST /api/småbarnstilleggkorrigering/behandling/{behandlingId}

- **Operation ID:** `leggTilSmåBarnstilleggPåBehandling`
- **Handler:** `SmåbarnstilleggController.leggTilSmåBarnstilleggPåBehandling`
- **Type:** `SYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Legger til en 100-prosent småbarnstilleggsandel for én valgt måned på søkerens tilkjente ytelse, med sats fra småbarnstilleggets satstidslinje, og logger justeringen.

### 2. Input og validering

Tar `behandlingId` og `årMåned`. Krever behandlingstilgang `UPDATE`, minst `SAKSBEHANDLER` og redigerbar behandling. Tilkjent ytelse må finnes. Valgt måned kan ikke overlappe eksisterende småbarnstillegg; ellers `FunksjonellFeil`. Ingen egen validering av om måneden ligger innen behandlingens øvrige ytelsesperioder.

### 3. Felles kallkjede

Tilgang/rolle → hent behandling → redigerbarhet → `SmåbarnstilleggKorrigeringService.leggTilSmåbarnstilleggPåBehandling` (`@Transactional`) → hent tilkjent ytelse/andeler → overlappkontroll → kombiner valgt måned med `SatsType.SMA`-tidslinjen → lag andel for fagsakens aktør → legg i managed set → skriv logg → bygg utvidet behandling.

### 4. Reelle grener

Eksisterende overlapp gir funksjonell feil. Uten overlapp opprettes andel bare der satstidslinjen har verdi; kombinasjonen bruker `kombinerUtenNullMed`. Andelen får type `SMÅBARNSTILLEGG`, 100 prosent og sats/beløp lik månedens SMA-sats.

### 5. Lesing

Leser behandling/fagsak/aktør, redigerbarhet, tilkjent ytelse, eksisterende andeler og den kodebaserte satstidslinjen.

### 6. Lokal persistensvirkning

Nye andeler legges i `TilkjentYtelse.andelerTilkjentYtelse`; JPA cascade/dirty checking persisterer dem ved commit. En manuell-småbarnstillegg-logg lagres. Ingen eksplisitt steg-, vedtak-, simulerings- eller stønadFom/stønadTom-oppdatering utføres.

### 7. Kall til andre tjenester

Ingen domenespesifikke eksterne write-kall; tilgang og responsbygging kan gjøre eksterne lesekall.

### 8. Asynkrone ettervirkninger

Ingen. Senere beregning/simulering/iverksetting kan konsumere den nye andelen uten at dette endpointet starter en slik prosess.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med utvidet behandling. Ny andel og logg committes atomisk i servicetransaksjonen; valideringsfeil ruller tilbake. Responsbygging skjer etter commit.

### 10. Usikkerheter

Hvis satstidslinjen mangler valgt måned, kan `kombinerUtenNullMed` gi ingen ny andel uten eksplisitt feil; den konkrete satsdekningen er kode-/konfigurasjonsdata og er ikke antatt utover den faktiske kombinasjonen.

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: AndelTilkjentYtelse
  instances:
  - instanceRole: targetAndelTilkjentYtelse
    identity:
      input: path.behandlingId through repository association
      binding: AndelTilkjentYtelse.id or association key
    stateTransitions: []
    dataMutations:
    - field: AndelTilkjentYtelse persisted fields
      change: Nye andeler legges i `TilkjentYtelse.andelerTilkjentYtelse`; JPA cascade/dirty checking persisterer dem ved commit. En manuell-småbarnstillegg-logg lagres. Ingen eksplisitt steg-, vedtak-, simulerings- eller stønadFom/stønadTom-oppdatering utføres.
      reasonNotState: 源码未证明这些字段构成独立有限业务状态维度
    observations: []
observations:
- objectType: TilkjentYtelse
  instanceRole: observedTilkjentYtelse
  identity:
    input: path.behandlingId
    binding: TilkjentYtelse.id 或查询关联键
  reason: 本 Endpoint 对该对象只读取、校验、构造响应或关联异步后续，未确认同步本地状态转移
  evidence: &id001
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/småbarnstilleggkorrigering/SmåbarnstilleggKorrigeringController.kt
    lines: 35-55
    fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/småbarnstilleggkorrigering/SmåbarnstilleggKorrigeringService.kt
    lines: 32-52
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
sourceVerifiedPersistence:
  summary: Nye andeler legges i `TilkjentYtelse.andelerTilkjentYtelse`; JPA cascade/dirty checking persisterer dem ved commit. En manuell-småbarnstillegg-logg lagres. Ingen eksplisitt steg-, vedtak-, simulerings- eller stønadFom/stønadTom-oppdatering utføres.
  evidence: *id001
transactionFacts:
  boundary: LOCAL_TRANSACTION
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: true
  partialSuccessPossible: true
  detail: Ingen. Senere beregning/simulering/iverksetting kan konsumere den nye andelen uten at dette endpointet starter en slik prosess. HTTP 200 med utvidet behandling. Ny andel og logg committes atomisk i servicetransaksjonen; valideringsfeil ruller tilbake. Responsbygging skjer etter commit.
asyncContinuations: []
unresolvedPreStates: []
```
