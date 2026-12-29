# PersonController

## GET /api/person/oppdater-registeropplysninger/{behandlingId}

- **Operation ID:** `hentOgOppdaterRegisteropplysninger`
- **Handler:** `PersonController.hentOgOppdaterRegisteropplysninger`
- **Type:** `SYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Erstatter behandlingens aktive personopplysningsgrunnlag med et nytt grunnlag bygget fra ferske registeropplysninger for samme søker og barn, fastsetter behandlende enhet på nytt og returnerer oppdatert utvidet behandling.

### 2. Input og validering

Tar `behandlingId`; krever behandlingstilgang med audit-event `ACCESS`. Aktivt persongrunnlag og behandling må finnes, og `validerBehandlingKanRedigeres` må godkjenne behandlingen. Ingen eksplisitt behandlerrolle i controlleren.

### 3. Felles kallkjede

Tilgang → `PersongrunnlagService.oppdaterRegisteropplysninger` (`@Transactional`) → les gammelt grunnlag/behandling → redigerbarhetskontroll → deaktiver gammelt og opprett nytt grunnlag → PDL/kodeverk/ev. arbeidsforhold per person → save med cascades → `ArbeidsfordelingService.fastsettBehandlendeEnhet` → synkront saksstatistikk-event → bygg utvidet behandling.

### 4. Reelle grener

Migrerings- og satsendringsbehandlinger henter enkel PDL-info; andre henter relasjoner og registerhistorikk. Søker blir `SØKER` for normal sak, ellers `BARN`. Gamle og eventuelt medbrakte barn dedupliseres. Ved automatisk behandling hentes arbeidsforhold for EØS-søker; da kan også én entydig far/medmor legges til som `ANNENPART`. Arbeidsfordeling opprettes, beholdes ved manuell overstyring, eller endres når beregnet enhet avviker.

### 5. Lesing

Leser aktivt persongrunnlag med søker/barn, behandling/fagsak og eksisterende arbeidsfordeling. Leser PDL-data, relasjoner/adressebeskyttelse, EØS-kodeverk og ved aktuelle grener arbeidsforhold og oppgavegrunnlag.

### 6. Lokal persistensvirkning

Setter gammelt grunnlag `aktiv=false`, oppretter nytt aktivt grunnlag og cascader personer, adresser, opphold, sivilstand, statsborgerskap, dødsfall og eventuelle arbeidsforhold. Kan opprette/endre arbeidsfordelingsrad og logg ved enhetsendring. Saksstatistikk-eventlistener lagrer saksmellomlagring.

### 7. Kall til andre tjenester

PDL og system-PDL, familie-integrasjoner for relasjonstilgang, EØS-kodeverk og arbeidsforhold, arbeidsfordeling/behandlende enhet og ved enhetsendring Oppgave for omfordeling. Responsbyggingen kan gjøre ytterligere lesekall som følger av utvidet behandling.

### 8. Asynkrone ettervirkninger

Ingen kildebekreftet kø/task. Spring-eventet for saksstatistikk håndteres synkront; ekstern oppgaveomfordeling skjer i request-kjeden.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med oppdatert `RestUtvidetBehandling`. Oppdateringen er transaksjonell: lokale grunnlag-, arbeidsfordeling-, logg- og statistikkwrites rulles tilbake ved feil før commit. Eksterne kall kan ikke rulles tilbake; responsen bygges etter servicetransaksjonens retur, så responsfeil kan oppstå etter lokal commit.

### 10. Usikkerheter

Ingen uavklart lokal kontrollflyt. Eksterne tjenesters konsistens og idempotens kan ikke bekreftes fra repositoriet.

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: PersonopplysningGrunnlag
  instances:
  - instanceRole: targetPersonopplysningGrunnlag
    identity:
      input: path.behandlingId through repository association
      binding: PersonopplysningGrunnlag.id or association key
    stateTransitions: []
    dataMutations:
    - field: PersonopplysningGrunnlag persisted fields
      change: Setter gammelt grunnlag `aktiv=false`, oppretter nytt aktivt grunnlag og cascader personer, adresser, opphold, sivilstand, statsborgerskap, dødsfall og eventuelle arbeidsforhold. Kan opprette/endre arbeidsfordelingsrad og logg ved enhetsendring. Saksstatistikk-eventlistener lagrer saksmellomlagring.
      reasonNotState: 源码未证明这些字段构成独立有限业务状态维度
    observations: []
observations: null
sourceVerifiedPersistence:
  summary: Setter gammelt grunnlag `aktiv=false`, oppretter nytt aktivt grunnlag og cascader personer, adresser, opphold, sivilstand, statsborgerskap, dødsfall og eventuelle arbeidsforhold. Kan opprette/endre arbeidsfordelingsrad og logg ved enhetsendring. Saksstatistikk-eventlistener lagrer saksmellomlagring.
  evidence:
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/grunnlag/personopplysninger/PersonController.kt
    lines: 77-97
    fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/grunnlag/personopplysninger/PersongrunnlagService.kt
    lines: 106-126
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/arbeidsfordeling/ArbeidsfordelingService.kt
    lines: 65-85
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
transactionFacts:
  boundary: LOCAL_TRANSACTION
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: true
  partialSuccessPossible: true
  detail: 'Ingen kildebekreftet kø/task. Spring-eventet for saksstatistikk håndteres synkront; ekstern oppgaveomfordeling skjer i request-kjeden. HTTP 200 med oppdatert `RestUtvidetBehandling`. Oppdateringen er transaksjonell: lokale grunnlag-, arbeidsfordeling-, logg- og statistikkwrites rulles tilbake ved feil før commit. Eksterne kall kan ikke rulles tilbake; responsen bygges etter servicetransaksjonens retur, så responsfeil kan oppstå etter lokal commit.'
asyncContinuations: []
unresolvedPreStates: []
```

