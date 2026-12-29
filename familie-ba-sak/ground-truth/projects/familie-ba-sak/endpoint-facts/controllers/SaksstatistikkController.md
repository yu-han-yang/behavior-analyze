# SaksstatistikkController

## GET /api/saksstatistikk/behandling/{behandlingId}

- **Operation ID:** `op.http.saksstatistikk-controller.hent-behandling-dvh`
- **Handler:** `SaksstatistikkController.hentBehandlingDvh`
- **Type:** `SYNC_READ`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Bygger og returnerer en fersk `BehandlingDVH`-kontrakt for én behandling; endpointet publiserer den ikke.

### 2. Input og validering

Tar påkrevd Long `behandlingId`. Azure-token kreves på klassen, men ingen eksplisitt rolle-, audit- eller behandlingstilgang utføres. Behandling må finnes; controller bruker `!!`, selv om service i praksis alltid returnerer objekt eller kaster.

### 3. Felles kallkjede

Controller → `SaksstatistikkService.mapTilBehandlingDVH` → behandling/forrige vedtatte → eventuell søknadsmottaksdato → arbeidsfordeling → aktivt vedtak/totrinnskontroll/ventestatus → eventuelle vedtaksbegrunnelser → bygg kontrakt med ny UUID og nåtid → retur.

### 4. Reelle grener

Søknadsbehandling bruker lagret mottaksdato eller opprettelsestid; andre årsaker bruker opprettelsestid. Relatert behandling settes bare for revurdering/teknisk opphør/teknisk endring. Henlagte resultater gir ingen resultatbegrunnelser. Vedtak, totrinnskontroll og aktiv vent kan mangle. Fagsakstype og underkategori mappes eksplisitt.

### 5. Lesing

Leser behandling/fagsak, forrige vedtatte behandling, søknadsinfo, arbeidsfordeling, aktivt vedtak, totrinnskontroll, aktiv vent og vedtaksperiodenes nasjonale begrunnelser.

### 6. Lokal persistensvirkning

Ingen. Funksjonell ID og tidsfelter genereres bare i responsobjektet.

### 7. Kall til andre tjenester

Arbeidsfordeling kan kalle oppgave-/integrasjonstjenester for enhetsdata. Ingen Kafka-publisering eller statistikk-write skjer her.

### 8. Asynkrone ettervirkninger

Ingen.

### 9. Retur, feil og transaksjonssynlighet

Returnerer rå `BehandlingDVH` med HTTP 200. Feil logges som warning og kastes videre. Flere lesekall ligger uten samlet transaksjon, så responsen er ikke garantert ett konsistent snapshot.

### 10. Usikkerheter

Ekstern arbeidsfordelingsdata og Maven-kontraktversjon bestemmes ved runtime; lokal mapping er avklart.

## GET /api/saksstatistikk/sak/{fagsakId}

- **Operation ID:** `op.http.saksstatistikk-controller.hent-sak-dvh`
- **Handler:** `SaksstatistikkController.hentSakDvh`
- **Type:** `SYNC_READ`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Bygger og returnerer en fersk `SakDVH`-kontrakt med sak, søker/deltakere, status og bostedsland; den publiseres ikke.

### 2. Input og validering

Tar påkrevd Long `fagsakId`. Krever Azure-token, men har ingen eksplisitt rolle-, audit- eller sakstilgang. Fagsak må finnes; aktør-ID må kunne konverteres til Long.

### 3. Felles kallkjede

Controller → `mapTilSakDvh` → finn aktiv behandling eller hent fagsak → ved aktiv behandling: aktivt persongrunnlag og deltakere; ellers: fagsakens søkeraktør → bestem søkerens landkode lokalt/PDL → bygg `SakDVH` med UUID/nåtid → retur.

### 4. Reelle grener

Aktiv behandling med manglende persongrunnlag gir tom aktørliste og ukjent landkode. Med personer brukes bostedsadresser til `NO`, ellers eksternt landkodeoppslag. Uten aktiv behandling hentes enkel personinfo for søker, og aktørlisten inneholder bare søker. Funksjonell ID er ny for hvert kall.

### 5. Lesing

Leser aktiv behandling/fagsak og eventuelt aktivt persongrunnlag med personer og bostedsadresser.

### 6. Lokal persistensvirkning

Ingen.

### 7. Kall til andre tjenester

PDL/personopplysningstjenesten kalles når utenlandsk bostedsland må bestemmes, og uten aktiv behandling også for enkel personinfo.

### 8. Asynkrone ettervirkninger

Ingen.

### 9. Retur, feil og transaksjonssynlighet

Returnerer rå `SakDVH` med HTTP 200. Feil logges og kastes videre. Ingen samlet transaksjon; lokale og eksterne lesinger utgjør ikke et atomisk snapshot.

### 10. Usikkerheter

PDLs aktuelle data og landkodemapping ligger utenfor repositoriet; den lokale grenstrukturen er avklart.

## POST /api/saksstatistikk/registrer-sendt-fra-statistikk

- **Operation ID:** `op.http.saksstatistikk-controller.registrer-sendt-fra-statistikk`
- **Handler:** `SaksstatistikkController.registrerSendtFraStatistikk`
- **Type:** `SYNC_WRITE`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Registrerer en allerede sendt saks- eller behandlingsstatistikkmelding som en ny lokal mellomlagringsrad med on-prem-offset og sendt-tidspunkt, slik at historikken finnes lokalt.

### 2. Input og validering

Tar `SaksstatistikkSendtRequest(offset, type, json, sendtTidspunkt)`. Azure-token kreves, men ingen eksplisitt rolle eller tilgang. `json` må være gyldig JSON og inneholde tekstfeltet `funksjonellId`, `versjon` og enten `sakId` for type `SAK` eller `behandlingId` for øvrig enumverdi. Det finnes ingen Bean Validation eller kontraktdeserialisering av hele meldingen.

### 3. Felles kallkjede

Parse JSON med `sakstatistikkObjectMapper` → trekk ut funksjonell ID, type-ID og versjon → konstruer `SaksstatistikkMellomlagring` med `offsetVerdiOnPrem` og `sendtTidspunkt` → `SaksstatistikkMellomlagringRepository.saveAndFlush` → returner lagret entitet.

### 4. Reelle grener

Type `SAK` leser `sakId`; type `BEHANDLING` leser `behandlingId`. Manglende tekstnode kan gi null-/Jackson-feil, mens `asLong()` på manglende/ugyldig node kan gi standardverdi etter Jacksons regler. Endpointet oppdaterer ikke eksisterende rad og dedupliserer ikke funksjonell ID eller offset.

### 5. Lesing

Ingen domene- eller repositorylesing før innsetting; bare request-JSON parses.

### 6. Lokal persistensvirkning

Oppretter én rad i `SAKSSTATISTIKK_MELLOMLAGRING` med ny sekvens-ID, on-prem-offset, type, rå JSON, type-ID, kontraktversjon og sendt-tidspunkt. Aiven-offset og konverteringstid forblir null.

### 7. Kall til andre tjenester

Ingen.

### 8. Asynkrone ettervirkninger

Ingen task eller producer. Raden er allerede markert sendt og velges derfor ikke av repositoryqueryen for usendte meldinger.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med lagret `SaksstatistikkMellomlagring`. `saveAndFlush` kjører repositorytransaksjonen før retur. Parse-/databasefeil logges som warning og kastes videre; ingen delvis rad skal bestå hvis save feiler.

### 10. Usikkerheter

Databasens eventuelle migreringsdefinerte unike constraints er ikke uttrykt i entiteten; ingen applikasjonsdeduplisering er funnet.
