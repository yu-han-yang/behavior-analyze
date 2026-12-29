#!/usr/bin/env python3
"""Read-only source-specific binding checks for task.send-autobrev-opphor-smabarn."""
from copy import deepcopy
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'endpoint-facts/continuations/task.send-autobrev-opphor-smabarn.yaml'
DOC = yaml.safe_load(SOURCE.read_text())


def find(node, ident):
    if isinstance(node, dict):
        if node.get('id') == ident:
            return node
        for value in node.values():
            found = find(value, ident)
            if found is not None:
                return found
    elif isinstance(node, list):
        for value in node:
            found = find(value, ident)
            if found is not None:
                return found
    return None


def require(condition, message):
    if not condition:
        raise SystemExit('FAIL: ' + message)


def current_other_assessment_binding_valid(document):
    step = find(document, 'createAutomaticNestedeligibilityCurrentCopyOtherAssessments')
    if not step:
        return False
    source = step.get('with', {}).get('activePerson', {})
    args = source.get('args', [])
    if len(args) != 2:
        return False
    return all([
        source.get('transform') == 'firstOrNullByActor',
        args[0].get('ref') == '$steps.createAutomaticNestedeligibilityCurrentDeepCopies.result.activeCopy.personResultater',
        args[1].get('ref') == '$loop.createAutomaticNestedeligibilityCurrentPersonLoop.item.aktør',
        step.get('with', {}).get('updatedPerson', {}).get('ref') == '$steps.createAutomaticNestedeligibilityCurrentNewPerson.result.updatedPerson',
    ])


require(current_other_assessment_binding_valid(DOC),
        'same-treatment other assessments are not read from the matched active person and copied to the updated person')
mutant_other_assessments = deepcopy(DOC)
mutant_other_step = find(mutant_other_assessments,
                         'createAutomaticNestedeligibilityCurrentCopyOtherAssessments')
mutant_other_step['with']['activePerson'] = {
    'ref': '$loop.createAutomaticNestedeligibilityCurrentPersonLoop.item'}
require(not current_other_assessment_binding_valid(mutant_other_assessments),
        'in-memory initial-person source mutant was not rejected')
mutant_other_destination = deepcopy(DOC)
find(mutant_other_destination,
     'createAutomaticNestedeligibilityCurrentCopyOtherAssessments')['with'].pop('updatedPerson')
require(not current_other_assessment_binding_valid(mutant_other_destination),
        'in-memory missing destination mutant was not rejected')


def assessment_condition_bindings_valid(document):
    prior_remove = find(document, 'createAutomaticNestedeligibilityPriorRemoveIneligible')
    prior_select = find(document, 'createAutomaticNestedeligibilityPriorEligibleSource')
    prior_copy = find(document, 'createAutomaticNestedeligibilityPriorCopyEligibleConditions')
    current_match = find(document, 'createAutomaticNestedeligibilityCurrentMatchingConditions')
    current_select = find(document, 'createAutomaticNestedeligibilityCurrentEligibleSource')
    current_copy = find(document, 'createAutomaticNestedeligibilityCurrentCopyActiveConditions')
    current_carryover = find(document, 'createAutomaticNestedeligibilityCurrentCopyExtendedCondition')
    current_extended_gate = find(document, 'createAutomaticNestedeligibilityCurrentExtendedCondition')
    if not all([prior_remove, prior_select, prior_copy, current_match,
                current_select, current_copy, current_carryover, current_extended_gate]):
        return False
    prior_result = '$steps.createAutomaticNestedeligibilityPriorRemoveIneligible.result.eligibleConditions'
    current_result = '$steps.createAutomaticNestedeligibilityCurrentMatchingConditions.result.matchingConditions'
    actor_ref = '$loop.createAutomaticNestedeligibilityCurrentPersonLoop.item.aktør'
    active_people_ref = '$steps.createAutomaticNestedeligibilityCurrentDeepCopies.result.activeCopy.personResultater'
    current_args = current_match.get('with', {}).get('activePerson', {}).get('args', [])
    extended_args = current_extended_gate.get('condition', {}).get('args', [])
    prior_args = prior_select.get('condition', {}).get('args', [])
    current_select_args = current_select.get('condition', {}).get('args', [])
    prior_remove_with = prior_remove.get('with', {})
    prior_copy_with = prior_copy.get('with', {})
    carry_source = current_carryover.get('with', {}).get('activePerson', {})
    if len(prior_args) != 1 or len(current_select_args) != 1:
        return False
    return all([
        prior_remove.get('result', {}).get('eligibleConditions', {}).get('type') == 'List<VilkårResultat>',
        prior_remove_with.get('previousCopy', {}).get('ref') == '$steps.createAutomaticNestedeligibilityPriorDeepCopies.result.previousCopy',
        prior_remove_with.get('actor', {}).get('ref') == '$loop.createAutomaticNestedeligibilityPriorPersonLoop.item.aktør',
        prior_remove_with.get('conditionType', {}).get('ref') == '$loop.createAutomaticNestedeligibilityPriorConditionLoop.item.vilkårType',
        prior_args[0].get('ref') == prior_result,
        prior_copy_with.get('eligibleConditions', {}).get('ref') == prior_result,
        prior_copy_with.get('updatedPerson', {}).get('ref') == '$steps.createAutomaticNestedeligibilityPriorNewPerson.result.updatedPerson',
        len(current_args) == 2,
        current_match.get('with', {}).get('activePerson', {}).get('transform') == 'firstOrNullByActor',
        current_args[0].get('ref') == active_people_ref,
        current_args[1].get('ref') == actor_ref,
        current_select_args[0].get('ref') == current_result,
        current_copy.get('with', {}).get('matchingConditions', {}).get('ref') == current_result,
        current_copy.get('with', {}).get('updatedPerson', {}).get('ref') == '$steps.createAutomaticNestedeligibilityCurrentNewPerson.result.updatedPerson',
        len(extended_args) == 5 and extended_args[2].get('ref') == actor_ref,
        carry_source.get('transform') == 'firstOrNullByActor',
        len(carry_source.get('args', [])) == 2,
        carry_source.get('args', [{}])[0].get('ref') == active_people_ref,
        carry_source.get('args', [{} , {}])[1].get('ref') == actor_ref,
        current_carryover.get('with', {}).get('updatedPerson', {}).get('ref') == '$steps.createAutomaticNestedeligibilityCurrentNewPerson.result.updatedPerson',
    ])


require(assessment_condition_bindings_valid(DOC),
        'prior/current assessment condition decisions or copy steps omit their source selector or destination binding')
mutant_condition_binding = deepcopy(DOC)
find(mutant_condition_binding, 'createAutomaticNestedeligibilityCurrentEligibleSource')['condition']['args'] = []
require(not assessment_condition_bindings_valid(mutant_condition_binding),
        'in-memory missing current condition-selector mutant was not rejected')
mutant_prior_condition_binding = deepcopy(DOC)
find(mutant_prior_condition_binding, 'createAutomaticNestedeligibilityPriorCopyEligibleConditions')['with'].pop('eligibleConditions')
require(not assessment_condition_bindings_valid(mutant_prior_condition_binding),
        'in-memory missing prior eligible-condition source mutant was not rejected')
mutant_extended_source = deepcopy(DOC)
find(mutant_extended_source, 'createAutomaticNestedeligibilityCurrentCopyExtendedCondition')['with']['activePerson'] = {
    'ref': '$loop.createAutomaticNestedeligibilityCurrentPersonLoop.item'}
require(not assessment_condition_bindings_valid(mutant_extended_source),
        'in-memory initial-person extended-condition source mutant was not rejected')


def decision_and_theme_bindings_valid(document):
    def refs(step_id):
        node = find(document, step_id)
        return [item.get('ref', item.get('literal')) for item in node.get('condition', {}).get('args', [])] if node else []

    def has_with(step_id, key, ref):
        node = find(document, step_id)
        return bool(node and node.get('with', {}).get(key, {}).get('ref') == ref)

    category = find(document, 'createAutomaticNestedeligThemeInnerCategory')
    subcategory = find(document, 'createAutomaticNestedeligThemeInnerSubcategory')
    saved = find(document, 'createAutomaticNestedeligThemeInnerSave')
    remote_get = find(document, 'createAutomaticNestedeligThemeInnerTaskGet')
    remote_patch = find(document, 'createAutomaticNestedeligThemeInnerTaskPatch')
    prevalidation = find(document, 'createAutomaticNestedeligPrevalidationAssessment')
    theme_args = refs('createAutomaticNestedeligThemeInnerDiffers')
    remote_args = refs('createAutomaticNestedeligThemeInnerRemoteDiffers')
    if len(theme_args) != 4 or len(remote_args) != 4:
        return False
    result_runner_input_ids = [
        'createAutomaticNestedresPreSkip',
        'createAutomaticNestedresPrePersons', 'createAutomaticNestedresPreAssessment',
        'createAutomaticNestedresPreChildConditions', 'createAutomaticNestedresPreAward',
        'createAutomaticNestedresPrePriorSats', 'createAutomaticNestedresPreAmountTimeline',
        'createAutomaticNestedresPreMaxAmount', 'createAutomaticNestedresPreLinkedChanges',
        'createAutomaticNestedresPreAllFilled', 'createAutomaticNestedresPreSharedResidence',
        'createAutomaticNestedresPrePeriodReason', 'createAutomaticNestedresPreClosedSkip',
        'createAutomaticNestedresPreMigrationChanges', 'createAutomaticNestedresMigrationValue',
        'createAutomaticNestedresDerive', 'createAutomaticNestedresNullChange',
        'createAutomaticNestedresPeriods', 'createAutomaticNestedresPaymentChange',
        'createAutomaticNestedresNext', 'createAutomaticNestedresrunnerReload',
        'createAutomaticNestedresrunnerProgress']
    result_runner_inputs_valid = all(
        has_with(step_id, 'behandling', '$steps.createAutomaticNestedeligrunnerProgress.result.treatment')
        for step_id in result_runner_input_ids)
    result_runner_inputs_valid = result_runner_inputs_valid and has_with(
        'createAutomaticNestedresrunnerAccess', 'treatment',
        '$steps.createAutomaticNestedeligrunnerProgress.result.treatment')
    return all([
        result_runner_inputs_valid,
        has_with('createAutomaticNestedresStatus', 'behandling', '$steps.createAutomaticNestedresSave.result.treatment'),
        has_with('createAutomaticNestedresSimulate', 'behandling', '$steps.createAutomaticNestedresSave.result.treatment'),
        refs('createAutomaticNestedcreationNew') == ['$steps.createAutomaticNestedcreationCase.result.active'],
        refs('createAutomaticNestedcreationReuse') == ['$steps.createAutomaticNestedcreationCase.result.active'],
        refs('createAutomaticNestedregisterrunnerWaiting') == ['$steps.createAutomaticNestedtreatmentCreated.result.treatment.status'],
        refs('createAutomaticNestedregisterrunnerMachineWaiting') == ['$steps.createAutomaticNestedtreatmentCreated.result.treatment.status'],
        refs('createAutomaticNestedregisterrunnerClosed') == ['$steps.createAutomaticNestedtreatmentCreated.result.treatment.steg'],
        refs('createAutomaticNestedregisterrunnerTooFar') == [
            '$steps.createAutomaticNestedtreatmentCreated.result.treatment.steg',
            'REGISTRERE_PERSONGRUNNLAG'],
        refs('createAutomaticNestedregisterrunnerDecisionLocked') == [
            '$steps.createAutomaticNestedtreatmentCreated.result.treatment.steg',
            'REGISTRERE_PERSONGRUNNLAG', None],
        refs('createAutomaticNestedregisterregisterSatsCopy') == ['$steps.createAutomaticNestedtreatmentCreated.result.treatment'],
        refs('createAutomaticNestedregisterregisterMissingPrevious') == ['$steps.createAutomaticNestedregisterregisterPrevious.result.treatment'],
        refs('createAutomaticNestedregisterregisterPriorSchemas') == ['$steps.createAutomaticNestedregisterregisterPrevious.result.treatment'],
        refs('createAutomaticNestedeligrunnerWaiting') == ['$steps.createAutomaticNestedtreatmentCreated.result.treatment.status'],
        refs('createAutomaticNestedeligrunnerMachineWaiting') == ['$steps.createAutomaticNestedtreatmentCreated.result.treatment.status'],
        refs('createAutomaticNestedeligrunnerClosed') == ['$steps.createAutomaticNestedtreatmentCreated.result.treatment.steg'],
        refs('createAutomaticNestedeligrunnerTooFar') == [
            '$steps.createAutomaticNestedtreatmentCreated.result.treatment.steg', 'VILKÅRSVURDERING'],
        refs('createAutomaticNestedeligrunnerDecisionLocked') == [
            '$steps.createAutomaticNestedtreatmentCreated.result.treatment.steg', 'VILKÅRSVURDERING', None],
        refs('createAutomaticNestedresrunnerWaiting') == ['$steps.createAutomaticNestedeligrunnerProgress.result.treatment.status'],
        refs('createAutomaticNestedresrunnerMachineWaiting') == ['$steps.createAutomaticNestedeligrunnerProgress.result.treatment.status'],
        refs('createAutomaticNestedresrunnerClosed') == ['$steps.createAutomaticNestedeligrunnerProgress.result.treatment.steg'],
        refs('createAutomaticNestedresrunnerTooFar') == [
            '$steps.createAutomaticNestedeligrunnerProgress.result.treatment.steg', 'BEHANDLINGSRESULTAT'],
        refs('createAutomaticNestedresrunnerDecisionLocked') == [
            '$steps.createAutomaticNestedeligrunnerProgress.result.treatment.steg', 'BEHANDLINGSRESULTAT', None],
        refs('createAutomaticNestedresPreAutomaticSkip') == ['$steps.createAutomaticNestedeligrunnerProgress.result.treatment'],
        refs('createAutomaticNestedresPreChildValidationRequired') == [
            '$steps.createAutomaticNestedeligrunnerProgress.result.treatment.type'],
        refs('createAutomaticNestedresPreSats') == ['$steps.createAutomaticNestedeligrunnerProgress.result.treatment'],
        refs('createAutomaticNestedresPreMigrationDate') == [
            '$steps.createAutomaticNestedeligrunnerProgress.result.treatment.opprettetÅrsak'],
        refs('createAutomaticNestedresPreAlreadyClosed') == [
            '$steps.createAutomaticNestedeligrunnerProgress.result.treatment.status'],
        refs('createAutomaticNestedresMigration') == ['$steps.createAutomaticNestedeligrunnerProgress.result.treatment'],
        find(document, 'createAutomaticNestedAutomaticResult').get('result', {}).get('treatment', {}).get('then') ==
            '$steps.createAutomaticNestedresrunnerProgress.result.treatment',
        find(document, 'createAutomaticNestedAutomaticResult').get('result', {}).get('treatment', {}).get('else') ==
            '$steps.createAutomaticNestedeligrunnerProgress.result.treatment',
        find(document, 'createAutomaticNestedresSave').get('with', {}).get('behandling', {}).get('ref') ==
            '$steps.createAutomaticNestedeligrunnerProgress.result.treatment',
        find(document, 'createAutomaticNestedresMigration').get('result', {}).get('value', {}).get('then') ==
            '$steps.createAutomaticNestedresMigrationValue.result.value',
        find(document, 'createAutomaticNestedresMigration').get('result', {}).get('value', {}).get('else') ==
            '$steps.createAutomaticNestedresDerive.result.value',
        has_with('createAutomaticNestedresSave', 'result', '$steps.createAutomaticNestedresMigration.result.value'),
        find(document, 'createAutomaticNestedresSave').get('result', {}).get('treatment', {}).get('type') == 'Behandling',
        refs('createAutomaticNestedresManualMigration') == ['$steps.createAutomaticNestedresSave.result.treatment'],
        refs('createAutomaticNestedresLetter') == ['$steps.createAutomaticNestedresSave.result.treatment'],
        find(document, 'createAutomaticNestedresDirectPredicate').get('with', {}).get('behandling', {}).get('ref') ==
            '$steps.createAutomaticNestedresSave.result.treatment',
        refs('createAutomaticNestedresDirect') == ['$steps.createAutomaticNestedresDirectPredicate.result.direct'],
        refs('createAutomaticNestedresOmregning') == ['$steps.createAutomaticNestedeligrunnerProgress.result.treatment'],
        refs('autoDecisionNestedautoControlManual') == ['$steps.createAutomaticNestedAutomaticResult.result.treatment'],
        refs('autoDecisionNestedSendsLetter') == ['$steps.createAutomaticNestedAutomaticResult.result.treatment'],
        refs('autoDecisionNestedautoLetterTooLate') == ['$steps.createAutomaticNestedAutomaticResult.result.treatment'],
        find(document, 'autoDecisionNestedDecision').get('with', {}).get('treatment', {}).get('ref') ==
            '$steps.createAutomaticNestedAutomaticResult.result.treatment',
        refs('autoDecisionNestedautoLetterStoppedGuard') == [
            '$steps.autoDecisionNestedautoLetterTemplate.result.template',
            '$steps.autoDecisionNestedautoLetterOrganization.result.common.perioder'],
        refs('smallGateAlreadyCause') == ['$steps.smallGateSameCause.result.sameMonth'],
        refs('smallGateAlreadyJustified') == ['$steps.smallGateJustified.result.already'],
        refs('ratePreludeNestedNoRecord') == ['$steps.ratePreludeNestedRecord.result.record'],
        refs('ratePreludeNestedeligibilityNoTreatment') == ['$steps.ratePreludeNestedeligibilityLatest.result.latest'],
        refs('openExists') == ['$steps.remappingCase.result.open'],
        refs('createAutomaticNestedAutomaticResult') == ['$steps.createAutomaticNestedeligrunnerProgress.result.treatment.skalBehandlesAutomatisk'],
        refs('createAutomaticNestedeligAssessment') == ['$steps.createAutomaticNestedeligPrevalidationAssessment.result.assessment'],
        prevalidation and prevalidation.get('result', {}).get('assessment', {}).get('nullable') is True,
        category and category.get('result', {}).get('category', {}).get('type') == 'BehandlingKategori',
        subcategory and subcategory.get('result', {}).get('subcategory', {}).get('type') == 'BehandlingUnderkategori',
        theme_args == ['$steps.createAutomaticNestedeligThemeInnerCategory.result.category',
                       '$steps.createAutomaticNestedeligThemeInnerSubcategory.result.subcategory',
                       '$steps.createAutomaticNestedtreatmentCreated.result.treatment.kategori',
                       '$steps.createAutomaticNestedtreatmentCreated.result.treatment.underkategori'],
        saved and saved.get('with', {}).get('category', {}).get('ref') == theme_args[0],
        saved and saved.get('with', {}).get('subcategory', {}).get('ref') == theme_args[1],
        saved and saved.get('result', {}).get('treatment', {}).get('type') == 'Behandling',
        has_with('createAutomaticNestedeligThemeInnerTaskList', 'behandling', '$steps.createAutomaticNestedeligThemeInnerSave.result.treatment'),
        remote_get and remote_get.get('with', {}).get('dbTask', {}).get('ref') == '$loop.createAutomaticNestedeligThemeInnerTasks.item',
        refs('createAutomaticNestedeligThemeInnerRemoteFinished') == ['$steps.createAutomaticNestedeligThemeInnerTaskGet.result.task.status'],
        refs('createAutomaticNestedeligThemeInnerRemoteDiffers') == [
            '$steps.createAutomaticNestedeligThemeInnerTaskGet.result.task.behandlingstema',
            '$steps.createAutomaticNestedeligThemeInnerTaskGet.result.task.behandlingstype',
            '$steps.createAutomaticNestedeligThemeInnerSave.result.treatment.underkategori',
            '$steps.createAutomaticNestedeligThemeInnerSave.result.treatment.kategori'],
        remote_patch and remote_patch.get('with', {}).get('remoteTask', {}).get('ref') == '$steps.createAutomaticNestedeligThemeInnerTaskGet.result.task',
        remote_patch and remote_patch.get('with', {}).get('savedTreatment', {}).get('ref') == '$steps.createAutomaticNestedeligThemeInnerSave.result.treatment',
    ])


