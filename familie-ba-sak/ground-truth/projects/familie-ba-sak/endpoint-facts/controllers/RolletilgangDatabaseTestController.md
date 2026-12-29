# RolletilgangDatabaseTestController

## POST /rolletilgang/test-behandlinger

- **Operation ID:** `op.http.rolletilgang-database-test-controller.opprett-behandling`
- **Handler:** `RolletilgangDatabaseTestController.opprettBehandling`
- **Type:** `SYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Oppretter eller reinitialiserer en behandling gjennom produksjonens `BehandlingService` for rolle-/databasetester. Controlleren ligger i enhetstest-kildesettet og inngår ikke i produksjonsartefaktet.

### 2. Input og validering

Tar `NyBehandling` som body. Azure-token kreves dersom controlleren lastes. Ingen eksplisitt rolle- eller sakstilgang utføres. Før servicekallet avvises aktive `Prod`- eller `Preprod`-profiler hardt. Videre validerer behandlingstjenesten fagsak, aktiv behandling, behandlingstype og tema.

### 3. Felles kallkjede

Miljøvakt → `BehandlingService.opprettBehandling` → hent fagsak/aktive og vedtatte behandlinger → gren opprett/reinitialiser/avvis → ved opprettelse: bestem tema, initialiser steg, lagre/deaktiver, lagre søknadsinfo, publiser saksstatistikk-event, opprett aktivt vedtak og logg, eventuelt lagre `OpprettOppgaveTask` → HTTP 201.

### 4. Reelle grener

Prod/preprod feiler alltid. Uten aktiv behandling eller med avsluttet behandling opprettes ny. Aktiv behandling før `BESLUTTE_VEDTAK` reinitialiseres til første steg/status i stedet for ny rad. Senere aktiv behandling avvises. Oppgavetask opprettes bare når behandlingstypen krever behandle-sak-oppgave; søknadsinfo bare når mottaksdato finnes.

### 5. Lesing

Leser miljøprofiler, fagsak, aktiv/siste vedtatte behandling, løpende tema, andeler/vilkår for temaavledning og eventuelt Infotrygd-status.

### 6. Lokal persistensvirkning

Kan deaktivere gammel behandling, opprette behandling med stegtilstander, søknadsinfo, aktivt vedtak og behandlingslogg, samt taskrad; eller oppdatere eksisterende behandlingens steg/status. Saksstatistikk-event mellomlagres/publiseres via den etablerte eventkjeden.

### 7. Kall til andre tjenester

Kan lese Infotrygd og oppgave-/arbeidsfordelingsrelatert grunnlag gjennom produksjonsservicene. Selve oppgaveopprettelsen skjer senere fra tasken.

### 8. Asynkrone ettervirkninger

Saksstatistikk-event trigges ved lagring, og `OpprettOppgaveTask` kan opprettes for senere oppgavekall.

### 9. Retur, feil og transaksjonssynlighet

HTTP 201 med `Ressurs<Behandling>`. Controlleren har ingen ytre transaksjon; underliggende servicemetoder har egne transaksjonsgrenser. En sen feil kan derfor møte allerede committed deloperasjoner der kallet ikke omfattes av samme proxied transaksjon. Miljø-, validerings- og integrasjonsfeil propageres.

### 10. Usikkerheter

Hvilke konkrete test-contexts som komponent-scanner denne testcontrolleren avgjøres av testoppsettet, men den er kildekodebekreftet fraværende fra `src/main` og har eksplisitt prod/preprod-vakt.
