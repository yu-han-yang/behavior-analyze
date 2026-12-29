# KompetanseTestController

## PUT /api/test/kompetanser/{behandlingId}

- **Operation ID:** `op.http.kompetanse-test-controller.endre-kompetanser`
- **Handler:** `KompetanseTestController.endreKompetanser`
- **Type:** `SYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Et ikke-produksjons testendpoint som bygger kompetanseperioder fra tidslinjestrenger og legger dem sekvensielt inn i behandlingens kompetansetidslinje.

### 2. Input og validering

Tar `behandlingId` og `Map<LocalDate,String>`; datoen må matche fødselsdatoen til en person i aktivt persongrunnlag, og String må kunne tolkes av `KompetanseBuilder`. Kun aktiv under `!prod`. Azure-token kreves, men ingen rolle-/behandlingstilgang eller vanlig REST-DTO-validering utføres.

### 3. Felles kallkjede

Hent aktivt persongrunnlag → map hver entry til byggede kompetanser → flatten og `slåSammen` → per kompetanse `KompetanseService.oppdaterKompetanse` (`@Transactional`) → `PeriodeOgBarnSkjemaService.endreSkjemaer` → differanse-delete/save → synkrone abonnenter tilpasser utenlandske periodebeløp og resetter behandling ved reell endring → bygg respons.

### 4. Reelle grener

Tom map gir ingen oppdatering. Builderen kan produsere flere perioder per person, og normalisering kan splitte, erstatte eller slå sammen eksisterende rader. Tom differanse gir ingen abonnentkjede/reset. Første ukjente fødselsdato eller ugyldige tidslinje avbryter mappingen før servicekall; feil i en senere serviceoppdatering skjer etter at tidligere oppdateringer kan være committet.

### 5. Lesing

Leser aktivt persongrunnlag og eksisterende kompetanser. Ved endring leser abonnentene utenlandske periodebeløp og behandlingens vedtak/steg/tilbakekreving; responsen leser utvidet behandling.

### 6. Lokal persistensvirkning

Sletter/lagrer kompetansedifferansen og barnkoblinger. Synkrone abonnenter kan tilpasse utenlandske periodebeløp, slette vedtaksperioder/lokal tilbakekreving og sette behandlingen tilbake til `BEHANDLINGSRESULTAT`.

### 7. Kall til andre tjenester

Ingen direkte eksterne kall i testcontrolleren eller kompetanseoppdateringen; responsbygging kan bruke integrasjoner.

### 8. Asynkrone ettervirkninger

Ingen task/event/producer; abonnentene kjøres synkront.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med utvidet behandling. Hver kompetanseoppdatering og dens abonnenter er atomisk i sin servicetransaksjon, men controllerløkken mangler ytre transaksjon. Tidligere elementer består hvis et senere feiler; responsfeil ruller ikke writes tilbake.

### 10. Usikkerheter

Den kompakte test-DSLens fulle syntaks er definert i builderverktøyet; faktisk repository- og abonnenteffekt er avklart.