## GET /api/person

- **Operation ID:** `hentPerson`
- **Handler:** `PersonController.hentPerson`
- **Type:** `SYNC_READ`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Returnerer detaljert personinformasjon med relasjoner og registeropplysninger, eller en maskert minimumsrespons når saksbehandleren mangler tilgang.

### 2. Input og validering

Krever header `personIdent`. Et valgfritt GET-request-body `PersonIdent?` bindes, men brukes ikke. Ingen eksplisitt `TilgangService`-validering eller rolle; tilgang avgjøres av maskeringstjenesten. Identen må kunne løses til en aktør med aktiv ident.

### 3. Felles kallkjede

`PersonidentService.hentAktør` → `FamilieIntegrasjonerTilgangskontrollService.hentMaskertPersonInfoVedManglendeTilgang` → enten system-PDL-adressebeskyttelse/maskert DTO eller `PersonopplysningerService.hentPersoninfoMedRelasjonerOgRegisterinformasjon` → relasjonstilgang og PDL-oppslag → REST-mapping.

### 4. Reelle grener

Manglende tilgang returnerer bare ident, adressebeskyttelsesgradering og `harTilgang=false`. Ved tilgang hentes full info; utilgjengelige relasjoner flyttes til maskert relasjonsliste med gradering, og relasjoner som PDL oppgir ikke kan behandles i fagsystemet, ignoreres. Tilgjengelige relasjoner berikes med enkel PDL-info.

### 5. Lesing

Leser lokal personident/aktør hvis den finnes, ellers identdata fra PDL. Full gren leser person, registerinformasjon og forelder/barn-relasjoner; maskert gren leser adressebeskyttelse som systembruker.

### 6. Lokal persistensvirkning

Ingen tilsiktet skriving; aktøroppslag bruker `lagre=false` for nye identdata.

### 7. Kall til andre tjenester

PDL for ident/person/relasjoner, familie-integrasjonens tilgangstjeneste per hovedperson og relasjonsidenter, og system-PDL for maskert adressebeskyttelse.

### 8. Asynkrone ettervirkninger

Ingen.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med `Ressurs.success(RestPersonInfo)`. Ident-, tilgangs- og PDL-feil propageres, bortsett fra relasjoner som eksplisitt ignoreres ved `PdlPersonKanIkkeBehandlesIFagsystem`. Ingen lokal transaksjon eller write.

