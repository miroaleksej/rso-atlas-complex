from pathlib import Path
import json

from source.lawspace.eda_chip_design import EDAChipDesignResearchOwner, ORFS_WORKFLOW_COMMIT, qualification_oracle, _parse_orfs_variant
from source.lawspace.api import LawSpaceAPI


def test_eda_backend_fail_closed_without_orfs(tmp_path):
    owner=EDAChipDesignResearchOwner()
    s=owner.backend_status(orfs_flow_root=tmp_path)
    assert s['status']=='EDA_BACKEND_UNAVAILABLE'
    r=owner.evaluate(config={'CORE_UTILIZATION':30,'CORE_ASPECT_RATIO':1.0,'PLACE_DENSITY':0.65,'CTS_CLUSTER_SIZE':30},orfs_flow_root=tmp_path)
    assert r['status']=='BACKEND_UNAVAILABLE'
    assert r['surrogate_used'] is False


def test_orfs_metric_parser_requires_explicit_lvs(tmp_path):
    flow=tmp_path
    logs=flow/'logs/sky130hd/gcd/v'; reports=flow/'reports/sky130hd/gcd/v'; results=flow/'results/sky130hd/gcd/v'
    design=flow/'designs/sky130hd/gcd'
    for p in (logs,reports,results,design): p.mkdir(parents=True,exist_ok=True)
    (design/'config.mk').write_text('export DESIGN_NAME = gcd\n')
    (design/'constraint.sdc').write_text('set clk_period 10\ncreate_clock -name c -period $clk_period [get_ports clk]\n')
    (logs/'6_report.json').write_text(json.dumps({'finish__design__instance__area':600.0,'finish__power__total':0.002,
        'finish__timing__setup__ws':0.2,'finish__timing__drv__setup_violation_count':0,
        'detailedroute__route__drc_errors':0}))
    (reports/'6_drc_count.rpt').write_text('0\n')
    (results/'6_final.gds').write_text('gds')
    r=_parse_orfs_variant(flow,platform='sky130hd',design='gcd',variant='v')
    assert r['gates']['timing_pass'] is True and r['gates']['signoff_drc_pass'] is True
    assert r['gates']['lvs_pass'] is False and r['gates']['all_signoff_gates_pass'] is False
    (logs/'6_lvs.log').write_text('INFO : Congratulations! Netlists match.\n')
    r=_parse_orfs_variant(flow,platform='sky130hd',design='gcd',variant='v')
    assert r['gates']['all_signoff_gates_pass'] is True
    assert abs(r['metrics']['effective_critical_delay_ns']-9.8)<1e-12


def test_route_drc_cannot_substitute_for_missing_signoff_drc(tmp_path):
    flow=tmp_path
    logs=flow/'logs/sky130hd/gcd/v'; reports=flow/'reports/sky130hd/gcd/v'; results=flow/'results/sky130hd/gcd/v'
    design=flow/'designs/sky130hd/gcd'
    for p in (logs,reports,results,design): p.mkdir(parents=True,exist_ok=True)
    (design/'config.mk').write_text('export DESIGN_NAME = gcd\n')
    (design/'constraint.sdc').write_text('set clk_period 10\ncreate_clock -name c -period $clk_period [get_ports clk]\n')
    (logs/'6_report.json').write_text(json.dumps({'finish__design__instance__area':600.0,'finish__power__total':0.002,
        'finish__timing__setup__ws':0.2,'finish__timing__drv__setup_violation_count':0,
        'detailedroute__route__drc_errors':0}))
    (logs/'6_lvs.log').write_text('INFO : Congratulations! Netlists match.\n')
    (results/'6_final.gds').write_text('gds')
    r=_parse_orfs_variant(flow,platform='sky130hd',design='gcd',variant='v')
    assert r['metrics']['route_drc_error_count']==0
    assert r['metrics']['signoff_drc_count'] is None
    assert r['gates']['signoff_drc_pass'] is False
    assert r['gates']['route_drc_is_signoff_substitute'] is False
    assert r['gates']['all_signoff_gates_pass'] is False


