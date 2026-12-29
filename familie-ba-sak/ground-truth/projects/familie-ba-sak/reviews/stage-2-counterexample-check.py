#!/usr/bin/env python3
"""Read-only in-memory negative mutations of actual GT; no HTTP/DB/task execution."""
import copy
import importlib.util
import json
from pathlib import Path
import sys
import yaml

GT = Path(__file__).resolve().parents[1]


def module(name, file):
    spec = importlib.util.spec_from_file_location(name, GT / 'reviews' / file)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def load(ident, continuation=False):
    directory = 'continuations' if continuation else 'definitions'
    return yaml.load((GT / 'endpoint-facts' / directory / (ident + '.yaml')).read_text(), Loader=yaml.CSafeLoader)


def fixpoint_source_errors(document):
    # Bounded source-specific guard/termination check for the Kompetanse fixpoint.
    s1 = module('fixpoint_owner_s1', 'stage-1-remediation-check.py')
    by_id = s1.indexed(document)
    fixpoint = by_id.get('recursiveUpdate', {})
    expected = {'exists': {'ref': '$fixpoint.recursiveUpdate.test.result.candidate'}}
    errors = []
    if fixpoint.get('kind') != 'FIXPOINT':
        errors.append('recursive schema update must use FIXPOINT')
    if fixpoint.get('condition') != expected:
        errors.append('continue only while first changed overlapping candidate exists')
    if not any(v.get('id') == 'fixReplaceAndMerge' for v in fixpoint.get('body', []) if isinstance(v, dict)):
        errors.append('normal iteration must replace and merge before next state')
    if fixpoint.get('nextState', {}).get('update') != {'ref': '$fixpoint.recursiveUpdate.state.update'}:
        errors.append('source update remains stable across recursive collection transitions')
    inverse = by_id.get('inverseCandidate', {})
    candidate_steps = by_id
    for ident in ('shortenedPeriodCandidate', 'removedChildrenCandidate', 'combinedCandidate'):
        if 'singleOrNull' not in candidate_steps.get(ident, {}).get('target', ''):
            errors.append(ident + ' must retain source singleOrNull cardinality')
    expected_conditions = {
        'chooseCombined': '$steps.combinedCandidate.result.candidate',
        'chooseRemovedChildren': '$steps.removedChildrenCandidate.result.candidate',
        'chooseShortenedPeriod': '$steps.shortenedPeriodCandidate.result.candidate',
    }
    for ident, ref in expected_conditions.items():
        condition = candidate_steps.get(ident, {}).get('condition', {})
        if condition.get('ne', [{}])[0].get('ref') != ref:
            errors.append('source inverse priority candidate mismatch at ' + ident)
    if candidate_steps.get('chooseCombined', {}).get('else', [{}])[0].get('id') != 'chooseRemovedChildren':
        errors.append('combined inverse candidate must precede child-only candidate')
    if candidate_steps.get('chooseRemovedChildren', {}).get('else', [{}])[0].get('id') != 'chooseShortenedPeriod':
        errors.append('child-only inverse candidate must precede period-only candidate')
    if inverse.get('result', {}).get('candidate', {}).get('from', {}).get('ref') != '$steps.chooseCombined.result.candidate':
        errors.append('inverse candidate result must come from priority decision')
    return errors


def manual_owner_errors(document):
    """Check nullable false/null result merge against the source == true branch."""
    s1 = module('manual_owner_s1', 'stage-1-remediation-check.py')
    by_id = s1.indexed(document)
    decision = by_id.get('manualApplicationOwner', {})
    condition = decision.get('condition')
    if isinstance(condition, dict):
        condition = {key: value for key, value in condition.items() if key != 'evidence'}
    expected_condition = {'eq': [{'ref': '$steps.manualApplicationFlag.result.flag'},
                                 {'literal': True}]}
    errors = []
    if condition != expected_condition:
        return ['manual application flag decision differs from nullable source == true']
    bindings = decision.get('result', {}).get('application', {}).get('bindings', [])
    if not any(b.get('when') == condition
               and b.get('from', {}).get('ref') == '$steps.manualApplicationTrue.result.application'
               for b in bindings):
        errors.append('true branch is not bound to familie-ba-sak')
    null_when = {'not': condition}
    if not any(b.get('when') == null_when
               and b.get('from', {}).get('ref') == '$steps.manualApplicationNull.result.application'
               for b in bindings):
        errors.append('false and null do not both bind the source else-null value')
    if by_id.get('manualApplicationNull', {}).get('result', {}).get('application', {}).get('literal', 'missing') is not None:
        errors.append('source else branch must bind explicit null')
    return errors


def autobrev_rate_requeue_errors(document):
    # Source-specific gate for the independent rate task commit before requeue.
    s1 = module('autobrev_rate_s1', 'stage-1-remediation-check.py')
    byid = s1.indexed(document)
    declared_refs = [item.get('id') for item in document.get('continuations', [])]
    flow_refs = {node.get('continuationRef') for node in byid.values()
                 if node.get('continuationRef')}
    errors = []
    if len(declared_refs) != len(set(declared_refs)):
        errors.append('continuation registry must not duplicate target IDs')
    if set(declared_refs) != flow_refs:
        errors.append('continuation registry must match unique source schedule targets')
    requeue = byid.get('smallRequeue', {})
    background = requeue.get('result', {}).get('background', {})
    if background.get('status') != 'SCHEDULED' or 'task.satsendring' not in background.get('continuationRefs', []):
        errors.append('true rate-requeue branch must retain the committed scheduled task reference')
    expected = {
        'ratePreludeNestedSaveRecord_ratePreludeNestedRateRecord',
        'ratePreludeNestedSchedule_ratePreludeNestedScheduleRow',
        'ratePreludeNestedSchedule_ratePreludeNestedScheduleJob',
    }
    actual = [e for e in requeue.get('result', {}).get('effectDisposition', [])
              if e.get('effectRef', {}).get('effectId') in expected]
    for effect_id in expected:
        matches = [e for e in actual if e.get('effectRef', {}).get('effectId') == effect_id]
        if len(matches) != 1 or matches[0].get('state') != 'COMMITTED':
            errors.append(effect_id + ' must have exactly one COMMITTED true-branch disposition')
        elif matches[0].get('sourceTransactionContext', {}).get('id') != 'ratePreludeNestedRateTx':
            errors.append(effect_id + ' must identify the REQUIRES_NEW transaction')
    project = GT.parents[2]
    task_source = (project / 'src/main/kotlin/no/nav/familie/ba/sak/task/OpprettTaskService.kt').read_text()
    start_source = (project / 'src/main/kotlin/no/nav/familie/ba/sak/kjerne/autovedtak/satsendring/StartSatsendring.kt').read_text()
    caller_source = (project / 'src/main/kotlin/no/nav/familie/ba/sak/kjerne/autovedtak/omregning/AutobrevOpphørSmåbarnstilleggService.kt').read_text()
    if '@Transactional(propagation = Propagation.REQUIRES_NEW)' not in task_source or 'fun opprettSatsendringTask' not in task_source:
        errors.append('source no longer confirms REQUIRES_NEW task service boundary')
    if 'satskjøringRepository.save(Satskjøring(fagsakId = fagsakId, satsTidspunkt = satstidspunkt))' not in task_source:
        errors.append('source Satskjøring persistence anchor changed')
    if 'opprettTaskService.opprettSatsendringTask(fagsakId, hentAktivSatsendringstidspunkt())' not in start_source:
        errors.append('StartSatsendring task service call anchor changed')
    if 'if (startSatsendring.sjekkOgOpprettSatsendringVedGammelSats(fagsakId))' not in caller_source or 'throw RekjørSenereException(' not in caller_source:
        errors.append('source requeue must remain after a true rate task result')
    return errors

