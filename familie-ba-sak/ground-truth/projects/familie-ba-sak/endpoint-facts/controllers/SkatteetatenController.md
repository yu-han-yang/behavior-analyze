# SkatteetatenController

## GET /api/skatt/personer

- **Operation ID:** `finnPersonerMedUtvidetBarnetrygd`
- **Handler:** `SkatteetatenController.finnPersonerMedUtvidetBarnetrygd`
- **Type:** `CROSS_SERVICE`
- **Status:** `NEEDS_REVIEW`

### 1. Faktisk formål

Returnerer personer som har utvidet barnetrygd i et oppgitt år. Endepunktet kan enten returnere innebygde testdata eller hente reelle data fra både lokal BA-database og Infotrygd, avhengig av feature togglen `SKATTEETATEN_API_EKTE_DATA`.

### 2. Input og validering

- Query-parameter `aar: String` er påkrevd med `@NotNull`.
- Ved testdata-grenen og den reelle tjenestegrenen konverteres `aar` til heltall med `toInt()`; ugyldig tallformat gir en konverteringsfeil.
- Ingen eksplisitt intervallvalidering av årstallet finnes i Controller eller Service.
- Controlleren er beskyttet av Azure AD-konfigurasjonen på klassen; ingen ekstra rolle- eller fagsakstilgangskontroll utføres i metoden.

### 3. Felles kallkjede

`SkatteetatenController.finnPersonerMedUtvidetBarnetrygd` → `FeatureToggleService.isEnabled(SKATTEETATEN_API_EKTE_DATA)` → enten statisk testdatasett eller `SkatteetatenService.finnPersonerMedUtvidetBarnetrygd`.

I ekte-data-grenen: cacheoppslag i `skatt_personer` → ved cache-miss `InfotrygdBarnetrygdClient.finnPersonerMedUtvidetBarnetrygd` og `FagsakRepository.finnFagsakerMedUtvidetBarnetrygdInnenfor` → sammenslåing i `SkatteetatenService`.

### 4. Reelle grener

- Toggle av: filtrerer det statiske datasettet på `sisteVedtakPaaIdent.year == aar.toInt()` og mapper treffene til `SkatteetatenPerson`.
- Toggle på: bruker den cachede/reelle tjenesten.
- Cache-treff: den annoterte servicemetoden omgås, og tidligere cachet resultat returneres.
- Cache-miss: lokale BA-treff legges først i resultatet; Infotrygd-treff med ident som allerede finnes blant BA-treffene filtreres bort, og resterende Infotrygd-treff legges til.

### 5. Lesing

- Leser feature-toggle-status.
- Ekte-data-grenen leser cache `skatt_personer`.
- Ved cache-miss leses Infotrygd over HTTP og lokal database via `FagsakRepository.finnFagsakerMedUtvidetBarnetrygdInnenfor`.
- Repository-spørringen avgrenser til utvidet barnetrygd med utbetalingsoppdrag, aktiv ident og periodeoverlapp fra 1. januar i året til 1. januar året etter, og bruker seneste endringsdato per ident.

### 6. Lokal persistensvirkning

Ingen eksplisitte databaseinnsettinger, oppdateringer eller slettinger. Cachelaget kan lagre metode-resultatet ved cache-miss; dette er ikke domenepersistens.

### 7. Kall til andre tjenester

Ved ekte-data og cache-miss utføres HTTP GET mot `${FAMILIE_BA_INFOTRYGD_API_URL}/infotrygd/barnetrygd/utvidet?aar={år}`. Testdata-grenen og cache-treff utfører ikke dette kallet.

### 8. Asynkrone ettervirkninger

Ingen Producer-, Task- eller Event-kall ble funnet i kallkjeden.

### 9. Retur, feil og transaksjonssynlighet

- Returnerer `ResponseEntity.ok(List<SkatteetatenPerson>)`.
- Tomt resultat returneres som HTTP 200 med tom liste.
- Feil ved årskonvertering, toggle-oppslag, repository/cache eller eksternt kall propageres; Infotrygd-klienten logger klientfeil og kaster dem videre innpakket som `RuntimeException`.
- Ingen eksplisitt transaksjonsgrense finnes i Controller/Service-kjeden. Resultatet kan derfor observere data fra separate lokale og eksterne lesinger uten ett felles konsistent snapshot.

