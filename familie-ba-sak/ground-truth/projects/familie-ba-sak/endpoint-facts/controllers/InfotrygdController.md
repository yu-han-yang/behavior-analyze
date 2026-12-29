# InfotrygdController

## POST /api/infotrygd/har-lopende-sak

- **Operation ID:** `harLøpendeSak`
- **Handler:** `InfotrygdController.harLøpendeSak`
- **Type:** `CROSS_SERVICE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Sjekker direkte i Infotrygd om personen i requesten har løpende barnetrygd, og returnerer kun det boolske resultatet innpakket i API-ets ressursformat.

### 2. Input og validering

- Request body deserialiseres til lokal `Personident` med ett ikke-null Kotlin-felt, `ident: String`.
- Det finnes ingen `@Valid`, fødselsnummerkontroll eller eksplisitt kontroll av tom streng i denne kallkjeden.
- Controlleren krever Azure AD-token via `@ProtectedWithClaims`; metoden utfører ingen egen rolle-, person- eller fagsakstilgangskontroll.

### 3. Felles kallkjede

`InfotrygdController.harLøpendeSak` → `InfotrygdBarnetrygdClient.harLøpendeSakIInfotrygd(listOf(personIdent.ident))` → `AbstractRestClient.postForEntity` mot Infotrygd.

Requesten til Infotrygd er `InfotrygdSøkRequest`, med innsendt ident som eneste søkerident og tom liste over barns identer.

### 4. Reelle grener

- Infotrygd-svaret `harLøpendeBarnetrygd` er enten `true` eller `false` og kopieres uendret til `RestLøpendeSak`.
- Ved exception logger klienten detaljert til secure logg og en generell advarsel til ordinær logg før samme exception kastes videre.
- Det finnes ingen maskeringsgren ved manglende persontilgang for dette endepunktet.

### 5. Lesing

Ingen lokal database leses. Resultatet leses fra Infotrygd.

### 6. Lokal persistensvirkning

Ingen lokal database-, cache- eller domeneskriving ble funnet.

### 7. Kall til andre tjenester

Utfører HTTP POST til `${FAMILIE_BA_INFOTRYGD_API_URL}/infotrygd/barnetrygd/lopende-barnetrygd` med søkeridenten og tom barneliste.

### 8. Asynkrone ettervirkninger

Ingen Producer-, Task- eller Event-effekt ble funnet.

### 9. Retur, feil og transaksjonssynlighet

- Returnerer HTTP 200 med `Ressurs.success(RestLøpendeSak(boolean))` ved vellykket Infotrygd-kall.
- Deserialiseringsfeil skjer før handleren. Infotrygd-/HTTP-feil propageres etter logging; klientmetoden pakker dem ikke om.
- Ingen eksplisitt transaksjon finnes, og det utføres ingen lokal skriving.

### 10. Usikkerheter

Ingen kildekodeusikkerhet som endrer den kartlagte kontrollflyten ble funnet. Om Infotrygd anser en syntaktisk uvanlig ident som gyldig avgjøres av den eksterne tjenesten.

### 11. 对象状态事实

```yaml
objectStateFacts: []
observations:
- objectType: InfotrygdSak
  instanceRole: observedInfotrygdSak
  identity:
    input: validated request business key
    binding: InfotrygdSak.id or association key
  reason: 当前 Endpoint 只读取、校验或构造响应；没有同步提交该对象的本地状态转移
  evidence: &id001
  - path: src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/infotrygd/InfotrygdController.kt
    lines: 45-65
    fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
  - path: src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/infotrygd/InfotrygdBarnetrygdClient.kt
    lines: 35-55
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
sourceVerifiedPersistence:
  summary: Ingen lokal database-, cache- eller domeneskriving ble funnet.
  evidence: *id001
transactionFacts:
  boundary: READ_ONLY_OR_EXTERNAL_BOUNDARY
  committedBeforeHttpSuccess: false
  rollbackOnLocalFailure: false
  partialSuccessPossible: false
  detail: Ingen Producer-, Task- eller Event-effekt ble funnet. - Returnerer HTTP 200 med `Ressurs.success(RestLøpendeSak(boolean))` ved vellykket Infotrygd-kall. - Deserialiseringsfeil skjer før handleren. Infotrygd-/HTTP-feil propageres etter logging; klientmetoden pakker dem ikke om. - Ingen eksplisitt transaksjon finnes, og det utføres ingen lokal skriving.
