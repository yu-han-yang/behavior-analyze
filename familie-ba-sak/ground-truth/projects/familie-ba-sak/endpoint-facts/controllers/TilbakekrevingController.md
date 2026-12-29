# TilbakekrevingController

## POST /api/tilbakekreving/{behandlingId}/forhandsvis-varselbrev

- **Operation ID:** `hentForhåndsvisningVarselbrev`
- **Handler:** `TilbakekrevingController.hentForhåndsvisningVarselbrev`
- **Type:** `SYNC_READ`
- **Status:** `SOURCE_TRACED`

### 1. Faktisk formål

Bygger grunnlaget for et tilbakekrevingsvarsel fra behandlingens aktive vedtak, søker, enhet, lagrede simulering, eventuell verge/institusjon og innsendt fritekst, og ber familie-tilbake generere en PDF-forhåndsvisning.

### 2. Input og validering

Tar `behandlingId` og `ForhåndsvisTilbakekrevingsvarselbrevRequest(fritekst)`. Krever behandlingstilgang `ACCESS` og minst `VEILEDER`. Aktivt vedtak, aktivt persongrunnlag og arbeidsfordeling må finnes. Fritekst har ingen Bean Validation. Eventuell vergeident må kunne løses, og PDL-navn brukes med `!!`. Institusjonssak må ha institusjon koblet til fagsaken.

### 3. Felles kallkjede

Tilgang/rolle → `TilbakekrevingService.hentForhåndsvisningVarselbrev` → aktivt vedtak → aktivt persongrunnlag → arbeidsfordeling → eventuell institusjon/verge med PDL → les simulering og manuell-postering-toggle → beregn feilutbetalingssum/perioder → bygg `ForhåndsvisVarselbrevRequest` → `TilbakekrevingKlient` POST PDF → bytearray i suksessressurs.

### 4. Reelle grener

Normal sak sender ingen institusjon; institusjonssak sender orgnummer og feiler dersom koblingen mangler. Verge sendes bare når behandlingen har vergeident. Simuleringsperioder filtreres til ikke-null feilutbetaling og sammenhengende/nabomåneder slås sammen. Manuell-postering-toggle velger summeringsalgoritme. Hvis ingen feilutbetalingsperioder finnes, bruker periodemappingen `first()` på tom liste og kaster i stedet for å returnere tom liste.

### 5. Lesing

Leser aktivt vedtak og fagsak, aktivt persongrunnlag/søkers målform og ident, arbeidsfordeling, vergeident, alle lokale simuleringsmottakere/posteringer og feature toggle.

### 6. Lokal persistensvirkning

Ingen.

### 7. Kall til andre tjenester

PDL navn/adresse ved verge, Unleash for manuell-postering-toggle og POST `${FAMILIE_TILBAKE_API_URL}/dokument/forhandsvis-varselbrev` med `Accept: application/pdf`. Tilgang kan bruke familie-integrasjoner.

### 8. Asynkrone ettervirkninger

Ingen task/event/producer; PDF-en genereres synkront og lagres ikke lokalt.

### 9. Retur, feil og transaksjonssynlighet

HTTP 200 med `Ressurs.success(ByteArray)`. Manglende vedtak/grunnlag/arbeidsfordeling, tom feilutbetalingsperiodemengde, ugyldig vergeinfo og klientfeil propageres. Summen konverteres fra `BigDecimal` til `Long`. Ingen lokal transaksjon eller write; de sekvensielle lesingene er ikke et eksplisitt snapshot.

### 10. Usikkerheter

Familie-tilbakes PDF-regler og om den eksterne tjenesten tolererer tom/ubegrenset fritekst ligger utenfor repositoriet. Den lokale tom-periode-feilen er kildebekreftet og derfor ikke antatt bort.
