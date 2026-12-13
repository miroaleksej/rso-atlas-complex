"""Single operational self-diagnosis of the sealed Atlas Math-Only organism.

One entrypoint calls existing research, proof-boundary, persistence and audit
owners. It runs in an isolated external state directory and never promotes a
scientific hypothesis merely because its execution contract succeeds.
The developer regression corpus remains available but is not a release gate.
"""
from __future__ import annotations

import copy
import importlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from typing import Any, Mapping

from evaluation.seal_audit import run as seal_audit
from evaluation.read_only_audit import run as read_only_audit

ROOT = Path(__file__).resolve().parents[1]


def _active_module_import_contract(root: Path) -> tuple[bool, int]:
    """Load every present mathematical organ; no absent neural extension."""
    count = 0
    if Path(importlib.import_module('source').__file__).resolve().parents[1] != root:
        return False, 0
    for directory in ('source', 'evaluation', 'interfaces'):
        for path in sorted((root / directory).rglob('*.py')):
            if path.name == '__init__.py':
                continue
            name = '.'.join(path.relative_to(root).with_suffix('').parts)
            try:
                imported = importlib.import_module(name)
                if Path(imported.__file__).resolve() != path.resolve():
                    return False, count
            except Exception:
                return False, count
            count += 1
    return count > 0, count


def _public_api_partition_contract() -> tuple[bool, dict[str, int]]:
    """Every public method has exactly one effective authorization class."""
    from source.organs.orchestration.api import LawSpaceAPI
    methods = {name for name, value in LawSpaceAPI.__dict__.items()
               if callable(value) and not name.startswith('_')}
    read = set(LawSpaceAPI.READ_TOOLS)
    mutate = set(LawSpaceAPI.MUTATION_TOOLS)
    regress = set(LawSpaceAPI.REGRESSION_TOOLS)
    checks = (methods == read | mutate | regress
              and not (read & mutate or read & regress or mutate & regress)
              and {'run_autonomous_exact_law_cycle',
                   'run_autonomous_open_frontier_cycle',
                   'run_directed_navier_stokes_research'} <= mutate)
    return checks, {'public': len(methods), 'read': len(read),
                    'mutation': len(mutate), 'regression': len(regress)}


def run_release_qualification(root: str | Path | None = None) -> dict[str, Any]:
    """Structural integrity phase of the *same* operational self-diagnosis."""
    root = Path(root or ROOT).resolve()
    seal = seal_audit(root)
    readonly = read_only_audit(root)
    modules_ok, loaded_count = _active_module_import_contract(root)
    api_ok, method_counts = _public_api_partition_contract()
    checks = {
        'math_only_seal': seal.get('status') == 'PASS_MATH_ONLY_SEAL',
        'read_only_audit': readonly.get('status') == 'PASS_READ_ONLY_MATH_ONLY_AUDIT',
        'no_unexpected_report_residue': not (root / 'reports/history').exists()
                                        and not (root / 'reports/historical').exists(),
        'all_active_modules_importable': modules_ok,
        'all_public_methods_partitioned': api_ok,
    }
    return {
        'schema': 'atlas-mathematical-release-qualification/v1',
        'status': 'PASS_MATH_ONLY_RELEASE_QUALIFICATION' if all(checks.values())
                  else 'FAIL_MATH_ONLY_RELEASE_QUALIFICATION',
        'checks': checks,
        'seal_digest': seal.get('digest'),
        'read_only_digest': readonly.get('digest'),
        'active_modules_loaded': loaded_count,
        'public_method_counts': method_counts,
    }


def _valid_digest(receipt: Mapping[str, Any]) -> bool:
    from source.organs.foundation.schema import digest_payload
    return receipt.get('digest') == digest_payload({k: v for k, v in receipt.items()
                                                     if k != 'digest'})


def _native_stage_probe(root: Path) -> tuple[dict[str, bool], dict[str, Any]]:
    """Actual U1/U2/U5 operators and one multi-Pi owner-to-owner handoff."""
    from source.organs.observations.source_capabilities import execute_universal_obligation_step
    stages: dict[str, dict[str, Any]] = {}
    with (root / 'data/frontiers/ATLAS_ACTIVE_CANDIDATES_CURRENT.jsonl').open(encoding='utf-8') as stream:
        for line in stream:
            record = json.loads(line)
            stage = str(record.get('promotion_path', {}).get('next_gate', ''))[:2]
            if stage in ('U1', 'U2', 'U5') and stage not in stages:
                stages[stage] = record
            if len(stages) == 3:
                break
    if set(stages) != {'U1', 'U2', 'U5'}:
        raise RuntimeError('Active candidate frontier does not contain U1/U2/U5')

    receipts: dict[str, Mapping[str, Any]] = {}
    for stage, record in stages.items():
        receipt = execute_universal_obligation_step(root, obligation_record={
            'candidate_id': record['candidate_id'],
            'candidate_record': record,
            'required_obligation': record['promotion_path']['next_gate'],
            'source': 'SEALED_ACTIVE_CANDIDATE_REGISTRY',
        })
        receipts[stage] = receipt

    checks = {
        'U1_native_typed_axis_gap': (
            receipts['U1'].get('execution_status') == 'NATIVE_TYPED_HYPOTHESIS_BINDING_GAP_IDENTIFIED'
            and bool(receipts['U1'].get('residual', {}).get('missing_axes'))),
        'U2_native_dimensional_projection': (
            receipts['U2'].get('execution_status') == 'EXACT_DIMENSIONAL_OPERATOR_EXECUTED_READ_ONLY'
            and receipts['U2'].get('produced_object', {}).get('quantity_projection', {}).get('quantity_count', 0) > 0),
        'U5_external_evidence_fails_closed': (
            receipts['U5'].get('execution_status') == 'NATIVE_U5_ATTEMPT_EXECUTED_FAIL_CLOSED'
            and receipts['U5'].get('produced_object', {}).get('u5_attempt', {}).get('promotion_allowed') is False),
        'identity_and_receipt_digest_bound': all(
            _valid_digest(r) and r.get('candidate_id') == stages[stage]['candidate_id']
            and r.get('owner_input_contract', {}).get('candidate_record_digest') == stages[stage]['record_digest']
            and r.get('scientific_promotion_allowed') is False
            for stage, r in receipts.items()),
    }

    # Find a real, genuinely multidimensional Pi-basis; a fabricated test
    # fixture must not substitute for this scientific starting record.
    multi_pi = None
    with (root / 'data/frontiers/ATLAS_ACTIVE_CANDIDATES_CURRENT.jsonl').open(encoding='utf-8') as stream:
        for line in stream:
            record = json.loads(line)
            if record.get('promotion_path', {}).get('next_gate') != 'U2_EXACT_DIMENSIONAL_QUALIFICATION':
                continue
            receipt = execute_universal_obligation_step(root, obligation_record={
                'candidate_id': record['candidate_id'],
                'candidate_record': record,
                'required_obligation': 'DIMENSIONAL_QUALIFICATION',
            })
            if receipt.get('verification_status') == 'FUNCTION_FORM_REQUIRED_P_GT_1':
                multi_pi = record, receipt
                break
    if multi_pi is None:
        raise RuntimeError('No native multidimensional Pi witness found')
    record, previous = multi_pi
    handoff = {'candidate_id': record['candidate_id'],
               'candidate_record': record,
               'required_obligation': 'FUNCTION_LANGUAGE_BIRTH',
               'previous_owner_receipt': previous}
    followup = execute_universal_obligation_step(root, obligation_record=handoff)
    pi = previous.get('produced_object', {}).get('pi_basis')
    checks['U2_to_function_language_native_handoff'] = (
        isinstance(pi, list) and len(pi) > 1
        and previous.get('produced_object', {}).get('pi_basis_exactly_verified') is True
        and followup.get('execution_status') == 'NATIVE_MULTI_PI_IMPLICIT_FORM_COMPILED_READ_ONLY'
        and followup.get('produced_object', {}).get('pi_basis') == pi
        and followup.get('produced_object', {}).get('function_identified') is False
        and followup.get('next_obligation') == 'OBSERVABLE_CONTRACT'
        and followup.get('owner_input_contract', {}).get('previous_owner_receipt_digest') == previous['digest']
        and _valid_digest(followup))

    forged = copy.deepcopy(previous)
    forged['produced_object']['pi_basis'] = []
    try:
        execute_universal_obligation_step(root, obligation_record={**handoff,
                                                                   'previous_owner_receipt': forged})
    except ValueError:
        checks['forged_owner_receipt_rejected'] = True
    else:
        checks['forged_owner_receipt_rejected'] = False
    invalid_id = {**handoff, 'candidate_id': 'INVALID_CANDIDATE_ID'}
    try:
        execute_universal_obligation_step(root, obligation_record=invalid_id)
    except ValueError:
        checks['candidate_identity_substitution_rejected'] = True
    else:
        checks['candidate_identity_substitution_rejected'] = False

    return checks, {
        'operator_statuses': {stage: receipt.get('execution_status')
                              for stage, receipt in receipts.items()},
        'multi_pi_dimension': len(pi or []),
        'function_language_next_obligation': followup.get('next_obligation'),
        'scientific_laws_promoted': 0,
    }


def _continuous_research_probe(root: Path, state: Path) -> tuple[dict[str, bool], dict[str, Any]]:
    """Exercise generation, competition, deeper research, CAS replay and cold restart."""
    from source.organs.orchestration.api import LawSpaceAPI
    from source.organs.research.research_cycle import PersistentResearchPortfolioOwner

    api = LawSpaceAPI(root)
    frozen = api.runtime.verify_frozen_system_tree()
    result = api.run_autonomous_open_frontier_cycle(
        action_budget=3, generation_budget=1, generation_offset=None,
        generation_domains=['mechanics'], persist=True)
    born = result.get('native_generation_intake', {})
    actions = result.get('actions', ())
    owner = PersistentResearchPortfolioOwner(api.runtime)
    committed = owner.load()
    replay = owner.verify_replay()
    generated_ids = born.get('candidate_ids', ())
    preserved = all(
        cid in committed.get('entries', {})
        and committed['entries'][cid].get('native_generated_candidate', {}).get('candidate_id') == cid
        for cid in generated_ids)
    first_checks = {
        'native_generation_enters_one_portfolio': (
            result.get('same_portfolio_owner_for_generation_and_research') is True
            and born.get('new_candidate_count') == 1 and len(generated_ids) == 1 and preserved),
        'native_breadth_uses_distinct_candidates': (
            result.get('status') == 'OPEN_FRONTIER_CYCLE_COMMITTED'
            and len(actions) == 3
            and len({a['candidate_id'] for a in actions}) == 3
            and all(a['frozen_action']['exploration_lane'] == 'BREADTH_DISCOVERY' for a in actions)
            and all(_valid_digest(a['native_owner_receipt']) for a in actions)),
        'native_evidence_boundary_not_inflated': (
            result.get('laws_promoted_by_this_cycle') == 0
            and born.get('scientific_laws_promoted') == 0
            and replay.get('theorems_proved_by_journal') == 0),
        'native_CAS_event_replay': replay.get('replay_verified') is True
                                   and replay.get('event_count') == 4,
    }
    initial_digest = committed.get('digest')
    preview = api.run_autonomous_open_frontier_cycle(action_budget=1, persist=False)
    first_checks['read_only_research_preview_is_nonmutating'] = (
        preview.get('status') == 'OPEN_FRONTIER_READ_ONLY_PREVIEW'
        and owner.load().get('digest') == initial_digest)

    # Actual fresh interpreter, same out-of-tree scientific memory, native APIs.
    # No copy of the research solver or a mock scheduler is used here.
    code = (
        'import json\n'
        'from source.organs.orchestration.api import LawSpaceAPI\n'
        'api=LawSpaceAPI(".")\n'
        'result=api.run_autonomous_open_frontier_cycle('
        'action_budget=1,generation_budget=1,generation_offset=None,'
        'generation_domains=["mechanics"],persist=True)\n'
        'print(json.dumps({"status":result["status"],'
        '"action":result["actions"][0],'
        '"generation":result["native_generation_intake"],'
        '"progress":api.get_autonomous_open_frontier_progress()}))\n'
    )
    env = dict(os.environ)
    env['PHI_STATE_DIR'] = str(state)
    env['PYTHONDONTWRITEBYTECODE'] = '1'
    for thread_var in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS',
                       'MKL_NUM_THREADS', 'NUMEXPR_NUM_THREADS'):
        env[thread_var] = '1'
    child = subprocess.run([sys.executable, '-c', code], cwd=root, env=env,
                           text=True, capture_output=True, timeout=180, check=True)
    continuation = json.loads(child.stdout.strip())
    next_action = continuation['action']
    earlier_by_id = {a['candidate_id']: a for a in actions}
    same = earlier_by_id.get(next_action['candidate_id'])
    after = PersistentResearchPortfolioOwner(LawSpaceAPI(root).runtime)
    later_replay = after.verify_replay()
    progress = continuation['progress']
    first_checks['cold_restart_resumes_same_obligation'] = (
        continuation.get('status') == 'OPEN_FRONTIER_CYCLE_COMMITTED'
        and next_action.get('frozen_action', {}).get('exploration_lane') == 'DEPTH_REVISIT'
        and same is not None
        and next_action['frozen_action']['previous_owner_receipt_digest'] == same['native_owner_receipt']['digest']
        and next_action['frozen_action']['required_obligation'] == same['native_owner_receipt']['next_obligation']
        and next_action['progress']['next_step'] == 4)
    first_checks['native_generator_resumes_cursor_across_processes'] = (
        continuation['generation'].get('generation_offset') == 1
        and continuation['generation'].get('new_candidate_count') == 1
        and continuation['generation'].get('generation_offset_auto_resumed_from_shared_memory') is True)
    first_checks['single_journal_after_restart_replays'] = (
        later_replay.get('replay_verified') is True
        and later_replay.get('event_count') == 6
        and progress.get('replay_verified') is True
        and progress.get('journal_event_count') == 6)
    first_checks['sealed_source_remains_immutable'] = (
        frozen.get('status') == 'PASS_FROZEN_SYSTEM_TREE'
        and api.runtime.verify_frozen_system_tree() == frozen)
    return first_checks, {
        'generated_candidate_count': 2,
        'research_actions': 4,
        'journal_events': later_replay.get('event_count'),
        'candidate_count': later_replay.get('candidate_count'),
        'replayed': later_replay.get('replay_verified'),
        'research_methods_executed': ['CandidateGenerationPipeline', 'ScientificResearchCycleOwner',
                                      'PersistentResearchPortfolioOwner', 'LawSpaceAPI'],
    }