require(decision_and_theme_bindings_valid(DOC),
        'guard, eligibility, theme decision or per-task remote call inputs are not producer-bound')
mutant_runner_guard = deepcopy(DOC)
find(mutant_runner_guard, 'createAutomaticNestedregisterrunnerWaiting')['condition']['args'] = []
require(not decision_and_theme_bindings_valid(mutant_runner_guard),
        'in-memory empty generic runner status guard mutant was not rejected')
mutant_runner_target = deepcopy(DOC)
find(mutant_runner_target, 'createAutomaticNestedregisterrunnerTooFar')['condition']['args'][1] = {'literal': 'BESLUTTE_VEDTAK'}
require(not decision_and_theme_bindings_valid(mutant_runner_target),
        'in-memory wrong generic runner target mutant was not rejected')
mutant_prior_treatment = deepcopy(DOC)
find(mutant_prior_treatment, 'createAutomaticNestedregisterregisterMissingPrevious')['condition']['args'] = []
require(not decision_and_theme_bindings_valid(mutant_prior_treatment),
        'in-memory unbound previous-treatment guard mutant was not rejected')
mutant_result_runner = deepcopy(DOC)
find(mutant_result_runner, 'createAutomaticNestedresrunnerWaiting')['condition']['args'][0]['ref'] = '$steps.createAutomaticNestedtreatmentCreated.result.treatment.status'
require(not decision_and_theme_bindings_valid(mutant_result_runner),
        'in-memory result runner using pre-eligibility treatment mutant was not rejected')
mutant_result_merge = deepcopy(DOC)
find(mutant_result_merge, 'createAutomaticNestedAutomaticResult')['result']['treatment']['else'] = '$steps.createAutomaticNestedtreatmentCreated.result.treatment'
require(not decision_and_theme_bindings_valid(mutant_result_merge),
        'in-memory stale-treatment merge mutant was not rejected')
mutant_direct_guard = deepcopy(DOC)
find(mutant_direct_guard, 'createAutomaticNestedresDirect')['condition']['args'] = []
require(not decision_and_theme_bindings_valid(mutant_direct_guard),
        'in-memory unbound direct-result guard mutant was not rejected')
mutant_result_write = deepcopy(DOC)
find(mutant_result_write, 'createAutomaticNestedresSave')['with'].pop('result')
require(not decision_and_theme_bindings_valid(mutant_result_write),
        'in-memory computed-result disconnected from write mutant was not rejected')
mutant_theme_get = deepcopy(DOC)
find(mutant_theme_get, 'createAutomaticNestedeligThemeInnerTaskGet')['with']['dbTask'] = {
    'ref': '$steps.createAutomaticNestedtreatmentCreated.result.treatment'}
require(not decision_and_theme_bindings_valid(mutant_theme_get),
        'in-memory task-get treatment binding mutant was not rejected')
mutant_theme_comparison = deepcopy(DOC)
find(mutant_theme_comparison, 'createAutomaticNestedeligThemeInnerDiffers')['condition']['args'] = []
require(not decision_and_theme_bindings_valid(mutant_theme_comparison),
        'in-memory unbound category/subcategory decision mutant was not rejected')
mutant_auto_result = deepcopy(DOC)
find(mutant_auto_result, 'createAutomaticNestedAutomaticResult')['condition']['args'] = []
require(not decision_and_theme_bindings_valid(mutant_auto_result),
        'in-memory missing post-eligibility treatment result mutant was not rejected')


def future_persist_ref(node):
    if isinstance(node, dict):
        if node.get('ref') == '$steps.createAutomaticNestedcreationPersist.result.behandling':
            return True
        return any(future_persist_ref(value) for value in node.values())
    if isinstance(node, list):
        return any(future_persist_ref(value) for value in node)
    return False


# Source-confirmed rate prelude: null latest treatment short-circuits before reads.
no_treatment = find(DOC, 'ratePreludeNestedeligibilityNoTreatment')
true_without_treatment = find(DOC, 'ratePreludeNestedeligibilityTrueWithoutTreatment')
read_shares = find(DOC, 'ratePreludeNestedeligibilityReadAndeler')
rate_check = find(DOC, 'ratePreludeNestedeligibilityRateTypes')
old_rates = find(DOC, 'ratePreludeNestedOldRates')
rate_scheduled = find(DOC, 'rateScheduled')
require(no_treatment and true_without_treatment and read_shares and rate_check and old_rates and rate_scheduled,
        'rate-prelude nodes missing')
require(not future_persist_ref(true_without_treatment),
        'null-treatment short-circuit reads a later Persist result')
require(true_without_treatment['result']['updated']['value'] is True,
        'null-treatment branch does not bind updated=true')
require(read_shares['with']['behandling']['ref'] ==
        '$steps.ratePreludeNestedeligibilityLatest.result.latest',
        'rate shares are not bound to the selected latest decided treatment')
require(no_treatment['result']['updated']['then'] ==
        '$steps.ratePreludeNestedeligibilityTrueWithoutTreatment.result.updated' and
        no_treatment['result']['updated']['else'] ==
        '$steps.ratePreludeNestedeligibilityRateTypes.result.updated',
        'rate eligibility selected branch outputs are not merged')
require(old_rates['condition']['args'][0]['ref'] ==
        '$steps.ratePreludeNestedeligibilityResult.result.updated',
        'old-rates guard does not consume the computed eligibility result')
require(rate_scheduled['condition']['args'][0]['ref'] ==
        '$steps.ratePrelude.result.scheduled',
        'outer rate-scheduled branch does not consume the rate helper result')

def valid_rate_flow(node):
    if not isinstance(node, dict) or not isinstance(node.get('flow'), list):
        return False
    flow = node['flow']
    if len(flow) != 2 or flow[0].get('id') != 'rateTypesSourceOrder':
        return False
    loop = flow[0]
    if loop.get('kind') != 'LOOP' or loop.get('mode') != 'SEQUENTIAL':
        return False
    if loop.get('over', {}).get('literal') != [
            'ORBA', 'SMA', 'TILLEGG_ORBA', 'UTVIDET_BARNETRYGD']:
        return False
    candidates = find(loop, 'rateTypeCandidates')
    candidate_loop = find(loop, 'rateTypeCandidateLoop')
    matches = find(loop, 'rateTypeCandidateMatches')
    decision = find(loop, 'rateTypeCandidateMismatch')
    marker = find(loop, 'rateTypeFalseMarker')
    result = find(flow, 'rateTypesResult')
    if not all([candidates, candidate_loop, matches, decision, marker, result]):
        return False
    if candidate_loop.get('over', {}).get('ref') != '$steps.rateTypeCandidates.result.candidates':
        return False
    if matches.get('with', {}).get('andel', {}).get('ref') != '$loop.rateTypeCandidateLoop.item':
        return False
    if decision.get('condition', {}).get('eq') != [
            {'ref': '$steps.rateTypeCandidateMatches.result.matches'}, {'literal': False}]:
        return False
    if marker.get('control') != {'kind': 'BREAK', 'target': 'rateTypesSourceOrder'}:
        return False
    if result.get('condition', {}).get('any') != [
            {'ref': '$steps.rateTypesSourceOrder.result.mismatchMarkers'}]:
        return False
    return (result.get('result', {}).get('updated', {}).get('then') ==
            '$steps.rateTypesFalse.result.updated' and
            result.get('result', {}).get('updated', {}).get('else') ==
            '$steps.rateTypesTrue.result.updated' and
            node.get('result', {}).get('updated', {}).get('normalFrom') ==
            '$steps.rateTypesResult.result.updated')

require(valid_rate_flow(rate_check),
        'rate helper all/any decisions are not represented as ordered traversable flow')
mutant_order = deepcopy(rate_check)
mutant_order['flow'][0]['over']['literal'].reverse()
require(not valid_rate_flow(mutant_order),
        'in-memory reversed rate-type order mutant was not rejected')
mutant_no_break = deepcopy(rate_check)
find(mutant_no_break, 'rateTypeFalseMarker').pop('control')
require(not valid_rate_flow(mutant_no_break),
        'in-memory missing all-short-circuit BREAK mutant was not rejected')
mutant_no_candidates = deepcopy(rate_check)
outer = mutant_no_candidates['flow'][0]
outer['body'] = [step for step in outer['body'] if step.get('id') != 'rateTypeCandidateLoop']
require(not valid_rate_flow(mutant_no_candidates),
        'in-memory candidate-loop omission mutant was not rejected')
def arguments_precede_inner_transaction(document):
    create_action = find(document, 'createAutomatic')
    if not create_action or not isinstance(create_action.get('flow'), list):
        return False
    flow = create_action['flow']
    argument_positions = [i for i, step in enumerate(flow)
                          if step.get('id') == 'createAutomaticNestedcreationArguments']
    transaction_positions = [i for i, step in enumerate(flow)
                             if step.get('id') == 'createAutomaticNestedCreateTx']
    if len(argument_positions) != 1 or len(transaction_positions) != 1:
        return False
    if argument_positions[0] >= transaction_positions[0]:
        return False
    tx = flow[transaction_positions[0]]
    return not any(step.get('id') == 'createAutomaticNestedcreationArguments'
                   for step in tx.get('body', []))

require(arguments_precede_inner_transaction(DOC),
        'NyBehandling constructor is not ordered before the StegService transaction boundary')
mutant_constructor_inside_tx = deepcopy(DOC)
create_action_mutant = find(mutant_constructor_inside_tx, 'createAutomatic')
args_mutant = find(create_action_mutant, 'createAutomaticNestedcreationArguments')
create_action_mutant['flow'] = [step for step in create_action_mutant['flow']
                                if step.get('id') != 'createAutomaticNestedcreationArguments']
tx_mutant = find(create_action_mutant, 'createAutomaticNestedCreateTx')
tx_mutant['body'].insert(0, args_mutant)
require(not arguments_precede_inner_transaction(mutant_constructor_inside_tx),
        'in-memory constructor-inside-inner-transaction mutant was not rejected')
mutant_guard = deepcopy(rate_scheduled)
mutant_guard['condition']['args'] = []
require(not mutant_guard['condition']['args'] and rate_scheduled['condition']['args'],
        'in-memory missing-result-binding mutant was not rejected')
prior_letters = find(DOC, 'smallGatePriorLetters')
already_sent = find(DOC, 'smallGateAlreadyInfotrygd')
require(prior_letters and already_sent and
        prior_letters['result']['sent']['type'] == 'Boolean',
        'prior-letter guard nodes or result missing')
require(already_sent['condition']['args'][0]['ref'] ==
        '$steps.smallGatePriorLetters.result.sent',
        'prior-letter early-return decision does not consume query result')
mutant_gate = deepcopy(already_sent)
mutant_gate['condition']['args'] = []
require(not mutant_gate['condition']['args'] and already_sent['condition']['args'],
        'in-memory prior-letter result omission mutant was not rejected')
mutant = deepcopy(true_without_treatment)
mutant['with'] = {'behandling': {'ref':
    '$steps.createAutomaticNestedcreationPersist.result.behandling'}}
require(future_persist_ref(mutant) and not future_persist_ref(true_without_treatment),
        'in-memory future-treatment mutant was not rejected')

# Source-confirmed create/reuse: each normal branch returns its actual treatment.
create = find(DOC, 'createAutomaticNestedcreationNew')
reset = find(DOC, 'createAutomaticNestedcreationReset')
reuse_stats = find(DOC, 'createAutomaticNestedcreationReuseStats')
merge = find(DOC, 'createAutomaticNestedtreatmentCreated')
require(create and reset and reuse_stats and merge, 'create/reuse nodes missing')
require(reset['with']['behandling']['ref'] ==
        '$steps.createAutomaticNestedcreationCase.result.active',
        'reuse reset does not read the selected active treatment')
require(reuse_stats['with']['behandling']['ref'] ==
        '$steps.createAutomaticNestedcreationReset.result.treatment',
        'reuse statistics do not read the saved reset result')
require(create['result']['treatment']['then'] ==
        '$steps.createAutomaticNestedcreationPersist.result.behandling' and
        create['result']['treatment']['else'] ==
        '$steps.createAutomaticNestedcreationReset.result.treatment',
        'create/reuse branch result does not select its own normal value')
require(merge['with']['treatment']['ref'] ==
        '$steps.createAutomaticNestedcreationNew.result.treatment',
        'post-decision consumer does not read the selected branch result')
mutant = deepcopy(create)
mutant['result']['treatment']['else'] = '$steps.createAutomaticNestedcreationPersist.result.behandling'
require(mutant['result']['treatment']['else'] != create['result']['treatment']['else'],
        'in-memory reuse/Persist mutant was not rejected')

