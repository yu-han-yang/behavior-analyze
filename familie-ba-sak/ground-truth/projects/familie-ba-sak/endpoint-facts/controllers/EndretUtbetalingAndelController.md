# EndretUtbetalingAndelController

## DELETE /api/endretutbetalingandel/{behandlingId}/{endretUtbetalingAndelId}

- **Operation ID:** `fjernEndretUtbetalingAndelOgOppdaterTilkjentYtelse`
- **Handler:** `EndretUtbetalingAndelController.fjernEndretUtbetalingAndelOgOppdaterTilkjentYtelse`
- **Type:** `SYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Sletter en endret-utbetaling-andel, regenererer tilkjent ytelse for behandlingen og tilpasser EØS-kompetanser, før senere vedtaks-/tilbakekrevingsdata tilbakestilles til behandlingsresultatsteget.

### 2. Input og validering

`behandlingId: Long` og `endretUtbetalingAndelId: Long`. Krever behandlingstilgang med audit-event `DELETE`, minst `SAKSBEHANDLER` og at pathens behandling ikke er låst for redigering. Koden validerer ikke at andel-ID-en tilhører denne behandlingen.

### 3. Felles kallkjede

Tilgang/rolle → hent/redigerbarhetsvalider behandling → transaksjonell `EndretUtbetalingAndelService.fjern...` → `EndretUtbetalingAndelRepository.deleteById` → hent aktivt persongrunnlag → `BeregningService.oppdaterBehandlingMedBeregning` → erstatt tilkjent ytelse → varsle tilkjent-ytelse- og endret-andel-abonnenter, blant annet kompetansetilpasning → separat transaksjonell `TilbakestillBehandlingTilBehandlingsresultatService` → bygg utvidet behandling.

### 4. Reelle grener

Manglende/låst behandling avvises. Sletting av ukjent ID gir repositoryutfall/feil ved flush. En ID fra en annen behandling kan slettes, mens beregning og tilbakestilling utføres for pathens behandling. Allerede tilbakestilt behandling gjør reset-delen til no-op; ellers slettes vedtaksperioder og tilbakekreving og steget settes til `BEHANDLINGSRESULTAT`.

### 5. Lesing

Leser tilgang, behandling, aktivt person-/vilkårsgrunnlag, øvrige endrede andeler, tilkjent ytelse, EØS-kompetanser og aktivt vedtak/steg for reset.

### 6. Lokal persistensvirkning

Sletter andelraden, erstatter tilkjent ytelse og tilhørende beregningsdata, kan oppdatere kompetanser via synkrone abonnenter, og sletter senere vedtaksperioder/tilbakekreving før stegtilbakestilling.

### 7. Kall til andre tjenester

Ved regenerering kan småbarnstilleggstjenesten hente overgangsstønadsperioder fra EF-sak for ikke-satsendringsbehandling. Tilgang kan kalle familie-integrasjoner. Ingen producer brukes.

### 8. Asynkrone ettervirkninger

Ingen; abonnentene kalles synkront i servicetransaksjonen.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med utvidet behandling. Sletting/beregning/abonnenter er én transaksjon, mens reset er en etterfølgende separat transaksjon; reset- eller responsefeil kan derfor oppstå etter at sletting og ny beregning er committet. Eksternt EF-oppslag er ikke transaksjonelt. 

### 10. Usikkerheter

Ingen uavklart kontrollflyt. Manglende eierskapsvalidering mellom andel-ID og behandling er kildebekreftet.

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: EndretUtbetalingAndel
  instances:
  - instanceRole: targetEndretUtbetalingAndel
    identity:
      input: path.endretUtbetalingAndelId
      binding: EndretUtbetalingAndel.id
    stateTransitions:
    - stateDimension: persistenceLifecycle
      sourceMapping:
        fields:
        - repository existence for EndretUtbetalingAndel.id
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
        boundary: MULTIPLE_LOCAL_TRANSACTIONS
        committedBeforeHttpSuccess: true
        rollbackOnLocalFailure: false
      asyncBoundary: SYNCHRONOUS_LOCAL
      evidence: &id001
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/endretutbetaling/EndretUtbetalingAndelController.kt
        lines: 69-89
        fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/beregning/BeregningService.kt
        lines: 160-180
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
    dataMutations: []
    observations: []
observations: null
sourceVerifiedPersistence:
  summary: Sletter andelraden, erstatter tilkjent ytelse og tilhørende beregningsdata, kan oppdatere kompetanser via synkrone abonnenter, og sletter senere vedtaksperioder/tilbakekreving før stegtilbakestilling.
  evidence: *id001
transactionFacts:
  boundary: MULTIPLE_LOCAL_TRANSACTIONS
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: false
  partialSuccessPossible: true
  detail: Ingen; abonnentene kalles synkront i servicetransaksjonen. HTTP 200 med utvidet behandling. Sletting/beregning/abonnenter er én transaksjon, mens reset er en etterfølgende separat transaksjon; reset- eller responsefeil kan derfor oppstå etter at sletting og ny beregning er committet. Eksternt EF-oppslag er ikke transaksjonelt.
asyncContinuations: []
unresolvedPreStates: []
```

