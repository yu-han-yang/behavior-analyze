# TestVerktøyController

## GET /internal/behandling/{behandlingId}/begrunnelsetest | /testverktoy/behandling/{behandlingId}/begrunnelsetest

- **Operation ID:** `hentBegrunnelsetestPåBehandling`
- **Handler:** `TestVerktøyController.hentBegrunnelsetestPåBehandling`
- **Type:** `READ_ONLY`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Genererer tekstlig testgrunnlag for gyldige vedtaksbegrunnelser på en behandling.

### 2. Input og validering

`behandlingId: Long`; endepunktet er `@Unprotected`. Bare dev/preprod tillates av miljøsjekken.

### 3. Felles kallkjede

Miljøsjekk → `TestVerktøyService.hentBegrunnelsetest` → behandling/forrige vedtatte → person-, vilkår-, andel-, endret-utbetaling-, kompetanse-, vedtak- og vedtaksperioderepositories → `lagGyldigeBegrunnelserTest`.

### 4. Reelle grener

Dev/preprod genererer tekst og normaliserer linjeskift. Andre miljøer kaster `FunksjonellFeil` med HTTP 400. Manglende aktivt persongrunnlag bruker `!!` og feiler.

### 5. Lesing

Leser nåværende og eventuell forrige behandling samt alle nevnte beregnings-/vedtaksgrunnlag.

### 6. Lokal persistensvirkning

Ingen.

### 7. Kall til andre tjenester

Ingen.

### 8. Asynkrone ettervirkninger

Ingen.

### 9. Retur, feil og transaksjonssynlighet

Returnerer ren tekst. Repository-/null-/generatorfeil propageres; lesingene har ingen eksplisitt felles transaksjon.

### 10. Usikkerheter

Ingen uavklart kildekodegren; aktiv miljøgren bestemmes av runtime-miljøet.

## GET /internal/hent-simulering-pa-behandling/{behandlingId} | /testverktoy/hent-simulering-pa-behandling/{behandlingId}

- **Operation ID:** `hentSimuleringPåBehandling`
- **Handler:** `TestVerktøyController.hentSimuleringPåBehandling`
- **Type:** `READ_ONLY`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Returnerer allerede lagrede økonomisimuleringsmottakere for behandlingen; den kjører ikke ny simulering.

### 2. Input og validering

`behandlingId: Long`. I motsetning til de øvrige testendepunktene er metoden ikke `@Unprotected`; den validerer behandlingstilgang med audit-event `ACCESS`.

### 3. Felles kallkjede

`TilgangService.validerTilgangTilBehandling` → behandling/persongrunnlag og audit/tilgangskontroll → `SimuleringService.hentSimuleringPåBehandling` → `ØkonomiSimuleringMottakerRepository.findByBehandlingId`.

### 4. Reelle grener

Tilgangsavslag stopper før lesing. Ingen lagrede mottakere gir tom liste.

### 5. Lesing

Leser tilgangsgrunnlag og lokalt persistert simulering.

### 6. Lokal persistensvirkning

Ingen domeneskriving; auditlogger mottar sporingsdata.

### 7. Kall til andre tjenester

Familie-integrasjoner tilgangskontroll kan kalles ved cache-miss. Ingen økonomisimulering kalles.

### 8. Asynkrone ettervirkninger

Ingen.

### 9. Retur, feil og transaksjonssynlighet

Returnerer direkte liste. Tilgangs- og repository-feil propageres; kun lesing.

### 10. Usikkerheter

Ingen.

## GET /internal/behandling/{behandlingId}/vedtaksperiodertest | /testverktoy/behandling/{behandlingId}/vedtaksperiodertest

- **Operation ID:** `hentVedtaksperioderTestPåBehandling`
- **Handler:** `TestVerktøyController.hentVedtaksperioderTestPåBehandling`
- **Type:** `READ_ONLY`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Genererer tekstlig testgrunnlag for vedtaksperioder fra nåværende og forrige behandling.

### 2. Input og validering

`behandlingId: Long`, `@Unprotected`; bare dev/preprod utfører lesingen.

### 3. Felles kallkjede

