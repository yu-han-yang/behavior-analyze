# VedtaksperiodeMedBegrunnelserController

## GET /api/vedtaksperioder/brevbegrunnelser/{vedtaksperiodeId}

- **Operation ID:** `genererBrevBegrunnelserForPeriode`
- **Handler:** `VedtaksperiodeMedBegrunnelserController.genererBrevBegrunnelserForPeriode`
- **Type:** `SYNC_READ`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Genererer ferdige tekstbegrunnelser slik de vil inngå i brev for én vedtaksperiode, basert på periodens lagrede standard-/EØS-begrunnelser, fritekster og behandlingens faktagrunnlag.

### 2. Input og validering

Tar global `vedtaksperiodeId`. Slår først opp behandling-ID fra perioden, krever behandlingstilgang `ACCESS` og minst `VEILEDER`. Perioden, aktivt persongrunnlag og vilkårsvurdering må finnes; underliggende brevgrunnlag må kunne bygges.

### 3. Felles kallkjede

Periode→behandling-oppslag → tilgang/rolle → `BrevPeriodeService.genererBrevBegrunnelserForPeriode` → hent periode → bygg brevperiodegrunnlag fra vilkår, andeler/endringer, personer, søknad, kompetanse, Sanity og landkodeverk → hent begrunnelsesobjekter → fritekst direkte eller `BrevKlient.hentBegrunnelsestekst` per standard/EØS-data → dedupliser til set.

### 4. Reelle grener

Fritekst returneres uten familie-brev-kall. Nasjonal og EØS-standardbegrunnelse sendes til familie-brev; short-cache kan unngå kall. Ukjent runtime-type gir `Feil`. Deduplisering skjer etter tekstgenerering, så like tekster kollapser. Kompetanser kan filtreres ved automatisk EØS-migrering.

### 5. Lesing

Leser vedtaksperiode/vedtak/behandling, aktiv vilkårsvurdering og persongrunnlag, andeler og endrede utbetalinger, søknadsgrunnlag, forrige behandling, kompetanse og feature toggles.

### 6. Lokal persistensvirkning

Ingen databasewrite. Begrunnelsestekster kan legges i `shortCache`, og brevgrunnlaget skrives til secure log når `skalLogge` har standardverdien true.

### 7. Kall til andre tjenester

Sanity for begrunnelsesmetadata, integrasjonstjenesten for landkodeverk og familie-brev POST for hver ikke-fritekstbegrunnelse som ikke finnes i cache. Tilgang kan bruke familie-integrasjoner.

### 8. Asynkrone ettervirkninger

Ingen.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med `Ressurs.success(Set<String>)`. Manglende grunnlag/periode, ukjent type og eksterne feil propageres; delvis genererte tekster returneres ikke. Ingen samlet transaksjon, og sammensatt lesing er ikke et eksplisitt snapshot.

### 10. Usikkerheter

Sanity/familie-brevs tekstregler ligger utenfor repositoriet; lokal kontrollflyt er avklart.

## PUT /api/vedtaksperioder/endringstidspunkt

