# Function and Entrypoint Inventory

This current inventory is generated from the OpenAPI contract and source annotations, then linked to the existing source-traced function/workflow analyses. It inventories independently invocable boundaries; ordinary private methods are excluded.

## Scope summary

- HTTP operations: 183
- Durable task handlers: 35
- Scheduled jobs: 17
- Kafka consumers: 1
- Kafka producer capabilities: 6
- Source-traced business workflows: 90
- Existing detailed semantic function inventory reused: `full-behavior.md` (164 functions plus auxiliary endpoints)

## Entrypoints

| Operation ID | Kind | Boundary | Handler/source evidence |
|---|---|---|---|
| `op.http.endrevilkår` | HTTP | `PUT /api/vilkaarsvurdering/{behandlingId}/{vilkaarId}` | `endreVilkår(...)`; ev.op.endrevilkår, ev.contract.openapi |
| `op.http.slettvilkårsperiode` | HTTP | `DELETE /api/vilkaarsvurdering/{behandlingId}/{vilkaarId}` | `slettVilkårsperiode(...)`; ev.op.slettvilkårsperiode, ev.contract.openapi |
| `op.http.endreannenvurdering` | HTTP | `PUT /api/vilkaarsvurdering/{behandlingId}/annenvurdering/{annenVurderingId}` | `endreAnnenVurdering(...)`; ev.op.endreannenvurdering, ev.contract.openapi |
| `op.http.oppdatervedtaksperiodestandardbegrunnelser` | HTTP | `PUT /api/vedtaksperioder/standardbegrunnelser/{vedtaksperiodeId}` | `oppdaterVedtaksperiodeStandardbegrunnelser(...)`; ev.op.oppdatervedtaksperiodestandardbegrunnelser, ev.contract.openapi |
| `op.http.oppdatervedtaksperiodemedfritekster` | HTTP | `PUT /api/vedtaksperioder/fritekster/{vedtaksperiodeId}` | `oppdaterVedtaksperiodeMedFritekster(...)`; ev.op.oppdatervedtaksperiodemedfritekster, ev.contract.openapi |
| `op.http.generervedtaksperiodertilogmedførsteendringstidspunkt` | HTTP | `PUT /api/vedtaksperioder/endringstidspunkt` | `genererVedtaksperioderTilOgMedFørsteEndringstidspunkt(...)`; ev.op.generervedtaksperiodertilogmedførsteendringstidspunkt, ev.contract.openapi |
| `op.http.rekjørtask` | HTTP | `PUT /api/task/rekjor` | `rekjørTask(...)`; ev.contract.openapi |
| `op.http.rekjørtasks` | HTTP | `PUT /api/task/rekjorAlle` | `rekjørTasks(...)`; ev.contract.openapi |
| `op.http.kommentertask` | HTTP | `PUT /api/task/kommenter` | `kommenterTask(...)`; ev.contract.openapi |
| `op.http.avvikshåndtertask` | HTTP | `PUT /api/task/avvikshaandter` | `avvikshåndterTask(...)`; ev.contract.openapi |
| `op.http.oppdatersettbehandlingpåvent` | HTTP | `PUT /api/sett-på-vent/{behandlingId}` | `oppdaterSettBehandlingPåVent(...)`; ev.op.oppdatersettbehandlingpåvent, ev.contract.openapi |
| `op.http.settbehandlingpåvent` | HTTP | `POST /api/sett-på-vent/{behandlingId}` | `settBehandlingPåVent(...)`; ev.op.settbehandlingpåvent, ev.contract.openapi |
| `op.http.gjenopptabehandling` | HTTP | `PUT /api/sett-på-vent/{behandlingId}/fortsettbehandling` | `gjenopptaBehandling(...)`; ev.op.gjenopptabehandling, ev.contract.openapi |
| `op.http.utførsatsendringsynkrontpåfagsak` | HTTP | `PUT /api/satsendring/{fagsakId}/kjor-satsendring-synkront` | `utførSatsendringSynkrontPåFagsak(...)`; ev.op.utførsatsendringsynkrontpåfagsak, ev.contract.openapi |
| `op.http.oppdaterrefusjoneøsperiode` | HTTP | `PUT /api/refusjon-eøs/behandlinger/{behandlingId}/perioder/{id}` | `oppdaterRefusjonEøsPeriode(...)`; ev.op.oppdaterrefusjoneøsperiode, ev.contract.openapi |
| `op.http.fjernrefusjoneøsperiode` | HTTP | `DELETE /api/refusjon-eøs/behandlinger/{behandlingId}/perioder/{id}` | `fjernRefusjonEøsPeriode(...)`; ev.op.fjernrefusjoneøsperiode, ev.contract.openapi |
| `op.http.settfompåtommevilkårtilfødselsdato` | HTTP | `PUT /api/preprod/{behandlingId}/fyll-ut-vilkarsvurdering` | `settFomPåTommeVilkårTilFødselsdato(...)`; ev.op.settfompåtommevilkårtilfødselsdato, ev.contract.openapi |
| `op.http.oppdaterkompetanse` | HTTP | `PUT /api/kompetanse/{behandlingId}` | `oppdaterKompetanse(...)`; ev.op.oppdaterkompetanse, ev.contract.openapi |
| `op.http.oppdaterfeilutbetaltvalutaperiode` | HTTP | `PUT /api/feilutbetalt-valuta/behandling/{behandlingId}/periode/{id}` | `oppdaterFeilutbetaltValutaPeriode(...)`; ev.op.oppdaterfeilutbetaltvalutaperiode, ev.contract.openapi |
| `op.http.fjernfeilutbetaltvalutaperiode` | HTTP | `DELETE /api/feilutbetalt-valuta/behandling/{behandlingId}/periode/{id}` | `fjernFeilutbetaltValutaPeriode(...)`; ev.op.fjernfeilutbetaltvalutaperiode, ev.contract.openapi |
| `op.http.oppdaterendretutbetalingandelogoppdatertilkjentytelse` | HTTP | `PUT /api/endretutbetalingandel/{behandlingId}/{endretUtbetalingAndelId}` | `oppdaterEndretUtbetalingAndelOgOppdaterTilkjentYtelse(...)`; ev.op.oppdaterendretutbetalingandelogoppdatertilkjentytelse, ev.contract.openapi |
| `op.http.fjernendretutbetalingandelogoppdatertilkjentytelse` | HTTP | `DELETE /api/endretutbetalingandel/{behandlingId}/{endretUtbetalingAndelId}` | `fjernEndretUtbetalingAndelOgOppdaterTilkjentYtelse(...)`; ev.op.fjernendretutbetalingandelogoppdatertilkjentytelse, ev.contract.openapi |
| `op.http.oppdatervalutakurs` | HTTP | `PUT /api/differanseberegning/valutakurs/{behandlingId}` | `oppdaterValutakurs(...)`; ev.op.oppdatervalutakurs, ev.contract.openapi |
| `op.http.oppdaterutenlandskperiodebeløp` | HTTP | `PUT /api/differanseberegning/utenlandskperidebeløp/{behandlingId}` | `oppdaterUtenlandskPeriodebeløp(...)`; ev.op.oppdaterutenlandskperiodebeløp, ev.contract.openapi |
| `op.http.opprettelleroppdaterbehandlingfrahendelse` | HTTP | `PUT /api/behandlinger` | `opprettEllerOppdaterBehandlingFraHendelse(...)`; ev.op.opprettelleroppdaterbehandlingfrahendelse, ev.contract.openapi |
| `op.http.opprettbehandling` | HTTP | `POST /api/behandlinger` | `opprettBehandling(...)`; ev.op.opprettbehandling, ev.contract.openapi |
| `op.http.henleggbehandlingogsendbrev` | HTTP | `PUT /api/behandlinger/{behandlingId}/steg/henlegg` | `henleggBehandlingOgSendBrev(...)`; ev.op.henleggbehandlingogsendbrev, ev.contract.openapi |
| `op.http.endrebehandlingstema` | HTTP | `PUT /api/behandlinger/{behandlingId}/behandlingstema` | `endreBehandlingstema(...)`; ev.op.endrebehandlingstema, ev.contract.openapi |
| `op.http.endrebehandlendeenhet` | HTTP | `PUT /api/arbeidsfordeling/{behandlingId}` | `endreBehandlendeEnhet(...)`; ev.op.endrebehandlendeenhet, ev.contract.openapi |
| `op.http.mottahendelseomvedtakomovergangsstønad` | HTTP | `POST /testverktoy/vedtak-om-overgangsstønad` | `mottaHendelseOmVedtakOmOvergangsstønad(...)`; ev.op.mottahendelseomvedtakomovergangsstønad, ev.contract.openapi |
| `op.http.mottahendelseomvedtakomovergangsstønad-1` | HTTP | `POST /internal/vedtak-om-overgangsstønad` | `mottaHendelseOmVedtakOmOvergangsstønad(...)`; ev.op.mottahendelseomvedtakomovergangsstønad-1, ev.contract.openapi |
| `op.http.mottafødselshendelse` | HTTP | `POST /testverktoy/foedselshendelse` | `mottaFødselshendelse(...)`; ev.op.mottafødselshendelse, ev.contract.openapi |
| `op.http.mottafødselshendelse-1` | HTTP | `POST /internal/foedselshendelse` | `mottaFødselshendelse(...)`; ev.op.mottafødselshendelse-1, ev.contract.openapi |
| `op.http.nyttvilkår` | HTTP | `POST /api/vilkaarsvurdering/{behandlingId}` | `nyttVilkår(...)`; ev.op.nyttvilkår, ev.contract.openapi |
| `op.http.henttilgangogdiskresjonskode` | HTTP | `POST /api/tilgang` | `hentTilgangOgDiskresjonskode(...)`; ev.op.henttilgangogdiskresjonskode, ev.contract.openapi |
| `op.http.hentforhåndsvisningvarselbrev` | HTTP | `POST /api/tilbakekreving/{behandlingId}/forhandsvis-varselbrev` | `hentForhåndsvisningVarselbrev(...)`; ev.op.hentforhåndsvisningvarselbrev, ev.contract.openapi |
| `op.http.hentvedtakdvhv2` | HTTP | `POST /api/stonadsstatistikk/vedtakV2` | `hentVedtakDvhV2(...)`; ev.op.hentvedtakdvhv2, ev.contract.openapi |
| `op.http.sendtilstønadsstatistikk` | HTTP | `POST /api/stonadsstatistikk/send-til-dvh` | `sendTilStønadsstatistikk(...)`; ev.op.sendtilstønadsstatistikk, ev.contract.openapi |
| `op.http.sendtilstønadsstatistikkmanuell` | HTTP | `POST /api/stonadsstatistikk/send-til-dvh-manuell` | `sendTilStønadsstatistikkManuell(...)`; ev.op.sendtilstønadsstatistikkmanuell, ev.contract.openapi |
| `op.http.ettersendmanuellmigrereringer` | HTTP | `POST /api/stonadsstatistikk/ettersend-manuell-migrering/{dryRun}` | `ettersendManuellMigrereringer(...)`; ev.op.ettersendmanuellmigrereringer, ev.contract.openapi |
| `op.http.leggtilsmåbarnstilleggpåbehandling` | HTTP | `POST /api/småbarnstilleggkorrigering/behandling/{behandlingId}` | `leggTilSmåBarnstilleggPåBehandling(...)`; ev.op.leggtilsmåbarnstilleggpåbehandling, ev.contract.openapi |
| `op.http.fjernsmåbarnstilleggframåned` | HTTP | `DELETE /api/småbarnstilleggkorrigering/behandling/{behandlingId}` | `fjernSmåbarnstilleggFraMåned(...)`; ev.op.fjernsmåbarnstilleggframåned, ev.contract.openapi |
| `op.http.hentperiodermedutvidetbarnetrygd` | HTTP | `POST /api/skatt/perioder` | `hentPerioderMedUtvidetBarnetrygd(...)`; ev.op.hentperiodermedutvidetbarnetrygd, ev.contract.openapi |
| `op.http.hentperiodermedutvidetbarnetrygdformidlertidigtest` | HTTP | `POST /api/skatt/perioder/test` | `hentPerioderMedUtvidetBarnetrygdForMidlertidigTest(...)`; ev.op.hentperiodermedutvidetbarnetrygdformidlertidigtest, ev.contract.openapi |
| `op.http.finnsakerutensistesats` | HTTP | `POST /api/satsendring/saker-uten-sats` | `finnSakerUtenSisteSats(...)`; ev.op.finnsakerutensistesats, ev.contract.openapi |
| `op.http.utførsatsendringitaskpåfagsaker` | HTTP | `POST /api/satsendring/kjorsatsendring` | `utførSatsendringITaskPåFagsaker(...)`; ev.op.utførsatsendringitaskpåfagsaker, ev.contract.openapi |
| `op.http.utførsatsendringpålisteidenter` | HTTP | `POST /api/satsendring/kjorsatsendringForListeMedIdenter` | `utførSatsendringPåListeIdenter(...)`; ev.op.utførsatsendringpålisteidenter, ev.contract.openapi |
| `op.http.henleggbehandlingermedlangliggetid` | HTTP | `POST /api/satsendring/henleggBehandlingerMedLangFristSenereEnn/{valideringsdato}` | `henleggBehandlingerMedLangLiggetid(...)`; ev.op.henleggbehandlingermedlangliggetid, ev.contract.openapi |
| `op.http.søksamhandlerinfofranavn` | HTTP | `POST /api/samhandler/navn` | `søkSamhandlerinfoFraNavn(...)`; ev.op.søksamhandlerinfofranavn, ev.contract.openapi |
| `op.http.registrersendtfrastatistikk` | HTTP | `POST /api/saksstatistikk/registrer-sendt-fra-statistikk` | `registrerSendtFraStatistikk(...)`; ev.op.registrersendtfrastatistikk, ev.contract.openapi |
| `op.http.hentrefusjoneøsperioder` | HTTP | `GET /api/refusjon-eøs/behandlinger/{behandlingId}` | `hentRefusjonEøsPerioder(...)`; ev.op.hentrefusjoneøsperioder, ev.contract.openapi |
| `op.http.leggtilrefusjoneøsperiode` | HTTP | `POST /api/refusjon-eøs/behandlinger/{behandlingId}` | `leggTilRefusjonEøsPeriode(...)`; ev.op.leggtilrefusjoneøsperiode, ev.contract.openapi |
| `op.http.registrermanuelldødsfallpåperson` | HTTP | `POST /api/person/registrer-manuell-dodsfall/{behandlingId}` | `registrerManuellDødsfallPåPerson(...)`; ev.op.registrermanuelldødsfallpåperson, ev.contract.openapi |
| `op.http.håndtervedtakomovergangsstønad` | HTTP | `POST /api/overgangsstonad` | `håndterVedtakOmOvergangsstønad(...)`; ev.op.håndtervedtakomovergangsstønad, ev.contract.openapi |
| `op.http.tilbakestillfordelingpåoppgave` | HTTP | `POST /api/oppgave/{oppgaveId}/tilbakestill` | `tilbakestillFordelingPåOppgave(...)`; ev.op.tilbakestillfordelingpåoppgave, ev.contract.openapi |
| `op.http.fordeloppgave` | HTTP | `POST /api/oppgave/{oppgaveId}/fordel` | `fordelOppgave(...)`; ev.op.fordeloppgave, ev.contract.openapi |
| `op.http.ferdigstilloppgaveogknyttjournalposttilbehandling` | HTTP | `POST /api/oppgave/{oppgaveId}/ferdigstillOgKnyttjournalpost` | `ferdigstillOppgaveOgKnyttJournalpostTilBehandling(...)`; ev.op.ferdigstilloppgaveogknyttjournalposttilbehandling, ev.contract.openapi |
| `op.http.hentoppgaver` | HTTP | `POST /api/oppgave/hent-oppgaver` | `hentOppgaver(...)`; ev.op.hentoppgaver, ev.contract.openapi |
| `op.http.hentfristerforåpneutvidetbarnetrygdbehandlinger` | HTTP | `POST /api/oppgave/hent-frister-for-apne-utvidet-barnetrygd-behandlinger` | `hentFristerForÅpneUtvidetBarnetrygdBehandlinger(...)`; ev.op.hentfristerforåpneutvidetbarnetrygdbehandlinger, ev.contract.openapi |
| `op.http.fjernbehandlesavapplikasjonfor` | HTTP | `POST /api/oppgave/fjern-behandles-av-applikasjon` | `fjernBehandlesAvApplikasjonFor(...)`; ev.op.fjernbehandlesavapplikasjonfor, ev.contract.openapi |
| `op.http.opprettkorrigertvedtakpåbehandling` | HTTP | `POST /api/korrigertvedtak/behandling/{behandlingId}` | `opprettKorrigertVedtakPåBehandling(...)`; ev.op.opprettkorrigertvedtakpåbehandling, ev.contract.openapi |
| `op.http.settkorrigertvedtaktilinaktivpåbehandling` | HTTP | `PATCH /api/korrigertvedtak/behandling/{behandlingId}` | `settKorrigertVedtakTilInaktivPåBehandling(...)`; ev.op.settkorrigertvedtaktilinaktivpåbehandling, ev.contract.openapi |
| `op.http.hentallekorrigerteetterbetalingpåbehandling` | HTTP | `GET /api/korrigertetterbetaling/behandling/{behandlingId}` | `hentAlleKorrigerteEtterbetalingPåBehandling(...)`; ev.op.hentallekorrigerteetterbetalingpåbehandling, ev.contract.openapi |
| `op.http.opprettkorrigertetterbetalingpåbehandling` | HTTP | `POST /api/korrigertetterbetaling/behandling/{behandlingId}` | `opprettKorrigertEtterbetalingPåBehandling(...)`; ev.op.opprettkorrigertetterbetalingpåbehandling, ev.contract.openapi |
| `op.http.settkorrigertetterbetalingtilinaktivpåbehandling` | HTTP | `PATCH /api/korrigertetterbetaling/behandling/{behandlingId}` | `settKorrigertEtterbetalingTilInaktivPåBehandling(...)`; ev.op.settkorrigertetterbetalingtilinaktivpåbehandling, ev.contract.openapi |
| `op.http.kjørkonsistensavstemming` | HTTP | `POST /api/konsistensavstemming/run` | `kjørKonsistensavstemming(...)`; ev.op.kjørkonsistensavstemming, ev.contract.openapi |
| `op.http.kjørkonsistensavstemmingutensendingtiløkonomi` | HTTP | `POST /api/konsistensavstemming/dryrun` | `kjørKonsistensavstemmingUtenSendingTilØkonomi(...)`; ev.op.kjørkonsistensavstemmingutensendingtiløkonomi, ev.contract.openapi |
| `op.http.opprettrevurderingklage` | HTTP | `POST /api/klage/fagsaker/{fagsakId}/opprett-revurdering-klage/` | `opprettRevurderingKlage(...)`; ev.op.opprettrevurderingklage, ev.contract.openapi |
| `op.http.journalførv2` | HTTP | `POST /api/journalpost/{journalpostId}/journalfør/{oppgaveId}` | `journalførV2(...)`; ev.op.journalførv2, ev.contract.openapi |
| `op.http.hentjournalposterforbruker` | HTTP | `POST /api/journalpost/for-bruker` | `hentJournalposterForBruker(...)`; ev.op.hentjournalposterforbruker, ev.contract.openapi |
| `op.http.hentinfotrygdstønaderforsøker` | HTTP | `POST /api/infotrygd/hent-infotrygdstonader-for-soker` | `hentInfotrygdstønaderForSøker(...)`; ev.op.hentinfotrygdstønaderforsøker, ev.contract.openapi |
| `op.http.hentinfotrygdsakerforsøker` | HTTP | `POST /api/infotrygd/hent-infotrygdsaker-for-soker` | `hentInfotrygdsakerForSøker(...)`; ev.op.hentinfotrygdsakerforsøker, ev.contract.openapi |
| `op.http.harløpendesak` | HTTP | `POST /api/infotrygd/har-lopende-sak` | `harLøpendeSak(...)`; ev.op.harløpendesak, ev.contract.openapi |
| `op.http.håndterpdlhendelse` | HTTP | `POST /api/ident` | `håndterPdlHendelse(...)`; ev.op.håndterpdlhendelse, ev.contract.openapi |
| `op.http.triggmanuellstartavsmåbarnstillegg` | HTTP | `POST /api/forvalter/start-manuell-restart-av-smaabarnstillegg-jobb/skalOppretteOppgaver/{skalOppretteOppgaver}` | `triggManuellStartAvSmåbarnstillegg(...)`; ev.op.triggmanuellstartavsmåbarnstillegg, ev.contract.openapi |
| `op.http.sjekkomtilkjentytelseforbehandlingharukorrektopphørsdato` | HTTP | `POST /api/forvalter/sjekkOmTilkjentYtelseForBehandlingHarUkorrektOpphørsdato` | `sjekkOmTilkjentYtelseForBehandlingHarUkorrektOpphørsdato(...)`; ev.op.sjekkomtilkjentytelseforbehandlingharukorrektopphørsdato, ev.contract.openapi |
| `op.http.sendkorrigertutbetalingsoppdragforbehandlinger` | HTTP | `POST /api/forvalter/sendKorrigertUtbetalingsoppdragForBehandlinger` | `sendKorrigertUtbetalingsoppdragForBehandlinger(...)`; ev.op.sendkorrigertutbetalingsoppdragforbehandlinger, ev.contract.openapi |
| `op.http.sendkorrigertutbetalingsoppdragforbehandling` | HTTP | `POST /api/forvalter/sendKorrigertUtbetalingsoppdragForBehandling/{behandlingId}/{versjon}` | `sendKorrigertUtbetalingsoppdragForBehandling(...)`; ev.op.sendkorrigertutbetalingsoppdragforbehandling, ev.contract.openapi |
| `op.http.populerstønadfomtomforbehandling` | HTTP | `POST /api/forvalter/populer-stonad-fom-tom/{behandlingId}` | `populerStønadFomTomForBehandling(...)`; ev.op.populerstønadfomtomforbehandling, ev.contract.openapi |
| `op.http.populerstønadfomtom` | HTTP | `POST /api/forvalter/populer-stonad-fom-tom-alle/{limit}` | `populerStønadFomTom(...)`; ev.op.populerstønadfomtom, ev.contract.openapi |
| `op.http.oppdaterløpendestatuspåfagsaker` | HTTP | `POST /api/forvalter/oppdaterLøpendeStatusPåFagsaker` | `oppdaterLøpendeStatusPåFagsaker(...)`; ev.op.oppdaterløpendestatuspåfagsaker, ev.contract.openapi |
| `op.http.lagogsendutbetalingsoppdragtiløkonomi` | HTTP | `POST /api/forvalter/lag-og-send-utbetalingsoppdrag-til-økonomi` | `lagOgSendUtbetalingsoppdragTilØkonomi(...)`; ev.op.lagogsendutbetalingsoppdragtiløkonomi, ev.contract.openapi |
| `op.http.kjørsatsendringfor` | HTTP | `POST /api/forvalter/kjor-satsendring-uten-validering` | `kjørSatsendringFor(...)`; ev.op.kjørsatsendringfor, ev.contract.openapi |
| `op.http.identifiserutbetalingerover100prosent` | HTTP | `POST /api/forvalter/identifiser-utbetalinger-over-100-prosent` | `identifiserUtbetalingerOver100Prosent(...)`; ev.op.identifiserutbetalingerover100prosent, ev.contract.openapi |
| `op.http.identifiserbehandlingersomkankrevepatching` | HTTP | `POST /api/forvalter/finnBehandlingerMedPotensieltFeilUtbetalingsoppdrag` | `identifiserBehandlingerSomKanKrevePatching(...)`; ev.op.identifiserbehandlingersomkankrevepatching, ev.contract.openapi |
| `op.http.ferdigstilllistemedoppgaver` | HTTP | `POST /api/forvalter/ferdigstill-oppgaver` | `ferdigstillListeMedOppgaver(...)`; ev.op.ferdigstilllistemedoppgaver, ev.contract.openapi |
| `op.http.hentfeilutbetaltvalutaperioder` | HTTP | `GET /api/feilutbetalt-valuta/behandling/{behandlingId}` | `hentFeilutbetaltValutaPerioder(...)`; ev.op.hentfeilutbetaltvalutaperioder, ev.contract.openapi |
| `op.http.leggtilfeilutbetaltvalutaperiode` | HTTP | `POST /api/feilutbetalt-valuta/behandling/{behandlingId}` | `leggTilFeilutbetaltValutaPeriode(...)`; ev.op.leggtilfeilutbetaltvalutaperiode, ev.contract.openapi |
| `op.http.henttoggles` | HTTP | `POST /api/feature` | `hentToggles(...)`; ev.op.henttoggles, ev.contract.openapi |
| `op.http.hentelleropprettfagsak` | HTTP | `POST /api/fagsaker` | `hentEllerOpprettFagsak(...)`; ev.op.hentelleropprettfagsak, ev.contract.openapi |
| `op.http.opprettklage` | HTTP | `POST /api/fagsaker/{fagsakId}/opprett-klagebehandling` | `opprettKlage(...)`; ev.op.opprettklage, ev.contract.openapi |
| `op.http.søkfagsak` | HTTP | `POST /api/fagsaker/sok` | `søkFagsak(...)`; ev.op.søkfagsak, ev.contract.openapi |
| `op.http.søkfagsakerhvorpersonmottarløpendeytelse` | HTTP | `POST /api/fagsaker/sok/fagsaker-hvor-person-mottar-lopende-ytelse` | `søkFagsakerHvorPersonMottarLøpendeYtelse(...)`; ev.op.søkfagsakerhvorpersonmottarløpendeytelse, ev.contract.openapi |
| `op.http.søkfagsakerhvorpersonersøkerellermottarordinærbarnetrygd` | HTTP | `POST /api/fagsaker/sok/fagsaker-hvor-person-er-deltaker` | `søkFagsakerHvorPersonErSøkerEllerMottarOrdinærBarnetrygd(...)`; ev.op.søkfagsakerhvorpersonersøkerellermottarordinærbarnetrygd, ev.contract.openapi |
| `op.http.oppgifagsakdeltagere` | HTTP | `POST /api/fagsaker/sok/fagsakdeltagere` | `oppgiFagsakdeltagere(...)`; ev.op.oppgifagsakdeltagere, ev.contract.openapi |
| `op.http.hentminimalfagsakerforperson` | HTTP | `POST /api/fagsaker/hent-fagsaker-paa-person` | `hentMinimalFagsakerForPerson(...)`; ev.op.hentminimalfagsakerforperson, ev.contract.openapi |
| `op.http.hentminimalfagsakforperson` | HTTP | `POST /api/fagsaker/hent-fagsak-paa-person` | `hentMinimalFagsakForPerson(...)`; ev.op.hentminimalfagsakforperson, ev.contract.openapi |
| `op.http.lagreendretutbetalingandelogoppdatertilkjentytelse` | HTTP | `POST /api/endretutbetalingandel/{behandlingId}` | `lagreEndretUtbetalingAndelOgOppdaterTilkjentYtelse(...)`; ev.op.lagreendretutbetalingandelogoppdatertilkjentytelse, ev.contract.openapi |
| `op.http.tilbakestillbehandlingtilbehandlingsresultat` | HTTP | `POST /api/endretutbetalingandel/{behandlingId}/tilbakestill` | `tilbakestillBehandlingTilBehandlingsresultat(...)`; ev.op.tilbakestillbehandlingtilbehandlingsresultat, ev.contract.openapi |
| `op.http.hentbarnetrygd` | HTTP | `POST /api/ekstern/pensjon/hent-barnetrygd` | `hentBarnetrygd(...)`; ev.op.hentbarnetrygd, ev.contract.openapi |
| `op.http.hentvedtaksbrev` | HTTP | `GET /api/dokument/vedtaksbrev/{vedtakId}` | `hentVedtaksbrev(...)`; ev.op.hentvedtaksbrev, ev.contract.openapi |
| `op.http.generervedtaksbrev` | HTTP | `POST /api/dokument/vedtaksbrev/{vedtakId}` | `genererVedtaksbrev(...)`; ev.op.generervedtaksbrev, ev.contract.openapi |
| `op.http.sendbrev` | HTTP | `POST /api/dokument/send-brev/{behandlingId}` | `sendBrev(...)`; ev.op.sendbrev, ev.contract.openapi |
| `op.http.hentforhåndsvisning` | HTTP | `POST /api/dokument/forhaandsvis-brev/{behandlingId}` | `hentForhåndsvisning(...)`; ev.op.hentforhåndsvisning, ev.contract.openapi |
| `op.http.sendbrevpåfagsak` | HTTP | `POST /api/dokument/fagsak/{fagsakId}/send-brev` | `sendBrevPåFagsak(...)`; ev.op.sendbrevpåfagsak, ev.contract.openapi |
| `op.http.hentforhåndsvisningpåfagsak` | HTTP | `POST /api/dokument/fagsak/{fagsakId}/forhaandsvis-brev` | `hentForhåndsvisningPåFagsak(...)`; ev.op.hentforhåndsvisningpåfagsak, ev.contract.openapi |
| `op.http.hentbrevmottakere` | HTTP | `GET /api/brevmottaker/{behandlingId}` | `hentBrevmottakere(...)`; ev.op.hentbrevmottakere, ev.contract.openapi |
| `op.http.leggtilbrevmottaker` | HTTP | `POST /api/brevmottaker/{behandlingId}` | `leggTilBrevmottaker(...)`; ev.op.leggtilbrevmottaker, ev.contract.openapi |
| `op.http.hentutvidetbarnetrygd` | HTTP | `POST /api/bisys/hent-utvidet-barnetrygd` | `hentUtvidetBarnetrygd(...)`; ev.op.hentutvidetbarnetrygd, ev.contract.openapi |
| `op.http.validervilkårsvurdering` | HTTP | `POST /api/behandlinger/{behandlingId}/steg/vilkårsvurdering` | `validerVilkårsvurdering(...)`; ev.op.validervilkårsvurdering, ev.contract.openapi |
| `op.http.lagretilbakekrevingoggåvideretilnestesteg` | HTTP | `POST /api/behandlinger/{behandlingId}/steg/tilbakekreving` | `lagreTilbakekrevingOgGåVidereTilNesteSteg(...)`; ev.op.lagretilbakekrevingoggåvideretilnestesteg, ev.contract.openapi |
| `op.http.sendtilbeslutter` | HTTP | `POST /api/behandlinger/{behandlingId}/steg/send-til-beslutter` | `sendTilBeslutter(...)`; ev.op.sendtilbeslutter, ev.contract.openapi |
| `op.http.registreresøknadoghentpersongrunnlag` | HTTP | `POST /api/behandlinger/{behandlingId}/steg/registrer-søknad` | `registrereSøknadOgHentPersongrunnlag(...)`; ev.op.registreresøknadoghentpersongrunnlag, ev.contract.openapi |
| `op.http.registerinstitusjonogverge` | HTTP | `POST /api/behandlinger/{behandlingId}/steg/registrer-institusjon-og-verge` | `registerInstitusjonOgVerge(...)`; ev.op.registerinstitusjonogverge, ev.contract.openapi |
| `op.http.iverksettvedtak` | HTTP | `POST /api/behandlinger/{behandlingId}/steg/iverksett-vedtak` | `iverksettVedtak(...)`; ev.op.iverksettvedtak, ev.contract.openapi |
| `op.http.utledbehandlingsresultat` | HTTP | `POST /api/behandlinger/{behandlingId}/steg/behandlingsresultat` | `utledBehandlingsresultat(...)`; ev.op.utledbehandlingsresultat, ev.contract.openapi |
| `op.http.leggtilbarnipersonopplysningsgrunnlag` | HTTP | `POST /api/behandlinger/{behandlingId}/legg-til-barn` | `leggTilBarnIPersonopplysningsgrunnlag(...)`; ev.op.leggtilbarnipersonopplysningsgrunnlag, ev.contract.openapi |
| `op.http.utførsatsendringpåfagsak` | HTTP | `GET /internal/test-satsendring/{fagsakId}` | `utførSatsendringPåFagsak(...)`; ev.op.utførsatsendringpåfagsak, ev.contract.openapi |
| `op.http.utførsatsendringpåfagsak-1` | HTTP | `GET /testverktoy/test-satsendring/{fagsakId}` | `utførSatsendringPåFagsak(...)`; ev.op.utførsatsendringpåfagsak-1, ev.contract.openapi |
| `op.http.tabehandlingeretterventefristavvent` | HTTP | `GET /internal/ta-behandlinger-etter-ventefrist-av-vent` | `taBehandlingerEtterVentefristAvVent(...)`; ev.op.tabehandlingeretterventefristavvent, ev.contract.openapi |
| `op.http.tabehandlingeretterventefristavvent-1` | HTTP | `GET /testverktoy/ta-behandlinger-etter-ventefrist-av-vent` | `taBehandlingerEtterVentefristAvVent(...)`; ev.op.tabehandlingeretterventefristavvent-1, ev.contract.openapi |
| `op.http.redirecttilbarnetrygd` | HTTP | `GET /testverktoy/redirect/behandling/{behandlingId}` | `redirectTilBarnetrygd(...)`; ev.op.redirecttilbarnetrygd, ev.contract.openapi |
| `op.http.redirecttilbarnetrygd-1` | HTTP | `GET /internal/redirect/behandling/{behandlingId}` | `redirectTilBarnetrygd(...)`; ev.op.redirecttilbarnetrygd-1, ev.contract.openapi |
| `op.http.kjørinternkonsistensavstemming` | HTTP | `GET /testverktoy/kjor-intern-konsistensavstemming/{maksAntallTasker}` | `kjørInternKonsistensavstemming(...)`; ev.op.kjørinternkonsistensavstemming, ev.contract.openapi |
| `op.http.kjørinternkonsistensavstemming-1` | HTTP | `GET /internal/kjor-intern-konsistensavstemming/{maksAntallTasker}` | `kjørInternKonsistensavstemming(...)`; ev.op.kjørinternkonsistensavstemming-1, ev.contract.openapi |
| `op.http.hentsimuleringpåbehandling` | HTTP | `GET /testverktoy/hent-simulering-pa-behandling/{behandlingId}` | `hentSimuleringPåBehandling(...)`; ev.op.hentsimuleringpåbehandling, ev.contract.openapi |
| `op.http.hentsimuleringpåbehandling-1` | HTTP | `GET /internal/hent-simulering-pa-behandling/{behandlingId}` | `hentSimuleringPåBehandling(...)`; ev.op.hentsimuleringpåbehandling-1, ev.contract.openapi |
| `op.http.hentvedtaksperiodertestpåbehandling` | HTTP | `GET /testverktoy/behandling/{behandlingId}/vedtaksperiodertest` | `hentVedtaksperioderTestPåBehandling(...)`; ev.op.hentvedtaksperiodertestpåbehandling, ev.contract.openapi |
| `op.http.hentvedtaksperiodertestpåbehandling-1` | HTTP | `GET /internal/behandling/{behandlingId}/vedtaksperiodertest` | `hentVedtaksperioderTestPåBehandling(...)`; ev.op.hentvedtaksperiodertestpåbehandling-1, ev.contract.openapi |
| `op.http.hentbegrunnelsetestpåbehandling` | HTTP | `GET /testverktoy/behandling/{behandlingId}/begrunnelsetest` | `hentBegrunnelsetestPåBehandling(...)`; ev.op.hentbegrunnelsetestpåbehandling, ev.contract.openapi |
| `op.http.hentbegrunnelsetestpåbehandling-1` | HTTP | `GET /internal/behandling/{behandlingId}/begrunnelsetest` | `hentBegrunnelsetestPåBehandling(...)`; ev.op.hentbegrunnelsetestpåbehandling-1, ev.contract.openapi |
| `op.http.kjørschedulerforautobrev` | HTTP | `GET /testverktoy/autobrev` | `kjørSchedulerForAutobrev(...)`; ev.op.kjørschedulerforautobrev, ev.contract.openapi |
| `op.http.kjørschedulerforautobrev-1` | HTTP | `GET /internal/autobrev` | `kjørSchedulerForAutobrev(...)`; ev.op.kjørschedulerforautobrev-1, ev.contract.openapi |
| `op.http.hentteksterforvilkårsbegrunnelser` | HTTP | `GET /api/vilkaarsvurdering/vilkaarsbegrunnelser` | `hentTeksterForVilkårsbegrunnelser(...)`; ev.op.hentteksterforvilkårsbegrunnelser, ev.contract.openapi |
| `op.http.genererbrevbegrunnelserforperiode` | HTTP | `GET /api/vedtaksperioder/brevbegrunnelser/{vedtaksperiodeId}` | `genererBrevBegrunnelserForPeriode(...)`; ev.op.genererbrevbegrunnelserforperiode, ev.contract.openapi |
| `op.http.hentrestutvidetvedtaksperiodemedbegrunnelser` | HTTP | `GET /api/vedtaksperioder/behandling/{behandlingId}/hent-vedtaksperioder` | `hentRestUtvidetVedtaksperiodeMedBegrunnelser(...)`; ev.op.hentrestutvidetvedtaksperiodemedbegrunnelser, ev.contract.openapi |
| `op.http.henttidslinjer` | HTTP | `GET /api/tidslinjer/{behandlingId}` | `hentTidslinjer(...)`; ev.op.henttidslinjer, ev.contract.openapi |
| `op.http.taskmedid` | HTTP | `GET /api/task/{id}` | `taskMedId(...)`; ev.contract.openapi |
| `op.http.task2` | HTTP | `GET /api/task/v2` | `task2(...)`; ev.contract.openapi |
| `op.http.tasklogg` | HTTP | `GET /api/task/logg/{id}` | `tasklogg(...)`; ev.contract.openapi |
| `op.http.taskssomerferdignåmenfeiletfør` | HTTP | `GET /api/task/ferdigNaaFeiletFoer` | `tasksSomErFerdigNåMenFeiletFør(...)`; ev.contract.openapi |
| `op.http.tasksforcallid` | HTTP | `GET /api/task/callId/{callId}` | `tasksForCallId(...)`; ev.contract.openapi |
| `op.http.antalltiloppfølging` | HTTP | `GET /api/task/antall-til-oppfolging` | `antallTilOppfølging(...)`; ev.contract.openapi |
| `op.http.finnpersonermedutvidetbarnetrygd` | HTTP | `GET /api/skatt/personer` | `finnPersonerMedUtvidetBarnetrygd(...)`; ev.op.finnpersonermedutvidetbarnetrygd, ev.contract.openapi |
| `op.http.finnpersonermedutvidetbarnetrygdtest` | HTTP | `GET /api/skatt/personer/test` | `finnPersonerMedUtvidetBarnetrygdTest(...)`; ev.op.finnpersonermedutvidetbarnetrygdtest, ev.contract.openapi |
| `op.http.kankjøresatsendringpåfagsak` | HTTP | `GET /api/satsendring/{fagsakId}/kan-kjore-satsendring` | `kanKjøreSatsendringPåFagsak(...)`; ev.op.kankjøresatsendringpåfagsak, ev.contract.openapi |
| `op.http.utførsatsendringitaskpåfagsak` | HTTP | `GET /api/satsendring/kjorsatsendring/{fagsakId}` | `utførSatsendringITaskPåFagsak(...)`; ev.op.utførsatsendringitaskpåfagsak, ev.contract.openapi |
| `op.http.hentsamhandlerdatafororganisasjon` | HTTP | `GET /api/samhandler/orgnr/{orgnr}` | `hentSamhandlerDataForOrganisasjon(...)`; ev.op.hentsamhandlerdatafororganisasjon, ev.contract.openapi |
| `op.http.hentsakdvh` | HTTP | `GET /api/saksstatistikk/sak/{fagsakId}` | `hentSakDvh(...)`; ev.op.hentsakdvh, ev.contract.openapi |
| `op.http.hentbehandlingdvh` | HTTP | `GET /api/saksstatistikk/behandling/{behandlingId}` | `hentBehandlingDvh(...)`; ev.op.hentbehandlingdvh, ev.contract.openapi |
| `op.http.hentperson` | HTTP | `GET /api/person` | `hentPerson(...)`; ev.op.hentperson, ev.contract.openapi |
| `op.http.hentogoppdaterregisteropplysninger` | HTTP | `GET /api/person/oppdater-registeropplysninger/{behandlingId}` | `hentOgOppdaterRegisteropplysninger(...)`; ev.op.hentogoppdaterregisteropplysninger, ev.contract.openapi |
| `op.http.hentpersonenkel` | HTTP | `GET /api/person/enkel` | `hentPersonEnkel(...)`; ev.op.hentpersonenkel, ev.contract.openapi |
| `op.http.hentpersonadresse` | HTTP | `GET /api/person/adresse` | `hentPersonAdresse(...)`; ev.op.hentpersonadresse, ev.contract.openapi |
| `op.http.hentdataformanuelljournalføring` | HTTP | `GET /api/oppgave/{oppgaveId}` | `hentDataForManuellJournalføring(...)`; ev.op.hentdataformanuelljournalføring, ev.contract.openapi |
| `op.http.ferdigstilloppgave` | HTTP | `GET /api/oppgave/{oppgaveId}/ferdigstill` | `ferdigstillOppgave(...)`; ev.op.ferdigstilloppgave, ev.contract.openapi |
| `op.http.hentloggforbehandling` | HTTP | `GET /api/logg/{behandlingId}` | `hentLoggForBehandling(...)`; ev.op.hentloggforbehandling, ev.contract.openapi |
| `op.http.hentvedtak` | HTTP | `GET /api/klage/fagsaker/{fagsakId}/vedtak` | `hentVedtak(...)`; ev.op.hentvedtak, ev.contract.openapi |
| `op.http.kanoppretterevurderingklage` | HTTP | `GET /api/klage/fagsaker/{fagsakId}/kan-opprette-revurdering-klage` | `kanOppretteRevurderingKlage(...)`; ev.op.kanoppretterevurderingklage, ev.contract.openapi |
| `op.http.hentjournalpost` | HTTP | `GET /api/journalpost/{journalpostId}/hent` | `hentJournalpost(...)`; ev.op.hentjournalpost, ev.contract.openapi |
| `op.http.hentdokument` | HTTP | `GET /api/journalpost/{journalpostId}/hent/{dokumentInfoId}` | `hentDokument(...)`; ev.op.hentdokument, ev.contract.openapi |
| `op.http.hentdokumentbytearray` | HTTP | `GET /api/journalpost/{journalpostId}/dokument/{dokumentInfoId}` | `hentDokumentBytearray(...)`; ev.op.hentdokumentbytearray, ev.contract.openapi |
| `op.http.hentantallfagsakeropprettet` | HTTP | `GET /api/internstatistikk` | `hentAntallFagsakerOpprettet(...)`; ev.op.hentantallfagsakeropprettet, ev.contract.openapi |
| `op.http.hentsøknadsstatistikkforperiode` | HTTP | `GET /api/internstatistikk/antallSoknader` | `hentSøknadsstatistikkForPeriode(...)`; ev.op.hentsøknadsstatistikkforperiode, ev.contract.openapi |
| `op.http.finnåpnefagsakermedfleremigreringsbehandlinger` | HTTP | `GET /api/forvalter/finnÅpneFagsakerMedFlereMigreringsbehandlinger` | `finnÅpneFagsakerMedFlereMigreringsbehandlinger(...)`; ev.op.finnåpnefagsakermedfleremigreringsbehandlinger, ev.contract.openapi |
| `op.http.finnåpnefagsakermedfleremigreringsbehandlingerogløpendesakiinfotrygd` | HTTP | `GET /api/forvalter/finnÅpneFagsakerMedFlereMigreringsbehandlingerOgLøpendeSakIInfotrygd` | `finnÅpneFagsakerMedFlereMigreringsbehandlingerOgLøpendeSakIInfotrygd(...)`; ev.op.finnåpnefagsakermedfleremigreringsbehandlingerogløpendesakiinfotrygd, ev.contract.openapi |
| `op.http.finnfagsakersomskalavsluttes` | HTTP | `GET /api/forvalter/finnFagsakerSomSkalAvsluttes` | `finnFagsakerSomSkalAvsluttes(...)`; ev.op.finnfagsakersomskalavsluttes, ev.contract.openapi |
| `op.http.hentrestfagsak` | HTTP | `GET /api/fagsaker/{fagsakId}` | `hentRestFagsak(...)`; ev.op.hentrestfagsak, ev.contract.openapi |
| `op.http.oppretttilbakekrevingsbehandling` | HTTP | `GET /api/fagsaker/{fagsakId}/opprett-tilbakekreving` | `opprettTilbakekrevingsbehandling(...)`; ev.op.oppretttilbakekrevingsbehandling, ev.contract.openapi |
| `op.http.hentklagebehandlinger` | HTTP | `GET /api/fagsaker/{fagsakId}/hent-klagebehandlinger` | `hentKlagebehandlinger(...)`; ev.op.hentklagebehandlinger, ev.contract.openapi |
| `op.http.haråpentilbakekreving` | HTTP | `GET /api/fagsaker/{fagsakId}/har-apen-tilbakekreving` | `harÅpenTilbakekreving(...)`; ev.op.haråpentilbakekreving, ev.contract.openapi |
| `op.http.hentminimalfagsak` | HTTP | `GET /api/fagsaker/minimal/{fagsakId}` | `hentMinimalFagsak(...)`; ev.op.hentminimalfagsak, ev.contract.openapi |
| `op.http.bestillpersonermedbarnetrygdforgittårpåkafka` | HTTP | `GET /api/ekstern/pensjon/bestill-personer-med-barnetrygd/{år}` | `bestillPersonerMedBarnetrygdForGittÅrPåKafka(...)`; ev.op.bestillpersonermedbarnetrygdforgittårpåkafka, ev.contract.openapi |
| `op.http.hentutvidetbehandling` | HTTP | `GET /api/behandlinger/{behandlingId}` | `hentUtvidetBehandling(...)`; ev.op.hentutvidetbehandling, ev.contract.openapi |
| `op.http.validerbehandlingsresultat` | HTTP | `GET /api/behandlinger/{behandlingId}/steg/behandlingsresultat/valider` | `validerBehandlingsresultat(...)`; ev.op.validerbehandlingsresultat, ev.contract.openapi |
| `op.http.hentsimulering` | HTTP | `GET /api/behandlinger/{behandlingId}/simulering` | `hentSimulering(...)`; ev.op.hentsimulering, ev.contract.openapi |
| `op.http.hentpersonermedugyldigetterbetalingsperiode` | HTTP | `GET /api/behandlinger/{behandlingId}/personer-med-ugyldig-etterbetalingsperiode` | `hentPersonerMedUgyldigEtterbetalingsperiode(...)`; ev.op.hentpersonermedugyldigetterbetalingsperiode, ev.contract.openapi |
| `op.http.hentendringstidspunkt` | HTTP | `GET /api/behandlinger/{behandlingId}/endringstidspunkt` | `hentEndringstidspunkt(...)`; ev.op.hentendringstidspunkt, ev.contract.openapi |
| `op.http.slettvilkår` | HTTP | `DELETE /api/vilkaarsvurdering/{behandlingId}/vilkaar` | `slettVilkår(...)`; ev.op.slettvilkår, ev.contract.openapi |
| `op.http.slettkompetanse` | HTTP | `DELETE /api/kompetanse/{behandlingId}/{kompetanseId}` | `slettKompetanse(...)`; ev.op.slettkompetanse, ev.contract.openapi |
| `op.http.slettvalutakurs` | HTTP | `DELETE /api/differanseberegning/valutakurs/{behandlingId}/{valutakursId}` | `slettValutakurs(...)`; ev.op.slettvalutakurs, ev.contract.openapi |
| `op.http.slettutenlandskperiodebeløp` | HTTP | `DELETE /api/differanseberegning/utenlandskperidebeløp/{behandlingId}/{utenlandskPeriodebeløpId}` | `slettUtenlandskPeriodebeløp(...)`; ev.op.slettutenlandskperiodebeløp, ev.contract.openapi |
| `op.http.fjernbrevmottaker` | HTTP | `DELETE /api/brevmottaker/{behandlingId}/{mottakerId}` | `fjernBrevmottaker(...)`; ev.op.fjernbrevmottaker, ev.contract.openapi |
| `op.task.autobrevtask` | TASK_HANDLER | `AutobrevTask` | `AutobrevTask.doTask(Task)`; ev.source.tasks |
| `op.task.identhendelsetask` | TASK_HANDLER | `IdentHendelseTask` | `IdentHendelseTask.doTask(Task)`; ev.source.tasks |
| `op.task.behandlefødselshendelsetask` | TASK_HANDLER | `BehandleFødselshendelseTask` | `BehandleFødselshendelseTask.doTask(Task)`; ev.source.tasks |
| `op.task.distribuerdokumentpåjournalpostidtask` | TASK_HANDLER | `DistribuerDokumentPåJournalpostIdTask` | `DistribuerDokumentPåJournalpostIdTask.doTask(Task)`; ev.source.tasks |
| `op.task.distribuerdokumenttask` | TASK_HANDLER | `DistribuerDokumentTask` | `DistribuerDokumentTask.doTask(Task)`; ev.source.tasks |
| `op.task.distribuervedtaksbrevtask` | TASK_HANDLER | `DistribuerVedtaksbrevTask` | `DistribuerVedtaksbrevTask.doTask(Task)`; ev.source.tasks |
| `op.task.distribuervedtaksbrevtilinstitusjonvergeellermanuellbrevmottakertask` | TASK_HANDLER | `DistribuerVedtaksbrevTilInstitusjonVergeEllerManuellBrevMottakerTask` | `DistribuerVedtaksbrevTilInstitusjonVergeEllerManuellBrevMottakerTask.doTask(Task)`; ev.source.tasks |
| `op.task.ferdigstillbehandlingtask` | TASK_HANDLER | `FerdigstillBehandlingTask` | `FerdigstillBehandlingTask.doTask(Task)`; ev.source.tasks |
| `op.task.ferdigstilloppgaver` | TASK_HANDLER | `FerdigstillOppgaver` | `FerdigstillOppgaver.doTask(Task)`; ev.source.tasks |
| `op.task.grensesnittavstemmotoppdrag` | TASK_HANDLER | `GrensesnittavstemMotOppdrag` | `GrensesnittavstemMotOppdrag.doTask(Task)`; ev.source.tasks |
| `op.task.henleggbehandlingtask` | TASK_HANDLER | `HenleggBehandlingTask` | `HenleggBehandlingTask.doTask(Task)`; ev.source.tasks |
| `op.task.hentalleidentertilpsystask` | TASK_HANDLER | `HentAlleIdenterTilPsysTask` | `HentAlleIdenterTilPsysTask.doTask(Task)`; ev.source.tasks |
| `op.task.internkonsistensavstemmingtask` | TASK_HANDLER | `InternKonsistensavstemmingTask` | `InternKonsistensavstemmingTask.doTask(Task)`; ev.source.tasks |
| `op.task.iverksettmotfamilietilbaketask` | TASK_HANDLER | `IverksettMotFamilieTilbakeTask` | `IverksettMotFamilieTilbakeTask.doTask(Task)`; ev.source.tasks |
| `op.task.iverksettmotoppdragtask` | TASK_HANDLER | `IverksettMotOppdragTask` | `IverksettMotOppdragTask.doTask(Task)`; ev.source.tasks |
| `op.task.journalførvedtaksbrevtask` | TASK_HANDLER | `JournalførVedtaksbrevTask` | `JournalførVedtaksbrevTask.doTask(Task)`; ev.source.tasks |
| `op.task.konsistensavstemmotoppdragavslutttask` | TASK_HANDLER | `KonsistensavstemMotOppdragAvsluttTask` | `KonsistensavstemMotOppdragAvsluttTask.doTask(Task)`; ev.source.tasks |
| `op.task.konsistensavstemmotoppdragdatatask` | TASK_HANDLER | `KonsistensavstemMotOppdragDataTask` | `KonsistensavstemMotOppdragDataTask.doTask(Task)`; ev.source.tasks |
| `op.task.konsistensavstemmotoppdragfinnperioderforrelevantebehandlingertask` | TASK_HANDLER | `KonsistensavstemMotOppdragFinnPerioderForRelevanteBehandlingerTask` | `KonsistensavstemMotOppdragFinnPerioderForRelevanteBehandlingerTask.doTask(Task)`; ev.source.tasks |
| `op.task.konsistensavstemmotoppdragstarttask` | TASK_HANDLER | `KonsistensavstemMotOppdragStartTask` | `KonsistensavstemMotOppdragStartTask.doTask(Task)`; ev.source.tasks |
| `op.task.oppdaterløpendeflagg` | TASK_HANDLER | `OppdaterLøpendeFlagg` | `OppdaterLøpendeFlagg.doTask(Task)`; ev.source.tasks |
| `op.task.opprettinternkonsistensavstemmingtaskertask` | TASK_HANDLER | `OpprettInternKonsistensavstemmingTaskerTask` | `OpprettInternKonsistensavstemmingTaskerTask.doTask(Task)`; ev.source.tasks |
| `op.task.opprettoppgavetask` | TASK_HANDLER | `OpprettOppgaveTask` | `OpprettOppgaveTask.doTask(Task)`; ev.source.tasks |
| `op.task.opprettvurderfødselshendelsekonsekvensforytelseoppgave` | TASK_HANDLER | `OpprettVurderFødselshendelseKonsekvensForYtelseOppgave` | `OpprettVurderFødselshendelseKonsekvensForYtelseOppgave.doTask(Task)`; ev.source.tasks |
| `op.task.publiservedtakv2task` | TASK_HANDLER | `PubliserVedtakV2Task` | `PubliserVedtakV2Task.doTask(Task)`; ev.source.tasks |
| `op.task.satsendringtask` | TASK_HANDLER | `SatsendringTask` | `SatsendringTask.doTask(Task)`; ev.source.tasks |
| `op.task.sendautobrev6og18årtask` | TASK_HANDLER | `SendAutobrev6og18ÅrTask` | `SendAutobrev6og18ÅrTask.doTask(Task)`; ev.source.tasks |
| `op.task.sendautobrevopphørsmåbarnstilleggtask` | TASK_HANDLER | `SendAutobrevOpphørSmåbarnstilleggTask` | `SendAutobrevOpphørSmåbarnstilleggTask.doTask(Task)`; ev.source.tasks |
| `op.task.sendfødselsmeldingtilinfotrygdtask` | TASK_HANDLER | `SendFødselsmeldingTilInfotrygdTask` | `SendFødselsmeldingTilInfotrygdTask.doTask(Task)`; ev.source.tasks |
| `op.task.sendmeldingtilbisystask` | TASK_HANDLER | `SendMeldingTilBisysTask` | `SendMeldingTilBisysTask.doTask(Task)`; ev.source.tasks |
| `op.task.sendstartbehandlingtilinfotrygdtask` | TASK_HANDLER | `SendStartBehandlingTilInfotrygdTask` | `SendStartBehandlingTilInfotrygdTask.doTask(Task)`; ev.source.tasks |
| `op.task.sendvedtaktilinfotrygdtask` | TASK_HANDLER | `SendVedtakTilInfotrygdTask` | `SendVedtakTilInfotrygdTask.doTask(Task)`; ev.source.tasks |
| `op.task.statusfraoppdragtask` | TASK_HANDLER | `StatusFraOppdragTask` | `StatusFraOppdragTask.doTask(Task)`; ev.source.tasks |
| `op.task.tabehandlingeretterventefristavventtask` | TASK_HANDLER | `TaBehandlingerEtterVentefristAvVentTask` | `TaBehandlingerEtterVentefristAvVentTask.doTask(Task)`; ev.source.tasks |
| `op.task.vedtakomovergangsstønadtask` | TASK_HANDLER | `VedtakOmOvergangsstønadTask` | `VedtakOmOvergangsstønadTask.doTask(Task)`; ev.source.tasks |
| `op.schedule.skyggesakscheduler.opprettskyggesaker` | SCHEDULED_JOB | `fixedDelay = 60000` | `SkyggesakScheduler.opprettSkyggesaker()`; ev.schedule.skyggesakscheduler.opprettskyggesaker |
| `op.schedule.skyggesakscheduler.ryddoppisendteskyggesaker` | SCHEDULED_JOB | `cron = "0 0 6 * * *"` | `SkyggesakScheduler.ryddOppISendteSkyggesaker()`; ev.schedule.skyggesakscheduler.ryddoppisendteskyggesaker |
| `op.schedule.konsistensavstemmingscheduler.utførkonsistensavstemming` | SCHEDULED_JOB | `cron = "0 0 22 * * *"` | `KonsistensavstemmingScheduler.utførKonsistensavstemming()`; ev.schedule.konsistensavstemmingscheduler.utførkonsistensavstemming |
| `op.schedule.internkonsistensavstemmingscheduler.startinternkonsistensavstemming` | SCHEDULED_JOB | `cron = "0 0 0 29 * *"` | `InternKonsistensavstemmingScheduler.startInternKonsistensavstemming()`; ev.schedule.internkonsistensavstemmingscheduler.startinternkonsistensavstemming |
| `op.schedule.autobrevscheduler.opprettautobrevtask` | SCHEDULED_JOB | `cron = "0 0 $KLOKKETIME_SCHEDULER_TRIGGES 1 * *"` | `AutobrevScheduler.opprettAutobrevTask()`; ev.schedule.autobrevscheduler.opprettautobrevtask |
| `op.schedule.autovedtaksatsendringscheduler.triggsatsendringjuli2023` | SCHEDULED_JOB | `cron = CRON_HVERT_10_MIN_UKEDAG` | `AutovedtakSatsendringScheduler.triggSatsendringJuli2023()`; ev.schedule.autovedtaksatsendringscheduler.triggsatsendringjuli2023 |
| `op.schedule.satsendringstatistikk.antallsatsendringerkjørt` | SCHEDULED_JOB | `fixedDelay = 60, timeUnit = TimeUnit.MINUTES, initialDelay = 5,` | `SatsendringStatistikk.antallSatsendringerKjørt()`; ev.schedule.satsendringstatistikk.antallsatsendringerkjørt |
| `op.schedule.restartavsmåbarnstilleggservice.scheduledfinnrestartetsmåbarnstilleggogopprettoppgave` | SCHEDULED_JOB | `cron = "0 0 7 1 * *"` | `RestartAvSmåbarnstilleggService.scheduledFinnRestartetSmåbarnstilleggOgOpprettOppgave()`; ev.schedule.restartavsmåbarnstilleggservice.scheduledfinnrestartetsmåbarnstilleggogopprettoppgave |
| `op.schedule.settpåventscheduler.tabehandlingeretterventefristavvent` | SCHEDULED_JOB | `cron = "0 0 7 * * *"` | `SettPåVentScheduler.taBehandlingerEtterVentefristAvVent()`; ev.schedule.settpåventscheduler.tabehandlingeretterventefristavvent |
| `op.schedule.fagsakstatusscheduler.oppdaterfagsakstatuser` | SCHEDULED_JOB | `cron = "\${CRON_FAGSAKSTATUS_SCHEDULER}"` | `FagsakStatusScheduler.oppdaterFagsakStatuser()`; ev.schedule.fagsakstatusscheduler.oppdaterfagsakstatuser |
| `op.schedule.teamstatistikkservice.utbetalinger` | SCHEDULED_JOB | `initialDelay = FEM_MINUTTER_VENTETID_FØR_OPPDATERING_FØRSTE_GANG, fixedRate = OPPDATERING_HVER_DAG` | `TeamStatistikkService.utbetalinger()`; ev.schedule.teamstatistikkservice.utbetalinger |
| `op.schedule.teamstatistikkservice.antallfagsaker` | SCHEDULED_JOB | `initialDelay = FEM_MINUTTER_VENTETID_FØR_OPPDATERING_FØRSTE_GANG, fixedRate = OPPDATERING_HVER_DAG` | `TeamStatistikkService.antallFagsaker()`; ev.schedule.teamstatistikkservice.antallfagsaker |
| `op.schedule.teamstatistikkservice.løpendefagsaker` | SCHEDULED_JOB | `initialDelay = FEM_MINUTTER_VENTETID_FØR_OPPDATERING_FØRSTE_GANG, fixedRate = OPPDATERING_HVER_DAG` | `TeamStatistikkService.løpendeFagsaker()`; ev.schedule.teamstatistikkservice.løpendefagsaker |
| `op.schedule.teamstatistikkservice.åpnebehandlinger` | SCHEDULED_JOB | `initialDelay = FEM_MINUTTER_VENTETID_FØR_OPPDATERING_FØRSTE_GANG, fixedRate = OPPDATERING_HVER_DAG` | `TeamStatistikkService.åpneBehandlinger()`; ev.schedule.teamstatistikkservice.åpnebehandlinger |
| `op.schedule.teamstatistikkservice.tidfraopprettelsepååpnebehandlinger` | SCHEDULED_JOB | `initialDelay = FEM_MINUTTER_VENTETID_FØR_OPPDATERING_FØRSTE_GANG, fixedRate = OPPDATERING_HVER_DAG` | `TeamStatistikkService.tidFraOpprettelsePåÅpneBehandlinger()`; ev.schedule.teamstatistikkservice.tidfraopprettelsepååpnebehandlinger |
| `op.schedule.teamstatistikkservice.loggåpnebehandlingersomharliggetlenge` | SCHEDULED_JOB | `cron = "0 0 14 * * *"` | `TeamStatistikkService.loggÅpneBehandlingerSomHarLiggetLenge()`; ev.schedule.teamstatistikkservice.loggåpnebehandlingersomharliggetlenge |
| `op.schedule.saksstatistikkscheduler.sendkafkameldinger` | SCHEDULED_JOB | `fixedDelay = 60000` | `SaksstatistikkScheduler.sendKafkameldinger()`; ev.schedule.saksstatistikkscheduler.sendkafkameldinger |
| `op.event.consume.fagsystemsbehandling-request` | EVENT_CONSUMER | `teamfamilie.privat-tbk-hentfagsystemsbehandling-request-topic` | `HentFagsystemsbehandlingRequestConsumer.listen`; ev.source.kafka-consumer |
| `op.event.produce.vedtak-v2` | EVENT_PRODUCER | `teamfamilie.aapen-barnetrygd-vedtak-v2` | `DefaultKafkaProducer`; ev.source.kafka-producer |
| `op.event.produce.treatment-statistics` | EVENT_PRODUCER | `teamfamilie.aapen-barnetrygd-saksstatistikk-behandling-v1` | `DefaultKafkaProducer`; ev.source.kafka-producer |
| `op.event.produce.case-statistics` | EVENT_PRODUCER | `teamfamilie.aapen-barnetrygd-saksstatistikk-sak-v1` | `DefaultKafkaProducer`; ev.source.kafka-producer |
| `op.event.produce.repayment-response` | EVENT_PRODUCER | `teamfamilie.privat-tbk-hentfagsystemsbehandling-respons-topic` | `DefaultKafkaProducer`; ev.source.kafka-producer |
| `op.event.produce.pension-identities` | EVENT_PRODUCER | `teamfamilie.aapen-familie-ba-sak-identer-med-barnetrygd` | `DefaultKafkaProducer`; ev.source.kafka-producer |
| `op.event.produce.bisys-termination` | EVENT_PRODUCER | `teamfamilie.aapen-familie-ba-sak-opphoer-barnetrygd` | `DefaultKafkaProducer`; ev.source.kafka-producer |