Miljøsjekk → `TestVerktøyService.hentVedtaksperioderTest` → samme repositories som begrunnelsestesten → `lagVedtaksperioderTest`.

### 4. Reelle grener

Dev/preprod returnerer tekst med plattformlinjeskift; andre miljøer kaster HTTP 400. Forrige behandling er valgfri; aktivt persongrunnlag/vedtak kreves.

### 5. Lesing

Leser behandling, person-/vilkårs-/ytelses-/kompetanse-/vedtaksdata lokalt.

### 6. Lokal persistensvirkning

Ingen.

### 7. Kall til andre tjenester

Ingen.

### 8. Asynkrone ettervirkninger

Ingen.

### 9. Retur, feil og transaksjonssynlighet

Ren tekst eller propagert funksjonell/repository/nullfeil. Ingen writes.

### 10. Usikkerheter

Ingen utover runtime-miljøgren.

## GET /internal/kjor-intern-konsistensavstemming/{maksAntallTasker} | /testverktoy/kjor-intern-konsistensavstemming/{maksAntallTasker}

- **Operation ID:** `kjørInternKonsistensavstemming`
- **Handler:** `TestVerktøyController.kjørInternKonsistensavstemming`
- **Type:** `ASYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Planlegger intern kontroll av samsvar mellom tilkjente andeler og lagrede utbetalingsoppdrag, begrenset av maksimalt antall undertasker.

### 2. Input og validering

`maksAntallTasker: Int` uten positivitetssjekk; `@Unprotected`; kun dev/preprod gjør arbeid.

### 3. Felles kallkjede

Miljøsjekk → `OpprettInternKonsistensavstemmingTaskerTask.opprettTask` → `TaskService.save` → senere `InternKonsistensavstemmingService.validerLikUtbetaling...`.

### 4. Reelle grener

Prod/annet relevant miljø returnerer no-op-melding. Dev/preprod lagrer task med input som payload og call-ID metadata.

### 5. Lesing

Ingen domenelesing i HTTP-fasen; tasken leser senere fagsak-/ytelses-/oppdragsgrunnlag.

### 6. Lokal persistensvirkning

Lagrer én task i tillatte miljøer; taskkjeden kan lagre flere kontrolltasker/resultatgrunnlag.

### 7. Kall til andre tjenester

Ingen i HTTP-fasen; intern kontroll er repository-basert.

### 8. Asynkrone ettervirkninger

Tasktypen `startInternKonsistensavstemmingTasker` har maks tre feil og oppretter videre konsistensavstemmingstasks.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 «Kjørt ok» etter tasklagring eller no-op-melding. Lagringsfeil propageres; senere feil påvirker ikke responsen.

### 10. Usikkerheter

Ingen uavklart kontrollflyt; faktisk miljø avgjør gren.

## GET /internal/autobrev | /testverktoy/autobrev

- **Operation ID:** `kjørSchedulerForAutobrev`
- **Handler:** `TestVerktøyController.kjørSchedulerForAutobrev`
- **Type:** `ASYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Oppretter manuelt den månedlige autobrev-tasken i dev/preprod.

### 2. Input og validering

Ingen input; `@Unprotected`; miljøbegrenset.

### 3. Felles kallkjede

Miljøsjekk → `AutobrevScheduler.opprettTask()` → `TaskRepositoryWrapper.save` av `AutobrevTask` med tom payload og trigger ca. 30 sekunder frem.

### 4. Reelle grener

Dev/preprod lagrer task; prod returnerer no-op. Denne direkte metoden gjør ingen leader-sjekk.

### 5. Lesing

Kun miljøkonfigurasjon.

### 6. Lokal persistensvirkning

Kan lagre én task.

### 7. Kall til andre tjenester

Ingen synkront; autobrev-taskens senere arbeid følger sin egen kjede.

### 8. Asynkrone ettervirkninger

`AutobrevTask` kjøres etter trigger-tid og planlegger/utfører relevante automatiske brevoperasjoner.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med «Laget task.» eller no-op. Tasklagringsfeil propageres.

### 10. Usikkerheter

Ingen utover runtime-miljø.

## POST /internal/foedselshendelse | /testverktoy/foedselshendelse

