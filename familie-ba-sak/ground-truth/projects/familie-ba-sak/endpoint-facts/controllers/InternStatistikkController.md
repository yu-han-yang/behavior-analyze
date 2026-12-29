# InternStatistikkController

## GET /api/internstatistikk

- **Operation ID:** `op.http.intern-statistikk-controller.hent-antall-fagsaker-opprettet`
- **Handler:** `InternStatistikkController.hentAntallFagsakerOpprettet`
- **Type:** `SYNC_READ`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Returnerer fire interne øyeblikksteller: totalt og løpende antall fagsaker, ikke-avsluttede behandlinger og behandlinger gruppert etter opprettelsesårsak.

### 2. Input og validering

Ingen input. Azure-token kreves på klassen, men endpointet har ingen eksplisitt rolle-, behandlingstilgangs- eller auditkontroll. Saksbehandlernavn leses kun til vanlig logg.

### 3. Felles kallkjede

Controller → `InternStatistikkService` → tre tellequeries i `FagsakRepository`/`BehandlingRepository` + gruppert årsaksquery → map querytupler til map → `Ressurs.success`.

### 4. Reelle grener

Ingen domenebetingede grener. Manglende rader gir tellerverdier fra aggregatspørringene, normalt null/tomt resultat etter repository-kontrakten.

### 5. Lesing

Leser aggregerte antall fra fagsak- og behandlingstabellene; ingen entitetsgrafer bygges.

### 6. Lokal persistensvirkning

Ingen.

### 7. Kall til andre tjenester

Ingen.

### 8. Asynkrone ettervirkninger

Ingen.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med `Ressurs<InternStatistikkResponse>`. De fire repositorykallene ligger ikke i én eksplisitt transaksjon og er derfor ikke garantert samme databasesnapshot. Databasefeil propageres.

### 10. Usikkerheter

Ingen uavklart lokal kontrollflyt; eksakt isolasjonsnivå bestemmes av runtime-datakilden.

## GET /api/internstatistikk/antallSoknader

- **Operation ID:** `op.http.intern-statistikk-controller.hent-soknadsstatistikk-for-periode`
- **Handler:** `InternStatistikkController.hentSøknadsstatistikkForPeriode`
- **Type:** `SYNC_READ`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Returnerer ordinære og utvidede søknader i en datoperiode, fordelt på totalt, papir og digitalt, med digitaliseringsgrad.

### 2. Input og validering

Valgfrie ISO-datoer `fom` og `tom`. Manglende `fom` blir første dag i måneden fire måneder før nå; manglende `tom` blir fire måneder minus én dag etter valgt `fom`. Det finnes ingen eksplisitt kontroll av `fom <= tom`. Azure-token kreves, uten ytterligere rolle/tilgang.

### 3. Felles kallkjede

Standardiser datoer → `BehandlingSøknadsinfoService.hentSøknadsstatistikk` → repository grupperer søknadsinfo mellom start på `fom` og `LocalTime.MAX` på `tom` etter brevkode/digital → summer ordinær/utvidet → beregn papir og andel → `RessursUtils.ok`.

### 4. Reelle grener

Hver dato kan leveres eller defaultes uavhengig. Manglende digital gruppe blir 0. Totalt summerer alle grupper med aktuell brevkode. Når totalen er 0 utfører Kotlin flyttallsdivisjon `0/0`, som gir `NaN` snarere enn eksplisitt domenefeil; JSON-serialiseringens behandling av dette er runtimeavhengig.

### 5. Lesing

Leser aggregerte rader fra behandling-søknadsinfo for inklusiv datoperiode.

### 6. Lokal persistensvirkning

Ingen.

### 7. Kall til andre tjenester

Ingen.

### 8. Asynkrone ettervirkninger

Ingen.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med `Ressurs<SøknadsstatistikkForPeriode>`. Ugyldig datoformat avvises av Spring; database- eller serialiseringsfeil propageres. Ett aggregatquery gir ett databaseøyeblikk, uten eksplisitt servicetransaksjon.

### 10. Usikkerheter

Hvordan konfigurert Jackson serialiserer `Float.NaN` kan ikke bekreftes fra denne kallkjeden; koden har ingen nulltotal-vakt.