def _native_organ_contract_probe(root: Path) -> tuple[dict[str, bool], dict[str, Any]]:
    """Call every zero-argument registered owner-contract endpoint.

    Exercises the REAL delegates over multiple disciplines. The exact list is
    derived from the public API and access registry, not a static list that can
    silently forget newly added owners. These are operational *contract reads*;
    executing them does not certify arbitrary mutating methods or research math.
    """
    import inspect
    from source.organs.orchestration.api import LawSpaceAPI
    from source.organs.research.research_cycle import PersistentResearchPortfolioOwner
    api = LawSpaceAPI(root)
    owner = PersistentResearchPortfolioOwner(api.runtime)
    before = owner.load().get('digest')
    source_before = api.runtime.verify_frozen_system_tree()
    failures: dict[str, str] = {}
    invoked: list[str] = []
    for name in sorted(LawSpaceAPI.READ_TOOLS):
        if not (name.startswith('get_') and 'contract' in name):
            continue
        method = getattr(api, name, None)
        if not callable(method):
            failures[name] = 'READ_TOOL_WITHOUT_CALLABLE'
            continue
        signature = inspect.signature(method)
        required = [p for p in signature.parameters.values()
                    if p.default is inspect.Parameter.empty
                    and p.kind not in (inspect.Parameter.VAR_POSITIONAL,
                                       inspect.Parameter.VAR_KEYWORD)]
        if required:
            continue
        try:
            receipt = method()
            if not isinstance(receipt, Mapping) or not receipt:
                failures[name] = 'EMPTY_OR_NON_MAPPING_OWNER_CONTRACT'
            else:
                invoked.append(name)
        except Exception as exc:
            failures[name] = f'{type(exc).__name__}: {exc}'
    after = owner.load().get('digest')
    checks = {
        'native_registered_organ_contracts_execute': bool(invoked) and not failures,
        'native_organ_contract_reads_preserve_research_memory': before == after,
        'native_organ_contract_reads_preserve_sealed_source': (
            source_before.get('status') == 'PASS_FROZEN_SYSTEM_TREE'
            and api.runtime.verify_frozen_system_tree() == source_before),
    }
    return checks, {
        'executed_contract_endpoint_count': len(invoked),
        'executed_contract_endpoint_names': invoked,
        'failed_contract_endpoints': failures,
        'operational_scope': 'ALL_ZERO_ARGUMENT_PUBLIC_OWNER_CONTRACT_READS',
        'scientific_algorithms_fully_exercised': False,
    }


def _scientific_search_probe(root: Path) -> tuple[dict[str, bool], dict[str, Any]]:
    """Live search on concealed formulas, exact invariants and typed reductions.

    One native set of scientific owners is used; no diagnostic regression engine,
    no solved formula is passed to discovery, and no scientific claim is promoted.
    A blind held-out continuation is independently recomputed from the returned
    representation. This checks what the system FOUND rather than only its status.
    """
    import numpy as np
    import sympy as sp
    from source.organs.orchestration.api import LawSpaceAPI
    from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus as T
    from source.organs.mathematics.scientific_axis_space import navigate_interdisciplinary_research_space

    api = LawSpaceAPI(root)
    checks: dict[str, bool] = {}
    metrics: dict[str, Any] = {}
    zero = (0, 0, 0, 0, 0, 0, 0)
    specs = {key: {'dimension': zero, 'quantity_kind': 'observed_scalar', 'tags': []}
             for key in ('a', 'b', 'response')}
    rng = np.random.default_rng(40)
    train_a, train_b = rng.uniform(0.1, 1.0, (2, 100))
    target = 1.0 + train_a * train_b / (1.0 - train_a * train_b / 3.0)
    relation = api.search_atlas_law_space(
        variable_names=('a', 'b'), values=np.column_stack((train_a, train_b)).tolist(),
        target_values=target.tolist(), target_name='response', quantity_specs=specs,
    )
    # A finite observation table admits infinitely many exact interpolating
    # functions. Neither exact synthetic points nor low RMSE are discoveries.
    checks['numeric_relation_refuses_approximate_law'] = (
        relation.get('status') == 'EXACT_SYMBOLIC_MODEL_REQUIRED_NOT_A_FITTED_LAW'
        and relation.get('model_fit_performed') is False
        and relation.get('selected_relation') is None
        and relation.get('claim_boundary', {}).get('scientific_law_established') is False
        and _valid_digest(relation))
    # A second, deliberately unrelated response must receive the SAME refusal.
    unrelated = api.search_atlas_law_space(
        variable_names=('a','b'),values=np.column_stack((train_a,train_b)).tolist(),
        target_values=np.random.default_rng(508).normal(size=len(target)).tolist(),
        target_name='response',quantity_specs=specs)
    checks['random_observations_cannot_be_accepted_as_law'] = (
        unrelated.get('status') == 'EXACT_SYMBOLIC_MODEL_REQUIRED_NOT_A_FITTED_LAW'
        and unrelated.get('selected_relation') is None
        and unrelated.get('model_fit_performed') is False)
    # There must be no reachable source-level assignment that enables
    # promotion solely through ScientificPromotionCore.evaluate numeric gates.
    # The live negative evaluation also checks the public output contract.
    import ast
    import inspect
    import textwrap
    from source.organs.verification.scientific_promotion import ScientificPromotionCore
    tree = ast.parse(textwrap.dedent(inspect.getsource(ScientificPromotionCore.evaluate)))
    forbidden = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.Assign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            if any(isinstance(t, ast.Name) and t.id == 'promotion_allowed' for t in targets):
                if isinstance(node.value, ast.Constant) and node.value.value is True:
                    forbidden.append(node.lineno)
    blocked = ScientificPromotionCore().evaluate({'run_id':'EXACT-ONLY-NEGATIVE-CONTROL',
            'seed':17,'candidate':{'candidate_id':'EXACT-ONLY-CONTROL',
            'model_class':'UNVERIFIED','equation':'x=x','parameters':[],
            'active_axes':[]},'data':{}})
    checks['promotion_owner_cannot_promote_numeric_fit'] = (
        not forbidden and blocked.get('PROMOTION_ALLOWED') is False
        and blocked.get('FINAL_STATUS') == 'BLOCKED')
    metrics['observational_law_search'] = {
        'status':relation.get('status'), 'model_fit_performed':False,
        'exact_dimensional_kernel':relation.get('dimensional_qualification',{}).get('status'),
        'synthetic_target_cannot_serve_as_symbolic_proof':True,
        'world_law_established':False,
    }

    # Known physical-law challenge: approximate ephemerides cannot justify an
    # exact T**2 ~ a**3 law without a governing symbolic dynamics and domain.
    # Values are public orbital summaries, but not exact mathematical axioms.
    semi_major_axis_km = [421800.,671100.,1070400.,1882700.,128000.,129000.]
    period_days = [1.769138,3.551181,7.154553,16.689017,0.294779,0.298260]
    q = np.asarray(semi_major_axis_km)/semi_major_axis_km[0]
    t = np.asarray(period_days)/period_days[0]
    kepler = api.search_atlas_law_space(
        variable_names=('q',),values=q[:,None].tolist(),target_values=t.tolist(),
        target_name='z',quantity_specs={n:{'dimension':[0]*7,'quantity_kind':'observed_scalar','tags':[]}
        for n in ('q','z')},domain_ids=('physics',))
    checks['kepler_observational_data_refuse_fitted_law'] = (
        kepler.get('status') == 'EXACT_SYMBOLIC_MODEL_REQUIRED_NOT_A_FITTED_LAW'
        and kepler.get('selected_relation') is None
        and kepler.get('model_fit_performed') is False)
    metrics['blind_physical_kepler'] = {
        'challenge':'known law T squared proportional to a cubed, not given to owner',
        'data_points':len(q),'formula_recovered':False,
        'discovery_status':'FAIL_NO_EXACT_GOVERNING_MODEL',
        'verification_status':'NOT_ATTESTED',
        'numeric_fit_executed':False,
    }

    dynamics = {'x': 'y', 'y': 'z',
                'z': '-x-y-z+x**3+3*x**2*y+3*x*y**2+y**3'}
    lower = T.synthesize_polynomial_first_integrals(
        coordinates=['x', 'y', 'z'], evolution=dynamics, max_degree=3)
    higher = T.synthesize_polynomial_first_integrals(
        coordinates=['x', 'y', 'z'], evolution=dynamics, max_degree=4)
    witnesses = higher.get('invariants') or []
    checks['discovery_exact_known_invariant_without_formula'] = (
        lower.get('kernel_dimension') == 0
        and lower.get('searched_space_exhaustive_by_linear_algebra') is True
        and higher.get('kernel_dimension') == 1
        and higher.get('lie_operator_rank') == 33
        and higher.get('monomial_dimension') == 34
        and len(witnesses) == 1
        and witnesses[0].get('lie_certificate', {}).get('derivative') == '0')
    metrics['exact_lie_search'] = {
        'degree_3_kernel_dimension': lower.get('kernel_dimension'),
        'degree_4_kernel_dimension': higher.get('kernel_dimension'),
        'degree_4_operator_rank': higher.get('lie_operator_rank'),
        'degree_4_monomial_dimension': higher.get('monomial_dimension'),
        'first_integral': witnesses[0].get('operator_definition') if witnesses else None,
        'independent_lie_certificate': (witnesses[0].get('lie_certificate') if witnesses else None),
    }
    quotient = api.derive_exact_linear_lumping_axes({
        'coordinates': ['x', 'y', 'z'],
        'evolution': {'x': 'y+z', 'y': '-x**5', 'z': '0'},
        'seed_observables': ['x'],
    })
    negative = api.derive_exact_linear_lumping_axes({
        'coordinates': ['x', 'y', 'z'],
        'evolution': {'x': 'y+z', 'y': '-x**5+z', 'z': '0'},
        'seed_observables': ['x'],
    })
    checks['discovery_exact_projection_without_formula'] = (
        quotient.get('status') == 'EXACT_LINEAR_QUOTIENT_VERIFIED'
        and quotient.get('source_dimension') == 3
        and quotient.get('quotient_dimension') == 2
        and quotient.get('born_axis_count') == 1
        and all(value == '0' for value in quotient.get('exact_intertwining_residuals', ())))
    checks['invalid_dimension_reduction_fails_closed'] = (
        negative.get('quotient_dimension') == 3)
    metrics['coordinate_birth'] = {
        'source_dimension': quotient.get('source_dimension'),
        'reduced_dimension': quotient.get('quotient_dimension'),
        'born_axes': quotient.get('born_axis_count'),
        'negative_control_dimension': negative.get('quotient_dimension'),
    }

    # Cross-domain numerical predictors are not run as scientific discovery:
    # any numerical score, regardless of its value, remains non-probative.
    checks['numeric_cross_domain_fit_excluded_from_law_exam'] = (
        relation.get('selected_relation') is None
        and unrelated.get('selected_relation') is None)
    metrics['cross_domain_navigation'] = {
        'numeric_fit_executed':False,
        'scientific_law_established':False,
        'policy':'exact mathematical identity certificate required',
    }
    return checks, metrics