def autobrev_unreachable_effect_errors(document):
    # Conservative syntactic may-reach analysis for the 0.2.5 source-ordered flow.
    s1 = module('autobrev_reach_s1', 'stage-1-remediation-check.py')
    byid = s1.indexed(document)
    unreachable = []
    def merge(states):
        states = [state for state in states if state is not None]
        if not states:
            return None
        return (set().union(*(state[0] for state in states)),
                set.intersection(*(state[1] for state in states)))
    def all_ids(nodes):
        result = set()
        for node in nodes or []:
            if not isinstance(node, dict):
                continue
            if node.get('id'):
                result.add(node['id'])
            for key in ('body', 'flow', 'then', 'else'):
                value = node.get(key)
                if isinstance(value, list):
                    result.update(all_ids(value))
            for case in node.get('cases', []) if isinstance(node.get('cases'), list) else []:
                if isinstance(case, dict):
                    result.update(all_ids(case.get('flow', [])))
            default = node.get('default')
            if isinstance(default, dict):
                result.update(all_ids(default.get('flow', [])))
            elif isinstance(default, list):
                result.update(all_ids(default))
            for key in ('onEmpty', 'onItemFailure'):
                boundary = node.get(key)
                if isinstance(boundary, dict):
                    result.update(all_ids(boundary.get('flow', [])))
        return result
    def sequence(nodes, state):
        if state is None:
            return None
        may, must = state
        for node in nodes or []:
            if not isinstance(node, dict):
                continue
            ident = node.get('id')
            reached_may = may | ({ident} if ident else set())
            reached_must = must | ({ident} if ident else set())
            kind = node.get('kind')
            if kind == 'END':
                for disposition in node.get('result', {}).get('effectDisposition', []) or []:
                    if disposition.get('sourceStep') not in reached_may and disposition.get('state') != 'NOT_EXECUTED':
                        unreachable.append((node.get('id'), disposition.get('sourceStep'),
                                            disposition.get('effectRef', {}).get('effectId'), disposition.get('state')))
                return None
            if kind == 'DECISION':
                exits = []
                for arm in ('then', 'else'):
                    branch_exit = sequence(node.get(arm), (reached_may, reached_must))
                    if branch_exit is not None:
                        exits.append(branch_exit)
                state = merge(exits)
                if state is None:
                    return None
                may, must = state
            elif kind == 'SWITCH':
                exits = []
                for case in node.get('cases', []) if isinstance(node.get('cases'), list) else []:
                    if isinstance(case, dict):
                        branch_exit = sequence(case.get('flow', []), (reached_may, reached_must))
                        if branch_exit is not None:
                            exits.append(branch_exit)
                default = node.get('default')
                default_flow = default.get('flow', []) if isinstance(default, dict) else default
                if isinstance(default_flow, list):
                    branch_exit = sequence(default_flow, (reached_may, reached_must))
                    if branch_exit is not None:
                        exits.append(branch_exit)
                state = merge(exits)
                if state is None:
                    return None
                may, must = state
            elif kind == 'TRANSACTION':
                state = sequence(node.get('body', []), (reached_may, reached_must))
                if state is None:
                    return None
                may, must = state
            elif kind in ('LOOP', 'FIXPOINT'):
                body = node.get('body', [])
                sequence(body, (reached_may, reached_must))
                may = reached_may | all_ids(body)
                must = reached_must
                empty = node.get('onEmpty')
                if isinstance(empty, dict):
                    sequence(empty.get('flow', []), (reached_may, reached_must))
                    may |= all_ids(empty.get('flow', []))
            else:
                nested = node.get('flow')
                if isinstance(nested, list):
                    state = sequence(nested, (reached_may, reached_must))
                    if state is None:
                        return None
                    may, must = state
                else:
                    may, must = reached_may, reached_must
                for failure in node.get('onFailure', []) if isinstance(node.get('onFailure'), list) else []:
                    sequence(failure.get('flow', []), (reached_may, reached_must))
        return may, must
    sequence(document.get('flow', []), (set(), set()))
    return [f'{end}: {effect} from unreachable producer {step} cannot be {state}'
            for end, step, effect, state in unreachable]


def autobrev_prior_letter_effect_errors(document):
    # The fixed small-child cause maps to two nonempty Infotrygd codes. A
    # thrown request propagates before later gates; descendants require a
    # normally returned Boolean. The sole earlier no-reason END precedes it.
    s1 = module('autobrev_prior_letter_s1', 'stage-1-remediation-check.py')
    errors = []
    def walk(nodes):
        for node in nodes if isinstance(nodes, list) else []:
            if not isinstance(node, dict):
                continue
            if node.get('kind') == 'END':
                for item in node.get('result', {}).get('effectDisposition', []) or []:
                    if item.get('effectRef', {}).get('effectId') != 'smallGatePriorLetters_smallGateLetterQuery':
                        continue
                    expected = 'NOT_EXECUTED' if node.get('id') == 'skipNoReason' else 'RETAINED'
                    if item.get('state') != expected:
                        errors.append(f"{node.get('id')}: prior-letter query state must be {expected} on this source path")
            for key in ('body', 'flow', 'then', 'else'):
                walk(node.get(key))
            for case in node.get('cases', []) or []:
                walk(case.get('flow'))
            walk(node.get('default'))
    walk(document.get('flow', []))
    root = GT.parents[2]
    service = (root / 'src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/infotrygd/InfotrygdService.kt').read_text()
    client = (root / 'src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/infotrygd/InfotrygdBarnetrygdClient.kt').read_text()
    gate = (root / 'src/main/kotlin/no/nav/familie/ba/sak/kjerne/autovedtak/omregning/AutovedtakBrevService.kt').read_text()
    caller = (root / 'src/main/kotlin/no/nav/familie/ba/sak/kjerne/autovedtak/omregning/AutobrevOpphørSmåbarnstilleggService.kt').read_text()
    if 'brevkoder.isEmpty()' not in service or 'harNyligSendtBrevFor(søkerIdenter, brevkoder)' not in service:
        errors.append('fixed gate request must use the non-empty cause-specific letter-code request path')
    if 'throw RuntimeException(' not in client or 'harNyligSendtBrevFor' not in client:
        errors.append('prior-letter client failure must propagate as a runtime exception')
    if 'if (harSendtBrevFraInfotrygd(fagsakId, behandlingsårsak))' not in gate or 'return false' not in gate:
        errors.append('later gates must follow the normal prior-letter Boolean result')
    if '                return\n            }' not in caller:
        errors.append('no-reason return must precede the prior-letter gate')
    return errors



def autobrev_status_simulation_errors(document):
    s1 = module('autobrev_status_s1', 'stage-1-remediation-check.py')
    byid = s1.indexed(document)
    errors = []
    status = byid.get('createAutomaticNestedresStatus', {})
    local = status.get('localEffects', []) or []
    external = status.get('externalEffects', []) or []
    stage_id = 'createAutomaticNestedresStatus_resStatusStageWrite'
    if not any(e.get('id') == stage_id and 'SAKSSTATISTIKK_MELLOMLAGRING' in e.get('target', '')
               for e in local):
        errors.append('treatment status event must record its local statistics staging row')
    if any('PDL' in str(e.get('target', '')) for e in external):
        errors.append('treatmentId statistics event mapping does not call PDL')
    def walk_refs(value):
        if isinstance(value, dict):
            yield value
            for child in value.values():
                yield from walk_refs(child)
        elif isinstance(value, list):
            for child in value:
                yield from walk_refs(child)
    all_ids = [v.get('effectRef', {}).get('effectId') for v in walk_refs(document)
               if isinstance(v, dict) and isinstance(v.get('effectRef'), dict)]
    if 'createAutomaticNestedresStatus_resStatusRemote' in all_ids:
        errors.append('obsolete PDL statistics effect reference remains')
    root = GT.parents[2]
    stats = (root / 'src/main/kotlin/no/nav/familie/ba/sak/statistikk/saksstatistikk/SaksstatistikkService.kt').read_text()
    treatment_map = stats.split('fun mapTilBehandlingDVH', 1)[1].split('fun mapTilSakDvh', 1)[0]
    if 'personopplysningerService.' in treatment_map or 'hentLandkode' in treatment_map:
        errors.append('treatment statistics mapper unexpectedly contains a PDL/person lookup')
    listener = (root / 'src/main/kotlin/no/nav/familie/ba/sak/statistikk/saksstatistikk/SaksstatistikkEventListener.kt').read_text()
    if 'event.behandlingId != null' not in listener or 'saksstatistikkMellomlagringRepository.save' not in listener:
        errors.append('treatment event listener source no longer confirms the local staging save')
    result = byid.get('createAutomaticNestedresOmregningFailure', {}).get('result', {})
    dispositions = result.get('effectDisposition', []) or []
    rows = {}
    for item in dispositions:
        rows.setdefault(item.get('effectRef', {}).get('effectId'), []).append(item)
    expected = {
        'createAutomaticNestedresStatus_resStatusWrite': {'UNKNOWN', 'NOT_EXECUTED'},
        stage_id: {'UNKNOWN', 'NOT_EXECUTED'},
        'createAutomaticNestedresSimulate_resSimWrite': {'UNKNOWN', 'NOT_EXECUTED'},
        'createAutomaticNestedresSimulate_resSimRemote': {'RETAINED', 'NOT_EXECUTED'},
    }
    for eid, states in expected.items():
        actual = rows.get(eid, [])
        if {item.get('state') for item in actual} != states:
            errors.append(f'{eid}: failure terminal states must be {sorted(states)} on mutually exclusive source paths')
    def has_state(eid, state, text):
        return any(item.get('state') == state and text in item.get('when', {}).get('predicate', '')
                   for item in rows.get(eid, []))
    if not has_state('createAutomaticNestedresStatus_resStatusWrite', 'UNKNOWN', 'direct predicate is true'):
        errors.append('status write UNKNOWN must be selected only by direct predicate true')
    if not has_state('createAutomaticNestedresStatus_resStatusWrite', 'NOT_EXECUTED', 'direct predicate is false'):
        errors.append('status write NOT_EXECUTED must be selected only by simulation branch')
    if not has_state('createAutomaticNestedresSimulate_resSimWrite', 'UNKNOWN', 'direct predicate is false'):
        errors.append('simulation write UNKNOWN must be selected only by simulation branch')
    if not has_state('createAutomaticNestedresSimulate_resSimWrite', 'NOT_EXECUTED', 'direct predicate is true'):
        errors.append('simulation write NOT_EXECUTED must be selected only by direct branch')
    remote = rows.get('createAutomaticNestedresSimulate_resSimRemote', [])
    if not any(x.get('state') == 'RETAINED' and 'generated nonempty payment periods' in x.get('when', {}).get('predicate', '') for x in remote):
        errors.append('simulation remote RETAINED requires nonempty generated periods and normal return')
    if not any(x.get('state') == 'NOT_EXECUTED' and 'no generated payment periods' in x.get('when', {}).get('predicate', '') for x in remote):
        errors.append('simulation remote NOT_EXECUTED must cover its no-period/no-change early returns')
    return errors