def test_missing_setup_violation_count_fails_timing_closed(tmp_path):
    flow=tmp_path
    logs=flow/'logs/sky130hd/gcd/v'; reports=flow/'reports/sky130hd/gcd/v'; results=flow/'results/sky130hd/gcd/v'
    design=flow/'designs/sky130hd/gcd'
    for p in (logs,reports,results,design): p.mkdir(parents=True,exist_ok=True)
    (design/'config.mk').write_text('export DESIGN_NAME = gcd\n')
    (design/'constraint.sdc').write_text('set clk_period 10\ncreate_clock -name c -period $clk_period [get_ports clk]\n')
    (logs/'6_report.json').write_text(json.dumps({'finish__design__instance__area':600.0,'finish__power__total':0.002,
        'finish__timing__setup__ws':0.2,'detailedroute__route__drc_errors':0}))
    (reports/'6_drc_count.rpt').write_text('0\n')
    (logs/'6_lvs.log').write_text('INFO : Congratulations! Netlists match.\n')
    (results/'6_final.gds').write_text('gds')
    r=_parse_orfs_variant(flow,platform='sky130hd',design='gcd',variant='v')
    assert r['gates']['timing_pass'] is False
    assert r['gates']['missing_setup_count_is_pass'] is False
    assert r['gates']['all_signoff_gates_pass'] is False


def test_eda_control_compares_four_equal_budget_strategies():
    r=EDAChipDesignResearchOwner().run_pilot(evaluation_budget=14,warm_start_count=12,candidate_pool_size=96,
        evaluator=qualification_oracle,evaluator_kind='SYNTHETIC_QUALIFICATION_ONLY')
    assert r['status']=='CHIP_PILOT_QUALIFICATION_CONTROL_COMPLETE'
    assert r['scientific_result'] is None
    assert len(r['strategies'])==4
    assert all(x['evaluation_budget']==14 for x in r['strategies'])
    assert all(x['common_warm_start_count']==12 for x in r['strategies'])
    assert r['unique_world_evaluations'] <= 20
    assert len(r['world_evaluations'])==r['unique_world_evaluations']
    assert r['comparison']['atlas_beats_all_baselines'] is None
    assert r['claim_boundary']['qualification_control_is_physical_chip_evidence'] is False


def test_eda_owner_is_exposed_through_single_lawspace_api(tmp_path):
    api=LawSpaceAPI(tmp_path)
    assert 'get_eda_chip_design_contract' in api.READ_TOOLS
    assert 'get_eda_chip_backend_status' in api.READ_TOOLS
    assert 'run_eda_chip_design_pilot' in api.READ_TOOLS
    assert len(ORFS_WORKFLOW_COMMIT)==40


def test_eda_pre_world_freeze_binds_revision_and_rejects_wrong_world(tmp_path,monkeypatch):
    owner=EDAChipDesignResearchOwner()
    absent=owner.run_pilot(orfs_flow_root=tmp_path, evaluation_budget=18, candidate_pool_size=96)
    assert absent['status']=='CHIP_PILOT_BACKEND_UNAVAILABLE'
    freeze=absent['research_freeze']
    assert freeze['workflow_orfs_git_commit']==ORFS_WORKFLOW_COMMIT
    assert len(freeze['candidate_pool'])==96 and len(freeze['common_warm_start'])==12
    assert absent['scientific_result'] is None
    monkeypatch.setattr(owner,'backend_status',lambda **kwargs: {
        'status':'EDA_BACKEND_AVAILABLE', 'orfs_git_commit':'0'*40,
        'orfs_git_dirty_tracked_files':False})
    wrong=owner.run_pilot(orfs_flow_root=tmp_path,evaluation_budget=18,candidate_pool_size=96)
    assert wrong['status']=='CHIP_PILOT_WORLD_REVISION_MISMATCH'
    assert wrong['research_freeze']['digest']==freeze['digest']