- **Operation ID:** `genererVedtaksperioderTilOgMedFørsteEndringstidspunkt`
- **Handler:** `VedtaksperiodeMedBegrunnelserController.genererVedtaksperioderTilOgMedFørsteEndringstidspunkt`
- **Type:** `SYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Lagrer et manuelt overstyrt endringstidspunkt på behandlingen og regenererer hele settet av vedtaksperioder for aktivt vedtak fra gjeldende og forrige behandlingsgrunnlag.

### 2. Input og validering

`RestGenererVedtaksperioderForOverstyrtEndringstidspunkt(behandlingId, overstyrtEndringstidspunkt)`. Krever behandlingstilgang `UPDATE`, minst `SAKSBEHANDLER`, aktivt vedtak og redigerbar behandling. Ingen Bean Validation av datoens forhold til behandlingens perioder.

### 3. Felles kallkjede

Tilgang/rolle → `VedtaksperiodeService.oppdaterEndringstidspunktOgGenererVedtaksperioderPåNytt` (`@Transactional`) → aktivt vedtak/redigerbarhet → sett `behandling.overstyrtEndringstidspunkt` og lagre uten DVH-event → bygg grunnlag fra person/vilkår/kompetanse/endret utbetaling/andeler/overgangsstønad/søknad + forrige vedtatte behandling → `genererVedtaksperioder` → slett alle eksisterende perioder → lagre nye → bygg utvidet behandling.

### 4. Reelle grener

Forrige vedtatte behandling kan mangle, da genereres uten forrige grunnlag. Søknad/aktiv vilkårsvurdering kan mangle og gir tomme lister der koden tillater det; aktivt persongrunnlag og vedtak er påkrevd. Generatoren lager periodetyper og grenser fra faktiske tidslinjer og det overstyrte tidspunktet. Alle tidligere begrunnelser/fritekster for de slettede periodene forsvinner; de kopieres ikke.

### 5. Lesing

Leser behandling/vedtak, aktivt person- og vilkårsgrunnlag, kompetanser, endrede utbetalinger, tilkjente andeler, lagrede perioder med overgangsstønad, uregistrerte barn og tilsvarende grunnlag fra forrige vedtatte behandling.

### 6. Lokal persistensvirkning

Oppdaterer `Behandling.overstyrtEndringstidspunkt` uten statistikkpublisering, sletter alle vedtaksperioder med cascade/orphan-relaterte begrunnelser og lagrer nygenererte perioder. Ingen annen behandlingstilbakestilling utføres.

### 7. Kall til andre tjenester

Ingen domenespesifikk ekstern write; regenereringen bruker lokale lagrede overgangsstønadsperioder, ikke EF-kall. Tilgang og responsbygging kan gjøre eksterne lesekall.

### 8. Asynkrone ettervirkninger

Ingen event/task. De nye periodene brukes senere i brev og vedtak.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med utvidet behandling. Overstyrt dato, sletting og nygenerering ligger i én ytre servicetransaksjon og rulles tilbake samlet ved feil. Respons bygges etter commit.

### 10. Usikkerheter

Den detaljerte periodiseringsalgoritmen er kildekodebasert og inputavhengig; faktaarket beskriver dens datakilder uten å gjette konkrete perioder for en ukjent behandling.

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: Vedtaksperiode
  instances:
  - instanceRole: targetVedtaksperiode
    identity:
      input: validated request business key
      binding: Vedtaksperiode.id or association key
    stateTransitions: []
    dataMutations:
    - field: Vedtaksperiode persisted fields
      change: Oppdaterer `Behandling.overstyrtEndringstidspunkt` uten statistikkpublisering, sletter alle vedtaksperioder med cascade/orphan-relaterte begrunnelser og lagrer nygenererte perioder. Ingen annen behandlingstilbakestilling utføres.
      reasonNotState: 源码未证明这些字段构成独立有限业务状态维度
    observations: []
observations:
- objectType: Behandling
  instanceRole: observedBehandling
  identity:
    input: validated request and repository association
    binding: Behandling.id 或查询关联键
  reason: 本 Endpoint 对该对象只读取、校验、构造响应或关联异步后续，未确认同步本地状态转移
  evidence: &id001
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/vedtak/vedtaksperiode/VedtaksperiodeMedBegrunnelserController.kt
    lines: 110-130
    fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/vedtak/vedtaksperiode/VedtaksperiodeService.kt
    lines: 327-347
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
sourceVerifiedPersistence:
  summary: Oppdaterer `Behandling.overstyrtEndringstidspunkt` uten statistikkpublisering, sletter alle vedtaksperioder med cascade/orphan-relaterte begrunnelser og lagrer nygenererte perioder. Ingen annen behandlingstilbakestilling utføres.
  evidence: *id001
transactionFacts:
  boundary: LOCAL_TRANSACTION
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: true
  partialSuccessPossible: true
  detail: Ingen event/task. De nye periodene brukes senere i brev og vedtak. HTTP 200 med utvidet behandling. Overstyrt dato, sletting og nygenerering ligger i én ytre servicetransaksjon og rulles tilbake samlet ved feil. Respons bygges etter commit.
asyncContinuations: []
unresolvedPreStates: []
```