def autobrev_reached_effect_errors(document):
    # Source-specific prefixes where the named END proves the effect producer
    # returned or was saved before that terminal. Commit/dispatch is separate.
    required = {
        'manualSuccess': {'saveManual_saveManualRow'},
        'createAutomaticNestedresOmregningFailure': {'createAutomaticNestedresSave_resTreatment', 'createAutomaticNestedresNullChange_resNullChangeWrite', 'createAutomaticNestedresPeriods_resPeriodsWrite'},
        'createAutomaticNestedcreationInfotrygdRejected': {'createAutomaticNestedcreationInfotrygd_creationInfotrygdRead'},
        'autoDecisionNestedautoControlManualFailure': {'overrideExplanation_remappingExplanation'},
        'remappingSuccess': {'overrideExplanation_remappingExplanation', 'saveJournal_saveJournalRow', 'saveJournal_saveJournalJob'},
    }
    errors = []
    def walk(nodes):
        for node in nodes if isinstance(nodes, list) else []:
            if not isinstance(node, dict):
                continue
            allowed = required.get(node.get('id'), set()) if node.get('kind') == 'END' else set()
            for item in node.get('result', {}).get('effectDisposition', []) or []:
                effect = item.get('effectRef', {}).get('effectId')
                if effect not in allowed:
                    continue
                if item.get('state') == 'NOT_EXECUTED':
                    errors.append(f"{node.get('id')}: source path reaches {effect}; NOT_EXECUTED is impossible")
                if (node.get('id') == 'createAutomaticNestedcreationInfotrygdRejected'
                        and item.get('state') == 'UNKNOWN'):
                    errors.append('active Infotrygd rejection END requires a normal true query response')
            for key in ('body', 'flow', 'then', 'else'):
                walk(node.get(key))
            for case in node.get('cases', []) or []:
                walk(case.get('flow'))
            walk(node.get('default'))
    walk(document.get('flow', []))
    return errors


