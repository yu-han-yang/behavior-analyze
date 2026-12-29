# VilkårController

## PUT /api/vilkaarsvurdering/{behandlingId}/annenvurdering/{annenVurderingId}

- **Operation ID:** `op.http.vilkar-controller.endre-annen-vurdering`
- **Handler:** `VilkårController.endreAnnenVurdering`
- **Type:** `SYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Endrer resultat, begrunnelse og type på én lagret «annen vurdering» og returnerer behandlingen i utvidet visningsformat.

### 2. Input og validering

Tar `behandlingId`, global `annenVurderingId` og `RestAnnenVurdering(id, resultat, type, begrunnelse)`. Krever Azure-token, behandlingstilgang `UPDATE`, minst `SAKSBEHANDLER` og redigerbar behandling. Den lagrede vurderingens behandling må være lik path-ID. Request-feltet `id` brukes ikke, og det finnes ingen Bean Validation eller kontroll av at innsendt type er den opprinnelige typen.

### 3. Felles kallkjede

Tilgang/rolle/redigerbarhet → `AnnenVurderingService.endreAnnenVurdering` (`@Transactional`) → `AnnenVurderingRepository.findById` → eierskapskontroll mot behandling → muter resultat/begrunnelse/type → repository `save` → bygg utvidet behandling.

### 4. Reelle grener

Manglende vurdering feiler. Vurdering knyttet til annen behandling feiler. Ellers overskrives alle tre mutable felter, også type; `null` begrunnelse er tillatt.

### 5. Lesing

Leser vurderingen med personresultat, vilkårsvurdering og behandling, samt alt grunnlag som `UtvidetBehandlingService` trenger til responsen.

### 6. Lokal persistensvirkning

Oppdaterer én `AnnenVurdering`-rad. Behandlingsresultat, steg, vedtaksperioder og tilbakekreving nullstilles ikke av dette endpointet.

### 7. Kall til andre tjenester

Ingen domenespesifikt eksternt write. Tilgangskontroll og bygging av utvidet behandling kan bruke integrasjonstjenester.

### 8. Asynkrone ettervirkninger

Ingen event, producer eller task opprettes.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med `Ressurs.success(RestUtvidetBehandling)`. Selve vurderingsendringen committes i servicetransaksjonen før responsen bygges; feil under responsbygging ruller derfor ikke endringen tilbake. Oppslag-, tilgangs- og eierskapsfeil propageres.

### 10. Usikkerheter

Hvorfor requestens `id` ignoreres og type kan byttes, fremgår ikke av koden; faktisk oppførsel er dokumentert uten å anta hensikt.

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: Vilkårsvurdering
  instances:
  - instanceRole: targetVilkrsvurdering
    identity:
      input: path.behandlingId through repository association
      binding: Vilkårsvurdering.id or association key
    stateTransitions: []
    dataMutations:
    - field: Vilkårsvurdering persisted fields
      change: Oppdaterer én `AnnenVurdering`-rad. Behandlingsresultat, steg, vedtaksperioder og tilbakekreving nullstilles ikke av dette endpointet.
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
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/vilkårsvurdering/VilkårController.kt
    lines: 66-86
    fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/vilkårsvurdering/AnnenVurderingService.kt
    lines: 27-47
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
sourceVerifiedPersistence:
  summary: Oppdaterer én `AnnenVurdering`-rad. Behandlingsresultat, steg, vedtaksperioder og tilbakekreving nullstilles ikke av dette endpointet.
  evidence: *id001
transactionFacts:
  boundary: LOCAL_TRANSACTION
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: true
  partialSuccessPossible: false
  detail: Ingen event, producer eller task opprettes. HTTP 200 med `Ressurs.success(RestUtvidetBehandling)`. Selve vurderingsendringen committes i servicetransaksjonen før responsen bygges; feil under responsbygging ruller derfor ikke endringen tilbake. Oppslag-, tilgangs- og eierskapsfeil propageres.
asyncContinuations: []
unresolvedPreStates: []
```

## PUT /api/vilkaarsvurdering/{behandlingId}/{vilkaarId}

