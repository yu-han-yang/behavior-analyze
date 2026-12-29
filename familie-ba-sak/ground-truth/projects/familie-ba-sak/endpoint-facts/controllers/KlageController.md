# KlageController

## GET /api/fagsaker/{fagsakId}/hent-klagebehandlinger

- **Operation ID:** `hentKlagebehandlinger`
- **Handler:** `KlageController.hentKlagebehandlinger`
- **Type:** `SYNC_READ`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Henter alle klagebehandlinger som familie-klage knytter til BA-fagsaken, og justerer vist vedtaksdato for saker som er oversendt klageinstansen.

### 2. Input og validering

Tar `fagsakId`. Krever fagsakstilgang med audit-event `ACCESS` og minst `VEILEDER` for handlingen. Servicekoden gjør ikke et eget lokalt fagsakoppslag; den krever at ekstern responsmap inneholder requestens ID.

### 3. Felles kallkjede

Tilgang/rolle → `KlageService.hentKlagebehandlingerPåFagsak` → `KlageClient.hentKlagebehandlinger(setOf(fagsakId))` → GET familie-klage → slå opp mapnøkkel → map `brukVedtaksdatoFraKlageinstansHvisOversendt` → suksessressurs.

### 4. Reelle grener

Manglende mapnøkkel gir `Feil`; tom liste under eksisterende nøkkel er suksess. Når resultat er `IKKE_MEDHOLD`, erstattes vedtaksdato med tidspunktet fra den eneste klageinstanshendelsen av type `KLAGEBEHANDLING_AVSLUTTET`; null eller flere slike hendelser gir null vedtaksdato. Andre resultater beholder opprinnelig dato.

### 5. Lesing

Leser tilgangsgrunnlag og klagebehandlinger fra familie-klage. Ingen lokal domenedatabase leses direkte av service-metoden.

### 6. Lokal persistensvirkning

Ingen.

### 7. Kall til andre tjenester

GET `${FAMILIE_KLAGE_URL}/api/ekstern/behandling/BA?eksternFagsakId={fagsakId}`. Tilgangskontroll kan i tillegg bruke familie-integrasjoner.

### 8. Asynkrone ettervirkninger

Ingen kildebekreftede.

### 9. Retur, feil og transaksjonssynlighet

Returnerer `Ressurs.success(List<KlagebehandlingDto>)`, normalt HTTP 200. Manglende nøkkel og eksterne klientfeil propageres. Ingen lokal transaksjon eller write.

### 10. Usikkerheter

Familie-klages datakonsistens og hvorfor flere avslutningshendelser nuller datoen, ligger utenfor/er ikke forklart av denne koden.

### 11. 对象状态事实

```yaml
objectStateFacts: []
observations:
- objectType: Fagsak
  instanceRole: observedFagsak
  identity:
    input: path.fagsakId
    binding: Fagsak.id 或查询关联键
  reason: 本 Endpoint 对该对象只读取、校验、构造响应或关联异步后续，未确认同步本地状态转移
  evidence: &id001
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/klage/KlageController.kt
    lines: 39-59
    fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/klage/KlageService.kt
    lines: 76-96
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/klage/KlageClient.kt
    lines: 36-56
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
sourceVerifiedPersistence:
  summary: Ingen.
  evidence: *id001
transactionFacts:
  boundary: READ_ONLY_OR_EXTERNAL_BOUNDARY
  committedBeforeHttpSuccess: false
  rollbackOnLocalFailure: false
  partialSuccessPossible: false
  detail: Ingen kildebekreftede. Returnerer `Ressurs.success(List<KlagebehandlingDto>)`, normalt HTTP 200. Manglende nøkkel og eksterne klientfeil propageres. Ingen lokal transaksjon eller write.
asyncContinuations: []
unresolvedPreStates: []
```

## POST /api/fagsaker/{fagsakId}/opprett-klagebehandling