def autobrev_eligibility_flow_errors(document):
    """Guard the source-confirmed nested eligibility helper flow and arguments."""
    s1 = module('autobrev_eligibility_s1', 'stage-1-remediation-check.py')
    byid = s1.indexed(document)
    owner = byid.get('createAutomaticNestedregisterregisterEligibility', {})
    errors = []
    expected_owner_inputs = {
        'behandling': '$steps.createAutomaticNestedtreatmentCreated.result.treatment',
        'forrigeBehandlingSomErVedtatt': '$steps.createAutomaticNestedregisterregisterPrevious.result.treatment',
    }
    for name, ref in expected_owner_inputs.items():
        if owner.get('with', {}).get(name, {}).get('ref') != ref:
            errors.append(f'eligibility helper argument {name} must bind its actual caller value')
    flow = owner.get('flow')
    if not isinstance(flow, list) or not flow:
        return errors + ['generic eligibility helper must expose executable ACTION.flow']
    def walk(nodes):
        for node in nodes if isinstance(nodes, list) else []:
            if not isinstance(node, dict):
                continue
            yield node
            for key in ('body', 'flow', 'then', 'else'):
                yield from walk(node.get(key))
    flow_ids = {node.get('id'): node for node in walk(flow) if node.get('id')}
    required = {
        'createAutomaticNestedeligibilityBasis',
        'createAutomaticNestedeligibilityChildGuard',
        'createAutomaticNestedeligibilityNoChildren',
        'createAutomaticNestedeligibilityCurrent',
        'createAutomaticNestedeligibilityInitial',
        'createAutomaticNestedeligibilityMetrics',
        'createAutomaticNestedeligibilityCategory',
        'createAutomaticNestedeligibilitySelectSource',
        'createAutomaticNestedeligibilityPrior',
        'createAutomaticNestedeligibilityPriorCopy',
        'createAutomaticNestedeligibilityPriorChanges',
        'createAutomaticNestedeligibilityPriorSave',
        'createAutomaticNestedeligibilityCurrentBranch',
        'createAutomaticNestedeligibilityCurrentCopy',
        'createAutomaticNestedeligibilityCurrentSave',
        'createAutomaticNestedeligibilityInitialSave',
        'createAutomaticNestedeligibilityPriorPersonLoop',
        'createAutomaticNestedeligibilityPriorConditionLoop',
        'createAutomaticNestedeligibilityPriorEligibleSource',
        'createAutomaticNestedeligibilityPriorDeathCap',
        'createAutomaticNestedeligibilityCurrentPersonLoop',
        'createAutomaticNestedeligibilityCurrentConditionLoop',
        'createAutomaticNestedeligibilityCurrentEligibleSource',
        'createAutomaticNestedeligibilityCurrentPersonCarryover',
        'createAutomaticNestedeligibilityCurrentExtendedCondition',
    }
    missing = required - set(flow_ids)
    if missing:
        errors.append('eligibility ACTION.flow omits required source branches: ' + ', '.join(sorted(missing)))
    guard = flow_ids.get('createAutomaticNestedeligibilityChildGuard', {})
    if 'behandling.skalBehandlesAutomatisk && basis.barna.isEmpty()' not in str(guard.get('condition', {})):
        errors.append('automatic empty-child exception guard differs from source')
    selector = flow_ids.get('createAutomaticNestedeligibilitySelectSource', {})
    if selector.get('then', [{}])[0].get('id') != 'createAutomaticNestedeligibilityPrior':
        errors.append('prior assessment branch must be selected before current/initial fallback')
    current = flow_ids.get('createAutomaticNestedeligibilityCurrentBranch', {})
    if current.get('condition', {}).get('predicate') != 'activeAssessment != null':
        errors.append('active assessment branch must be explicit')
    prior_copy = flow_ids.get('createAutomaticNestedeligibilityPriorCopy', {})
    current_copy = flow_ids.get('createAutomaticNestedeligibilityCurrentCopy', {})
    if prior_copy.get('with', {}).get('previous', {}).get('ref') != '$steps.createAutomaticNestedeligibilityPrior.result.assessment':
        errors.append('prior projection must consume the required prior active assessment')
    prior_deep = flow_ids.get('createAutomaticNestedeligibilityPriorDeepCopies', {})
    prior_loop = flow_ids.get('createAutomaticNestedeligibilityPriorPersonLoop', {})
    if prior_deep.get('with', {}).get('initial', {}).get('ref') != '$steps.createAutomaticNestedeligibilityInitial.result.initialAssessment':
        errors.append('prior projection must deep-copy the newly initialized assessment graph')
    if prior_deep.get('result', {}).get('initialCopy', {}).get('type') != 'Vilkårsvurdering':
        errors.append('prior projection must expose its initial assessment copy')
    if prior_loop.get('over', {}).get('ref') != '$steps.createAutomaticNestedeligibilityPriorDeepCopies.result.initialCopy.personResultater':
        errors.append('prior person projection must iterate the copied initial assessment')
    if prior_copy.get('result', {}).get('assessment', {}).get('normalFrom') != '$steps.createAutomaticNestedeligibilityPriorSetProjectedPeople.result.assessment':
        errors.append('prior helper result must bind to the projected initial assessment copy')
    prior_set = flow_ids.get('createAutomaticNestedeligibilityPriorSetProjectedPeople', {})
    if prior_set.get('with', {}).get('projectedPeople', {}).get('ref') != '$steps.createAutomaticNestedeligibilityPriorPersonLoop.result.projectedPeople':
        errors.append('prior projection must collect and assign each finalized person result before returning')
    prior_death_cap = flow_ids.get('createAutomaticNestedeligibilityPriorCapLatestPerCondition', {})
    if prior_death_cap.get('with', {}).get('assessment', {}).get('ref') != '$steps.createAutomaticNestedeligibilityPriorDeepCopies.result.initialCopy':
        errors.append('REVURDERING death cap must mutate the projected assessment copy')
    if current_copy.get('with', {}).get('forrigeBehandlingSomErVedtatt', {}).get('ref') != '$steps.createAutomaticNestedregisterregisterPrevious.result.treatment':
        errors.append('current projection must receive the nullable previous decided treatment')
    if current_copy.get('with', {}).get('bekreftEndringerViaFrontend', {}).get('literal') is not True:
        errors.append('current projection must preserve the source caller confirmation=true')
    current_deep = flow_ids.get('createAutomaticNestedeligibilityCurrentDeepCopies', {})
    current_loop = flow_ids.get('createAutomaticNestedeligibilityCurrentPersonLoop', {})
    if current_deep.get('with', {}).get('initial', {}).get('ref') != '$steps.createAutomaticNestedeligibilityInitial.result.initialAssessment':
        errors.append('current projection must deep-copy the newly initialized assessment graph')
    if current_deep.get('result', {}).get('initialCopy', {}).get('type') != 'Vilkårsvurdering':
        errors.append('current projection must expose its initial assessment copy')
    if current_loop.get('over', {}).get('ref') != '$steps.createAutomaticNestedeligibilityCurrentDeepCopies.result.initialCopy.personResultater':
        errors.append('current person projection must iterate the copied initial assessment')
    if current_copy.get('result', {}).get('assessment', {}).get('normalFrom') != '$steps.createAutomaticNestedeligibilityCurrentSetProjectedPeople.result.assessment':
        errors.append('current helper result must bind to the projected initial assessment copy')
    current_set = flow_ids.get('createAutomaticNestedeligibilityCurrentSetProjectedPeople', {})
    if current_set.get('with', {}).get('projectedPeople', {}).get('ref') != '$steps.createAutomaticNestedeligibilityCurrentPersonLoop.result.projectedPeople':
        errors.append('current projection must collect and assign each finalized person result before returning')
    for loop_id in ('createAutomaticNestedeligibilityPriorPersonLoop',
                    'createAutomaticNestedeligibilityPriorConditionLoop',
                    'createAutomaticNestedeligibilityCurrentPersonLoop',
                    'createAutomaticNestedeligibilityCurrentConditionLoop'):
        loop = flow_ids.get(loop_id, {})
        if loop.get('mode') != 'SEQUENTIAL' or not loop.get('onEmpty') or not loop.get('onItemFailure'):
            errors.append(f'{loop_id} must retain sequential, zero-item and failure behavior')
        if not isinstance(loop.get('over'), dict) or 'ref' not in loop.get('over', {}):
            errors.append(f'{loop_id} must bind its actual source collection')
    prior_filter = flow_ids.get('createAutomaticNestedeligibilityPriorRemoveIneligible', {})
    prior_source_gate = flow_ids.get('createAutomaticNestedeligibilityPriorEligibleSource', {})
    if ('OPPFYLT' not in str(prior_filter.get('target', '')) or
            prior_filter.get('result', {}).get('eligibleConditions', {}).get('type') != 'List<VilkårResultat>' or
            prior_source_gate.get('condition', {}).get('args') != [
                {'ref': '$steps.createAutomaticNestedeligibilityPriorRemoveIneligible.result.eligibleConditions'}]):
        errors.append('cross-treatment prior-condition filter must produce OPPFYLT rows before its copy decision')
    prior_conditions = flow_ids.get('createAutomaticNestedeligibilityPriorConditionLoop', {}).get('body', [])
    remove_index = next((i for i, node in enumerate(prior_conditions)
                         if node.get('id') == 'createAutomaticNestedeligibilityPriorRemoveIneligible'), -1)
    eligible_index = next((i for i, node in enumerate(prior_conditions)
                           if node.get('id') == 'createAutomaticNestedeligibilityPriorEligibleSource'), -1)
    remove_node = flow_ids.get('createAutomaticNestedeligibilityPriorRemoveIneligible', {})
    remove_target = remove_node.get('target', '')
    if remove_index < 0 or eligible_index < 0 or remove_index >= eligible_index:
        errors.append('prior same-type ineligible rows must be removed before testing whether any OPPFYLT source remains')
    if 'not OPPFYLT' not in remove_target or 'when no eligible source condition remains' not in remove_target:
        errors.append('prior residual removal must cover non-OPPFYLT rows even on the empty-eligible branch')
    if remove_node.get('with', {}).get('previousCopy', {}).get('ref') != '$steps.createAutomaticNestedeligibilityPriorDeepCopies.result.previousCopy':
        errors.append('prior residual removal must consume the same copied prior assessment as the projection')
    if 'OPPFYLT' in str(flow_ids.get('createAutomaticNestedeligibilityCurrentEligibleSource', {}).get('condition', {})):
        errors.append('same-treatment refresh must not apply the cross-treatment OPPFYLT-only filter')
    current_match = flow_ids.get('createAutomaticNestedeligibilityCurrentActorMatch', {})
    if not any(isinstance(n, dict) and n.get('id') == 'createAutomaticNestedeligibilityCurrentPersonCarryover'
               for n in current_match.get('then', [])):
        errors.append('same-actor carryover and extended-condition decision must remain inside the matched-person branch')
    branch_sequences = [
        ['createAutomaticNestedeligibilityInitial', 'createAutomaticNestedeligibilityMetrics',
         'createAutomaticNestedeligibilityCategory', 'createAutomaticNestedeligibilitySelectSource'],
        ['createAutomaticNestedeligibilityPriorCopy', 'createAutomaticNestedeligibilityPriorChanges',
         'createAutomaticNestedeligibilityPriorSave'],
    ]
    for seq in branch_sequences:
        positions = [next((i for i,n in enumerate(flow) if n.get('id') == ident), -1) for ident in seq]
        if seq[0] == 'createAutomaticNestedeligibilityPriorCopy':
            continue  # Prior branch nodes are nested beneath the source decision.
        if any(i < 0 for i in positions) or positions != sorted(positions):
            errors.append('eligibility initial/metrics/category/source-selection call order changed')
    return errors


def autobrev_creation_persist_errors(document):
    """Check create-treatment persistence/output ordering and unit-change paths."""
    s1 = module('autobrev_create_persist_s1', 'stage-1-remediation-check.py')
    byid = s1.indexed(document)
    owner = byid.get('createAutomaticNestedcreationPersist', {})
    errors = []
    if owner.get('with', {}).get('behandling', {}).get('ref') != '$steps.createAutomaticNestedcreationEntity.result.behandling':
        errors.append('persist helper must receive the newly constructed treatment')
    if owner.get('result', {}).get('behandling', {}).get('normalFrom') != '$steps.createAutomaticNestedcreationSaved.result.behandling':
        errors.append('persist helper normal result must be the repository-saved treatment')
    flow = owner.get('flow')
    if not isinstance(flow, list):
        return errors + ['persist/unit helper must expose ordered ACTION.flow']
    expected = [
        'createAutomaticNestedcreationSaved',
        'createAutomaticNestedcreationExistingUnit',
        'createAutomaticNestedcreationResolvedUnit',
        'createAutomaticNestedcreationApplyUnit',
        'createAutomaticNestedcreationUnitChanged',
    ]
    positions = [next((i for i,n in enumerate(flow) if n.get('id') == ident), -1) for ident in expected]
    if any(i < 0 for i in positions) or positions != sorted(positions):
        errors.append('treatment persistence, unit resolution and unit-change call order must remain source ordered')
    needed = {
        'createAutomaticNestedcreationAssignmentRetained',
        'createAutomaticNestedcreationSaveUnit',
        'createAutomaticNestedcreationUpdateUnit',
        'createAutomaticNestedcreationUnitChangeLog',
        'createAutomaticNestedcreationUpdateTasks',
        'createAutomaticNestedcreationTaskList',
        'createAutomaticNestedcreationTaskLoop',
        'createAutomaticNestedcreationRemoteTask',
        'createAutomaticNestedcreationFinishedLifeEvent',
        'createAutomaticNestedcreationSetFinishedFlag',
        'createAutomaticNestedcreationPatchTask',
    }
    missing = needed - set(byid)
    if missing:
        errors.append('persist/unit ACTION.flow omits source branches: ' + ', '.join(sorted(missing)))
    loop = byid.get('createAutomaticNestedcreationTaskLoop', {})
    if loop.get('mode') != 'SEQUENTIAL' or not loop.get('onEmpty') or loop.get('onItemFailure', {}).get('handling') != 'PROPAGATE':
        errors.append('task reassignment must preserve sequential empty and item-failure behavior')
    branch = byid.get('createAutomaticNestedcreationAssignmentRetained', {})
    if 'manueltOverstyrt' not in str(branch.get('condition', {})) or '==' not in str(branch.get('condition', {})):
        errors.append('manual override and same-unit no-refresh branches must remain explicit')
    patch = byid.get('createAutomaticNestedcreationPatchTask', {})
    if 'PATCH' not in str(patch.get('target', '')).upper() or 'new unit' not in str(patch.get('target', '')).lower():
        errors.append('non-finished/non-life-event task branch must retain the remote unit PATCH')
    return errors