### 10. Usikkerheter

- Faktisk runtime-gren kan ikke fastslås fra kildekoden alene fordi toggleverdien leveres av Unleash/Dummy-konfigurasjon.
- Cacheinnhold og eventuell utløpstid kan endre om Infotrygd og repository faktisk blir lest ved et konkret kall.

### 11. 对象状态事实

```yaml
objectStateFacts: []
observations:
- objectType: Fagsak
  instanceRole: observedFagsak
  identity:
    input: validated request business key
    binding: Fagsak.id or association key
  reason: 当前 Endpoint 只读取、校验或构造响应；没有同步提交该对象的本地状态转移
  evidence: &id001
  - path: src/main/kotlin/no/nav/familie/ba/sak/ekstern/skatteetaten/SkatteetatenController.kt
    lines: 39-59
    fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
  - path: src/main/kotlin/no/nav/familie/ba/sak/ekstern/skatteetaten/SkatteetatenService.kt
    lines: 31-51
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/fagsak/FagsakRepository.kt
    lines: 135-155
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
- objectType: TilkjentYtelse
  instanceRole: observedTilkjentYtelse
  identity:
    input: validated request business key
    binding: TilkjentYtelse.id or association key
  reason: 当前 Endpoint 只读取、校验或构造响应；没有同步提交该对象的本地状态转移
  evidence: *id001
- objectType: InfotrygdStønad
  instanceRole: observedInfotrygdStnad
  identity:
    input: validated request business key
    binding: InfotrygdStønad.id or association key
  reason: 当前 Endpoint 只读取、校验或构造响应；没有同步提交该对象的本地状态转移
  evidence: *id001
sourceVerifiedPersistence:
  summary: Ingen eksplisitte databaseinnsettinger, oppdateringer eller slettinger. Cachelaget kan lagre metode-resultatet ved cache-miss; dette er ikke domenepersistens.
  evidence: *id001
transactionFacts:
  boundary: READ_ONLY_OR_EXTERNAL_BOUNDARY
  committedBeforeHttpSuccess: false
  rollbackOnLocalFailure: false
  partialSuccessPossible: false
  detail: Ingen Producer-, Task- eller Event-kall ble funnet i kallkjeden. - Returnerer `ResponseEntity.ok(List<SkatteetatenPerson>)`. - Tomt resultat returneres som HTTP 200 med tom liste. - Feil ved årskonvertering, toggle-oppslag, repository/cache eller eksternt kall propageres; Infotrygd-klienten logger klientfeil og kaster dem videre innpakket som `RuntimeException`. - Ingen eksplisitt transaksjonsgrense finnes i Controller/Service-kjeden. Resultatet kan derfor observere data fra separate lokale og eksterne lesinger uten ett felles konsistent snapshot.
asyncContinuations: []
unresolvedPreStates: []
```

## GET /api/skatt/personer/test