def test_specialized_eda_receipt_enters_existing_shared_knowledge_and_stays_fail_closed(tmp_path, monkeypatch):
    """An unavailable organ contributes evidence, never an invented successful run."""
    from source.lawspace.knowledge_evolution import _load_state
    from source.lawspace.schema import digest_payload
    import pytest
    monkeypatch.setenv("PHI_STATE_DIR", str(tmp_path / "external_state"))
    api = LawSpaceAPI(Path(__file__).resolve().parents[1])
    original = api.run_eda_chip_design_pilot(orfs_flow_root=tmp_path / "no_orfs")
    assert original["status"] == "CHIP_PILOT_BACKEND_UNAVAILABLE"
    index = api.get_shared_research_organ_experiences()
    assert index["count"] == 1
    assert index["experiences"][0]["source_receipt_digest"] == original["digest"]
    knowledge_path = api.runtime.external_state_path("universal_knowledge_state")
    state = _load_state(knowledge_path)
    stored = state["research_organ_experiences"][0]
    assert stored["source_receipt"] == original
    assert stored["world_attested"] is False and stored["scientific_promotion"] is False
    assert stored["next_action"] == "RESTORE_SPECIALIZED_EXECUTION_CAPABILITY"
    from source.lawspace.research_cycle import ScientificResearchCycleOwner
    owner = ScientificResearchCycleOwner(api.runtime)
    again = owner.retain_specialized_research_result(source_method="run_eda_chip_design_pilot",
                                                 receipt=original, organ_scope="EDA")
    assert again["status"] == "RESEARCH_ORGAN_EXPERIENCE_ALREADY_RECORDED"
    tampered = {**original, "status": "CHIP_PILOT_LIVE_EDA_COMPLETE"}
    with pytest.raises(ValueError, match="valid immutable"):
        owner.retain_specialized_research_result(source_method="run_eda_chip_design_pilot",
                                                  receipt=tampered, organ_scope="EDA")
    assert _load_state(knowledge_path)["digest"] == state["digest"]
    assert stored["digest"] == digest_payload({k:v for k,v in stored.items() if k != "digest"})


def test_autonomous_mind_observes_specialized_organ_failures_without_world_claim(tmp_path, monkeypatch):
    monkeypatch.setenv("PHI_STATE_DIR", str(tmp_path / "external_state"))
    api = LawSpaceAPI(Path(__file__).resolve().parents[1])
    api.run_eda_chip_design_pilot(orfs_flow_root=tmp_path / "no_orfs")
    autonomous = api.run_autonomous_research({
        "question": "Investigate unresolved generic coupling with missing external tools",
        "required_domains": [], "commit_resident_state": False,
        "require_fresh_candidates": False,
        "candidate_birth_execution": {"mathematical_search_budget": 3},
    })
    feedback = autonomous["adaptive_intelligence"]["specialized_organ_feedback"]
    assert feedback["total_experiences"] == 1
    assert feedback["pending_organ_actions"][0]["organ_scope"] == "EDA"
    assert feedback["pending_organ_actions"][0]["next_action"] == "RESTORE_SPECIALIZED_EXECUTION_CAPABILITY"
    assert feedback["feedback_is_not_world_attestation"] is True
    assert autonomous["scientific_integrity"]["scientific_discovery_claim_authorized"] is False


def test_autonomous_research_executes_existing_obligation_owner_and_retains_receipt(tmp_path, monkeypatch):
    """Planning must reach an executor, shared memory and mind, never WORLD promotion."""
    from source.lawspace.schema import digest_payload
    monkeypatch.setenv("PHI_STATE_DIR", str(tmp_path / "external_state"))
    api = LawSpaceAPI(Path(__file__).resolve().parents[1])
    request = {
        "question": "Explore unresolved universal physical coupling and identify next evidence",
        "required_domains": [], "commit_resident_state": True,
        "require_fresh_candidates": False,
        "candidate_birth_execution": {"mathematical_search_budget": 2},
        "obligation_execution_budget": 2,
    }
    research = api.run_autonomous_research(request)
    execution = research["universal_obligation_execution"]
    assert execution["digest"] == digest_payload({k: v for k, v in execution.items() if k != "digest"})
    assert execution["step_count"] > 0
    assert execution["external_data_fetched"] is False
    assert execution["scientific_promotion_allowed"] is False
    assert research["adaptive_intelligence"]["universal_obligation_execution"]["digest"] == execution["digest"]
    assert research["adaptive_intelligence"]["specialized_organ_feedback"]["total_experiences"] >= 1
    assert any(row["source_method"] == "run_universal_obligation_execution_loop"
               for row in api.get_shared_research_organ_experiences()["experiences"])
    assert research["scientific_integrity"]["scientific_discovery_claim_authorized"] is False