## POST /api/endretutbetalingandel/{behandlingId}

- **Operation ID:** `lagreEndretUtbetalingAndelOgOppdaterTilkjentYtelse`
- **Handler:** `EndretUtbetalingAndelController.lagreEndretUtbetalingAndelOgOppdaterTilkjentYtelse`
- **Type:** `SYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Oppretter en tom endret-utbetaling-andel som frontend senere kan fylle ut, og tilbakestiller behandlingen til behandlingsresultatsteget.

### 2. Input og validering

Bare `behandlingId`. Krever behandlingstilgang `UPDATE`, `SAKSBEHANDLER` og redigerbar behandling. Ingen grense for antall tomme rader valideres her.

### 3. Felles kallkjede

Tilgang/rolle → hent/redigerbar behandling → `EndretUtbetalingAndelService.opprettTomEndretUtbetalingAndelOgOppdaterTilkjentYtelse` → repository-save av tom rad → separat `TilbakestillBehandlingTilBehandlingsresultatService` → eventuelt slett vedtaksperioder/tilbakekreving og reset steg → bygg utvidet behandling.

### 4. Reelle grener

Hver vellykket request oppretter en ny tom rad; det finnes ingen duplikatgren. Reset er no-op dersom behandlingen allerede står på ikke-utført behandlingsresultat, ellers rydder den senere data.

### 5. Lesing

Leser behandling/status og ved reset aktivt vedtak, steg, vedtaksperioder og tilbakekreving; responsen leser utvidet grunnlag.

### 6. Lokal persistensvirkning

Lagrer `EndretUtbetalingAndel` med bare behandlingId og alle vurderingsfelt null. Til tross for metodenavnet regenererer denne metoden ikke tilkjent ytelse. Reset kan slette vedtaksperioder/tilbakekreving og endre steg.

### 7. Kall til andre tjenester

Ingen utover eventuell ekstern tilgangskontroll.

### 8. Asynkrone ettervirkninger

Ingen.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med utvidet behandling. Opprettelse og reset utføres i separate transaksjoner; en resetfeil kan gi feilrespons etter at den tomme raden er committet. Responsbygging skjer etter begge.

### 10. Usikkerheter

Ingen.

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: EndretUtbetalingAndel
  instances:
  - instanceRole: newEndretUtbetalingAndel
    identity:
      input: generated id; association from path.behandlingId
      binding: EndretUtbetalingAndel.id
    stateTransitions:
    - stateDimension: persistenceLifecycle
      sourceMapping:
        fields:
        - repository existence for EndretUtbetalingAndel.id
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
        boundary: MULTIPLE_LOCAL_TRANSACTIONS
        committedBeforeHttpSuccess: true
        rollbackOnLocalFailure: false
      asyncBoundary: SYNCHRONOUS_LOCAL
      evidence: &id001
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/endretutbetaling/EndretUtbetalingAndelController.kt
        lines: 98-118
        fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/endretutbetaling/EndretUtbetalingAndelService.kt
        lines: 124-144
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
    dataMutations: []
    observations: []
observations: null
sourceVerifiedPersistence:
  summary: Lagrer `EndretUtbetalingAndel` med bare behandlingId og alle vurderingsfelt null. Til tross for metodenavnet regenererer denne metoden ikke tilkjent ytelse. Reset kan slette vedtaksperioder/tilbakekreving og endre steg.
  evidence: *id001
transactionFacts:
  boundary: MULTIPLE_LOCAL_TRANSACTIONS
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: false
  partialSuccessPossible: true
  detail: Ingen. HTTP 200 med utvidet behandling. Opprettelse og reset utføres i separate transaksjoner; en resetfeil kan gi feilrespons etter at den tomme raden er committet. Responsbygging skjer etter begge.
asyncContinuations: []
unresolvedPreStates: []
```

## PUT /api/endretutbetalingandel/{behandlingId}/{endretUtbetalingAndelId}