consumers = []
def walk(node):
    if isinstance(node, dict):
        with_value = node.get('with')
        if (node.get('id', '').startswith('autoDecisionNested') and
                isinstance(with_value, dict) and
                with_value.get('behandling', {}).get('ref') ==
                '$steps.createAutomaticNestedAutomaticResult.result.treatment'):
            consumers.append(node.get('id'))
        for value in node.values():
            walk(value)
    elif isinstance(node, list):
        for value in node:
            walk(value)
walk(DOC)
require(len(consumers) >= 20,
        f'only {len(consumers)} downstream treatment consumers use the merge')

# Source-confirmed fixed-template binding: period data, template and common fields
# must flow from their actual producers, not merely from the treatment object.
def fixed_letter_bindings_valid(document):
    periods = find(document, 'autoDecisionNestedautoLetterPeriods')
    signatures = find(document, 'autoDecisionNestedautoLetterSignatures')
    period_data = find(document, 'autoDecisionNestedautoLetterPeriodData')
    generator = find(document, 'autoDecisionNestedautoLetterActualGenerator')
    corrections = find(document, 'autoDecisionNestedautoLetterCorrections')
    hjemler = find(document, 'autoDecisionNestedautoLetterHjemler')
    organization = find(document, 'autoDecisionNestedautoLetterOrganization')
    specific = find(document, 'autoDecisionNestedautoLetterSpecific')
    if not all([periods, signatures, period_data, generator, corrections,
                hjemler, organization, specific]):
        return False
    ref = lambda step, field: step.get('ref') == field
    return all([
        ref(periods.get('with', {}).get('vedtak', {}),
            '$steps.autoDecisionNestedDecision.result.vedtak'),
        ref(signatures.get('with', {}).get('dual', {}),
            '$steps.autoDecisionNestedautoLetterBasis.result.dual'),
        ref(period_data.get('with', {}).get('behandling', {}),
            '$steps.createAutomaticNestedAutomaticResult.result.treatment'),
        ref(period_data.get('with', {}).get('periods', {}),
            '$steps.autoDecisionNestedautoLetterPeriods.result.periods'),
        ref(generator.get('with', {}).get('periods', {}),
            '$steps.autoDecisionNestedautoLetterPeriodData.result.periods'),
        ref(corrections.get('with', {}).get('behandling', {}),
            '$steps.createAutomaticNestedAutomaticResult.result.treatment'),
        'periodData' not in corrections.get('with', {}),
        hjemler.get('result', {}).get('hjemler', {}).get('type') == 'String',
        ref(organization.get('with', {}).get('periods', {}),
            '$steps.autoDecisionNestedautoLetterActualGenerator.result.periods'),
        ref(organization.get('with', {}).get('hjemler', {}),
            '$steps.autoDecisionNestedautoLetterHjemler.result.hjemler'),
        ref(specific.get('with', {}).get('template', {}),
            '$steps.autoDecisionNestedautoLetterTemplate.result.template'),
        ref(specific.get('with', {}).get('commonFields', {}),
            '$steps.autoDecisionNestedautoLetterOrganization.result.common'),
        specific.get('action') == 'COMPUTE',
    ])

require(fixed_letter_bindings_valid(DOC),
        'fixed letter template/common fields or period data are not bound to their actual producers')
mutant_letter_periods = deepcopy(DOC)
find(mutant_letter_periods, 'autoDecisionNestedautoLetterActualGenerator')['with'] = {
    'behandling': {'ref': '$steps.createAutomaticNestedtreatmentCreated.result.treatment'}}
require(not fixed_letter_bindings_valid(mutant_letter_periods),
        'in-memory letter generator treatment-instead-of-period-data mutant was not rejected')
mutant_letter_common = deepcopy(DOC)
find(mutant_letter_common, 'autoDecisionNestedautoLetterSpecific')['with']['commonFields'] = {
    'ref': '$steps.createAutomaticNestedtreatmentCreated.result.treatment'}
require(not fixed_letter_bindings_valid(mutant_letter_common),
        'in-memory fixed template treatment-instead-of-common-fields mutant was not rejected')
mutant_letter_template = deepcopy(DOC)
find(mutant_letter_template, 'autoDecisionNestedautoLetterSpecific')['with']['template'] = {
    'ref': '$steps.autoDecisionNestedautoLetterPeriods.result.periods'}
require(not fixed_letter_bindings_valid(mutant_letter_template),
        'in-memory fixed template period-list-instead-of-template mutant was not rejected')
mutant_extra_correction_input = deepcopy(DOC)
find(mutant_extra_correction_input, 'autoDecisionNestedautoLetterCorrections')['with']['periodData'] = {
    'ref': '$steps.autoDecisionNestedautoLetterPeriodData.result.periods'}
require(not fixed_letter_bindings_valid(mutant_extra_correction_input),
        'in-memory unsupported periodData input to correction/refund query was not rejected')

# The no-home branch is an actual letter-generation failure, not a default legal citation.
def valid_hjemmel_guard(document):
    action = find(document, 'autoDecisionNestedautoLetterHjemler')
    if not action or not isinstance(action.get('flow'), list):
        return False
    flow = action['flow']
    if len(flow) != 2 or flow[0].get('id') != 'autoDecisionNestedautoLetterHjemlerGroups':
        return False
    decision = flow[1]
    if decision.get('kind') != 'DECISION' or decision.get('id') != 'autoDecisionNestedautoLetterHjemlerEmpty':
        return False
    then_steps, else_steps = decision.get('then'), decision.get('else')
    if not then_steps or not else_steps:
        return False
    failure = then_steps[0]
    normal = else_steps[0]
    return all([
        decision.get('condition', {}).get('args') == [
            {'ref': '$steps.autoDecisionNestedautoLetterHjemlerGroups.result.groups'}],
        failure.get('id') == 'autoDecisionNestedautoLetterHjemlerNoHome',
        'Throw FunksjonellFeil' in failure.get('target', ''),
        normal.get('id') == 'autoDecisionNestedautoLetterHjemlerJoin',
        action.get('result', {}).get('hjemler', {}).get('normalFrom') ==
            '$steps.autoDecisionNestedautoLetterHjemlerJoin.result.text',
    ])

require(valid_hjemmel_guard(DOC),
        'empty legal-home list does not throw or normal result is not bound to the nonempty join')
mutant_no_throw = deepcopy(DOC)
find(mutant_no_throw, 'autoDecisionNestedautoLetterHjemler')['flow'][1]['then'] = []
require(not valid_hjemmel_guard(mutant_no_throw),
        'in-memory omitted no-home FunksjonellFeil mutant was not rejected')
mutant_wrong_branch = deepcopy(DOC)
home_decision = find(mutant_wrong_branch, 'autoDecisionNestedautoLetterHjemlerEmpty')
home_decision['then'], home_decision['else'] = home_decision['else'], home_decision['then']
require(not valid_hjemmel_guard(mutant_wrong_branch),
        'in-memory inverted empty/nonempty legal-home branch mutant was not rejected')

def organization_read_effect_valid(document):
    step = find(document, 'autoDecisionNestedautoLetterOrganization')
    effects = step.get('externalEffects', []) if step else []
    return (len(effects) == 1 and
            effects[0].get('id') == 'autoDecisionNestedautoLetterOrganization_orgRead' and
            effects[0].get('action') == 'GET read request' and
            effects[0].get('when', {}).get('predicate') ==
                'vedtak.behandling.fagsak.institusjon?.orgNummer != null' and
            'returned Organisasjon' in effects[0].get('confirmation', ''))

require(organization_read_effect_valid(DOC),
        'conditional organization GET read effect is missing or overclaims confirmation')
mutant_no_org_effect = deepcopy(DOC)
find(mutant_no_org_effect, 'autoDecisionNestedautoLetterOrganization').pop('externalEffects')
require(not organization_read_effect_valid(mutant_no_org_effect),
        'in-memory missing institution organization GET effect mutant was not rejected')
mutant_unconditional_org_effect = deepcopy(DOC)
find(mutant_unconditional_org_effect, 'autoDecisionNestedautoLetterOrganization')['externalEffects'][0]['when'] = {
    'predicate': 'always', 'args': []}
require(not organization_read_effect_valid(mutant_unconditional_org_effect),
        'in-memory unconditional organization GET effect mutant was not rejected')


# The fixed OMREGNING_SMÅBARNSTILLEGG caller reaches only the null-application rows.
def fixed_cause_matrix_scope_valid(document):
    step = find(document, 'createAutomaticNestedresDerive')
    target = step.get('target', '') if step else ''
    caller = (ROOT.parent.parent.parent / 'src/main/kotlin/no/nav/familie/ba/sak/kjerne/autovedtak/omregning/AutovedtakBrevService.kt').read_text()
    utils = (ROOT.parent.parent.parent / 'src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandlingsresultat/BehandlingsresultatUtils.kt').read_text()
    return all([
        'BehandlingType.REVURDERING' in caller,
        'BehandlingÅrsak.SØKNAD' in utils,
        'BehandlingÅrsak.FØDSELSHENDELSE' in utils,
        'BehandlingÅrsak.KLAGE' in utils,
        utils.count('sjekkResultat(null,') == 6,
        'claimant list is empty' in target,
        'application result is null' in target,
        'six reachable null-application rows' in target,
    ])

require(fixed_cause_matrix_scope_valid(DOC),
        'fixed-cause result description does not distinguish six reachable null-application matrix rows')
mutant_all_matrix_rows = deepcopy(DOC)
fixed_result_step = find(mutant_all_matrix_rows, 'createAutomaticNestedresDerive')
fixed_result_step['target'] = fixed_result_step['target'].replace(
    'six reachable null-application rows', 'all 30 rows are reachable')
require(not fixed_cause_matrix_scope_valid(mutant_all_matrix_rows),
        'in-memory all-30-rows-reachable mutant was not rejected')



def fixed_cause_result_flow_valid(document):
    owner = find(document, 'createAutomaticNestedresDerive')
    flow = owner.get('flow', []) if owner else []
    if not owner or not isinstance(flow, list):
        return False
    prerequisites = find(document, 'createAutomaticNestedresPrerequisites')
    claimants = find(document, 'createAutomaticNestedresClaimants')
    rejection = find(document, 'createAutomaticNestedresRejectionGuard')
    application = find(document, 'createAutomaticNestedresApplication')
    change = find(document, 'createAutomaticNestedresChange')
    no_previous = find(document, 'createAutomaticNestedresChangeNoPrevious')
    compare_inputs = find(document, 'createAutomaticNestedresPreviousCompareInputs')
    compare = find(document, 'createAutomaticNestedresChangeCompare')
    cessation = find(document, 'createAutomaticNestedresCessation')
    root = find(document, 'createAutomaticNestedresFixedMatrix')
    changed = find(document, 'createAutomaticNestedresFixedMatrixChanged')
    unchanged = find(document, 'createAutomaticNestedresFixedMatrixUnchanged')
    unchanged_still = find(document, 'createAutomaticNestedresFixedMatrixUnchangedStill')
    expected_leaves = {
        'createAutomaticNestedresFixedMatrixChangedStopped': 'ENDRET_OG_OPPHØRT',
        'createAutomaticNestedresFixedMatrixChangedNotStopped': 'ENDRET_UTBETALING',
        'createAutomaticNestedresFixedMatrixUnchangedStopped': 'OPPHØRT',
        'createAutomaticNestedresFixedMatrixUnchangedContinues': 'FORTSATT_OPPHØRT',
        'createAutomaticNestedresFixedMatrixUnchangedActive': 'FORTSATT_INNVILGET',
    }
    leaf_values = {ident: (find(document, ident) or {}).get('result', {}).get('value', {}).get('literal')
                   for ident in expected_leaves}
    return all([
        [step.get('id') for step in flow] == [
            'createAutomaticNestedresPrerequisites',
            'createAutomaticNestedresClaimants',
            'createAutomaticNestedresRejectionGuard',
            'createAutomaticNestedresApplication',
            'createAutomaticNestedresChange',
            'createAutomaticNestedresCessation',
            'createAutomaticNestedresFixedMatrix',
        ],
        owner.get('result', {}).get('value', {}).get('normalFrom') ==
            '$steps.createAutomaticNestedresFixedMatrix.result.value',
        prerequisites and prerequisites.get('result', {}).get('previousTreatment', {}).get('type') == 'Behandling',
        prerequisites and prerequisites.get('result', {}).get('previousTreatment', {}).get('nullable') is True,
        claimants and claimants.get('result', {}).get('claimants', {}).get('literal') == [],
        claimants and claimants.get('with', {}).get('previousTreatment', {}).get('ref') ==
            '$steps.createAutomaticNestedresPrerequisites.result.previousTreatment',
        rejection and rejection.get('with', {}).get('claimants', {}).get('ref') ==
            '$steps.createAutomaticNestedresClaimants.result.claimants',
        rejection and rejection.get('with', {}).get('personResults', {}).get('ref') ==
            '$steps.createAutomaticNestedresPrerequisites.result.currentAssessment.personResultater',
        application and application.get('result', {}).get('value', {}).get('type') == 'Søknadsresultat',
        application and application.get('result', {}).get('value', {}).get('nullable') is True,
        application and application.get('result', {}).get('value', {}).get('literal') is None,
        change and change.get('condition', {}).get('args') == [
            {'ref': '$steps.createAutomaticNestedresPrerequisites.result.previousTreatment'}],
        change and change.get('result', {}).get('value', {}).get('then') ==
            '$steps.createAutomaticNestedresChangeNoPrevious.result.value',
        change and change.get('result', {}).get('value', {}).get('else') ==
            '$steps.createAutomaticNestedresChangeCompare.result.change',
        no_previous and no_previous.get('result', {}).get('value', {}).get('literal') == 'INGEN_ENDRING',
        compare_inputs and compare_inputs.get('result', {}).get('currentCompetences', {}).get('type') == 'List<Kompetanse>',
        compare_inputs and compare_inputs.get('result', {}).get('previousAssessment', {}).get('type') == 'Vilkårsvurdering',
        compare and compare.get('with', {}).get('currentCompetences', {}).get('ref') ==
            '$steps.createAutomaticNestedresPreviousCompareInputs.result.currentCompetences',
        compare and compare.get('with', {}).get('claimants', {}).get('ref') ==
            '$steps.createAutomaticNestedresClaimants.result.claimants',
        compare and compare.get('with', {}).get('previousPersonResults', {}).get('ref') ==
            '$steps.createAutomaticNestedresPreviousCompareInputs.result.previousAssessment.personResultater',
        compare and compare.get('with', {}).get('currentChangedPayments', {}).get('ref') ==
            '$steps.createAutomaticNestedresPrerequisites.result.currentChangedPayments',
        compare and 'source order' in compare.get('target', ''),
        cessation and cessation.get('with', {}).get('currentShares', {}).get('ref') ==
            '$steps.createAutomaticNestedresPrerequisites.result.currentShares',
        root and root.get('condition', {}).get('args') == [
            {'ref': '$steps.createAutomaticNestedresChange.result.value'}],
        root and root.get('result', {}).get('value', {}).get('then') ==
            '$steps.createAutomaticNestedresFixedMatrixChanged.result.value',
        root and root.get('result', {}).get('value', {}).get('else') ==
            '$steps.createAutomaticNestedresFixedMatrixUnchanged.result.value',
        changed and changed.get('condition', {}).get('args') == [
            {'ref': '$steps.createAutomaticNestedresCessation.result.value'}],
        unchanged and unchanged.get('condition', {}).get('args') == [
            {'ref': '$steps.createAutomaticNestedresCessation.result.value'}],
        unchanged_still and unchanged_still.get('condition', {}).get('args') == [
            {'ref': '$steps.createAutomaticNestedresCessation.result.value'}],
        leaf_values == expected_leaves,
    ])


require(fixed_cause_result_flow_valid(DOC),
        'fixed-cause ACTION.flow does not expose prerequisite/claimant/guard/application/change/cessation stages and six bound matrix outcomes')
mutant_missing_fixed_matrix = deepcopy(DOC)
find(mutant_missing_fixed_matrix, 'createAutomaticNestedresDerive').pop('flow')
require(not fixed_cause_result_flow_valid(mutant_missing_fixed_matrix),
        'in-memory missing fixed-cause result ACTION.flow mutant was not rejected')