- **Operation ID:** `opprettKlage`
- **Handler:** `KlageController.opprettKlage`
- **Type:** `SYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Oppretter en barnetrygd-klagebehandling i familie-klage for en eksisterende BA-fagsak.

### 2. Input og validering

Tar `fagsakId` og `OpprettKlageDto(kravMottattDato)`. Krever fagsakstilgang `CREATE` og minst `SAKSBEHANDLER`. Fagsaken må finnes og ikke være arkivert. Kravdato etter dagens dato avvises; dagens eller tidligere dato godtas. Ingen Bean Validation eller lokal kontroll for eksisterende klage.

### 3. Felles kallkjede

Tilgang/rolle → `KlageService.opprettKlage` → `FagsakService.hentPåFagsakId` → datovalidering → aktiv ident → `IntegrasjonClient.hentBehandlendeEnhetForPersonIdentMedRelasjoner` → `KlageClient.opprettKlage` → POST familie-klage → returner requestens fagsak-ID.

### 4. Reelle grener

Fremtidig dato gir `FunksjonellFeil`. Arbeidsfordelingskallet må returnere nøyaktig én enhet (`single()`), ellers feil. Short-cache kan levere behandlende enhet uten nytt kall. Ved gyldig input sendes stønadstype `BARNETRYGD`, fagsystem `BA`, ekstern fagsak-ID, personident, mottaksdato og enhet.

### 5. Lesing

Leser lokal fagsak/aktør/aktiv ident og ekstern behandlende enhet for personen med relasjoner.

### 6. Lokal persistensvirkning

Ingen databasepersistens; arbeidsfordelingsresultatet kan lagres i `shortCache`.

### 7. Kall til andre tjenester

POST til familie-integrasjonens arbeidsfordeling for tema `KON` med relasjoner, deretter POST `${FAMILIE_KLAGE_URL}/api/ekstern/behandling/opprett`.

### 8. Asynkrone ettervirkninger

Ingen lokal task eller producer. Den opprettede klagebehandlingens videre livsløp håndteres av familie-klage og er ikke synlig i repositoriet.

### 9. Retur, feil og transaksjonssynlighet

Ved vellykket ekstern POST returneres `Ressurs.success(fagsakId)`, normalt HTTP 200; dette er ikke en klagebehandlings-ID. Feil propageres. Ingen lokal transaksjon/write, og ekstern oppretting kan ikke rulles tilbake dersom svarhåndteringen feiler etter at mottakeren har opprettet saken.

### 10. Usikkerheter

Familie-klages idempotens og duplikatkontroll kan ikke bekreftes fra dette repositoriet.

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: Klagebehandling
  instances:
  - instanceRole: targetKlagebehandling
    identity:
      input: path.fagsakId through repository association
      binding: Klagebehandling.id or association key
    stateTransitions:
    - stateDimension: persistenceLifecycle
      sourceMapping:
        fields:
        - repository existence for Klagebehandling.id
        interpretation: repository 保存、查询或删除证明持久化存在性
      trigger:
        branch: 第 4 节对应的成功持久化分支
        step: 1
      from:
        kind: EXACT
        state: NON_EXISTENT
      to:
        kind: EXACT
        state: EXISTING
      guards:
      - 第 2、4 节列出的权限、存在性、可编辑性和业务校验
      outcome: SUCCESS
      transaction:
        boundary: EXTERNAL_SYSTEM
        committedBeforeHttpSuccess: true
        rollbackOnLocalFailure: false
      asyncBoundary: SYNCHRONOUS_EXTERNAL
      evidence: &id001
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/klage/KlageController.kt
        lines: 27-47
        fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/klage/KlageService.kt
        lines: 50-70
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/fagsak/FagsakService.kt
        lines: 271-291
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/familieintegrasjoner/IntegrasjonClient.kt
        lines: 111-131
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/klage/KlageClient.kt
        lines: 21-41
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
    dataMutations: []
    observations: []
observations:
- objectType: Fagsak
  instanceRole: observedFagsak
  identity:
    input: path.fagsakId
    binding: Fagsak.id 或查询关联键
  reason: 本 Endpoint 对该对象只读取、校验、构造响应或关联异步后续，未确认同步本地状态转移
  evidence: *id001
sourceVerifiedPersistence:
  summary: Ingen databasepersistens; arbeidsfordelingsresultatet kan lagres i `shortCache`.
  evidence: *id001
transactionFacts:
  boundary: READ_ONLY_OR_EXTERNAL_BOUNDARY
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: false
  partialSuccessPossible: true
  detail: Ingen lokal task eller producer. Den opprettede klagebehandlingens videre livsløp håndteres av familie-klage og er ikke synlig i repositoriet. Ved vellykket ekstern POST returneres `Ressurs.success(fagsakId)`, normalt HTTP 200; dette er ikke en klagebehandlings-ID. Feil propageres. Ingen lokal transaksjon/write, og ekstern oppretting kan ikke rulles tilbake dersom svarhåndteringen feiler etter at mottakeren har opprettet saken.
asyncContinuations: []
unresolvedPreStates: []
```
