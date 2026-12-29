# TilkjentYtelseTestController

## PUT /api/test/tilkjentytelse/{behandlingId}

- **Operation ID:** `op.http.tilkjent-ytelse-test-controller.oppdater-endret-utebetaling-andeler`
- **Handler:** `TilkjentYtelseTestController.oppdaterEndretUtebetalingAndeler`
- **Type:** `SYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Et ikke-produksjons testendpoint som genererer tilkjent ytelse, bygger endrede utbetalingsandeler fra kompakte tidslinjestrenger og regenererer beregningen etter hver lagret endring.

### 2. Input og validering

Tar `behandlingId` og `Map<LocalDate,String>`, der dato identifiserer personens fødselsdato og String tolkes av `DeltBostedBuilder`. Bare aktiv når profilen ikke er `prod`; Azure-token kreves, men ingen rolle-/behandlingstilgang. Behandling og aktivt persongrunnlag/vilkårsvurdering må finnes, hver dato må treffe nøyaktig en person, og builderformatet må være gyldig.

### 3. Felles kallkjede

Hent behandling og aktivt persongrunnlag → `BeregningService.oppdaterBehandlingMedBeregning` → slett/generer/lagre tilkjent ytelse og varsle abonnenter → map input via `DeltBostedBuilder` → per generert endring: `EndretUtbetalingAndelRepository.saveAndFlush` → ny beregning med endringen → bygg utvidet behandling.

### 4. Reelle grener

Tom map utfører fortsatt første beregning. Én input kan bygges til flere endringsandeler. Beregningen beholder ulike tidligere endringer avhengig av automatisk/manuell behandling og om de er knyttet til andeler. Småbarnstillegg kan gi egne grener og overgangsstønadsoppslag.

### 5. Lesing

Leser behandling, aktivt person- og vilkårsgrunnlag, eksisterende endrede utbetalinger/andeler og beregningsgrunnlag; responsen leser hele utvidet behandling.

### 6. Lokal persistensvirkning

Sletter og erstatter tilkjent ytelse med andeler minst én gang, lagrer genererte endrede utbetalingsandeler, og erstatter beregningen på nytt etter hver. Beregningsabonnenter kan tilpasse avhengige EØS-skjemaer.

### 7. Kall til andre tjenester

Beregning av småbarnstillegg kan hente og lagre overgangsstønadsperioder via EF-integrasjonen. Responsbygging kan bruke øvrige integrasjoner; ingen direkte producer i controlleren.

### 8. Asynkrone ettervirkninger

Ingen eksplisitt task/event i controlleren. Synkrone beregningsabonnenter kjøres ved lagret tilkjent ytelse.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med utvidet behandling. Hver beregning er en egen `@Transactional` serviceinvokasjon, mens `saveAndFlush` av endringen committer separat; ingen ytre transaksjon dekker hele løkken. Tidligere beregninger/endringer kan derfor bestå når et senere element eller responsen feiler.

### 10. Usikkerheter

Tidslinjestrengens fulle test-DSL og alle synkrone abonnenters inputavhengige resultater er omfattende, men effektpunktene og transaksjonsgrensene er kildebekreftet.