def autobrev_pdf_input_errors(document):
    """Check the PDF client consumes the constructed letter value, not a treatment alias."""
    s1 = module('autobrev_pdf_binding_s1', 'stage-1-remediation-check.py')
    byid = s1.indexed(document)
    pdf = byid.get('autoDecisionNestedautoLetterPdf', {})
    expected = '$steps.autoDecisionNestedautoLetterSpecific.result.letter'
    if pdf.get('with', {}).get('brev', {}).get('ref') != expected:
        return ['PDF generation must bind the source letter built by the previous template step']
    if 'behandling' in pdf.get('with', {}):
        return ['PDF generation cannot consume the saved-treatment YAML alias as its letter input']
    return []


def autobrev_no_reason_effect_errors(document):
    # This END is before every external/task/letter producer in the worker flow.
    s1 = module('autobrev_no_reason_s1', 'stage-1-remediation-check.py')
    byid = s1.indexed(document)
    end = byid.get('skipNoReason', {})
    errors = []
    if end.get('kind') != 'END':
        errors.append('no-reason branch must remain an early terminal return')
    dispositions = end.get('result', {}).get('effectDisposition', [])
    if not dispositions:
        errors.append('no-reason END must account for later source effects as not executed')
    if any(item.get('state') != 'NOT_EXECUTED' for item in dispositions):
        errors.append('no-reason END precedes all producers; future effects cannot be RETAINED or UNKNOWN')
    if any(item.get('sourceStep') in ('smallGatePriorLetters', 'ratePreludeNestedSchedule', 'saveJournal')
           and item.get('state') != 'NOT_EXECUTED' for item in dispositions):
        errors.append('downstream remote/task/journal effects must be NOT_EXECUTED on no-reason return')
    project = GT.parents[2]
    source = (project / 'src/main/kotlin/no/nav/familie/ba/sak/kjerne/autovedtak/omregning/AutobrevOpphørSmåbarnstilleggService.kt').read_text()
    if '                return\n            }' not in source:
        errors.append('source no-reason branch must return before subsequent gate and scheduling calls')
    return errors


def transition_personident_binding_errors(document):
    # Source-specific check: the Task payload is already the raw identity String.
    s1 = module('transition_identity_s1', 'stage-1-remediation-check.py')
    byid = s1.indexed(document)
    lookup = byid.get('smallIdentityLookupPersonident', {})
    expected = {'ref': '$steps.rawPerson.result.personIdent'}
    errors = []
    if lookup.get('with', {}).get('ident') != expected:
        errors.append('worker identity lookup must receive raw task.payload personIdent unchanged')
    evidence = lookup.get('evidence', [])
    if not any(e.get('path', '').endswith('/VedtakOmOvergangsstønadTask.kt') and
               e.get('lines') == {'start': 25, 'end': 27} for e in evidence):
        errors.append('identity binding must cite the worker payload and hentAktør call')
    if not any(e.get('path', '').endswith('/PersonidentService.kt') and
               e.get('lines') == {'start': 76, 'end': 104} for e in evidence):
        errors.append('identity binding must cite the raw-string service resolution chain')
    project = GT.parents[2]
    source = (project / 'src/main/kotlin/no/nav/familie/ba/sak/task/VedtakOmOvergangsstønadTask.kt').read_text()
    if 'val personIdent = task.payload' not in source or 'personidentService.hentAktør(personIdent)' not in source:
        errors.append('source no longer confirms direct raw task payload binding')
    return errors


