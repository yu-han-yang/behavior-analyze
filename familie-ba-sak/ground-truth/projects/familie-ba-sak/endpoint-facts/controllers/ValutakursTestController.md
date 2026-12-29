# ValutakursTestController

## PUT /api/test/valutakurser/{behandlingId}

- **Operation ID:** `op.http.valutakurs-test-controller.endre-valutakurser`
- **Handler:** `ValutakursTestController.endreValutakurser`
- **Type:** `SYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Et ikke-produksjons testendpoint som bygger valutakursperioder fra tidslinjestrenger og legger dem direkte inn i behandlingens valutakurstidslinje uten ECB-oppslag.

### 2. Input og validering

Tar `behandlingId` og `Map<LocalDate,String>`. Dato må treffe fødselsdato i aktivt persongrunnlag; String tolkes av `ValutakursBuilder` med hardkodet valuta `EUR`. Kun aktiv ved `!prod`. Azure-token kreves, men ingen rolle-/behandlingstilgang, vanlig DTO-validering eller ECB-validering utføres.

### 3. Felles kallkjede

Hent aktivt persongrunnlag → bygg valutakurser per entry → flatten/`slåSammen` → per kurs `ValutakursService.oppdaterValutakurs` → `PeriodeOgBarnSkjemaService.endreSkjemaer` → differanse-delete/save → synkron reset-abonnent ved faktisk endring → bygg utvidet behandling.

### 4. Reelle grener

Tom map skriver ingenting. Builderen kan produsere flere perioder; tidslinjelogikken kan bruke invers oppdatering, splitte, erstatte eller slå sammen. Tom differanse gir ingen reset. Ukjent fødselsdato eller ugyldig DSL feiler under mapping; senere servicefeil kan oppstå etter tidligere writes.

### 5. Lesing

Leser aktivt persongrunnlag og alle eksisterende valutakurser; ved reset leses behandlingens vedtak/steg/tilbakekreving. Responsen leser komplett utvidet behandling.

### 6. Lokal persistensvirkning

Sletter/lagrer valutakursdifferansen og barnkoblinger. Reset-abonnenten kan slette vedtaksperioder/lokal tilbakekreving og sette behandlingen tilbake til `BEHANDLINGSRESULTAT`.

### 7. Kall til andre tjenester

Ingen ECB-kall og ingen direkte ekstern klient i oppdateringskjeden; responsbygging kan bruke integrasjoner.

### 8. Asynkrone ettervirkninger

Ingen; reset kjøres synkront.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med utvidet behandling. `ValutakursService.oppdaterValutakurs` og controlleren mangler samlet `@Transactional`; repositorykall og resettransaksjon kan committes delvis innen eller mellom elementer. Responsfeil ruller ikke writes tilbake.

### 10. Usikkerheter

Test-DSLens fulle syntaks er ikke gjengitt; den direkte repository-/abonnentkjeden er avklart.