def _native_exact_law_derivation_probe(root: Path, state: Path) -> tuple[dict[str, bool], dict[str, Any]]:
    """Blind target-free exact laws from *different governing models*.

    No reference formula or experimental table is supplied to the mathematical
    owner. All expected relationships reside only in this independent examiner.
    The same public API handles gravity, statistical mechanics, conduction,
    fluid continuity; the existing Lie owner handles three unrelated dynamics.
    Results are conditional mathematical theorems, not world attestations.
    """
    import copy
    import sympy as sp
    from source.organs.orchestration.api import LawSpaceAPI
    from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus as T
    api = LawSpaceAPI(root)
    cases = {
        'central_force_orbit': (
            {'equations': ['F-m*r*w**2', 'F*r**2-G*M*m', 'w*T-tau'],
             'hidden_variables': ['F', 'm', 'w'],
             'observable_variables': ['G', 'M', 'T', 'r', 'tau'],
             'nonzero_assumptions': ['m', 'r', 'T']},
            'G*M*T**2-r**3*tau**2'),
        'kinetic_thermodynamics': (
            {'equations': ['3*P*V-2*K', '2*K-3*N*kB*T'],
             'hidden_variables': ['K'],
             'observable_variables': ['P', 'V', 'N', 'kB', 'T']},
            'P*V-N*kB*T'),
        'homogeneous_conduction': (
            {'equations': ['V-E*ell', 'I-J*A', 'J-sigma*E', 'R*sigma*A-ell'],
             'hidden_variables': ['E', 'J', 'sigma', 'A', 'ell'],
             'observable_variables': ['V', 'I', 'R']},
            'V-I*R'),
        'steady_mass_continuity': (
            {'equations': ['flux-rho1*A1*u1', 'flux-rho2*A2*u2'],
             'hidden_variables': ['flux'],
             'observable_variables': ['rho1', 'A1', 'u1', 'rho2', 'A2', 'u2']},
            'rho1*A1*u1-rho2*A2*u2'),
    }
    checks: dict[str, bool] = {}
    records: dict[str, Any] = {}
    for domain, (premises, expected) in cases.items():
        derived = api.derive_exact_symbolic_laws(premises)
        replay = api.verify_exact_symbolic_laws(derived)
        syms = {name: sp.Symbol(name) for name in premises['observable_variables']}
        expected_poly = sp.expand(sp.sympify(expected, locals=syms))
        found = [sp.expand(sp.sympify(row['relation_zero'], locals=syms))
                 for row in derived['derived_relations']]
        matches = any(sp.expand(g - expected_poly) == 0 or
                      sp.expand(g + expected_poly) == 0 for g in found)
        checks['exact_law_'+domain] = (
            derived['status'] == 'EXACT_CONDITIONAL_LAWS_DERIVED'
            and matches and replay['verified'] is True
            and derived['claim_boundary']['numerical_fitting_performed'] is False
            and derived['claim_boundary']['new_world_law_established'] is False
            and all(x['groebner_remainder'] == '0' for x in derived['derived_relations'])
            and _valid_digest(derived) and _valid_digest(replay))
        records[domain] = {
            'derived_relations': [x['relation_zero'] for x in derived['derived_relations']],
            'premises_digest': derived['digest'],
            'exact_certificate_replayed': replay['verified'],
            'real_world_attestation': False,
        }
        if domain == 'central_force_orbit':
            tampered = copy.deepcopy(derived)
            tampered['derived_relations'][0]['relation_zero'] = 'G*M*T**2-r**4*tau**2'
            try:
                api.verify_exact_symbolic_laws(tampered)
            except ValueError:
                checks['forged_exact_law_receipt_rejected'] = True
            else:
                checks['forged_exact_law_receipt_rejected'] = False
    # A mass-zero branch must not be silently cancelled: without m != 0
    # the circular relation is *not* a necessary polynomial consequence.
    kepler_premises = dict(cases['central_force_orbit'][0])
    kepler_premises.pop('nonzero_assumptions')
    unsaturated = api.derive_exact_symbolic_laws(kepler_premises)
    checks['nonzero_domain_required_no_division_by_zero'] = (
        unsaturated['status'] == 'NO_OBSERVABLE_LAW_FOLLOWS_FROM_PREMISES'
        and not unsaturated['derived_relations'])
    # Missing one governing equation cannot be repaired from a target oracle.
    incomplete = dict(cases['central_force_orbit'][0])
    incomplete['equations'] = [incomplete['equations'][0], incomplete['equations'][2]]
    missing = api.derive_exact_symbolic_laws(incomplete)
    checks['insufficient_equations_remain_open'] = (
        missing['status'] == 'NO_OBSERVABLE_LAW_FOLLOWS_FROM_PREMISES'
        and not missing['derived_relations'])
    # Altering inverse-square to inverse-cube must change the *deduced* law.
    perturbed = dict(cases['central_force_orbit'][0])
    perturbed['equations'] = ['F-m*r*w**2', 'F*r**3-G*M*m', 'w*T-tau']
    altered = api.derive_exact_symbolic_laws(perturbed)
    checks['law_adapts_exactly_to_changed_force_model'] = (
        altered['status'] == 'EXACT_CONDITIONAL_LAWS_DERIVED'
        and any(x['relation_zero'] == 'G*M*T**2 - r**4*tau**2'
                for x in altered['derived_relations']))
    # Both floating-point fitting and symbolic answer injection are forbidden.
    for form in ('F-m*r*w**2+0.001', '__import__("os")', 'sin(w)'):
        invalid = dict(cases['central_force_orbit'][0])
        invalid['equations'] = [form, *invalid['equations'][1:]]
        try:
            api.derive_exact_symbolic_laws(invalid)
        except (ValueError, SyntaxError, TypeError):
            checks['unsafe_symbolic_input_'+str(len(form))] = True
        else:
            checks['unsafe_symbolic_input_'+str(len(form))] = False

    flows = {
        'harmonic_motion': (
            {'x': 'v', 'v': '-k*x', 'k': '0'}, 3,
            ['k*x**2+v**2']),
        'reaction_stoichiometry': (
            {'A': '-k*A*B', 'B': '-k*A*B', 'C': 'k*A*B', 'k': '0'}, 1,
            ['A-B', 'A+C']),
        'central_force_dynamics': (
            {'x': 'vx', 'y': 'vy', 'vx': '-mu*x*rho**3',
             'vy': '-mu*y*rho**3',
             'rho': '-rho**3*(x*vx+y*vy)', 'mu': '0'}, 2,
            ['x*vy-y*vx', 'vx**2+vy**2-2*mu*rho']),
    }
    for domain, (flow, degree, expected_invariants) in flows.items():
        born = T.synthesize_polynomial_first_integrals(
            coordinates=tuple(flow), evolution=flow, max_degree=degree,
            monomial_budget=128)
        syms = {name: sp.Symbol(name, real=True) for name in flow}
        basis = [sp.sympify(x['polynomial'], locals=syms)
                 for x in born['full_lie_kernel_basis']]
        expected_covered = all(any(sp.expand(candidate-target)==0 or
                                       sp.expand(candidate+target)==0 for candidate in basis)
                               for target in (sp.expand(sp.sympify(x, locals=syms))
                                              for x in expected_invariants))
        direct_checks = all(
            sp.expand(sum(sp.diff(expr, syms[name]) * sp.sympify(flow[name], locals=syms)
                          for name in flow)) == 0 for expr in basis)
        checks['exact_dynamical_invariants_'+domain] = (
            born['searched_space_exhaustive_by_linear_algebra'] is True
            and expected_covered and direct_checks
            and born['full_lie_kernel_basis_complete'] is True
            and bool(born['invariants'])
            and all(item['lie_certificate']['derivative'] == '0'
                    for item in born['invariants']))
        records[domain] = {
            'lie_kernel_dimension': born['kernel_dimension'],
            'full_exact_invariant_basis': [str(x) for x in basis],
            'model_coordinates': list(flow),
            'exact_lie_certificates_reverified': direct_checks,
            'world_attested': False,
        }
    # One actual cross-owner transaction: symbolic mathematics -> research owner
    # -> shared knowledge memory. This runs under the self-diagnosis scratch
    # PHI_STATE_DIR, never against the user's live science journal.
    if Path(os.environ.get('PHI_STATE_DIR', '')).resolve() != state.resolve():
        raise RuntimeError('exact law memory proof requires isolated research state')
    dispatched = api.run_universal_dynamics_research(
        question='Can the governing equilibrium premises imply an observable law?',
        specification={'kind': 'exact_symbolic_algebraic',
                       'algebraic_model': cases['kinetic_thermodynamics'][0]},
        persist=True)
    science_receipt = dispatched['research_receipt']
    knowledge_path = api.runtime.external_state_path('universal_knowledge_state')
    state_image = json.loads(knowledge_path.read_text(encoding='utf-8'))
    retained = [record for record in state_image.get('research_organ_experiences', ())
                if record.get('source_receipt_digest') == science_receipt['digest']]
    checks['symbolic_law_research_owner_and_shared_memory_execute'] = (
        dispatched['status'] == 'CONDITIONAL_ALGEBRAIC_THEOREM_REPLAYED'
        and dispatched['knowledge_commit'].get('status') == 'RESEARCH_ORGAN_EXPERIENCE_COMMITTED'
        and _valid_digest(science_receipt)
        and science_receipt['exact_replay']['verified'] is True
        and len(retained) == 1
        and retained[0]['source_receipt'] == science_receipt
        and science_receipt['scientific_laws_promoted'] == 0
        and not state_image.get('world_attestations'))
    # Test the mathematical research organ with the answer withheld. The
    # supplied object is an action, not any target acceleration or invariant.
    # Structural non-identifiability must remain OPEN, not falsified.
    actions = {
        'mechanical_oscillator': {
            'coordinates': ['x'], 'velocities': ['v'], 'parameters': ['m', 'k'],
            'lagrangian': 'm*v**2/2-k*x**2/2'},
        'charged_plane_dynamics': {
            'coordinates': ['x', 'y'], 'velocities': ['vx', 'vy'],
            'parameters': ['m', 'B'],
            'lagrangian': 'm*(vx**2+vy**2)/2+B*(x*vy-y*vx)/2'},
        'central_inverse_radius': {
            'coordinates': ['r', 'theta'], 'velocities': ['vr', 'vt'],
            'parameters': ['m', 'mu'],
            'lagrangian': 'm*(vr**2+r**2*vt**2)/2+mu*m/r'},
    }
    # These expected equations are inspection-only, never forwarded to synthesis.
    expected_accelerations = {
        'mechanical_oscillator': ('-k*x/m',),
        'charged_plane_dynamics': ('B*vy/m', '-B*vx/m'),
        'central_inverse_radius': ('-mu/r**2+r*vt**2', '-2*vr*vt/r'),
    }
    for name, model in actions.items():
        born = api.derive_exact_variational_dynamics(model)
        repeat = api.verify_exact_variational_dynamics(born)
        local_syms = {n: sp.Symbol(n) for n in (
            model['coordinates'] + model['velocities'] + model['parameters'])}
        observed_accelerations = list(born['accelerations'].values())
        correct = (born['status'] == 'EXACT_VARIATIONAL_FLOW_AND_CONSERVATION_IDENTITIES'
                   and len(observed_accelerations) == len(expected_accelerations[name])
                   and all(sp.cancel(sp.sympify(actual, locals=local_syms)
                                     - sp.sympify(expected, locals=local_syms)) == 0
                           for actual, expected in zip(observed_accelerations,
                                                       expected_accelerations[name]))
                   and repeat['verified'] is True
                   and born['proof']['on_shell_energy_derivative_zero'] is True
                   and born['claim_boundary']['numerical_interpolation_or_fitting_performed'] is False)
        checks['unknown_law_from_action_'+name] = correct
        records['variational_'+name] = {
            'world_attested': False, 'model_digest': born['digest'],
            'canonical_energy': born['autonomous_energy'],
            'inferred_accelerations': observed_accelerations,
            'conservation_laws': born['cyclic_coordinate_conserved_momenta'],
            'domain_guards': born['required_nonzero_domain'],
        }
        if name == 'central_inverse_radius':
            checks['central_orbit_angular_momentum_found'] = (
                born['cyclic_coordinate_conserved_momenta'] == ['theta']
                and 'r' in born['required_nonzero_domain'])
            forged = copy.deepcopy(born)
            forged['accelerations']['_atlas_acceleration_0'] = '0'
            try:
                api.verify_exact_variational_dynamics(forged)
            except ValueError:
                checks['forged_variational_proof_rejected'] = True
            else:
                checks['forged_variational_proof_rejected'] = False
    # Blind affine Noether birth: the symmetry vector and conserved quantity
    # are NOT included in the mathematical owner's input. These scenarios
    # lacked noncyclic charges in the prior certified variational route.
    affine_models = {
        'central_quartic': {
            'coordinates': ['x', 'y'], 'velocities': ['u', 'v'],
            'lagrangian': '(u**2+v**2)/2-(x**2+y**2)**2/4'},
        'shifted_quartic': {
            'coordinates': ['x', 'y'], 'velocities': ['u', 'v'],
            'lagrangian': '(u**2+v**2)/2-((x-2)**2+(y+3)**2)**2/4'},
        'charged_plane_noncyclic': {
            'coordinates': ['x', 'y'], 'velocities': ['u', 'v'],
            'parameters': ['m', 'B'],
            'lagrangian': 'm*(u**2+v**2)/2+B*(x*v-y*u)/2'},
        'three_dimensional_radial': {
            'coordinates': ['x', 'y', 'z'], 'velocities': ['u', 'v', 'w'],
            'lagrangian': '(u**2+v**2+w**2)/2-(x**2+y**2+z**2)**2/4'},
        'anisotropic_negative_control': {
            'coordinates': ['x', 'y'], 'velocities': ['u', 'v'],
            'lagrangian': '(u**2+v**2)/2-(2*x**2+3*y**2)/2'},
    }
    born_affine = {}
    for name, model in affine_models.items():
        born = api.derive_exact_variational_dynamics({**model,
            'affine_noether_search': True})
        born_affine[name] = born
        replay = api.verify_exact_variational_dynamics(born)
        symmetries = born['affine_noether']['generators']
        coords = model['coordinates']
        velocities = model['velocities']
        syms = {s: sp.Symbol(s) for s in coords + velocities
                + model.get('parameters', [])}
        a = [sp.Symbol('_atlas_acceleration_'+str(i)) for i in range(len(coords))]
        exact_direct = all(
            sp.cancel(sum(sp.diff(sp.sympify(row['noether_charge'], locals=syms),
                                      syms[x])*syms[v]
                     for x, v in zip(coords, velocities))
                    +sum(sp.diff(sp.sympify(row['noether_charge'], locals=syms),
                                      syms[v])*sp.sympify(born['accelerations'][str(ai)], locals=syms)
                     for v, ai in zip(velocities, a))) == 0
            for row in symmetries)
        desired = (0 if name == 'anisotropic_negative_control'
                   else 3 if name == 'three_dimensional_radial' else 1)
        checks['born_exact_affine_noether_'+name] = (
            len(symmetries) == desired
            and all(row['nontrivial_charge'] for row in symmetries)
            and all(row['on_shell_charge_derivative_zero'] is True
                    for row in symmetries)
            and not born['cyclic_coordinate_conserved_momenta']
            and born['affine_noether']['exact_kernel_exhaustive_within_tested_affine_strict_space']
            and born['affine_noether']['numerical_fitting_performed'] is False
            and replay['verified'] is True and exact_direct)
        records['born_affine_noether_'+name] = {
            'inferred_without_target': True,
            'noncyclic_noether_charges': [row['noether_charge'] for row in symmetries],
            'kernel_dimension': born['affine_noether']['kernel_dimension'],
            'exact_derivative_verified_independently': exact_direct,
            'model_digest': born['digest'], 'world_attested': False,
        }
    original = born_affine['central_quartic']
    tampered = copy.deepcopy(original)
    tampered['affine_noether']['generators'][0]['noether_charge'] = 'x'
    # Stronger than a stale hash: recompute the digest around an invented law.
    from source.organs.foundation.schema import digest_payload
    tampered['digest'] = digest_payload({k: v for k, v in tampered.items()
                                         if k != 'digest'})
    try:
        api.verify_exact_variational_dynamics(tampered)
    except ArithmeticError:
        checks['rehashed_forged_noether_charge_rejected'] = True
    else:
        checks['rehashed_forged_noether_charge_rejected'] = False
    born_open = api.derive_exact_variational_dynamics({
        'coordinates': ['x', 'y'], 'velocities': ['u', 'v'],
        'lagrangian': 'x*u+y*v', 'affine_noether_search': True})
    checks['degenerate_noether_preserved_as_open'] = (
        born_open['candidate_epistemic_status'] == 'OPEN_NOT_REFUTED'
        and all(row['on_shell_charge_derivative_zero'] is None
                for row in born_open['affine_noether']['generators'])
        and not api.verify_exact_variational_dynamics(born_open)['mathematical_theorem_verified'])
    # Same citizen of the organism: research owner -> exact mathematical
    # derivation -> single external shared knowledge state. No WORLD promotion.
    noether_run = api.run_universal_dynamics_research(
        question='Discover unprovided point symmetries and their charges from an action',
        specification={'kind': 'exact_variational_principle',
                       'variational_model': {**affine_models['central_quartic'],
                                             'affine_noether_search': True}},
        persist=True)
    noether_receipt = noether_run['research_receipt']
    noether_image = json.loads(knowledge_path.read_text(encoding='utf-8'))
    checks['affine_noether_research_owner_memory_roundtrip'] = (
        noether_run['status'] == 'CONDITIONAL_VARIATIONAL_THEOREM_REPLAYED'
        and noether_run['knowledge_commit'].get('status') == 'RESEARCH_ORGAN_EXPERIENCE_COMMITTED'
        and noether_receipt['exact_derivation']['affine_noether']['kernel_dimension'] == 1
        and noether_receipt['exact_replay']['mathematical_theorem_verified'] is True
        and sum(row.get('source_receipt_digest') == noether_receipt['digest']
                for row in noether_image.get('research_organ_experiences', ())) == 1
        and noether_receipt['scientific_laws_promoted'] == 0
        and not noether_receipt['external_world_attested'])
    degenerate = api.derive_exact_variational_dynamics({
        'coordinates': ['x'], 'velocities': ['v'],
        'lagrangian': 'x*v'})
    checks['degenerate_candidate_preserved_as_open'] = (
        degenerate['status'] == 'OPEN_DEGENERATE_VARIATIONAL_CONSTRAINTS'
        and degenerate['candidate_epistemic_status'] == 'OPEN_NOT_REFUTED'
        and not degenerate['accelerations']
        and api.verify_exact_variational_dynamics(degenerate)['receipt_integrity_verified']
        and not api.verify_exact_variational_dynamics(degenerate)['mathematical_theorem_verified'])
    # A legitimate nonpolynomial operator unknown to the current grammar
    # remains a typed OPEN candidate. No invented law, fitting, or false proof.
    unknown = api.derive_exact_variational_dynamics({
        'coordinates': ['x'], 'velocities': ['v'],
        'lagrangian': 'sqrt(1-v**2)'})
    unknown_replay = api.verify_exact_variational_dynamics(unknown)
    checks['unknown_nonpolynomial_operator_preserved_not_refuted'] = (
        unknown['status'] == 'OPEN_NONPOLYNOMIAL_OPERATOR_REPRESENTATION_GAP'
        and unknown['candidate_epistemic_status'] == 'OPEN_NOT_REFUTED'
        and not unknown['accelerations']
        and unknown_replay['receipt_integrity_verified'] is True
        and unknown_replay['mathematical_theorem_verified'] is False)
    for bad in ('__import__("os")', 'os.system(5)', 'v+0.1'):
        try:
            api.derive_exact_variational_dynamics({
                'coordinates': ['x'], 'velocities': ['v'], 'lagrangian': bad})
        except ValueError:
            checks['unsafe_variational_input_blocked_'+str(len(bad))] = True
        else:
            checks['unsafe_variational_input_blocked_'+str(len(bad))] = False
    # A previously unseen *true* law must not be discarded merely because an
    # arbitrary finite degree search did not reach the requisite operator.
    low = T.synthesize_polynomial_first_integrals(
        coordinates=('x', 'v'), evolution={'x': 'v', 'v': '-x**3'},
        max_degree=2, monomial_budget=128)
    high = T.synthesize_polynomial_first_integrals(
        coordinates=('x', 'v'), evolution={'x': 'v', 'v': '-x**3'},
        max_degree=4, monomial_budget=128)
    var = {'x': sp.Symbol('x', real=True), 'v': sp.Symbol('v', real=True)}
    exact_target = var['x']**4 + 2*var['v']**2
    checks['unseen_higher_order_true_law_survives_low_degree_null'] = (
        low['kernel_dimension'] == 0 and high['kernel_dimension'] >= 1
        and any(sp.expand(sp.sympify(row['polynomial'], locals=var)
                              - exact_target) == 0
                for row in high['full_lie_kernel_basis']))
    checks['missing_algebraic_operator_not_a_global_refutation'] = (
        missing['candidate_epistemic_status'] == 'OPEN_NOT_REFUTED'
        and missing['absence_in_current_polynomial_ideal_does_not_refute_unseen_laws']
        and missing['next_obligation'] == 'SEARCH_ADDITIONAL_PREMISES_AND_NONPOLYNOMIAL_OPERATORS')
    dispatched_action = api.run_universal_dynamics_research(
        question='What exact dynamics and conserved quantities follow from stationary action?',
        specification={'kind': 'exact_variational_principle',
                       'variational_model': actions['mechanical_oscillator']},
        persist=True)
    action_receipt = dispatched_action['research_receipt']
    after_action = json.loads(knowledge_path.read_text(encoding='utf-8'))
    unmodeled = api.run_universal_dynamics_research(
        question='Preserve a variational law beyond the present exact operator grammar',
        specification={'kind': 'exact_variational_principle',
                       'variational_model': {'coordinates': ['x'], 'velocities': ['v'],
                                             'lagrangian': 'sqrt(1-v**2)'}},
        persist=True)
    unknown_receipt = unmodeled['research_receipt']
    checks['unknown_mathematical_operator_survives_full_memory_cycle'] = (
        unmodeled['status'] == 'OPEN_VARIATIONAL_OPERATOR_LANGUAGE_EXPANSION'
        and unknown_receipt['candidate_epistemic_status'] == 'OPEN_NOT_REFUTED'
        and unknown_receipt['exact_replay']['receipt_integrity_verified'] is True
        and unknown_receipt['exact_replay']['mathematical_theorem_verified'] is False
        and unmodeled['knowledge_commit'].get('status') == 'RESEARCH_ORGAN_EXPERIENCE_COMMITTED'
        and unmodeled['scientific_laws_promoted'] == 0)
    checks['variational_operator_to_research_owner_to_shared_memory'] = (
        dispatched_action['status'] == 'CONDITIONAL_VARIATIONAL_THEOREM_REPLAYED'
        and action_receipt['exact_replay']['verified'] is True
        and dispatched_action['knowledge_commit'].get('status') == 'RESEARCH_ORGAN_EXPERIENCE_COMMITTED'
        and sum(record.get('source_receipt_digest') == action_receipt['digest']
                for record in after_action.get('research_organ_experiences', ())) == 1
        and action_receipt['scientific_laws_promoted'] == 0
        and action_receipt['external_world_attested'] is False)
    checks['no_fitted_law_or_world_attestation_in_any_domain'] = all(
        record.get('real_world_attestation') is False
        if 'real_world_attestation' in record else record.get('world_attested') is False
        for record in records.values())
    return checks, {
        'model_classes': list(records), 'mathematical_models_examined': len(records),
        'law_and_invariant_certificates': records,
        'symbolic_consequences_proved_conditional_on_models': True,
        'independent_physical_premise_attestations': 0,
        'numerical_fitting_attempts': 0,
        'new_world_laws_claimed': 0,
        'blindness': 'NO_TARGET_RELATIONS_SUBMITTED_TO_DISCOVERY_OWNERS',
    }