def test_c20_generated_operator_from_primitives_exact_at_multiple_orders():
    """The operator is constructed without supplying triangle/wedge features."""
    import numpy as np
    from source.lawspace.api import LawSpaceAPI
    a = np.asarray([[0,1,0,0,0],[1,0,1,0,0],[0,1,0,1,0],
                    [0,0,1,0,1],[0,0,0,1,0]], dtype=np.int64)
    e=np.eye(5,dtype=np.int64)[:,0]
    d=np.eye(5,dtype=np.int64)[:,2]
    u=np.column_stack([e,d]);v=np.column_stack([d,e])
    for p in (1,2,3,4):
        res=LawSpaceAPI('.').synthesize_phi_matrix_polynomial_increment(
            matrix=a.tolist(),event_left=u.tolist(),event_right=v.tolist(),
            power=p, query_pairs=[[0,1],[2,4]], verify_full=True)
        assert res['full_matrix_oracle_checked'] is True
        assert res['generated_update_rank_bound']==p*2
        assert res['claim_boundary']['world_new_operator_proved'] is False
        assert res['input_target_values_used'] is False


def test_c20_noncommutative_generated_update_does_not_assume_symmetric_graph():
    import numpy as np
    from source.lawspace.api import LawSpaceAPI
    a=np.asarray([[0,1,2],[0,0,3],[4,0,0]],dtype=np.int64)
    u=np.asarray([[1],[0],[0]],dtype=np.int64)
    v=np.asarray([[0],[1],[0]],dtype=np.int64)
    res=LawSpaceAPI('.').synthesize_phi_matrix_polynomial_increment(
        matrix=a.tolist(),event_left=u.tolist(),event_right=v.tolist(),
        power=3,verify_full=True)
    assert res['full_matrix_oracle_checked'] is True
    assert len(res['factor_left'][0])==3


def test_c20_generated_operator_rejects_invalid_typed_contract():
    import pytest
    from source.lawspace.api import LawSpaceAPI
    api=LawSpaceAPI('.')
    with pytest.raises(ValueError):
        api.synthesize_phi_matrix_polynomial_increment(
            matrix=[[1,2],[3,4]],event_left=[[1],[0]],
            event_right=[[1],[0]],power=5)
    with pytest.raises(ValueError):
        api.synthesize_phi_matrix_polynomial_increment(
            matrix=[[1,2],[3,4]],event_left=[[1],[0]],
            event_right=[[1],[0]],query_pairs=[[2,0]])


def test_c21_sparse_causal_operator_general_signed_events_and_cancellation():
    """Event polynomial differences are exact, including signed cycles and no-change."""
    from source.lawspace.api import LawSpaceAPI
    api=LawSpaceAPI('.')
    assert 'synthesize_phi_sparse_causal_query_increments' in api.READ_TOOLS
    edges=[[0,1,2],[1,2,-1],[2,3,2],[3,0,1],[0,2,1],[0,2,-1]]
    events=[[[0,1,-2],[0,1,3]], [[1,0,-3],[2,3,1]],
            [[0,2,5],[0,2,-5]], [[3,3,1]]]
    queries=[[0,0],[0,1],[0,2],[0,3],[1,2],[3,1]]
    for power in (1,2,3,4,5,6):
        out=api.synthesize_phi_sparse_causal_query_increments(
            dimension=4,edges=edges,events=events,power=power,
            query_pairs=queries,verify_full=True)
        assert out['full_recomputation_oracle_checked'] is True
        assert out['input_target_values_used'] is False
        assert out['exact_integer_arithmetic'] is True
        assert out['claim_boundary']['world_new_operator_proved'] is False
        assert all(row['increment']==0 for row in out['results'][2]['query_results'])
        assert out['results'][2]['causal_support_by_depth'] == [0]*(power+1)