- **Operation ID:** `op.http.vilkar-controller.endre-vilkar`
- **Handler:** `VilkårController.endreVilkår`
- **Type:** `SYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Endrer én vilkårsperiode, tilpasser overlappende perioder av samme vilkårstype, lagrer vurderingen og setter behandlingen tilbake til vilkårsvurderingssteget.

### 2. Input og validering

Tar `behandlingId`, `vilkaarId` og `RestPersonResultat`. Krever Azure-token, `UPDATE`, minst `SAKSBEHANDLER` og redigerbar behandling. Requesten må inneholde nøyaktig ett vilkårresultat med path-ID. Resultatbegrunnelse valideres mot vilkårstype, resultat og regelverk; periodekombinasjoner, avslag uten dato og migreringsdato valideres i domenelogikken. Personen må kunne løses til et personresultat.

### 3. Felles kallkjede

Tilgang/rolle/redigerbarhet → `VilkårService.endreVilkår` (`@Transactional`) → aktiv vilkårsvurdering → person-/aktøroppslag → `muterPersonVilkårResultaterPut` → oppdater standardbegrunnelser → migreringskontroll → `VilkårsvurderingRepository.saveAndFlush` → separat `TilbakestillBehandlingService.resettStegVedEndringPåVilkår` (`@Transactional`) → slett vedtaksperioder og lokal tilbakekreving, sett resultat `IKKE_VURDERT`, sett steg `VILKÅRSVURDERING` → bygg respons.

### 4. Reelle grener

Den endrede perioden kan erstatte, splitte eller flytte grensene på eksisterende perioder. `BOR_MED_SØKER` tillater en særskilt overlapp mellom avslag og innvilgelse; andre typer avviser avslag uten periode kombinert med løpende oppfylt periode og omvendt. Manglende `avslagBegrunnelser` blir tom liste. Ident kan finnes lokalt eller hentes fra PDL uten eksplisitt lagring.

### 5. Lesing

Leser aktiv vilkårsvurdering/personresultater, personident/aktør, behandlingens fagsak og migreringsdato, aktivt vedtak/vedtaksperioder og tilbakekrevingsdata, samt responsgrunnlaget.

### 6. Lokal persistensvirkning

Oppdaterer/oppretter/sletter vilkårresultatrader gjennom aggregatet og lagrer med flush. Deretter slettes vedtaksperioder og lokal tilbakekreving, behandlingsresultatet settes til `IKKE_VURDERT`, og stegstatus flyttes tilbake til `VILKÅRSVURDERING`.

### 7. Kall til andre tjenester

PDL kan brukes ved ukjent ident. Tilgang og responsbygging kan bruke familie-integrasjoner. Ingen domenespesifikk producer eller ekstern write er funnet.

### 8. Asynkrone ettervirkninger

Ingen event eller task opprettes. Endringen påvirker senere beregning, vedtak og brev gjennom det tilbakestilte behandlingsløpet.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med oppdatert utvidet behandling. Vilkårsendring og reset utføres i to separate servicetransaksjoner uten ytre controllertransaksjon. Hvis reset eller responsbygging feiler etter første commit, kan vilkårsendringen være lagret uten komplett reset; feil i første transaksjon ruller dens skriver tilbake.

### 10. Usikkerheter

Ingen uavklart lokal gren. Eksternt PDL-/responsinnhold ligger utenfor repositoriet.

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: Vilkårsvurdering
  instances:
  - instanceRole: targetVilkrsvurdering
    identity:
      input: path.behandlingId through repository association
      binding: Vilkårsvurdering.id or association key
    stateTransitions: []
    dataMutations:
    - field: Vilkårsvurdering persisted fields
      change: Oppdaterer/oppretter/sletter vilkårresultatrader gjennom aggregatet og lagrer med flush. Deretter slettes vedtaksperioder og lokal tilbakekreving, behandlingsresultatet settes til `IKKE_VURDERT`, og stegstatus flyttes tilbake til `VILKÅRSVURDERING`.
      reasonNotState: 源码未证明这些字段构成独立有限业务状态维度
    observations: []
observations: null
sourceVerifiedPersistence:
  summary: Oppdaterer/oppretter/sletter vilkårresultatrader gjennom aggregatet og lagrer med flush. Deretter slettes vedtaksperioder og lokal tilbakekreving, behandlingsresultatet settes til `IKKE_VURDERT`, og stegstatus flyttes tilbake til `VILKÅRSVURDERING`.
  evidence:
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/vilkårsvurdering/VilkårController.kt
    lines: 44-64
    fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/vilkårsvurdering/VilkårService.kt
    lines: 49-69
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/TilbakestillBehandlingService.kt
    lines: 85-105
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
transactionFacts:
  boundary: LOCAL_TRANSACTION
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: true
  partialSuccessPossible: false
  detail: Ingen event eller task opprettes. Endringen påvirker senere beregning, vedtak og brev gjennom det tilbakestilte behandlingsløpet. HTTP 200 med oppdatert utvidet behandling. Vilkårsendring og reset utføres i to separate servicetransaksjoner uten ytre controllertransaksjon. Hvis reset eller responsbygging feiler etter første commit, kan vilkårsendringen være lagret uten komplett reset; feil i første transaksjon ruller dens skriver tilbake.
asyncContinuations: []
unresolvedPreStates: []
```