## Business workflow mapping

| Behavior | Goal | Required operation sequence |
|---|---|---|
| `ba.behavior-1` Establish a case and reuse the case identity | Create the domain parent case for later treatments, letters, complaints, repayment checks, and statistics. | `op.http.hentelleropprettfagsak` → `op.http.hentelleropprettfagsak` |
| `ba.behavior-2` Inspect case views and locate cases by person | Read case state by known `fagsakId` and by person/type lookup. | `op.http.hentrestfagsak` → `op.http.hentminimalfagsak` → `op.http.hentminimalfagsakforperson` → `op.http.hentminimalfagsakerforperson` |
| `ba.behavior-3` Resolve case participation and ongoing benefit relationships | Determine where a person participates in child-benefit cases and whether the person has ongoing benefit. | `op.http.søkfagsak` → `op.http.oppgifagsakdeltagere` → `op.http.søkfagsakerhvorpersonersøkerellermottarordinærbarnetrygd` → `op.http.søkfagsakerhvorpersonmottarløpendeytelse` |
| `ba.behavior-4` Create and check manual repayment treatment on a case | Create a repayment treatment for a case and inspect whether open repayment state exists. | `op.http.oppretttilbakekrevingsbehandling` |
| `ba.behavior-5` Create a treatment and restart an early active treatment | Start a treatment on a case, then reuse and reset it when another creation request arrives before decision stage. | `op.http.opprettbehandling` → `op.http.opprettbehandling` |
| `ba.behavior-6` Queue automated birth-event treatment processing | Accept a birth event and queue asynchronous treatment processing. | `op.http.opprettelleroppdaterbehandlingfrahendelse` |
| `ba.behavior-7` Change treatment theme | Change treatment category and subcategory while treatment is editable. | `op.http.endrebehandlingstema` |
| `ba.behavior-8` Execute the caseworker treatment step flow through decision | Move a treatment from application registration through result, repayment assessment, decision-maker handoff, and decision implementation. | `op.http.registreresøknadoghentpersongrunnlag` → `op.http.validervilkårsvurdering` → `op.http.utledbehandlingsresultat` → `op.http.lagretilbakekrevingoggåvideretilnestesteg` → `op.http.sendtilbeslutter` → `op.http.iverksettvedtak` |
| `ba.behavior-9` Dismiss an active treatment | Close a treatment by dismissal rather than full decision implementation. | `op.http.henleggbehandlingogsendbrev` |
| `ba.behavior-10` Register institution and guardian information on treatment | Store institution and/or guardian information required by the treatment flow. | `op.http.registerinstitusjonogverge` |
| `ba.behavior-11` Add a child to treatment basis and reset later treatment steps | Add a child into the treatment person basis after treatment creation. | `op.http.leggtilbarnipersonopplysningsgrunnlag` |
| `ba.behavior-12` Put treatment on wait, update wait, and resume | Pause a treatment with a deadline/reason, change the wait metadata, then resume the treatment. | `op.http.settbehandlingpåvent` → `op.http.oppdatersettbehandlingpåvent` → `op.http.gjenopptabehandling` |
| `ba.behavior-13` Read person information for case handling | Retrieve detailed, simple, and address-focused person information for casework. | `op.http.hentperson` → `op.http.hentpersonenkel` → `op.http.hentpersonadresse` |
| `ba.behavior-14` Refresh treatment register basis and manually record death | Update treatment person basis from register information and record manual death details for a person in the treatment. | `op.http.hentogoppdaterregisteropplysninger` → `op.http.registrermanuelldødsfallpåperson` |
| `ba.behavior-15` Maintain condition assessment records | Add, update, delete, and supplement condition assessment data on an editable treatment. | `op.http.nyttvilkår` → `op.http.endrevilkår` → `op.http.slettvilkårsperiode` → `op.http.nyttvilkår` → `op.http.slettvilkår` → `op.http.endreannenvurdering` |
| `ba.behavior-16` Maintain EEA competence intervals | Create/replace competence periods and delete an existing competence interval. | `op.http.oppdaterkompetanse` → `op.http.slettkompetanse` |
| `ba.behavior-17` Maintain foreign period amounts | Update and delete an existing foreign benefit amount period. | `op.http.oppdaterutenlandskperiodebeløp` → `op.http.slettutenlandskperiodebeløp` |
| `ba.behavior-18` Update existing currency rate from ECB | Update an existing currency-rate period by fetching a rate from ECB when currency/date changes. | `op.http.oppdatervalutakurs` |
| `ba.behavior-19` Set historical ISK currency rate manually and delete currency rate | Store a manually supplied historical ISK rate, then remove the currency-rate row. | `op.http.oppdatervalutakurs` → `op.http.slettvalutakurs` |
| `ba.behavior-20` Maintain changed payment shares and reset treatment result | Create, fill, remove, and explicitly reset changed-payment share state in an editable treatment. | `op.http.lagreendretutbetalingandelogoppdatertilkjentytelse` → `op.http.oppdaterendretutbetalingandelogoppdatertilkjentytelse` → `op.http.fjernendretutbetalingandelogoppdatertilkjentytelse` → `op.http.tilbakestillbehandlingtilbehandlingsresultat` |
| `ba.behavior-21` Inspect EEA timelines | Read calculated EEA timelines for a treatment. | `op.http.henttidslinjer` |
| `ba.behavior-22` Maintain EEA refund periods | Add, list, update, and delete refund periods for EEA handling. | `op.http.leggtilrefusjoneøsperiode` → `op.http.hentrefusjoneøsperioder` → `op.http.oppdaterrefusjoneøsperiode` → `op.http.fjernrefusjoneøsperiode` |
| `ba.behavior-23` Maintain overpaid currency periods | Add, list, update, and delete periods with overpaid currency amount. | `op.http.leggtilfeilutbetaltvalutaperiode` → `op.http.hentfeilutbetaltvalutaperioder` → `op.http.oppdaterfeilutbetaltvalutaperiode` → `op.http.fjernfeilutbetaltvalutaperiode` |
| `ba.behavior-24` Activate and deactivate corrected decision metadata | Mark a treatment as having corrected decision metadata, then deactivate that metadata. | `op.http.opprettkorrigertvedtakpåbehandling` → `op.http.settkorrigertvedtaktilinaktivpåbehandling` |
| `ba.behavior-25` Activate, list, and deactivate corrected after-payment metadata | Mark corrected after-payment metadata active, inspect all records, and deactivate the active correction. | `op.http.opprettkorrigertetterbetalingpåbehandling` → `op.http.hentallekorrigerteetterbetalingpåbehandling` → `op.http.settkorrigertetterbetalingtilinaktivpåbehandling` |
| `ba.behavior-26` Add and remove small child supplement correction | Add a small-child supplement correction for a month and remove it later. | `op.http.leggtilsmåbarnstilleggpåbehandling` → `op.http.fjernsmåbarnstilleggframåned` |
| `ba.behavior-27` Preview repayment warning letter | Generate a repayment warning letter preview without sending it. | `op.http.hentforhåndsvisningvarselbrev` |
| `ba.behavior-28` Generate and retrieve decision letter | Generate the persisted decision letter for an active decision and retrieve it. | `op.http.generervedtaksbrev` → `op.http.hentvedtaksbrev` |
| `ba.behavior-29` Preview and send manual treatment letter | Preview and send a manual letter tied to a treatment. | `op.http.hentforhåndsvisning` → `op.http.sendbrev` |
| `ba.behavior-30` Preview and send manual case letter | Preview and send a manual letter tied directly to a case. | `op.http.hentforhåndsvisningpåfagsak` → `op.http.sendbrevpåfagsak` |
| `ba.behavior-31` Maintain manual letter recipients | Add, list, and remove manual letter recipients for a treatment. | `op.http.leggtilbrevmottaker` → `op.http.hentbrevmottakere` → `op.http.fjernbrevmottaker` |
| `ba.behavior-32` Edit decision periods and regenerate letter explanations | Modify decision-period explanations, override change date, and generate final letter explanation texts. | `op.http.hentrestutvidetvedtaksperiodemedbegrunnelser` → `op.http.oppdatervedtaksperiodestandardbegrunnelser` → `op.http.oppdatervedtaksperiodemedfritekster` → `op.http.generervedtaksperiodertilogmedførsteendringstidspunkt` → `op.http.hentrestutvidetvedtaksperiodemedbegrunnelser` → `op.http.genererbrevbegrunnelserforperiode` |
| `ba.behavior-33` Retrieve treatment log | Read audit/log entries for a treatment. | `op.http.hentloggforbehandling` |
| `ba.behavior-34` Retrieve external benefit data for BISYS | Provide BISYS with extended child benefit and small child supplement periods for a person. | `op.http.hentutvidetbarnetrygd` |
| `ba.behavior-35` Retrieve pension child benefit | Provide Pension with child-benefit case and period data for one person. | `op.http.hentbarnetrygd` |
| `ba.behavior-36` Order pension yearly export | Queue export of persons with child benefit for a Pension tax/reporting year. | `op.http.bestillpersonermedbarnetrygdforgittårpåkafka` |
| `ba.behavior-37` Production tax data export | Return Skatteetaten production person and period data for one tax year. | `op.http.finnpersonermedutvidetbarnetrygd` → `op.http.hentperiodermedutvidetbarnetrygd` |
| `ba.behavior-38` Tax test endpoint data retrieval | Return Skatteetaten test-path person and period data for one tax year. | `op.http.finnpersonermedutvidetbarnetrygdtest` → `op.http.hentperiodermedutvidetbarnetrygdformidlertidigtest` |
| `ba.behavior-39` Retrieve Infotrygd case and benefit context | Read legacy Infotrygd case, benefit, and ongoing-state information for an applicant. | `op.http.hentinfotrygdsakerforsøker` → `op.http.hentinfotrygdstønaderforsøker` → `op.http.harløpendesak` |
| `ba.behavior-40` Discover collaborators by search and organization number | Find collaborator/institution information and retrieve details by organization number. | `op.http.søksamhandlerinfofranavn` → `op.http.hentsamhandlerdatafororganisasjon` |
| `ba.behavior-41` Create and list complaint treatments for a case | Start a complaint treatment for a child-benefit case and list complaint treatments. | `op.http.opprettklage` → `op.http.hentklagebehandlinger` |
| `ba.behavior-42` Let complaint system create a revision after precheck | Let the external complaint system check and create a complaint-triggered revision on a case. | `op.http.kanoppretterevurderingklage` → `op.http.opprettrevurderingklage` |
| `ba.behavior-43` Retrieve decisions for complaint system | Provide fagsystem decisions for a case to the complaint system. | `op.http.hentvedtak` |
| `ba.behavior-44` Search external tasks | Find external task ids that can be acted on by later task workflows. | `op.http.hentoppgaver` |
| `ba.behavior-45` Assign external task | Assign a known task to a caseworker. | `op.http.hentoppgaver` → `op.http.fordeloppgave` |
| `ba.behavior-46` Reset external task assignment | Clear assignment on a known external task. | `op.http.hentoppgaver` → `op.http.tilbakestillfordelingpåoppgave` |
| `ba.behavior-47` Retrieve journaling task data | Gather task, person, minimal case, and optional journalpost context for manual journaling. | `op.http.hentdataformanuelljournalføring` |
| `ba.behavior-48` Complete external task | Close a known external task without linking a journalpost. | `op.http.hentoppgaver` → `op.http.ferdigstilloppgave` |
| `ba.behavior-49` Complete task while linking a journalpost | Link a journalpost to a case/treatment context and complete the related task. | `op.http.ferdigstilloppgaveogknyttjournalposttilbehandling` |
| `ba.behavior-50` Retrieve open extended-benefit deadlines | Report deadlines for open extended child-benefit treatments. | `op.http.hentfristerforåpneutvidetbarnetrygdbehandlinger` |
| `ba.behavior-51` Clear application task ownership | Remove `behandlesAvApplikasjon` ownership markers from selected tasks. | `op.http.fjernbehandlesavapplikasjonfor` |
| `ba.behavior-52` Inspect journalpost and retrieve documents | Read journalpost metadata and fetch documents in resource/PDF form. | `op.http.hentjournalpost` → `op.http.hentdokument` → `op.http.hentdokumentbytearray` |
| `ba.behavior-53` Journal an incoming journalpost | Journal an incoming journalpost to the correct unit/task context. | `op.http.journalførv2` |
| `ba.behavior-54` Retrieve feature toggles | Return enabled/disabled state for requested feature toggles. | `op.http.henttoggles` |
| `ba.behavior-55` Check person access | Determine whether the current caller may access a person and see the person’s discretion code. | `op.http.henttilgangogdiskresjonskode` |
| `ba.behavior-56` Queue identity event handling | Create asynchronous work for a new identity/PDL identity event. | `op.http.håndterpdlhendelse` |
| `ba.behavior-57` Queue transitional-benefit event handling | Create asynchronous work for a transitional-benefit decision event. | `op.http.håndtervedtakomovergangsstønad` |
| `ba.behavior-58` Check rate-change eligibility for one case | Determine whether a case can undergo manual rate change. | `op.http.kankjøresatsendringpåfagsak` |
| `ba.behavior-59` Queue rate change for one case | Queue rate-change processing for a single case. | `op.http.utførsatsendringitaskpåfagsak` |
| `ba.behavior-60` Queue rate change for multiple cases | Queue rate-change processing for a supplied set of cases. | `op.http.utførsatsendringitaskpåfagsaker` |
| `ba.behavior-61` Run synchronous rate change for one case | Execute rate change immediately for one eligible case. | `op.http.kankjøresatsendringpåfagsak` → `op.http.utførsatsendringsynkrontpåfagsak` |
| `ba.behavior-62` Queue rate change from identities | Discover relevant cases from supplied identities and queue rate-change tasks. | `op.http.utførsatsendringpålisteidenter` |
| `ba.behavior-63` Queue technical dismissal for long-deadline treatments | Create dismissal tasks for treatments with deadlines beyond a validation date. | `op.http.henleggbehandlingermedlangliggetid` |
| `ba.behavior-64` Identify ongoing cases without latest rate | Start background discovery of ongoing cases missing the latest rate. | `op.http.finnsakerutensistesats` |
| `ba.behavior-65` Run consistency reconciliation dry run | Queue economy consistency reconciliation without sending to the economy system. | `op.http.kjørkonsistensavstemmingutensendingtiløkonomi` |
| `ba.behavior-66` Run real consistency reconciliation | Queue economy consistency reconciliation that sends to the economy system. | `op.http.kjørkonsistensavstemming` |
| `ba.behavior-67` Retrieve internal and application statistics | Read aggregate service statistics and application counts. | `op.http.hentantallfagsakeropprettet` → `op.http.hentsøknadsstatistikkforperiode` |
| `ba.behavior-68` Retrieve treatment statistics payload | Map one treatment to a DVH treatment statistics payload. | `op.http.hentbehandlingdvh` |
| `ba.behavior-69` Retrieve case statistics payload | Map one case to a DVH case statistics payload. | `op.http.hentsakdvh` |
| `ba.behavior-70` Register statistics message as sent | Persist that an externally sent statistics message has been sent and should not be resent. | `op.http.registrersendtfrastatistikk` |
| `ba.behavior-71` Retrieve benefit statistics decisions | Map treatment ids to DVH V2 benefit-statistics decision payloads. | `op.http.hentvedtakdvhv2` |
| `ba.behavior-72` Queue unsent benefit statistics | Queue publication tasks for supplied treatments that have not already been sent. | `op.http.sendtilstønadsstatistikk` |
| `ba.behavior-73` Manually queue benefit statistics | Queue benefit-statistics publication for supplied treatments without the normal sent-state filter. | `op.http.sendtilstønadsstatistikkmanuell` |
| `ba.behavior-74` Resend manual migration statistics | Backfill benefit statistics for eligible manual migration treatments. | `op.http.ettersendmanuellmigrereringer` |
| `ba.behavior-75` Complete an administrative task list with partial success | Attempt to complete a list of tasks administratively and report failures. | `op.http.ferdigstilllistemedoppgaver` |
| `ba.behavior-76` Restart small child supplement job | Trigger manual restart logic for small child supplement processing. | `op.http.triggmanuellstartavsmåbarnstillegg` |
| `ba.behavior-77` Send payment orders administratively | Generate and send payment orders to the economy system for supplied treatments. | `op.http.lagogsendutbetalingsoppdragtiløkonomi` |
| `ba.behavior-78` Bulk corrected payment-order resend | Generate and implement corrected payment orders for a list of treatments. | `op.http.sendkorrigertutbetalingsoppdragforbehandlinger` |
| `ba.behavior-79` Single-version corrected payment-order resend | Generate and implement a corrected payment order for one treatment and version. | `op.http.sendkorrigertutbetalingsoppdragforbehandling` |
| `ba.behavior-80` Run unvalidated rate change administratively | Run simplified rate change for supplied cases without normal validation. | `op.http.kjørsatsendringfor` |
| `ba.behavior-81` Identify payments over 100 percent | Start background analysis for payments exceeding 100 percent. | `op.http.identifiserutbetalingerover100prosent` |
| `ba.behavior-82` Find payment-order issue candidates | Identify treatments with potentially incorrect payment orders. | `op.http.identifiserbehandlingersomkankrevepatching` |
| `ba.behavior-83` Check incorrect cessation dates for selected treatments | Validate payment-order cessation dates for supplied treatment ids. | `op.http.sjekkomtilkjentytelseforbehandlingharukorrektopphørsdato` |
| `ba.behavior-84` Populate support dates for one treatment | Populate support-from/support-to dates for one treatment. | `op.http.populerstønadfomtomforbehandling` |
| `ba.behavior-85` Populate support dates in bulk | Populate support end dates for multiple active treatments up to a limit. | `op.http.populerstønadfomtom` |
| `ba.behavior-86` Find cases to close | Discover cases that should be closed because they have no ongoing entitlement. | `op.http.finnfagsakersomskalavsluttes` |
| `ba.behavior-87` Update case ongoing status | Bulk update ongoing/closed status on cases according to service rules. | `op.http.oppdaterløpendestatuspåfagsaker` |
| `ba.behavior-88` Find migration duplicates with ongoing Infotrygd case | Identify open cases with multiple migration treatments and an ongoing Infotrygd case. | `op.http.finnåpnefagsakermedfleremigreringsbehandlingerogløpendesakiinfotrygd` |
| `ba.behavior-89` Find migration duplicates | Identify open cases with multiple migration treatments. | `op.http.finnåpnefagsakermedfleremigreringsbehandlinger` |
| `ba.behavior-90` Fill empty condition start dates in preprod | Mutate preprod/local test data by filling missing condition start dates from birth dates. | `op.http.settfompåtommevilkårtilfødselsdato` |

## Evidence and limitations

- Exact request/response schemas remain authoritative in `familie-ba-sak.json`; the DSL copies only business-relevant fields.
- The repository snapshot lacks build descriptors, so dependency-provided/shared controller implementations cannot always be traced beyond OpenAPI.
- Task handlers and schedules are source-inventoried even when they do not appear in OpenAPI.
- Detailed preconditions, failure branches and bindings from `full-behavior.md` and `business-behavior.md` are preserved in the DSL behaviors and evidence records.