def test_c21_transpose_query_axis_is_exact_for_many_starts_one_target():
    from source.lawspace.api import LawSpaceAPI
    out=LawSpaceAPI('.').synthesize_phi_sparse_causal_query_increments(
        dimension=6,edges=[[0,1,1],[1,2,1],[2,4,1],[3,2,2],[4,5,1]],
        events=[[[2,4,3]], [[2,4,-1],[3,3,2]]],power=4,
        query_pairs=[[0,5],[1,5],[2,5],[3,5],[4,5]],verify_full=True)
    assert out['execution_orientation']=='TRANSPOSED_BACKWARD'
    assert out['full_recomputation_oracle_checked'] is True
    assert out['static_recurrence_work'] > 0


def test_c21_exact_large_integers_without_machine_overflow():
    from source.lawspace.api import LawSpaceAPI
    v=10**12
    out=LawSpaceAPI('.').synthesize_phi_sparse_causal_query_increments(
        dimension=3,edges=[[0,1,v],[1,2,v],[2,0,v]],
        events=[[[0,1,v]]],power=8,
        query_pairs=[[0,2],[0,0],[1,2]],verify_full=True)
    assert out['full_recomputation_oracle_checked'] is True
    assert any(abs(row['updated'])>2**63 for row in out['results'][0]['query_results'])


def test_c21_rejects_nonexact_types_and_retains_original_c20_api():
    import pytest
    from source.lawspace.api import LawSpaceAPI
    api=LawSpaceAPI('.')
    with pytest.raises(ValueError,match='exact integer'):
        api.synthesize_phi_sparse_causal_query_increments(
            dimension=2,edges=[[0,1,1.0]],events=[[[0,1,1]]],
            power=2,query_pairs=[[0,1]])
    original=api.synthesize_phi_matrix_polynomial_increment(
        matrix=[[0,1],[1,0]],event_left=[[1],[0]],
        event_right=[[0],[1]],power=2,verify_full=True)
    assert original['full_matrix_oracle_checked'] is True


def test_c21_causal_sequence_changes_graph_and_preserves_old_and_updated_answers():
    from source.lawspace.api import LawSpaceAPI
    api=LawSpaceAPI('.')
    base_edges=[[0,1,1],[1,2,1],[2,3,1],[3,4,1],[4,0,1]]
    events=[[[1,3,2]],[[3,4,-1]],[[1,3,-2],[2,2,1]],[[4,0,-1]]]
    pairs=[[0,0],[0,1],[0,2],[0,3],[0,4],[1,4],[2,3]]
    for power in (1,2,3,4,5,6,7):
        result=api.synthesize_phi_sparse_causal_query_increments(
            dimension=5,edges=base_edges,events=events,power=power,
            query_pairs=pairs,sequential=True,verify_full=True)
        assert result['event_semantics']=='SEQUENTIAL_PERSISTENT'
        assert result['full_recomputation_oracle_checked'] is True
        for prior, after in zip(result['results'][:-1],result['results'][1:]):
            assert [q['updated'] for q in prior['query_results']]==[q['old'] for q in after['query_results']]


def test_c21_dense_scheduler_exact_oracle_and_sequential_precision_guard():
    from source.lawspace.api import LawSpaceAPI
    api=LawSpaceAPI('.')
    dense_edges=[[i,j,1 if (i+j)%2 else -1]
                 for i in range(20) for j in range(20) if i!=j]
    events=[[[i,(i+1)%20,1]] for i in range(12)]
    result=api.synthesize_phi_sparse_causal_query_increments(
        dimension=20,edges=dense_edges,events=events,power=4,
        query_pairs=[[i,i] for i in range(10)],sequential=True,verify_full=True)
    assert result['execution_schedule']=='DENSE_VECTOR_EXACT_INT64'
    assert result['fixed_width_precision_proof'] is True
    assert result['full_recomputation_oracle_checked'] is True
    bigger=api.synthesize_phi_sparse_causal_query_increments(
        dimension=20,edges=[[i,j,10**6] for i in range(20) for j in range(20) if i!=j],
        events=[[[i,(i+1)%20,10**6]] for i in range(10)],power=8,
        query_pairs=[[i,i] for i in range(9)],sequential=True)
    assert bigger['execution_schedule']=='SPARSE_CAUSAL_ARBITRARY_PRECISION'
    assert bigger['exact_integer_arithmetic'] is True