## GET /api/vilkaarsvurdering/vilkaarsbegrunnelser

- **Operation ID:** `op.http.vilkar-controller.hent-tekster-for-vilkarsbegrunnelser`
- **Handler:** `VilkårController.hentTeksterForVilkårsbegrunnelser`
- **Type:** `SYNC_READ`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Returnerer nasjonale og EØS-vilkårsbegrunnelser fra Sanity, gruppert etter vedtaksbegrunnelsestype og omformet til nedtrekksmenydata.

### 2. Input og validering

Ingen path-, query- eller body-input. Klassen krever Azure-token, men metoden har ingen eksplisitt behandlingstilgang, audit eller rollekrav. Sanity-data må kunne konverteres av de lokale mappingfunksjonene.

### 3. Felles kallkjede

Controller → `VilkårsvurderingService.hentVilkårsbegrunnelser` → `SanityService.hentSanityBegrunnelser` + `hentSanityEØSBegrunnelser` → map til `RestVedtakBegrunnelseTilknyttetVilkår` → slå sammen kartene → respons.

### 4. Reelle grener

Nasjonale og EØS-lister mappes separat og slås sammen med Kotlin `Map.plus`; resultatet avhenger av tilgjengelige Sanity-elementer og deres klassifisering. Ingen behandlingsspesifikk filtrering utføres her.

### 5. Lesing

Leser begrunnelsesmetadata via SanityService; ingen lokal behandling eller repository leses direkte.

### 6. Lokal persistensvirkning

Ingen.

### 7. Kall til andre tjenester

Sanity brukes som ekstern datakilde, eventuelt via tjenestens cachemekanisme.

### 8. Asynkrone ettervirkninger

Ingen.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med `Ressurs.success(Map<VedtakBegrunnelseType, List<...>>)`. Sanity-/mappingfeil propageres. Ingen transaksjon eller lokalt snapshot.

### 10. Usikkerheter

Den konkrete teksten og publiseringsstatusen styres i Sanity utenfor repositoriet; den lokale mappingen er avklart.

## POST /api/vilkaarsvurdering/{behandlingId}