## GET /api/vedtaksperioder/behandling/{behandlingId}/hent-vedtaksperioder

- **Operation ID:** `hentRestUtvidetVedtaksperiodeMedBegrunnelser`
- **Handler:** `VedtaksperiodeMedBegrunnelserController.hentRestUtvidetVedtaksperiodeMedBegrunnelser`
- **Type:** `SYNC_READ`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Returnerer behandlingens utvidede vedtaksperioder med lagrede begrunnelser, fritekster, utbetalingsdetaljer og – mens behandlingen utredes – gyldige begrunnelsesvalg.

### 2. Input og validering

Tar `behandlingId`. Metoden har ingen eksplisitt tilgangs-, audit- eller rollekontroll. Behandlingen må finnes; for ikke-avsluttet behandling må aktivt vedtak og persongrunnlag finnes.

### 3. Felles kallkjede

Controller → `VedtaksperiodeService.hentRestUtvidetVedtaksperiodeMedBegrunnelser` → hent behandling → statusgren → aktivt vedtak/persongrunnlag → lagrede perioder + andeler/endret utbetaling → map/sorter → eventuelt beregn gyldige begrunnelser fra Sanity og behandlingsgrunnlag → eventuelt minimer respons.

### 4. Reelle grener

`AVSLUTTET` gir alltid tom liste. `UTREDES` returnerer alle perioder med gyldige begrunnelser når listen ikke er tom. Andre ikke-avsluttede statuser filtrerer bort perioder uten begrunnelser og tømmer `gyldigeBegrunnelser`; dermed er responsen minimert. Manglende perioder gir tom liste.

### 5. Lesing

Leser behandling/status, aktivt vedtak/personopplysningsgrunnlag, lagrede vedtaksperioder og alle begrunnelsesrelasjoner, andeler/endret utbetaling og ved behov Sanity-/regelgrunnlag for gyldige valg.

### 6. Lokal persistensvirkning

Ingen.

### 7. Kall til andre tjenester

Sanity kan brukes når gyldige begrunnelser beregnes; underliggende grunnlagsbygging kan lese kodeverk. Ingen eksplisitt tilgangsklient kalles av endpointet.

### 8. Asynkrone ettervirkninger

Ingen.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med suksessliste. Manglende nødvendig grunnlag og eksterne feil propageres. Ingen samlet transaksjon; sammensatt respons er ikke et kildebekreftet konsistent snapshot.

### 10. Usikkerheter

Ingen uavklart lokal statusgren. Fraværet av tilgangskontroll er eksplisitt i controlleren.

## PUT /api/vedtaksperioder/fritekster/{vedtaksperiodeId}