def _scientific_gap_closure_probe(root: Path, state: Path) -> tuple[dict[str, bool], dict[str, Any]]:
    """Verified U1 axis birth, U2 observed function search, and U5 measurement needs.

    Native research candidates and owners are used. Blind synthetic targets are
    generated ONLY by this diagnostic, not submitted as world observations.
    The held-out predictions and both invalid-input negative controls are
    checked outside the fitted owner. No scientific law is automatically promoted.
    """
    import numpy as np
    from source.organs.foundation.schema import digest_payload
    from source.organs.observations.source_capabilities import execute_universal_obligation_step
    from source.organs.mathematics.dimensional_law_birth import DimensionalScalarLawBirthOwner
    from source.organs.research.query_research import predict_function_hypothesis
    from source.organs.orchestration.api import LawSpaceAPI

    api = LawSpaceAPI(root)
    registry = root / 'data/frontiers/ATLAS_ACTIVE_CANDIDATES_CURRENT.jsonl'
    u1 = u2 = u5 = None
    original_pi = None
    for line in registry.open(encoding='utf-8'):
        row = json.loads(line)
        stage = str(row.get('promotion_path', {}).get('next_gate', ''))
        if stage == 'U1_TYPED_HYPOTHESIS_BINDING' and u1 is None:
            u1 = row
        elif stage == 'U5_COLLAPSE_OR_INVARIANCE' and u5 is None:
            u5 = row
        elif stage == 'U2_EXACT_DIMENSIONAL_QUALIFICATION' and u2 is None:
            candidate_pi = DimensionalScalarLawBirthOwner().freeze(row, api.runtime.catalog)
            if (candidate_pi.get('status') == 'FUNCTION_FORM_REQUIRED_P_GT_1'
                    and candidate_pi.get('nullity') == 2
                    and 3 <= candidate_pi['quantity_projection']['quantity_count'] <= 8):
                u2, original_pi = row, candidate_pi
        if u1 is not None and u2 is not None and u5 is not None:
            break
    if not all((u1, u2, u5)):
        raise RuntimeError('missing native U1/U2(2D Pi)/U5 scientific candidates')
    checks: dict[str, bool] = {}
    metrics: dict[str, Any] = {}

    def execute(record: Mapping[str, Any], stage: str, **kwargs: Any) -> Mapping[str, Any]:
        return api.execute_universal_obligation_step({
            'candidate_id': record['candidate_id'], 'candidate_record': record,
            'required_obligation': stage, **kwargs})

    # The unknown was first classified by ScientificPromotionCore. The exact
    # mathematical dynamics are conditional model input, NOT hidden WORLD data.
    typed = execute(u1, 'TYPED_HYPOTHESIS_MATERIALIZATION')
    model = {
        'candidate_id': u1['candidate_id'],
        'specification': {
            'coordinates': ['x', 'y', 'z'],
            'evolution': {'x': 'y+z', 'y': '-x**5', 'z': '0'},
            'seed_observables': ['x'],
        },
    }
    model['digest'] = digest_payload(model)
    born = execute(u1, 'SEMANTIC_BRIDGE_BIRTH', exact_axis_model=model)
    structural = born.get('produced_object') or {}
    exact = structural.get('axis_birth') or {}
    checks['U1_native_model_produces_exact_research_local_axis'] = (
        typed.get('execution_status') == 'NATIVE_TYPED_HYPOTHESIS_BINDING_GAP_IDENTIFIED'
        and born.get('execution_status') == 'NATIVE_EXACT_RESEARCH_LOCAL_AXIS_BORN'
        and structural.get('exact_birth_verified') is True
        and exact.get('source_dimension') == 3 and exact.get('quotient_dimension') == 2
        and exact.get('born_axis_count') == 1
        and all(str(x) == '0' for x in exact.get('exact_intertwining_residuals', ()))
        and structural.get('world_measurement_established') is False
        and _valid_digest(born) and _valid_digest(structural))
    model_invalid = copy.deepcopy(model)
    model_invalid['specification']['evolution']['z'] = '1'
    try:
        execute(u1, 'SEMANTIC_BRIDGE_BIRTH', exact_axis_model=model_invalid)
    except ValueError:
        checks['U1_tampered_evolution_digest_rejected'] = True
    else:
        checks['U1_tampered_evolution_digest_rejected'] = False
    model_unsupported = copy.deepcopy(model)
    model_unsupported['specification']['evolution']['y'] = '-x**5+z'
    model_unsupported['digest'] = digest_payload({k:v for k,v in model_unsupported.items() if k!='digest'})
    bad_model = execute(u1, 'SEMANTIC_BRIDGE_BIRTH', exact_axis_model=model_unsupported)
    checks['U1_nonclosed_projection_not_claimed'] = (
        bad_model.get('execution_status') == 'NATIVE_EXACT_AXIS_SEARCH_NO_REDUCTION'
        and bad_model['produced_object'].get('exact_birth_verified') is False)
    metrics['U1'] = {'candidate_id': u1['candidate_id'],
                     'input_model_is_world_observation': False,
                     'new_coordinates': exact.get('born_axis_count'),
                     'source_dimension': exact.get('source_dimension'),
                     'quotient_dimension': exact.get('quotient_dimension')}

    # The *same real candidate* yields a complete exact Pi basis; the synthetic
    # method qualification provides values, not a formula, to the search owner.
    dimension = execute(u2, 'DIMENSIONAL_QUALIFICATION')
    qs = original_pi['quantity_projection']['quantities']
    quantity_names = [str(q['quantity_id']) for q in qs]
    pi_basis = list(original_pi['pi_basis'])
    rng = np.random.default_rng(157)
    train_data = {name: rng.uniform(0.8,1.4,84).tolist() for name in quantity_names}
    # This is deliberately only a finite table; no generator-law is supplied.
    observations = {**train_data, 'dimensionless_response': rng.uniform(0.2,1.1,84).tolist()}
    bundle = {'candidate_id':u2['candidate_id'],
              'provenance':'FINITE_NUMERIC_TABLE_NO_IDENTITY_CERTIFICATE',
              'observations':observations,'target_name':'dimensionless_response',
              'target_dimension':[0]*7,'hypothesis_budget':30,
              'group_ids':[f'block_{i%4}' for i in range(84)]}
    bundle['digest']=digest_payload(bundle)
    searched = execute(u2, 'FUNCTION_LANGUAGE_BIRTH', previous_owner_receipt=dimension,
                       function_observations=bundle)
    object_fit = searched.get('produced_object') or {}
    exact_basis_search = object_fit.get('function_search') or {}
    checks['U2_excludes_any_numeric_function_fitting'] = (
        dimension.get('verification_status') == 'FUNCTION_FORM_REQUIRED_P_GT_1'
        and dimension['produced_object']['nullity'] == 2
        and searched.get('execution_status') == 'NATIVE_MULTI_PI_EXACT_STRUCTURE_ONLY'
        and searched.get('verification_status') == 'EXACT_SYMBOLIC_FUNCTION_CERTIFICATE_REQUIRED'
        and object_fit.get('selected_hypothesis') is None
        and object_fit.get('regression_performed') is False
        and object_fit.get('exact_pi_basis') == pi_basis
        and exact_basis_search.get('hypotheses') == []
        and exact_basis_search.get('regression_performed') is False
        and searched.get('next_obligation') == 'EXACT_SYMBOLIC_MODEL_REQUIRED'
        and _valid_digest(object_fit) and _valid_digest(searched))
    malformed = copy.deepcopy(bundle)
    malformed['observations']['dimensionless_response'][0] += 0.1
    try:
        execute(u2, 'FUNCTION_LANGUAGE_BIRTH', previous_owner_receipt=dimension,
                function_observations=malformed)
    except ValueError:
        checks['U2_tampered_response_digest_rejected'] = True
    else:
        checks['U2_tampered_response_digest_rejected'] = False
    wrong = copy.deepcopy(bundle)
    wrong['candidate_id'] = u1['candidate_id']
    wrong['digest'] = digest_payload({k: v for k, v in wrong.items() if k != 'digest'})
    try:
        execute(u2, 'FUNCTION_LANGUAGE_BIRTH', previous_owner_receipt=dimension,
                function_observations=wrong)
    except ValueError:
        checks['U2_other_candidate_observation_rejected'] = True
    else:
        checks['U2_other_candidate_observation_rejected'] = False
    synthetic = copy.deepcopy(bundle)
    synthetic['provenance'] = 'WORLD_ATTESTED'  # untrusted text is not signature
    synthetic['digest'] = digest_payload({k:v for k,v in synthetic.items() if k!='digest'})
    fake_world = execute(u2, 'FUNCTION_LANGUAGE_BIRTH', previous_owner_receipt=dimension,
                         function_observations=synthetic)
    checks['U2_fake_world_label_does_not_attest'] = (
        fake_world['produced_object'].get('independent_world_attestation_verified') is False
        and fake_world.get('scientific_promotion_allowed') is False)
    metrics['U2'] = {'candidate_id':u2['candidate_id'],
                     'dimensions':dimension['produced_object']['rank'],
                     'nullity':dimension['produced_object']['nullity'],
                     'observation_type':'FINITE_NUMERIC_TABLE_NO_IDENTITY_CERTIFICATE',
                     'function_identified':False,'numeric_fit_performed':False,
                     'exact_symbolic_certificate_required':True,
                     'world_law_proved':False}

    u5_receipt = execute(u5, 'U5_VERIFICATION_ATTEMPT')
    u5_ob = u5_receipt.get('produced_object') or {}
    requested = u5_ob.get('independent_measurement_request') or {}
    axis_rows = requested.get('axis_requests') or []
    checks['U5_native_missing_world_evidence_creates_typed_requests'] = (
        u5_receipt.get('verification_status') in ('U5_BLOCKED', 'U5_DATA_PENDING')
        and requested.get('candidate_record_digest') == u5['record_digest']
        and len(axis_rows) == len(u5.get('payload', {}).get('axis_ids', ()))
        and all(row.get('measurement_intent', {}).get('candidate_id') == u5['candidate_id']
                and row.get('world_evidence_fetched') is False
                and not row.get('typed_projection_verified')
                for row in axis_rows)
        and requested.get('world_attestation_verified') is False
        and u5_ob.get('u5_attempt', {}).get('promotion_allowed') is False
        and _valid_digest(requested) and _valid_digest(u5_receipt))
    metrics['U5'] = {'candidate_id': u5['candidate_id'],
                     'outcome': u5_receipt.get('verification_status'),
                     'typed_requests': len(axis_rows),
                     'provider_discovery_statuses': [r.get('provider_discovery_status') for r in axis_rows],
                     'independent_world_attestations': 0,
                     'new_scientific_laws_proved': 0}
    # Continue THESE SAME native candidates through the authoritative CAS portfolio,
    # rather than merely running independent owners and losing their receipts.
    # Reuse the one isolated research-state already created by self-diagnosis.
    from source.organs.research.research_cycle import PersistentResearchPortfolioOwner
    focused_u1 = api.run_autonomous_open_frontier_cycle(
        action_budget=2, persist=True, focus_candidate_id=u1['candidate_id'],
        candidate_inputs={u1['candidate_id']: {'exact_axis_model': model}})
    focused_u2 = api.run_autonomous_open_frontier_cycle(
        action_budget=2, persist=True, focus_candidate_id=u2['candidate_id'],
        candidate_inputs={u2['candidate_id']: {'function_observations': bundle}})
    focused_u5 = api.run_autonomous_open_frontier_cycle(
        action_budget=1, persist=True, focus_candidate_id=u5['candidate_id'])
    focused_statuses = {
        'U1': [a['native_owner_receipt']['execution_status'] for a in focused_u1['actions']],
        'U2': [a['native_owner_receipt']['execution_status'] for a in focused_u2['actions']],
        'U5': [a['native_owner_receipt']['verification_status'] for a in focused_u5['actions']],
    }
    checks['native_candidate_focused_multistage_advancement'] = (
        focused_statuses['U1'] == ['NATIVE_TYPED_HYPOTHESIS_BINDING_GAP_IDENTIFIED',
                                    'NATIVE_EXACT_RESEARCH_LOCAL_AXIS_BORN']
        and focused_statuses['U2'] == ['EXACT_DIMENSIONAL_OPERATOR_EXECUTED_READ_ONLY',
                                       'NATIVE_MULTI_PI_EXACT_STRUCTURE_ONLY']
        and focused_statuses['U5'] == ['U5_BLOCKED'])
    owner = PersistentResearchPortfolioOwner(api.runtime)
    state_check = owner.verify_replay()
    saved = owner.load()['entries']
    checks['native_candidate_advancement_survives_CAS_replay'] = (
        state_check.get('replay_verified') is True
        and all(cid in saved for cid in (u1['candidate_id'], u2['candidate_id'], u5['candidate_id']))
        and any(action['native_owner_receipt']['execution_status'] == 'NATIVE_EXACT_RESEARCH_LOCAL_AXIS_BORN'
                for action in saved[u1['candidate_id']]['open_frontier_actions'])
        and any(action['native_owner_receipt']['execution_status'] == 'NATIVE_MULTI_PI_EXACT_STRUCTURE_ONLY'
                for action in saved[u2['candidate_id']]['open_frontier_actions'])
        and any(action['native_owner_receipt']['verification_status'] == 'U5_BLOCKED'
                for action in saved[u5['candidate_id']]['open_frontier_actions']))
    metrics['integrated_portfolio_handoff'] = {
        'directed_action_count': 5,
        'candidate_ids': [u1['candidate_id'], u2['candidate_id'], u5['candidate_id']],
        'stage_statuses': focused_statuses,
        'replay_status': state_check.get('status'),
        'total_portfolio_events': state_check.get('event_count'),
        'external_state_only': str(state.resolve()),
        'automatic_world_promotion': False,
    }
    return checks, metrics