- **Operation ID:** `oppdaterEndretUtbetalingAndelOgOppdaterTilkjentYtelse`
- **Handler:** `EndretUtbetalingAndelController.oppdaterEndretUtbetalingAndelOgOppdaterTilkjentYtelse`
- **Type:** `SYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Fyller ut eller endrer en endret-utbetaling-andel, validerer perioden/årsaken, regenererer behandlingens tilkjente ytelse og kompetanser, og tilbakestiller senere vedtaksdata.

### 2. Input og validering

Path har behandling- og andel-ID; body har nullable `personIdent`, prosent, fom/tom, årsak, delt-bosted-dato, søknadstidspunkt, begrunnelse og presentasjonsfelt. `personIdent!!` må være satt og personen må finnes i pathbehandlingen. Manglende prosent konverteres til 0; tom kan automatisk utledes. Det valideres obligatoriske felt, fom≤tom, årsaksspesifikke regler, prosent mot årsak, overlapp og at perioden ligger innenfor personens tilkjente ytelse. Krever tilgang `UPDATE`, `SAKSBEHANDLER` og redigerbar behandling. Andelens behandlingId sammenlignes ikke med pathens.

### 3. Felles kallkjede

Tilgang/rolle → behandling → `EndretUtbetalingAndelRepository.getById` → finn person/aktivt persongrunnlag/tilkjent ytelse/andre endringer → kopier body til entitet → beregn/valider tom og årsak/periode/overlapp → saveAndFlush → `BeregningService.oppdaterBehandlingMedBeregning` → synkrone abonnenter/kompetansetilpasning → separat reset til behandlingsresultat → bygg utvidet behandling.

### 4. Reelle grener

Null `tom` fylles med beregnet gyldig fremtidig sluttdato når mulig. Årsakene `DELT_BOSTED`, `ETTERBETALING_3ÅR`, `ENDRE_MOTTAKER` og `ALLEREDE_UTBETALT` har forskjellige dato-/prosent-/vilkårskrav. En andel fra annen behandling kan muteres med en person fra pathbehandlingen; beregning og abonnenter kjøres for pathbehandlingen. Reset kan være no-op eller rydde senere data.

### 5. Lesing

Leser andel globalt etter ID, pathbehandlingens person-/vilkårs-/ytelsesgrunnlag, andre endringer, EØS-kompetanser og resetgrunnlag.

### 6. Lokal persistensvirkning

Oppdaterer andelens person/prosent/periode/årsak/datoer/begrunnelse, erstatter pathbehandlingens tilkjente ytelse og overgangsstønadsgrunnlag ved beregning, kan tilpasse kompetanser, og rydder vedtaksperioder/tilbakekreving/steg.

### 7. Kall til andre tjenester

Ikke-satsendringsberegning kan POST-e til EF-sak for overgangsstønadsperioder. Tilgang kan bruke familie-integrasjoner.

### 8. Asynkrone ettervirkninger

Ingen; beregnings- og kompetanseabonnenter utføres synkront.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med utvidet behandling. Andel/beregning/abonnenter committes i første transaksjon; reset er separat. Dermed kan feil i reset eller responsbygging komme etter at oppdateringen er varig. Eksternt EF-oppslag er ikke rollbackbart.

### 10. Usikkerheter

Ingen uavklart kildekodegren; automatisk tom og årsaksvalidering er datodrevet. Manglende eierskapsvalidering er eksplisitt.

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: EndretUtbetalingAndel
  instances:
  - instanceRole: targetEndretUtbetalingAndel
    identity:
      input: path.endretUtbetalingAndelId
      binding: EndretUtbetalingAndel.id
    stateTransitions: []
    dataMutations:
    - field: EndretUtbetalingAndel persisted fields
      change: Oppdaterer andelens person/prosent/periode/årsak/datoer/begrunnelse, erstatter pathbehandlingens tilkjente ytelse og overgangsstønadsgrunnlag ved beregning, kan tilpasse kompetanser, og rydder vedtaksperioder/tilbakekreving/steg.
      reasonNotState: 源码未证明这些字段构成独立有限业务状态维度
    observations: []
observations: null
sourceVerifiedPersistence:
  summary: Oppdaterer andelens person/prosent/periode/årsak/datoer/begrunnelse, erstatter pathbehandlingens tilkjente ytelse og overgangsstønadsgrunnlag ved beregning, kan tilpasse kompetanser, og rydder vedtaksperioder/tilbakekreving/steg.
  evidence:
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/endretutbetaling/EndretUtbetalingAndelController.kt
    lines: 37-57
    fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/beregning/BeregningService.kt
    lines: 160-180
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
transactionFacts:
  boundary: LOCAL_TRANSACTION
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: true
  partialSuccessPossible: false
  detail: Ingen; beregnings- og kompetanseabonnenter utføres synkront. HTTP 200 med utvidet behandling. Andel/beregning/abonnenter committes i første transaksjon; reset er separat. Dermed kan feil i reset eller responsbygging komme etter at oppdateringen er varig. Eksternt EF-oppslag er ikke rollbackbart.
asyncContinuations: []
unresolvedPreStates: []
```

