# SimuleringController

## GET /api/behandlinger/{behandlingId}/simulering

- **Operation ID:** `hentSimulering`
- **Handler:** `SimuleringController.hentSimulering`
- **Type:** `SYNC_READ_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Returnerer behandlingens lagrede økonomisimulering. For en ikke ferdig besluttet behandling oppdaterer GET-kallet simuleringen fra familie-oppdrag når den mangler eller anses utdatert, og erstatter da lokale simuleringsrader.

### 2. Input og validering

Tar `behandlingId` og krever behandlingstilgang `ACCESS`. Vanlig lesing har ingen eksplisitt rolle. Hvis refresh utløses, krever service minst `SAKSBEHANDLER` og et aktivt vedtak; det gjøres ingen eksplisitt redigerbarhetskontroll. Feature toggles styrer generator og mapping.

### 3. Felles kallkjede

Tilgang → `SimuleringService.oppdaterSimuleringPåBehandlingVedBehov` → hent behandling og lagrede mottakere/posteringer → map til `RestSimulering` og vurder status/alder → ved behov aktivt vedtak/rolle → kontroller utbetalingsendring → generer simuleringsoppdrag → eventuelt POST økonomisimulering (og kontrollgenerator) → delete gamle mottakere → save nye med posteringer → map endelig respons med manuell-postering-toggle.

### 4. Reelle grener

Status `IVERKSETTER_VEDTAK` eller `AVSLUTTET` returnerer lagret simulering uten refresh. Ellers refreshes når hentet-dato mangler, eller når neste periodes forfallsdato både er passert og nyere enn simuleringens hentet-dato. Ingen utbetalingsendring eller tomt utbetalingsoppdrag gir tom ekstern simulering og dermed tom lokal liste. Ny/gammel generator velges per fagsak; gammel generator kan, når kontrolltoggle er på, også generere og simulere med ny generator for diffkontroll. Manuell-postering-toggle endrer summeringen i både stale-kontroll og respons.

### 5. Lesing

Leser behandling/status, lokale simuleringsmottakere og posteringer, aktivt vedtak, nåværende/forrige tilkjent ytelse og andeler, tidligere behandlinger, migreringsdato og generator-feature toggles.

### 6. Lokal persistensvirkning

Ved refresh slettes alle eksisterende `OKONOMI_SIMULERING_MOTTAKER`-rader for behandlingen, med orphan/cascade-effekt på posteringer, og nye mottakere/posteringer lagres. Generatoren kjøres med `erSimulering=true`; ny generator oppdaterer derfor ikke tilkjent ytelse, og gammel generator bruker simuleringswrappere som ikke persisterer offsetendringer. En metrikk økes ved faktisk økonomikall.

### 7. Kall til andre tjenester

Ved reell simulering POST-es utbetalingsoppdrag til `${FAMILIE_OPPDRAG_API_URL}/simulering/v1`, med inntil tre forsøk. Ved gammel generator og aktiv kontrolltoggle kan et ekstra simuleringskall gjøres for ny generator. Unleash brukes for generator- og manuell-postering-toggles; tilgang kan bruke familie-integrasjoner.

### 8. Asynkrone ettervirkninger

Ingen task, event eller producer. Kontroll av ny generator logger bare differanser/feil og påvirker ikke den returnerte gamle simuleringen.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med perioder, summer, neste periode, hentet-dato og siste utbetaling. Ferdig behandling kan returnere tom lagret simulering uten rollekrav. Refreshfeil i vedtak, rolle, validering eller økonomiklient propageres. Inngangsmetoden er ikke transaksjonell og kaller annoterte refresh/delete/save-metoder internt i samme bean; med vanlig Spring proxying finnes derfor ingen kildebekreftet samlet transaksjon rundt delete og save. Repositoryoperasjoner kan bli synlige separat, slik at feil etter delete kan etterlate tom simulering.

### 10. Usikkerheter

Om applikasjonen bruker annen transaksjonsveving enn standard proxy-modus er ikke eksplisitt bekreftet; derfor kan en samlet runtime-transaksjon rundt same-bean-kallene ikke dokumenteres fra denne koden. Familie-oppdrags interne simuleringseffekter ligger også utenfor repositoriet.

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: Behandling
  instances:
  - instanceRole: targetBehandling
    identity:
      input: path.behandlingId
      binding: Behandling.id
    stateTransitions: []
    dataMutations:
    - field: Behandling persisted fields
      change: Ved refresh slettes alle eksisterende `OKONOMI_SIMULERING_MOTTAKER`-rader for behandlingen, med orphan/cascade-effekt på posteringer, og nye mottakere/posteringer lagres. Generatoren kjøres med `erSimulering=true`; ny generator oppdaterer derfor ikke tilkjent ytelse, og gammel generator bruker simuleringswrappere som ikke persisterer offsetendringer. En metrikk økes ved faktisk økonomikall.
      reasonNotState: 源码未证明这些字段构成独立有限业务状态维度
    observations: []
observations: null
sourceVerifiedPersistence:
  summary: Ved refresh slettes alle eksisterende `OKONOMI_SIMULERING_MOTTAKER`-rader for behandlingen, med orphan/cascade-effekt på posteringer, og nye mottakere/posteringer lagres. Generatoren kjøres med `erSimulering=true`; ny generator oppdaterer derfor ikke tilkjent ytelse, og gammel generator bruker simuleringswrappere som ikke persisterer offsetendringer. En metrikk økes ved faktisk økonomikall.
  evidence:
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/simulering/SimuleringController.kt
    lines: 26-46
    fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/simulering/SimuleringService.kt
    lines: 122-142
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
transactionFacts:
  boundary: LOCAL_TRANSACTION
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: true
  partialSuccessPossible: false
  detail: Ingen task, event eller producer. Kontroll av ny generator logger bare differanser/feil og påvirker ikke den returnerte gamle simuleringen. HTTP 200 med perioder, summer, neste periode, hentet-dato og siste utbetaling. Ferdig behandling kan returnere tom lagret simulering uten rollekrav. Refreshfeil i vedtak, rolle, validering eller økonomiklient propageres. Inngangsmetoden er ikke transaksjonell og kaller annoterte refresh/delete/save-metoder internt i samme bean; med vanlig Spring proxying finnes derfor ingen kildebekreftet samlet transaksjon rundt delete og save. Repositoryoperasjoner kan bli synlige separat, slik at feil etter delete kan etterlate tom simulering.
asyncContinuations: []
unresolvedPreStates: []
```
