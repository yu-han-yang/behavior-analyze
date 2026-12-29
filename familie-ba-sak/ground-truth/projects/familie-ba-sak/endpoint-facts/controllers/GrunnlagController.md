# GrunnlagController

## POST /api/behandlinger/{behandlingId}/legg-til-barn

- **Operation ID:** `leggTilBarnIPersonopplysningsgrunnlag`
- **Handler:** `GrunnlagController.leggTilBarnIPersonopplysningsgrunnlag`
- **Type:** `SYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Legger et barn til behandlingens personopplysningsgrunnlag ved å bygge et nytt registerbasert grunnlag, logger tillegget og tilbakestiller behandlingen til vilkårsvurdering med sletting av senere beregnings-/vedtaksdata.

### 2. Input og validering

Tar `behandlingId` og `LeggTilBarnDto(barnIdent)`. Krever behandlingstilgang `UPDATE`, minst `SAKSBEHANDLER` og redigerbar behandling. Identen må kunne løses; aktivt persongrunnlag må finnes. Barnets aktør kan ikke allerede finnes i grunnlagets barneliste. Ingen Bean Validation på identformat eller eksplisitt forelder/barn-relasjonskontroll.

### 3. Felles kallkjede

Tilgang/rolle → hent og valider behandling → `PersongrunnlagService.leggTilBarnIPersonopplysningsgrunnlag` (`@Transactional`) → hent/lagre aktør → duplikatkontroll → bygg nytt grunnlag via PDL/kodeverk/ev. arbeidsforhold → arbeidsfordeling/statistikk → barn-lagt-til-logg → `TilbakestillBehandlingService.initierOgSettBehandlingTilVilkårsvurdering` (egen `@Transactional`) → initier vilkår, slett tilkjent ytelse/vedtaksperioder/tilbakekreving, sett steg, lagre vedtak → bygg utvidet behandling.

### 4. Reelle grener

Eksisterende barn gir funksjonell feil før nytt grunnlag. Migrering/satsendring bruker enkel PDL-info, ellers full registerinfo. Automatisk EØS-behandling kan hente arbeidsforhold og legge til én entydig far/medmor som annenpart. Etter lagring må det nye grunnlaget inneholde nøyaktig én person med barnets aktør, ellers kastes `Feil`. Vilkårsinitiering kan gjenbruke/avlede data fra forrige vedtatte behandling; arbeidsfordeling kan beholdes, opprettes eller endres.

### 5. Lesing

Leser behandling/fagsak, aktivt og eventuelt forrige persongrunnlag, aktør/ident, PDL-persondata og relasjoner, EØS-kodeverk, eventuelle arbeidsforhold, arbeidsfordeling, forrige vedtatte behandling, aktivt vedtak, vilkår og responsens komplette behandlingsdata.

### 6. Lokal persistensvirkning

Kan lagre aktør/personident. Deaktiverer gammelt personopplysningsgrunnlag og lagrer nytt med søker, tidligere barn, nytt barn og alle register-cascades. Kan endre arbeidsfordeling og skrive enhetslogg, saksstatistikk-mellomlagring og `BARN_LAGT_TIL`-logg. Deretter opprettes/endres vilkårsvurdering, tilkjent ytelse og vedtaksperioder slettes, behandlingens steg/statusdata oppdateres, lokal tilbakekreving slettes og aktivt vedtak flushes.

### 7. Kall til andre tjenester

PDL/system-PDL, familie-integrasjoner for tilgang/relasjonstilgang, EØS-kodeverk, eventuelt arbeidsforhold, arbeidsfordeling og ved enhetsendring Oppgave. Tilgangskontrollen kan også bruke familie-integrasjoner. Ingen ekstern tilbakekrevingssletting i den viste reset-kjeden; `slettTilbakekrevingPåBehandling` er lokal repositoryeffekt.

### 8. Asynkrone ettervirkninger

Ingen kildebekreftet task/producer. Saksstatistikk-eventet behandles synkront. Senere behandlingssteg må kjøres på nytt fra vilkårsvurdering.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med utvidet behandling. Controlleren har ingen ytre transaksjon: persongrunnlagsoppdateringen committes i én servicetransaksjon, deretter reset i en separat transaksjon. Feil i reset eller responsbygging kan derfor inntreffe etter at barnet og loggene er committet. Hver servicetransaksjon er lokalt atomisk, men hele endpointet er ikke det; eksterne kall kan heller ikke rulles tilbake.

### 10. Usikkerheter

Ingen uavklart lokal kontrollflyt. Hvorfor relasjonen til søker ikke valideres eksplisitt, og eksterne tjenesters idempotens, kan ikke utledes utover den viste koden.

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
      change: Kan lagre aktør/personident. Deaktiverer gammelt personopplysningsgrunnlag og lagrer nytt med søker, tidligere barn, nytt barn og alle register-cascades. Kan endre arbeidsfordeling og skrive enhetslogg, saksstatistikk-mellomlagring og `BARN_LAGT_TIL`-logg. Deretter opprettes/endres vilkårsvurdering, tilkjent ytelse og vedtaksperioder slettes, behandlingens steg/statusdata oppdateres, lokal tilbakekreving slettes og aktivt vedtak flushes.
      reasonNotState: 源码未证明这些字段构成独立有限业务状态维度
    observations: []
observations: null
sourceVerifiedPersistence:
  summary: Kan lagre aktør/personident. Deaktiverer gammelt personopplysningsgrunnlag og lagrer nytt med søker, tidligere barn, nytt barn og alle register-cascades. Kan endre arbeidsfordeling og skrive enhetslogg, saksstatistikk-mellomlagring og `BARN_LAGT_TIL`-logg. Deretter opprettes/endres vilkårsvurdering, tilkjent ytelse og vedtaksperioder slettes, behandlingens steg/statusdata oppdateres, lokal tilbakekreving slettes og aktivt vedtak flushes.
  evidence:
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/grunnlag/søknad/GrunnlagController.kt
    lines: 33-53
    fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/grunnlag/personopplysninger/PersongrunnlagService.kt
    lines: 124-144
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/TilbakestillBehandlingService.kt
    lines: 29-49
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
transactionFacts:
  boundary: MULTIPLE_LOCAL_TRANSACTIONS
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: false
  partialSuccessPossible: true
  detail: 'Ingen kildebekreftet task/producer. Saksstatistikk-eventet behandles synkront. Senere behandlingssteg må kjøres på nytt fra vilkårsvurdering. HTTP 200 med utvidet behandling. Controlleren har ingen ytre transaksjon: persongrunnlagsoppdateringen committes i én servicetransaksjon, deretter reset i en separat transaksjon. Feil i reset eller responsbygging kan derfor inntreffe etter at barnet og loggene er committet. Hver servicetransaksjon er lokalt atomisk, men hele endpointet er ikke det; eksterne kall kan heller ikke rulles tilbake.'
asyncContinuations: []
unresolvedPreStates: []
```