## POST /api/endretutbetalingandel/{behandlingId}/tilbakestill

- **Operation ID:** `tilbakestillBehandlingTilBehandlingsresultat`
- **Handler:** `EndretUtbetalingAndelController.tilbakestillBehandlingTilBehandlingsresultat`
- **Type:** `SYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Tilbakestiller behandlingen til et ikke-utført behandlingsresultatsteg og fjerner data som hører til senere steg, uten å endre noen endret-utbetaling-andel.

### 2. Input og validering

`behandlingId`. Krever behandlingstilgang `UPDATE`, `SAKSBEHANDLER` (handlingsteksten er «Opprett endretutbetalingandel») og redigerbar behandling.

### 3. Felles kallkjede

Tilgang/rolle → hent/redigerbar behandling → transaksjonell `TilbakestillBehandlingTilBehandlingsresultatService.tilbakestillBehandlingTilBehandlingsresultat` → sjekk gjeldende steg → eventuelt `VedtaksperiodeHentOgPersisterService.slettVedtaksperioderFor` → `TilbakekrevingService.slettTilbakekrevingPåBehandling` → `BehandlingService.leggTilStegPåBehandlingOgSettTidligereStegSomUtført`.

### 4. Reelle grener

Står siste steg allerede som `BEHANDLINGSRESULTAT/IKKE_UTFØRT`, returneres uten writes. Ellers slettes vedtaksperioder/tilbakekreving og stegtilstander justeres. Manglende behandling/vedtak eller låst status gir feil.

### 5. Lesing

Leser behandling/status/steg, aktivt vedtak, vedtaksperioder og eventuell tilbakekrevingsrad.

### 6. Lokal persistensvirkning

Kan slette vedtaksperioder og tilbakekreving og sette behandlingen tilbake til behandlingsresultatsteget. Endret-utbetaling-andeler og tilkjent ytelse berøres ikke.

### 7. Kall til andre tjenester

Ingen utover eventuell ekstern tilgangskontroll.

### 8. Asynkrone ettervirkninger

Ingen.

### 9. Retur, feil og transaksjonssynlighet

Returnerer HTTP 200 `Ressurs.success("OK")`. Reset-writes er én transaksjon og rulles tilbake samlet ved feil.

### 10. Usikkerheter

Ingen.

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: EndretUtbetalingAndel
  instances:
  - instanceRole: targetEndretUtbetalingAndel
    identity:
      input: path.behandlingId through repository association
      binding: EndretUtbetalingAndel.id or association key
    stateTransitions: []
    dataMutations:
    - field: EndretUtbetalingAndel persisted fields
      change: Kan slette vedtaksperioder og tilbakekreving og sette behandlingen tilbake til behandlingsresultatsteget. Endret-utbetaling-andeler og tilkjent ytelse berøres ikke.
      reasonNotState: 源码未证明这些字段构成独立有限业务状态维度
    observations: []
observations: null
sourceVerifiedPersistence:
  summary: Kan slette vedtaksperioder og tilbakekreving og sette behandlingen tilbake til behandlingsresultatsteget. Endret-utbetaling-andeler og tilkjent ytelse berøres ikke.
  evidence:
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/endretutbetaling/EndretUtbetalingAndelController.kt
    lines: 123-143
    fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/TilbakestillBehandlingTilBehandlingsresultatService.kt
    lines: 24-44
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/vedtak/vedtaksperiode/VedtaksperiodeHentOgPersisterService.kt
    lines: 30-50
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/tilbakekreving/TilbakekrevingService.kt
    lines: 84-104
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/BehandlingService.kt
    lines: 250-270
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
transactionFacts:
  boundary: LOCAL_TRANSACTION
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: true
  partialSuccessPossible: false
  detail: Ingen. Returnerer HTTP 200 `Ressurs.success("OK")`. Reset-writes er én transaksjon og rulles tilbake samlet ved feil.
asyncContinuations: []
unresolvedPreStates: []
```