asyncContinuations: []
unresolvedPreStates: []
```

## POST /api/infotrygd/hent-infotrygdsaker-for-soker

- **Operation ID:** `hentInfotrygdsakerForSøker`
- **Handler:** `InfotrygdController.hentInfotrygdsakerForSøker`
- **Type:** `CROSS_SERVICE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Henter søkerens barnetrygdsaker fra Infotrygd når innlogget kontekst har persontilgang. Ved manglende tilgang skjules sakene, og responsen inneholder i stedet adressebeskyttelsesgrad og `harTilgang=false`.

### 2. Input og validering

- Request body er lokal `Personident(ident: String)` uten `@Valid` eller eksplisitt format-/tomstrengvalidering.
- Azure AD-token kreves på Controller-klassen.
- Personen slås opp som aktør og kontrolleres gjennom familie-integrasjoners persontilgang før Infotrygd-sakene eventuelt hentes.

### 3. Felles kallkjede

`InfotrygdController.hentInfotrygdsakerForSøker` → `PersonidentService.hentAktør` → lokale ident-/aktørrepositories, eventuelt `PdlIdentRestClient.hentIdenter` → `InfotrygdService.hentMaskertRestInfotrygdsakerVedManglendeTilgang` → `FamilieIntegrasjonerTilgangskontrollService`.

Ved tilgang: `InfotrygdService.hentInfotrygdsakerForSøker` → `aktør.aktivFødselsnummer()` → `InfotrygdBarnetrygdClient.hentSaker`.

Ved avslag: `SystemOnlyPdlRestClient.hentAdressebeskyttelse` → maskert `RestInfotrygdsaker`.

### 4. Reelle grener

- Finnes innsendt ident lokalt, brukes tilknyttet aktør. Hvis ikke forsøkes lokal aktør-ID, deretter PDL-identoppslag; en manglende lokal aktør konstrueres med `lagre=false`.
- Hvis aktøren ikke har en aktiv ident, kastes `Feil` før tilgangs- og Infotrygd-kall.
- I systemkontekst gir tilgangsklienten automatisk tilgang uten fjernkall. Ellers brukes saksbehandlercache og ved cache-miss familie-integrasjoner.
- Manglende tilgang: Infotrygd kalles ikke; systemautorisert PDL-oppslag henter adressebeskyttelse, og responsen får tom saksliste og `harTilgang=false`.
- Tilgang: kun aktørens aktive fødselsnummer sendes som søkerident til Infotrygd; barnelisten er tom.

### 5. Lesing

- Leser `PersonidentRepository` og `AktørIdRepository`; ved manglende lokalt treff leses identinformasjon fra PDL, eventuelt fra korttids-cache.
- Leser saksbehandlers tilgangscache og eventuelt familie-integrasjoner.
- Ved tilgang leses Infotrygd-saker. Ved avslag leses adressebeskyttelse fra PDL, eventuelt fra korttids-cache.

### 6. Lokal persistensvirkning

Ingen eksplisitt domeneskriving. `hentAktør` kaller identoppretting med `lagre=false` når lokal mapping mangler; ingen repository-`save` utføres i denne flyten. Tilgangs- og PDL-resultater kan legges i cache.

### 7. Kall til andre tjenester

- PDL GraphQL `/graphql` for identoppslag dersom identen ikke kan løses lokalt/cachet.
- Familie-integrasjoner `tilgang/v2/personer` ved ikke-systemkontekst og cache-miss.
- PDL GraphQL med client credentials for adressebeskyttelse ved tilgangsavslag og cache-miss.
- Infotrygd POST `${FAMILIE_BA_INFOTRYGD_API_URL}/infotrygd/barnetrygd/saker` ved tilgang.

### 8. Asynkrone ettervirkninger

Ingen Producer-, Task- eller Event-effekt ble funnet.

### 9. Retur, feil og transaksjonssynlighet

- Returnerer HTTP 200 med `Ressurs.success(RestInfotrygdsaker)` både ved tilgang og ved maskert tilgangsavslag.
- Ved tilgang inneholder `saker` Infotrygd-responsens `bruker`; ved avslag er listen tom, med gradering og `harTilgang=false`.
- Feil fra identoppslag, PDL eller tilgangskontroll propageres. Feil ved henting av Infotrygd-saker logges og kastes som `Feil` med HTTP-status `INTERNAL_SERVER_ERROR` og frontendmelding.
- Ingen eksplisitt transaksjon samler lokale repository-lesinger og eksterne kall; de kan observere ulike tidspunkt.

