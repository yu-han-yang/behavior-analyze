# Ground Truth validation report

Status: `PASSED`

## Computed counts

```yaml
operations: 217
operationClassifications:
  BEHAVIOR_TRIGGER: 17
  PURE_READ: 58
  SUPPORTING_OPERATION: 134
  TECHNICAL_ONLY: 8
operationDispositions:
  DIRECT_BEHAVIOR: 15
  EXCLUDED: 134
  MERGED_INTO: 2
  NOT_APPLICABLE: 66
stateMutations: 313
stateMutationCensusCandidates: 314
stateMutationCensusCovered: 314
mutationDispositions:
  EXCLUDED: 296
  INCLUDED: 17
outboundInteractions: 245
outboundInteractionCensusCandidates: 245
outboundInteractionCensusCovered: 245
interactionUsageDispositions:
  EXCLUDED: 120
  REFERENCED_BY_BEHAVIOR: 20
  SUPPORTING_ONLY: 105
behaviors: 15
logicalScenarios: 29
expandedScenarios: 29
scenarios: 29
scenarioKinds:
  ALTERNATIVE: 12
  FAILURE: 2
  MAIN: 15
transitions: 17
errors: 0
warnings: 11
```

## Errors

- None

## Warnings

- operations.yaml.operations: 58 Operation adjudication records have normalized text similarity above 0.85 for ['op.event-consumer.hent-fagsystemsbehandling-request-consumer.listen', 'op.http.ekstern-klage-controller.hent-vedtak', 'op.http.bisys-controller.hent-utvidet-barnetrygd', 'op.http.pensjon-controller.hent-barnetrygd', 'op.http.skatteetaten-controller.finn-personer-med-utvidet-barnetrygd', 'op.http.skatteetaten-controller.finn-personer-med-utvidet-barnetrygd-test']...; review whether the shared wording reflects a genuinely homogeneous source pattern
- operations.yaml.operations: 8 Operation adjudication records have normalized text similarity above 0.85 for ['op.http.feature-toggle-controller.hent-toggles', 'op.scheduled-job.satsendring-statistikk.antall-satsendringer-kjort', 'op.scheduled-job.team-statistikk-service.antall-fagsaker', 'op.scheduled-job.team-statistikk-service.logg-apne-behandlinger-som-har-ligget-lenge', 'op.scheduled-job.team-statistikk-service.lopende-fagsaker', 'op.scheduled-job.team-statistikk-service.tid-fra-opprettelse-pa-apne-behandlinger']...; review whether the shared wording reflects a genuinely homogeneous source pattern
- operations.yaml.operations: 18 Operation adjudication records have normalized text similarity above 0.85 for ['op.http.ekstern-klage-controller.kan-opprette-revurdering-klage', 'op.http.ekstern-klage-controller.opprett-revurdering-klage', 'op.http.journalforing-controller.journalfor-v2', 'op.http.oppgave-controller.tilbakestill-fordeling-pa-oppgave', 'op.http.forvalter-controller.ferdigstill-liste-med-oppgaver', 'op.http.forvalter-controller.send-korrigert-utbetalingsoppdrag-for-behandling']...; review whether the shared wording reflects a genuinely homogeneous source pattern
- operations.yaml.operations: 16 Operation adjudication records have normalized text similarity above 0.85 for ['op.http.forvalter-controller.trigg-manuell-start-av-smabarnstillegg', 'op.http.satsendring-controller.utfor-satsendring-synkront-pa-fagsak', 'op.http.behandling-steg-controller.henlegg-behandling-og-send-brev', 'op.http.behandling-steg-controller.iverksett-vedtak', 'op.http.behandling-steg-controller.lagre-tilbakekreving-og-ga-videre-til-neste-steg', 'op.http.behandling-steg-controller.registrere-soknad-og-hent-persongrunnlag']...; review whether the shared wording reflects a genuinely homogeneous source pattern
- operations.yaml.operations: 7 Operation adjudication records have normalized text similarity above 0.85 for ['op.http.satsendring-controller.henlegg-behandlinger-med-lang-liggetid', 'op.http.behandling-controller.opprett-behandling', 'op.http.dokument-controller.send-brev', 'op.http.dokument-controller.send-brev-pa-fagsak', 'op.http.endret-utbetaling-andel-controller.lagre-endret-utbetaling-andel-og-oppdater-tilkjent-ytelse', 'op.http.vilkar-controller.endre-annen-vurdering']...; review whether the shared wording reflects a genuinely homogeneous source pattern
- operations.yaml.operations: 19 Operation adjudication records have normalized text similarity above 0.85 for ['op.http.behandling-controller.endre-behandlingstema', 'op.http.brevmottaker-controller.hent-brevmottakere', 'op.http.endret-utbetaling-andel-controller.tilbakestill-behandling-til-behandlingsresultat', 'op.http.kompetanse-controller.oppdater-kompetanse', 'op.http.kompetanse-controller.slett-kompetanse', 'op.http.utenlandsk-periodebelop-controller.oppdater-utenlandsk-periodebelop']...; review whether the shared wording reflects a genuinely homogeneous source pattern
- operations.yaml.operations: 3 Operation adjudication records have normalized text similarity above 0.85 for ['op.http.behandling-steg-controller.register-institusjon-og-verge', 'op.task-handler.distribuer-vedtaksbrev-task.do-task', 'op.task-handler.journalfor-vedtaksbrev-task.do-task']; review whether the shared wording reflects a genuinely homogeneous source pattern
- operations.yaml.operations: 4 Operation adjudication records have normalized text similarity above 0.85 for ['op.http.sett-pa-vent-controller.gjenoppta-behandling', 'op.http.korrigert-etterbetaling-controller.opprett-korrigert-etterbetaling-pa-behandling', 'op.http.korrigert-vedtak-controller.opprett-korrigert-vedtak-pa-behandling', 'op.task-handler.ta-behandlinger-etter-ventefrist-av-vent-task.do-task']; review whether the shared wording reflects a genuinely homogeneous source pattern
- operations.yaml.operations: 4 Operation adjudication records have normalized text similarity above 0.85 for ['op.scheduled-job.skyggesak-scheduler.opprett-skyggesaker', 'op.scheduled-job.skyggesak-scheduler.rydd-opp-isendte-skyggesaker', 'op.scheduled-job.restart-av-smabarnstillegg-service.scheduled-finn-restartet-smabarnstillegg-og-opprett-oppgave', 'op.scheduled-job.saksstatistikk-scheduler.send-kafkameldinger']; review whether the shared wording reflects a genuinely homogeneous source pattern
- operations.yaml.operations: 3 Operation adjudication records have normalized text similarity above 0.85 for ['op.task-handler.send-melding-til-bisys-task.do-task', 'op.task-handler.send-start-behandling-til-infotrygd-task.do-task', 'op.task-handler.send-vedtak-til-infotrygd-task.do-task']; review whether the shared wording reflects a genuinely homogeneous source pattern
- outbound-interactions.yaml.outboundInteractions: 245 Interaction observable-result records have normalized text similarity above 0.85 for ['oi-001', 'oi-002', 'oi-003', 'oi-004', 'oi-005', 'oi-006']...; review whether the shared wording reflects a genuinely homogeneous source pattern