- **Operation ID:** `finnPersonerMedUtvidetBarnetrygdTest`
- **Handler:** `SkatteetatenController.finnPersonerMedUtvidetBarnetrygdTest`
- **Type:** `CROSS_SERVICE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Henter reelle personer med utvidet barnetrygd for et oppgitt år fra lokal BA-database og Infotrygd. Navnet `test` innebærer ikke bruk av det statiske testdatasettet; endepunktet går direkte til den reelle servicemetoden.

### 2. Input og validering

- Query-parameter `aar: String` er påkrevd med `@NotNull`.
- Service konverterer verdien med `toInt()` uten egen format- eller intervallvalidering.
- Azure AD-beskyttelse gjelder på Controller-klassen; metoden har ingen ekstra rolle- eller tilgangskontroll.

### 3. Felles kallkjede

`SkatteetatenController.finnPersonerMedUtvidetBarnetrygdTest` → cache `skatt_personer` rundt `SkatteetatenService.finnPersonerMedUtvidetBarnetrygd` → ved cache-miss parallell/logisk innhenting via `InfotrygdBarnetrygdClient` og `FagsakRepository` → sammenslått respons.

### 4. Reelle grener

- Cache-treff returnerer det cachede resultatet uten ny lokal eller ekstern lesing.
- Cache-miss henter begge kilder, prioriterer lokal BA-post når samme ident finnes i begge kilder, og beholder Infotrygd-poster for øvrige identer.
- Ingen feature-toggle-gren brukes av dette endepunktet.

### 5. Lesing

- Leser `skatt_personer`-cache.
- Ved cache-miss leses Infotrygd og lokal fagsak-/behandling-/ytelsesinformasjon gjennom repository-spørringen for utvidet barnetrygd i årsintervallet.

### 6. Lokal persistensvirkning

Ingen domeneskriving. Metoderesultatet kan skrives til cache ved cache-miss.

### 7. Kall til andre tjenester

Ved cache-miss utføres HTTP GET mot `${FAMILIE_BA_INFOTRYGD_API_URL}/infotrygd/barnetrygd/utvidet?aar={år}`.

### 8. Asynkrone ettervirkninger

Ingen Producer-, Task- eller Event-effekt ble funnet.

### 9. Retur, feil og transaksjonssynlighet

- Returnerer HTTP 200 med en liste av `SkatteetatenPerson`.
- Ugyldig heltallsformat og feil fra cache, repository eller Infotrygd propageres; Infotrygd-klienten pakker klientfeil som `RuntimeException` etter logging.
- Ingen felles eksplisitt transaksjon omfatter lokal og ekstern lesing, så kildene kan representere ulike observasjonstidspunkt.

### 10. Usikkerheter

- Cacheinnhold og cachelevetid bestemmes av runtime-konfigurasjon og er ikke synlig i denne kallkjeden; det påvirker om effektpunktene kjøres ved et konkret kall, men ikke den kartlagte funksjonen.

## POST /api/skatt/perioder

- **Operation ID:** `hentPerioderMedUtvidetBarnetrygd`
- **Handler:** `SkatteetatenController.hentPerioderMedUtvidetBarnetrygd`
- **Type:** `CROSS_SERVICE`
- **Status:** `NEEDS_REVIEW`

### 1. Faktisk formål

Returnerer perioder med utvidet barnetrygd for forespurte personer og år. Avhengig av `SKATTEETATEN_API_EKTE_DATA` returneres enten filtrerte innebygde testdata eller et sammenslått resultat fra lokal BA-database og Infotrygd.

### 2. Input og validering

- Request body er `SkatteetatenPerioderRequest` og valideres med `@Valid`.
- Tjenesten bruker feltene `identer` og `aar`; året konverteres med `toInt()` i lokal spørring og testdatafiltrering.
- De konkrete Bean Validation-constraintene ligger i en ekstern kontraktstype og finnes ikke i prosjektets `src/`; nøyaktige krav til tom liste, identformat og år kan derfor ikke bekreftes her.
- Azure AD-beskyttelse gjelder; ingen ytterligere rolle-/tilgangskontroll finnes i metoden.

### 3. Felles kallkjede

`SkatteetatenController.hentPerioderMedUtvidetBarnetrygd` → `FeatureToggleService.isEnabled(SKATTEETATEN_API_EKTE_DATA)` → enten statisk testdatafiltrering eller `SkatteetatenService.finnPerioderMedUtvidetBarnetrygd`.

Ekte-data-grenen: `distinct()` på identer → `FagsakRepository.finnPerioderMedUtvidetBarnetrygdForPersoner` og `InfotrygdBarnetrygdClient.finnPerioderMedUtvidetBarnetrygd` → per ident kombineres kildenes perioder → perioder grupperes på delingsprosent og sammenhengende/overlappende perioder slås sammen.

### 4. Reelle grener

- Toggle av: statiske poster filtreres på forespurt år og ident.
- Toggle på: duplikate identer fjernes før behandling. For hver ident brukes første match fra hver kilde; perioder fra begge kilder kombineres.
- Personer uten perioder utelates fra responsen.
- `sisteVedtakPaaIdent` velges fra BA når BA har treff, ellers fra Infotrygd.
- Delingsprosent mappes fra `100` til `_0`, `50` til `_50`, ellers `usikker`.
- Perioder med samme delingsprosent sorteres og slås sammen ved overlapp eller direkte sammenheng. En åpen foregående periode regnes som sammenhengende; sammenslått slutt settes til neste periodes slutt.
- En beregnet filtrering til aktiv/seneste iverksatt behandling opprettes i lokalmetoden, men variabelen brukes ikke videre; mappingen foldes over repository-resultatet som opprinnelig ble hentet.

### 5. Lesing

- Leser feature-toggle-status.
- Ekte-data-grenen leser lokale perioder via native repository-spørring, avgrenset til forespurte identer, utvidet ytelse, års-overlapp, utbetalingsoppdrag og seneste `TilkjentYtelse`-id per person.
- Leser samtidig/logisk etterfølgende perioder fra Infotrygd over HTTP.
- Repository-spørringen har ingen synlig `ORDER BY`; lokal folding overskriver `sisteVedtakPaaIdent` for hver rad.

### 6. Lokal persistensvirkning

Ingen lokal innsetting, oppdatering eller sletting.

### 7. Kall til andre tjenester

I ekte-data-grenen utføres HTTP POST mot `${FAMILIE_BA_INFOTRYGD_API_URL}/infotrygd/barnetrygd/utvidet/skatteetaten/perioder` med `SkatteetatenPerioderRequest(identer, aar)`. Testdata-grenen gjør ikke eksternt kall.

### 8. Asynkrone ettervirkninger

Ingen Producer-, Task- eller Event-effekt ble funnet. Det eksterne kallet inngår synkront i responsbyggingen.

### 9. Retur, feil og transaksjonssynlighet

- Returnerer HTTP 200 med `List<SkatteetatenPerioderResponse>`.
- Tomt eller ikke-matchende grunnlag gir tom liste.
- Valideringsfeil håndteres av Spring før metodekjøring. Årskonverteringsfeil og feil fra toggle, repository eller Infotrygd propageres; Infotrygd-klienten logger og pakker klientfeil som `RuntimeException`.
- Ingen eksplisitt felles transaksjon dekker lokal database og Infotrygd. Responsen kan kombinere kilder lest på ulike tidspunkt.

### 10. Usikkerheter

- Runtimeverdien til feature togglen kan ikke fastslås fra kildekoden, så det kan ikke avgjøres om et konkret kall bruker testdata eller ekte kilder.
- Eksakte `@Valid`-regler på den eksterne requesttypen er ikke tilgjengelige i prosjektets kildekode.
- Ved flere lokale rader for samme ident er valgt `sisteVedtakPaaIdent` avhengig av uspesifisert repository-rekkefølge.
- Oppførselen til native `IN`-spørring ved tom identliste er avhengig av persistence-/databaseintegrasjonen og er ikke eksplisitt håndtert i koden.

### 11. 对象状态事实

```yaml
objectStateFacts: []
observations:
- objectType: Personident
  instanceRole: observedPersonident
  identity:
    input: validated request business key
    binding: Personident.id or association key
  reason: 当前 Endpoint 只读取、校验或构造响应；没有同步提交该对象的本地状态转移
  evidence: &id001
  - path: src/main/kotlin/no/nav/familie/ba/sak/ekstern/skatteetaten/SkatteetatenController.kt
    lines: 75-95
    fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
  - path: src/main/kotlin/no/nav/familie/ba/sak/ekstern/skatteetaten/SkatteetatenService.kt
    lines: 47-67
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
- objectType: Fagsak
  instanceRole: observedFagsak
  identity:
    input: validated request business key
    binding: Fagsak.id or association key
  reason: 当前 Endpoint 只读取、校验或构造响应；没有同步提交该对象的本地状态转移
  evidence: *id001