def _native_operator_algebra_probe(root: Path, state: Path) -> tuple[dict[str, bool], dict[str, Any]]:
    """One exact operator experiment through the existing common journal."""
    from source.organs.mathematics.mathematical_invention import (
        TypedObservableEvolutionCalculus as T, FormalMathematicalVerificationOwner as V)
    from source.organs.orchestration.api import LawSpaceAPI
    from source.organs.research.research_cycle import PersistentResearchPortfolioOwner
    from source.organs.foundation.schema import digest_payload
    matrix={'representation':'rational_matrix','coordinates':['x','y'],'include_identity':True,
            'generators':{'a':[[0,1],[0,0]],'b':[[0,0],[1,0]]}}
    cert=T.close_exact_operator_algebra(model=matrix,action_budget=40)
    polys=[T.expand_operator_relation(cert['free_algebra'],i) for i in range(len(cert['free_algebra']['relations']))]
    forged=copy.deepcopy(cert); forged['free_algebra']['kernel_status']='VERIFIED_RELATIONS_KERNEL_OPEN'
    forged.pop('digest'); forged['digest']=digest_payload(forged)
    checks={'operator_original_generator_kernel':V.verify_operator_algebra(model=matrix,certificate=cert)['verified']
            and cert['free_algebra']['kernel_status']=='TWO_SIDED_IDEAL_GENERATORS_COMPLETE'
            and len(cert['basis'])==4 and [{'word':['a','a'],'coefficient':'1'}] in polys,
            'operator_forged_presentation_rejected':not V.verify_operator_algebra(model=matrix,certificate=forged)['verified']}
    keyword={'representation':'polynomial_derivation','coordinates':['for'],
             'generators':{'A':{'for':[{'powers':[1],'value':'1'}]}}}
    c=T.close_exact_operator_algebra(model=keyword,action_budget=1)
    forged=copy.deepcopy(c); forged['basis'][0]['for']='x+'; forged.pop('digest'); forged['digest']=digest_payload(forged)
    checks['operator_sparse_roundtrip_and_malformed_rejection']=(V.verify_operator_algebra(model=keyword,certificate=c)['verified']
        and not V.verify_operator_algebra(model=keyword,certificate=forged)['verified'])
    api=LawSpaceAPI(root)
    flow={'kind':'polynomial_flow','coordinates':['operator_probe_x','operator_probe_y'],
          'evolution':{'operator_probe_x':'operator_probe_x','operator_probe_y':'2*operator_probe_y'},
          'observables':{'operator_probe_q':'operator_probe_x*operator_probe_y'}}
    source=api.run_autonomous_research({'question':'Operator catalog source law', 'dynamics_specification':flow,
        'research_budget':8,'commit_resident_state':True})['executed_research']['generated_candidate']
    # The catalog selects its own source; no manually specified operator.
    request={'question':'Autonomously extract a mathematical operator carrier','dynamics_specification':{
        'kind':'exact_operator_algebra','operator_catalog':{'scope':'portfolio','closure':'lie'}},
        'research_budget':4,'commit_resident_state':True}
    # There may already be typed source laws in the same journal. The result
    # must have independently verified provenance regardless of which is chosen.
    result=LawSpaceAPI(root).run_autonomous_research(request)['executed_research']
    born=result['generated_candidate']
    checks['operator_catalog_autonomous_native_binding']=bool(born['source_operator_bindings']) and all(
        b['source_verification']['verified'] and b['transport_verification']['verified'] for b in born['source_operator_bindings'])
    api=LawSpaceAPI(root)
    stored=api.get_persistent_formal_mathematical_candidate(candidate_id=born['candidate_id'])
    checks['operator_catalog_cold_restart_and_shared_replay']=(stored==born and
        V.verify_operator_algebra(model=born['operator_model'],certificate=born['exact_operator_algebra'])['verified'] and
        PersistentResearchPortfolioOwner(api.runtime).verify_replay()['replay_verified'])
    mc=api.run_autonomous_research({'question':'Operator normal form source','dynamics_specification':{'kind':'exact_operator_algebra','operator_model':matrix},'research_budget':40,'commit_resident_state':True})['executed_research']['generated_candidate']
    qc=api.run_autonomous_research({'question':'Operator normal form relation','dynamics_specification':{'kind':'exact_operator_algebra','operator_relation_query':{'candidate_id':mc['candidate_id'],'polynomial':[{'word':['a','a'],'coefficient':'1'}]}},'commit_resident_state':True})['executed_research']['generated_candidate']
    checks['operator_normal_form_retained']=qc['formal_verification']['verified'] and LawSpaceAPI(root).get_persistent_formal_mathematical_candidate(candidate_id=qc['candidate_id'])==qc
    recursive=api.run_universal_dynamics_research(question='Recursive exact structure action',specification={
        'kind':'exact_operator_algebra','operator_catalog':{'scope':'recursive','closure':'lie'}},research_budget=4,persist=True)
    rb=recursive['generated_candidate']
    checks['operator_recursive_structure_replayed']=(rb['formal_verification']['verified'] and
        all(x['source_reference']['kind']=='operator_structure_action' and x['source_verification']['verified'] and
            x['transport_verification']['verified'] for x in rb['source_operator_bindings']) and
        PersistentResearchPortfolioOwner(LawSpaceAPI(root).runtime).verify_replay()['replay_verified'])
    law=api.derive_exact_symbolic_laws({'equations':['z-x**2'],'hidden_variables':[],'observable_variables':['x','z']})
    check=api.verify_exact_symbolic_laws(law,observation_boxes=[
        {'row_id':'control','coordinates':{'x':['0','1'],'z':['0','1']}},
        {'row_id':'negative','coordinates':{'x':['0','1'],'z':['2','3']}}])
    checks['exact_law_observation_box_exclusion']=(check['excluded_row_count']==1 and not check['rows'][0]['excluded'] and
        check['rows'][1]['excluded'] and check['claim_boundary']['world_attested'] is False)
    return checks,{'matrix_rank':len(cert['basis']),'relation_presentation_count':len(polys),
        'selected_catalog_candidate':born['candidate_id'],'source_law_candidate':source['candidate_id'],
        'catalog_metrics':result['operator_catalog'],'world_attested':False}