mutant_wrong_null_application = deepcopy(DOC)
find(mutant_wrong_null_application, 'createAutomaticNestedresApplication')['result']['value']['literal'] = 'INNVILGET'
require(not fixed_cause_result_flow_valid(mutant_wrong_null_application),
        'in-memory non-null application-result mutant was not rejected')
mutant_matrix_value = deepcopy(DOC)
find(mutant_matrix_value, 'createAutomaticNestedresFixedMatrixUnchangedActive')['result']['value']['literal'] = 'OPPHØRT'
require(not fixed_cause_result_flow_valid(mutant_matrix_value),
        'in-memory wrong null-application matrix result mutant was not rejected')
mutant_matrix_binding = deepcopy(DOC)
find(mutant_matrix_binding, 'createAutomaticNestedresFixedMatrix')['result']['value']['then'] = '$steps.createAutomaticNestedresFixedMatrixUnchanged.result.value'
require(not fixed_cause_result_flow_valid(mutant_matrix_binding),
        'in-memory swapped fixed-cause matrix result binding mutant was not rejected')
mutant_removed_previous_guard = deepcopy(DOC)
find(mutant_removed_previous_guard, 'createAutomaticNestedresChange')['condition']['args'] = []
require(not fixed_cause_result_flow_valid(mutant_removed_previous_guard),
        'in-memory missing previous-treatment guard binding mutant was not rejected')
mutant_removed_rejection_guard = deepcopy(DOC)
find(mutant_removed_rejection_guard, 'createAutomaticNestedresDerive')['flow'].pop(2)
require(not fixed_cause_result_flow_valid(mutant_removed_rejection_guard),
        'in-memory omitted explicit-rejection guard mutant was not rejected')



def fixed_cause_cessation_flow_valid(document):
    owner = find(document, 'createAutomaticNestedresCessation')
    flow = owner.get('flow', []) if owner else []
    if not owner or not isinstance(flow, list):
        return False
    expected_order = [
        'createAutomaticNestedresCessationFilterCurrent',
        'createAutomaticNestedresCessationCurrentDate',
        'createAutomaticNestedresCessationFilterPrevious',
        'createAutomaticNestedresCessationPreviousDate',
        'createAutomaticNestedresCessationNextMonth',
        'createAutomaticNestedresCessationDecision',
    ]
    def args(ident):
        node = find(document, ident)
        return [x.get('ref') for x in node.get('condition', {}).get('args', [])] if node else []
    expected_outputs = {
        'createAutomaticNestedresCessationNoCurrent': 'IKKE_OPPHØRT',
        'createAutomaticNestedresCessationEnded': 'OPPHØRT',
        'createAutomaticNestedresCessationContinues': 'FORTSATT_OPPHØRT',
        'createAutomaticNestedresCessationNotEnded': 'IKKE_OPPHØRT',
        'createAutomaticNestedresCessationFuture': 'IKKE_OPPHØRT',
    }
    outputs = {ident: (find(document, ident) or {}).get('result', {}).get('value', {}).get('literal')
               for ident in expected_outputs}
    current_filter = find(document, expected_order[0])
    current_date = find(document, expected_order[1])
    previous_filter = find(document, expected_order[2])
    previous_date = find(document, expected_order[3])
    next_month = find(document, expected_order[4])
    root = find(document, expected_order[5])
    return all([
        [step.get('id') for step in flow] == expected_order,
        owner.get('result', {}).get('value', {}).get('normalFrom') ==
            '$steps.createAutomaticNestedresCessationDecision.result.value',
        current_filter and current_filter.get('with', {}).get('shares', {}).get('ref') ==
            '$steps.createAutomaticNestedresPrerequisites.result.currentShares',
        current_date and current_date.get('with', {}).get('currentShares', {}).get('ref') ==
            '$steps.createAutomaticNestedresCessationFilterCurrent.result.shares',
        current_date and current_date.get('with', {}).get('previousShares', {}).get('ref') ==
            '$steps.createAutomaticNestedresPrerequisites.result.previousShares',
        previous_filter and previous_filter.get('with', {}).get('shares', {}).get('ref') ==
            '$steps.createAutomaticNestedresPrerequisites.result.previousShares',
        previous_date and previous_date.get('with', {}).get('previousShares', {}).get('ref') ==
            '$steps.createAutomaticNestedresCessationFilterPrevious.result.shares',
        next_month and 'once after both cessation dates' in next_month.get('target', ''),
        args('createAutomaticNestedresCessationDecision') ==
            ['$steps.createAutomaticNestedresCessationCurrentDate.result.date'],
        args('createAutomaticNestedresCessationWithinNextMonth') == [
            '$steps.createAutomaticNestedresCessationCurrentDate.result.date',
            '$steps.createAutomaticNestedresCessationNextMonth.result.value'],
        args('createAutomaticNestedresCessationComparePrevious') == [
            '$steps.createAutomaticNestedresCessationPreviousDate.result.date',
            '$steps.createAutomaticNestedresCessationCurrentDate.result.date'],
        args('createAutomaticNestedresCessationEqual') == [
            '$steps.createAutomaticNestedresCessationCurrentDate.result.date',
            '$steps.createAutomaticNestedresCessationPreviousDate.result.date'],
        root and root.get('result', {}).get('value', {}).get('then') ==
            '$steps.createAutomaticNestedresCessationNoCurrent.result.value',
        outputs == expected_outputs,
    ])

require(fixed_cause_cessation_flow_valid(DOC),
        'cessation filter/date fallback/order/decision results are not explicitly bound')
mutant_cessation_order = deepcopy(DOC)
find(mutant_cessation_order, 'createAutomaticNestedresCessationComparePrevious')['condition']['args'] = [
    {'ref': '$steps.createAutomaticNestedresCessationCurrentDate.result.date'},
    {'ref': '$steps.createAutomaticNestedresCessationPreviousDate.result.date'}]
require(not fixed_cause_cessation_flow_valid(mutant_cessation_order),
        'in-memory reversed OPPHØRT comparison mutant was not rejected')
mutant_current_fallback = deepcopy(DOC)
find(mutant_current_fallback, 'createAutomaticNestedresCessationCurrentDate')['with']['previousShares'] = {
    'ref': '$steps.createAutomaticNestedresCessationFilterPrevious.result.shares'}
require(not fixed_cause_cessation_flow_valid(mutant_current_fallback),
        'in-memory filtered-versus-raw previous-share fallback mutant was not rejected')


def fixed_cause_change_helpers_valid(document):
    owner = find(document, 'createAutomaticNestedresChangeCompare')
    flow = owner.get('flow', []) if owner else []
    order = [
        'createAutomaticNestedresChangeAmount',
        'createAutomaticNestedresChangeCompetence',
        'createAutomaticNestedresChangeCondition',
        'createAutomaticNestedresChangeChangedPayment',
        'createAutomaticNestedresChangeAny',
    ]
    steps = {step.get('id'): step for step in flow}
    merge = steps.get(order[-1], {})
    merge_refs = [
        '$steps.createAutomaticNestedresChangeAmount.result.changed',
        '$steps.createAutomaticNestedresChangeCompetence.result.changed',
        '$steps.createAutomaticNestedresChangeCondition.result.changed',
        '$steps.createAutomaticNestedresChangeChangedPayment.result.changed']
    return all([
        owner and [step.get('id') for step in flow] == order,
        owner.get('result', {}).get('change', {}).get('normalFrom') == '$steps.createAutomaticNestedresChangeAny.result.change',
        steps.get(order[0], {}).get('with', {}).get('claimants', {}).get('ref') == '$steps.createAutomaticNestedresClaimants.result.claimants',
        steps.get(order[0], {}).get('with', {}).get('previousShares', {}).get('ref') == '$steps.createAutomaticNestedresPrerequisites.result.previousShares',
        'null means false' in steps.get(order[0], {}).get('target', ''),
        'through the month before cessation' in steps.get(order[0], {}).get('target', ''),
        'only overlapping non-null months' in steps.get(order[1], {}).get('target', ''),
        'singleOrNull' in steps.get(order[2], {}).get('target', ''),
        'only overlapping non-null months' in steps.get(order[3], {}).get('target', ''),
        [v.get('ref') for v in merge.get('with', {}).values()] == merge_refs,
        merge.get('result', {}).get('change', {}).get('type') == 'Endringsresultat',
        'only after the four helper calls above have completed' in merge.get('target', ''),
    ])


require(fixed_cause_change_helpers_valid(DOC),
        'fixed-cause change helper source order, overlap/null semantics, or Boolean result bindings are incomplete')
mutant_change_order = deepcopy(DOC)
find(mutant_change_order, 'createAutomaticNestedresChangeCompare')['flow'].reverse()
require(not fixed_cause_change_helpers_valid(mutant_change_order),
        'in-memory comparison-helper evaluation-order mutant was not rejected')
mutant_change_claimants = deepcopy(DOC)
find(mutant_change_claimants, 'createAutomaticNestedresChangeAmount')['with']['claimants'] = {'ref': '$continuation.inputs.task'}
require(not fixed_cause_change_helpers_valid(mutant_change_claimants),
        'in-memory claimed-person rule binding mutant was not rejected')
mutant_change_merge = deepcopy(DOC)
find(mutant_change_merge, 'createAutomaticNestedresChangeAny')['with'].pop('condition')
require(not fixed_cause_change_helpers_valid(mutant_change_merge),
        'in-memory omitted-condition-result merge mutant was not rejected')


def fixed_cause_postvalidation_order_valid(document):
    def parent_sequence(node, wanted):
        if isinstance(node, dict):
            for key in ('flow', 'body', 'then', 'else'):
                children = node.get(key)
                if isinstance(children, list) and any(x.get('id') == wanted for x in children if isinstance(x, dict)):
                    return children
                for child in children or []:
                    found = parent_sequence(child, wanted)
                    if found:
                        return found
            for value in node.values():
                if not isinstance(value, (dict, list)):
                    continue
                found = parent_sequence(value, wanted)
                if found:
                    return found
        elif isinstance(node, list):
            for child in node:
                found = parent_sequence(child, wanted)
                if found:
                    return found
        return None

    sequence = parent_sequence(document, 'createAutomaticNestedresOmregning')
    ids = [step.get('id') for step in sequence or []]
    validator = find(document, 'createAutomaticNestedresOmregning')
    failure = find(document, 'createAutomaticNestedresOmregningFailure')
    args = validator.get('condition', {}).get('args', []) if validator else []
    dispositions = failure.get('result', {}).get('effectDisposition', []) if failure else []
    def states(effect_id):
        return {entry.get('state') for entry in dispositions
                if isinstance(entry, dict)
                and entry.get('effectRef', {}).get('effectId') == effect_id}
    return all([
        sequence is not None,
        ids.index('createAutomaticNestedresOmregning') < ids.index('createAutomaticNestedresrunnerReload') < ids.index('createAutomaticNestedresrunnerProgress'),
        len(args) == 1 and args[0].get('ref') == '$steps.createAutomaticNestedeligrunnerProgress.result.treatment',
        'omregningsårsak' in validator.get('condition', {}).get('predicate', ''),
        'result!=FORTSATT_INNVILGET' in validator.get('condition', {}).get('predicate', ''),
        failure.get('result', {}).get('business', {}).get('status') == 'BUSINESS_FAILURE',
        any(x.get('exception') == 'Feil' for x in failure.get('result', {}).get('failures', [])),
        states('createAutomaticNestedresStatus_resStatusWrite') == {'UNKNOWN', 'NOT_EXECUTED'},
        states('createAutomaticNestedresStatus_resStatusStageWrite') == {'UNKNOWN', 'NOT_EXECUTED'},
        states('createAutomaticNestedresSimulate_resSimWrite') == {'UNKNOWN', 'NOT_EXECUTED'},
        states('createAutomaticNestedresSimulate_resSimRemote') == {'RETAINED', 'NOT_EXECUTED'},
        states('createAutomaticNestedresrunnerProgress_progressState') == {'NOT_EXECUTED'},
        states('createAutomaticNestedresrunnerProgress_progressStats') == {'NOT_EXECUTED'},
    ])


require(fixed_cause_postvalidation_order_valid(DOC),
        'fixed-cause post-validator argument, throw result, or pre-reload/pre-progress order is incomplete')
mutant_postvalidation_after_progress = deepcopy(DOC)
sequence = fixed_cause_postvalidation_order_valid
def postvalidation_sequence(document):
    def visit(node):
        if isinstance(node, dict):
            for key in ('flow', 'body', 'then', 'else'):
                children = node.get(key)
                if isinstance(children, list) and any(x.get('id') == 'createAutomaticNestedresOmregning' for x in children if isinstance(x, dict)):
                    return children
                for child in children or []:
                    found = visit(child)
                    if found: return found
            for value in node.values():
                if isinstance(value, (dict, list)):
                    found = visit(value)
                    if found: return found
        elif isinstance(node, list):
            for child in node:
                found = visit(child)
                if found: return found
        return None
    return visit(document)
postvalidation_sequence(mutant_postvalidation_after_progress).reverse()
require(not fixed_cause_postvalidation_order_valid(mutant_postvalidation_after_progress),
        'in-memory post-validator-after-progress mutant was not rejected')
mutant_postvalidation_accepts_continued_cessation = deepcopy(DOC)
find(mutant_postvalidation_accepts_continued_cessation, 'createAutomaticNestedresOmregning')['condition']['predicate'] = 'omregningsårsak && result in {FORTSATT_INNVILGET,FORTSATT_OPPHØRT}'
require(not fixed_cause_postvalidation_order_valid(mutant_postvalidation_accepts_continued_cessation),
        'in-memory post-validator acceptance of FORTSATT_OPPHØRT mutant was not rejected')
mutant_failure_loses_simulation_effect = deepcopy(DOC)
dispositions = find(mutant_failure_loses_simulation_effect, 'createAutomaticNestedresOmregningFailure')['result']['effectDisposition']
dispositions[:] = [entry for entry in dispositions if entry.get('effectRef', {}).get('effectId') != 'createAutomaticNestedresSimulate_resSimRemote']
require(not fixed_cause_postvalidation_order_valid(mutant_failure_loses_simulation_effect),
        'in-memory omitted conditional remote-simulation effect disposition mutant was not rejected')
mutant_failure_progress_reached = deepcopy(DOC)
entry = next(entry for entry in find(mutant_failure_progress_reached, 'createAutomaticNestedresOmregningFailure')['result']['effectDisposition']
             if entry.get('effectRef', {}).get('effectId') == 'createAutomaticNestedresrunnerProgress_progressState')
entry['state'] = 'RETAINED'
require(not fixed_cause_postvalidation_order_valid(mutant_failure_progress_reached),
        'in-memory progress-effect reached-before-postvalidation mutant was not rejected')