- objectType: TilkjentYtelse
  instanceRole: observedTilkjentYtelse
  identity:
    input: validated request business key
    binding: TilkjentYtelse.id or association key
  reason: 当前 Endpoint 只读取、校验或构造响应；没有同步提交该对象的本地状态转移
  evidence: *id001
- objectType: InfotrygdStønad
  instanceRole: observedInfotrygdStnad
  identity:
    input: validated request business key
    binding: InfotrygdStønad.id or association key
  reason: 当前 Endpoint 只读取、校验或构造响应；没有同步提交该对象的本地状态转移
  evidence: *id001
sourceVerifiedPersistence:
  summary: Ingen lokal innsetting, oppdatering eller sletting.
  evidence: *id001
transactionFacts:
  boundary: READ_ONLY_OR_EXTERNAL_BOUNDARY
  committedBeforeHttpSuccess: false
  rollbackOnLocalFailure: false
  partialSuccessPossible: false
  detail: Ingen Producer-, Task- eller Event-effekt ble funnet. Det eksterne kallet inngår synkront i responsbyggingen. - Returnerer HTTP 200 med `List<SkatteetatenPerioderResponse>`. - Tomt eller ikke-matchende grunnlag gir tom liste. - Valideringsfeil håndteres av Spring før metodekjøring. Årskonverteringsfeil og feil fra toggle, repository eller Infotrygd propageres; Infotrygd-klienten logger og pakker klientfeil som `RuntimeException`. - Ingen eksplisitt felles transaksjon dekker lokal database og Infotrygd. Responsen kan kombinere kilder lest på ulike tidspunkt.