def test_c21_random_signed_graphs_crosscheck_with_independent_integer_oracle():
    import random
    from source.lawspace.api import LawSpaceAPI
    rng=random.Random(20261029)
    api=LawSpaceAPI('.')
    for seed in range(6):
        n=8+seed
        edges=[[rng.randrange(n),rng.randrange(n),rng.randrange(-3,4)]
               for _ in range(3*n)]
        events=[[[rng.randrange(n),rng.randrange(n),rng.randrange(-2,3)]
                 for _ in range(3)] for _ in range(5)]
        queries=[[rng.randrange(n),rng.randrange(n)] for _ in range(16)]
        out=api.synthesize_phi_sparse_causal_query_increments(
            dimension=n,edges=edges,events=events,power=5,
            query_pairs=queries,verify_full=True,sequential=seed%2==0)
        assert out['full_recomputation_oracle_checked'] is True
        assert out['input_and_shared_knowledge_unmodified'] is True


def test_c22_multiaxis_no_feedback_kernel_is_exact_and_reused():
    """Shared non-returning edit yields an EXACT linear finite increment."""
    from source.lawspace.api import LawSpaceAPI
    api = LawSpaceAPI('.')
    sources = list(range(10))
    targets = list(range(20, 30))
    edges = ([[u, 12, 1] for u in sources] + [[12, 14, 2]] +
             [[14, v, 1] for v in targets])
    queries = [[i, j] for i in sources for j in targets]
    events = [[[12, 14, sign]] for sign in (1, -2, 0, 3, 4, -1, 2, 2)]
    result = api.synthesize_phi_sparse_causal_query_increments(
        dimension=35, edges=edges, events=events, power=3,
        query_pairs=queries, verify_full=True, execution_policy='MULTIAXIS_C22')
    assert result['full_recomputation_oracle_checked'] is True
    assert result['execution_schedule'] == 'C22_NO_FEEDBACK_REUSABLE_EXACT_KERNEL'
    assert result['structural_axes']['reusable_exact_kernel_count'] == 1
    assert result['structural_axes']['no_return_proof_for_every_event'] is True
    assert result['structural_axes']['source_cache_hits'] >= 5
    for event, sign in zip(result['results'], (1, -2, 0, 3, 4, -1, 2, 2)):
        assert all(q['increment'] == sign for q in event['query_results'])


def test_c22_feedback_rejects_first_order_shortcut_but_keeps_exact_answers():
    """A cycle containing an event edge forces the noncommutative full update."""
    from source.lawspace.api import LawSpaceAPI
    api = LawSpaceAPI('.')
    # Every root reaches the edited edge; from target 14 a base path returns
    # to source 12, so two-or-more D factors can affect length >= 4.
    edges = ([[u, 12, 1] for u in range(10)] +
             [[12, 14, 1], [14, 12, 1]] +
             [[14, j, 1] for j in range(20, 30)])
    queries = [[i, j] for i in range(10) for j in range(20, 30)]
    events = [[[12, 14, 3]] for _ in range(8)]
    result = api.synthesize_phi_sparse_causal_query_increments(
        dimension=35, edges=edges, events=events, power=5,
        query_pairs=queries, verify_full=True, execution_policy='MULTIAXIS_C22')
    assert result['full_recomputation_oracle_checked'] is True
    assert result['execution_schedule'] == 'C22_BIDIRECTIONAL_EVENT_ANCHORED_EXACT'
    assert result['structural_axes']['no_return_proof_for_every_event'] is False
    assert any(q['increment'] for q in result['results'][0]['query_results'])


def test_c22_multiaxis_policy_preserves_c21_sequential_and_dense_schedules():
    from source.lawspace.api import LawSpaceAPI
    api = LawSpaceAPI('.')
    inputs = dict(dimension=40,
                  edges=[[i, (i+1)%40, 1] for i in range(40)],
                  events=[[[2, 3, 1]] for _ in range(8)], power=4,
                  query_pairs=[[i, j] for i in range(10) for j in range(20, 28)])
    serial = api.synthesize_phi_sparse_causal_query_increments(
        **inputs, sequential=True, verify_full=True, execution_policy='MULTIAXIS_C22')
    assert serial['execution_schedule'] == 'SPARSE_CAUSAL_ARBITRARY_PRECISION'
    assert serial['full_recomputation_oracle_checked'] is True
    import pytest
    with pytest.raises(ValueError, match='policy'):
        api.synthesize_phi_sparse_causal_query_increments(
            **inputs, execution_policy='SILENT_APPROXIMATION')