- **Operation ID:** `oppdaterVedtaksperiodeMedFritekster`
- **Handler:** `VedtaksperiodeMedBegrunnelserController.oppdaterVedtaksperiodeMedFritekster`
- **Type:** `SYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Erstatter hele den ordnede listen av fritekstbegrunnelser på én vedtaksperiode og returnerer behandlingens oppdaterte perioder.

### 2. Input og validering

Tar global `vedtaksperiodeId` og `RestPutVedtaksperiodeMedFritekster(fritekster=[])`. Periode-ID brukes til å finne behandling; krever behandlingstilgang `UPDATE`, minst `SAKSBEHANDLER` og redigerbar behandling. Ingen Bean Validation av tom tekst, lengde eller antall. Ved lagring kan opphør/avslag ikke ha fritekst uten standard/EØS-begrunnelse, og `FORTSATT_INNVILGET` kan ikke ha både fritekst og nasjonal standardbegrunnelse.

### 3. Felles kallkjede

Periode→behandling → tilgang/rolle → hent periode/vedtak → redigerbarhet → map hver String til ny `VedtaksbegrunnelseFritekst` → clear/addAll i ordnet liste → `VedtaksperiodeHentOgPersisterService.lagre` → valider periode → repository saveAll → hent og returner oppdaterte perioder.

### 4. Reelle grener

Tom liste fjerner alle fritekster. Inputrekkefølge bevares. Valideringen for `FORTSATT_INNVILGET` ser bare nasjonale standardbegrunnelser i `harFriteksterOgStandardbegrunnelser`, ikke EØS-settet. Ugyldig kombinasjon gir funksjonell feil.

### 5. Lesing

Leser periode med vedtak/behandling og eksisterende begrunnelser, deretter hele perioderesponsens grunnlag.

### 6. Lokal persistensvirkning

Eksisterende fritekstrader fjernes via orphan removal og nye rader lagres med cascade. Standard- og EØS-begrunnelser beholdes.

### 7. Kall til andre tjenester

Tilgang kan bruke familie-integrasjoner; responsen kan lese Sanity når behandling er `UTREDES`. Ingen ekstern write.

### 8. Asynkrone ettervirkninger

Ingen. Nye fritekster brukes ved senere brevtekst-/PDF-generering.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med alle utvidede perioder. Oppdateringsmetoden har ingen `@Transactional`; repository `saveAll` har sin egen transaksjon, mens etterfølgende responslesing skjer separat. Persistens er fullført før responsen bygges, og en responsfeil ruller ikke fritekstendringen tilbake.

### 10. Usikkerheter

Ingen uavklart kontrollflyt; databasens kolonnelengde er ikke spesifisert i entiteten, så maksimal fritekstlengde kan ikke bekreftes her.

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: Vedtaksperiode
  instances:
  - instanceRole: targetVedtaksperiode
    identity:
      input: path.vedtaksperiodeId
      binding: Vedtaksperiode.id
    stateTransitions: []
    dataMutations:
    - field: Vedtaksperiode persisted fields
      change: Eksisterende fritekstrader fjernes via orphan removal og nye rader lagres med cascade. Standard- og EØS-begrunnelser beholdes.
      reasonNotState: 源码未证明这些字段构成独立有限业务状态维度
    observations: []
observations: null
sourceVerifiedPersistence:
  summary: Eksisterende fritekstrader fjernes via orphan removal og nye rader lagres med cascade. Standard- og EØS-begrunnelser beholdes.
  evidence:
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/vedtak/vedtaksperiode/VedtaksperiodeMedBegrunnelserController.kt
    lines: 82-102
    fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/vedtak/vedtaksperiode/VedtaksperiodeHentOgPersisterService.kt
    lines: 22-42
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
transactionFacts:
  boundary: LOCAL_TRANSACTION
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: true
  partialSuccessPossible: false
  detail: Ingen. Nye fritekster brukes ved senere brevtekst-/PDF-generering. HTTP 200 med alle utvidede perioder. Oppdateringsmetoden har ingen `@Transactional`; repository `saveAll` har sin egen transaksjon, mens etterfølgende responslesing skjer separat. Persistens er fullført før responsen bygges, og en responsfeil ruller ikke fritekstendringen tilbake.
asyncContinuations: []
unresolvedPreStates: []
```

## PUT /api/vedtaksperioder/standardbegrunnelser/{vedtaksperiodeId}