- **Operation ID:** `op.http.vilkar-controller.nytt-vilkar`
- **Handler:** `VilkårController.nyttVilkår`
- **Type:** `SYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Legger til en ny, uvurdert periode for en vilkårstype på en person og setter behandlingen tilbake til vilkårsvurdering.

### 2. Input og validering

Tar `behandlingId` og `RestNyttVilkår(personIdent, vilkårType)`. Krever Azure-token, `UPDATE`, minst `SAKSBEHANDLER` og redigerbar behandling. Personen må finnes i aktiv vilkårsvurdering. Det kan ikke allerede finnes en uvurdert periode av samme type. For `UTVIDET_BARNETRYGD` må behandlingstypen tillate endring eller vurderingen allerede inneholde typen, og personen må være søker, ikke barn.

### 3. Felles kallkjede

Tilgang/rolle/redigerbarhet → `VilkårService.postVilkår` (`@Transactional`) → aktiv vurdering → eventuell utvidet-validering og `BehandlingstemaService.oppdaterBehandlingstema` → personoppslag → opprett `VilkårResultat(IKKE_VURDERT)` → `saveAndFlush` → separat reset av vedtaksperioder/tilbakekreving/resultat/steg → bygg respons.

### 4. Reelle grener

Vanlige vilkårstyper går direkte til opprettelse. `UTVIDET_BARNETRYGD` setter underkategori `UTVIDET`; hvis tema faktisk endres, lagres behandlingen og åpne oppgaver patches. Automatisk behandling gjør temaoppdateringen til no-op. Eksisterende uvurdert periode gir funksjonell feil.

### 5. Lesing

Leser aktiv vilkårsvurdering, behandling, personresultat og ident/aktør. Utvidet-grenen leser aktivt persongrunnlag og kan lese tidligere/løpende behandlingsdata for temaavledning. Reset og respons leser vedtak, perioder og øvrig behandlingsgrunnlag.

### 6. Lokal persistensvirkning

Oppretter vilkårresultat. Utvidet-grenen kan oppdatere behandlingens underkategori. Etter commit slettes vedtaksperioder og lokal tilbakekreving, resultat settes `IKKE_VURDERT`, og steget settes til `VILKÅRSVURDERING`.

### 7. Kall til andre tjenester

PDL kan brukes for identoppslag. Når behandlingstema endres patches tilknyttede oppgaver via OppgaveService. Tilgang og respons kan bruke integrasjonstjenester.

### 8. Asynkrone ettervirkninger

Ingen lokal event/task/producer. Oppgavepatch er synkron i temaoppdateringen.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med utvidet behandling. Opprettelse og eventuell tema-/oppgaveoppdatering ligger i første transaksjon; reset er en separat transaksjon. Første commit kan derfor bestå hvis reset eller responsbygging senere feiler. Feil før commit ruller første transaksjon tilbake.

### 10. Usikkerheter

Oppgave- og PDL-systemenes svar ligger utenfor repositoriet; lokal kontrollflyt er avklart.

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: Vilkårsvurdering
  instances:
  - instanceRole: newVilkrsvurdering
    identity:
      input: generated id; association from path.behandlingId
      binding: Vilkårsvurdering.id
    stateTransitions:
    - stateDimension: persistenceLifecycle
      sourceMapping:
        fields:
        - repository existence for Vilkårsvurdering.id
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
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/vilkårsvurdering/VilkårController.kt
        lines: 131-151
        fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/vilkårsvurdering/VilkårService.kt
        lines: 128-148
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/behandlingstema/BehandlingstemaService.kt
        lines: 31-51
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
    dataMutations: []
    observations: []
observations: null
sourceVerifiedPersistence:
  summary: Oppretter vilkårresultat. Utvidet-grenen kan oppdatere behandlingens underkategori. Etter commit slettes vedtaksperioder og lokal tilbakekreving, resultat settes `IKKE_VURDERT`, og steget settes til `VILKÅRSVURDERING`.
  evidence: *id001
transactionFacts:
  boundary: MULTIPLE_LOCAL_TRANSACTIONS
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: false
  partialSuccessPossible: true
  detail: Ingen lokal event/task/producer. Oppgavepatch er synkron i temaoppdateringen. HTTP 200 med utvidet behandling. Opprettelse og eventuell tema-/oppgaveoppdatering ligger i første transaksjon; reset er en separat transaksjon. Første commit kan derfor bestå hvis reset eller responsbygging senere feiler. Feil før commit ruller første transaksjon tilbake.
asyncContinuations: []
unresolvedPreStates: []
```

## DELETE /api/vilkaarsvurdering/{behandlingId}/vilkaar