asyncContinuations: []
unresolvedPreStates: []
```

## POST /api/skatt/perioder/test

- **Operation ID:** `hentPerioderMedUtvidetBarnetrygdForMidlertidigTest`
- **Handler:** `SkatteetatenController.hentPerioderMedUtvidetBarnetrygdForMidlertidigTest`
- **Type:** `CROSS_SERVICE`
- **Status:** `NEEDS_REVIEW`

### 1. Faktisk formål

Henter reelle perioder med utvidet barnetrygd fra lokal BA-database og Infotrygd for forespurte personer og år. Metoden omgår feature togglen; suffikset `test` betyr ikke at statiske testdata brukes.

### 2. Input og validering

- Request body er ekstern `SkatteetatenPerioderRequest`, annotert med `@Valid`.
- `identer` og `aar` brukes av tjenesten; lokalt konverteres år med `toInt()`.
- De konkrete constraintene på kontraktstypen ligger utenfor prosjektets `src/` og kan ikke verifiseres fra denne koden.
- Azure AD gjelder på klassen; metoden har ingen ekstra rolle-/tilgangskontroll.

### 3. Felles kallkjede

`SkatteetatenController.hentPerioderMedUtvidetBarnetrygdForMidlertidigTest` → `SkatteetatenService.finnPerioderMedUtvidetBarnetrygd` → deduplisering av identer → lokal repository-lesing og Infotrygd POST → kombinasjon per ident → gruppering og sammenslåing av perioder.

### 4. Reelle grener

- Duplikate identer fjernes.
- For hver ident tas første kildepost fra henholdsvis BA og Infotrygd; periodene kombineres, mens siste vedtaksdato foretrekker BA når den finnes.
- Ident uten perioder tas ikke med i responsen.
- Delingsprosent `100` blir `_0`, `50` blir `_50`, øvrige verdier blir `usikker`.
- Overlappende eller direkte tilstøtende perioder med samme delingsprosent slås sammen.
- Koden beregner et sett perioder begrenset til aktiv/seneste iverksatt behandling, men bruker ikke dette settet i den etterfølgende foldingen.

### 5. Lesing

- Leser lokale ytelsesperioder via `FagsakRepository.finnPerioderMedUtvidetBarnetrygdForPersoner` med ident- og årsavgrensning.
- Leser perioder fra Infotrygd.
- Den lokale spørringen mangler eksplisitt sortering, samtidig som foldingen overskriver siste vedtaksdato per ident.

### 6. Lokal persistensvirkning

Ingen lokal skriving eller sletting.

### 7. Kall til andre tjenester

Utfører HTTP POST mot `${FAMILIE_BA_INFOTRYGD_API_URL}/infotrygd/barnetrygd/utvidet/skatteetaten/perioder` med identene og året fra requesten.

### 8. Asynkrone ettervirkninger

Ingen Producer-, Task- eller Event-effekt ble funnet; eksternt kall er en del av den synkrone kjeden.

### 9. Retur, feil og transaksjonssynlighet

- Returnerer HTTP 200 med liste av perioderesponser; ingen treff gir tom liste.
- Spring avviser eventuelle Bean Validation-brudd før handleren. Konverterings-, repository- og klientfeil propageres, med Infotrygd-klientfeil logget og pakket i `RuntimeException`.
- Ingen eksplisitt transaksjon omfatter både lokal og ekstern lesing; et felles konsistent snapshot er ikke garantert.

### 10. Usikkerheter

- Eksakte valideringsregler for den eksterne requesttypen er ikke synlige i prosjektets `src/`.
- Den endelige lokale `sisteVedtakPaaIdent` ved flere rader avhenger av en repository-rekkefølge som ikke er spesifisert.
- Tom identliste sendes videre til både native repository-spørring og Infotrygd; konkret database-/klientoppførsel er ikke avklart i denne kildekoden.