def main():
    s1 = module('s1', 'stage-1-remediation-check.py')
    s2 = module('s2', 'stage-2-check.py')
    order = module('order', 'stage-2-order-check.py')
    currency = load('op.http.feilutbetalt-valuta-controller.legg-til-feilutbetalt-valuta-periode')
    currency_update = load('op.http.feilutbetalt-valuta-controller.oppdater-feilutbetalt-valuta-periode')
    resume = load('op.http.sett-pa-vent-controller.gjenoppta-behandling')
    task = load('task.henlegg-behandling', True)
    cases = []

    def record(name, rejected, rule, definition):
        cases.append({'id': name, 'rejected': bool(rejected), 'method': 'IN_MEMORY_MUTANT',
                      'checkerRule': rule, 'definition': definition})

    mutant = copy.deepcopy(currency)
    s1.indexed(mutant)['personAccess'].pop('flow')
    record('opaque_permission', s1.guards(mutant)[0], 'Source-specific permission branches must be executable', currency['id'])
    mutant = copy.deepcopy(currency)
    s1.indexed(mutant)['role_highestUserRole']['cases'].reverse()
    record('role_priority_reversed', s1.guards(mutant)[0], 'BESLUTTER then SAKSBEHANDLER then VEILEDER', currency['id'])
    mutant = copy.deepcopy(currency)
    s1.indexed(mutant)['savePeriod']['with'] = {'values': {'ref': '$endpoint.inputs.body'}}
    record('calculated_default_bypassed', s1.defaults(mutant), 'Resolved erPerMåned must be passed into the write', currency['id'])
    mutant = copy.deepcopy(currency)
    s1.indexed(mutant)['perMonthDefault']['condition']['predicate'] = 'body.erPerMåned is true'
    record('false_treated_as_absent', s1.defaults(mutant), 'Only null selects toggle default; explicit false is retained', currency['id'])
    mutant = copy.deepcopy(resume)
    byid = s1.indexed(mutant)
    clock = byid['newDeadline']
    byid['mutate']['body'].remove(clock)
    byid['tasks']['body'].insert(0, clock)
    record('deadline_computed_per_item', s1.deadline(mutant), 'Clock evaluated once before query and loop', resume['id'])
    mutant = copy.deepcopy(task)
    s1.indexed(mutant)['cardinalityFailure']['result']['business']['status'] = 'NO_OP'
    record('throw_as_normal_noop', s1.worker(mutant), 'Explicit throw must retain invocation failure', task['id'])
    mutant = copy.deepcopy(task)
    s1.indexed(mutant)['deadlineMissingFailure']['result']['failures'] = []
    record('current_failure_erased', s2.throw_errors(mutant), 'An explicit throw END cannot have an empty failure list', task['id'])
    mutant = copy.deepcopy(resume)
    byid = s1.indexed(mutant)
    sequence = byid['mutate']['body']
    clock = byid['newDeadline']
    sequence.remove(clock)
    sequence.append(clock)
    record('existing_ref_to_future_producer', order.order_errors(mutant), 'Loop consumer cannot read deadline calculated after the loop', resume['id'])

    # A completed label cannot substitute for the individual source-review
    # fields. Mutate one actual completed record without saving the variants.
    batch = yaml.load((GT / 'reviews/stage-2-batch-2.yaml').read_text(), Loader=yaml.CSafeLoader)
    reviewed = next(r for r in batch['records'] if r['reviewStatus'] in s2.REVIEWED)
    reviewed_doc = load(reviewed['id'], reviewed['id'].startswith(('task.', 'continuation.')))
    mutant = copy.deepcopy(reviewed)
    mutant['checks'].pop('transactionsAndEffects')
    record('completed_label_without_transaction_review', s2.review_scope_errors(mutant, reviewed_doc),
           'All nine individual review scopes require evidence despite completed label', reviewed['id'])
    mutant = copy.deepcopy(reviewed)
    mutant['checks']['loopsAndConcurrency']['result'] = 'NOT_APPLICABLE'
    mutant['checks']['loopsAndConcurrency'].pop('inapplicability', None)
    record('unsupported_not_applicable_review', s2.review_scope_errors(mutant, reviewed_doc),
           'Not-applicable scope requires a stated source basis', reviewed['id'])
    mutant = copy.deepcopy(reviewed)
    mutant['definitions']['existingUnresolvedIds'] = []
    record('review_drops_authoritative_unknowns', s2.review_scope_errors(mutant, reviewed_doc),
           'Reviewed unknown IDs must match current authority definition', reviewed['id'])
    mutant = copy.deepcopy(reviewed)
    for key in ('forbiddenDependencies', 'prohibitedDependencies'):
        mutant['definitions'].pop(key, None)
    record('unknowns_without_prohibited_uses', s2.review_scope_errors(mutant, reviewed_doc),
           'Unresolved review cannot omit prohibited downstream dependencies', reviewed['id'])

    # Check the source terminal branch and reject an in-memory inverted guard.
    kompetanse = load('op.http.kompetanse-controller.oppdater-kompetanse')
    baseline_fixpoint_errors = fixpoint_source_errors(kompetanse)
    mutant = copy.deepcopy(kompetanse)
    fixpoint = s1.indexed(mutant)['recursiveUpdate']
    fixpoint['condition'] = {'not': {'exists': {'ref': '$fixpoint.recursiveUpdate.test.result.candidate'}}}
    record('fixpoint_guard_inverted', bool(fixpoint_source_errors(mutant)),
           'Repeat while the first changed overlap exists; null candidate is the terminal path', kompetanse['id'])
    mutant = copy.deepcopy(kompetanse)
    s1.indexed(mutant)['chooseCombined']['condition']['ne'][0]['ref'] = '$steps.removedChildrenCandidate.result.candidate'
    record('inverse_candidate_priority_changed', bool(fixpoint_source_errors(mutant)),
           'Combined shortening and child removal precedes child-only and period-only candidates', kompetanse['id'])

    manual_task = load('task.opprett-vurder-fodselshendelse', True)
    mutant = copy.deepcopy(manual_task)
    for handler in s1.indexed(mutant)['createRemote']['onFailure']:
        handler['result']['effectDisposition'] = [
            d for d in handler['result']['effectDisposition']
            if not (d.get('effectRef', {}).get('effectId') == 'manualTaskCreated'
                    and d.get('state') == 'RETAINED')]
    record('confirmed_remote_task_erased_after_metric_failure',
           s2.manual_task_boundary_errors(mutant),
           'Remote creation acknowledged before metric failure remains retained', manual_task['id'])
    mutant = copy.deepcopy(manual_task)
    sequence = mutant['flow']
    metadata = s1.indexed(mutant)['metadata']
    sequence.remove(metadata)
    sequence.insert(0, metadata)
    record('metadata_consumes_remote_id_before_service_returns', order.order_errors(mutant),
           'Worker metadata assignment follows returned service ID after metrics', manual_task['id'])
    no_reason_task = load('task.send-autobrev-opphor-smabarn', True)
    no_reason_errors = autobrev_no_reason_effect_errors(no_reason_task)
    prior_letter_errors = autobrev_prior_letter_effect_errors(no_reason_task)
    reached_effect_errors = autobrev_reached_effect_errors(no_reason_task)
    unreachable_effect_errors = autobrev_unreachable_effect_errors(no_reason_task)
    mutant = copy.deepcopy(no_reason_task)
    skip_sent_dispositions = s1.indexed(mutant)['smallGateSkipSent']['result']['effectDisposition']
    future_schedule = next(item for item in skip_sent_dispositions
                           if item.get('effectRef', {}).get('effectId') == 'ratePreludeNestedSchedule_ratePreludeNestedScheduleRow')
    future_schedule['state'] = 'UNKNOWN'
    record('future_effect_claimed_after_prior_letter_skip', bool(autobrev_unreachable_effect_errors(mutant)),
           'A normal END before later producers cannot retain their effects', no_reason_task['id'])
    mutant = copy.deepcopy(no_reason_task)
    no_reason_dispositions = s1.indexed(mutant)['skipNoReason']['result']['effectDisposition']
    no_reason_dispositions[0]['state'] = 'RETAINED'
    record('future_effect_claimed_after_no_reason_return', bool(autobrev_no_reason_effect_errors(mutant)),
           'No-reason return precedes every effect producer; all later effect instances are NOT_EXECUTED', no_reason_task['id'])
    mutant = copy.deepcopy(no_reason_task)
    impossible = copy.deepcopy(next(item for item in s1.indexed(mutant)['skipNoReason']['result']['effectDisposition']
                                    if item.get('effectRef', {}).get('effectId') == 'smallGatePriorLetters_smallGateLetterQuery'))
    impossible['state'] = 'UNKNOWN'
    impossible['when']['predicate'] = 'A remote request may have been issued but its result is unconfirmed.'
    s1.indexed(mutant)['smallGateSkipSent']['result']['effectDisposition'].append(impossible)
    record('prior_letter_query_unknown_after_later_end', bool(autobrev_prior_letter_effect_errors(mutant)),
           'The normal prior-letter query precedes every later terminal; later terminals require RETAINED and the earlier no-reason return is inapplicable', no_reason_task['id'])
    mutant = copy.deepcopy(no_reason_task)
    manual_success = s1.indexed(mutant)['manualSuccess']['result']['effectDisposition']
    manual_row = next(item for item in manual_success if item.get('effectRef', {}).get('effectId') == 'saveManual_saveManualRow')
    manual_row['state'] = 'NOT_EXECUTED'
    record('reached_manual_task_marked_not_executed', bool(autobrev_reached_effect_errors(mutant)),
           'manualSuccess occurs only after the manual Task save call returns; commit and dispatch remain separate', no_reason_task['id'])
    mutant = copy.deepcopy(no_reason_task)
    result_failure = s1.indexed(mutant)['createAutomaticNestedresOmregningFailure']['result']['effectDisposition']
    result_write = next(item for item in result_failure if item.get('effectRef', {}).get('effectId') == 'createAutomaticNestedresSave_resTreatment')
    result_write['state'] = 'NOT_EXECUTED'
    record('result_write_marked_not_executed_after_postvalidation_failure', bool(autobrev_reached_effect_errors(mutant)),
           'The treatment result write precedes the explicit omregning post-validation throw; commit remains separate', no_reason_task['id'])
    mutant = copy.deepcopy(no_reason_task)
    result_failure = s1.indexed(mutant)['createAutomaticNestedresOmregningFailure']['result']['effectDisposition']
    periods_write = next(item for item in result_failure if item.get('effectRef', {}).get('effectId') == 'createAutomaticNestedresPeriods_resPeriodsWrite')
    periods_write['state'] = 'NOT_EXECUTED'
    record('letter_period_write_marked_not_executed_before_postvalidation_failure', bool(autobrev_reached_effect_errors(mutant)),
           'The fixed small-child REVURDERING is letter-enabled; period replacement precedes the post-validation throw', no_reason_task['id'])
    mutant = copy.deepcopy(no_reason_task)
    status_local = s1.indexed(mutant)['createAutomaticNestedresStatus']['localEffects']
    stats_stage = next(item for item in status_local if item.get('id') == 'createAutomaticNestedresStatus_resStatusStageWrite')
    stats_stage['target'] = 'PDL remote integration'
    record('statistics_event_misclassified_as_remote', bool(autobrev_status_simulation_errors(mutant)),
           'The treatmentId listener writes local staging storage and makes no PDL request', no_reason_task['id'])
    mutant = copy.deepcopy(no_reason_task)
    direct_failure = s1.indexed(mutant)['createAutomaticNestedresOmregningFailure']['result']['effectDisposition']
    sim_write = next(item for item in direct_failure if item.get('effectRef', {}).get('effectId') == 'createAutomaticNestedresSimulate_resSimWrite')
    sim_write['state'] = 'UNKNOWN'
    sim_write['when']['predicate'] = 'The direct predicate is true; simulation is reached.'
    record('simulation_write_claimed_on_direct_status_branch', bool(autobrev_status_simulation_errors(mutant)),
           'Status and simulation are mutually exclusive branches', no_reason_task['id'])
    mutant = copy.deepcopy(no_reason_task)
    direct_failure = s1.indexed(mutant)['createAutomaticNestedresOmregningFailure']['result']['effectDisposition']
    sim_remote = [item for item in direct_failure if item.get('effectRef', {}).get('effectId') == 'createAutomaticNestedresSimulate_resSimRemote']
    for item in sim_remote:
        if item['state'] == 'RETAINED':
            item['state'] = 'UNKNOWN'
            item['when']['predicate'] = 'The request failed or timed out but this later terminal is still reached.'
    record('simulation_remote_unknown_after_normal_terminal', bool(autobrev_status_simulation_errors(mutant)),
           'A terminal after the synchronous simulation helper requires normal return; failed requests propagate earlier', no_reason_task['id'])
    transition_task = load('task.vedtak-om-overgangsstonad', True)
    transition_errors = transition_personident_binding_errors(transition_task)
    mutant = copy.deepcopy(transition_task)
    s1.indexed(mutant)['smallIdentityLookupPersonident']['with']['ident'] = {
        'transform': 'PersonIdentBodyField',
        'args': [{'ref': '$steps.rawPerson.result.personIdent'}]}
    record('raw_personident_wrapped_as_json_field', bool(transition_personident_binding_errors(mutant)),
           'Worker Task.payload is already raw String and passes directly to hentAktør', transition_task['id'])
    autobrev_rate_task = load('task.send-autobrev-opphor-smabarn', True)
    baseline_rate_errors = autobrev_rate_requeue_errors(autobrev_rate_task)
    baseline_eligibility_errors = autobrev_eligibility_flow_errors(autobrev_rate_task)
    baseline_creation_errors = autobrev_creation_persist_errors(autobrev_rate_task)
    baseline_pdf_errors = autobrev_pdf_input_errors(autobrev_rate_task)
    mutant = copy.deepcopy(autobrev_rate_task)
    eligibility_owner = s1.indexed(mutant)['createAutomaticNestedregisterregisterEligibility']
    eligibility_owner.pop('flow', None)
    record('eligibility_helper_hidden_in_narrative', bool(autobrev_eligibility_flow_errors(mutant)),
           'Automatic guard and prior/current/initial assessment paths must be executable, not prose-only', autobrev_rate_task['id'])
    mutant = copy.deepcopy(autobrev_rate_task)
    eligibility_owner = s1.indexed(mutant)['createAutomaticNestedregisterregisterEligibility']
    eligibility_owner['with'].pop('behandling', None)
    record('eligibility_helper_argument_unbound', bool(autobrev_eligibility_flow_errors(mutant)),
           'The helper treatment parameter must bind to the newly created treatment', autobrev_rate_task['id'])
    mutant = copy.deepcopy(autobrev_rate_task)
    eligibility_flow = s1.indexed(mutant)['createAutomaticNestedregisterregisterEligibility']['flow']
    def walk_nodes(nodes):
        for node in nodes if isinstance(nodes, list) else []:
            if not isinstance(node, dict):
                continue
            yield node
            for key in ('body', 'flow', 'then', 'else'):
                yield from walk_nodes(node.get(key))
    selector = next(x for x in walk_nodes(eligibility_flow)
                    if x.get('id') == 'createAutomaticNestedeligibilitySelectSource')
    selector['then'], selector['else'] = selector.get('else', []), selector.get('then', [])
    record('eligibility_prior_current_branch_swapped', bool(autobrev_eligibility_flow_errors(mutant)),
           'Prior-treatment copy selection must preserve the source prior-present/current-absent predicate', autobrev_rate_task['id'])
    mutant = copy.deepcopy(autobrev_rate_task)
    projection = s1.indexed(mutant)['createAutomaticNestedregisterregisterEligibility']['flow']
    current_match = next(x for x in walk_nodes(projection)
                         if x.get('id') == 'createAutomaticNestedeligibilityCurrentActorMatch')
    current_match['then'] = [x for x in current_match.get('then', [])
                             if x.get('id') != 'createAutomaticNestedeligibilityCurrentPersonCarryover']
    record('eligibility_current_person_carryover_moved_outside_loop',
           bool(autobrev_eligibility_flow_errors(mutant)),
           'Per-person other-assessment and extended-condition handling must remain in the matching actor branch',
           autobrev_rate_task['id'])
    mutant = copy.deepcopy(autobrev_rate_task)
    projection = s1.indexed(mutant)['createAutomaticNestedregisterregisterEligibility']['flow']
    prior_filter = next(x for x in walk_nodes(projection)
                        if x.get('id') == 'createAutomaticNestedeligibilityPriorEligibleSource')
    prior_filter = next(x for x in walk_nodes(projection)
                        if x.get('id') == 'createAutomaticNestedeligibilityPriorRemoveIneligible')
    prior_filter['target'] = 'Remove matching prior actor/type conditions without checking condition status'
    record('eligibility_prior_copy_includes_unfulfilled_conditions',
           bool(autobrev_eligibility_flow_errors(mutant)),
           'Cross-treatment projection copies only prior OPPFYLT conditions', autobrev_rate_task['id'])
    mutant = copy.deepcopy(autobrev_rate_task)
    projection = s1.indexed(mutant)['createAutomaticNestedregisterregisterEligibility']['flow']
    prior_loop = next(x for x in walk_nodes(projection)
                      if x.get('id') == 'createAutomaticNestedeligibilityPriorConditionLoop')
    prior_loop['body'] = [x for x in prior_loop.get('body', [])
                          if x.get('id') != 'createAutomaticNestedeligibilityPriorRemoveIneligible']
    record('eligibility_empty_prior_copy_leaves_ineligible_rows_in_residual',
           bool(autobrev_eligibility_flow_errors(mutant)),
           'Same-type non-OPPFYLT prior rows are removed before the no-eligible fallback to the newly initialized condition',
           autobrev_rate_task['id'])
    mutant = copy.deepcopy(autobrev_rate_task)
    projection = s1.indexed(mutant)['createAutomaticNestedregisterregisterEligibility']['flow']
    prior_loop = next(x for x in walk_nodes(projection)
                      if x.get('id') == 'createAutomaticNestedeligibilityPriorPersonLoop')
    prior_loop['over'] = {'ref': '$steps.createAutomaticNestedeligibilityInitial.result.initialAssessment.personResultater'}
    record('eligibility_prior_projection_iterates_uncopied_initial_graph',
           bool(autobrev_eligibility_flow_errors(mutant)),
           'The prior projection mutates and returns the custom deep copy of the initial graph',
           autobrev_rate_task['id'])
    mutant = copy.deepcopy(autobrev_rate_task)
    prior_copy = s1.indexed(mutant)['createAutomaticNestedeligibilityPriorCopy']
    prior_copy['result']['assessment'].pop('normalFrom', None)
    record('eligibility_prior_result_not_bound_to_projected_copy',
           bool(autobrev_eligibility_flow_errors(mutant)),
           'The prior helper returns the projected initial assessment copy on normal completion',
           autobrev_rate_task['id'])
    mutant = copy.deepcopy(autobrev_rate_task)
    current_loop = next(x for x in walk_nodes(s1.indexed(mutant)['createAutomaticNestedregisterregisterEligibility']['flow'])
                        if x.get('id') == 'createAutomaticNestedeligibilityCurrentPersonLoop')
    current_loop['over'] = {'ref': '$steps.createAutomaticNestedeligibilityInitial.result.initialAssessment.personResultater'}
    record('eligibility_current_projection_iterates_uncopied_initial_graph',
           bool(autobrev_eligibility_flow_errors(mutant)),
           'The current projection mutates and returns the custom deep copy of the initial graph',
           autobrev_rate_task['id'])
    mutant = copy.deepcopy(autobrev_rate_task)
    creation_owner = s1.indexed(mutant)['createAutomaticNestedcreationPersist']
    creation_owner.pop('flow', None)
    record('creation_unit_helpers_hidden_in_narrative', bool(autobrev_creation_persist_errors(mutant)),
           'New treatment persistence, unit selection and task reassignment branches must be traversable', autobrev_rate_task['id'])
    mutant = copy.deepcopy(autobrev_rate_task)
    task_flow = s1.indexed(mutant)['createAutomaticNestedcreationUpdateTasks']['flow']
    task_loop = next(x for x in walk_nodes(task_flow) if x.get('id') == 'createAutomaticNestedcreationTaskLoop')
    task_loop['mode'] = 'PARALLEL'
    record('creation_task_reassignment_order_erased', bool(autobrev_creation_persist_errors(mutant)),
           'Source uses sequential forEach and aborts the remainder after an item failure', autobrev_rate_task['id'])
    mutant = copy.deepcopy(autobrev_rate_task)
    s1.indexed(mutant)['createAutomaticNestedcreationPatchTask']['target'] = 'No remote PATCH on other task items'
    record('creation_task_patch_branch_removed', bool(autobrev_creation_persist_errors(mutant)),
           'Non-finished/non-life-event tasks take the source remote reassignment branch', autobrev_rate_task['id'])
    mutant = copy.deepcopy(autobrev_rate_task)
    s1.indexed(mutant)['autoDecisionNestedautoLetterPdf']['with'] = {
        'behandling': {'ref': '$steps.createAutomaticNestedcreationPersist.result.behandling'}}
    record('letter_pdf_reads_saved_treatment_instead_of_constructed_letter',
           bool(autobrev_pdf_input_errors(mutant)),
           'BrevKlient.genererBrev receives the constructed Vedtaksbrev value from the prior template step',
           autobrev_rate_task['id'])
    mutant = copy.deepcopy(autobrev_rate_task)
    rate_byid = s1.indexed(mutant)
    rate_byid['smallRequeue']['result']['background'] = {'status': 'NOT_APPLICABLE', 'continuationRefs': []}
    record('independent_rate_task_erased_after_outer_requeue', bool(autobrev_rate_requeue_errors(mutant)),
           'A normal REQUIRES_NEW task save remains scheduled when the outer service throws', autobrev_rate_task['id'])
    mutant = copy.deepcopy(autobrev_rate_task)
    rate_byid = s1.indexed(mutant)
    rate_disp = rate_byid['smallRequeue']['result']['effectDisposition']
    next(e for e in rate_disp if e.get('effectRef', {}).get('effectId') == 'ratePreludeNestedSchedule_ratePreludeNestedScheduleRow')['state'] = 'UNKNOWN'
    record('requires_new_task_commit_downgraded_to_unknown', bool(autobrev_rate_requeue_errors(mutant)),
           'The requeue branch follows normal return from the independent transaction', autobrev_rate_task['id'])
    mutant = copy.deepcopy(autobrev_rate_task)
    rate_byid = s1.indexed(mutant)
    rate_disp = rate_byid['smallRequeue']['result']['effectDisposition']
    rate_disp.append(copy.deepcopy(next(e for e in rate_disp if e.get('effectRef', {}).get('effectId') == 'ratePreludeNestedSaveRecord_ratePreludeNestedRateRecord')))
    rate_disp[-1]['state'] = 'NOT_EXECUTED'
    record('impossible_not_executed_rate_row_on_requeue', bool(autobrev_rate_requeue_errors(mutant)),
           'The true requeue branch cannot include an unreachable NOT_EXECUTED alternative', autobrev_rate_task['id'])

    mutant = copy.deepcopy(autobrev_rate_task)
    mutant['continuations'].append(copy.deepcopy(mutant['continuations'][0]))
    record('duplicate_satsendring_target_in_registry', bool(autobrev_rate_requeue_errors(mutant)),
           'Duplicate declarations do not represent additional ASYNC_SCHEDULE instances', autobrev_rate_task['id'])

    scheduled = load('op.http.konsistensavstemming-controller.kjor-konsistensavstemming')
    mutant = copy.deepcopy(scheduled)
    s1.indexed(mutant)['success']['result']['background']['status'] = 'COMPLETED'
    record('http_scheduling_claims_worker_completion', s2.reconciliation_schedule_errors(mutant),
           'Controller normal return follows Task save, not reconciliation execution', scheduled['id'])
    autobrev = load('task.autobrev', True)
    mutant = copy.deepcopy(autobrev)
    nested_effect = next(v['effectRef'] for v in s2.walk(mutant['flow'])
                         if isinstance(v, dict) and
                         v.get('effectRef', {}).get('effectId') == 'saveAgeRow')
    nested_effect['iterations'] = nested_effect['iterations'][1:]
    record('nested_age_task_effect_loses_outer_iteration', s2.autobrev_nested_errors(mutant),
           'Task save is nested under ages[6,18] and each selected Fagsak, requiring both selectors', autobrev['id'])
    mutant = copy.deepcopy(reviewed_doc)
    envelope = next(v for v in s2.walk(mutant['flow']) if isinstance(v, dict)
                    and {'http', 'business', 'failures'}.issubset(v) and v['failures'])
    envelope['failures'][0]['kind'] = 'TECHNICAL_OR_BUSINESS'
    record('failure_kind_replaced_by_union_label', s2.result_schema_errors(mutant),
           'Failure kind must be a declared BUSINESS or TECHNICAL category, not an unclassified union', reviewed['id'])

    # The task owner field uses nullableFlag == true; false and null both
    # select the source else-null branch. Reject a false-only merge mutant.
    oppgave_task = load('task.opprett-oppgave', True)
    mutant = copy.deepcopy(oppgave_task)
    owner = s1.indexed(mutant)['manualApplicationOwner']
    owner['result']['application']['bindings'][1]['when'] = {
        'eq': [{'ref': '$steps.manualApplicationFlag.result.flag'}, {'literal': False}]}
    record('manual_owner_null_binding_omitted', manual_owner_errors(mutant),
           'Nullable manual flag false and null both bind the source else-null value', oppgave_task['id'])

    # Existing batch records use two source-recheck result labels. Verify both
    # are accepted as evidence-bearing review scope outcomes, rather than having
    # the derived materializer silently downgrade those records.
    label_compatibility = []
    batch0 = yaml.load((GT / 'reviews/stage-2-batch-0.yaml').read_text(), Loader=yaml.CSafeLoader)
    for ident in (
        'op.http.forvalter-controller.finn-apne-fagsaker-med-flere-migreringsbehandlinger',
        'op.http.forvalter-controller.send-korrigert-utbetalingsoppdrag-for-behandling',
        'op.http.forvalter-controller.send-korrigert-utbetalingsoppdrag-for-behandlinger',
    ):
        current_record = next(r for r in batch0['records'] if r['id'] == ident)
        current_doc = load(ident)
        for scope_status in ('SOURCE_RECHECKED_WITH_LIMITS', 'SOURCE_RECHECKED_WITH_BOUNDED_DEPENDENCIES'):
            variant = copy.deepcopy(current_record)
            for check in variant['checks'].values():
                check['result'] = scope_status
            errors_for_status = s2.review_scope_errors(variant, current_doc)
            label_compatibility.append({'definition': ident, 'status': scope_status,
                                        'accepted': not errors_for_status, 'errors': errors_for_status})

    # Exercise the already source-reviewed Boolean selector against its actual
    # declared binding structure, separately from the negative mutations.
    boolean_errors = s1.defaults(currency) + s1.defaults(currency_update)
    baseline_errors = (s1.guards(currency)[0] + boolean_errors + s1.deadline(resume)
                       + s1.worker(task) + s2.review_scope_errors(reviewed, reviewed_doc)
                       + s2.manual_task_boundary_errors(manual_task)
                       + s2.reconciliation_schedule_errors(scheduled)
                       + s2.autobrev_nested_errors(autobrev)
                       + s2.result_schema_errors(reviewed_doc)
                       + manual_owner_errors(oppgave_task)
                       + baseline_fixpoint_errors
                       + baseline_rate_errors + baseline_eligibility_errors + baseline_creation_errors + baseline_pdf_errors + no_reason_errors + prior_letter_errors + reached_effect_errors + unreachable_effect_errors + transition_errors
                       + [item['definition'] + ': ' + item['status'] for item in label_compatibility if not item['accepted']])
    errors = baseline_errors + [c['id'] for c in cases if not c['rejected']]
    print(json.dumps({'status': 'PASS' if not errors else 'FAIL',
        'scope': 'Negative GT mutations include post-ack metric failure, premature metadata binding, HTTP/worker separation, nested selectors, independent REQUIRES_NEW task commit, eligibility and treatment-creation ACTION.flow/argument/branch checks, ordered unit/task reassignment, constructed-letter PDF input binding, all-terminal unreachable-effect reachability, raw worker identity binding, continuation registry census, failure classification and nullable manual-owner merge; four individual-review evidence mutations. Fifteen Boolean boundary cases include 6 inputs for each currency create/update and true/false/null owner selection. EØS source-helper checks include the FIXPOINT terminal guard and inverse candidate priority/cardinality. Bounded source/record rules, not runtime/interleaving or complete semantic proof. Error mutants remain in memory.',
        'mutations': cases, 'rejectedCount': sum(c['rejected'] for c in cases),
        'reviewStatusCompatibility': label_compatibility,
        'booleanSelectorCases': 15, 'errors': errors}, ensure_ascii=False, indent=2))
    return bool(errors)


if __name__ == '__main__':
    sys.exit(main())