- **Operation ID:** `mottaFødselshendelse`
- **Handler:** `TestVerktøyController.mottaFødselshendelse`
- **Type:** `ASYNC_WRITE_CROSS_SERVICE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Legger en test-fødselshendelse på samme asynkrone behandlingsløp som ordinære fødselshendelser.

### 2. Input og validering

Body `NyBehandlingHendelse` uten `@Valid`; `@Unprotected`; bare dev/preprod lagrer task.

### 3. Felles kallkjede

Miljøsjekk → `BehandleFødselshendelseTask.opprettTask` → `TaskRepositoryWrapper.save`; tasken velger BA eller Infotrygd og kjører autovedtak/feed.

### 4. Reelle grener

Prod no-op. Task trigger settes syv dager etter nå/kl. 06-justering. BA-grenen kan først opprette satsendring og rekjøre senere; Infotrygd-grenen oppretter feed-task. `FunksjonellFeil` oppretter manuell vurderingsoppgave-task.

### 5. Lesing

HTTP-fasen leser miljø. Tasken leser ident/PDL, Infotrygd, fagsak og behandlingsgrunnlag.

### 6. Lokal persistensvirkning

Lagrer fødselshendelse-task; senere kan den opprette fagsak/behandling/grunnlag/vedtak og flere tasks.

### 7. Kall til andre tjenester

Senere task kan kalle PDL, Infotrygd og arbeidsfordeling; øvrige eksterne effekter går via tasks.

### 8. Asynkrone ettervirkninger

`behandleFødselshendelseTask`, maks tre feil, kan opprette satsendring-, Infotrygd-feed- eller manuell oppgavetask.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 etter lagring eller no-op. Responsen bekrefter ikke behandling; taskfeil skjer senere.

### 10. Usikkerheter

Ingen uavklart lokal gren; faktisk nedstrøms utfall avhenger av data ved taskkjøring.

## POST /internal/vedtak-om-overgangsstønad | /testverktoy/vedtak-om-overgangsstønad

- **Operation ID:** `mottaHendelseOmVedtakOmOvergangsstønad`
- **Handler:** `TestVerktøyController.mottaHendelseOmVedtakOmOvergangsstønad`
- **Type:** `WRITE_CROSS_SERVICE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Kjører småbarnstillegg-autovedtak synkront for personen i dev/preprod.

### 2. Input og validering

Body `PersonIdent` uten `@Valid`; `@Unprotected`; miljøbegrenset.

### 3. Felles kallkjede

Miljøsjekk → `PersonidentService.hentAktør` → `AutovedtakStegService.kjørBehandlingSmåbarnstillegg(mottaker=aktør, aktør=aktør)`.

### 4. Reelle grener

Prod no-op. Tillatt miljø løser aktør lokalt/PDL og følger småbarnstilleggstjenestens regler for opprettelse, endring eller ingen behandling.

### 5. Lesing

Leser ident/aktør, PDL ved behov, fagsak/behandling og småbarnstillegggrunnlag.

### 6. Lokal persistensvirkning

Kan opprette eller endre behandling, grunnlag, vedtak, logger og tasks via autovedtaksflyten.

### 7. Kall til andre tjenester

Kan kalle PDL, Infotrygd og arbeidsfordeling gjennom felles behandlingskjede.

### 8. Asynkrone ettervirkninger

Autovedtaksflyten kan persistere videre iverksett-/oppgavetasks.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med servicemelding eller no-op. Ufangede service-/integrasjonsfeil propageres; underliggende transaksjoner styrer lokal commit.

### 10. Usikkerheter

Ingen uavklart kontrollflyt; datadrevne autovedtaksgrener er implementert i tjenesten.

## GET /internal/redirect/behandling/{behandlingId} | /testverktoy/redirect/behandling/{behandlingId}

- **Operation ID:** `redirectTilBarnetrygd`
- **Handler:** `TestVerktøyController.redirectTilBarnetrygd`
- **Type:** `READ_ONLY`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Slår opp behandlingens fagsak og omdirigerer til riktig barnetrygd-frontend for miljøet.

### 2. Input og validering

`behandlingId: Long`; `@Unprotected`.