- **Operation ID:** `op.http.vilkar-controller.slett-vilkar`
- **Handler:** `VilkårController.slettVilkår`
- **Type:** `SYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Fjerner alle perioder av vilkåret `UTVIDET_BARNETRYGD` for én person, endrer behandlingens underkategori til ordinær og resetter behandlingsløpet.

### 2. Input og validering

Tar `behandlingId` og `RestSlettVilkår(personIdent, vilkårType)`. Krever Azure-token, `DELETE`, minst `SAKSBEHANDLER` og redigerbar behandling. Sletting tillates bare når behandlingen kan legge til/fjerne utvidet vilkår, requesttypen er nøyaktig `UTVIDET_BARNETRYGD`, og forrige vedtatte behandling ikke hadde dette vilkåret for personen.

### 3. Felles kallkjede

Tilgang/rolle/redigerbarhet → `VilkårService.deleteVilkår` (`@Transactional`) → aktiv vurdering/person/behandling → eventuell forrige vedtatte behandling og dens vurdering → valider sletting → fjern alle matchende resultater → `BehandlingstemaService` til `ORDINÆR` → lagre vurdering → separat reset → bygg respons.

### 4. Reelle grener

Ugyldig behandlingstype, annen vilkårstype eller arvet utvidet vilkår gir samme funksjonelle feil. Uten forrige vedtatte behandling er arvekontrollen false. Temaoppdatering er no-op for automatisk behandling eller uendret avledet tema; ved faktisk endring patches oppgaver. Hvis ingen matchende perioder finnes, fortsetter koden likevel med temaoppdatering og lagring.

### 5. Lesing

Leser aktiv og eventuelt forrige aktiv vilkårsvurdering, behandling/forrige vedtatte behandling, personident/aktør, temaavledningsgrunnlag, vedtak/perioder/tilbakekreving og responsgrunnlag.

### 6. Lokal persistensvirkning

Fjerner matchende vilkårresultater med aggregatets relasjonsmekanisme, kan lagre underkategori `ORDINÆR`, og lagrer vurderingen med flush. Deretter slettes vedtaksperioder og lokal tilbakekreving, resultat nullstilles og steg flyttes tilbake.

### 7. Kall til andre tjenester

PDL kan brukes for identoppslag. Oppgaver patches hvis behandlingstema endres. Tilgang og respons kan bruke familie-integrasjoner.

### 8. Asynkrone ettervirkninger

Ingen event, producer eller task opprettes.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med utvidet behandling. Sletting/temaendring og reset er separate transaksjoner; lagret sletting kan bestå hvis reset eller responsbygging feiler. Feil under første transaksjon ruller dens lokale writes tilbake, men atomisitet mot ekstern oppgavepatch kan ikke utledes som databaseatomisk.

### 10. Usikkerheter

Ekstern oppgavepatch har ingen kildebekreftet distribuert transaksjon; øvrig lokal kontrollflyt er avklart.

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: Vilkårsvurdering
  instances:
  - instanceRole: targetVilkrsvurdering
    identity:
      input: path.behandlingId through repository association
      binding: Vilkårsvurdering.id or association key
    stateTransitions:
    - stateDimension: persistenceLifecycle
      sourceMapping:
        fields:
        - repository existence for Vilkårsvurdering.id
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
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/vilkårsvurdering/VilkårController.kt
        lines: 113-133
        fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/vilkårsvurdering/VilkårService.kt
        lines: 97-117
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
    dataMutations: []
    observations: []
observations: null
sourceVerifiedPersistence:
  summary: Fjerner matchende vilkårresultater med aggregatets relasjonsmekanisme, kan lagre underkategori `ORDINÆR`, og lagrer vurderingen med flush. Deretter slettes vedtaksperioder og lokal tilbakekreving, resultat nullstilles og steg flyttes tilbake.
  evidence: *id001
transactionFacts:
  boundary: MULTIPLE_LOCAL_TRANSACTIONS
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: false
  partialSuccessPossible: true
  detail: Ingen event, producer eller task opprettes. HTTP 200 med utvidet behandling. Sletting/temaendring og reset er separate transaksjoner; lagret sletting kan bestå hvis reset eller responsbygging feiler. Feil under første transaksjon ruller dens lokale writes tilbake, men atomisitet mot ekstern oppgavepatch kan ikke utledes som databaseatomisk.
asyncContinuations: []
unresolvedPreStates: []
```

## DELETE /api/vilkaarsvurdering/{behandlingId}/{vilkaarId}