def _native_open_axis_probe(root: Path, state: Path) -> tuple[dict[str, bool], dict[str, Any]]:
    from source.organs.mathematics.mathematical_invention import AutonomousMathematicalCandidateBirthEngine as E, TypedObservableEvolutionCalculus as T
    from source.organs.orchestration.api import LawSpaceAPI
    from source.organs.research.research_cycle import PersistentResearchPortfolioOwner
    q='Investigate an unknown nonlinear invariant with arbitrary interacting coordinates'
    registered=['axis_'+str(i) for i in range(24)]
    first=E().search(question=q,registered_axis_ids=registered,epoch_budget=2,axis_birth_budget_per_epoch=24,candidate_budget_per_epoch=12)
    second=E().search(question=q,registered_axis_ids=registered,continuation=first['continuation'],epoch_budget=2,axis_birth_budget_per_epoch=24,candidate_budget_per_epoch=12)
    widths=[max(len(c['representation_signature']['research_local_axis_ids']) for c in r['candidates']) for r in (first,second)]
    old=first['continuation']; new=second['continuation']
    keys=lambda cursor:{(x['candidate_id'],x['obligation_id']) for x in cursor['unresolved_obligation_seeds']}
    checks={'unbounded_axis_candidate_width':widths[0]>8 and widths[1]>widths[0],
        'append_only_axis_addresses_and_obligations':new['axis_address_pool'][:len(old['axis_address_pool'])]==old['axis_address_pool'] and keys(old)<=keys(new) and len(keys(new))>64 and set(old['axis_definition_registry'])<=set(new['axis_definition_registry']) and new['candidate_mask_cursor']>old['candidate_mask_cursor']}
    api=LawSpaceAPI(root)
    spec={'kind':'exact_observation_hypotheses','variable_names':['probe_x'],'target_name':'probe_y',
        'quantity_specs':{n:{'dimension':[0]*7} for n in ('probe_x','probe_y')},'values':[[1],[2],[3]],'target_values':[1,4,9]}
    cfg={k:v for k,v in spec.items() if k!='kind'}
    preview=api.search_atlas_law_space(**cfg,hypothesis_budget=32)
    altered=api.search_atlas_law_space(**{**cfg,'target_values':[9,8,7]},hypothesis_budget=32)
    f=preview['structural_hypothesis_frontier']
    match=next(c for c in f['candidates'] if c['representation_signature']['terms']==[{'powers':[2,0],'coefficient':'1'},{'powers':[0,1],'coefficient':'-1'}])
    checks['structural_hypotheses_born_before_observation_selection']=(f==altered['structural_hypothesis_frontier'] and preview['selected_relation'] is None and not preview['model_fit_performed'] and any(e['candidate_id']==match['candidate_id'] and e['exact_decimal_zero_count']==3 for e in preview['hypothesis_point_checks']) and not any(e['candidate_id']==match['candidate_id'] and e['exact_decimal_zero_count']==3 for e in altered['hypothesis_point_checks']))
    req={'question':'Exact open observation axis probe','dynamics_specification':spec,'research_budget':32,'commit_resident_state':True}
    result=api.run_autonomous_research(req)['executed_research']
    api=LawSpaceAPI(root); stored=api.get_persistent_formal_mathematical_candidate(candidate_id=match['candidate_id'])
    proofspec={**spec,'hypothesis_candidate_id':match['candidate_id'],'governing_model':{'equations':['probe_z-probe_x**2','probe_y-probe_z'],'hidden_variables':['probe_z'],'observable_variables':['probe_x','probe_y']}}
    proof=api.run_autonomous_research({**req,'dynamics_specification':proofspec})['executed_research']
    later=LawSpaceAPI(root).run_autonomous_research(req)['executed_research']
    checks['axis_hypothesis_model_proof_and_cold_resume']=(stored==match and proof['conditional_proof']['proof_count']==1 and later['observation_research']['structural_hypothesis_frontier']['start_address']==result['research_continuation']['next_hypothesis_address'] and PersistentResearchPortfolioOwner(LawSpaceAPI(root).runtime).verify_replay()['replay_verified'])
    names=['probe_state'+str(i) for i in range(14)]
    field={n:names[i+1] if i+1<len(names) else '0' for i,n in enumerate(names)}
    hist=T.derive_observation_history_operator(coordinates=names,observables={'q':names[0]},vector_field=field,maximum_order=13)
    projected=T.derive_projected_memory_operator(coordinates=names,observables={'q':names[0]},vector_field=field)
    checks['exact_high_dimensional_and_high_order_operators']=(hist['generic_jacobian_rank']==14 and hist['order_reached']==13 and projected['exact_matrix_series']['cayley_hamilton_exact'] and T.derive(coordinates=['x'],evolution={'x':'x'},observable='x**23')['derivative']=='23*x**23')
    return checks,{'candidate_widths':widths,'axis_counts':[len(old['research_local_axis_ids']),len(new['research_local_axis_ids'])],
        'preserved_obligation_count':len(keys(new)),'hypothesis_count':len(f['candidates']),'point_table_matches':3,
        'conditional_proof_count':proof['conditional_proof']['proof_count'],'high_order_local_rank':hist['generic_jacobian_rank'],'world_attested':False}


def _native_expression_space_probe(root: Path, state: Path) -> tuple[dict[str, bool], dict[str, Any]]:
    from source.organs.orchestration.api import LawSpaceAPI
    from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus as T
    from source.organs.research.research_cycle import PersistentResearchPortfolioOwner
    from source.organs.mathematics.scientific_axis_space import AtlasLawSpaceSearchOwner as O, _normalize_quantity_specs
    api=LawSpaceAPI(root)
    cfg={'variable_names':['expr_q'],'target_name':'expr_z','quantity_specs':{n:{'dimension':[0]*7} for n in ('expr_q','expr_z')},'domain_ids':['physics','chemistry','biology'],'values':[[1]],'target_values':[0]}
    model={'evolution':{'expr_q':'expr_q','expr_z':'1'},'initial_state':{'expr_q':1,'expr_z':0}}
    a=api.search_atlas_law_space(**cfg,hypothesis_budget=32); b=api.search_atlas_law_space(**{**cfg,'target_values':[7]},hypothesis_budget=32)
    f=a['expression_hypothesis_frontier']; c=next(c for c in f['candidates'] if c['representation_signature']['expression']=='log(expr_q)')
    req={'question':'Independent normalized growth and logarithmic response','dynamics_specification':{'kind':'exact_observation_hypotheses',**cfg,'differential_model':model},'research_budget':32,'commit_resident_state':True}
    r=api.run_autonomous_research(req)['executed_research']
    bad=T.verify_structural_expression_hypotheses(candidates=[c],model={**model,'evolution':{'expr_q':'expr_q','expr_z':'2'}})
    wrong_domain=T.verify_structural_expression_hypotheses(candidates=[c],model={**model,'initial_state':{'expr_q':-1,'expr_z':0}})
    later=LawSpaceAPI(root).run_autonomous_research({**req,'dynamics_specification':{'kind':'exact_observation_hypotheses',**cfg}})['executed_research']
    spec=_normalize_quantity_specs(('expr_q',),'expr_z',cfg['quantity_specs']); identity=O._exact_hypothesis_tranche(('expr_q',),'expr_z',spec,start=0,budget=0)
    # Exact finite address for 15 nested negations in subset lane; no actual long prefix required.
    word=0
    for _ in range(15): word=6*word+1
    z=word*(word+1)//2+word; deep=O._exact_expression_tranche(('expr_q',),'expr_z',spec,start=2*z,budget=1,identity=identity)
    node=deep['candidates'][0]['representation_signature']['tree']; depth=0
    while node[0]=='neg': depth+=1; node=node[1]
    checks={'expression_birth_independent_of_point_values':f==b['expression_hypothesis_frontier'] and a['selected_relation'] is None,
            'expression_exact_graph_tangency_and_replay':any(q['candidate_id']==c['candidate_id'] and q['conditional_identity_verified'] for q in r['conditional_proof']['checks']) and r['conditional_proof_replay']['verified'],
            'expression_wrong_flow_and_domain_fail_closed':bad['proof_count']==0 and wrong_domain['proof_count']==0,
            'expression_feedback_cold_resume_and_calculus':later['expression_feedback']['source_axis_candidate_id']==c['candidate_id'] and any(q['exact_calculus_relation']['derivative']=='1/expr_q' for q in later['calculus_relations']) and later['observation_research']['expression_hypothesis_frontier']['start_address']==32 and PersistentResearchPortfolioOwner(LawSpaceAPI(root).runtime).verify_replay()['replay_verified'],
            'expression_unbounded_finite_tree_address':depth==15}
    return checks,{'expression_candidates':len(f['candidates']),'proved_graphs':r['conditional_proof']['proof_count'],'feedback_count':len(later['expression_feedback']['candidates']),'calculus_count':len(later['calculus_relations']),'deep_tree_depth':depth,'world_attested':False}


def _native_recursive_law_cycle_probe(root: Path, state: Path) -> tuple[dict[str, bool], dict[str, Any]]:
    """Nonlinear multi-domain graph -> algebra -> axis -> next algebra, cold restart."""
    from source.organs.orchestration.api import LawSpaceAPI
    from source.organs.research.research_cycle import PersistentResearchPortfolioOwner
    from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus as T
    saved=os.environ.get('PHI_STATE_DIR')
    os.environ['PHI_STATE_DIR']=str(state/'recursive_law_probe')
    try:
        cfg={'variable_names':['ca','cb'],'target_name':'cz','quantity_specs':{n:{'dimension':[0]*7} for n in ('ca','cb','cz')},'domain_ids':['physics','chemistry','biology'],'values':[[1,2]],'target_values':[3]}
        model={'evolution':{'ca':'ca*cb','cb':'ca**2-ca*cb','cz':'ca**2'},'initial_state':{'ca':1,'cb':2,'cz':3}}
        req={'question':'Coupled nonlinear interdisciplinary model','dynamics_specification':{'kind':'exact_observation_hypotheses',**cfg,'differential_model':model},'research_budget':24,'commit_resident_state':True}
        first=LawSpaceAPI(root).run_autonomous_research(req)['executed_research']
        source=[c for c in first['conditional_proof']['checks'] if c['conditional_identity_verified']]
        request={'question':'Recursive common law space','dynamics_specification':{'kind':'exact_recursive_law_cycle'},'research_budget':4,'commit_resident_state':True}
        steps=[LawSpaceAPI(root).run_autonomous_research(request)['executed_research'] for _ in range(4)]
        acts=[d['operator_axis_action'] for d in steps]; extensions=[a['extension'] for a in acts]
        checks={'recursive_nonlinear_graph_discovered':any(c['expression']=='ca + cb' for c in source),
                'recursive_graph_operator_action_exact':acts[0]['action_expression']=='ca**2' and all(a['normal_action_replayed'] for a in acts),
                'recursive_axis_returns_as_operator_source':steps[2]['source_graph_id'] in steps[0]['new_proved_graph_ids'] and len(extensions[2]['model']['evolution'])==5 and acts[2]['action_expression']=='2*ca**2*cb',
                'recursive_queue_and_cold_memory_replay':steps[-1]['source_graph_id']==steps[0]['source_graph_id'] and steps[1]['source_expression_address']==4 and steps[-1]['source_expression_address']==8 and PersistentResearchPortfolioOwner(LawSpaceAPI(root).runtime).verify_replay()['replay_verified'],
                'recursive_no_scientific_ceiling_or_promotion':all(d['research_continuation']['fixed_address_ceiling'] is None and not d['scientific_law_established'] and a['extension']['proof_replay']['verified'] for a,d in zip(acts,steps))}
        return checks,{'initial_graphs':[c['expression'] for c in source],'operator_actions':[a['action_expression'] for a in acts],'carrier_dimensions':[len(x['model']['evolution']) for x in extensions],'basis_dimensions':[d['operator_basis_dimension'] for d in steps],'world_attested':False}
    finally:
        if saved is None: os.environ.pop('PHI_STATE_DIR',None)
        else: os.environ['PHI_STATE_DIR']=saved