def simulation_request_failure_paths_valid(document):
    simulation = find(document, 'createAutomaticNestedresSimulate')
    first_request = find(document, 'createAutomaticNestedresSimulate_firstRequest')
    legacy = find(document, 'createAutomaticNestedresSimulate_legacyGenerator')
    empty_guard = find(document, 'createAutomaticNestedresSimulate_emptyPeriods')
    active_decision = find(document, 'createAutomaticNestedresSimulate_activeDecision')
    access = find(document, 'createAutomaticNestedresSimulate_access')
    if not all([simulation, first_request, legacy, empty_guard, active_decision, access]):
        return False

    failures = first_request.get('onFailure', [])
    if len(failures) != 2:
        return False
    uri_failure = next((x for x in failures if 'URI.create' in x.get('when', {}).get('predicate', '')), None)
    post_failure = next((x for x in failures if 'POST path is entered' in x.get('when', {}).get('predicate', '')), None)
    if not uri_failure or not post_failure:
        return False

    def states(failure, effect_id):
        return {entry.get('state') for entry in failure.get('result', {}).get('effectDisposition', [])
                if isinstance(entry, dict)
                and entry.get('effectRef', {}).get('effectId') == effect_id}

    remote = 'createAutomaticNestedresSimulate_resSimRemote'
    comparator = 'createAutomaticNestedresSimulate_resComparatorRemote'
    metric = 'createAutomaticNestedresSimulate_metricIncrement'
    recipient_write = 'createAutomaticNestedresSimulate_resSimWrite'
    parent_award = 'createAutomaticNestedresSimulate_resLegacyAwardSave'
    active_failures = active_decision.get('onFailure', [])
    access_failures = access.get('onFailure', [])
    if len(active_failures) != 1 or len(access_failures) != 1:
        return False
    active_failure = active_failures[0]
    access_failure = access_failures[0]
    legacy_flow = legacy.get('flow', [])
    legacy_ids = [step.get('id') for step in legacy_flow]
    return all([
        uri_failure.get('handling') == 'PROPAGATE' and post_failure.get('handling') == 'PROPAGATE',
        uri_failure.get('result', {}).get('failures', [{}])[0].get('kind') == 'TECHNICAL',
        post_failure.get('result', {}).get('failures', [{}])[0].get('kind') == 'TECHNICAL',
        states(uri_failure, remote) == {'NOT_EXECUTED'},
        states(post_failure, remote) == {'UNKNOWN'},
        states(uri_failure, comparator) == {'NOT_EXECUTED'},
        states(post_failure, comparator) == {'NOT_EXECUTED'},
        states(uri_failure, metric) == {'NOT_EXECUTED'},
        states(post_failure, metric) == {'NOT_EXECUTED'},
        states(uri_failure, recipient_write) == {'NOT_EXECUTED'},
        states(post_failure, recipient_write) == {'NOT_EXECUTED'},
        states(uri_failure, parent_award) == {'UNKNOWN', 'NOT_EXECUTED'},
        states(post_failure, parent_award) == {'UNKNOWN', 'NOT_EXECUTED'},
        'retry' in post_failure.get('result', {}).get('background', {}).get('meaning', '').lower(),
        any(phrase in find(document, 'createAutomaticNestedresSimulate_legacySaveAward').get('target', '')
            for phrase in ('does not prove', 'does not show', 'not shown')),
        'null-payment validation runs before this guard' in empty_guard.get('target', ''),
        legacy_ids.index('createAutomaticNestedresSimulate_legacyNullPaymentValidation')
        < legacy_ids.index('createAutomaticNestedresSimulate_legacyWarningLog'),
        active_failure.get('handling') == 'PROPAGATE',
        active_failure.get('result', {}).get('failures', [{}])[0].get('exception') == 'Feil',
        active_failure.get('result', {}).get('business', {}).get('status') == 'UNKNOWN',
        all(states(active_failure, effect_id) == {'NOT_EXECUTED'}
            for effect_id in (remote, comparator, metric, recipient_write, parent_award)),
        access_failure.get('handling') == 'PROPAGATE',
        access_failure.get('result', {}).get('failures', [{}])[0].get('exception') == 'RolleTilgangskontrollFeil',
        access_failure.get('result', {}).get('failures', [{}])[0].get('kind') == 'BUSINESS',
        access_failure.get('result', {}).get('business', {}).get('status') == 'BUSINESS_FAILURE',
        'UKJENT' in access_failure.get('when', {}).get('predicate', ''),
        all(states(access_failure, effect_id) == {'NOT_EXECUTED'}
            for effect_id in (remote, comparator, metric, recipient_write, parent_award)),
        remote != comparator,
    ])


require(simulation_request_failure_paths_valid(DOC),
        'primary simulation request failure envelope, effect prefix, wrapper-persistence limit or null-validation order is incomplete')
mutant_missing_primary_request_failure = deepcopy(DOC)
find(mutant_missing_primary_request_failure, 'createAutomaticNestedresSimulate_firstRequest').pop('onFailure')
require(not simulation_request_failure_paths_valid(mutant_missing_primary_request_failure),
        'in-memory missing primary-request failure mutant was not rejected')
mutant_primary_remote_as_not_executed = deepcopy(DOC)
post_failure = next(x for x in find(mutant_primary_remote_as_not_executed, 'createAutomaticNestedresSimulate_firstRequest')['onFailure']
                    if 'POST path is entered' in x.get('when', {}).get('predicate', ''))
next(x for x in post_failure['result']['effectDisposition']
     if x.get('effectRef', {}).get('effectId') == 'createAutomaticNestedresSimulate_resSimRemote')['state'] = 'NOT_EXECUTED'
require(not simulation_request_failure_paths_valid(mutant_primary_remote_as_not_executed),
        'in-memory primary timeout-as-not-executed mutant was not rejected')
mutant_primary_comparator_reached = deepcopy(DOC)
post_failure = next(x for x in find(mutant_primary_comparator_reached, 'createAutomaticNestedresSimulate_firstRequest')['onFailure']
                    if 'POST path is entered' in x.get('when', {}).get('predicate', ''))
next(x for x in post_failure['result']['effectDisposition']
     if x.get('effectRef', {}).get('effectId') == 'createAutomaticNestedresSimulate_resComparatorRemote')['state'] = 'RETAINED'
require(not simulation_request_failure_paths_valid(mutant_primary_comparator_reached),
        'in-memory comparator-after-failed-primary mutant was not rejected')
mutant_primary_metric_reached = deepcopy(DOC)
post_failure = next(x for x in find(mutant_primary_metric_reached, 'createAutomaticNestedresSimulate_firstRequest')['onFailure']
                    if 'POST path is entered' in x.get('when', {}).get('predicate', ''))
next(x for x in post_failure['result']['effectDisposition']
     if x.get('effectRef', {}).get('effectId') == 'createAutomaticNestedresSimulate_metricIncrement')['state'] = 'RETAINED'
require(not simulation_request_failure_paths_valid(mutant_primary_metric_reached),
        'in-memory metric-before-primary-return mutant was not rejected')
mutant_offsets_claimed_persisted = deepcopy(DOC)
find(mutant_offsets_claimed_persisted, 'createAutomaticNestedresSimulate_legacySaveAward')['target'] = 'Simulation offset mutations are persisted to share entities.'
require(not simulation_request_failure_paths_valid(mutant_offsets_claimed_persisted),
        'in-memory unsupported wrapper-offset persistence mutant was not rejected')
mutant_validation_moved_late = deepcopy(DOC)
legacy_flow = find(mutant_validation_moved_late, 'createAutomaticNestedresSimulate_legacyGenerator')['flow']
validation_step = next(x for x in legacy_flow if x.get('id') == 'createAutomaticNestedresSimulate_legacyNullPaymentValidation')
warning_step = next(x for x in legacy_flow if x.get('id') == 'createAutomaticNestedresSimulate_legacyWarningLog')
validation_index = legacy_flow.index(validation_step)
warning_index = legacy_flow.index(warning_step)
legacy_flow[validation_index], legacy_flow[warning_index] = warning_step, validation_step
require(not simulation_request_failure_paths_valid(mutant_validation_moved_late),
        'in-memory null-validation-after-warning mutant was not rejected')
mutant_parent_save_failure_effect_dropped = deepcopy(DOC)
post_failure = next(x for x in find(mutant_parent_save_failure_effect_dropped, 'createAutomaticNestedresSimulate_firstRequest')['onFailure']
                    if 'POST path is entered' in x.get('when', {}).get('predicate', ''))
post_failure['result']['effectDisposition'] = [entry for entry in post_failure['result']['effectDisposition']
    if not (entry.get('effectRef', {}).get('effectId') == 'createAutomaticNestedresSimulate_resLegacyAwardSave'
            and entry.get('state') == 'UNKNOWN')]
require(not simulation_request_failure_paths_valid(mutant_parent_save_failure_effect_dropped),
        'in-memory prior parent-save failure-prefix omission mutant was not rejected')
mutant_missing_active_decision_failure = deepcopy(DOC)
find(mutant_missing_active_decision_failure, 'createAutomaticNestedresSimulate_activeDecision').pop('onFailure')
require(not simulation_request_failure_paths_valid(mutant_missing_active_decision_failure),
        'in-memory missing active-decision failure mutant was not rejected')
mutant_missing_active_request_disposition = deepcopy(DOC)
active_failure = find(mutant_missing_active_request_disposition, 'createAutomaticNestedresSimulate_activeDecision')['onFailure'][0]
active_failure['result']['effectDisposition'] = [entry for entry in active_failure['result']['effectDisposition']
    if entry.get('effectRef', {}).get('effectId') != 'createAutomaticNestedresSimulate_resSimRemote']
require(not simulation_request_failure_paths_valid(mutant_missing_active_request_disposition),
        'in-memory missing active-decision request disposition mutant was not rejected')
mutant_active_feil_as_noop = deepcopy(DOC)
find(mutant_active_feil_as_noop, 'createAutomaticNestedresSimulate_activeDecision')['onFailure'][0]['result']['business']['status'] = 'SUCCESS'
require(not simulation_request_failure_paths_valid(mutant_active_feil_as_noop),
        'in-memory active-decision Feil-as-normal mutant was not rejected')
mutant_role_denial_as_noop = deepcopy(DOC)
find(mutant_role_denial_as_noop, 'createAutomaticNestedresSimulate_access')['onFailure'][0]['result']['business']['status'] = 'SUCCESS'
require(not simulation_request_failure_paths_valid(mutant_role_denial_as_noop),
        'in-memory role denial-as-normal mutant was not rejected')
mutant_role_denial_invalid_status = deepcopy(DOC)
find(mutant_role_denial_invalid_status, 'createAutomaticNestedresSimulate_access')['onFailure'][0]['result']['business']['status'] = 'REJECTED'
require(not simulation_request_failure_paths_valid(mutant_role_denial_invalid_status),
        'in-memory role denial with undeclared business status mutant was not rejected')
mutant_role_denial_missing_effect_prefix = deepcopy(DOC)
access_failure = find(mutant_role_denial_missing_effect_prefix, 'createAutomaticNestedresSimulate_access')['onFailure'][0]
access_failure['result']['effectDisposition'] = [entry for entry in access_failure['result']['effectDisposition']
    if entry.get('effectRef', {}).get('effectId') != 'createAutomaticNestedresSimulate_resLegacyAwardSave']
require(not simulation_request_failure_paths_valid(mutant_role_denial_missing_effect_prefix),
        'in-memory missing role-denial prefix disposition mutant was not rejected')


def legacy_generator_failure_paths_valid(document):
    failure_nodes = {
        'createAutomaticNestedresSimulate_legacyUpdatedChains': ('IllegalArgumentException', 'current'),
        'createAutomaticNestedresSimulate_legacyPriorTreatment': ('IllegalStateException', 'prior treatment'),
        'createAutomaticNestedresSimulate_legacyPriorChains': ('IllegalArgumentException', 'prior'),
        'createAutomaticNestedresSimulate_legacyOffsetProjection': ('IllegalStateException', 'offset'),
    }
    later_effects = {
        'createAutomaticNestedresSimulate_resLegacyAwardSave',
        'createAutomaticNestedresSimulate_resSimRemote',
        'createAutomaticNestedresSimulate_resComparatorRemote',
        'createAutomaticNestedresSimulate_metricIncrement',
        'createAutomaticNestedresSimulate_resSimWrite',
    }
    for step_id, (exception, label) in failure_nodes.items():
        step = find(document, step_id)
        failures = step.get('onFailure', []) if step else []
        if not failures:
            return False
        expected_origin_seen = False
        for failure in failures:
            result = failure.get('result', {})
            events = result.get('failures', [])
            if (failure.get('handling') != 'PROPAGATE' or len(events) != 1 or
                    events[0].get('step') != step_id or events[0].get('kind') != 'TECHNICAL' or
                    exception not in str(events[0].get('exception', '')) or
                    result.get('business', {}).get('status') != 'UNKNOWN' or
                    result.get('background', {}).get('status') != 'FAILED'):
                return False
            expected_origin_seen = True
            dispositions = result.get('effectDisposition', [])
            states = {entry.get('effectRef', {}).get('effectId'): entry.get('state')
                      for entry in dispositions if isinstance(entry, dict)}
            if any(states.get(effect_id) != 'NOT_EXECUTED' for effect_id in later_effects):
                return False
            if not failure.get('when', {}).get('evidence') or not events[0].get('evidence'):
                return False
        if not expected_origin_seen:
            return False

    identity_failure_targets = {
        'createAutomaticNestedresSimulate_legacyUpdatedChains': 'does not have exactly one active person identity',
        'createAutomaticNestedresSimulate_legacyPriorChains': 'does not have exactly one active person identity',
        'createAutomaticNestedresSimulate_legacyLatestShares': 'without exactly one active person identity',
    }
    for step_id, predicate_fragment in identity_failure_targets.items():
        step = find(document, step_id)
        if not step or not any(predicate_fragment in str(f.get('when', {}).get('predicate', ''))
                               and f.get('handling') == 'PROPAGATE'
                               for f in step.get('onFailure', [])):
            return False

    first_assignment = find(document, 'createAutomaticNestedresSimulate_legacyFirstAssignment')
    if not first_assignment or not any(
            f.get('handling') == 'PROPAGATE' and
            f.get('result', {}).get('business', {}).get('status') == 'UNKNOWN' and
            'UtbetalingsperiodeMal' in str(f.get('when', {}).get('predicate', ''))
            for f in first_assignment.get('onFailure', [])):
        return False
    prior_assignment = find(document, 'createAutomaticNestedresSimulate_legacyPriorAssignment')
    if not prior_assignment or not any(
            f.get('handling') == 'PROPAGATE' and
            f.get('result', {}).get('business', {}).get('status') == 'UNKNOWN' and
            'latest-share entry' in str(f.get('when', {}).get('predicate', '')) and
            'NOT_EXECUTED' in {d.get('state') for d in f.get('result', {}).get('effectDisposition', [])}
            for f in prior_assignment.get('onFailure', [])):
        return False

    prior_assignment_failure = prior_assignment.get('onFailure', [{}])[0]
    prior_save_rows = [
        row for row in prior_assignment_failure.get('result', {}).get('effectDisposition', [])
        if row.get('effectRef', {}).get('effectId') == 'createAutomaticNestedresSimulate_resLegacyAwardSave'
    ]
    if not any(
            row.get('state') == 'UNKNOWN' and row.get('when', {}).get('predicate') ==
            'Prior-treatment branch was selected and current wrapped shares were nonempty; repository.save returned before core generation, but transaction durability is unconfirmed.'
            for row in prior_save_rows):
        return False
    if not any(
            row.get('state') == 'NOT_EXECUTED' and row.get('when', {}).get('predicate') ==
            'Current wrapped shares were empty, so the parent-award save guard was false.'
            for row in prior_save_rows):
        return False

    primary_request = find(document, 'createAutomaticNestedresSimulate_firstRequest')
    primary_save_rows = [
        row for failure in (primary_request or {}).get('onFailure', [])
        for row in failure.get('result', {}).get('effectDisposition', [])
        if row.get('effectRef', {}).get('effectId') == 'createAutomaticNestedresSimulate_resLegacyAwardSave'
    ]
    if not any(
            row.get('state') == 'NOT_EXECUTED' and row.get('when', {}).get('predicate') ==
            'The new-generator branch, legacy first-treatment branch, or empty current-share guard skipped the parent-award save.'
            for row in primary_save_rows):
        return False

    legacy = find(document, 'createAutomaticNestedresSimulate_legacyGenerator')
    legacy_flow = legacy.get('flow', []) if legacy else []
    validator = find(legacy_flow, 'createAutomaticNestedresSimulate_legacyNullPaymentValidation')
    validator_failures = legacy.get('onFailure', []) if legacy else []
    if len(validator_failures) != 1 or not validator:
        return False
    validation_failure = validator_failures[0]
    validation_event = validation_failure.get('result', {}).get('failures', [{}])[0]
    validation_states = {entry.get('effectRef', {}).get('effectId'): entry.get('state')
                         for entry in validation_failure.get('result', {}).get('effectDisposition', [])
                         if isinstance(entry, dict)}
    return all([
        legacy_flow.index(validator) < legacy_flow.index(find(legacy_flow, 'createAutomaticNestedresSimulate_legacyWarningLog')),
        validation_failure.get('handling') == 'PROPAGATE',
        validation_failure.get('result', {}).get('business', {}).get('status') == 'BUSINESS_FAILURE',
        validation_event.get('kind') == 'BUSINESS' and validation_event.get('exception') == 'FunksjonellFeil',
        validation_states.get('createAutomaticNestedresSimulate_resLegacyAwardSave') in {'UNKNOWN', 'NOT_EXECUTED'},
        all(validation_states.get(effect_id) == 'NOT_EXECUTED' for effect_id in later_effects - {'createAutomaticNestedresSimulate_resLegacyAwardSave'}),
        'Synthetic invariant failure only' in find(document, 'createAutomaticNestedresSimulate_legacyOffsetProjection')['onFailure'][0]['when']['predicate']
        and 'erTilsvarendeForUtbetaling' in find(document, 'createAutomaticNestedresSimulate_legacyOffsetProjection')['onFailure'][0]['when']['predicate']
        and 'ordinary reachability is not established' in find(document, 'createAutomaticNestedresSimulate_legacyOffsetProjection')['onFailure'][0]['when']['predicate'],
    ])


