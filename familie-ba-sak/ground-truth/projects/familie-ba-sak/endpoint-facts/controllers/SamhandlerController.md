# SamhandlerController

## GET /api/samhandler/orgnr/{orgnr}

- **Operation ID:** `hentSamhandlerDataForOrganisasjon`
- **Handler:** `SamhandlerController.hentSamhandlerDataForOrganisasjon`
- **Type:** `SYNC_READ`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Henter TSS-samhandlerinformasjon for et organisasjonsnummer fra familie-oppdrag og sikrer at responsens `orgNummer` settes til pathverdien.

### 2. Input og validering

Tar `orgnr` som String. Controlleren er Azure-beskyttet, men har ingen eksplisitt person-/sakstilgang, rolle eller Bean Validation av organisasjonsnummerets format/lengde.

### 3. Felles kallkjede

Controller → `InstitusjonService.hentSamhandler` → `SamhandlerKlient.hentSamhandler` → cacheoppslag → GET familie-oppdrag TSS → `copy(orgNummer=pathverdi)` → suksessressurs.

### 4. Reelle grener

Cachetreff unngår eksternt kall. Ved eksternt treff overskrives eventuelt returnert orgnummer med requestverdien. `RessursException` eller `HttpClientErrorException` med 404 konverteres til `FunksjonellFeil`/HTTP 404 med melding om å kontakte NØS; andre feil kastes videre.

### 5. Lesing

Leser daglig samhandler-cache og ved miss TSS-data fra familie-oppdrag. Ingen databaseoppslag.

### 6. Lokal persistensvirkning

Ingen databasepersistens. Et vellykket resultat kan legges i den konfigurerte `dailyCache` via `@Cacheable`.

### 7. Kall til andre tjenester

GET `${FAMILIE_OPPDRAG_API_URL}/tss/orgnr/{orgNummer}` med JWT bearer.

### 8. Asynkrone ettervirkninger

Ingen kildebekreftede.

### 9. Retur, feil og transaksjonssynlighet

Returnerer `Ressurs.success(SamhandlerInfo)`; standard HTTP 200 ved suksess. Kjent not-found blir funksjonell HTTP 404, øvrige klientfeil propageres. Ingen transaksjon eller databaseendring.

### 10. Usikkerheter

Cacheimplementasjonens konkrete lagringsmedium og familie-oppdrags interne TSS-oppslag ligger utenfor den sporede koden.

## POST /api/samhandler/navn

- **Operation ID:** `søkSamhandlerinfoFraNavn`
- **Handler:** `SamhandlerController.søkSamhandlerinfoFraNavn`
- **Type:** `SYNC_READ`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Søker etter samhandlere i TSS på navn, postnummer og/eller område og samler alle eksterne resultatsider i én responsliste.

### 2. Input og validering

`SøkSamhandlerInfoRequest(navn?, postnummer?, område?)`. Minst ett felt må være ikke-null, ellers `FunksjonellFeil` med HTTP 400. Tomme strenger godtas. Navn konverteres til uppercase; postnummer og område sendes uendret. Ingen eksplisitt tilgang/rolle eller Bean Validation.

### 3. Felles kallkjede

Nullkontroll → `InstitusjonService.søkSamhandlere` → side starter på 0 → `SamhandlerKlient.søkSamhandlere` → POST familie-oppdrag → legg til `samhandlere` → øk side → gjenta mens `finnesMerInfo` → suksessressurs.

### 4. Reelle grener

Alle tre null gir umiddelbar 400. Ellers utføres minst ett kall. `finnesMerInfo=true` fortsetter med neste sidenummer; false avslutter. Tom side med false gir tom suksessliste. Ingen deduplisering av samhandlere på tvers av sider.

### 5. Lesing

Leser paginerte TSS-søkeresultater fra familie-oppdrag; ingen lokal database eller cacheannotasjon i søkemetoden.

### 6. Lokal persistensvirkning

Ingen.

### 7. Kall til andre tjenester

Én eller flere POST-er til `${FAMILIE_OPPDRAG_API_URL}/tss/navn` med navn, sidenummer, postnummer og område.

### 8. Asynkrone ettervirkninger

Ingen.

### 9. Retur, feil og transaksjonssynlighet

Returnerer `Ressurs.success(List<SamhandlerInfo>)`, normalt HTTP 200. Valideringsfeil gir HTTP 400; ekstern feil på en hvilken som helst side avbryter hele requesten og propageres, uten delvis respons. Ingen transaksjon eller lokal write.

### 10. Usikkerheter

Familie-oppdrags pagingstabilitet og maksimalt sidetall er ikke definert i dette repositoriet; løkken stoler på `finnesMerInfo`.