# C23: no second CPU engine. The existing mathematical-invention organ owns the
# exact typed SSA transformation and exposes it via the existing LawSpaceAPI.
def test_c23_compiled_python_program_multi_axis_and_original_semantics(tmp_path):
    src = '''def kernel(data, gain):
    left = 0
    right = 0
    for i in range(12):
        left += (data[i] + 3) * gain
    for j in range(12, 24):
        right += (data[j] - 2) * gain
    return (left if left >= 0 else -left, right, left + right)
'''
    initial = list(range(-12, 12))
    events = [{'data[0]': 4}, {'data[23]': -90}, {'gain': -3},
              {'data[8]': -100}, {'data[8]': -100}, {'data[22]': 7}]
    from source.organs.orchestration.api import LawSpaceAPI as OrganAPI
    receipt = OrganAPI(tmp_path).execute_phi_incremental_integer_program(
        source=src, inputs={'data': initial, 'gain': 2}, events=events,
        verify_reference=True)
    space = {}
    exec(src, space)
    data = list(initial)
    gain = 2
    assert receipt['initial_result'] == space['kernel'](data, gain)
    for event, response in zip(events, receipt['events']):
        for key, value in event.items():
            if key == 'gain':
                gain = value
            else:
                data[int(key[5:-1])] = value
        assert response['updated'] == space['kernel'](data, gain)
        assert response['independent_recomputation_passed'] is True
    assert receipt['events'][3]['reexecuted_nodes'] < receipt['computational_nodes']
    assert receipt['events'][4]['route'] == 'NO_EFFECT_IDENTITY'


def test_c23_short_circuit_negative_branch_and_arbitrary_precision(tmp_path):
    src = '''def kernel(x, d):
    a = x * x * x * x
    b = a // d if d != 0 else -a
    return b if x > 0 else -b
'''
    from source.organs.orchestration.api import LawSpaceAPI as OrganAPI
    events = [{'x': 2**100}, {'d': 0}, {'x': -(2**110)}, {'d': -3},
              {'x': 0}, {'d': 0}]
    r = OrganAPI(tmp_path).execute_phi_incremental_integer_program(
        source=src, inputs={'x': 3, 'd': 0}, events=events)
    space = {}
    exec(src, space)
    values = {'x': 3, 'd': 0}
    for event, reply in zip(events, r['events']):
        values.update(event)
        assert reply['updated'] == space['kernel'](**values)
    assert r['claim_boundary']['supercomputer_class_hardware_proved'] is False


def test_c23_exact_random_sequential_changes_and_api_continuity(tmp_path):
    import random
    from source.lawspace.api import LawSpaceAPI
    rng = random.Random(703)
    src = '''def kernel(data):
    x = 0
    for i in range(0, 40):
        x += (data[i] * (i + 1))
    y = 0
    for j in range(40, 80):
        y += (data[j] * (j - 20))
    return (x, y, x ^ y)
'''
    data = [rng.randrange(-1000, 1000) for _ in range(80)]
    events = [{f'data[{rng.randrange(80)}]':rng.randrange(-10000, 10000)}
              for _ in range(100)]
    r = LawSpaceAPI(tmp_path).execute_phi_incremental_integer_program(
        source=src, inputs={'data':data}, events=events, verify_reference=True)
    space = {}
    exec(src, space)
    assert r['initial_result'] == space['kernel'](data)
    for patch, out in zip(events, r['events']):
        for key, val in patch.items():
            data[int(key[5:-1])] = val
        assert out['updated'] == space['kernel'](data)
    assert len(r['events']) == 100


