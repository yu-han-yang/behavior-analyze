# UtenlandskPeriodebeløpTestController

## PUT /api/test/utenlandskeperiodebeløp/{behandlingId}

- **Operation ID:** `op.http.utenlandsk-periodebelop-test-controller.endre-utenlandske-periodebelop`
- **Handler:** `UtenlandskPeriodebeløpTestController.endreUtenlandskePeriodebeløp`
- **Type:** `SYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Et ikke-produksjons testendpoint som bygger utenlandske ytelsesbeløpsperioder fra tidslinjestrenger og legger dem inn i behandlingens periodetidslinje.

### 2. Input og validering

Tar `behandlingId` og `Map<LocalDate,String>`. Dato må matche fødselsdato i aktivt persongrunnlag; String tolkes av `UtenlandskPeriodebeløpBuilder` med hardkodet valuta `EUR` og utbetalingsland `fr`. Kun aktiv ved `!prod`; krever Azure-token, men ingen rolle-/behandlingstilgang eller vanlig DTO-validering.

### 3. Felles kallkjede

Hent aktivt persongrunnlag → bygg perioder per entry → flatten/`slåSammen` → per periode `UtenlandskPeriodebeløpService.oppdater...` → `PeriodeOgBarnSkjemaService.endreSkjemaer` → beregn invers/rekursiv differanse → repository deleteAll/saveAll → synkrone abonnenter tilpasser valutakurser og resetter behandling → bygg respons.

### 4. Reelle grener

Tom map gir ingen oppdatering. Builderen kan lage flere perioder, og felles tidslinjelogikk kan splitte, erstatte eller slå sammen rader. Ingen faktisk differanse betyr ingen abonnenter. Ukjent fødselsdato/ugyldig DSL feiler under mapping før writes; senere servicefeil kan komme etter tidligere commits.

### 5. Lesing

Leser aktivt persongrunnlag, eksisterende utenlandske periodebeløp og via abonnenter valutakurser samt behandlingens vedtak/steg/tilbakekreving; responsen leser utvidet grunnlag.

### 6. Lokal persistensvirkning

Sletter/lagrer differansen i utenlandske periodebeløp og barnkoblinger. Abonnenter kan tilpasse valutakurser, slette vedtaksperioder/lokal tilbakekreving og sette steg til `BEHANDLINGSRESULTAT`.

### 7. Kall til andre tjenester

Ingen direkte ekstern klient i oppdateringskjeden; responsbygging kan bruke integrasjoner.

### 8. Asynkrone ettervirkninger

Ingen; abonnentene kjøres synkront.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med utvidet behandling. Oppdateringsservicen mangler `@Transactional`, og controlleren har ingen ytre transaksjon; repositorykall og abonnenttransaksjoner kan derfor gi delvis commit både innen ett element og mellom listeelementer. Responsfeil ruller ikke tidligere writes tilbake.

### 10. Usikkerheter

Test-DSLens komplette syntaks er builderdefinert; de lokale effektpunktene er avklart. En samlet transaksjon finnes ikke i koden.