### 3. Felles kallkjede

Miljøvalg → `BehandlingRepository.finnBehandling` → bygg URI med fagsak- og behandlings-ID → 302.

### 4. Reelle grener

Dev bruker localhost:8000, preprod dev-domenet, prod prod-domenet; ukjent miljø kaster error.

### 5. Lesing

Leser behandling og tilknyttet fagsak lokalt.

### 6. Lokal persistensvirkning

Ingen.

### 7. Kall til andre tjenester

Ingen server-side; klienten instrueres til frontend-URL-en.

### 8. Asynkrone ettervirkninger

Ingen.

### 9. Retur, feil og transaksjonssynlighet

HTTP 302 med `Location`; manglende behandling eller ukjent miljø propagerer feil.

### 10. Usikkerheter

Ingen; runtime-miljø velger eksplisitt URL-gren.

## GET /internal/ta-behandlinger-etter-ventefrist-av-vent | /testverktoy/ta-behandlinger-etter-ventefrist-av-vent

- **Operation ID:** `taBehandlingerEtterVentefristAvVent`
- **Handler:** `TestVerktøyController.taBehandlingerEtterVentefristAvVent`
- **Type:** `ASYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Planlegger gjenopptak av aktive behandlinger hvis ventefrist er passert.

### 2. Input og validering

Ingen input; `@Unprotected`; bare dev/preprod lagrer task.

### 3. Felles kallkjede

Miljøsjekk → lagre `TaBehandlingerEtterVentefristAvVentTask`; task → `SettPåVentService.finnAktiveSettPåVent` → per utløpt rad `gjenopptaBehandling`.

### 4. Reelle grener

Prod no-op. Task gjenopptar bare når `frist.isBefore(LocalDate.now())`; frist lik i dag gjenopptas ikke.

### 5. Lesing

Tasken leser aktive ventetilstander og behandlinger.

### 6. Lokal persistensvirkning

Lagrer task; senere oppdateres behandling/ventetilstand for utløpte saker.

### 7. Kall til andre tjenester

Ingen direkte fra controller; gjenopptaksflyten er lokal.

### 8. Asynkrone ettervirkninger

Task har maks tre feil og 60 sekunders feil-trigger.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 etter tasklagring/no-op. Senere resultat er ikke del av responsen.

### 10. Usikkerheter

Ingen utover data/tid ved taskkjøring.

## GET /internal/test-satsendring/{fagsakId} | /testverktoy/test-satsendring/{fagsakId}

- **Operation ID:** `utførSatsendringPåFagsak`
- **Handler:** `TestVerktøyController.utførSatsendringPåFagsak`
- **Type:** `ASYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Planlegger satsendring for én fagsak med aktivt satsendringstidspunkt i dev/preprod.

### 2. Input og validering

`fagsakId: Long`; `@Unprotected`; miljøbegrenset. Ingen eksplisitt fagsakstilgang eller eksistenskontroll i HTTP-fasen.

### 3. Felles kallkjede

Miljøsjekk → `StartSatsendring.hentAktivSatsendringstidspunkt` → `OpprettTaskService.opprettSatsendringTask` → lagre `Satskjøring`/taskkjede.

### 4. Reelle grener

Dev/preprod oppretter satsendringsarbeid; prod returnerer no-op. Manglende aktiv satskonfigurasjon eller lagringsfeil propageres.

### 5. Lesing

Leser aktivt satsendringstidspunkt; senere task leser fagsak-/behandlingsgrunnlag.

### 6. Lokal persistensvirkning

Oppretter satskjøring/taskdata; senere kan behandling, vedtak og nye tasks persisteres.

### 7. Kall til andre tjenester

Ingen synkront; senere behandlingskjede kan bruke PDL, Infotrygd, arbeidsfordeling og økonomi via tasks.

### 8. Asynkrone ettervirkninger

Satsendringstasken starter den ordinære satsendringskjeden.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med trigget-/no-op-melding. Responsen bekrefter bare planlegging; taskresultat kommer senere.

### 10. Usikkerheter

Ingen uavklart kontrollflyt; runtime-miljø og aktiv sats avgjør konkret gren.