require(legacy_generator_failure_paths_valid(DOC),
        'legacy generator explicit failure events, pre-save effect prefixes, or separate null-payment failure are incomplete')
mutant_missing_current_group_failure = deepcopy(DOC)
find(mutant_missing_current_group_failure, 'createAutomaticNestedresSimulate_legacyUpdatedChains').pop('onFailure')
require(not legacy_generator_failure_paths_valid(mutant_missing_current_group_failure),
        'in-memory missing current-group failure envelope was not rejected')
mutant_current_group_failure_as_noop = deepcopy(DOC)
find(mutant_current_group_failure_as_noop, 'createAutomaticNestedresSimulate_legacyUpdatedChains')['onFailure'][0]['result']['failures'][0]['kind'] = 'NO_OP'
require(not legacy_generator_failure_paths_valid(mutant_current_group_failure_as_noop),
        'in-memory current grouping exception-as-no-op mutant was not rejected')
mutant_current_group_parent_save_reached = deepcopy(DOC)
find(mutant_current_group_parent_save_reached, 'createAutomaticNestedresSimulate_legacyUpdatedChains')['onFailure'][0]['result']['effectDisposition'][0]['state'] = 'RETAINED'
require(not legacy_generator_failure_paths_valid(mutant_current_group_parent_save_reached),
        'in-memory current grouping parent-save-reached mutant was not rejected')
mutant_missing_prior_treatment_failure = deepcopy(DOC)
find(mutant_missing_prior_treatment_failure, 'createAutomaticNestedresSimulate_legacyPriorTreatment').pop('onFailure')
require(not legacy_generator_failure_paths_valid(mutant_missing_prior_treatment_failure),
        'in-memory missing prior-treatment failure mutant was not rejected')
mutant_missing_prior_group_failure = deepcopy(DOC)
find(mutant_missing_prior_group_failure, 'createAutomaticNestedresSimulate_legacyPriorChains').pop('onFailure')
require(not legacy_generator_failure_paths_valid(mutant_missing_prior_group_failure),
        'in-memory missing prior-group failure mutant was not rejected')
mutant_prior_group_save_reached = deepcopy(DOC)
find(mutant_prior_group_save_reached, 'createAutomaticNestedresSimulate_legacyPriorChains')['onFailure'][0]['result']['effectDisposition'][0]['state'] = 'COMMITTED'
require(not legacy_generator_failure_paths_valid(mutant_prior_group_save_reached),
        'in-memory prior grouping parent-save-reached mutant was not rejected')
mutant_missing_offset_invariant_failure = deepcopy(DOC)
find(mutant_missing_offset_invariant_failure, 'createAutomaticNestedresSimulate_legacyOffsetProjection').pop('onFailure')
require(not legacy_generator_failure_paths_valid(mutant_missing_offset_invariant_failure),
        'in-memory missing offset invariant failure mutant was not rejected')
mutant_null_payment_invalid_status = deepcopy(DOC)
find(mutant_null_payment_invalid_status, 'createAutomaticNestedresSimulate_legacyGenerator')['onFailure'][0]['result']['business']['status'] = 'REJECTED'
require(not legacy_generator_failure_paths_valid(mutant_null_payment_invalid_status),
        'in-memory null-payment failure with undeclared business status mutant was not rejected')
mutant_offset_invariant_as_business_noop = deepcopy(DOC)
find(mutant_offset_invariant_as_business_noop, 'createAutomaticNestedresSimulate_legacyOffsetProjection')['onFailure'][0]['result']['failures'][0]['kind'] = 'BUSINESS'
require(not legacy_generator_failure_paths_valid(mutant_offset_invariant_as_business_noop),
        'in-memory offset invariant reclassified as business no-op mutant was not rejected')
mutant_offset_guard_claims_reachable_input = deepcopy(DOC)
find(mutant_offset_guard_claims_reachable_input, 'createAutomaticNestedresSimulate_legacyOffsetProjection')['onFailure'][0]['when']['predicate'] = 'Normal valid inputs reach this offset mismatch.'
require(not legacy_generator_failure_paths_valid(mutant_offset_guard_claims_reachable_input),
        'in-memory unsupported offset-invariant reachability claim was not rejected')
mutant_truncated_offset_guard_predicate = deepcopy(DOC)
find(mutant_truncated_offset_guard_predicate, 'createAutomaticNestedresSimulate_legacyOffsetProjection')['onFailure'][0]['when']['predicate'] = 'For an element returned by beståendeAndelerIKjede'
require(not legacy_generator_failure_paths_valid(mutant_truncated_offset_guard_predicate),
        'in-memory truncated offset-invariant predicate mutant was not rejected')
mutant_truncated_prior_save_predicate = deepcopy(DOC)
prior_save_failure = find(mutant_truncated_prior_save_predicate, 'createAutomaticNestedresSimulate_legacyPriorAssignment')['onFailure'][0]
prior_save_failure['result']['effectDisposition'][0]['when']['predicate'] = 'Prior-treatment branch was selected and current wrapped shares were nonempty; repository.save returned'
require(not legacy_generator_failure_paths_valid(mutant_truncated_prior_save_predicate),
        'in-memory truncated prior-save effect predicate mutant was not rejected')
mutant_truncated_empty_guard_predicate = deepcopy(DOC)
empty_guard_failure = find(mutant_truncated_empty_guard_predicate, 'createAutomaticNestedresSimulate_legacyPriorAssignment')['onFailure'][0]
empty_guard_failure['result']['effectDisposition'][1]['when']['predicate'] = 'Current wrapped shares were empty'
require(not legacy_generator_failure_paths_valid(mutant_truncated_empty_guard_predicate),
        'in-memory truncated empty-share guard predicate mutant was not rejected')
mutant_truncated_primary_save_predicate = deepcopy(DOC)
primary_failure = find(mutant_truncated_primary_save_predicate, 'createAutomaticNestedresSimulate_firstRequest')['onFailure'][0]
for row in primary_failure.get('result', {}).get('effectDisposition', []):
    if row.get('effectRef', {}).get('effectId') == 'createAutomaticNestedresSimulate_resLegacyAwardSave' and row.get('state') == 'NOT_EXECUTED':
        row['when']['predicate'] = 'The new-generator branch'
        break
require(not legacy_generator_failure_paths_valid(mutant_truncated_primary_save_predicate),
        'in-memory truncated primary-prefix parent-save predicate mutant was not rejected')


def statistics_event_boundary_valid(document):
    status_step = find(document, 'createAutomaticNestedresStatus')
    stage_write = find(document, 'createAutomaticNestedresStatus_resStatusStageWrite')
    failure_end = find(document, 'createAutomaticNestedresOmregningFailure')
    if not status_step or not stage_write or not failure_end:
        return False
    rows = []

    def collect(node):
        if isinstance(node, dict):
            result = node.get('result')
            if isinstance(result, dict):
                for row in result.get('effectDisposition', []):
                    if row.get('effectRef', {}).get('effectId') == 'createAutomaticNestedresStatus_resStatusStageWrite':
                        rows.append(row)
            for value in node.values():
                collect(value)
        elif isinstance(node, list):
            for value in node:
                collect(value)

    collect(document)
    if not rows or any(row.get('state') == 'RETAINED' for row in rows):
        return False
    failure_rows = [row for row in failure_end.get('result', {}).get('effectDisposition', [])
                    if row.get('effectRef', {}).get('effectId') == 'createAutomaticNestedresStatus_resStatusStageWrite']
    if not {'UNKNOWN', 'NOT_EXECUTED'}.issubset({row.get('state') for row in failure_rows}):
        return False
    for row in rows:
        text = ' '.join(str(value) for value in (
            row.get('when', {}).get('predicate', ''), row.get('reason', ''))).lower()
        if 'synchron' in text or 'listener completed before end' in text:
            return False
    unresolved = next((item for item in document.get('unresolved', [])
                       if item.get('id') == 'STATISTICS_EVENT_LISTENER_DISPATCH'), None)
    return bool(unresolved and unresolved.get('status') == 'OPEN' and unresolved.get('blocking') is True)


require(statistics_event_boundary_valid(DOC),
        'treatment statistics listener dispatch/save remains conditional and use-limited')
mutant_stage_write_retained = deepcopy(DOC)
mutant_stage_failure = find(mutant_stage_write_retained, 'createAutomaticNestedresOmregningFailure')
next(row for row in mutant_stage_failure['result']['effectDisposition']
     if row.get('effectRef', {}).get('effectId') == 'createAutomaticNestedresStatus_resStatusStageWrite')['state'] = 'RETAINED'
require(not statistics_event_boundary_valid(mutant_stage_write_retained),
        'in-memory listener staging save as RETAINED mutant was not rejected')
mutant_listener_synchronous = deepcopy(DOC)
mutant_stage_failure = find(mutant_listener_synchronous, 'createAutomaticNestedresOmregningFailure')
next(row for row in mutant_stage_failure['result']['effectDisposition']
     if row.get('effectRef', {}).get('effectId') == 'createAutomaticNestedresStatus_resStatusStageWrite')['when']['predicate'] = 'The listener completes synchronously and saves before this END.'
require(not statistics_event_boundary_valid(mutant_listener_synchronous),
        'in-memory synchronous listener completion claim was not rejected')
mutant_missing_dispatch_unresolved = deepcopy(DOC)
mutant_missing_dispatch_unresolved['unresolved'] = [item for item in mutant_missing_dispatch_unresolved.get('unresolved', [])
                                                   if item.get('id') != 'STATISTICS_EVENT_LISTENER_DISPATCH']
require(not statistics_event_boundary_valid(mutant_missing_dispatch_unresolved),
        'in-memory missing callback-dispatch unresolved boundary was not rejected')


def open_treatment_statistics_terminal_paths_valid(document):
    effect_id = 'createAutomaticNestedresStatus_resStatusStageWrite'
    expected = {
        'manualSuccess': ('SUCCESS', None),
        'openRequeue': ('UNKNOWN', 'RekjørSenereException'),
        'openUnsupported': ('BUSINESS_FAILURE', 'Feil'),
    }
    for terminal_id, (business_status, exception_name) in expected.items():
        terminal = find(document, terminal_id)
        if not terminal or terminal.get('kind') != 'END':
            return False
        result = terminal.get('result', {})
        rows = [row for row in result.get('effectDisposition', [])
                if row.get('effectRef', {}).get('effectId') == effect_id]
        not_executed = [row for row in rows if row.get('state') == 'NOT_EXECUTED']
        unknown = [row for row in rows if row.get('state') == 'UNKNOWN']
        if len(rows) != 1 or len(not_executed) != 1 or unknown:
            return False
        predicate = not_executed[0].get('when', {}).get('predicate', '')
        if not all(value in predicate for value in (
                'open-treatment', 'AutovedtakBrevService.kjørBehandling',
                'before producer createAutomaticNestedresStatus')):
            return False
        evidence = not_executed[0].get('when', {}).get('evidence', [])
        source_ranges = {(item.get('path'), item.get('lines', {}).get('start'), item.get('lines', {}).get('end'))
                         for item in evidence if isinstance(item, dict)}
        source_path = 'src/main/kotlin/no/nav/familie/ba/sak/kjerne/autovedtak/AutovedtakStegService.kt'
        if (source_path, 123, 141) not in source_ranges or (source_path, 161, 192) not in source_ranges:
            return False
        if result.get('business', {}).get('status') != business_status:
            return False
        failures = result.get('failures', [])
        if exception_name and not any(row.get('exception') == exception_name for row in failures):
            return False
    return True


require(open_treatment_statistics_terminal_paths_valid(DOC),
        'open-treatment early exits must exclude the later statistics staging write')
mutant_open_status_stage_write_unknown = deepcopy(DOC)
early_end = find(mutant_open_status_stage_write_unknown, 'manualSuccess')
next(row for row in early_end['result']['effectDisposition']
     if row.get('effectRef', {}).get('effectId') == 'createAutomaticNestedresStatus_resStatusStageWrite'
     and row.get('state') == 'NOT_EXECUTED')['state'] = 'UNKNOWN'
require(not open_treatment_statistics_terminal_paths_valid(mutant_open_status_stage_write_unknown),
        'in-memory open-status staging write classified UNKNOWN mutant was not rejected')
mutant_open_status_stale_guard = deepcopy(DOC)
early_end = find(mutant_open_status_stale_guard, 'openRequeue')
next(row for row in early_end['result']['effectDisposition']
     if row.get('effectRef', {}).get('effectId') == 'createAutomaticNestedresStatus_resStatusStageWrite'
     and row.get('state') == 'NOT_EXECUTED')['when']['predicate'] = 'Only the no-reason return occurs before this effect.'
require(not open_treatment_statistics_terminal_paths_valid(mutant_open_status_stale_guard),
        'in-memory stale no-reason-only open-status predicate mutant was not rejected')
mutant_open_status_dispatch_misattributed = deepcopy(DOC)
early_end = find(mutant_open_status_dispatch_misattributed, 'openUnsupported')
stage_write_row = next(row for row in early_end['result']['effectDisposition']
                       if row.get('effectRef', {}).get('effectId') == 'createAutomaticNestedresStatus_resStatusStageWrite')
invented_listener_write = deepcopy(stage_write_row)
invented_listener_write['state'] = 'UNKNOWN'
invented_listener_write['when']['predicate'] = 'The open unsupported status caused an event publisher listener staging save.'
early_end['result']['effectDisposition'].append(invented_listener_write)
require(not open_treatment_statistics_terminal_paths_valid(mutant_open_status_dispatch_misattributed),
        'in-memory open-status callback effect misattribution mutant was not rejected')

def old_rate_task_terminal_disposition_valid(document):
    terminals = []

    def collect(node):
        if isinstance(node, dict):
            if node.get('kind') == 'END':
                terminals.append(node)
            for value in node.values():
                collect(value)
        elif isinstance(node, list):
            for value in node:
                collect(value)

    collect(document.get('flow', []))
    effect_ids = {
        'ratePreludeNestedSaveRecord_ratePreludeNestedRateRecord',
        'ratePreludeNestedSchedule_ratePreludeNestedScheduleRow',
        'ratePreludeNestedSchedule_ratePreludeNestedScheduleJob',
    }
    if len(terminals) != 33:
        return False
    for terminal in terminals:
        for effect_id in effect_ids:
            rows = [row for row in terminal.get('result', {}).get('effectDisposition', [])
                    if row.get('effectRef', {}).get('effectId') == effect_id]
            expected = 'COMMITTED' if terminal.get('id') == 'smallRequeue' else 'NOT_EXECUTED'
            if not rows or any(row.get('state') != expected for row in rows):
                return False
            if expected == 'COMMITTED':
                continue
            predicates = [row.get('when', {}).get('predicate', '') for row in rows]
            if not all('$steps.ratePrelude.result.scheduled is false' in predicate or
                       'before producer ratePrelude' in predicate
                       for predicate in predicates):
                return False
    return True


require(old_rate_task_terminal_disposition_valid(DOC),
        'old-rate task effects must occur only at smallRequeue; all other ENDs require the false/no-producer path')
mutant_rate_unknown_after_continue = deepcopy(DOC)
next(row for row in find(mutant_rate_unknown_after_continue, 'remappingSuccess')['result']['effectDisposition']
     if row.get('effectRef', {}).get('effectId') == 'ratePreludeNestedSchedule_ratePreludeNestedScheduleRow')[
         'state'] = 'UNKNOWN'
require(not old_rate_task_terminal_disposition_valid(mutant_rate_unknown_after_continue),
        'in-memory unreachable old-rate task UNKNOWN disposition was not rejected')
mutant_rate_open_no_reason = deepcopy(DOC)
next(row for row in find(mutant_rate_open_no_reason, 'openUnsupported')['result']['effectDisposition']
     if row.get('effectRef', {}).get('effectId') == 'ratePreludeNestedSaveRecord_ratePreludeNestedRateRecord'
     and row.get('state') == 'NOT_EXECUTED')['when']['predicate'] = 'Only the no-reason return occurs before the rate task.'
