# VilkårsvurderingTestController

## POST /api/test/vilkaarsvurdering/{behandlingId}

- **Operation ID:** `op.http.vilkarsvurdering-test-controller.oppdater-vilkarsvurdering-ibehandling`
- **Handler:** `VilkårsvurderingTestController.oppdaterVilkårsvurderingIBehandling`
- **Type:** `SYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Et ikke-produksjons testendpoint som bygger en komplett ny vilkårsvurdering fra kompakte tidslinjestrenger, deaktiverer gammel vurdering, beregner tilkjent ytelse og tilpasser kompetanser til det nye regelverket.

### 2. Input og validering

Tar `behandlingId` og `Map<LocalDate, Map<Vilkår,String>>`; ytterdato må matche fødselsdato i aktivt persongrunnlag, og hver String tolkes av `VilkårsvurderingBuilder`. Kun aktiv ved `!prod`. Azure-token kreves, men ingen rolle-/behandlingstilgang eller vanlig vilkårs-REST-validering. Behandling og aktivt persongrunnlag må finnes.

### 3. Felles kallkjede

Hent aktivt persongrunnlag/behandling → per person/dato bygg vilkårstidslinjer → legg på tre EØS-utdypninger ved bestemte vilkår/personroller → `VilkårsvurderingService.lagreNyOgDeaktiverGammel` → deaktiver aktiv og lagre ny → `BeregningService.oppdaterBehandlingMedBeregning` → erstatt tilkjent ytelse og varsle abonnenter → `TilpassKompetanserTilRegelverkService` → differanselagrede kompetanser/abonnenter → bygg respons.

### 4. Reelle grener

Vilkåret `BOSATT_I_RIKET` under EØS får ulik utdypning for søker og barn; barnets `BOR_MED_SØKER` under EØS får egen utdypning. Andre resultater endres ikke. Eksisterende aktiv vurdering deaktiveres hvis den finnes; flere/ingen personer, ukjent dato eller ugyldig DSL kan feile. Kompetansetilpasningen avhenger av regelverk, «skal ikke utbetales»-tidslinjer og feature toggle.

### 5. Lesing

Leser behandling, aktivt persongrunnlag, gammel vilkårsvurdering, eksisterende endrede utbetalinger/tilkjent ytelse, kompetanser og tidslinjegrunnlag. Småbarnstillegg kan lese overgangsstønad; responsen leser utvidet behandling.

### 6. Lokal persistensvirkning

Deaktiverer gammel og lagrer ny vilkårsvurdering med person-/vilkårresultater, erstatter tilkjent ytelse/andeler, og differanselagrer kompetanser. Synkrone abonnenter kan endre avhengige EØS-skjemaer og reset-relaterte behandlingsdata.

### 7. Kall til andre tjenester

Beregning kan kalle EF for overgangsstønadsperioder. Feature-toggle leses ved kompetansetilpasning; responsbygging kan bruke øvrige integrasjoner.

### 8. Asynkrone ettervirkninger

Ingen eksplisitt task/producer i controlleren. Lokale endringsabonnenter kjøres synkront.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med utvidet behandling. Controlleren har ingen ytre transaksjon; deaktivering/lagring av vurdering bruker separate repositoryoperasjoner, mens beregning og kompetansetilpasning har egne transaksjoner. Ny vurdering eller beregning kan derfor være committed hvis et senere trinn/respons feiler.

### 10. Usikkerheter

Den kompakte vilkårs-DSLens alle symboler er testverktøyspesifikke; kontrollflyt, persistenspunkter og deltransaksjoner er avklart.

## POST /api/test/vilkaarsvurdering

- **Operation ID:** `op.http.vilkarsvurdering-test-controller.opprett-behandling-med-vilkarsvurdering`
- **Handler:** `VilkårsvurderingTestController.opprettBehandlingMedVilkårsvurdering`
- **Type:** `SYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Et ikke-produksjons testendpoint som lager syntetiske personer, fagsak og førstegangsbehandling med persongrunnlag/vilkårsvurdering, beregner ytelse og tilpasser kompetanse, og returnerer hele behandlingen.

### 2. Input og validering

Tar `Map<LocalDate, Map<Vilkår,String>>`. Første entry i mapens iterasjonsrekkefølge blir søker; resten barn. Datoene blir fødselsdatoer, og Strings tolkes av testbuilder. Minst én entry kreves. Kun aktiv ved `!prod`; Azure-token kreves, uten rolle-/sakstilgang eller vanlig DTO-validering.

### 3. Felles kallkjede

Lag tilfeldige testpersoner → `AktørIdRepository.saveAndFlush` per person → finn/opprett normal fagsak → `BehandlingService.opprettBehandling` med EØS/ordinær/førstegang/søknad i dag → lagre test-persongrunnlag → bygg og lagre initial vilkårsvurdering → beregn/lagre tilkjent ytelse → tilpass kompetanser til regelverk → bygg utvidet behandling.

### 4. Reelle grener

Eksisterende normal fagsak gjenbrukes; ny fagsak lager statistikk-event og skyggesakrad. BehandlingService kan opprette ny behandling, reinitialisere en tidlig aktiv behandling eller avvise sen aktiv behandling. Oppgave-task opprettes når behandlingen krever det. EØS-utdypninger legges på de samme tre vilkår/person-grenene som i oppdateringsendpointet.

### 5. Lesing

Leser/gjenfinner aktører og fagsak, aktiv/siste behandling, behandlingstema/Infotrygd, og etter opprettelse vilkår, beregnings- og kompetansegrunnlag. Responsen leser komplett behandlingsgrunnlag.

### 6. Lokal persistensvirkning

Lagrer syntetiske aktører/personidenter, eventuelt fagsak og skyggesakrad, behandling/steg, søknadsinfo, vedtak, behandlingslogg og eventuelt oppgavetask; deretter persongrunnlag, initial vilkårsvurdering, tilkjent ytelse/andeler og tilpassede kompetanser. Statistikkmellomlagring kan oppstå via events.

### 7. Kall til andre tjenester

Behandlingsopprettelse kan sjekke Infotrygd og fastsette arbeidsfordeling. Beregning kan hente overgangsstønad fra EF. En ny skyggesak sendes ikke direkte her; scheduler bruker senere familie-integrasjoner.

### 8. Asynkrone ettervirkninger

Ny fagsak lager skyggesakrad som scheduler senere sender. Saks-/behandlingsstatistikk-events publiseres, og behandling kan opprette `OpprettOppgaveTask` for senere ekstern oppgaveopprettelse.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med utvidet behandling. Det finnes ingen samlet controllertransaksjon: personlagring, fagsak, behandling, persongrunnlag, vurdering, beregning og kompetansetilpasning har flere separate commitgrenser. En sen feil kan etterlate en delvis opprettet testdatastruktur; eksterne feil propageres.

### 10. Usikkerheter

Map-iterasjonsrekkefølgen kommer fra Jackson/Kotlin-runtime og requestformatet erklærer ikke eksplisitt søker; faktisk kode velger første entry. Test-DSLens detaljer er ikke gjengitt, men effektene er kildebekreftet.