def test_c23_effects_and_aliasing_fail_closed(tmp_path):
    import pytest
    from source.lawspace.api import LawSpaceAPI
    api = LawSpaceAPI(tmp_path)
    bad_programs = [
        'def kernel(data):\n    data[0] = 9\n    return 1\n',
        'def kernel(data):\n    return sum(data)\n',
        'def kernel(data):\n    return data[data[0]]\n',
        'def kernel(data):\n    data.append(3)\n    return 1\n',
        'def kernel(data):\n    if data[0] > 1:\n        return 2\n    return 1\n',
    ]
    for source in bad_programs:
        with pytest.raises(ValueError):
            api.execute_phi_incremental_integer_program(
                source=source, inputs={'data':[1, 2]}, events=[])
    with pytest.raises(ValueError):
        api.execute_phi_incremental_integer_program(
            source='def kernel(x):\n    return x + 1\n',
            inputs={'x':1}, events=[{'unexpected':10}])


def test_c23_existing_c21_c22_unchanged_owner_and_single_api(tmp_path):
    from source.lawspace.api import LawSpaceAPI
    api = LawSpaceAPI(tmp_path)
    inp = dict(dimension=4, edges=[[0,1,2],[1,2,3],[2,3,1]],
               events=[[[1,2,1]]], power=3, query_pairs=[[0,3]],
               verify_full=True)
    original = api.synthesize_phi_sparse_causal_query_increments(**inp)
    c22 = api.synthesize_phi_sparse_causal_query_increments(
        **inp, execution_policy='MULTIAXIS_C22')
    assert original['results'][0]['query_results'] == c22['results'][0]['query_results']
    assert original['full_recomputation_oracle_checked'] is True
    assert c22['full_recomputation_oracle_checked'] is True


def test_c25_exact_finite_change_polynomial_family_and_sealed_final_mode():
    """One proven algebraic fold replaces the entire causal trace at event time."""
    import random
    from source.organs.orchestration.api import LawSpaceAPI
    rng = random.Random(551203)
    api = LawSpaceAPI('.')
    for degree in (1, 2, 3, 4, 5, 7, 8):
        n = 19
        data = [rng.getrandbits(90) - (1 << 89) for _ in range(n)]
        events = [{f'data[{i}]':rng.getrandbits(92)-(1 << 91)}
                  for i in [0,18,8,3,12,8,18,4]]
        src = (f'def kernel(data):\n    s = -17\n'
               f'    for j in range(0, {n}):\n'
               '        s += (2*j - 9) * data[j] + j*j\n'
               f'    return s ** {degree}\n')
        result = api.execute_phi_incremental_integer_program(
            source=src, inputs={'data':data}, events=events,
            verify_reference=True, result_mode='FULL_RECEIPT')
        assert result['mathematical_execution_route'] == 'C25_CERTIFIED_LINEAR_FOLD_POLYNOMIAL_RESPONSE'
        assert all(x['route'] == 'C25_EXACT_FINITE_CHANGE_OPERATOR' for x in result['events'])
        assert all(x['independent_recomputation_passed'] is True for x in result['events'])
        final = api.execute_phi_incremental_integer_program(
            source=src, inputs={'data':data}, events=events,
            verify_reference=True, result_mode='FINAL_ONLY')
        assert final['final_result'] == result['events'][-1]['updated']
        assert final['events_executed'] == len(events)


def test_c25_proof_boundary_refuses_nonlinear_fold():
    """Observationally plausible but structurally unproved updates cannot bypass C23."""
    import pytest
    from source.organs.orchestration.api import LawSpaceAPI
    api = LawSpaceAPI('.')
    src = '''def kernel(data):
    s = 0
    for j in range(0, 7):
        s += data[j] * data[j]
    return s * s
'''
    data=[5,-3,11,2,1,-4,8]
    out=api.execute_phi_incremental_integer_program(
        source=src, inputs={'data':data}, events=[{'data[2]':17}],
        verify_reference=True)
    assert out['mathematical_execution_route'] == 'C23_CAUSAL_SSA_FALLBACK'
    assert out['events'][0]['independent_recomputation_passed'] is True
    with pytest.raises(ValueError,match='certified fold'):
        api.execute_phi_incremental_integer_program(
            source=src,inputs={'data':data},events=[{'data[2]':17}],
            result_mode='FINAL_ONLY')