- **Operation ID:** `oppdaterVedtaksperiodeStandardbegrunnelser`
- **Handler:** `VedtaksperiodeMedBegrunnelserController.oppdaterVedtaksperiodeStandardbegrunnelser`
- **Type:** `SYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Erstatter periodens nasjonale og EØS-standardbegrunnelser ut fra innsendte navn, validerer relevante kombinasjoner og returnerer behandlingens oppdaterte vedtaksperioder.

### 2. Input og validering

Tar global periode-ID og `RestPutVedtaksperiodeMedStandardbegrunnelser(List<String>)`. Periode-ID avleder behandlingstilgang `UPDATE`; minst `SAKSBEHANDLER` kreves. Hvert navn må kunne konverteres av `IVedtakBegrunnelse.konverterTilEnumVerdi`. Eksisterende avslagsbegrunnelse kan ikke fjernes. Behandlingen må være redigerbar. Satsendringsbegrunnelse krever faktisk satsendring eller barn som fyller seks ved periodestart; `ENDRET_UTBETALING` må kunne bygge utbetalingsdetaljer.

### 3. Felles kallkjede

Periode→behandling → tilgang/rolle → streng→nasjonal/EØS enum → hent periode → avslagsbeskyttelse/redigerbarhet → aktivt persongrunnlag → Sanity nasjonale begrunnelser → valider/map nasjonale → map EØS → eventuell endret-utbetaling-validering → clear/addAll begge relasjoner → valider periode og repository saveAll → hent responsliste.

### 4. Reelle grener

Nasjonal begrunnelse uten `triggesAv` i Sanity droppes stille via `mapNotNull`; EØS-begrunnelser lagres uten tilsvarende Sanity-filter her. Satsendrings- og endret-utbetalingstyper har særvalidering. Tom liste fjerner alt bare dersom avslagsbeskyttelsen og periodevalideringen tillater det. Ugyldig enumstreng feiler før servicekall.

### 5. Lesing

Leser periode/behandling, eksisterende begrunnelser, aktivt persongrunnlag, Sanity-metadata og ved behov andeler med endrede utbetalinger; deretter hele perioderesponsgrunnlaget.

### 6. Lokal persistensvirkning

Erstatter nasjonale `Vedtaksbegrunnelse`- og `EØSBegrunnelse`-rader med cascade/orphan removal. Fritekster beholdes. Ingen behandling-, vedtak- eller stegreset.

### 7. Kall til andre tjenester

Sanity brukes til nasjonale begrunnelsesmetadata og ved responsens gyldige valg; tilgang kan bruke familie-integrasjoner. Ingen ekstern write.

### 8. Asynkrone ettervirkninger

Ingen. Valgene brukes senere ved brevgrunnlag og familie-brev-generering.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med oppdaterte perioder. Service-metoden mangler `@Transactional`; repository `saveAll` committer endringen før separat responslesing. Valideringsfeil før save gir ingen write, mens responsfeil etter save ruller ikke endringen tilbake.

### 10. Usikkerheter

Hvorfor manglende Sanity-metadata fører til stille bortfiltrering, ikke feil, forklares ikke; den faktiske grenen er dokumentert uten å anta hensikt.

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: Vedtaksperiode
  instances:
  - instanceRole: targetVedtaksperiode
    identity:
      input: path.vedtaksperiodeId
      binding: Vedtaksperiode.id
    stateTransitions: []
    dataMutations:
    - field: Vedtaksperiode persisted fields
      change: Erstatter nasjonale `Vedtaksbegrunnelse`- og `EØSBegrunnelse`-rader med cascade/orphan removal. Fritekster beholdes. Ingen behandling-, vedtak- eller stegreset.
      reasonNotState: 源码未证明这些字段构成独立有限业务状态维度
    observations: []
observations:
- objectType: Vedtak
  instanceRole: observedVedtak
  identity:
    input: path.vedtaksperiodeId
    binding: Vedtak.id 或查询关联键
  reason: 本 Endpoint 对该对象只读取、校验、构造响应或关联异步后续，未确认同步本地状态转移
  evidence: &id001
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/vedtak/vedtaksperiode/VedtaksperiodeMedBegrunnelserController.kt
    lines: 46-66
    fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/vedtak/begrunnelser/IVedtakBegrunnelse.kt
    lines: 29-49
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
sourceVerifiedPersistence:
  summary: Erstatter nasjonale `Vedtaksbegrunnelse`- og `EØSBegrunnelse`-rader med cascade/orphan removal. Fritekster beholdes. Ingen behandling-, vedtak- eller stegreset.
  evidence: *id001
transactionFacts:
  boundary: LOCAL_TRANSACTION
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: true
  partialSuccessPossible: false
  detail: Ingen. Valgene brukes senere ved brevgrunnlag og familie-brev-generering. HTTP 200 med oppdaterte perioder. Service-metoden mangler `@Transactional`; repository `saveAll` committer endringen før separat responslesing. Valideringsfeil før save gir ingen write, mens responsfeil etter save ruller ikke endringen tilbake.
asyncContinuations: []
unresolvedPreStates: []
```