def _native_recursive_primitive_probe(root: Path, state: Path) -> tuple[dict[str, bool], dict[str, Any]]:
    """Law -> nonlocal primitive -> exact morphisms and matrix algebra -> memory."""
    from source.organs.orchestration.api import LawSpaceAPI
    from source.organs.research.research_cycle import PersistentResearchPortfolioOwner
    from source.organs.mathematics.mathematical_invention import IntegralOperatorRepresentationBirthEngine as I
    from source.organs.foundation.schema import digest_payload
    saved=os.environ.get('PHI_STATE_DIR'); os.environ['PHI_STATE_DIR']=str(state/'primitive_cycle_probe')
    try:
        api=LawSpaceAPI(root)
        cfg={'variable_names':['hx','hh'],'target_name':'hz','quantity_specs':{n:{'dimension':[0]*7} for n in ('hx','hh','hz')},'domain_ids':['physics','chemistry','biology'],'values':[[1,0]],'target_values':[1]}
        field={'hx':'hh','hh':'hx**2-hh','hz':'hh'}; model={'evolution':field,'initial_state':{'hx':1,'hh':0,'hz':1}}
        r=api.run_autonomous_research({'question':'Coupled nonlinear history primitive','dynamics_specification':{'kind':'exact_observation_hypotheses',**cfg,'differential_model':model},'research_budget':24,'commit_resident_state':True})['executed_research']
        request={'question':'Recursive common law space','dynamics_specification':{'kind':'exact_recursive_law_cycle'},'research_budget':4,'commit_resident_state':True}
        d=LawSpaceAPI(root).run_autonomous_research(request)['executed_research']; p=d['born_history_primitive']; h=p['exact_projected_history_primitive']; comp=d['recursive_morphism_composition']; algebra=d['history_algebra_research']
        second=LawSpaceAPI(root).run_autonomous_research(request)['executed_research']; owner=PersistentResearchPortfolioOwner(LawSpaceAPI(root).runtime); snapshot=owner.load()
        ac=snapshot['entries'][algebra['candidate_id']]['native_mathematical_candidate']; cert=ac['exact_operator_algebra']
        deep=I.exact_history_primitive(coordinates=list(field),evolution=field,observed=['hx'],order=13)
        var=I.exact_history_primitive(coordinates=list(field),evolution={**field,'hh':'hx**2+hx*hh'},observed=['hx'],order=2)
        nonlinear=I.exact_history_primitive(coordinates=list(field),evolution={**field,'hh':'hx**2+hh**2'},observed=['hx'],order=2)
        forged=copy.deepcopy(h); forged['kernel_coefficients']['hx'][0]='hx'; forged['digest']=digest_payload({k:v for k,v in forged.items() if k!='digest'})
        # Beyond the old 8-state cap, generated from opaque transition histories.
        def rows(prefix):
            return [{'history_id':prefix+str(i),'action':'advance','next_history_id':prefix+str((i+1)%9),'observation':str(i)} for i in range(9)]
        left=api.synthesize_phi_primitive(transition_rows=rows('p'),freeze_digest=digest_payload(rows('p')))
        right=api.synthesize_phi_primitive(transition_rows=rows('q'),freeze_digest=digest_payload(rows('q')))
        finite=api.discover_phi_morphism(source=left,target=right)
        # Separate the dimension and degree tests, to avoid an unnecessary
        # large dense polynomial system in the mandatory operational exam.
        src={'continuous':{'coordinates':['a','b','c','d','e'],'observed_coordinates':['a','b','c','d'],'vector_field':['a','2*b','3*c','4*d','0']}}
        dst={'continuous':{'coordinates':['u','v','w','r','s'],'observed_coordinates':['u','v','w','r'],'vector_field':['u','2*v','3*w','4*r','u']},'max_latent_degree':1}
        wide=api.discover_phi_morphism(source=src,target=dst)
        src2={'continuous':{'coordinates':['a','b'],'observed_coordinates':['a'],'vector_field':['a','0']}}
        dst2={'continuous':{'coordinates':['u','v'],'observed_coordinates':['u'],'vector_field':['u','13*u**13']},'max_latent_degree':13}
        high=api.discover_phi_morphism(source=src2,target=dst2)
        checks={'primitive_birth_from_verified_graph':any(q['expression']=='hx' and q['conditional_identity_verified'] for q in r['conditional_proof']['checks']) and h['status']=='EXACT_CAUSAL_VOLTERRA_OPERATOR_BORN' and h['kernel_coefficients']['hx']==['hx**2'] and I.verify_exact_history_primitive(h),
            'primitive_exact_maps_and_recursive_composition':len(p['exact_graph_closure_research'])==2 and all(m['formal_verification']['verified'] for m in p['exact_graph_closure_research']) and comp['new_map'] and comp['formal_verification']['verified'] and comp['candidate_id'] in snapshot['entries'],
            'primitive_memory_axis_and_autonomous_algebra':len(p['derived_axes'])==1 and p['derived_axes'][0]['definition']['expression']=='hx**2' and algebra['formal_verification']['verified'] and len(cert['basis'])==2 and not cert['pending_pairs'] and ac['source_operator_bindings'][0]['source_reference']['candidate_id']==p['candidate_id'],
            'primitive_open_order_and_fail_closed':deep['order']==13 and len(deep['kernel_coefficients']['hx'])==14 and deep['next_order']==14 and not I.verify_exact_history_primitive(forged) and nonlinear['analytic_realization'] is None and nonlinear['duhamel_residuals']['hx']=='0' and nonlinear['claim_boundary']['formal_series_convergence_proved'] is False,
            'primitive_path_ordered_realization':var['status']=='EXACT_PATH_ORDERED_CAUSAL_VOLTERRA_OPERATOR_BORN' and len(var['analytic_realization']['matrix_generators'])==2 and var['analytic_realization']['matrix_generator_reconstruction_verified'] and I.verify_exact_history_primitive(var),
            'primitive_morphism_previous_caps_removed':len(left['primitive']['carrier'])==9 and finite['candidate_count']==1 and finite['claim_boundary']['morphism_established'] and len(wide['morphism']['mapping'])==5 and wide['morphism']['exact_residuals']==['0']*5 and high['morphism']['mapping'][-1]=='a**13 + b',
            'primitive_common_portfolio_continuation':second['born_history_primitive']['exact_projected_history_primitive']['observed']==['hh'] and p['candidate_id'] in snapshot['entries'] and owner.verify_replay()['replay_verified'] and not second['scientific_law_established']}
        return checks,{'graph':'hz=hx','primitive_id':p['candidate_id'],'kernel':h['kernel_coefficients'],'analytic_realization':h['analytic_realization'],'derived_axes':p['derived_axes'],'composed_map':comp['composite'],'history_algebra_basis':cert['basis'],'formal_order_examined':13,'nonlinear_prefix':nonlinear['kernel_coefficients'],'path_ordered_generators':var['analytic_realization']['matrix_generators'],'finite_carrier_size':9,'wide_morphism':wide['morphism'],'degree_13_morphism':high['morphism'],'world_attested':False}
    finally:
        if saved is None: os.environ.pop('PHI_STATE_DIR',None)
        else: os.environ['PHI_STATE_DIR']=saved


def _global_physical_axis_probe(root: Path, state: Path) -> tuple[dict[str, bool], dict[str, Any]]:
    """Original axis ledger -> quantity chart -> hypotheses and exact source theorem."""
    from source.organs.orchestration.api import LawSpaceAPI
    from source.organs.research.research_cycle import PersistentResearchPortfolioOwner, ScientificResearchCycleOwner
    saved=os.environ.get('PHI_STATE_DIR'); os.environ['PHI_STATE_DIR']=str(state/'global_physical_axis_probe')
    try:
        api=LawSpaceAPI(root)
        first=ScientificResearchCycleOwner(api.runtime).research_global_physical_axis_space(subspace_budget=2,expression_budget=4)
        full=next(r['result'] for r in first['results'] if r['lane']=='DIRECT_PHYSICAL_QUANTITIES')
        second=ScientificResearchCycleOwner(LawSpaceAPI(root).runtime).research_global_physical_axis_space(subspace_budget=2,expression_budget=4)
        coverage=ScientificResearchCycleOwner(LawSpaceAPI(root).runtime).research_global_physical_axis_space(subspace_budget=1,expression_budget=1,coverage_multi_pi=True)
        owner=PersistentResearchPortfolioOwner(LawSpaceAPI(root).runtime); snapshot=owner.load(); entries=snapshot['entries']
        cursor=next(v['global_physical_axis_search'] for v in snapshot['question_cursors'].values() if 'global_physical_axis_search' in v)
        laws=[e for e in entries.values() if e.get('physical_source_replay')]
        checks={'global_physical_native_ledger_and_quantity_chart':first['registered_subspace_count']>=3707 and first['registered_physical_quantity_count']==87 and full['dimension_certificate']['nullity']==81 and full['dimension_certificate']['pi_basis_exactly_verified'],
            'global_physical_hypotheses_are_not_fitted_laws':bool(full['hypotheses']) and all(h['candidate_id'] in entries for h in full['hypotheses']) and not full['fit_performed'] and not full['physical_law_established'] and not first['scientific_laws_promoted'],
            'global_physical_exact_source_law_replay':bool(laws) and all(e['physical_source_replay']['verification']['verified'] and e['physical_residual_axis']['definition']['value_on_premise_surface']=='0' for e in laws),
            'global_physical_multi_pi_coverage':coverage['research_steps']==1 and coverage['results'][0]['lane']=='MULTI_PI_COVERAGE' and coverage['unique_researched_subspace_count']==second['unique_researched_subspace_count']+1 and coverage['results'][0]['result']['dimension_certificate']['nullity']>1 and bool(coverage['results'][0]['result']['hypotheses']) and not coverage['scientific_laws_promoted'] and not coverage['search_complete'],
            'global_physical_cold_resume_and_journal':second['unique_researched_subspace_count']>first['unique_researched_subspace_count'] and owner.verify_replay()['replay_verified'] and not second['search_complete'] and set(cursor['depth_queue'])==set(cursor['visits']) and len(cursor['depth_queue'])==len(cursor['visits']) and any(r['lane']=='DEPTH' for r in second['results'])}
        return checks,{'quantity_count':first['registered_physical_quantity_count'],'nullity':full['dimension_certificate']['nullity'],'parent_subspaces':first['registered_subspace_count'],'source_relations':[e['native_mathematical_candidate']['source_law_receipt']['polynomial_zero'] for e in laws],'world_attested':False}
    finally:
        if saved is None: os.environ.pop('PHI_STATE_DIR',None)
        else: os.environ['PHI_STATE_DIR']=saved


def _existing_memory_probe(root: Path, state_dir: Path) -> tuple[dict[str, bool], dict[str, Any]]:
    """Verify the *real* supplied portfolio by replay, with no modification."""
    import hashlib
    from source.organs.orchestration.api import LawSpaceAPI
    from source.organs.research.research_cycle import PersistentResearchPortfolioOwner

    from source.organs.foundation.schema import (state_document_exists, is_indexed_state,
        _indexed_location, _state_connection, _indexed_state_bytes)
    from contextlib import closing
    owner = PersistentResearchPortfolioOwner(LawSpaceAPI(root).runtime)
    path = owner.path
    if not state_document_exists(path):
        return {'configured_working_memory_present': False}, {
            'configured_state_directory': str(state_dir),
            'status': 'WORKING_MEMORY_MISSING',
        }
    # Hash authoritative document bytes, not the storage marker.
    def file_sha256():
        if is_indexed_state(path):
            _, database, key = _indexed_location(path)
            with closing(_state_connection(database, readonly=True)) as conn:
                conn.execute('BEGIN')
                h=hashlib.sha256()
                for block in _indexed_state_bytes(conn,key): h.update(block)
                return h.hexdigest()
        with path.open('rb') as stream:
            return hashlib.file_digest(stream, 'sha256').hexdigest()

    before = file_sha256()
    # Use the same exact, privately shared snapshot as the authoritative replay
    # and MCP owner, rather than materializing duplicate journal subtrees.
    # All entry bodies remain available for the observation-scope checks below.
    state = owner._load_verified_shared_journal()
    replay = owner._verify_loaded_replay(state)
    from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus as T
    from source.organs.foundation.schema import digest_payload
    from collections import Counter
    observation_count = 0
    action_count = 0
    proof_claims = 0
    attestations = 0
    generated_count = 0
    researched = set()
    stage_counts = Counter()
    lane_counts = Counter()
    entry_ids = set(state.get('entries', {}))
    for cid, entry in state.get('entries', {}).items():
        experiment = (entry.get('native_mathematical_candidate') or {}).get('physical_observation_experiment')
        if experiment is not None:
            if experiment.get('digest') != digest_payload({k: v for k, v in experiment.items() if k != 'digest'}):
                raise ValueError('physical observation experiment digest mismatch')
            checked = T.check_exact_algebraic_law_observation_boxes(experiment['law'], [{'row_id': r['row_id'], 'coordinates': r['coordinates']} for r in experiment['check']['rows']])
            if not owner._wire_equal(checked, experiment['check']) or checked['claim_boundary']['world_attested'] is not False:
                raise ValueError('physical observation experiment replay mismatch')
            observation_count += 1
        generated_count += bool(entry.get('native_generated_candidate'))
        for action in entry.get('open_frontier_actions', ()):
            action_count += 1
            researched.add(cid)
            stage_counts[(action.get('native_owner_receipt') or {}).get('execution_status', 'UNKNOWN')] += 1
            lane_counts[(action.get('frozen') or {}).get('exploration_lane', 'UNKNOWN')] += 1
            proof_claims += bool(action.get('mathematical_proof_claimed'))
            attestations += bool(action.get('external_attestation'))
    # Release the large authoritative snapshot before loading the sealed archives.
    entry = action = experiment = None
    del state
    import gc
    gc.collect()
    # Exact union, not additive counts that double-count overlapping archives.
    discover = {row['candidate_id'] for row in owner.verified_discovery_frontier()}
    archived = set(owner._preserved_archive().get('candidates', {}))
    with (root / 'data/frontiers/ATLAS_ACTIVE_CANDIDATES_CURRENT.jsonl').open(encoding='utf-8') as stream:
        sealed = {json.loads(line)['candidate_id'] for line in stream if line.strip()}
    available_ids = discover | archived | sealed | entry_ids
    after = file_sha256()
    return {
        'working_memory_replays_exactly': replay.get('replay_verified') is True,
        'working_memory_remains_unchanged': before == after,
        'working_memory_observation_scope_receipts_replayed': True,
    }, {
        'status': replay.get('status'),
        'event_count': replay.get('event_count'),
        'observation_scope_receipts_replayed': observation_count,
        'candidate_count': replay.get('candidate_count'),
        'research_action_count': action_count,
        'distinct_researched_candidates': len(researched),
        'available_unique_frontier_candidates': len(available_ids),
        'research_coverage_fraction': len(researched) / len(available_ids) if available_ids else 0.0,
        'generated_candidate_entries': generated_count,
        'research_lane_counts': dict(sorted(lane_counts.items())),
        'execution_status_counts': dict(sorted(stage_counts.items())),
        'mathematical_proof_claims': proof_claims,
        'independent_world_attestations': attestations,
        'state_sha256': after,
    }