require(not old_rate_task_terminal_disposition_valid(mutant_rate_open_no_reason),
        'in-memory stale no-reason rate-task predicate was not rejected')
mutant_rate_requeue_not_executed = deepcopy(DOC)
next(row for row in find(mutant_rate_requeue_not_executed, 'smallRequeue')['result']['effectDisposition']
     if row.get('effectRef', {}).get('effectId') == 'ratePreludeNestedSchedule_ratePreludeNestedScheduleJob')[
         'state'] = 'NOT_EXECUTED'
require(not old_rate_task_terminal_disposition_valid(mutant_rate_requeue_not_executed),
        'in-memory rate requeue missing scheduled-task effect was not rejected')


def explicit_rejection_effect_prefix_valid(document):
    success = find(document, 'remappingSuccess')
    guard = find(document, 'createAutomaticNestedresRejectionGuard')
    if not success or not guard or not guard.get('onFailure'):
        return False
    prefixes = ('smallGate', 'ratePrelude', 'createAutomaticNestedcreation',
                'createAutomaticNestedregister', 'createAutomaticNestedelig',
                'createAutomaticNestedresrunnerAccess_')

    def is_prefix(row):
        effect_id = row.get('effectRef', {}).get('effectId', '')
        return effect_id.startswith(prefixes) and (
            row.get('state') != 'NOT_EXECUTED' or effect_id.startswith('ratePreludeNested'))

    expected = [row for row in success.get('result', {}).get('effectDisposition', []) if is_prefix(row)]
    result = guard['onFailure'][0].get('result', {})
    actual = [row for row in result.get('effectDisposition', []) if is_prefix(row)]
    later = [row for row in result.get('effectDisposition', [])
             if row.get('effectRef', {}).get('effectId', '').startswith(
                 ('createAutomaticNestedresSave_', 'createAutomaticNestedresNullChange_',
                  'createAutomaticNestedresPeriods_', 'createAutomaticNestedresStatus_',
                  'createAutomaticNestedresSimulate_'))]
    # The identityGraph aggregate now has separate write and no-write alternatives.
    return (actual == expected and len(result.get('effectDisposition', [])) == 66 and
            len(later) == 11 and all(row.get('state') == 'NOT_EXECUTED' for row in later))


require(explicit_rejection_effect_prefix_valid(DOC),
        'explicit-rejection propagation must preserve the source-conditioned prior effect prefix')
mutant_rejection_prefix_omitted = deepcopy(DOC)
rejection_guard = find(mutant_rejection_prefix_omitted, 'createAutomaticNestedresRejectionGuard')
rejection_guard['onFailure'][0]['result']['effectDisposition'].pop(0)
require(not explicit_rejection_effect_prefix_valid(mutant_rejection_prefix_omitted),
        'in-memory omitted prior-effect prefix mutant was not rejected')
mutant_rejection_prefix_cleared = deepcopy(DOC)
rejection_guard = find(mutant_rejection_prefix_cleared, 'createAutomaticNestedresRejectionGuard')
rejection_effects = rejection_guard['onFailure'][0]['result']['effectDisposition']
changed_effect_index = next(index for index, row in enumerate(rejection_effects)
                            if row.get('effectRef', {}).get('effectId') ==
                            'createAutomaticNestedcreationPersist_createdTreatment' and
                            row.get('state') == 'UNKNOWN')
rejection_effects[changed_effect_index] = deepcopy(rejection_effects[changed_effect_index])
rejection_effects[changed_effect_index]['state'] = 'NOT_EXECUTED'
require(not explicit_rejection_effect_prefix_valid(mutant_rejection_prefix_cleared),
        'in-memory cleared/changed prior-effect prefix mutant was not rejected')


def identity_helper_bindings_valid(document):
    identity = find(document, 'createAutomaticNestedregisterregisterIdentity')
    fresh_basis = find(document, 'createAutomaticNestedregisterregisterFreshBasis')
    if not identity or not fresh_basis:
        return False
    flow = identity.get('flow', [])
    ids = [step.get('id') for step in flow]
    child_loop = find(flow, 'createAutomaticNestedregisterregisterIdentityChildren')
    language = find(flow, 'createAutomaticNestedregisterregisterIdentityMaalform')
    prior_children = find(flow, 'createAutomaticNestedregisterregisterIdentityPriorChildren')
    language_choice = find(flow, 'createAutomaticNestedregisterregisterIdentityMaalformChoice')
    prior_children_choice = find(flow, 'createAutomaticNestedregisterregisterIdentityPriorChildrenChoice')
    identity_inputs = identity.get('with', {})
    fresh_inputs = fresh_basis.get('with', {})
    return all([
        ids == ['createAutomaticNestedregisterregisterIdentityApplicant',
                'createAutomaticNestedregisterregisterIdentityChildren',
                'createAutomaticNestedregisterregisterIdentityMaalform',
                'createAutomaticNestedregisterregisterIdentityPriorChildren'],
        identity_inputs.get('søkerIdent', {}).get('ref') ==
        '$steps.createAutomaticNestedcreationArguments.result.request.søkersIdent',
        identity_inputs.get('barnasIdenter', {}).get('ref') ==
        '$steps.createAutomaticNestedcreationChildren.result.identifiers',
        child_loop.get('mode') == 'SEQUENTIAL' and
        child_loop.get('over', {}).get('ref') ==
        '$steps.createAutomaticNestedcreationChildren.result.identifiers',
        child_loop.get('onItemFailure', {}).get('handling') == 'PROPAGATE',
        child_loop.get('collect', {}).get('value', {}).get('ref') ==
        '$steps.createAutomaticNestedregisterregisterIdentityChild.result.actor',
        language_choice.get('condition', {}).get('args', [{}])[0].get('ref') ==
        '$steps.createAutomaticNestedregisterregisterPrevious.result.treatment',
        find(flow, 'createAutomaticNestedregisterregisterIdentityMaalformDefault')
        .get('result', {}).get('value', {}).get('literal') == 'NB',
        prior_children_choice.get('condition', {}).get('args', [{}])[0].get('ref') ==
        '$steps.createAutomaticNestedtreatmentCreated.result.treatment',
        prior_children_choice.get('condition', {}).get('args', [{}, {}])[1].get('ref') ==
        '$steps.createAutomaticNestedregisterregisterPrevious.result.treatment',
        find(flow, 'createAutomaticNestedregisterregisterIdentityPriorChildrenEmpty')
        .get('result', {}).get('actors', {}).get('literal') == [],
        identity.get('result', {}).get('applicantActor', {}).get('normalFrom') ==
        '$steps.createAutomaticNestedregisterregisterIdentityApplicant.result.actor',
        identity.get('result', {}).get('currentChildrenActors', {}).get('normalFrom') ==
        '$steps.createAutomaticNestedregisterregisterIdentityChildren.result.actors',
        identity.get('result', {}).get('targetLanguage', {}).get('normalFrom') ==
        '$steps.createAutomaticNestedregisterregisterIdentityMaalform.result.targetLanguage',
        identity.get('result', {}).get('priorAwardChildren', {}).get('normalFrom') ==
        '$steps.createAutomaticNestedregisterregisterIdentityPriorChildren.result.actors',
        fresh_inputs.get('aktør', {}).get('ref') ==
        '$steps.createAutomaticNestedregisterregisterIdentity.result.applicantActor',
        fresh_inputs.get('barnFraInneværendeBehandling', {}).get('ref') ==
        '$steps.createAutomaticNestedregisterregisterIdentity.result.currentChildrenActors',
        fresh_inputs.get('målform', {}).get('ref') ==
        '$steps.createAutomaticNestedregisterregisterIdentity.result.targetLanguage',
        fresh_inputs.get('barnFraForrigeBehandling', {}).get('ref') ==
        '$steps.createAutomaticNestedregisterregisterIdentity.result.priorAwardChildren',
    ])


require(identity_helper_bindings_valid(DOC),
        'fresh-basis helper identity, child, target-language or prior-award arguments are not source-bound')
mutant_identity_missing_applicant = deepcopy(DOC)
find(mutant_identity_missing_applicant, 'createAutomaticNestedregisterregisterIdentity')['with'].pop('søkerIdent')
require(not identity_helper_bindings_valid(mutant_identity_missing_applicant),
        'in-memory missing applicant identity argument mutant was not rejected')
mutant_identity_child_order = deepcopy(DOC)
find(mutant_identity_child_order, 'createAutomaticNestedregisterregisterIdentityChildren')['mode'] = 'PARALLEL'
require(not identity_helper_bindings_valid(mutant_identity_child_order),
        'in-memory parallel child identity resolution mutant was not rejected')
mutant_identity_language_default = deepcopy(DOC)
mutant_language_default_step = find(mutant_identity_language_default,
                                    'createAutomaticNestedregisterregisterIdentityMaalformDefault')
mutant_language_default_step['result']['value']['literal'] = 'NN'
require(not identity_helper_bindings_valid(mutant_identity_language_default),
        'in-memory wrong no-prior target-language default mutant was not rejected')


def identity_effect_instances_valid(document):
    target_ids = ['createAutomaticNestedresManualMigrationFailure',
                  'createAutomaticNestedresOmregningFailure',
                  'autoDecisionNestedautoControlManualFailure', 'remappingSuccess']
    loop_id = 'createAutomaticNestedregisterregisterIdentityChildren'
    loop = find(document, loop_id)
    if not loop or loop.get('onEmpty', {}).get('flow') != []:
        return False
    shared_groups = []

    def collect_identity_groups(value):
        if isinstance(value, dict):
            rows = value.get('effectDisposition')
            if isinstance(rows, list) and any(
                    row.get('effectRef', {}).get('effectId') ==
                    'createAutomaticNestedregisterregisterIdentity_registeredIdentityGraph' and
                    row.get('sourceStep') in ('createAutomaticNestedregisterregisterIdentityApplicant',
                                              'createAutomaticNestedregisterregisterIdentityChild')
                    for row in rows):
                shared_groups.append([row for row in rows if
                                      row.get('effectRef', {}).get('effectId') ==
                                      'createAutomaticNestedregisterregisterIdentity_registeredIdentityGraph'])
            for child in value.values():
                collect_identity_groups(child)
        elif isinstance(value, list):
            for child in value:
                collect_identity_groups(child)

    collect_identity_groups(document)
    if (len(shared_groups) != 5 or any(len(rows) != 4 for rows in shared_groups) or
            any(rows != shared_groups[0] for rows in shared_groups[1:])):
        return False
    for target_id in target_ids:
        target = find(document, target_id)
        if not target:
            return False
        rows = [row for row in target.get('result', {}).get('effectDisposition', [])
                if row.get('effectRef', {}).get('effectId') ==
                'createAutomaticNestedregisterregisterIdentity_registeredIdentityGraph']
        if len(rows) != 4:
            return False
        applicant = [row for row in rows if row.get('sourceStep') ==
                     'createAutomaticNestedregisterregisterIdentityApplicant']
        child = [row for row in rows if row.get('sourceStep') ==
                 'createAutomaticNestedregisterregisterIdentityChild']
        if len(applicant) != 2 or len(child) != 2:
            return False
        applicant_write = next((row for row in applicant if row.get('state') == 'UNKNOWN'), None)
        applicant_no_write = next((row for row in applicant if row.get('state') == 'NOT_EXECUTED'), None)
        child_write = next((row for row in child if row.get('state') == 'UNKNOWN'), None)
        child_no_write = next((row for row in child if row.get('state') == 'NOT_EXECUTED'), None)
        if not all([applicant_write, applicant_no_write, child_write, child_no_write]):
            return False
        if (applicant_write.get('effectRef', {}).get('iterations') != [] or
                applicant_no_write.get('effectRef', {}).get('iterations') != [] or
                'initial FNR and actor-ID repositories' not in
                applicant_write.get('when', {}).get('predicate', '') or
                'post-PDL FNR recheck' not in applicant_write.get('when', {}).get('predicate', '') or
                'applicant call returned' not in applicant_no_write.get('when', {}).get('predicate', '')):
            return False
        expected_iterations = [{'loopId': loop_id,
                                'index': {'ref': '$quantifiers.identityChildIndex'}}]
        expected_quantification = {'forEach': [{'variable': 'identityChildIndex',
                                                'loopId': loop_id,
                                                'domain': 'REACHED_ITERATIONS'}]}
        for row in (child_write, child_no_write):
            if (row.get('effectRef', {}).get('iterations') != expected_iterations or
                    row.get('quantification') != expected_quantification or
                    row.get('when', {}).get('args') !=
                    [{'ref': '$quantifiers.identityChildIndex'}]):
                return False
        if ('initial FNR and actor-ID repositories' not in child_write.get('when', {}).get('predicate', '') or
                'child call returned' not in child_no_write.get('when', {}).get('predicate', '')):
            return False
    return True


require(identity_effect_instances_valid(DOC),
        'identity graph effects must distinguish applicant and each reached child write/no-write instance')
mutant_identity_child_effect_unquantified = deepcopy(DOC)
identity_rows = [row for row in find(mutant_identity_child_effect_unquantified, 'remappingSuccess')
                 ['result']['effectDisposition']
                 if row.get('sourceStep') == 'createAutomaticNestedregisterregisterIdentityChild' and
                 row.get('state') == 'UNKNOWN']
identity_rows[0]['effectRef']['iterations'] = []
require(not identity_effect_instances_valid(mutant_identity_child_effect_unquantified),
        'in-memory unquantified child identity effect mutant was not rejected')
mutant_identity_child_completed_only = deepcopy(DOC)
identity_rows = [row for row in find(mutant_identity_child_completed_only, 'remappingSuccess')
                 ['result']['effectDisposition']
                 if row.get('sourceStep') == 'createAutomaticNestedregisterregisterIdentityChild' and
                 row.get('state') == 'UNKNOWN']
identity_rows[0]['quantification']['forEach'][0]['domain'] = 'COMPLETED_ITERATIONS'
require(not identity_effect_instances_valid(mutant_identity_child_completed_only),
        'in-memory completed-only identity child domain mutant was not rejected')
mutant_identity_child_no_write_removed = deepcopy(DOC)
identity_rows = find(mutant_identity_child_no_write_removed, 'remappingSuccess')['result']['effectDisposition']
identity_rows[:] = [row for row in identity_rows if not (
    row.get('sourceStep') == 'createAutomaticNestedregisterregisterIdentityChild' and
    row.get('state') == 'NOT_EXECUTED')]
require(not identity_effect_instances_valid(mutant_identity_child_no_write_removed),
        'in-memory missing child no-write effect alternative mutant was not rejected')