### 10. Usikkerheter

Det ubrukte request-body-feltet påvirker ikke kildebanen; ekstern tilgangspolicy ligger utenfor repositoriet.

## GET /api/person/adresse

- **Operation ID:** `hentPersonAdresse`
- **Handler:** `PersonController.hentPersonAdresse`
- **Type:** `SYNC_READ`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Returnerer personens navn og adresseinformasjon, eller maskert minimumsinformasjon ved manglende tilgang.

### 2. Input og validering

Krever header `personIdent`. Ingen eksplisitt rolle eller `TilgangService`; maskeringstjenesten sjekker tilgang. Identen må kunne løses med aktiv personident.

### 3. Felles kallkjede

Aktøroppslag → tilgang/maskering → ved tilgang `PersonopplysningerService.hentPersoninfoNavnOgAdresse` → PDL-query `NAVN_OG_ADRESSE` → adresse-REST-mapping.

### 4. Reelle grener

Uten tilgang returneres maskert DTO med adressebeskyttelsesgradering; med tilgang returneres navn/adresse. Ingen relasjonsberikelse utføres.

### 5. Lesing

Leser lokal aktør/ident og eksternt tilgangsresultat; deretter system-PDL for maskering eller ordinær PDL for navn/adresse.

### 6. Lokal persistensvirkning

Ingen tilsiktet skriving.

### 7. Kall til andre tjenester

Familie-integrasjoner tilgang, PDL og ved maskering system-PDL.

### 8. Asynkrone ettervirkninger

Ingen.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med suksessressurs. Klient- og identfeil propageres. Ingen transaksjon eller lokal write.

### 10. Usikkerheter

Ingen uavklart lokal gren.

## GET /api/person/enkel

- **Operation ID:** `hentPersonEnkel`
- **Handler:** `PersonController.hentPersonEnkel`
- **Type:** `SYNC_READ`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Returnerer enkel PDL-personinformasjon, eller maskert minimumsinformasjon når tilgang mangler.

### 2. Input og validering

Krever header `personIdent`. Valgfri GET-body `PersonIdent?` ignoreres. Ingen eksplisitt rolle eller `TilgangService`; tilgang sjekkes av maskeringstjenesten. Aktiv ident kreves.

### 3. Felles kallkjede

Aktøroppslag → tilgang/maskering → ved tilgang `PersonopplysningerService.hentPersoninfoEnkel` → PDL-query `ENKEL` → generell `RestPersonInfo`-mapping.

### 4. Reelle grener

Manglende tilgang gir maskert DTO med systemlest adressebeskyttelse; tilgang gir enkel PDL-respons. Ingen relasjonstilgang eller relasjonsberikelse kjøres.

### 5. Lesing

Leser aktør/ident, tilgang og enten enkel PDL-person eller system-PDL-adressebeskyttelse.

### 6. Lokal persistensvirkning

Ingen tilsiktet skriving.

### 7. Kall til andre tjenester

Familie-integrasjoner tilgang, PDL og eventuelt system-PDL.

### 8. Asynkrone ettervirkninger

Ingen.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med suksessressurs; ident-/klientfeil propageres. Ingen lokal transaksjon eller write.

### 10. Usikkerheter

Det ubrukte request-body-feltet har ingen kildebekreftet effekt.

## POST /api/person/registrer-manuell-dodsfall/{behandlingId}