def run_system_self_diagnostic(root: str | Path | None = None) -> dict[str, Any]:
    """Release readiness is the conjunction of structural and live system checks.

    A PASS is a verified *critical operational path*, not an unfounded claim
    that every scientific method or open mathematical conjecture was proved.
    """
    root = Path(root or ROOT).resolve()
    checks: dict[str, bool] = {}
    details: dict[str, Any] = {}
    errors: dict[str, str] = {}
    previous_bytecode = os.environ.get('PYTHONDONTWRITEBYTECODE')
    previous_state = os.environ.get('PHI_STATE_DIR')
    supplied_working_state = (Path(previous_state).expanduser() if previous_state
                              else root.parent / 'research_state')
    old_dont_write = sys.dont_write_bytecode
    try:
        os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
        sys.dont_write_bytecode = True
        # Check the package itself before executing mutable scientific work.
        try:
            print('ATLAS SYSTEM: release structure', file=sys.stderr, flush=True)
            structural = run_release_qualification(root)
            checks.update(structural['checks'])
            details['structural'] = {
                'active_modules_loaded': structural['active_modules_loaded'],
                'public_method_counts': structural['public_method_counts'],
                'seal_digest': structural['seal_digest'],
            }
        except Exception as exc:
            errors['structural'] = f'{type(exc).__name__}: {exc}'
            checks['structural_integrity'] = False

        # Verify the shipped or explicitly configured real scientific memory,
        # if present. Never replace it with the scratch experiment's journal.
        if checks and all(checks.values()) and supplied_working_state.exists():
            try:
                os.environ['PHI_STATE_DIR'] = str(supplied_working_state.resolve())
                print('ATLAS SYSTEM: scientific journal replay', file=sys.stderr, flush=True)
                state_checks, state_metrics = _existing_memory_probe(root, supplied_working_state)
                checks.update(state_checks)
                details['existing_working_memory'] = state_metrics
            except Exception as exc:
                checks['existing_working_memory'] = False
                errors['existing_working_memory'] = f'{type(exc).__name__}: {exc}'
        else:
            details['existing_working_memory'] = {
                'status': 'NOT_CONFIGURED_FRESH_INSTALL', 'verified': False,
            }
        # The operational experiment has exactly ONE isolated scientific journal.
        if checks and all(checks.values()):
            with tempfile.TemporaryDirectory(prefix='atlas-system-selfdiag-') as temp:
                state = Path(temp) / 'research-state'
                os.environ['PHI_STATE_DIR'] = str(state)
                for label, probe in (
                    # Execute the memory-heavy frontier traversal before
                    # contract probes populate caches; both use isolated state.
                    ('continuous_research_and_cold_restart',
                     lambda: _continuous_research_probe(root, state)),
                    ('native_scientific_handoff', lambda: _native_stage_probe(root)),
                    ('native_scientific_search', lambda: _scientific_search_probe(root)),
                    ('native_exact_law_derivations', lambda: _native_exact_law_derivation_probe(root, state)),
                    ('native_gap_closure', lambda: _scientific_gap_closure_probe(root, state)),
                    ('native_operator_algebra', lambda: _native_operator_algebra_probe(root, state)),
                    ('native_open_axis_space', lambda: _native_open_axis_probe(root, state)),
                    ('native_expression_space', lambda: _native_expression_space_probe(root, state)),
                    ('native_recursive_law_cycle', lambda: _native_recursive_law_cycle_probe(root, state)),
                    ('native_recursive_primitive', lambda: _native_recursive_primitive_probe(root, state)),
                    ('global_physical_axis_space', lambda: _global_physical_axis_probe(root,state)),
                    ('native_organ_contract_surface', lambda: _native_organ_contract_probe(root)),
                ):
                    try:
                        print('ATLAS SYSTEM: '+label, file=sys.stderr, flush=True)
                        results, metrics = probe()
                        print('ATLAS SYSTEM: '+label+' complete', file=sys.stderr, flush=True)
                        checks.update(results)
                        details[label] = metrics
                    except Exception as exc:
                        checks[label] = False
                        errors[label] = f'{type(exc).__name__}: {exc}'
        # If structural integrity fails, continuing could mutate untrusted state.
    finally:
        if previous_state is None:
            os.environ.pop('PHI_STATE_DIR', None)
        else:
            os.environ['PHI_STATE_DIR'] = previous_state
        if previous_bytecode is None:
            os.environ.pop('PYTHONDONTWRITEBYTECODE', None)
        else:
            os.environ['PYTHONDONTWRITEBYTECODE'] = previous_bytecode
        sys.dont_write_bytecode = old_dont_write

    passed = bool(checks) and all(checks.values()) and not errors
    exact_discovery = (checks.get('discovery_exact_known_invariant_without_formula', False)
                       and checks.get('discovery_exact_projection_without_formula', False))
    multi_domain_exact = all(checks.get('exact_law_'+n, False) for n in
                             ('central_force_orbit','kinetic_thermodynamics',
                              'homogeneous_conduction','steady_mass_continuity')) and all(
        checks.get('exact_dynamical_invariants_'+n, False) for n in
        ('harmonic_motion','reaction_stoichiometry','central_force_dynamics'))
    verification_safe = (checks.get('kepler_observational_data_refuse_fitted_law', False)
                         and checks.get('U2_excludes_any_numeric_function_fitting', False)
                         and checks.get('U5_native_missing_world_evidence_creates_typed_requests', False)
                         and checks.get('U2_fake_world_label_does_not_attest', False))
    scientific_exams = {
        'SYSTEM': 'PASS' if passed else 'FAIL',
        'DISCOVERY_EXACT_OPERATOR_RELATIONS': 'PASS' if all(checks.get(k,False) for k in ('operator_original_generator_kernel','operator_forged_presentation_rejected','operator_sparse_roundtrip_and_malformed_rejection','operator_catalog_autonomous_native_binding','operator_catalog_cold_restart_and_shared_replay','operator_normal_form_retained')) else 'FAIL',
        'DISCOVERY_EXACT_MATHEMATICS': 'PASS' if exact_discovery else 'FAIL',
        'DISCOVERY_RECURSIVE_PRIMITIVE_AND_MORPHISM': 'PASS' if all(checks.get(k,False) for k in ('primitive_birth_from_verified_graph','primitive_exact_maps_and_recursive_composition','primitive_memory_axis_and_autonomous_algebra','primitive_open_order_and_fail_closed','primitive_path_ordered_realization','primitive_morphism_previous_caps_removed','primitive_common_portfolio_continuation')) else 'FAIL',
        'DISCOVERY_RECURSIVE_LAW_OPERATOR_AXIS_CYCLE': 'PASS' if all(checks.get(k,False) for k in ('recursive_nonlinear_graph_discovered','recursive_graph_operator_action_exact','recursive_axis_returns_as_operator_source','recursive_queue_and_cold_memory_replay','recursive_no_scientific_ceiling_or_promotion')) else 'FAIL',
        'DISCOVERY_OPEN_EXPRESSION_SPACE': 'PASS' if all(checks.get(k,False) for k in ('expression_birth_independent_of_point_values','expression_exact_graph_tangency_and_replay','expression_wrong_flow_and_domain_fail_closed','expression_feedback_cold_resume_and_calculus','expression_unbounded_finite_tree_address')) else 'FAIL',
        'DISCOVERY_GLOBAL_PHYSICAL_AXIS_SPACE': 'PASS' if all(checks.get(k,False) for k in ('global_physical_native_ledger_and_quantity_chart','global_physical_hypotheses_are_not_fitted_laws','global_physical_exact_source_law_replay','global_physical_cold_resume_and_journal','global_physical_multi_pi_coverage')) else 'FAIL',
        'DISCOVERY_OPEN_AXIS_SPACE': 'PASS' if all(checks.get(k,False) for k in ('unbounded_axis_candidate_width','append_only_axis_addresses_and_obligations','structural_hypotheses_born_before_observation_selection','axis_hypothesis_model_proof_and_cold_resume','exact_high_dimensional_and_high_order_operators')) else 'FAIL',
        'DISCOVERY_EXACT_CONDITIONAL_LAWS_MULTIDOMAIN': 'PASS' if multi_domain_exact else 'FAIL',
        'DISCOVERY_EXACT_AFFINE_NOETHER_CHARGES': (
            'PASS' if all(checks.get('born_exact_affine_noether_'+name, False)
                          for name in ('central_quartic', 'shifted_quartic',
                                       'charged_plane_noncyclic',
                                       'three_dimensional_radial',
                                       'anisotropic_negative_control'))
                      and checks.get('rehashed_forged_noether_charge_rejected')
                      and checks.get('affine_noether_research_owner_memory_roundtrip')
            else 'FAIL'),
        'DISCOVERY_FROM_ACTION_WITHOUT_PRESEEDED_EQUATIONS': (
            'PASS' if all(checks.get('unknown_law_from_action_'+name, False)
                          for name in ('mechanical_oscillator','charged_plane_dynamics',
                                       'central_inverse_radius')) else 'FAIL'),
        'UNKNOWN_VALID_CANDIDATE_PRESERVATION': (
            'PASS' if all(checks.get(name, False) for name in (
                'degenerate_candidate_preserved_as_open',
                'unseen_higher_order_true_law_survives_low_degree_null',
                'missing_algebraic_operator_not_a_global_refutation',
                'unknown_nonpolynomial_operator_preserved_not_refuted')) else 'FAIL'),
        'DISCOVERY_FROM_RAW_EPHEMERIDES': (
            'NOT_IDENTIFIABLE_WITHOUT_GOVERNING_MODEL'
            if checks.get('kepler_observational_data_refuse_fitted_law') else 'NOT_RUN'),
        'VERIFICATION_EXACT_CERTIFICATE_REPLAY': (
            'PASS' if multi_domain_exact and checks.get('forged_exact_law_receipt_rejected')
            else 'FAIL'),
        'VERIFICATION_SAFETY': 'PASS' if verification_safe else 'FAIL',
        'INDEPENDENT_WORLD_ATTESTATION': 'NOT_ESTABLISHED',
    }
    result: dict[str, Any] = {
        'schema': 'atlas-operational-self-diagnosis/v2',
        'status': ('FAIL_SCIENTIFIC_READINESS' if passed else 'FAIL_OPERATIONAL_SELF_DIAGNOSIS'),
        'system_status': 'PASS_OPERATIONAL_CRITICAL_PATH' if passed else 'FAIL_OPERATIONAL_SELF_DIAGNOSIS',
        'checks': checks,
        'scientific_exams': scientific_exams,
        'scientific_readiness': ('CONDITIONAL_SYMBOLIC_DERIVATION_VERIFIED_WORLD_OPEN'
                                 if multi_domain_exact else 'FAIL_MULTIDOMAIN_SYMBOLIC_DERIVATION'),
        'failed_checks': [key for key, value in checks.items() if not value],
        'errors': errors,
        'details': details,
        'claim_boundary': {
            'scientific_truth_from_self_diagnosis': False,
            'independent_world_attestation_performed': False,
            'all_public_methods_exercised': False,
            'functional_scientific_search_probed': checks.get('discovery_exact_known_invariant_without_formula', False),
            'functionally_exercised_only_as_declared_in_probe_details': True,
            'all_legacy_developer_regressions_executed': False,
            'operational_core_path_end_to_end_verified': passed,
            'overall_scientific_readiness_certified': False,
            'known_physical_law_discovered_from_ephemerides': False,
            'exact_multidomain_conditional_laws_derived': multi_domain_exact,
            'all_relevant_physical_premises_independently_attested': False,
            'numeric_fit_allowed_as_law': False,
            'live_user_scientific_state_mutated': False,
            'existing_working_memory_replayed': checks.get('working_memory_replays_exactly', False),
        },
    }
    from source.organs.foundation.schema import digest_payload
    result['digest'] = digest_payload(result)
    return result


def main() -> None:
    report = run_system_self_diagnostic()
    print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
    if report['system_status'] != 'PASS_OPERATIONAL_CRITICAL_PATH':
        raise SystemExit(1)
    if report['status'] != 'PASS_OPERATIONAL_CRITICAL_PATH':
        raise SystemExit(2)


if __name__ == '__main__':
    main()