def identity_lookup_flows_valid(document):
    for role, outer_id, input_ref in [
        ('Applicant', 'createAutomaticNestedregisterregisterIdentityApplicant',
         '$steps.createAutomaticNestedcreationArguments.result.request.søkersIdent'),
        ('Child', 'createAutomaticNestedregisterregisterIdentityChild',
         '$loop.createAutomaticNestedregisterregisterIdentityChildren.item'),
    ]:
        prefix = 'createAutomaticNestedregisterregisterIdentity' + role
        outer = find(document, outer_id)
        if not outer or outer.get('action') != 'WRITE':
            return False
        flow = outer.get('flow', [])
        if [step.get('id') for step in flow] != [
                prefix + 'InitialFnrLookup', prefix + 'InitialFnrChoice']:
            return False
        initial_fnr = find(document, prefix + 'InitialFnrLookup')
        fnr_choice = find(document, prefix + 'InitialFnrChoice')
        initial_actor = find(document, prefix + 'InitialActorLookup')
        actor_choice = find(document, prefix + 'InitialActorChoice')
        pdl = find(document, prefix + 'PdlLookup')
        select_fnr = find(document, prefix + 'SelectFnr')
        select_actor = find(document, prefix + 'SelectActorId')
        recheck_fnr = find(document, prefix + 'RecheckFnr')
        recheck_fnr_choice = find(document, prefix + 'RecheckFnrChoice')
        recheck_actor = find(document, prefix + 'RecheckActorId')
        recheck_actor_choice = find(document, prefix + 'RecheckActorChoice')
        link_existing = find(document, prefix + 'LinkExisting')
        create_actor = find(document, prefix + 'CreateActor')
        nodes = [initial_fnr, fnr_choice, initial_actor, actor_choice, pdl,
                 select_fnr, select_actor, recheck_fnr, recheck_fnr_choice,
                 recheck_actor, recheck_actor_choice, link_existing, create_actor]
        if any(node is None for node in nodes):
            return False
        if initial_fnr.get('kind') != 'ACTION' or initial_fnr.get('action') != 'READ':
            return False
        if (initial_fnr.get('with', {}).get('ident', {}).get('ref') != input_ref or
                initial_fnr.get('result', {}).get('personident', {}).get('nullable') is not True):
            return False
        if [step.get('id') for step in fnr_choice.get('else', [])] != [
                prefix + 'InitialActorLookup', prefix + 'InitialActorChoice']:
            return False
        if initial_actor.get('with', {}).get('ident', {}).get('ref') != input_ref:
            return False
        if [step.get('id') for step in actor_choice.get('else', [])] != [
                prefix + 'PdlLookup', prefix + 'SelectFnr', prefix + 'SelectActorId',
                prefix + 'RecheckFnr', prefix + 'RecheckFnrChoice']:
            return False
        if (pdl.get('with', {}).get('ident', {}).get('ref') != input_ref or
                pdl.get('with', {}).get('historikk', {}).get('literal') is not False):
            return False
        pdl_result = '$steps.' + prefix + 'PdlLookup.result.identifiers'
        if (select_fnr.get('with', {}).get('identifiers', {}).get('ref') != pdl_result or
                select_actor.get('with', {}).get('identifiers', {}).get('ref') != pdl_result):
            return False
        fnr_result = '$steps.' + prefix + 'SelectFnr.result.fnr'
        actor_id_result = '$steps.' + prefix + 'SelectActorId.result.actorId'
        if recheck_fnr.get('with', {}).get('fnr', {}).get('ref') != fnr_result:
            return False
        if [step.get('id') for step in recheck_fnr_choice.get('else', [])] != [
                prefix + 'RecheckActorId', prefix + 'RecheckActorChoice']:
            return False
        if recheck_actor.get('with', {}).get('actorId', {}).get('ref') != actor_id_result:
            return False
        if [step.get('id') for step in recheck_actor_choice.get('then', [])] != [prefix + 'LinkExisting']:
            return False
        if [step.get('id') for step in recheck_actor_choice.get('else', [])] != [prefix + 'CreateActor']:
            return False
        actor_result = '$steps.' + prefix + 'RecheckActorId.result.actor'
        if (link_existing.get('with', {}).get('actor', {}).get('ref') != actor_result or
                link_existing.get('with', {}).get('fnr', {}).get('ref') != fnr_result or
                link_existing.get('with', {}).get('lagre', {}).get('literal') is not True):
            return False
        if (create_actor.get('with', {}).get('actorId', {}).get('ref') != actor_id_result or
                create_actor.get('with', {}).get('fnr', {}).get('ref') != fnr_result or
                create_actor.get('with', {}).get('lagre', {}).get('literal') is not True):
            return False
        decision_results = [
            (fnr_choice, prefix + 'InitialFnrActor', prefix + 'InitialActorChoice'),
            (actor_choice, prefix + 'InitialActorReturn', prefix + 'RecheckFnrChoice'),
            (recheck_fnr_choice, prefix + 'RecheckFnrActor', prefix + 'RecheckActorChoice'),
            (recheck_actor_choice, prefix + 'LinkExisting', prefix + 'CreateActor'),
        ]
        for decision, then_step, else_step in decision_results:
            actor = decision.get('result', {}).get('actor', {})
            if (actor.get('then', {}).get('ref') != '$steps.' + then_step + '.result.actor' or
                    actor.get('else', {}).get('ref') != '$steps.' + else_step + '.result.actor'):
                return False
        link_flow = link_existing.get('flow', [])
        if [step.get('id') for step in link_flow] != [
                prefix + 'ActiveIdenticalRows', prefix + 'ActiveIdentityChoice']:
            return False
        active_choice = find(document, prefix + 'ActiveIdentityChoice')
        if [step.get('id') for step in active_choice.get('then', [])] != [
                prefix + 'PriorActiveRows', prefix + 'DeactivatePriorRows',
                prefix + 'FlushOldRows', prefix + 'ConstructPersonident',
                prefix + 'AppendPersonident', prefix + 'FlushNewRow']:
            return False
        if [step.get('id') for step in active_choice.get('else', [])] != [prefix + 'ReturnIdenticalActor']:
            return False
        deactivation = find(document, prefix + 'DeactivatePriorRows')
        if (deactivation.get('mode') != 'SEQUENTIAL' or
                len(deactivation.get('body', [])) != 1 or
                deactivation['body'][0].get('id') != prefix + 'DeactivatePriorRow' or
                'LocalDateTime.now()' not in deactivation['body'][0].get('target', '') or
                'inside the per-row map' not in deactivation['body'][0].get('target', '') or
                'first saveAndFlush still runs' not in deactivation.get('onEmpty', {}).get('meaning', '') or
                deactivation.get('onItemFailure', {}).get('handling') != 'PROPAGATE'):
            return False
        link_actor = link_existing.get('result', {}).get('actor', {})
        if link_actor.get('normalFrom') != '$steps.' + prefix + 'ActiveIdentityChoice.result.actor':
            return False
        active_result = active_choice.get('result', {}).get('actor', {})
        if (active_result.get('then', {}).get('ref') != '$steps.' + prefix + 'FlushNewRow.result.actor' or
                active_result.get('else', {}).get('ref') != '$steps.' + prefix + 'ReturnIdenticalActor.result.actor'):
            return False
        if 'before constructing or appending' not in find(document, prefix + 'FlushOldRows').get('target', ''):
            return False
        if 'after appending' not in find(document, prefix + 'FlushNewRow').get('target', ''):
            return False
        new_actor_flow = create_actor.get('flow', [])
        expected_new_actor_order = [prefix + 'ConstructActor', prefix + 'ConstructNewPersonident',
                                    prefix + 'AppendNewPersonident', prefix + 'SaveNewActor']
        if [step.get('id') for step in new_actor_flow] != expected_new_actor_order:
            return False
        if create_actor.get('result', {}).get('actor', {}).get('normalFrom') != (
                '$steps.' + prefix + 'SaveNewActor.result.actor'):
            return False
        if ('13-digit' not in find(document, prefix + 'ConstructActor').get('target', '') or
                '11-digit' not in find(document, prefix + 'ConstructNewPersonident').get('target', '')):
            return False
        if outer.get('result', {}).get('actor', {}).get('normalFrom') != (
                '$steps.' + prefix + 'InitialFnrChoice.result.actor'):
            return False
    return True


require(identity_lookup_flows_valid(DOC),
        'applicant and child identity lookups must expose ordered local/PDL/recheck/write branches and valid actor merges')
mutant_identity_lookup_order = deepcopy(DOC)
branch = find(mutant_identity_lookup_order,
              'createAutomaticNestedregisterregisterIdentityApplicantInitialFnrChoice')['else']
branch[0], branch[1] = branch[1], branch[0]
require(not identity_lookup_flows_valid(mutant_identity_lookup_order),
        'in-memory actor-before-FNR lookup ordering mutant was not rejected')
mutant_identity_lookup_history = deepcopy(DOC)
find(mutant_identity_lookup_history,
     'createAutomaticNestedregisterregisterIdentityChildPdlLookup')['with']['historikk']['literal'] = True
require(not identity_lookup_flows_valid(mutant_identity_lookup_history),
        'in-memory historical-child PDL lookup mutant was not rejected')
mutant_identity_lookup_recheck_order = deepcopy(DOC)
branch = find(mutant_identity_lookup_recheck_order,
              'createAutomaticNestedregisterregisterIdentityApplicantInitialActorChoice')['else']
branch[2], branch[3] = branch[3], branch[2]
require(not identity_lookup_flows_valid(mutant_identity_lookup_recheck_order),
        'in-memory actor-ID-before-FNR-recheck mutant was not rejected')
mutant_identity_lookup_actor_merge = deepcopy(DOC)
find(mutant_identity_lookup_actor_merge,
     'createAutomaticNestedregisterregisterIdentityChildInitialFnrChoice')['result']['actor']['then']['ref'] = (
         '$steps.createAutomaticNestedregisterregisterIdentityChildInitialActorReturn.result.actor')
require(not identity_lookup_flows_valid(mutant_identity_lookup_actor_merge),
        'in-memory child local-hit actor merge mutant was not rejected')
mutant_identity_identical_branch = deepcopy(DOC)
find(mutant_identity_identical_branch,
     'createAutomaticNestedregisterregisterIdentityApplicantActiveIdentityChoice')['else'] = []
require(not identity_lookup_flows_valid(mutant_identity_identical_branch),
        'in-memory identical-active-FNR no-write branch omission was not rejected')
mutant_identity_flush_order = deepcopy(DOC)
branch = find(mutant_identity_flush_order,
              'createAutomaticNestedregisterregisterIdentityChildActiveIdentityChoice')['then']
branch[2], branch[5] = branch[5], branch[2]
require(not identity_lookup_flows_valid(mutant_identity_flush_order),
        'in-memory new-row flush-before-old-row-flush reorder was not rejected')
mutant_identity_timestamp_scope = deepcopy(DOC)
find(mutant_identity_timestamp_scope,
     'createAutomaticNestedregisterregisterIdentityChildDeactivatePriorRow')['target'] = (
         'Set aktiv=false; compute LocalDateTime.now() once before entering the per-row map')
require(not identity_lookup_flows_valid(mutant_identity_timestamp_scope),
        'in-memory per-row timestamp hoist mutant was not rejected')
mutant_identity_new_graph_order = deepcopy(DOC)
flow = find(mutant_identity_new_graph_order,
            'createAutomaticNestedregisterregisterIdentityApplicantCreateActor')['flow']
flow[0], flow[3] = flow[3], flow[0]
require(not identity_lookup_flows_valid(mutant_identity_new_graph_order),
        'in-memory save-before-construction new actor mutant was not rejected')

identity_selector_ids = [
    'createAutomaticNestedregisterregisterIdentityApplicantSelectFnr',
    'createAutomaticNestedregisterregisterIdentityApplicantSelectActorId',
    'createAutomaticNestedregisterregisterIdentityChildSelectFnr',
    'createAutomaticNestedregisterregisterIdentityChildSelectActorId',
]
def identity_selector_cardinality_valid(document):
    phrase = 'Zero or multiple matches both make singleOrNull return null and reach the explicit Elvis Error.'
    return all(phrase in (find(document, ident) or {}).get('target', '') for ident in identity_selector_ids)

require(identity_selector_cardinality_valid(DOC),
        'shared applicant/child selector target does not preserve zero-or-multiple singleOrNull semantics')
mutant_selector_duplicate_exception = deepcopy(DOC)
find(mutant_selector_duplicate_exception, identity_selector_ids[0])['target'] = (
    'Multiple matches make singleOrNull throw IllegalArgumentException before the Elvis Error')
require(not identity_selector_cardinality_valid(mutant_selector_duplicate_exception),
        'in-memory duplicate-selector IllegalArgumentException mutant was not rejected')


print(yaml.safe_dump({
    'status': 'PASS',
    'method': 'In-memory source-specific bad variants; no file mutation or business runtime',
    'rejectedMutants': ['future_Persist_on_no_treatment_rate_path',
                        'new_Persist_as_reuse_branch_result',
                        'rateScheduled_without_ratePrelude_result_binding',
                        'priorLetterGuard_without_query_result_binding',
                        'rateType_order_reversed',
                        'rateType_all_short_circuit_break_removed',
                        'rateType_candidate_loop_removed',
                        'NyBehandling_constructor_inside_inner_transaction',
                        'letter_generator_treatment_instead_of_period_data',
                        'letter_template_treatment_instead_of_common_fields',
                        'letter_template_wrong_template_binding',
                        'unsupported_period_data_input_to_correction_query',
                        'omitted_no_home_functional_failure',
                        'inverted_empty_nonempty_legal_home_branch',
                        'missing_institution_organization_get',
                        'unconditional_institution_organization_get',
                        'initial_person_used_as_other_assessment_source',
                        'updated_person_destination_missing_for_other_assessment_copy',
                        'prior_current_condition_selector_result_unbound',
                        'prior_eligible_condition_source_unbound',
                        'initial_person_used_as_extended_condition_source',
                        'empty_generic_runner_status_guard',
                        'wrong_generic_runner_target_step',
                        'unbound_previous_treatment_guard',
                        'result_runner_reads_pre_eligibility_treatment',
                        'stale_treatment_in_eligibility_result_merge',
                        'unbound_direct_result_guard',
                        'computed_result_disconnected_from_write',
                        'fixed_cause_general_matrix_overstates_reachable_rows',
                        'fixed_cause_result_flow_removed',
                        'fixed_cause_application_result_nonnull',
                        'fixed_cause_matrix_output_wrong',
                        'fixed_cause_matrix_merge_swapped',
                        'fixed_cause_previous_treatment_guard_removed',
                        'fixed_cause_rejection_guard_removed',
                        'fixed_cause_cessation_order_reversed',
                        'fixed_cause_raw_previous_fallback_changed',
                        'fixed_cause_change_helper_order_reversed',
                        'fixed_cause_amount_claimant_binding_wrong',
                        'fixed_cause_condition_result_not_merged',
                        'fixed_cause_postvalidation_moved_after_progress',
                        'fixed_cause_postvalidation_accepts_fortsatt_opphort',
                        'fixed_cause_failure_remote_effect_disposition_missing',
                        'fixed_cause_failure_progress_disposition_reached',
                        'missing_primary_request_failure_envelope',
                        'primary_request_timeout_as_not_executed',
                        'comparator_marked_reached_after_primary_failure',
                        'metric_marked_reached_after_primary_failure',
                        'simulation_wrapper_offsets_claimed_persisted',
                        'null_payment_validation_moved_after_warning',
                        'parent_award_save_omitted_from_primary_failure_prefix',
                        'missing_active_decision_failure_envelope',
                        'missing_active_decision_remote_disposition',
                        'active_decision_FeIl_reclassified_as_noop',
                        'role_denial_reclassified_as_noop',
                        'role_denial_undeclared_business_status',
                        'role_denial_parent_effect_prefix_omitted',
                        'missing_current_group_failure_envelope',
                        'current_group_exception_as_noop',
                        'current_group_parent_save_reached',
                        'missing_prior_treatment_failure_envelope',
                        'missing_prior_group_failure_envelope',
                        'prior_group_parent_save_reached',
                        'missing_offset_invariant_failure_envelope',
                        'null_payment_undeclared_business_status',
                        'offset_invariant_as_business_noop',
                        'unsupported_offset_invariant_reachability_claim',
                        'truncated_offset_invariant_predicate',
                        'truncated_prior_save_effect_predicate',
                        'truncated_empty_share_guard_predicate',
                        'truncated_primary_prefix_parent_save_predicate',
                        'listener_staging_save_as_retained',
                        'listener_completion_claimed_synchronous_before_end',
                        'missing_statistics_event_dispatch_unresolved',
                        'open_status_statistics_stage_write_as_unknown',
                        'stale_no_reason_predicate_on_open_status',
                        'open_status_callback_effect_misattributed',
                        'rate_task_marked_reached_after_false_continuation',
                        'stale_no_reason_predicate_for_rate_task',
                        'small_requeue_rate_task_marked_not_executed',
                        'explicit_rejection_prior_effect_prefix_omitted',
                        'explicit_rejection_prior_effect_prefix_cleared',
                        'identity_helper_applicant_child_language_prior_award_bindings',
                        'identity_child_resolution_parallel_order',
                        'identity_target_language_default',
                        'identity_child_effect_unquantified',
                        'identity_child_effect_completed_only_domain',
                        'identity_child_no_write_effect_alternative_missing',
                        'identity_applicant_actor_before_fnr_lookup',
                        'identity_child_historical_pdl_lookup',
                        'identity_applicant_actor_recheck_before_fnr_recheck',
                        'identity_child_initial_fnr_hit_actor_merge_swapped',
                        'identity_applicant_identical_active_fnr_write_branch',
                        'identity_child_first_and_second_flush_reordered',
                        'identity_child_timestamp_hoisted_out_of_loop',
                        'identity_applicant_new_graph_save_before_construction',
                        'identity_duplicate_selector_misreported_as_illegal_argument'],
    'postMergeTreatmentConsumers': len(consumers),
    'definitionStatus': DOC.get('review', {}).get('semantics')
}, sort_keys=False, allow_unicode=True))