### 10. Usikkerheter

Ingen uavklart kildekodegren ble funnet. Cachetreff avgjør hvilke eksterne lesinger som fysisk utføres ved et konkret kall, men begge veier er kildekodesporet.

### 11. 对象状态事实

```yaml
objectStateFacts: []
observations:
- objectType: Aktør
  instanceRole: observedAktr
  identity:
    input: validated request business key
    binding: Aktør.id or association key
  reason: 当前 Endpoint 只读取、校验或构造响应；没有同步提交该对象的本地状态转移
  evidence: &id001
  - path: src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/infotrygd/InfotrygdController.kt
    lines: 27-47
    fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/personident/PersonidentService.kt
    lines: 76-96
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/pdl/PdlIdentRestClient.kt
    lines: 32-52
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/infotrygd/InfotrygdService.kt
    lines: 22-42
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/infotrygd/InfotrygdService.kt
    lines: 18-38
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/infotrygd/InfotrygdBarnetrygdClient.kt
    lines: 61-81
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
- objectType: Personident
  instanceRole: observedPersonident
  identity:
    input: validated request business key
    binding: Personident.id or association key
  reason: 当前 Endpoint 只读取、校验或构造响应；没有同步提交该对象的本地状态转移
  evidence: *id001
- objectType: InfotrygdSak
  instanceRole: observedInfotrygdSak
  identity:
    input: validated request business key
    binding: InfotrygdSak.id or association key
  reason: 当前 Endpoint 只读取、校验或构造响应；没有同步提交该对象的本地状态转移
  evidence: *id001
sourceVerifiedPersistence:
  summary: Ingen eksplisitt domeneskriving. `hentAktør` kaller identoppretting med `lagre=false` når lokal mapping mangler; ingen repository-`save` utføres i denne flyten. Tilgangs- og PDL-resultater kan legges i cache.
  evidence: *id001
transactionFacts:
  boundary: READ_ONLY_OR_EXTERNAL_BOUNDARY
  committedBeforeHttpSuccess: false
  rollbackOnLocalFailure: false
  partialSuccessPossible: false
  detail: Ingen Producer-, Task- eller Event-effekt ble funnet. - Returnerer HTTP 200 med `Ressurs.success(RestInfotrygdsaker)` både ved tilgang og ved maskert tilgangsavslag. - Ved tilgang inneholder `saker` Infotrygd-responsens `bruker`; ved avslag er listen tom, med gradering og `harTilgang=false`. - Feil fra identoppslag, PDL eller tilgangskontroll propageres. Feil ved henting av Infotrygd-saker logges og kastes som `Feil` med HTTP-status `INTERNAL_SERVER_ERROR` og frontendmelding. - Ingen eksplisitt transaksjon samler lokale repository-lesinger og eksterne kall; de kan observere ulike tidspunkt.
asyncContinuations: []
unresolvedPreStates: []
```

## POST /api/infotrygd/hent-infotrygdstonader-for-soker