- **Operation ID:** `registrerManuellDødsfallPåPerson`
- **Handler:** `PersonController.registrerManuellDødsfallPåPerson`
- **Type:** `SYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Registrerer en manuell dødsfallsdato på én person i behandlingens aktive persongrunnlag, avkorter senere sluttdatoer i personens vilkårsresultater og logger begrunnelsen.

### 2. Input og validering

`behandlingId` og `RestManuellDødsfall(dødsfallDato, personIdent, begrunnelse)`. Krever behandlingstilgang med event `ACCESS`, men ingen eksplisitt rolle eller redigerbarhetskontroll. Aktivt persongrunnlag må finnes; identen må tilhøre nøyaktig én person der. Personen kan ikke allerede være død, og datoen kan ikke være før fødselsdato. Ingen Bean Validation på begrunnelsen.

### 3. Felles kallkjede

Tilgang → `PersongrunnlagService.registrerManuellDødsfallPåPerson` (`@Transactional`) → aktivt grunnlag → aktøroppslag/eierskapskontroll → dødsfallsvalidering → sett cascade-entitet `Dødsfall` → `VilkårsvurderingService.oppdaterVilkårVedDødsfall` → `LoggService.loggManueltRegistrertDødsfallDato` → bygg utvidet behandling.

### 4. Reelle grener

Manglende person i grunnlaget gir `Feil`; eksisterende dødsfall eller dato før fødsel gir `FunksjonellFeil`. For vilkårsresultater endres bare rader med ikke-null `periodeTom` som ligger etter dødsfallsdato; åpne perioder (`null`) endres ikke. Alle andre vilkårsperioder beholdes.

### 5. Lesing

Leser aktivt persongrunnlag/personer, ident/aktør og aktiv vilkårsvurdering/personresultat. Responsen leser hele utvidet behandling.

### 6. Lokal persistensvirkning

JPA dirty checking/cascade oppretter `po_doedsfall`, oppdaterer berørte vilkårsresultaters `periodeTom` og lagrer en loggrad med type `MANUELL_DØDSFALL_DATO_REGISTRERT`, rolle og begrunnelse.

### 7. Kall til andre tjenester

Tilgang kan bruke familie-integrasjoner; PDL kan brukes dersom personidenten ikke finnes lokalt. Selve dødsfalls-/vilkårsoppdateringen har ingen ekstern write. Responsbygging kan gjøre eksterne lesekall.

### 8. Asynkrone ettervirkninger

Ingen kildebekreftede eventer, tasks eller produsenter.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med utvidet behandling. Service-metoden er transaksjonell, så dødsfall, vilkårsendringer og logg er atomiske lokalt; validerings-/repositoryfeil ruller dem tilbake. Respons bygges etter service-retur, slik at en senere responsfeil kan skje etter commit.

### 10. Usikkerheter

Ingen uavklart kontrollflyt. Koden forklarer ikke hvorfor åpne vilkårsperioder med null sluttdato ikke avkortes; faktaarket beskriver den faktiske betingelsen uten å tolke hensikten.

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: PersonopplysningGrunnlag
  instances:
  - instanceRole: targetPersonopplysningGrunnlag
    identity:
      input: path.behandlingId through repository association
      binding: PersonopplysningGrunnlag.id or association key
    stateTransitions: []
    dataMutations:
    - field: PersonopplysningGrunnlag persisted fields
      change: JPA dirty checking/cascade oppretter `po_doedsfall`, oppdaterer berørte vilkårsresultaters `periodeTom` og lagrer en loggrad med type `MANUELL_DØDSFALL_DATO_REGISTRERT`, rolle og begrunnelse.
      reasonNotState: 源码未证明这些字段构成独立有限业务状态维度
    observations: []
observations: null
sourceVerifiedPersistence:
  summary: JPA dirty checking/cascade oppretter `po_doedsfall`, oppdaterer berørte vilkårsresultaters `periodeTom` og lagrer en loggrad med type `MANUELL_DØDSFALL_DATO_REGISTRERT`, rolle og begrunnelse.
  evidence:
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/grunnlag/personopplysninger/PersonController.kt
    lines: 90-110
    fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/grunnlag/personopplysninger/PersongrunnlagService.kt
    lines: 339-359
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/vilkårsvurdering/VilkårsvurderingService.kt
    lines: 82-102
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/logg/LoggService.kt
    lines: 612-632
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
transactionFacts:
  boundary: LOCAL_TRANSACTION
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: true
  partialSuccessPossible: true
  detail: Ingen kildebekreftede eventer, tasks eller produsenter. HTTP 200 med utvidet behandling. Service-metoden er transaksjonell, så dødsfall, vilkårsendringer og logg er atomiske lokalt; validerings-/repositoryfeil ruller dem tilbake. Respons bygges etter service-retur, slik at en senere responsfeil kan skje etter commit.
asyncContinuations: []
unresolvedPreStates: []
```