- **Operation ID:** `op.http.vilkar-controller.slett-vilkarsperiode`
- **Handler:** `VilkårController.slettVilkårsperiode`
- **Type:** `SYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Sletter eller nullstiller én vilkårsperiode for oppgitt person og resetter behandlingen til vilkårsvurdering.

### 2. Input og validering

Tar `behandlingId`, `vilkaarId` og request body som rå `String personIdent`. Krever Azure-token, `DELETE`, minst `SAKSBEHANDLER` og redigerbar behandling. Identen må kunne løses til aktør med aktiv ident; aktiv vurdering og personresultat må finnes. Periodens slettbarhet avgjøres av `PersonResultat.slettEllerNullstill`.

### 3. Felles kallkjede

Tilgang/rolle/redigerbarhet → `PersonidentService.hentAktør` → lokal ident eller PDL → `VilkårService.deleteVilkårsperiode` (`@Transactional`) → aktiv vurdering/personresultat → `muterPersonResultatDelete`/`slettEllerNullstill` → `saveAndFlush` → separat reset av perioder/tilbakekreving/resultat/steg → bygg respons.

### 4. Reelle grener

Når faktisk sletting ville etterlate en glippe eller når bare én periode finnes, nullstiller domenemetoden perioden i stedet; ellers fjernes den. Ident kan finnes lokalt eller hentes fra PDL uten eksplisitt persistering. Feil person eller periode gir domene-/oppslagsfeil.

### 5. Lesing

Leser ident/aktør, aktiv vilkårsvurdering og personresultat med perioder, deretter vedtak/vedtaksperioder, lokal tilbakekreving og komplett responsgrunnlag.

### 6. Lokal persistensvirkning

Fjerner eller nullstiller vilkårresultatet og lagrer vurderingen med flush. I neste transaksjon slettes vedtaksperioder og lokal tilbakekreving, behandlingsresultatet settes `IKKE_VURDERT`, og steget settes `VILKÅRSVURDERING`.

### 7. Kall til andre tjenester

PDL kan kalles for ukjent ident. Tilgang og responsbygging kan bruke familie-integrasjoner. Ingen domenespesifikk ekstern write.

### 8. Asynkrone ettervirkninger

Ingen event, producer eller task opprettes.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med utvidet behandling. Vilkårsperiodemutasjonen og reset er separate transaksjoner; første kan være committet selv om reset eller respons feiler. Oppslags-, domene- og tilgangsfeil propageres.

### 10. Usikkerheter

Ingen uavklart lokal gren; ekstern PDL-tilgjengelighet kan ikke fastslås fra repositoriet.

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: Vilkårsvurdering
  instances:
  - instanceRole: targetVilkrsvurdering
    identity:
      input: path.behandlingId through repository association
      binding: Vilkårsvurdering.id or association key
    stateTransitions: []
    dataMutations:
    - field: Vilkårsvurdering.vilkårResultater
      change: Fjerner eller nullstiller vilkårresultatet og lagrer vurderingen med flush. I neste transaksjon slettes vedtaksperioder og lokal tilbakekreving, behandlingsresultatet settes `IKKE_VURDERT`, og steget settes `VILKÅRSVURDERING`.
      reasonNotState: 源码分支可能物理删除或仅清空期间，不能统一证明为 EXISTING -> DELETED
    observations: []
observations: null
sourceVerifiedPersistence:
  summary: Fjerner eller nullstiller vilkårresultatet og lagrer vurderingen med flush. I neste transaksjon slettes vedtaksperioder og lokal tilbakekreving, behandlingsresultatet settes `IKKE_VURDERT`, og steget settes `VILKÅRSVURDERING`.
  evidence:
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/vilkårsvurdering/VilkårController.kt
    lines: 88-108
    fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/vilkårsvurdering/domene/PersonResultat.kt
    lines: 93-113
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/personident/PersonidentService.kt
    lines: 76-96
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/vilkårsvurdering/VilkårService.kt
    lines: 85-105
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
transactionFacts:
  boundary: MULTIPLE_LOCAL_TRANSACTIONS
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: false
  partialSuccessPossible: true
  detail: Ingen event, producer eller task opprettes. HTTP 200 med utvidet behandling. Vilkårsperiodemutasjonen og reset er separate transaksjoner; første kan være committet selv om reset eller respons feiler. Oppslags-, domene- og tilgangsfeil propageres.
asyncContinuations: []
unresolvedPreStates: []
```