- **Operation ID:** `hentInfotrygdstønaderForSøker`
- **Handler:** `InfotrygdController.hentInfotrygdstønaderForSøker`
- **Type:** `CROSS_SERVICE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Henter søkerens barnetrygdstønader fra Infotrygd for alle folkeregisteridenter knyttet til personen når innlogget kontekst har tilgang. Ved manglende tilgang returneres en maskert respons uten stønader.

### 2. Input og validering

- Request body er `Personident(ident: String)` uten `@Valid` eller eksplisitt identformat-/tomstrengvalidering.
- Azure AD-token kreves.
- Aktøren løses først, og aktiv ident brukes til persontilgangskontroll før stønadshentingen.

### 3. Felles kallkjede

`InfotrygdController.hentInfotrygdstønaderForSøker` → `PersonidentService.hentAktør` → lokal ident-/aktørlesing, eventuelt PDL → `InfotrygdService.hentMaskertRestInfotrygdstønaderVedManglendeTilgang` → tilgangskontroll.

Ved tilgang: `InfotrygdService.hentInfotrygdstønaderForSøker(personIdent.ident)` → `PersonidentService.hentIdenter(historikk=true)` → filtrering til `FOLKEREGISTERIDENT` → `InfotrygdBarnetrygdClient.hentStønader(..., historikk=false)`.

Ved avslag: systemautorisert PDL-oppslag av adressebeskyttelse → maskert respons.

### 4. Reelle grener

- Aktør løses lokalt eller via PDL som for saksendepunktet; manglende aktiv ident gir `Feil`.
- Systemkontekst får automatisk persontilgang. Brukerkontekst bruker cache og eventuelt familie-integrasjoner.
- Manglende tilgang: stønadskallet og det ekstra historiske identoppslaget hoppes over; responsen har tom stønadsliste, gradering og `harTilgang=false`.
- Tilgang: PDL-identene filtreres til alle `FOLKEREGISTERIDENT`; disse sendes til Infotrygd med tom barneliste og query-parameter `historikk=false`.

### 5. Lesing

- Leser lokale personident-/aktørrepositories og ved behov PDL-identer.
- Leser tilgangsresultat fra cache eller familie-integrasjoner.
- Ved avslag leses adressebeskyttelse fra PDL/cache.
- Ved tilgang leses alle historiske identer fra PDL/cache og deretter stønader fra Infotrygd.

### 6. Lokal persistensvirkning

Ingen eksplisitt domeneskriving eller repository-`save`. Manglende aktørmapping bygges med `lagre=false`. PDL- og tilgangsdata kan caches.

### 7. Kall til andre tjenester

- PDL GraphQL for aktør-/identoppløsning og, ved tilgang, historiske identopplysninger.
- Familie-integrasjoner `tilgang/v2/personer` ved brukerkontekst/cache-miss.
- Systemautorisert PDL GraphQL for adressebeskyttelse ved avslag/cache-miss.
- Infotrygd POST `${FAMILIE_BA_INFOTRYGD_API_URL}/infotrygd/barnetrygd/stonad?historikk=false` ved tilgang.

### 8. Asynkrone ettervirkninger

Ingen Producer-, Task- eller Event-effekt ble funnet.

### 9. Retur, feil og transaksjonssynlighet

- Returnerer HTTP 200 med `Ressurs.success(RestInfotrygdstønader)`; ved avslag er stønadslisten tom og `harTilgang=false`.
- Feil fra lokal identlesing, PDL og tilgangskontroll propageres. Infotrygd-feil logges og kastes som `Feil` med HTTP 500 og frontendmeldingen om at henting av Infotrygd-stønader feilet.
- Ingen eksplisitt transaksjon dekker de lokale og eksterne lesingene.

### 10. Usikkerheter

Ingen uavklart kildekodegren ble funnet. Runtime-cachetilstand avgjør om enkelte eksterne oppslag utføres, men resultat- og feilgrenene er sporet.

### 11. 对象状态事实

```yaml
objectStateFacts: []
observations:
- objectType: Aktør
  instanceRole: observedAktr
  identity:
    input: validated request business key
    binding: Aktør.id or association key
  reason: 当前 Endpoint 只读取、校验或构造响应；没有同步提交该对象的本地状态转移
  evidence: &id001
  - path: src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/infotrygd/InfotrygdController.kt
    lines: 36-56
    fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/personident/PersonidentService.kt
    lines: 76-96
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/infotrygd/InfotrygdService.kt
    lines: 39-59
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/infotrygd/InfotrygdService.kt
    lines: 32-52
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/personident/PersonidentService.kt
    lines: 22-42
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/infotrygd/InfotrygdBarnetrygdClient.kt
    lines: 77-97
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
- objectType: Personident
  instanceRole: observedPersonident
  identity:
    input: validated request business key
    binding: Personident.id or association key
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
  summary: Ingen eksplisitt domeneskriving eller repository-`save`. Manglende aktørmapping bygges med `lagre=false`. PDL- og tilgangsdata kan caches.
  evidence: *id001
transactionFacts:
  boundary: READ_ONLY_OR_EXTERNAL_BOUNDARY
  committedBeforeHttpSuccess: false
  rollbackOnLocalFailure: false
  partialSuccessPossible: false
  detail: Ingen Producer-, Task- eller Event-effekt ble funnet. - Returnerer HTTP 200 med `Ressurs.success(RestInfotrygdstønader)`; ved avslag er stønadslisten tom og `harTilgang=false`. - Feil fra lokal identlesing, PDL og tilgangskontroll propageres. Infotrygd-feil logges og kastes som `Feil` med HTTP 500 og frontendmeldingen om at henting av Infotrygd-stønader feilet. - Ingen eksplisitt transaksjon dekker de lokale og eksterne lesingene.
asyncContinuations: []
unresolvedPreStates: []
```
