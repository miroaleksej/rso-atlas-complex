from pathlib import Path
import hashlib

import pytest

ROOT = Path(__file__).resolve().parents[1]


def test_long_horizon_universal_scientific_portfolio_qualification(tmp_path):
    from evaluation.long_horizon_blind_cycle_qualification import _run_universal_portfolio_qualification
    from source.lawspace.long_horizon_scientific_cycle import LongHorizonBlindScientificCycleKernel

    k=LongHorizonBlindScientificCycleKernel(ROOT, state_path=tmp_path/'universal_scientific_portfolio_state.json')
    r=_run_universal_portfolio_qualification(k)
    assert r['status']=='PASS_UNIVERSAL_SCIENTIFIC_PORTFOLIO_QUALIFICATION'
    assert r['passed']==r['total']==22
    cases={row['domain_id']:row for row in r['cases']}
    assert set(cases)=={'astronomy','materials','fluid_dynamics','mathematics'}
    assert all(row['selected_experiment_id']=='E-STRONG' for row in cases.values())
    assert all(row['revision_status']=='HIERARCHICAL_EXPLANATION_IDENTIFIED_POSTFREEZE' for row in cases.values())
    owner_triples={(row['theory_owner'],row['experiment_owner'],row['revision_owner']) for row in cases.values()}
    assert len(owner_triples)==1
    invariant=r['domain_label_invariance']
    assert {row['domain_id'] for row in invariant}=={'astronomy','nuclear','chemistry','biology','mathematics'}
    assert len({row['selected_experiment_id'] for row in invariant})==1
    assert len({row['utility'] for row in invariant})==1
    assert r['claim_boundary']['domain_specific_reasoning_algorithm_required'] is False


def test_real_scientific_portfolios_enter_shared_p3_readiness_contract(tmp_path):
    from evaluation.long_horizon_blind_cycle_qualification import _run_real_portfolio_ingress_qualification
    from source.lawspace.long_horizon_scientific_cycle import LongHorizonBlindScientificCycleKernel

    k=LongHorizonBlindScientificCycleKernel(ROOT, state_path=tmp_path/'real_portfolio_ingress_state.json')
    r=_run_real_portfolio_ingress_qualification(ROOT,k)
    assert r['status']=='PASS_REAL_SCIENTIFIC_PORTFOLIO_INGRESS_QUALIFICATION'
    assert r['passed']==r['total']
    rows={row['portfolio_id']:row for row in r['portfolios']}
    assert 'REAL-EXOPLANET-P3' in rows
    assert 'REAL-JHTDB-TURBULENCE-CLOSURE' in rows
    assert rows['REAL-EXOPLANET-P3']['domain_id']=='astronomy'
    assert rows['REAL-JHTDB-TURBULENCE-CLOSURE']['domain_id']=='fluid_dynamics'
    assert rows['REAL-JHTDB-TURBULENCE-CLOSURE']['status']=='PORTFOLIO_P3_THEORY_CONTRACT_REQUIRED'
    assert len({row['reasoning_owner'] for row in rows.values()})==1
    assert all(row['existing_evidence_reused_as_postfreeze_measurement'] is False for row in rows.values())
    assert all(row['next_gate'] for row in rows.values())
    assert r['claim_boundary']['domain_specific_reasoning_algorithm_introduced'] is False


@pytest.mark.parametrize('stage,expected', [
    ('no_theory', 'PORTFOLIO_P3_THEORY_CONTRACT_REQUIRED'),
    ('one_explanation', 'PORTFOLIO_COMPETING_EXPLANATIONS_REQUIRED'),
    ('no_models', 'PORTFOLIO_EXPERIMENTAL_MODELS_REQUIRED'),
    ('incomplete', 'PORTFOLIO_PREDICTION_CONTRACT_REQUIRED'),
    ('ready', 'PORTFOLIO_FROZEN_FRESH_MEASUREMENT_REQUIRED'),
])
def test_portfolio_readiness_preserves_missing_evidence_gate(tmp_path, stage, expected):
    from evaluation.long_horizon_blind_cycle_qualification import _route_real_scientific_portfolio
    from source.lawspace.long_horizon_scientific_cycle import LongHorizonBlindScientificCycleKernel
    from source.lawspace.theory_compiler import HierarchicalObservationalTheoryOwner

    kernel = LongHorizonBlindScientificCycleKernel(ROOT, state_path=tmp_path/'state.json')
    models = [{'experiment_id': 'E', 'observable': 'outcome', 'cost': 1,
               'predictions': {'H1': {'kind': 'categorical', 'value': 'A'},
                               'H2': {'kind': 'categorical', 'value': 'B'}}}]
    ids = ['H1', 'H2']
    if stage == 'one_explanation':
        ids = ['H1']
    if stage == 'no_models':
        models = []
    if stage == 'incomplete':
        del models[0]['predictions']['H2']
    theory = None if stage == 'no_theory' else HierarchicalObservationalTheoryOwner().compile(
        theory_id='TEST-READINESS', universal_layer={'type': 'test'},
        host_layer={'type': 'test'}, regime_layer={'type': 'test'},
        feasible_domain_layer={'type': 'test'},
        competing_explanations=[{'id': i} for i in ids],
        predictions=[{'prediction': 'outcome', 'falsification': 'mismatch',
                      'defense': 'freeze first', 'heldout_refit_allowed': False}],
        evidence_digest='TEST-PREFREEZE-EVIDENCE', experimental_models=models,
    )
    result = _route_real_scientific_portfolio(
        kernel, portfolio_id='TEST', domain_id='new_domain', theory=theory,
        provenance={'evidence_mode': 'EXISTING'},
    )
    assert result['status'] == expected
    assert result['existing_evidence_reused_as_postfreeze_measurement'] is False
    assert result['selected_experiment_id'] == ('E' if stage == 'ready' else None)


def test_portfolio_seal_requires_matching_file_bytes(tmp_path):
    from evaluation.long_horizon_blind_cycle_qualification import _sealed_digest_for_path

    artifact = tmp_path/'evidence.json'
    artifact.write_text('{}', encoding='utf-8')
    checksum = hashlib.sha256(artifact.read_bytes()).hexdigest()
    assert _sealed_digest_for_path(tmp_path, artifact) is None
    (tmp_path/'HASHES.txt').write_text(checksum+'  evidence.json\n', encoding='utf-8')
    assert _sealed_digest_for_path(tmp_path, artifact) == checksum
    artifact.write_text('{"changed": true}', encoding='utf-8')
    assert _sealed_digest_for_path(tmp_path, artifact) is None


def test_portfolio_missing_inputs_cannot_pass_qualification(tmp_path):
    from evaluation.long_horizon_blind_cycle_qualification import _run_real_portfolio_ingress_qualification
    from source.lawspace.long_horizon_scientific_cycle import LongHorizonBlindScientificCycleKernel

    kernel = LongHorizonBlindScientificCycleKernel(ROOT, state_path=tmp_path/'state.json')
    result = _run_real_portfolio_ingress_qualification(tmp_path, kernel)
    assert result['status'] == 'BLOCKED_REAL_SCIENTIFIC_PORTFOLIO_INGRESS_QUALIFICATION'
    assert result['passed'] < result['total']
    assert result['portfolios'] == []

# SC15 — same resident organism; no parallel method scheduler or method-data file.
def test_internal_method_awareness_covers_existing_api_and_passports():
    from source.lawspace.api import LawSpaceAPI
    api = LawSpaceAPI(ROOT)
    inventory = api.get_internal_research_method_inventory(limit=5)
    assert inventory['implemented_api_method_count'] == inventory['api_method_count']
    assert inventory['api_method_count'] == sum(inventory['permission_surface_counts'].values())
    assert inventory['api_method_count'] > 400
    assert inventory['passport_method_count'] == len(api.runtime.computational_methods)
    assert inventory['total_inventory_count'] == (inventory['api_method_count']+
                                                   inventory['passport_method_count'])
    assert inventory['methods'][0]['execution_permission_from_inventory'] is False
    last = api.get_internal_research_method_inventory(
        offset=inventory['total_inventory_count']-1, limit=10)
    assert len(last['methods']) == 1
    assert last['digest'] == inventory['digest']


def test_internal_method_choice_is_typed_and_retains_alternatives():
    from source.lawspace.api import LawSpaceAPI
    api=LawSpaceAPI(ROOT)
    req={'question':'find an unknown invariant',
         'dynamics_specification':{'kind':'polynomial_flow',
             'coordinates':['x','v'],'evolution':{'x':'v','v':'-x'}}}
    chosen=api.choose_internal_research_methods(req)
    assert chosen['selected_primary_method']=='run_universal_dynamics_research'
    assert chosen['primary_route_status']=='READY'
    assert chosen['other_registered_methods_retained']>400
    assert chosen['alternatives_deleted'] is False
    assert any(x['method_id']=='discover_phi_morphism' and
               x['status']=='NOT_EXECUTED_REQUIRES_OWNER_GATE'
               for x in chosen['options'])
    bad=api.choose_internal_research_methods({'question':'test',
        'dynamics_specification':{'kind':'unregistered_language'}})
    assert bad['selected_primary_method'] is None
    assert bad['options'][0]['selection_reason']=='UNSUPPORTED_DYNAMICS_KIND'
    assert api.choose_internal_research_methods({'question':'open frontier'})[
        'selected_primary_method']=='run_autonomous_research'


def test_internal_method_selection_executes_real_existing_math_without_persistence():
    from source.lawspace.api import LawSpaceAPI
    api=LawSpaceAPI(ROOT)
    r=api.run_autonomous_research({'question':'infer an unknown invariant',
        'commit_resident_state':False,'research_budget':8,
        'dynamics_specification':{'kind':'polynomial_flow',
                                  'coordinates':['x','y'],
                                  'evolution':{'x':'y','y':'-x'}}})
    assert r['status']=='SELECTED_EXISTING_METHOD_EXECUTED'
    assert r['method_choice']['selected_primary_method']==r['executed_method']
    assert r['executed_research']['dynamical_relations']
    assert r['executed_research']['sealed_archives_modified'] is False
    blocked=api.run_autonomous_research({'question':'test',
       'dynamics_specification':{'kind':'external_intervention_iid'}})
    assert blocked['status']=='BLOCKED_INCOMPLETE_METHOD_PREREQUISITES'
    assert 'executed_research' not in blocked


def test_method_choice_rejects_mixed_freezes_and_does_not_execute_regression():
    from source.lawspace.api import LawSpaceAPI
    api=LawSpaceAPI(ROOT)
    with pytest.raises(ValueError):
        api.choose_internal_research_methods({
            'question':'mix invalid data','observational_episode':{},
            'dynamics_specification':{'kind':'polynomial_flow'}})
    assert not any(row['role']=='PRIMARY_RESEARCH_ROUTE'
                   and 'regression' in row['method_id']
                   for row in api.choose_internal_research_methods({'question':'discover'})['options'])

# SC16 — link the existing internal method map to the EXISTING neural experience
# ledger; no second policy engine and no impact on epistemic candidate admission.




def test_sc17_morphism_discovery_commit_reuses_shared_memory_and_keeps_negative_knowledge(tmp_path, monkeypatch):
    """Regression: exactly one existing mathematical owner and one shared store."""
    from source.lawspace.api import LawSpaceAPI
    from source.lawspace.schema import digest_payload
    from source.lawspace.knowledge_evolution import _load_state

    monkeypatch.setenv("PHI_STATE_DIR", str(tmp_path))
    api = LawSpaceAPI(ROOT)
    source = {"primitive": {"carrier":["a","b","c","d"],
        "operations":{"observe":{"a":"0","b":"0","c":"1","d":"1"},
            "update":{"tau":{"a":"c","b":"d","c":"a","d":"b"},
                "rho":{"a":"b","b":"a","c":"d","d":"c"}}}}}
    target = {"primitive":{"carrier":["X","Y"],
        "operations":{"observe":{"X":"0","Y":"1"},
            "update":{"tau":{"X":"Y","Y":"X"},
                "rho":{"X":"X","Y":"Y"}}}}}
    bad = {"primitive": {**target["primitive"],"operations":{
        **target["primitive"]["operations"], "update":{
            **target["primitive"]["operations"]["update"],
            "tau":{"X":"X","Y":"Y"}}}}}
    old = api.discover_phi_morphism(source=source,target=target)
    assert old["status"] == "EXACT_MORPHISM_DISCOVERED"
    assert api.get_shared_research_organ_experiences()["count"] == 0
    good = api.discover_and_retain_phi_morphism(source=source,target=target)
    assert good["discovery"] == old
    assert good["knowledge_commit"]["status"] == "RESEARCH_ORGAN_EXPERIENCE_COMMITTED"
    again = api.discover_and_retain_phi_morphism(source=source,target=target)
    assert again["knowledge_commit"]["status"] == "RESEARCH_ORGAN_EXPERIENCE_ALREADY_RECORDED"
    rejected = api.discover_and_retain_phi_morphism(source=source,target=bad)
    assert rejected["status"] == "NO_EXACT_MORPHISM_FOUND"
    assert api.get_shared_research_organ_experiences()["count"] == 2
    state = _load_state(api.runtime.external_state_path("universal_knowledge_state"))
    assert [r["source_status"] for r in state["research_organ_experiences"]] == [
        "EXACT_MORPHISM_DISCOVERED", "NO_EXACT_MORPHISM_FOUND"]
    assert state["digest"] == digest_payload({k:v for k,v in state.items() if k != "digest"})
    assert state["research_organ_experiences"][0]["source_receipt"]["source"] == source
    assert state["research_organ_experiences"][0]["source_receipt"]["target"] == target
    assert state["research_organ_experiences"][0]["source_receipt"]["exact_discovery"] == old
    incomplete = {"primitive": {**target["primitive"], "operations": {
        **target["primitive"]["operations"], "update": {
            "tau": target["primitive"]["operations"]["update"]["tau"]}}}}
    with pytest.raises(ValueError, match="identical action signatures"):
        api.discover_and_retain_phi_morphism(source=source, target=incomplete)
    assert api.get_shared_research_organ_experiences()["count"] == 2
    assert all(not r["world_attested"] and not r["scientific_promotion"]
               for r in state["research_organ_experiences"])
    assert "discover_phi_morphism" in api.READ_TOOLS
    assert "discover_and_retain_phi_morphism" in api.MUTATION_TOOLS


def test_continuous_exact_morphism_discovery_and_retention_without_enumeration(tmp_path, monkeypatch):
    """Real-axis conjugacies; freeze before independent dynamics; reuse shared organ."""
    import sympy as sp
    from source.lawspace.api import LawSpaceAPI
    from source.lawspace.knowledge_evolution import _load_state

    monkeypatch.setenv("PHI_STATE_DIR", str(tmp_path))
    api=LawSpaceAPI(ROOT)
    a={"continuous":{"coordinates":["x","y","z"],
        "observed_coordinates":["x","y"],
        "vector_field":["y","-x-2*x*z","x*y"]}}
    b={"continuous":{"coordinates":["u","v","w"],
        "observed_coordinates":["u","v"],
        "vector_field":["v","-u-u**3-2*u*w","0"]},"max_latent_degree":2}
    c={"continuous":{"coordinates":["x","y","z"],
        "observed_coordinates":["x","y"],
        "vector_field":["y","-x-2*x*z-2*x**2*y",
                        "x**2-y**2+2*x**2*z+2*x**3*y"]}}
    d={"continuous":{"coordinates":["u","v","w"],
        "observed_coordinates":["u","v"],
        "vector_field":["v","-u-2*u*w","0"]},"max_latent_degree":2}
    forged={"continuous":{**a["continuous"],"vector_field":["y","-x-2*x*z+x**5","x*y"]}}
    expected=[(a,b,"-x**2/2 + z"),(c,d,"x*y + z")]
    for source,target,latent in expected:
        result=api.discover_phi_morphism(source=source,target=target)
        assert result["status"] == "EXACT_CONTINUOUS_POLYNOMIAL_MORPHISM_DISCOVERED"
        assert result["morphism"]["mapping"][-1] == latent
        assert result["morphism"]["exact_residuals"] == ["0","0","0"]
        assert result["morphism"]["jacobian_determinant"] == "1"
        assert result["method"] == "EXACT_COEFFICIENT_LINEAR_ALGEBRA_NO_MAP_ENUMERATION"
        assert result["morphism"]["certificate"]["linear_rank"] == 6
        # Independent hidden action: not used to determine any coefficients.
        x,y,z=sp.symbols("x y z")
        u,v,w=sp.symbols("u v w")
        T=sp.sympify(result["morphism"]["mapping"][-1],locals={"x":x,"y":y,"z":z})
        Fx,Fy=(x,-y) if source is a else (x,y)
        Fz=x*x if source is a else -2*x*y
        assert sp.expand(sp.diff(T,x)*Fx+sp.diff(T,y)*Fy+sp.diff(T,z)*Fz)==0
        # A perturbed held-out intervention falsifies the same frozen mapping.
        assert sp.expand(sp.diff(T,x)*Fx+sp.diff(T,y)*Fy+
                         sp.diff(T,z)*(Fz+1)) == 1
        txn=api.discover_and_retain_phi_morphism(source=source,target=target)
        assert txn["knowledge_commit"]["status"]=="RESEARCH_ORGAN_EXPERIENCE_COMMITTED"
        assert txn["discovery"]==result
    # A non-conserved hidden coordinate must also be transported, not only I'=0.
    decaying={"continuous":{"coordinates":["x","y","z"],
        "observed_coordinates":["x","y"],
        "vector_field":["y","-x-2*x*z+x**3","-z+x**2/2+x*y"]}}
    decay_target={"continuous":{"coordinates":["u","v","w"],
        "observed_coordinates":["u","v"],
        "vector_field":["v","-u-2*u*w","-w"]},"max_latent_degree":2}
    dynamic=api.discover_and_retain_phi_morphism(source=decaying,target=decay_target)
    assert dynamic["status"] == "EXACT_CONTINUOUS_POLYNOMIAL_MORPHISM_DISCOVERED"
    assert dynamic["discovery"]["morphism"]["mapping"][-1] == "-x**2/2 + z"
    assert dynamic["discovery"]["morphism"]["exact_residuals"] == ["0","0","0"]
    assert dynamic["knowledge_commit"]["status"] == "RESEARCH_ORGAN_EXPERIENCE_COMMITTED"
    rejected=api.discover_and_retain_phi_morphism(source=forged,target=b)
    assert rejected["status"] == "NO_TRIANGULAR_POLYNOMIAL_MORPHISM_WITHIN_DEGREE"
    assert rejected["discovery"]["claim_boundary"]["no_global_morphism_claim"]
    assert api.get_shared_research_organ_experiences()["count"]==4
    state=_load_state(api.runtime.external_state_path("universal_knowledge_state"))
    assert len(state["research_organ_experiences"])==4
    assert state["research_organ_experiences"][0]["source_receipt"]["source"]==a
    assert state["research_organ_experiences"][1]["source_receipt"]["target"]==d
    assert state["research_organ_experiences"][2]["source_receipt"]["source"]==decaying
    assert state["research_organ_experiences"][3]["source_receipt"]["source"]==forged
    with pytest.raises(ValueError):
        api.discover_phi_morphism(source={"continuous":{**a["continuous"],
              "vector_field":["y","__import__('os').system('false')","x*y"]}},target=b)


def test_unpaired_koopman_morphism_global_conjugacy_and_negative_gate(tmp_path, monkeypatch):
    """No ordered observable correspondence, no shear template or formula input."""
    import sympy as sp
    from source.lawspace.api import LawSpaceAPI
    monkeypatch.setenv("PHI_STATE_DIR", str(tmp_path))
    api = LawSpaceAPI(ROOT)
    source = {"continuous": {"coordinates": ["x", "y"],
               "vector_field": ["-5*x-2*y-(x+y)**2", "4*x+y+(x+y)**2"]}}
    # Damped oscillator in physical position and velocity, not normal coordinates.
    target = {"continuous": {"coordinates": ["q", "p"],
               "vector_field": ["p", "-3*q-4*p"]},"max_morphism_degree": 2}
    result = api.discover_phi_morphism(source=source, target=target)
    assert result["status"] == "EXACT_UNPAIRED_CONTINUOUS_MORPHISM_DISCOVERED"
    cert = result["morphism"]
    assert cert["certificate"]["global_two_sided_inverse_verified"] is True
    assert cert["exact_residuals"] == ["0", "0"]
    assert cert["jacobian_determinant"] == "-1/4"
    assert cert["inverse"] is not None
    assert result["method"] == "LIE_SPECTRAL_LINEAR_NULLSPACE_NO_COORDINATE_PAIRING"
    # Frozen map tested independently on states not used by symbolic discovery.
    x,y = sp.symbols("x y")
    T = sp.Matrix([sp.sympify(q,locals={"x":x,"y":y}) for q in cert["mapping"]])
    assert sp.simplify(sp.det(T.jacobian([x,y])) + sp.Rational(1,4)) == 0
    for a,b in [(sp.Rational(1,7),sp.Rational(-2,5)),(sp.Rational(-3,2),sp.Rational(5,4))]:
        assert all(z.is_Rational for z in T.subs({x:a,y:b}))
    # Falsification: alteration of the source field must not be certified.
    perturbed = {"continuous": {**source["continuous"],
                  "vector_field": ["-5*x-2*y-(x+y)**2+x**4", "4*x+y+(x+y)**2"]}}
    killed = api.discover_phi_morphism(source=perturbed, target=target)
    assert killed["status"] != result["status"]
    assert not killed["claim_boundary"]["morphism_established"]
    # Genuine pipeline transaction and its prior exact evidence retention.
    saved=api.discover_and_retain_phi_morphism(source=source,target=target)
    assert saved["knowledge_commit"]["status"] == "RESEARCH_ORGAN_EXPERIENCE_COMMITTED"
    assert saved["discovery"] == result
    assert api.get_shared_research_organ_experiences()["count"] == 1


def test_unpaired_morphism_fails_closed_on_ambiguous_target(tmp_path, monkeypatch):
    from source.lawspace.api import LawSpaceAPI
    monkeypatch.setenv("PHI_STATE_DIR",str(tmp_path))
    api=LawSpaceAPI(ROOT)
    source={"continuous":{"coordinates":["x","y"],"vector_field":["-x","-2*y"]}}
    target={"continuous":{"coordinates":["q","p"],"vector_field":["-q","-2*p"],
               },"max_morphism_degree":2}
    result=api.discover_phi_morphism(source=source,target=target)
    assert result["status"] == "AMBIGUOUS_OR_ABSENT_KOOPMAN_EIGENFUNCTION"
    assert result["claim_boundary"]["morphism_established"] is False
    # Plain 1st-degree recovers exact unpaired linear conjugacy without resonance.
    target["max_morphism_degree"]=1
    good=api.discover_phi_morphism(source=source,target=target)
    assert good["status"]=="EXACT_UNPAIRED_CONTINUOUS_MORPHISM_DISCOVERED"

# Math-Only external ChatGPT / MCP integration. These do not replace historical
# neural tests: the latter belong to the intentionally retired FULL profile.
def test_math_only_mcp_status_and_read_only_dynamics_do_not_write_resident_state(tmp_path, monkeypatch):
    from interfaces.atlas_mcp_gateway import AtlasMCPBridge
    monkeypatch.setenv('PHI_STATE_DIR', str(tmp_path))
    bridge = AtlasMCPBridge(ROOT)
    status = bridge.system_status()
    assert status['startup_health']['status'] == 'PASS_STARTUP_HEALTH'
    assert all(status['startup_health']['checks'].values())
    spec = {'kind': 'polynomial_flow', 'coordinates': ['x', 'y'],
            'evolution': {'x': 'y', 'y': '-x'}}
    receipt = bridge.research('Investigate finite oscillator invariant',
                              dynamics_specification=spec, research_budget=8)
    assert receipt['schema'] == 'atlas-mcp-dynamics-research-view/v1'
    assert receipt['status'] == 'SELECTED_EXISTING_METHOD_EXECUTED'
    assert receipt['born_integrals']
    assert receipt['generated_candidate_id']
    assert receipt['persistent_external_memory']['status'] == 'READ_ONLY_RESEARCH'
    assert receipt['sealed_archives_modified'] is False
    assert not list(tmp_path.rglob('*.json'))


def test_math_only_mcp_external_action_freeze_then_exact_execution(tmp_path, monkeypatch):
    from interfaces.atlas_mcp_gateway import AtlasMCPBridge
    monkeypatch.setenv('PHI_STATE_DIR', str(tmp_path))
    bridge = AtlasMCPBridge(ROOT)
    spec = {'kind': 'polynomial_flow', 'coordinates': ['x', 'y'],
            'evolution': {'x': 'y', 'y': '-x'}, 'adaptive_action_selection': True}
    first = bridge.research('Freeze mathematical actions', dynamics_specification=spec,
                            research_budget=8, detail_level='full')
    first_plan = first['executed_research']['preaction_mathematical_navigation']
    assert first_plan['decision']['status'] == 'EXTERNAL_CHATGPT_SELECTION_PENDING'
    assert first_plan['actions_executed'] == 0
    action_ids = [a['action_id'] for a in first_plan['frontier']['actions']]
    assert len(action_ids) >= 2
    selected = {**spec, 'external_selected_action_id': action_ids[0],
                'expected_action_frontier_digest': first_plan['frontier']['digest']}
    second = bridge.research('Freeze mathematical actions', dynamics_specification=selected,
                             research_budget=8, detail_level='full')
    executed = second['executed_research']['preaction_mathematical_navigation']
    assert executed['decision']['status'] == 'EXTERNAL_ACTION_ID_ACCEPTED'
    assert executed['decision']['selected_action_id'] == action_ids[0]
    assert {a['action_id'] for a in executed['decision']['ranked_actions']} == set(action_ids)
    assert executed['execution']['frontier_digest'] == first_plan['frontier']['digest']
    assert executed['actions_executed'] > 0
    assert executed['execution']['proof_scope'] == 'EXACT_FINITE_POLYNOMIAL_LIE_KERNEL'
    assert not list(tmp_path.rglob('*.json'))


def test_math_only_mcp_commit_preserves_two_research_candidates(tmp_path, monkeypatch):
    import json
    from interfaces.atlas_mcp_gateway import AtlasMCPBridge
    monkeypatch.setenv('PHI_STATE_DIR', str(tmp_path))
    one = AtlasMCPBridge(ROOT).research(
        'Independent math one', dynamics_specification={
            'kind': 'polynomial_flow', 'coordinates': ['x', 'y'],
            'evolution': {'x': 'y', 'y': '-x'}},
        research_budget=8, commit_resident_state=True)
    assert one['persistent_external_memory']['imported_candidate_count'] == 1
    path = Path(one['persistent_external_memory']['state_commit']['path'])
    assert path.is_file() and path.resolve().is_relative_to(tmp_path.resolve())
    assert one['scientific_computation']['independent_world_attestation'] is False
    assert one['scientific_computation']['canonical_law_promotion'] is False
    two = AtlasMCPBridge(ROOT).research(
        'Independent math two', dynamics_specification={
            'kind': 'polynomial_flow', 'coordinates': ['x', 'y', 'z'],
            'evolution': {'x': 'y', 'y': '-x-2*x*z', 'z': 'x*y'}},
        research_budget=16, commit_resident_state=True)
    assert two['persistent_external_memory']['archived_candidate_count'] == 2
    assert two['generated_candidate_id'] != one['generated_candidate_id']
    saved = json.loads(path.read_text(encoding='utf-8'))
    ids = {r['candidate_id'] for r in saved['entries'].values()}
    assert {one['generated_candidate_id'], two['generated_candidate_id']} <= ids
    assert all(r['epistemic_status'] == 'CANDIDATE_ACTIVE_NEEDS_PROOF' for r in saved['entries'].values())
    assert all(r['native_mathematical_candidate']['claim_boundary']['theorem_proved'] is False
               for r in saved['entries'].values())
    assert len(saved['scientific_computations']) == 2
    assert all(c['evidence_scope'] == 'RESEARCH_LOCAL_COMPUTATION'
               for c in saved['scientific_computations'])


def test_math_only_official_mcp_v2_stdio_roundtrip_and_cold_restart(tmp_path):
    """Real MCP v2 client -> separate stdio server -> Atlas -> cold-restart state.

    This is *not* a mocked MCP check. When the external SDK is absent, pytest
    reports SKIPPED and the wire transport must remain UNQUALIFIED.
    """
    import asyncio
    import importlib.util
    import sys
    import pytest

    if importlib.util.find_spec('mcp') is None:
        pytest.skip('OFFICIAL_MCP_SDK_NOT_INSTALLED: wire-level MCP is not qualified')
    from mcp import Client, StdioServerParameters

    params = StdioServerParameters(
        command=sys.executable,
        args=['-B', str(ROOT / 'interfaces' / 'atlas_mcp_gateway.py'), '--transport', 'stdio'],
        env={'PHI_STATE_DIR': str(tmp_path), 'PYTHONDONTWRITEBYTECODE': '1',
             'PYTHONPATH': str(ROOT)},
    )
    spec_one = {'kind': 'polynomial_flow', 'coordinates': ['x', 'y'],
                'evolution': {'x': 'y', 'y': '-x'}}
    spec_two = {'kind': 'polynomial_flow', 'coordinates': ['x', 'y', 'z'],
                'evolution': {'x': 'y', 'y': '-x-2*x*z', 'z': 'x*y'}}

    async def invoke(client, name, arguments):
        result = await client.call_tool(name, arguments)
        assert not result.is_error, (name, result.content)
        data = result.structured_content
        assert isinstance(data, dict), (name, data)
        # SDK 2.x emits dict results as plain structured objects.
        return data

    async def roundtrip():
        async with Client(params) as client:
            tools = await client.list_tools()
            assert {tool.name for tool in tools.tools} == {
                'atlas_system_status', 'atlas_search_knowledge',
                'atlas_diagnose_multiaxis_operator_genesis',
                'atlas_nse_signed_interband',
                'atlas_research', 'atlas_research_and_learn'}
            status = await invoke(client, 'atlas_system_status', {})
            assert status['startup_health']['status'] == 'PASS_STARTUP_HEALTH'
            search = await invoke(client, 'atlas_search_knowledge', {'query': 'mass', 'limit': 2})
            assert search is not None
            preview = await invoke(client, 'atlas_research', {
                'question': 'MCP read-only oscillator invariant',
                'dynamics_specification': spec_one, 'research_budget': 8})
            assert preview['persistent_external_memory']['status'] == 'READ_ONLY_RESEARCH'
            assert not list(tmp_path.rglob('*.json'))
            first = await invoke(client, 'atlas_research_and_learn', {
                'question': 'MCP committed oscillator invariant',
                'dynamics_specification': spec_one, 'research_budget': 8})
            assert first['persistent_external_memory']['imported_candidate_count'] == 1
            first_id = first['generated_candidate_id']
        # New subprocess and MCP session must reopen the same external Resident state.
        async with Client(params) as client:
            second = await invoke(client, 'atlas_research_and_learn', {
                'question': 'MCP committed 3D polynomial invariant',
                'dynamics_specification': spec_two, 'research_budget': 16})
            assert second['persistent_external_memory']['archived_candidate_count'] == 2
            assert second['generated_candidate_id'] != first_id
        import json
        saved = list(tmp_path.rglob('*.json'))
        assert saved
        assert any(first_id in p.read_text(encoding='utf-8') for p in saved)
        assert any(second['generated_candidate_id'] in p.read_text(encoding='utf-8') for p in saved)

    asyncio.run(roundtrip())

# Atlas Next: these exercise the single existing portfolio owner and its public MCP bridge.
# They deliberately do not introduce an alternative research engine or memory owner.
def test_atlas_next_replay_cas_idempotency_and_cold_restart(tmp_path, monkeypatch):
    import json
    import pytest
    from interfaces.atlas_mcp_gateway import AtlasMCPBridge
    from source.organs.research.research_cycle import PersistentResearchPortfolioOwner
    monkeypatch.setenv('PHI_STATE_DIR', str(tmp_path))
    spec = {'kind': 'polynomial_flow', 'coordinates': ['x', 'y'],
            'evolution': {'x': 'y', 'y': '-x'}}
    bridge = AtlasMCPBridge(ROOT)
    initial = bridge.scientific_state()
    assert initial['revision_token'] == 'ATLAS_EMPTY_PORTFOLIO'
    first = bridge.research('Atlas Next exact oscillator', dynamics_specification=spec,
                            research_budget=8, commit_resident_state=True,
                            idempotency_key='atlas-next-osc-1',
                            expected_portfolio_digest=initial['revision_token'])
    transition = first['scientific_state_transition']
    assert first['status'] == 'SELECTED_EXISTING_METHOD_EXECUTED'
    assert transition['after']['replay']['replay_verified']
    assert transition['after']['candidate_count'] == 1
    assert transition['after']['event_count'] == 1
    assert not transition['after']['canonical_law_promotion_executed']
    # A brand new bridge reads the same immutable lineage and never recomputes a retry.
    restarted = AtlasMCPBridge(ROOT)
    assert restarted.scientific_state(verify_replay=True)['event_head'] == transition['after']['event_head']
    # Different interpreter, not merely a second object in the same process.
    import os, sys, subprocess
    environment = dict(os.environ, PHI_STATE_DIR=str(tmp_path), PYTHONDONTWRITEBYTECODE='1')
    subprocess_result = subprocess.run(
        [sys.executable, '-B', '-c',
         'import json; from interfaces.atlas_mcp_gateway import AtlasMCPBridge; '
         'print(json.dumps(AtlasMCPBridge().scientific_state(verify_replay=True)))'],
        cwd=ROOT, env=environment, check=True, capture_output=True, text=True,
    )
    assert json.loads(subprocess_result.stdout)['event_head'] == transition['after']['event_head']
    replay = restarted.research('Atlas Next exact oscillator', dynamics_specification=spec,
                                 research_budget=8, commit_resident_state=True,
                                 idempotency_key='atlas-next-osc-1',
                                 expected_portfolio_digest=initial['revision_token'])
    assert replay['status'] == 'RESEARCH_PORTFOLIO_ALREADY_COMMITTED'
    assert replay['new_research_executed'] is False
    assert restarted.scientific_state()['event_count'] == 1
    with pytest.raises(ValueError, match='idempotency key reused'):
        restarted.research('Different question', dynamics_specification=spec,
                           research_budget=8, commit_resident_state=True,
                           idempotency_key='atlas-next-osc-1')
    with pytest.raises(ValueError, match='STALE_SCIENTIFIC_STATE'):
        restarted.research('Different question', dynamics_specification=spec,
                           research_budget=8, commit_resident_state=True,
                           expected_portfolio_digest=initial['revision_token'])
    owner = PersistentResearchPortfolioOwner(restarted.api.runtime)
    state = owner.load()
    assert owner.verify_replay()['theorems_proved_by_journal'] == 0
    assert all(x['epistemic_status'] == 'CANDIDATE_ACTIVE_NEEDS_PROOF'
               for x in state['entries'].values())
    assert all(e['evidence_scope'] == 'RESEARCH_LOCAL_NOT_A_THEOREM'
               for e in state['scientific_event_journal']['events'])
    # Even a recomputed outer checksum cannot conceal an inconsistent event replay.
    corrupted = json.loads(owner.path.read_text(encoding='utf-8'))
    corrupted['epoch'] = 999
    from source.organs.foundation.schema import digest_payload, canonical_json
    corrupted['digest'] = digest_payload({k:v for k,v in corrupted.items() if k != 'digest'})
    owner.path.write_text(canonical_json(corrupted)+'\n',encoding='utf-8')
    with pytest.raises(ValueError, match='replayed scientific state'):
        owner.verify_replay()


def test_atlas_next_legacy_portfolio_migration_preserves_history(tmp_path, monkeypatch):
    from source.organs.research.research_cycle import PersistentResearchPortfolioOwner
    from source.organs.foundation.schema import canonical_json, digest_payload
    from source.lawspace.runtime import LawSpaceRuntime
    monkeypatch.setenv('PHI_STATE_DIR', str(tmp_path))
    owner = PersistentResearchPortfolioOwner(LawSpaceRuntime(ROOT))
    previous = owner._fresh()
    previous['entries'] = {'NEGATIVE-X': {
        'candidate_id': 'NEGATIVE-X', 'epistemic_status': 'FORM_FALSIFIED_CANDIDATE_PRESERVED',
        'falsification_count': 1}}
    old_digest = digest_payload(previous)
    owner.path.parent.mkdir(parents=True, exist_ok=True)
    owner.path.write_text(canonical_json({**previous, 'digest': old_digest})+'\n', encoding='utf-8')
    assert owner.verify_replay()['status'] == 'LEGACY_PROVENANCE_INCOMPLETE'
    next_state = owner.load()
    next_state['epoch'] = 1
    receipt = owner.commit(next_state, expected_digest=old_digest,
                           event_type='RESEARCH_EPOCH_PLANNED',
                           idempotency_key='migration-1', request_digest=digest_payload('migration-1'))
    assert receipt['status'] == 'PERSISTENT_RESEARCH_PORTFOLIO_COMMITTED'
    assert owner.verify_replay()['replay_verified']
    restored = owner.load()
    assert restored['scientific_event_journal']['genesis'] == previous
    assert restored['entries']['NEGATIVE-X']['epistemic_status'] == 'FORM_FALSIFIED_CANDIDATE_PRESERVED'
    dropped = owner.load()
    dropped['entries'] = {}
    with pytest.raises(ValueError, match='candidate/cursor deletion refused'):
        owner.commit(dropped,expected_digest=restored['digest'])


def test_atlas_next_competing_commits_never_lose_an_epoch(tmp_path, monkeypatch):
    from source.organs.research.research_cycle import PersistentResearchPortfolioOwner
    from source.lawspace.runtime import LawSpaceRuntime
    import pytest
    monkeypatch.setenv('PHI_STATE_DIR', str(tmp_path))
    first = PersistentResearchPortfolioOwner(LawSpaceRuntime(ROOT))
    second = PersistentResearchPortfolioOwner(LawSpaceRuntime(ROOT))
    snapshot_a = first.load()
    snapshot_b = second.load()
    snapshot_a['epoch'] = 1
    snapshot_b['epoch'] = 2
    a = first.commit(snapshot_a,expected_digest=None,event_type='RESEARCH_EPOCH_PLANNED')
    assert a['revision'] == 1
    with pytest.raises(ValueError,match='STALE_SCIENTIFIC_STATE'):
        second.commit(snapshot_b,expected_digest=None,event_type='RESEARCH_EPOCH_PLANNED')
    assert first.verify_replay()['event_count'] == 1
    assert first.load()['epoch'] == 1


def test_atlas_next_authoritative_api_refuses_forged_frozen_request(tmp_path, monkeypatch):
    import pytest
    from source.lawspace.api import LawSpaceAPI
    monkeypatch.setenv('PHI_STATE_DIR',str(tmp_path))
    api = LawSpaceAPI(ROOT)
    with pytest.raises(ValueError, match='request freeze digest mismatch'):
        api.run_autonomous_research({
            'question': 'Protected mathematical request',
            'dynamics_specification': {'kind': 'polynomial_flow',
                                       'coordinates': ['x'], 'evolution': {'x': '0'}},
            'commit_resident_state': True,
            'idempotency_key': 'forged-digest',
            'request_digest': 'not a verified frozen request digest',
        })
    assert not list(tmp_path.rglob('*.json'))


def test_atlas_next_computation_contract_rejects_corrupted_claims(tmp_path, monkeypatch):
    """A mathematical result is not a theorem, even if a client rehashes it."""
    from interfaces.atlas_mcp_gateway import AtlasMCPBridge
    from source.organs.research.research_cycle import PersistentResearchPortfolioOwner
    from source.organs.foundation.schema import digest_payload
    import copy
    monkeypatch.setenv("PHI_STATE_DIR", str(tmp_path))
    bridge = AtlasMCPBridge(ROOT)
    read = bridge.research("Finite polynomial identity", dynamics_specification={
        "kind": "polynomial_flow", "coordinates": ["x", "y"],
        "evolution": {"x": "y", "y": "-x"}},
        research_budget=8, detail_level="full", commit_resident_state=True)
    record = read["executed_research"]["scientific_computation"]
    candidate = read["executed_research"]["generated_candidate"]
    from source.organs.foundation.schema import ScientificComputationReceipt
    ScientificComputationReceipt.verify(record, candidate=candidate)
    owner = PersistentResearchPortfolioOwner(bridge.api.runtime)
    current = owner.load()
    assert owner.verify_replay()["scientific_computation_count"] == 1
    for field, value in (("pde_theorem_proved", True),
                         ("evidence_scope", "INDEPENDENT_WORLD_THEOREM"),
                         ("candidate_digest", "0" * 64)):
        injected = copy.deepcopy(current)
        injected["scientific_computations"][0][field] = value
        injected["scientific_computations"][0]["digest"] = digest_payload({
            k: v for k, v in injected["scientific_computations"][0].items() if k != "digest"})
        with pytest.raises(ValueError):
            owner.commit(injected, expected_digest=current["digest"])
        assert owner.load()["digest"] == current["digest"]


def test_atlas_next_unsigned_world_report_cannot_promote_candidate(tmp_path, monkeypatch):
    from source.organs.foundation.schema import digest_payload
    from source.organs.research.research_cycle import PersistentResearchPortfolioOwner
    from source.lawspace.runtime import LawSpaceRuntime
    monkeypatch.setenv("PHI_STATE_DIR", str(tmp_path))
    owner = PersistentResearchPortfolioOwner(LawSpaceRuntime(ROOT))
    report = {"candidate_id": "C-LOCAL", "world_id": "W-CLAIMED",
              "status": "PASS_INDEPENDENT_WORLD", "world_kind": "REAL_DATA",
              "owner": "CANDIDATE-WORLD-BINDING/1.3.0"}
    report["digest"] = digest_payload(report)
    plan = owner.plan(question="Is the local claim independently attested?",
                      eligible_candidates=[{"candidate_id": "C-LOCAL", "rank": 1}],
                      ranked_candidate_ids=["C-LOCAL"], active_budget=5,
                      world_receipts=[report], persist=True)
    assert plan["world_receipt_count"] == 1
    state = owner.load()
    entry = state["entries"]["C-LOCAL"]
    assert entry["support_count"] == 0 and entry["falsification_count"] == 0
    assert entry["epistemic_status"] == "CANDIDATE_REQUIRES_INDEPENDENT_WORLD_ATTESTATION"
    assert state["world_receipts"][0]["evidence_scope"] == "UNATTESTED_SOURCE_RECEIPT"
    assert owner.verify_replay()["world_receipt_count"] == 1


def test_atlas_scientific_world_report_lossless_binding_and_atomic_ingress(tmp_path, monkeypatch):
    from source.lawspace.runtime import LawSpaceRuntime
    from source.organs.foundation.schema import ScientificWorldReport, digest_payload
    from source.organs.research.research_cycle import PersistentResearchPortfolioOwner
    monkeypatch.setenv("PHI_STATE_DIR", str(tmp_path))
    owner = PersistentResearchPortfolioOwner(LawSpaceRuntime(ROOT))
    source = {"owner": "PHI-LONG-HORIZON-BLIND-SCIENTIFIC-CYCLE/1.0.0",
              "candidate_id": "EXP-1", "world_id": "W-1",
              "status": "FORM_FALSIFIED", "measurement_digest": digest_payload("m1"),
              "epoch_freeze_digest": digest_payload("frozen-before-m1")}
    source["digest"] = digest_payload(source)
    record = ScientificWorldReport(source).seal()
    ScientificWorldReport.verify(record)
    assert record["source_receipt"] == source
    assert record["independent_world_attestation"] is False
    assert record["frozen_experiment_digest"] == source["epoch_freeze_digest"]
    assert record["measurement_digest"] == source["measurement_digest"]
    forged = {**record, "independent_world_attestation": True}
    with pytest.raises(ValueError):
        ScientificWorldReport.verify(forged)
    first = owner.plan(question="freeze first", eligible_candidates=[{"candidate_id": "EXP-1"}],
                       ranked_candidate_ids=["EXP-1"], active_budget=5,
                       world_receipts=[source], persist=True)
    assert first["world_receipt_count"] == 1
    committed = owner.load()
    assert owner.verify_replay()["world_receipt_count"] == 1
    assert committed["entries"]["EXP-1"]["world_count"] == 1
    assert committed["entries"]["EXP-1"]["falsification_count"] == 0
    assert committed["entries"]["EXP-1"]["support_count"] == 0
    assert committed["world_receipts"][0] == record
    second = owner.plan(question="freeze first", eligible_candidates=[{"candidate_id": "EXP-1"}],
                        ranked_candidate_ids=["EXP-1"], active_budget=5,
                        world_receipts=[source], persist=True)
    assert second["world_receipt_count"] == 1
    assert owner.load()["entries"]["EXP-1"]["world_count"] == 1
    corrupted = owner.load()
    corrupted["world_receipts"].append({**record, "independent_world_attestation": True})
    corrupted["entries"]["EXP-1"]["world_count"] += 1
    with pytest.raises(ValueError, match="world report binding"):
        owner.commit(corrupted, expected_digest=corrupted["digest"])
    assert owner.verify_replay()["world_receipt_count"] == 1


def test_atlas_experimental_outbox_append_only_cas_restart_and_recovery(tmp_path, monkeypatch):
    import json
    from source.lawspace.runtime import LawSpaceRuntime
    from source.organs.foundation.schema import digest_payload
    from source.organs.research.long_horizon_scientific_cycle import LongHorizonSessionLedgerOwner
    from source.organs.research.research_cycle import PersistentResearchPortfolioOwner
    from interfaces.atlas_mcp_gateway import AtlasMCPBridge
    monkeypatch.setenv("PHI_STATE_DIR", str(tmp_path))
    runtime = LawSpaceRuntime(ROOT)
    path = runtime.external_state_path("phi_long_horizon_session")
    ledger = LongHorizonSessionLedgerOwner(path)
    assert not path.exists()
    initial = ledger.load()
    evidence = {"owner": "PHI-LONG-HORIZON-BLIND-SCIENTIFIC-CYCLE/1.0.0",
                "candidate_id": "EXP-OUTBOX", "world_id": "BLIND-1",
                "status": "CONSISTENT_WITH_PREDICTION",
                "measurement_digest": digest_payload("measurement"),
                "epoch_freeze_digest": digest_payload("frozen")}
    evidence["digest"] = digest_payload(evidence)
    written = dict(initial)
    written["candidate_world_receipts"] = [evidence]
    written["measurement_receipts"] = [{"receipt": "measurement"}]
    written["transitions"] = [{"epoch": 1}]
    ledger.commit(written)
    assert AtlasMCPBridge(ROOT).scientific_state()["experimental_outbox_pending_count"] == 1
    # Two in-flight instances with the same cursor cannot both overwrite data.
    stale = ledger.load()
    fresh = ledger.load()
    fresh["heartbeat_count"] = 1
    ledger.commit(fresh)
    stale["heartbeat_count"] = 2
    with pytest.raises(ValueError, match="STALE_LONG_HORIZON_STATE"):
        ledger.commit(stale)
    # Ingest through the actual scientific owner; one atomic journal event.
    portfolio = PersistentResearchPortfolioOwner(runtime)
    result = portfolio.plan(question="outbox", eligible_candidates=[{"candidate_id": "EXP-OUTBOX"}],
                            ranked_candidate_ids=["EXP-OUTBOX"], active_budget=5,
                            world_receipts=ledger.load()["candidate_world_receipts"], persist=True)
    assert result["world_receipt_count"] == 1
    assert AtlasMCPBridge(ROOT).scientific_state(verify_replay=True)["experimental_outbox_pending_count"] == 0
    assert ledger.load()["candidate_world_receipts"] == [evidence]
    # A consumer retry is idempotent; the producer is not erased on success.
    portfolio.plan(question="outbox", eligible_candidates=[{"candidate_id": "EXP-OUTBOX"}],
                   ranked_candidate_ids=["EXP-OUTBOX"], active_budget=5,
                   world_receipts=ledger.load()["candidate_world_receipts"], persist=True)
    assert len(portfolio.load()["world_receipts"]) == 1
    assert portfolio.load()["entries"]["EXP-OUTBOX"]["world_count"] == 1
    # Even a recomputed overall checksum cannot hide a corrupt native report.
    damaged = ledger.load()
    damaged["candidate_world_receipts"][0]["status"] = "PASS_WORLD_FAKE"
    damaged["state_digest"] = digest_payload({k: v for k,v in damaged.items() if k != "state_digest"})
    path.write_text(json.dumps(damaged), encoding="utf-8")
    with pytest.raises(ValueError, match="world report checksum mismatch"):
        ledger.load()
    with pytest.raises(ValueError, match="world report checksum mismatch"):
        AtlasMCPBridge(ROOT).scientific_state()


def test_atlas_math_only_mcp_research_imports_postfreeze_outbox_in_same_scientific_event(tmp_path, monkeypatch):
    """Real existing mathematical owner -> one signed-local journal transaction.

    The experiment is an explicitly UNATTESTED qualification control; the test
    certifies ingestion/replay, not the reality or truth of a physical result.
    """
    from interfaces.atlas_mcp_gateway import AtlasMCPBridge
    from source.organs.foundation.schema import digest_payload
    from source.organs.research.long_horizon_scientific_cycle import LongHorizonSessionLedgerOwner
    from source.organs.research.research_cycle import PersistentResearchPortfolioOwner
    monkeypatch.setenv('PHI_STATE_DIR', str(tmp_path))
    b = AtlasMCPBridge(ROOT)
    question = 'Exact oscillator with frozen test world'
    spec = {'kind': 'polynomial_flow', 'coordinates': ['x', 'y'],
            'evolution': {'x': 'y', 'y': '-x'}}
    preview = b.research(question, dynamics_specification=spec,
                         research_budget=8, detail_level='full')
    cid = preview['executed_research']['generated_candidate']['candidate_id']
    source = LongHorizonSessionLedgerOwner(
        b.api.runtime.external_state_path('phi_long_horizon_session'))
    initial = source.load()
    claim = {'owner': 'PHI-LONG-HORIZON-BLIND-SCIENTIFIC-CYCLE/1.0.0',
             'candidate_id': cid, 'world_id': 'TEST-WORLD-NOT-ATTESTED',
             'status': 'FORM_FALSIFIED', 'measurement_digest': digest_payload('observed'),
             'epoch_freeze_digest': digest_payload('frozen')}
    claim['digest'] = digest_payload(claim)
    initial['candidate_world_receipts'] = [claim]
    source.commit(initial)
    assert b.scientific_state()['experimental_outbox_pending_count'] == 1
    assert b.scientific_state()['candidate_count'] == 0
    done = b.research(question, dynamics_specification=spec, research_budget=8,
                      detail_level='full', commit_resident_state=True,
                      idempotency_key='research-and-experiment-1')
    memory = done['executed_research']['persistent_external_memory']
    assert memory['scientific_computation_recorded']
    assert memory['world_report_count'] == 1
    state = b.scientific_state(verify_replay=True)
    assert state['event_count'] == 1
    assert state['candidate_count'] == state['world_receipt_count'] == 1
    assert state['scientific_computation_count'] == 1
    assert state['experimental_outbox_pending_count'] == 0
    ledger = PersistentResearchPortfolioOwner(b.api.runtime).load()
    event = ledger['scientific_event_journal']['events'][0]
    assert {'world_receipts', 'entries', 'scientific_computations'} <= set(event['delta'])
    assert ledger['entries'][cid]['world_count'] == 1
    assert ledger['entries'][cid]['falsification_count'] == 0
    assert ledger['world_receipts'][0]['independent_world_attestation'] is False
    retry = AtlasMCPBridge(ROOT).research(
        question, dynamics_specification=spec, research_budget=8,
        commit_resident_state=True, idempotency_key='research-and-experiment-1')
    assert retry['new_research_executed'] is False
    assert AtlasMCPBridge(ROOT).scientific_state()['event_count'] == 1


def test_math_only_grounded_external_world_action_uses_frozen_calibrated_frontier(tmp_path):
    """The outside intelligence may choose only an already calibrated action."""
    from types import SimpleNamespace
    from source.ai.resident_cognitive import ResidentCognitiveOrganism
    from source.organs.foundation.schema import digest_payload

    actions = [{"action_id":"A","kind":"PROBE"}, {"action_id":"B","kind":"PROBE"}]
    frozen = {"schema":"test-frozen-action/v1", "action_frontier":actions}
    frozen["digest"] = digest_payload(frozen)
    baseline = {
        "selected_action":actions[0],
        "learned_likelihood_receipt":{"likelihoods":{"A":{"p":0.6},"B":{"p":0.4}}},
        "action_selection_mode":"CALIBRATED_EIG", "scientific_promotion":False,
    }
    baseline["digest"] = digest_payload(baseline)
    class CalibratedModel:
        def select_action(self,*args,**kwargs):
            return baseline
    state = SimpleNamespace(path=tmp_path/"no_state_created.json",
        load=lambda:{"world_action_models":[{"status":"WORLD_ACTION_MODEL_CALIBRATED"}]})
    fake = SimpleNamespace(state=state,world_action_model=CalibratedModel(),open_world=object())
    choose = ResidentCognitiveOrganism.select_action_from_learned_world_model
    assert choose(fake,frozen,{"hypotheses":["H"]})["digest"] == baseline["digest"]
    request={"hypotheses":["H"],"external_selected_action_id":"B",
             "external_frozen_digest":frozen["digest"]}
    chosen=choose(fake,frozen,request)
    assert chosen["selected_action"]["action_id"] == "B"
    assert chosen["baseline_eig_action_id"] == "A"
    assert chosen["action_selection_mode"] == "EXTERNAL_FROZEN_CALIBRATED_ACTION_SELECTION"
    assert chosen["external_selector_claims_scientific_truth"] is False
    assert chosen["digest"] == digest_payload({k:v for k,v in chosen.items() if k!="digest"})
    with pytest.raises(ValueError,match="frozen frontier digest"):
        choose(fake,frozen,{**request,"external_frozen_digest":"tampered"})
    with pytest.raises(ValueError,match="outside the frozen frontier"):
        choose(fake,frozen,{**request,"external_selected_action_id":"UNFROZEN"})
    assert not state.path.exists()


def test_math_only_active_observational_classes_have_no_removed_emulator_import():
    """Static integration safety: the active research route must be self-contained."""
    import ast
    paths=[ROOT/"source/organs/research/research_cycle.py",
           ROOT/"source/ai/resident_cognitive.py",
           ROOT/"source/ai/cognitive_core.py",
           ROOT/"source/organs/research/scientific_exploitation.py"]
    for path in paths:
        tree=ast.parse(path.read_text(encoding="utf-8"))
        assert not any(
            (isinstance(n,ast.ImportFrom) and n.module == "source.ai.cognitive_neural_emulator")
            or (isinstance(n,ast.Import) and any(a.name == "source.ai.cognitive_neural_emulator"
                                                 for a in n.names))
            for n in ast.walk(tree)), path.name


def test_math_only_read_only_audit_uses_actual_native_research_without_modification():
    from evaluation.read_only_audit import run
    result = run(ROOT)
    assert result['status'] == 'PASS_READ_ONLY_MATH_ONLY_AUDIT', result
    assert all(result['checks'].values())
    assert result['claim_boundary']['legacy_full_neural_qualification_executed'] is False
    assert result['claim_boundary']['official_mcp_wire_client_qualified'] is False
    assert result['claim_boundary']['independent_world_attestation_executed'] is False


def test_atlas_next_native_pi_grammar_is_frozen_before_any_seal_targets():
    """SEAL values cannot tune a Pi representation, even accidentally."""
    import numpy as np
    from source.organs.mathematics.pi_genesis_bridge import PiGenesisBridgeOwner
    owner = PiGenesisBridgeOwner()
    x = np.linspace(0.5, 2.5, 24)
    fit = 2 + 3*x*x
    seal = np.linspace(0.7, 3, 16)
    common = dict(pi_fit=x.tolist(), y_fit=fit.tolist(), pi_seal=seal.tolist(),
                  max_terms=3, max_degree=5)
    a = owner.diagnose_monomial_grammar(**common, y_seal=(2+3*seal*seal).tolist())
    b = owner.diagnose_monomial_grammar(**common, y_seal=np.full(16, 1e4).tolist())
    assert a['status'] == b['status'] == 'PI_COORDINATE_NATIVE_REPRESENTATION_DIAGNOSED'
    assert a['winner_family']['exponents'] == b['winner_family']['exponents'] == [0, 2]
    assert a['frozen_fit_candidate'] == b['frozen_fit_candidate']
    assert a['seal_metrics'] != b['seal_metrics']
    assert a['claim_boundary']['seal_target_used_for_selection'] is False
    assert a['claim_boundary']['formal_exact_polynomial_identity_proved'] is False
    assert owner.contract()['delegation']['original_external_operator_genesis_equivalence_claimed'] is False


def test_atlas_next_native_laurent_and_rational_pi_fail_closed():
    import numpy as np
    from source.organs.mathematics.pi_genesis_bridge import PiGenesisBridgeOwner
    owner = PiGenesisBridgeOwner()
    x = np.linspace(.3, 3.0, 30)
    y = 4.0 + 2.0/x
    a = owner.diagnose_monomial_grammar(
        pi_fit=x.tolist(), y_fit=y.tolist(), pi_seal=x.tolist(), y_seal=y.tolist(),
        allow_negative_exponents=True, max_terms=2, max_degree=2)
    assert a['winner_family']['exponents'] == [-1, 0]
    assert a['seal_nrmse'] < 1e-10
    with pytest.raises(ValueError, match='PI=0'):
        owner.diagnose_monomial_grammar(pi_fit=[0., 1., 2.], y_fit=[1., 2., 3.],
                                      pi_seal=[1., 2.], y_seal=[1., 2.],
                                      allow_negative_exponents=True)
    with pytest.raises(ValueError, match='non-finite'):
        owner.diagnose_monomial_grammar(pi_fit=[1., float('nan')], y_fit=[1., 2.],
                                      pi_seal=[1., 2.], y_seal=[1., 2.])
    with pytest.raises(ValueError, match='nonnegative'):
        owner.diagnose_pade_phi(pi_fit=[-1., 1., 2., 3., 4., 5.],
                                y_fit=[1.,2.,3.,4.,5.,6.],
                                pi_seal=[1.,2.], y_seal=[1.,2.],numerator_degree=1)


def test_atlas_next_world_attestor_http_ed25519_chain_and_redirect_rejection(tmp_path):
    """Protocol simulation only: test keys are NOT independent real WORLD evidence."""
    import base64
    import json
    import threading
    import urllib.error
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from interfaces.world_attestor_service import AttestorConfig, build_server
    from source.organs.verification.scientific_verification import (
        ARTIFACT_RECEIPT_SCHEMA, ExternalWorldAttestationClient,
        IndependentArtifactVerifier, ScientificVerifierTrustProvisioningOwner,
        TRUST_STORE_SCHEMA, seal_trust_store_document,
    )
    evidence = b'qualification-only-reference-bytes-atlas-next'
    class ArtifactHandler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == '/redirect':
                self.send_response(302)
                self.send_header('Location', '/evidence')
                self.end_headers()
                return
            self.send_response(200)
            self.send_header('Content-Length', str(len(evidence)))
            self.end_headers()
            self.wfile.write(evidence)
        def log_message(self, *args):
            pass
    artifact_server = ThreadingHTTPServer(('127.0.0.1', 0), ArtifactHandler)
    artifact_thread = threading.Thread(target=artifact_server.serve_forever, daemon=True)
    artifact_thread.start()
    signing_server = None
    try:
        artifact_uri = f'http://127.0.0.1:{artifact_server.server_port}/evidence'
        seed = Ed25519PrivateKey.generate()
        pub = base64.b64encode(seed.public_key().public_bytes(
            serialization.Encoding.Raw, serialization.PublicFormat.Raw)).decode('ascii')
        secret = base64.b64encode(seed.private_bytes(
            serialization.Encoding.Raw, serialization.PrivateFormat.Raw,
            serialization.NoEncryption())).decode('ascii')
        trust = seal_trust_store_document({
            'schema': TRUST_STORE_SCHEMA, 'keys': {'qualification-external-artifact': {
                'public_key_b64': pub, 'trust_tier': 'WORLD', 'roles': ['ARTIFACT'],
                'authorized_owners': ['QUALIFICATION-EXTERNAL-ARTIFACT'],
                'private_key_shipped': False, 'external_service_required': True,
                'purpose': 'LOCAL_PROTOCOL_TEST_NOT_DEPLOYABLE_WORLD_EVIDENCE',
                'status': 'ACTIVE',
            }},
            'deployment_policy': {'world_private_keys_must_not_be_present_in_release': True},
        })
        trust_file = tmp_path/'local_ephemeral_public_only.json'
        trust_file.write_text(json.dumps(trust))
        verifier = IndependentArtifactVerifier(trusted_verifier_owners=['QUALIFICATION-EXTERNAL-ARTIFACT'])
        def make_receipt(locator):
            return verifier.verify({
                'artifact_id': 'QUALIFICATION-ARTIFACT-1',
                'artifact_class': 'QUALIFICATION_FIXTURE',
                'producer_owner': 'SYNTHETIC-PRODUCER',
                'verifier_owner': 'QUALIFICATION-EXTERNAL-ARTIFACT',
                'content_digest': hashlib.sha256(evidence).hexdigest(),
                'provenance': 'LOCAL_EXPLICIT_FIXTURE',
                'qualification_loopback_http': True,
                'external_locator': locator,
            }, proposer_owner='RESEARCHER')
        provisioner = ScientificVerifierTrustProvisioningOwner()
        receipt = make_receipt(artifact_uri)
        assert receipt['schema'] == ARTIFACT_RECEIPT_SCHEMA and receipt['verified'] is True
        request = provisioner.prepare_unsigned_attestation(
            receipt, digest_key='artifact_verification_digest',
            key_id='qualification-external-artifact',
            attestation_owner='QUALIFICATION-EXTERNAL-ARTIFACT',
            trust_store_path=trust_file,
        )
        conf = AttestorConfig('qualification-external-artifact', 'ARTIFACT',
                              'QUALIFICATION-EXTERNAL-ARTIFACT', secret,
                              'fixture-only-token', ('127.0.0.1',), True, 4096)
        signing_server = build_server('127.0.0.1', 0, conf)
        signing_thread = threading.Thread(target=signing_server.serve_forever,daemon=True)
        signing_thread.start()
        endpoint = f'http://127.0.0.1:{signing_server.server_port}/v1/sign'
        client = ExternalWorldAttestationClient()
        response = client.request_signature(request, endpoint=endpoint,
            auth_token='fixture-only-token', allow_loopback_http=True)
        finalized = provisioner.finalize_external_attestation(
            request, response['signature_b64'], trust_store_path=trust_file)
        assert IndependentArtifactVerifier.receipt_valid(
            finalized,require_world_attestation=True,trust_store_path=trust_file)
        with pytest.raises(PermissionError, match='signature'):
            provisioner.finalize_external_attestation(
                request,base64.b64encode(bytes(64)).decode('ascii'),trust_store_path=trust_file)
        redirect = make_receipt(artifact_uri.replace('/evidence','/redirect'))
        redirect_request = provisioner.prepare_unsigned_attestation(
            redirect, digest_key='artifact_verification_digest',
            key_id='qualification-external-artifact',
            attestation_owner='QUALIFICATION-EXTERNAL-ARTIFACT',
            trust_store_path=trust_file)
        with pytest.raises(urllib.error.HTTPError):
            client.request_signature(redirect_request,endpoint=endpoint,
                auth_token='fixture-only-token',allow_loopback_http=True)
        # Revocation fails the same authentic signature, even with a valid digest.
        revoked = dict(trust)
        revoked['keys'] = {k: {**v, 'status':'REVOKED'} for k,v in trust['keys'].items()}
        trust_file.write_text(json.dumps(seal_trust_store_document(revoked)))
        assert not IndependentArtifactVerifier.receipt_valid(
            finalized,require_world_attestation=True,trust_store_path=trust_file)
    finally:
        if signing_server is not None:
            signing_server.shutdown(); signing_server.server_close()
        artifact_server.shutdown(); artifact_server.server_close()


def test_atlas_next_pipeline_null_replays_full_pi_selection_and_never_reads_seal_for_choice():
    import numpy as np
    from source.organs.mathematics.pi_genesis_bridge import PiGenesisBridgeOwner
    owner = PiGenesisBridgeOwner()
    xf = np.linspace(-2.0, 2.0, 36)
    xs = np.linspace(-1.5, 1.5, 12)
    freeze = dict(
        pi_fit=xf.tolist(), y_fit=(2+3*xf*xf).tolist(), pi_seal=xs.tolist(),
        max_terms=3, max_degree=2, max_families_examined=100,
        null_permutation_count=19, null_random_seed=1601,
        null_alpha_bp=500, exchangeability_assumption='IID_ROWS',
    )
    a = owner.diagnose_monomial_grammar(**freeze, y_seal=(2+3*xs*xs).tolist())
    b = owner.diagnose_monomial_grammar(**freeze, y_seal=np.full(len(xs), 9000.).tolist())
    assert a['winner_family']['exponents'] == [0, 2]
    assert a['frozen_fit_candidate'] == b['frozen_fit_candidate']
    assert a['whole_pipeline_null'] == b['whole_pipeline_null']
    assert a['seal_metrics'] != b['seal_metrics']
    n = a['whole_pipeline_null']
    assert n['status'] == 'PASS_PIPELINE_NULL_DIAGNOSTIC'
    assert n['empirical_p'] == 1 / 20
    assert n['permutation_count'] == 19
    assert len(n['null_best_fit_sse_ratios']) == 19
    assert not n['automatic_law_promotion']
    insufficient = owner.diagnose_monomial_grammar(**{
        **freeze,'null_permutation_count':18,
    },y_seal=(2+3*xs*xs).tolist())
    assert insufficient['whole_pipeline_null']['status'] == 'INSUFFICIENT_NULL_RESOLUTION'
    with pytest.raises(ValueError, match='IID_ROWS'):
        owner.diagnose_monomial_grammar(**{
            **freeze,'exchangeability_assumption':None,
        },y_seal=(2+3*xs*xs).tolist())


def test_atlas_next_world_signer_rejects_rehashed_outer_request_with_forged_inner_digest():
    from dataclasses import asdict
    import base64
    import pytest
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from cryptography.hazmat.primitives import serialization
    from interfaces.world_attestor_service import AttestorConfig, _validate_signing_request
    from source.organs.foundation.schema import digest_payload
    key=Ed25519PrivateKey.generate()
    raw=key.private_bytes(serialization.Encoding.Raw, serialization.PrivateFormat.Raw,
                          serialization.NoEncryption())
    cfg=AttestorConfig('test-key','ARTIFACT','TEST-ATTESTOR',base64.b64encode(raw).decode(),
                       'secret-do-not-log',(),True,4096)
    assert 'secret-do-not-log' not in repr(cfg)
    assert base64.b64encode(raw).decode() not in repr(cfg)
    receipt={'schema':'phi-artifact-verification-receipt/v8.0',
             'attestation_key_id':'test-key','attestation_owner':'TEST-ATTESTOR',
             'artifact_id':'a'}
    good_digest=digest_payload(receipt)
    receipt['artifact_verification_digest']=good_digest
    request={'schema':'phi-external-attestation-signing-request/v1',
             'key_id':'test-key', 'role':'ARTIFACT','attestation_owner':'TEST-ATTESTOR',
             'unsigned_receipt':receipt,'digest_key':'artifact_verification_digest',
             'signing_message_ascii':good_digest}
    request['digest']=digest_payload(request)
    _validate_signing_request(request,cfg)
    bad=dict(request)
    bad['unsigned_receipt']={**receipt,'artifact_id':'FORGED'}
    bad['digest']=digest_payload({k:v for k,v in bad.items() if k!='digest'})
    with pytest.raises(PermissionError, match='digest mismatch'):
        _validate_signing_request(bad,cfg)
    wrong_role=dict(request)
    wrong_role['digest_key']='source_verification_digest'
    wrong_role['unsigned_receipt']={**receipt, 'source_verification_digest':good_digest}
    wrong_role['digest']=digest_payload({k:v for k,v in wrong_role.items() if k!='digest'})
    with pytest.raises((PermissionError,ValueError)):
        _validate_signing_request(wrong_role,cfg)


def test_atlas_next_exact_multiaxis_genesis_fit_seal_and_whole_pipeline_null():
    """Exact two-axis operator birth with frozen FIT and untrusted SEAL."""
    from source.organs.mathematics.pi_genesis_bridge import PiGenesisBridgeOwner
    from source.lawspace.api import LawSpaceAPI
    def row(i, part):
        x=i+1
        z=(i*i)%7+1
        return {'sample_id':f'{part}{i}', 'values':{'x':x,'z':z}, 'target':2+3*x*z}
    spec={'input_axes':['x','z'],
          'rows_propose':[row(2,'p')],
          'rows_fit':[row(i,'f') for i in range(20)],
          'rows_seal':[row(i,'s') for i in range(21,29)],
          'max_degree':2,'max_terms':2,'max_families_examined':50,
          'permutation_count':29,'alpha_bp':1000,'null_random_seed':11,
          'exchangeability_assumption':'IID_ROWS'}
    owner=PiGenesisBridgeOwner()
    result=owner.diagnose_multiaxis_operator_genesis(**spec)
    assert result['status']=='ELIGIBLE_QUARANTINED_OPERATOR_CANDIDATE'
    assert result['fit_frozen']['family_terms']==[[],[['x',1],['z',1]]]
    assert result['fit_frozen']['parameters_exact']==['2','3']
    assert result['seal_sse_exact']=='0'
    assert result['whole_pipeline_null']['status']=='PASS_PIPELINE_NULL'
    assert result['candidate_registered'] is False
    altered={**spec,'rows_seal':[dict(r,target=10000) for r in spec['rows_seal']]}
    again=owner.diagnose_multiaxis_operator_genesis(**altered)
    assert again['fit_frozen_digest']==result['fit_frozen_digest']
    assert again['whole_pipeline_null']==result['whole_pipeline_null']
    assert again['status']=='RESEARCH_CANDIDATE_NOT_PROMOTED'
    assert LawSpaceAPI(ROOT).diagnose_multiaxis_operator_genesis(**spec)['fit_frozen_digest']==result['fit_frozen_digest']


def test_atlas_next_multiaxis_genesis_guards_null_resolution_and_604_axis_budget():
    """Finite budget means explicitly incomplete coverage, not silent axis loss."""
    import pytest
    from source.organs.mathematics.pi_genesis_bridge import PiGenesisBridgeOwner
    o=PiGenesisBridgeOwner()
    def row(i,part):
        return {'sample_id':f'{part}{i}', 'values':{'x':i+1}, 'target':5+2/(i+1)}
    spec={'input_axes':['x'],'rows_propose':[row(1,'p')],
          'rows_fit':[row(i,'f') for i in range(1,15)],
          'rows_seal':[row(i,'s') for i in range(16,20)],
          'max_degree':1,'max_terms':2,'max_families_examined':10,
          'allow_negative_exponents':True}
    r=o.diagnose_multiaxis_operator_genesis(**spec)
    assert r['fit_frozen']['family_terms']==[[],[['x',-1]]]
    assert r['whole_pipeline_null'] is None
    assert r['status']=='RESEARCH_CANDIDATE_NOT_PROMOTED'
    bad={**spec,'rows_seal':[dict(spec['rows_seal'][0],values={'x':0}),*spec['rows_seal'][1:]]}
    assert o.diagnose_multiaxis_operator_genesis(**bad)['seal_status']=='DOMAIN_GUARD_FAILURE'
    with pytest.raises(ValueError,match='disjoint'):
        o.diagnose_multiaxis_operator_genesis(**{**spec,'rows_seal':spec['rows_fit'][:3]})
    axes=[f'axis_{i:04d}' for i in range(604)]
    def wide(i,part):
        vals={axis:(i+1 if j==0 else 1) for j,axis in enumerate(axes)}
        return {'sample_id':f'{part}{i}', 'values':vals, 'target':2+3*(i+1)}
    result=o.diagnose_multiaxis_operator_genesis(
        input_axes=axes,rows_propose=[wide(1,'p')],
        rows_fit=[wide(i,'f') for i in range(8)],
        rows_seal=[wide(i,'s') for i in range(9,12)],
        max_degree=1,max_terms=2,max_families_examined=3)
    assert result['grammar']['enumeration_truncated'] is True
    assert result['candidate_registered'] is False
    assert result['claim_boundary']['complete_infinite_operator_space_enumerated'] is False


def test_math_only_sealed_discoveries_live_continuation_and_replay(tmp_path, monkeypatch):
    """A signed scientific finding must be scheduled, not merely packaged."""
    from interfaces.atlas_mcp_gateway import AtlasMCPBridge
    from source.organs.research.research_cycle import PersistentResearchPortfolioOwner
    monkeypatch.setenv("PHI_STATE_DIR", str(tmp_path))
    bridge = AtlasMCPBridge(ROOT)
    question = "Discover missing cross-disciplinary relations between conservation and spectral flux"
    expected_count=len(PersistentResearchPortfolioOwner(bridge.api.runtime).verified_discovery_frontier())
    assert expected_count>=34
    before = bridge.scientific_state()
    assert before["sealed_discovery_count"] == expected_count
    assert before["sealed_discovery_uncommitted_count"] == expected_count
    preview = bridge.research(question, required_domains=[], target_axis_ids=[],
                              required_observables=[], detail_level="full")
    portfolio_view = preview["research_cycle"]["persistent_portfolio"]
    assert portfolio_view["sealed_discovery_count"] == expected_count
    first_id = portfolio_view["discovery_lane_candidate_id"]
    assert first_id in portfolio_view["active_candidate_ids"]
    assert len(portfolio_view["active_discovery_obligations"]) == 1
    assert bridge.scientific_state()["candidate_count"] == 0
    committed = bridge.research(question, required_domains=[], target_axis_ids=[],
                                required_observables=[], detail_level="full",
                                commit_resident_state=True, idempotency_key="discovery-c104-1")
    assert committed["research_cycle"]["persistent_portfolio"]["discovery_lane_candidate_id"] == first_id
    cold = AtlasMCPBridge(ROOT)
    after = cold.scientific_state(verify_replay=True)
    assert after["sealed_discovery_uncommitted_count"] == 0
    assert after["replay"]["replay_verified"] is True
    ledger = PersistentResearchPortfolioOwner(cold.api.runtime).load()
    archived = {cid: row for cid,row in ledger["entries"].items()
                if "sealed_research_discovery" in row}
    assert len(archived) == expected_count
    assert "ATLAS-C104-REVERSE-OBSERVABILITY-CONSERVATION-SEAM" in archived
    assert "ATLAS-C105-NOISY-LATENT-MORPHISM-OPEN" in archived
    assert "ATLAS-C109-P19-HEAT-DUAL-JOINT-SOURCE-OPEN" in archived
    assert "ATLAS-C110-P19-QUINTIC-BIRTH-DYNAMIC-COMPENSATION-OPEN" in archived
    assert "ATLAS-C111-P19-QUINTIC-MISSING-STATE-NONCLOSURE-OPEN" in archived
    assert "ATLAS-C112-TWO-RATE-QUINTIC-SIGNED-TIME-BUDGET-OPEN" in archived
    assert "ATLAS-C113-COMPOSITE-MEDIATOR-QUINTIC-MULTIPLIER-OPEN" in archived
    assert archived["ATLAS-C105-NOISY-LATENT-MORPHISM-OPEN"]["sealed_research_discovery"]["reported_epistemic_status"].startswith("OPEN_")
    assert any(row["sealed_research_discovery"]["research_stage"] == "C104"
               for row in archived.values())
    for row in archived.values():
        source = row["sealed_research_discovery"]
        assert source["reported_epistemic_status"] == source["source_candidate"].get("status", "UNRESOLVED_CROSS_DOMAIN_JUNCTION")
        assert source["mathematical_claim_promoted_by_import"] is False
        assert source["independent_world_attested"] is False
        assert source["next_obligation"]
    again = cold.research(question, required_domains=[], target_axis_ids=[],
                          required_observables=[], detail_level="full",
                          commit_resident_state=True, idempotency_key="discovery-c104-2")
    second_id = again["research_cycle"]["persistent_portfolio"]["discovery_lane_candidate_id"]
    assert second_id != first_id
    assert cold.scientific_state(verify_replay=True)["event_count"] == 2
    retry = cold.research(question, required_domains=[], target_axis_ids=[],
                          required_observables=[], commit_resident_state=True,
                          idempotency_key="discovery-c104-2")
    assert retry["new_research_executed"] is False
    assert cold.scientific_state()["event_count"] == 2


def test_math_only_inverse_known_polynomial_law_recovers_hidden_integral(tmp_path, monkeypatch):
    """Known generator is supplied; unknown integral is *not* supplied."""
    import sympy as sp
    from interfaces.atlas_mcp_gateway import AtlasMCPBridge
    monkeypatch.setenv("PHI_STATE_DIR", str(tmp_path))
    bridge = AtlasMCPBridge(ROOT)
    specification = {"kind": "polynomial_flow", "coordinates": ["x", "y", "z"],
                     "evolution": {"x": "y", "y": "-x-2*x*z", "z": "x*y"}}
    receipt = bridge.research("Reverse search unknown polynomial invariant",
                              dynamics_specification=specification, research_budget=48,
                              detail_level="full")
    x,y,z = sp.symbols("x y z")
    born = [v["operator_definition"] for block in
            receipt["executed_research"]["semantic_first_integral_birth"]
            for v in block.get("invariants", ())]
    assert any(sp.simplify(sp.sympify(expression, locals={"x":x,"y":y,"z":z})
                            - (-x*x+2*z)) == 0 or
               sp.simplify(sp.sympify(expression, locals={"x":x,"y":y,"z":z})
                           + (-x*x+2*z)) == 0 for expression in born)
    assert sp.expand(sp.diff(-x*x+2*z,x)*y+
                     sp.diff(-x*x+2*z,y)*(-x-2*x*z)+
                     sp.diff(-x*x+2*z,z)*x*y) == 0
    assert bridge.scientific_state()["candidate_count"] == 0


def test_math_only_mcp_nse_public_budget_fails_closed(monkeypatch, tmp_path):
    from interfaces.atlas_mcp_gateway import AtlasMCPBridge
    import pytest
    monkeypatch.setenv("PHI_STATE_DIR", str(tmp_path))
    bridge = AtlasMCPBridge(ROOT)
    for params in ({"cutoff_squared": 25}, {"time_samples": 10000},
                   {"time_horizon": "5"},
                   {"high_frequency_radius": "2", "low_mediator_radius": "1"},
                   {"emit_fourier_coordinate_observations": True, "cutoff_squared": 24}):
        with pytest.raises(ValueError, match="MCP_NSE_RESOURCE_BUDGET"):
            bridge.analyze_nse_signed_interband(**params)
    assert bridge.scientific_state()["candidate_count"] == 0


def test_c105_blind_partial_observation_birth_and_cross_domain_freeze():
    """Full executed C105: source-only FIT, negative control, exact postfreeze math."""
    from evaluation.law_space_blind_recovery_experiment import run_c105_partial_observation_transfer
    from source.organs.mathematics.pi_genesis_bridge import PiGenesisBridgeOwner
    from source.organs.foundation.schema import digest_payload
    result=run_c105_partial_observation_transfer()
    assert result['status']=='PASS_SYNTHETIC_BLIND_TRANSFER'
    assert result['digest']==digest_payload({k:v for k,v in result.items() if k!='digest'})
    assert result['metrics']['source_supported_episodes']>=6
    assert len(result['latent_axis_diagnosis']['born_uninterpreted_axes'])>=1
    assert result['frozen_source_law']['target_observation_used_before_freeze'] is False
    assert result['acceptance']['negative_alternative_falsifies_transfer']
    assert result['postfreeze_oracle_exact_check']['DTF_minus_G_of_T']==['0','0','0']
    assert all(not row['holdout_used_for_parameter_fit'] for row in result['positive_electrical_holdout'])
    assert result['claim_boundary']['new_physical_law_proved'] is False
    assert result['candidate_frontier_additions'][0]['status'].startswith('OPEN_')
    # Native FIT freezes must reject a forged coefficient, even when a scalar
    # elsewhere in a wrapper is replaced: provenance is checked end to end.
    from source.organs.mathematics.pi_genesis_bridge import PiGenesisBridgeOwner
    import pytest
    fake={'fit_frozen':{'family_terms':[[],[['x',1]]],
                        'parameters_exact':['0','3'],'digest':'forged'},
          'fit_frozen_digest':'forged'}
    with pytest.raises(ValueError,match='modified FIT freeze'):
        PiGenesisBridgeOwner().diagnose_frozen_episode_latent_axis(
            frozen_fit_receipts=[fake,fake],minimum_support=2)


def test_math_only_complete_sealed_frontier_epoch_archive_coverage_and_cold_replay(tmp_path, monkeypatch):
    """All 34 discoveries keep cold-replay coverage; earlier IDs remain."""
    from source.organs.orchestration.api import LawSpaceAPI
    from source.organs.research.research_cycle import PersistentResearchPortfolioOwner
    monkeypatch.setenv('PHI_STATE_DIR', str(tmp_path))
    runtime=LawSpaceAPI(ROOT).runtime
    owner=PersistentResearchPortfolioOwner(runtime)
    expected_count=len(owner.verified_discovery_frontier())
    assert expected_count>=34
    seen=[]
    for index in range(expected_count):
        receipt=owner.plan(
            question='Blind research portfolio complete epoch coverage',
            eligible_candidates=[], ranked_candidate_ids=[], active_budget=5,
            persist=True, idempotency_key=f'c105-discovery-epoch-{index}',
            request_digest=f'c105-discovery-request-{index}')
        assert receipt['sealed_discovery_count']==expected_count
        assert receipt['state_commit']['status']=='PERSISTENT_RESEARCH_PORTFOLIO_COMMITTED'
        selected=receipt['discovery_lane_candidate_id']
        assert selected in receipt['sealed_discovery_candidate_ids']
        assert selected not in seen
        seen.append(selected)
    assert len(seen)==expected_count
    assert 'ATLAS-C105-NOISY-LATENT-MORPHISM-OPEN' in seen
    assert 'ATLAS-C106-NSE-OBSERVABILITY-GAP-OPEN' in seen
    assert 'ATLAS-C107-SIGNED-CYCLE-VISCOUS-LEAKAGE-OPEN' in seen
    assert 'ATLAS-C108-HEAT-CYCLE-QUARTIC-JOINT-BUDGET-OPEN' in seen
    assert 'ATLAS-C109-P19-HEAT-DUAL-JOINT-SOURCE-OPEN' in seen
    assert 'ATLAS-C110-P19-QUINTIC-BIRTH-DYNAMIC-COMPENSATION-OPEN' in seen
    assert 'ATLAS-C111-P19-QUINTIC-MISSING-STATE-NONCLOSURE-OPEN' in seen
    assert 'ATLAS-C112-TWO-RATE-QUINTIC-SIGNED-TIME-BUDGET-OPEN' in seen
    assert 'ATLAS-C113-COMPOSITE-MEDIATOR-QUINTIC-MULTIPLIER-OPEN' in seen
    assert len(set(seen))==expected_count
    restored=PersistentResearchPortfolioOwner(LawSpaceAPI(ROOT).runtime)
    assert restored.load()['epoch']==expected_count
    assert restored.verify_replay()['replay_verified'] is True
    assert restored.verify_replay()['event_count']==expected_count
    original_set={row['candidate_id'] for row in restored.verified_discovery_frontier()}
    assert set(seen)==original_set


def test_c107_native_signed_graph_compensation_and_viscous_cycle_reveal():
    """Original Atlas Fourier carrier, exact graph theorem and negative cycle control."""
    from evaluation.law_space_blind_recovery_experiment import run_c107_signed_cycle_compensation
    from source.lawspace.schema import digest_payload
    from source.organs.orchestration.api import LawSpaceAPI
    report=run_c107_signed_cycle_compensation()
    assert report['status']=='PASS_FINITE_GRAPH_THEOREM_AND_NATIVE_COUNTERWITNESS'
    assert report['digest']==digest_payload({k:v for k,v in report.items() if k!='digest'})
    assert report['hypothesis_freeze_digest']==digest_payload(report['hypothesis_freeze'])
    assert report['aggregate']['finite_native_fields']==6
    assert report['aggregate']['positive_cycle_leakage_witness_count']>=4
    assert report['aggregate']['max_residual']<2e-8
    assert all(all(v<2e-8 for v in case['residuals'].values()) for case in report['native_witnesses'])
    assert all(case['graph']['cycle_space_dimension']>0 for case in report['native_witnesses'])
    assert report['limitations']['N_uniform_cycles_leakage_budget_proved'] is False
    assert report['limitations']['N_uniform_full_positive_critical_defect_bound_proved'] is False
    assert report['candidate_frontier_additions'][0]['status'].startswith('OPEN_')
    api=LawSpaceAPI(ROOT)
    direct=api.analyze_phi_functional_estimate({'kind':'SIGNED_SHELL_CYCLE_COMPENSATION',
        'field':'C48_PHASE_SIGNED','cutoff_squared':8,'time_samples':5,
        'time_horizon':'1/20'})
    assert direct['checks']['original_signed_flux_preserved'] is True
    assert direct['sampled_diagnostics']['max_abs_viscous_cycle_to_I_rate']>1e-7


def test_c109_native_P19_causal_dual_research_without_new_solver():
    """Native C103/C108 source, exact P19 duality, no-go and OPEN gate."""
    from evaluation.law_space_blind_recovery_experiment import run_c109_signed_P19_dual_bridge
    from source.lawspace.schema import digest_payload
    from source.organs.orchestration.api import LawSpaceAPI
    r=run_c109_signed_P19_dual_bridge()
    assert r['status']=='PASS_FINITE_DUAL_REDUCTION_AND_READOUT_NO_GO'
    assert r['digest']==digest_payload({k:v for k,v in r.items() if k!='digest'})
    assert r['frozen_protocol_digest']==digest_payload(r['frozen_protocol'])
    assert r['aggregate']['native_trajectories']==6
    assert r['aggregate']['positive_defect_trajectories']==4
    assert r['aggregate']['zero_defect_controls']==2
    assert r['aggregate']['max_signed_dual_residual']<2e-8
    assert r['aggregate']['max_galerkin_Duhamel_replay_error']<1e-5
    assert r['limitations']['P19_global_positive_defect_bound_proved'] is False
    assert r['limitations']['summed_quartic_source_N_independent_proved'] is False
    assert all(all(row['checks'].values()) for row in r['native_witnesses'])
    direct=LawSpaceAPI(ROOT).analyze_phi_functional_estimate({
       'kind':'SIGNED_P19_CAUSAL_DUAL_BUDGET',
       'field':'C48_PHASE_SIGNED','cutoff_squared':8,
       'time_samples':11,'time_horizon':'1/10'})
    assert direct['c109_p19_duality']['checks']['signed_recovery']
    assert direct['c109_p19_duality']['checks']['abstract_readout_scale_counterexample']


def test_c112_native_two_rate_signed_quintic_without_new_solver():
    """Exact C69 two-rate C112; verify odd source, positive Green mass, OPEN G.17."""
    import sympy as sp
    from evaluation.law_space_blind_recovery_experiment import run_c112_two_rate_signed_quintic_budget_audit
    from source.lawspace.schema import digest_payload
    result=run_c112_two_rate_signed_quintic_budget_audit()
    assert result['status']=='PASS_TWO_RATE_TERM_SMOOTHING_AND_QUINTIC_SIGN_OBSTRUCTION'
    assert result['digest']==digest_payload({k:v for k,v in result.items() if k!='digest'})
    assert result['frozen_protocol_digest']==digest_payload(result['frozen_protocol'])
    assert result['aggregate']['exact_native_carriers']==2
    assert result['aggregate']['sign_reversal_pairs']==1
    assert result['aggregate']['uniform_N_G17_proved'] is False
    assert result['claim_boundary']['global_unforced_3d_NSE_regularity_proved'] is False
    plus,minus=result['native_initial_exact_witnesses']
    assert sp.sign(sp.sympify(plus['T5_signed_exact']))==-1
    assert sp.simplify(sp.sympify(plus['T5_signed_exact'])+sp.sympify(minus['T5_signed_exact']))==0
    assert sp.simplify(sp.sympify(plus['H4_signed_exact'])-sp.sympify(minus['H4_signed_exact']))==0
    assert plus['quintic_signed_vs_absolute_gain']>1.2


def test_c111_native_exact_quintic_nonclosure_without_new_solver():
    """Reuses C58 symbolic convolution and C103 Galerkin, cold machine receipt."""
    from evaluation.law_space_blind_recovery_experiment import run_c111_quintic_latent_state_observability
    from source.lawspace.schema import digest_payload
    import sympy as sp
    r=run_c111_quintic_latent_state_observability()
    assert r['status']=='PASS_EXACT_QUINTIC_NONCLOSURE_AND_NATIVE_SIGN_REVERSAL'
    assert r['digest']==digest_payload({k:v for k,v in r.items() if k!='digest'})
    assert r['frozen_protocol_digest']==digest_payload(r['frozen_protocol'])
    assert r['aggregate']['exact_symbolic_cutoffs']==2
    assert r['aggregate']['native_trajectories']==4
    assert r['aggregate']['max_first_t_ratio_error']<3e-4
    assert all(row['reduced_state_initial_C_zero_max']<1e-11 and
               row['reduced_state_initial_R_difference_max']<1e-11 and
               row['P5_exact_vs_native_positive_residual']<1e-9 and
               row['P5_exact_vs_native_negative_residual']<1e-9 and
               row['initial_Rdot_quintic_sign_gap']>0.24
               for row in r['native_trajectory_pairs'])
    q=sp.sympify(r['mathematics']['exact_P5'])
    assert sp.sign(q)==1 and all(sp.simplify(q-sp.sympify(a['P5_exact']))==0
                                    for a in r['symbolic_carriers'])
    assert r['claim_boundary']['unforced_3d_NSE_global_regularity_proved'] is False
    assert r['existing_two_rate_normal_form']['replayed_in_C111_default'] is False


def test_c110_native_parity_quintic_source_without_new_solver():
    """Original Atlas C103 quartic/quintic degrees: positive and negative controls."""
    from evaluation.law_space_blind_recovery_experiment import run_c110_signed_source_parity_research
    from source.lawspace.schema import digest_payload
    r=run_c110_signed_source_parity_research()
    assert r['status']=='PASS_EXACT_SOURCE_PARITY_AND_POINTWISE_ABSORPTION_NEGATIVE_CONTROL'
    assert r['digest']==digest_payload({k:v for k,v in r.items() if k!='digest'})
    assert r['frozen_protocol_digest']==digest_payload(r['frozen_protocol'])
    assert r['aggregate']['finite_native_initial_states']==8
    assert r['aggregate']['quintic_nonzero_in_both_cutoffs']
    assert r['aggregate']['max_absolute_homogeneity_residual']<1e-8
    assert all(r['checks'].values())
    assert r['claim_boundary']['global_time_integrated_G17_proved'] is False
    assert r['candidate_frontier_additions'][0]['status'].startswith('OPEN_')


def test_c108_native_signed_heat_cycle_memory_and_negative_quartic():
    """The old Atlas API, signed graph, heat semigroup and OPEN PDE gate."""
    from source.organs.orchestration.api import LawSpaceAPI
    from source.lawspace.schema import digest_payload
    from evaluation.law_space_blind_recovery_experiment import run_c108_signed_heat_cycle_memory
    r=run_c108_signed_heat_cycle_memory()
    assert r['status']=='PASS_EXACT_HEAT_OPERATOR_AND_NEGATIVE_JOINT_SOURCE_WITNESS'
    assert r['digest']==digest_payload({k:v for k,v in r.items() if k!='digest'})
    assert r['predeclared_protocol_digest']==digest_payload(r['predeclared_protocol'])
    assert r['aggregate']['trajectories']==6
    assert r['aggregate']['max_heat_cross_operator_norm_sampled']<0.5
    assert r['aggregate']['max_sampled_joint_cancellation_ratio']<1e-6
    assert all(all(o['cross_sector_operator_2norm']<=o['spectral_span_upper']+1e-9
        for o in row['heat_only_probes']) for row in r['native_witnesses'])
    assert r['limitations']['uniform_physical_signed_flux_budget_proved'] is False
    assert r['limitations']['uniform_l1_quartic_forcing_budget_proved'] is False
    assert r['candidate_frontier_additions'][0]['status'].startswith('OPEN_')
    api=LawSpaceAPI(ROOT)
    direct=api.analyze_phi_functional_estimate({'kind':'SIGNED_SHELL_HEAT_CYCLE_MEMORY',
        'field':'C48_PHASE_SIGNED','cutoff_squared':8,'time_samples':5,'time_horizon':'1/20'})
    assert direct['c108_heat_memory']['checks']['joint_source_rate_identity']
    assert direct['c108_heat_memory']['checks']['spectral_span_bound_all_times']

def test_c106_native_signed_flux_holdout_and_frozen_transfer():
    from evaluation.law_space_blind_recovery_experiment import run_c106_signed_flux_observability
    from source.lawspace.schema import digest_payload
    r=run_c106_signed_flux_observability()
    assert r['status']=='PASS_FINITE_GALERKIN_BLIND_HOLDOUT'
    assert r['digest']==digest_payload({k:v for k,v in r.items() if k!='digest'})
    assert r['aggregate']['field_count']==3
    assert r['aggregate']['shell_axes']>0
    assert all(x['signed_native_reconstruction_max']<1e-8 for x in r['holdout'])
    assert r['frozen_fit']['digest']==digest_payload({k:v for k,v in r['frozen_fit'].items() if k!='digest'})
    assert r['limitations']['cutoff_uniform_positive_variation_bound_proved'] is False
    assert r['candidate_frontier_additions'][0]['scientific_law_proved'] is False
    assert r['aggregate']['phase_better_field_count']==0  # regression must retain the negative control


def test_c113_native_composite_mediator_summability_without_new_solver():
    """New two-factor time budget, static no-go, native C103 receipts and OPEN T5."""
    from source.lawspace.schema import digest_payload
    from evaluation.law_space_blind_recovery_experiment import run_c113_composite_mediator_summability_audit
    r=run_c113_composite_mediator_summability_audit()
    assert r['status']=='PASS_UNIFORM_TWO_FACTOR_TIME_BUDGET_AND_LOG_ENERGY_ONLY_NO_GO'
    assert r['digest']==digest_payload({k:v for k,v in r.items() if k!='digest'})
    assert r['frozen_protocol_digest']==digest_payload(r['frozen_protocol'])
    assert r['aggregate']['native_unforced_trajectories']==4
    assert r['aggregate']['witness_cubes']==4
    assert r['aggregate']['max_native_energy_numerical_residual']<2e-5
    assert r['aggregate']['dynamic_two_factor_uniform_bound_proved'] is True
    assert r['aggregate']['quintic_global_signed_G17_proved'] is False
    assert r['claim_boundary']['fifth_order_multilinear_multiplier_control_proved'] is False
    assert all(x['retained_cube_subsum']>=x['certified_harmonic_lower_bound'] for x in r['cube_scalar_convolution_witnesses'])
    assert r['candidate_frontier_additions'][0]['status'].startswith('OPEN_')


def test_c114_sealed_obligation_executes_existing_c69_organ_and_preserves_memory(tmp_path, monkeypatch):
    """One organism: digest-bound C113 -> C69 math -> existing knowledge owner."""
    from source.organs.orchestration.api import LawSpaceAPI
    from source.organs.foundation.schema import digest_payload
    monkeypatch.setenv('PHI_STATE_DIR', str(tmp_path / 'state'))
    api = LawSpaceAPI(ROOT)
    cid = 'ATLAS-C113-COMPOSITE-MEDIATOR-QUINTIC-MULTIPLIER-OPEN'
    req = {'question': 'Bound fifth-order multiplier with viscosity',
           'frontier_candidate_id': cid}
    choice = api.choose_internal_research_methods(req)
    assert choice['selected_primary_method'] == 'analyze_phi_functional_estimate'
    assert choice['primary_route_status'] == 'READY'
    assert choice['verified_frontier_candidate_digest']
    assert choice['frontier_proof_obligation']
    assert choice['digest'] == digest_payload({k:v for k,v in choice.items() if k!='digest'})
    initial = api.run_directed_navier_stokes_research(
        question=req['question'], viscosity='1/10',
        frontier_candidate_id=cid, persist=False)
    assert initial['status'] == 'EXACT_FINITE_OPERATOR_EXECUTED_GLOBAL_BOUND_OPEN'
    assert initial['executed_api_method'] == 'analyze_phi_functional_estimate'
    assert initial['native_receipt']['status'].endswith('_OPEN')
    assert initial['cutoff_independent_G17_proved'] is False
    assert initial['new_PDE_law_proved'] is False
    assert initial['digest'] == digest_payload({k:v for k,v in initial.items() if k!='digest'})
    assert 'knowledge_commit' not in initial
    committed = api.run_directed_navier_stokes_research(
        question=req['question'], viscosity='1/10',
        frontier_candidate_id=cid, persist=True)
    assert committed['knowledge_commit']['status'] == 'RESEARCH_ORGAN_EXPERIENCE_COMMITTED'
    assert committed['native_receipt']['digest'] == initial['native_receipt']['digest']
    with __import__('pytest').raises(ValueError, match='UNSEALED'):
        api.run_directed_navier_stokes_research(
            question='Invalid test', frontier_candidate_id='FORGED-UNSEALED')


def test_c114_math_only_release_builder_import_and_closed_world(tmp_path):
    """Authorized math-only seal; reject absent/wrong credentials and changed content."""
    import json, shutil, secrets, pytest
    from evaluation.build_release_controls import run
    from evaluation.change_authority import initialize_policy, verify_release
    from source.organs.foundation.schema import digest_payload
    root = tmp_path / 'mini_atlas'
    (root / 'docs').mkdir(parents=True)
    (root / 'data/frontiers').mkdir(parents=True)
    for name in ('capabilities.json','MATHEMATICAL_BOOK.md','RELEASE_MANIFEST.json','DISTRIBUTION_MANIFEST.json',
                 'data/frontiers/ATLAS_ACTIVE_CANDIDATES_CURRENT.jsonl'):
        shutil.copyfile(ROOT / name, root / name)
    for name in ('ATLAS_NAVIER_STOKES_BOOK.md','ATLAS_NAVIER_STOKES_BOOK.pdf'):
        shutil.copyfile(ROOT / 'docs' / name, root / 'docs' / name)
    (root / 'sample.txt').write_text('math-only\n', encoding='utf-8')
    with pytest.raises(PermissionError): run(root)
    secret=secrets.token_hex(32)  # isolated fixture; never the production credential
    initialize_policy(root,secret)
    with pytest.raises(PermissionError): run(root)
    with pytest.raises(PermissionError): run(root,password='wrong')
    result=run(root,password=secret)
    assert result['status']=='UNIFIED_MATH_ONLY_RELEASE_SEALED'
    assert result['independent_world_attestation'] is False
    assert verify_release(root)['status']=='PASS_SIGNED_RELEASE'
    dist=json.loads((root/'DISTRIBUTION_MANIFEST.json').read_text(encoding='utf-8'))
    body={k:v for k,v in dist.items() if k not in ('digest','manifest_digest')}
    assert dist['digest']==dist['manifest_digest']==digest_payload(body)
    assert dist['math_only_release_profile']=='MATH_ONLY_EXTERNAL_CHATGPT'
    assert any(row['path']=='RELEASE_MANIFEST.json' for row in dist['payload_files'])
    assert all((root/row['path']).is_file() for row in dist['payload_files'])
    (root/'sample.txt').write_text('tampered',encoding='utf-8')
    assert verify_release(root)['status']=='FAIL_SIGNED_RELEASE'


def test_c115_all_f22_junctions_route_to_existing_typed_projection_owner(tmp_path, monkeypatch):
    """A sealed F22 pair must resolve both original 4,106-ledger source IDs.

    An individual projection is evidence of a typed measurement *interface*,
    not a joint mathematical morphism or an independent physical experiment.
    """
    from source.organs.orchestration.api import LawSpaceAPI
    from source.organs.research.research_cycle import PersistentResearchPortfolioOwner
    from source.organs.foundation.schema import digest_payload
    monkeypatch.setenv('PHI_STATE_DIR', str(tmp_path / 'external_memory'))
    api = LawSpaceAPI(ROOT)
    assert 'audit_verified_frontier_execution' in LawSpaceAPI.READ_TOOLS
    assert 'run_verified_frontier_research' in LawSpaceAPI.MUTATION_TOOLS
    owner = PersistentResearchPortfolioOwner(api.runtime)
    frontier = owner.verified_discovery_frontier()
    f22 = [row for row in frontier if row['research_stage'] == 'INTERDISCIPLINARY_F22']
    assert len(frontier) == 34 and len(f22) == 12
    for finding in f22:
        cid = finding['candidate_id']
        choice = api.choose_internal_research_methods({
            'question': 'Verify independently projected source interfaces',
            'frontier_candidate_id': cid,
        })
        assert choice['selected_primary_method'] == 'prove_phi_typed_measurement_projection'
        assert choice['primary_route_status'] == 'READY'
        assert set(choice['verified_f22_source_record_digests']) == set(finding['source_candidate']['source_candidate_ids'])
        if cid not in {f22[0]['candidate_id'], f22[1]['candidate_id'], f22[-1]['candidate_id']}:
            continue
        receipt = api.run_verified_frontier_research(frontier_candidate_id=cid, persist=False)
        assert receipt['status'] == 'F22_TYPED_SOURCE_PREFLIGHT_EXECUTED_JOINT_LAW_OPEN'
        assert receipt['executed_api_method'] == 'prove_phi_typed_measurement_projection'
        assert set(receipt['source_projections']) == set(finding['source_candidate']['source_candidate_ids'])
        assert all(x['projection_receipt']['digest'] for x in receipt['source_projections'].values())
        assert receipt['joint_cross_domain_operator_proved'] is False
        assert receipt['new_physical_law_proved'] is False
        assert receipt['independent_world_attested'] is False
        assert receipt['digest'] == digest_payload({k:v for k,v in receipt.items() if k!='digest'})
        assert 'knowledge_commit' not in receipt
    with __import__('pytest').raises(ValueError, match='UNSEALED'):
        api.run_verified_frontier_research(frontier_candidate_id='THEORY-JUNCTION-FORGED')


def test_c115_one_junction_commits_only_unpromoted_external_research_experience(tmp_path, monkeypatch):
    """Existing KnowledgeEvolution is the sole writer: the release remains sealed."""
    import hashlib
    from source.organs.orchestration.api import LawSpaceAPI
    monkeypatch.setenv('PHI_STATE_DIR', str(tmp_path / 'state'))
    api = LawSpaceAPI(ROOT)
    cid = 'THEORY-JUNCTION-92720BA679A1197551E0'
    control = (ROOT / 'data/frontiers/ATLAS_ACTIVE_CANDIDATES_CURRENT.jsonl')
    before = hashlib.sha256(control.read_bytes()).hexdigest()
    first = api.run_verified_frontier_research(frontier_candidate_id=cid, persist=False)
    assert first['all_individual_projections_proved'] is True
    assert first['all_source_world_data_bindings_ready'] is False
    assert first['joint_cross_domain_operator_proved'] is False
    stored = api.run_verified_frontier_research(frontier_candidate_id=cid, persist=True)
    assert stored['knowledge_commit']['status'] == 'RESEARCH_ORGAN_EXPERIENCE_COMMITTED'
    assert stored['digest'] == first['digest']
    assert hashlib.sha256(control.read_bytes()).hexdigest() == before
    # A different, sealed NSE obligation cannot be routed to an F22 projector.
    blocked = api.run_verified_frontier_research(
        frontier_candidate_id='ATLAS-NSE-UNKNOWN-INTERBAND-OPERATOR')
    assert blocked['status'] == 'BLOCKED_MISSING_ATTESTED_TYPED_OPERATOR_BINDING'
    assert blocked['executed_api_method'] is None
    assert blocked['scientific_claim_promoted'] is False


def test_c116_real_C69_higher_order_formal_chain_and_no_go():
    """Native exact Fourier normal-form prefix, general finite-order theorem boundary."""
    from evaluation.law_space_blind_recovery_experiment import run_c116_higher_order_heat_normal_form_audit
    from source.lawspace.schema import digest_payload
    result=run_c116_higher_order_heat_normal_form_audit()
    assert result['digest']==digest_payload({k:v for k,v in result.items() if k!='digest'})
    assert result['status'].startswith('PASS_EXACT_C69_THREE_CORRECTORS')
    assert result['aggregate']['native_C69_evaluations']==5
    assert result['aggregate']['certified_corrector_order_prefix']==[3,4,5]
    assert result['aggregate']['current_active_frontier_objects_preserved']==34
    theorem=result['formal_homological_theorem']
    assert theorem['any_preassigned_finite_degree_formally_constructible']
    assert theorem['actual_exact_native_orders_certified']==[3,4,5]
    assert theorem['exact_sextic_T6_computed'] is False
    assert theorem['infinite_normal_form_series_convergence_proved'] is False
    assert theorem['odd_degree_finite_truncation_global_coercivity_impossible_on_nonzero_witness']
    assert result['claim_boundary']['cutoff_independent_G17_proved'] is False
    assert result['claim_boundary']['new_neural_or_parallel_Fourier_engine_created'] is False
    assert all(row['fourth_order_stokes_residual_exact_zero'] and row['fifth_order_stokes_residual_exact_zero'] for row in result['native_exact_fourier_receipts'])


def test_c117_all_order_exact_lie_stokes_native_3d_invariant_sector_and_generic():
    """Exact C69 prefixes + 128 higher orders, without parallel Fourier solver."""
    from evaluation.law_space_blind_recovery_experiment import run_c117_unbounded_order_exact_native_research
    from source.lawspace.schema import digest_payload
    report=run_c117_unbounded_order_exact_native_research()
    assert report['digest']==digest_payload({k:v for k,v in report.items() if k!='digest'})
    assert report['native_C69_crosscheck_count']==3
    assert report['invariant_shear_hierarchy']['computed_order_count']==126
    assert report['invariant_shear_hierarchy']['certificates'][-1]['order']==128
    assert report['certified_true_3D_Galerkin_sextic']['T6_at_a_b_d_equals_1']!='0'
    assert report['result_boundary']['restricted_normal_form_infinite_series_analytic']
    assert report['result_boundary']['infinite_series_full_3D_NSE_proved_convergent'] is False
    assert report['result_boundary']['global_3D_NSE_regularity_established'] is False


def test_c118_cross_domain_3d_nse_exact_prefix_and_generic_tail_boundary():
    """Deep native Fourier support + general typed Lie algebra, not an NSE proof."""
    from evaluation.law_space_blind_recovery_experiment import run_c118_cross_domain_higher_order_frontier
    from source.lawspace.schema import digest_payload
    r=run_c118_cross_domain_higher_order_frontier()
    assert r['digest']==digest_payload({k:v for k,v in r.items() if k!='digest'})
    assert [a['nonzero_quartet_groups'] for a in r['true_3D_NSE_C69_extended_support']]==[3,5,8]
    assert r['true_3D_NSE_C69_extended_support'][2]['raw_quartic_source_terms']==368
    assert all(a['exact_3D_Galerkin_C69_checks_pass'] for a in r['true_3D_NSE_C69_extended_support'])
    examples=r['other_scientific_quadratic_generator_cases']
    assert [c['coordinates'] for c in examples]==[1,2,4]
    assert examples[0]['quadratic_energy_conserving'] is False
    assert examples[1]['quadratic_energy_conserving'] is True
    assert examples[2]['quadratic_energy_conserving'] is True
    assert all(c['all_homological_checks_pass'] for c in examples)
    assert r['scientific_findings']['N_independent_G17_proved'] is False
    assert r['scientific_findings']['full_3D_NSE_6th_corrector_on_expanded_support_computed'] is False
    assert r['previous_scientific_frontier_count_preserved']==34


def test_c119_full_36d_leray_unbounded_order_signed_sextic_and_septic():
    """Real 3D Galerkin carrier, weighted kinetic energy, signed sixth no-go."""
    import base64, gzip, hashlib, json
    from evaluation.law_space_blind_recovery_experiment import run_c119_full_3d_leray_hierarchy
    from source.lawspace.schema import digest_payload
    # Execute a small exact prefix of the SAME unrestricted native core.
    direct=run_c119_full_3d_leray_hierarchy(maximum_order=3)
    assert direct['count_real_coordinates']==36
    assert direct['nonlinear_quadratic_monomial_count']==384
    assert direct['initial_cubic_monomial_count']==48
    assert direct['complete_exact_sparse_polynomial_certificate']['native_receipt_digest']
    assert direct['claim_boundary']['N_independent_G17_proved'] is False
    assert direct['all_finite_order_grammar_no_fixed_degree_ceiling'] is True
    # Full-seventh-order existing Math-Only report has complete coefficients.
    full=json.loads((ROOT/'reports/ATLAS_C119_FULL_3D_LERAY_HIERARCHY_CURRENT.json').read_text())
    assert full['digest']==digest_payload({k:v for k,v in full.items() if k!='digest'})
    assert [x['source_terms'] for x in full['per_degree_term_counts']]==[48,1224,13104,123436]
    assert full['per_degree_term_counts'][-1]['next_source_terms']==959520
    assert full['terminal_corrector_order']==7
    resolvent=full['nonperturbative_finite_galerkin_signed_resolvent']
    assert resolvent['digest']==digest_payload({k:v for k,v in resolvent.items() if k!='digest'})
    assert resolvent['full_physical_Q_identity_exact']
    assert resolvent['quadratic_energy_identity_exact_zero']
    assert resolvent['stokes_rate_min']=='1' and resolvent['stokes_rate_max']=='2'
    assert resolvent['bilinear_weighted_bound_beta_exact']=='96 + 96*sqrt(2)'
    assert resolvent['certified_local_convergence_radius_kinetic_norm']=='-1/7680 + sqrt(2)/7680'
    assert resolvent['scientific_boundary']['finite_N_full_corrector_series_converges_near_zero'] is True
    assert full['claim_boundary']['finite_N_local_infinite_corrector_series_convergence_proved'] is True
    assert resolvent['scientific_boundary']['N_uniform_G17_proved'] is False
    assert resolvent['scientific_boundary']['identified_with_formal_corrector_series_globally'] is False
    assert full['physical_signed_sixth_order_witnesses']['C48']['T6']=='23875/576 - 23875*sqrt(2)/576'
    assert full['physical_signed_sixth_order_witnesses']['G24']['T6']=='-4979875/576 + 4979875*sqrt(2)/576'
    raw=gzip.decompress(base64.b64decode(full['complete_exact_sparse_polynomial_certificate']['compressed_payload_base64']))
    assert hashlib.sha256(raw).hexdigest()==full['complete_exact_sparse_polynomial_certificate']['uncompressed_json_sha256']
    receipt=json.loads(raw)
    assert receipt['per_degree_term_counts'][-1]['next_source_terms']==959520
    assert receipt['generator_energy_structure']['quadratic_nonlinearity_preserves_specified_diagonal_energy']
    assert all(row['homological_residual_exact_zero'] and row['nonlinear_lie_residual_exact_zero'] for row in receipt['certificates'])


def test_c120_cutoff_uniform_eventual_phase_gate_is_native_c60_and_G17_remains_open():
    """Exact symbolic C60 extension, both optimized branches and claim boundary."""
    import json
    from source.lawspace.schema import digest_payload
    from evaluation.law_space_blind_recovery_experiment import run_c120_uniform_critical_relaxation
    research=run_c120_uniform_critical_relaxation()
    saved=json.loads((ROOT/'reports/ATLAS_C120_CRITICAL_DEFECT_RELAXATION_CURRENT.json').read_text())
    assert research==saved
    assert research['digest']==digest_payload({k:v for k,v in research.items() if k!='digest'})
    assert len(research['algebraic_branch_controls'])==2
    assert [x['algebraic_branch'] for x in research['algebraic_branch_controls']]==['z_le_one','z_gt_one']
    assert research['analytic_core']['positive_full_critical_defect_exactly_zero_after_common_time']
    assert research['active_frontier_obligations_preserved']==34
    assert research['claim_boundary']['previous_C119_report_and_coefficients_unchanged']
    assert research['claim_boundary']['uniform_in_N_initial_window_budget_proved'] is False
    assert research['claim_boundary']['G17_proved'] is False
    assert research['claim_boundary']['any_fixed_corrector_degree_ceiling_introduced'] is False


def test_c121_two_sided_critical_budget_and_energy_conserving_no_go():
    """C60/C120 endpoints remain exact; global convergence fails even with x.B=0."""
    import json
    from source.lawspace.schema import digest_payload
    from evaluation.law_space_blind_recovery_experiment import run_c121_two_sided_critical_window_and_energy_no_go
    report=run_c121_two_sided_critical_window_and_energy_no_go()
    saved=json.loads((ROOT/'reports/ATLAS_C121_TWO_SIDED_WINDOW_AND_ENERGY_NO_GO_CURRENT.json').read_text())
    assert saved==report
    assert report['digest']==digest_payload({k:v for k,v in report.items() if k!='digest'})
    assert len(report['two_sided_critical_defect_bridge'])==2
    witness=report['non_NSE_obstruction']
    assert witness['exact_nonlin_energy_preservation']
    assert witness['real_Taylor_convergence_radius']=='pi*nu/2'
    assert witness['formal_hierarchy_actual_full_degree_checked_through']==24
    assert all(row['exact_series_match'] for row in witness['checked_axis_coefficients'])
    values={row['degree']:row['restricted_coefficient'] for row in witness['checked_axis_coefficients']}
    assert values[4]=='-1/12' and values[6]=='1/45' and values[8]=='-17/2520'
    assert report['claim_boundary']['middle_interval_uniform_N_budget_proved'] is False
    assert report['claim_boundary']['G17_proved'] is False
    assert report['claim_boundary']['global_unforced_3D_NSE_regularity_proved'] is False
    assert report['active_frontier_obligations_preserved']==34


def test_c122_full_defect_concentration_native_c103_audit():
    """C122 signed full Q only: exact half-power ledger and six native C103 paths."""
    import json
    from source.lawspace.schema import digest_payload
    from evaluation.law_space_blind_recovery_experiment import run_c122_critical_defect_concentration
    report=run_c122_critical_defect_concentration()
    stored=json.loads((ROOT/'reports/ATLAS_C122_CRITICAL_DEFECT_CONCENTRATION_CURRENT.json').read_text())
    assert report==stored
    assert report['digest']==digest_payload({k:v for k,v in report.items() if k!='digest'})
    assert len(report['exact_analytic_ledger'])==2
    assert len(report['true_three_dimensional_galerkin_controls'])==6
    assert all(r['integrator_success'] for r in report['true_three_dimensional_galerkin_controls'])
    assert all(r['abs_energy_trapezoid_residual']<1e-6 for r in report['true_three_dimensional_galerkin_controls'])
    assert report['active_frontier_obligations_preserved']==34
    assert not report['claim_boundary']['uniform_middle_interval_integral_D_proved']
    assert not report['claim_boundary']['P19_or_G17_proved']
    assert not report['claim_boundary']['corrector_order_cap_added']


def test_c123_signed_active_excursions_preserve_full_Q_and_order_unbounded():
    """C123 identity, no conflation of full Q with G.17 internal transfer."""
    from source.lawspace.api import LawSpaceAPI
    api=LawSpaceAPI(ROOT)
    for order in (3,7,24,128):
        r=api.analyze_phi_functional_estimate({
            'kind':'CRITICAL_SIGNED_EXCURSION_IDENTITY',
            'viscosity':'1/20','enstrophy_threshold':'5',
            'corrector_order':order})
        assert r['arbitrary_finite_corrector_order']==order
        assert r['toy_example_not_NSE']['integrated_positive_defect']=='38/3'
        assert r['old_G17_source']=='RESTRICTED_INTERNAL_I_NOT_FULL_Q'
        audit=r['audit_of_endpoint_variation']
        assert audit['classification']=='EXACT_IDENTITY_NOT_A_NEW_APRIORI_ESTIMATE'
        assert audit['countermodel_not_NSE']['positive_defect_L1_lower_bound']==               'pi*exp(-2*pi)*(n-2)/6'
        assert audit['countermodel_not_NSE']['physical_NSE_counterexample'] is False
        assert audit['new_cutoff_uniform_inequality_proved'] is False
        assert not r['claim_boundary']['P19_or_G17_proved']
        assert not r['claim_boundary']['corrector_degree_cap_added']


def test_c124_native_phase_enstrophy_axis_birth_and_conditional_budget():
    """C124: genuine existing C103 Fourier dynamics, not a fitted NSE surrogate."""
    from source.lawspace.api import LawSpaceAPI
    api=LawSpaceAPI(ROOT)
    r=api.analyze_phi_functional_estimate({
        'kind':'CRITICAL_PHASE_ENSTROPHY_AXIS_DISCOVERY',
        'viscosity':'1/20','amplitude':'3','high_enstrophy_level':'10',
        'cutoff_squared_values':[8,12], 'time_horizon':'1/20','time_samples':9})
    assert len(r['research_local_derived_axis_births'])==3
    assert r['mathematical_certificate']['completion_of_square_symbolically_verified']
    assert r['mathematical_certificate']['unconditional_cutoff_uniform_P_L1']
    assert len(r['physical_controls'])==6
    for n in (8,12):
        field={row['field']:row for row in r['physical_controls'] if row['N_squared']==n}
        pos,neg,mono=(field[s] for s in ('C48_PHASE_SIGNED',
                              'C48_PHASE_REVERSED','SINGLE_SPHERE_MIXED_HELICITY'))
        assert pos['physical_energy_initial']==neg['physical_energy_initial']==18.0
        assert pos['physical_enstrophy_initial']==neg['physical_enstrophy_initial']==22.5
        assert pos['physical_Q_initial']>0>neg['physical_Q_initial']
        assert pos['phase_alignment_initial']>0>neg['phase_alignment_initial']
        assert pos['born_Fourier_coordinate_count']>=12
        assert pos['active_high_enstrophy_sample_count']==9
        assert neg['active_high_enstrophy_sample_count']==0
        assert mono['physical_Q_initial']==0
        assert mono['phase_alignment_Lie_derivative_initial']>0
        assert mono['active_high_enstrophy_sample_count']>0
        for row in field.values():
            assert row['integrator_success']
            assert row['signed_phase_majorant_trapezoid']+1e-10>=row['positive_defect_trapezoid']
            assert row['max_pointwise_majorant_residual']<=1e-8
    assert r['claim_boundary']['sup_N_int_P_proved_from_existing_C122_Sobolev_estimate']
    assert not r['claim_boundary']['sup_N_int_ZP_proved']
    assert not r['claim_boundary']['G17_restricted_I_proved']
    assert not r['claim_boundary']['global_unforced_3D_NSE_regularity_proved']
    assert r['claim_boundary']['no_fixed_corrector_degree_ceiling']


def test_c125_signed_viscous_resonance_actual_nse_sharpness_and_weighted_budget():
    """C125: sharpness on true C48 and unchanged C103 Galerkin states."""
    from source.lawspace.api import LawSpaceAPI
    api=LawSpaceAPI(ROOT)
    r=api.analyze_phi_functional_estimate({
        'kind':'CRITICAL_VISCOUS_RESONANCE_DEPLETION',
        'viscosity':'1/20','amplitude':'3',
        'cutoff_squared_values':[8,12],
        'time_horizon':'1/20','time_samples':9})
    c=r['exact_certificate']
    assert c['phase_viscous_factorization_symbolically_exact']
    assert c['saturation_sharp_at_Q_equal_2nuY']
    assert c['cutoff_uniform_weighted_defect_L1']
    assert len(r['physical_exact_C48_sharpness'])==2
    gate,sharp=r['physical_exact_C48_sharpness']
    assert gate['D_exact']=='0'
    assert gate['strictly_positive_C124_upper_bound']
    assert not gate['upper_bound_equals_actual_defect']
    assert sharp['upper_bound_equals_actual_defect']
    assert sharp['r_exact']=='1/2'
    assert len(r['physical_C103_endpoint_controls'])==6
    for item in r['physical_C103_endpoint_controls']:
        assert item['born_Fourier_coordinate_count']>=12
        for ep in item['endpoints']:
            assert abs(ep['signed_factorization_residual'])<1e-8
            assert 0<=ep['signed_viscous_saturation']<=1+1e-12
    assert not r['claim_boundary']['sup_N_int_D_proved']
    assert not r['claim_boundary']['G17_restricted_high_frequency_budget_proved']
    assert not r['claim_boundary']['unforced_global_3D_NSE_regularity_proved']


def test_c130_general_autonomous_open_frontier_persists_and_resumes_immutable_tree(tmp_path, monkeypatch):
    """C130: one owner, all sealed domains, external CAS memory and replay."""
    from source.organs.orchestration.api import LawSpaceAPI
    from source.organs.research.research_cycle import PersistentResearchPortfolioOwner
    from source.organs.foundation.schema import digest_payload

    monkeypatch.setenv('PHI_STATE_DIR', str(tmp_path / 'scientific-memory'))
    monkeypatch.setenv('PYTHONDONTWRITEBYTECODE', '1')
    import sys
    monkeypatch.setattr(sys, 'dont_write_bytecode', True)
    api = LawSpaceAPI(ROOT)
    initial = api.runtime.verify_frozen_system_tree()
    first = api.run_autonomous_open_frontier_cycle(action_budget=2, persist=True)
    assert first['status'] == 'OPEN_FRONTIER_CYCLE_COMMITTED'
    assert first['active_candidate_count'] >= 4106 + 2382
    assert len(first['actions']) == 2
    assert len({row['candidate_id'] for row in first['actions']}) == 2
    assert all(row['native_owner_receipt']['digest'] == digest_payload({
        k: v for k, v in row['native_owner_receipt'].items() if k != 'digest'})
               for row in first['actions'])
    assert all(row['persistence']['status'] == 'PERSISTENT_RESEARCH_PORTFOLIO_COMMITTED'
               for row in first['actions'])
    assert api.runtime.verify_frozen_system_tree() == initial
    after_restart = LawSpaceAPI(ROOT)
    third = after_restart.run_autonomous_open_frontier_cycle(action_budget=1, persist=True)
    assert third['status'] == 'OPEN_FRONTIER_CYCLE_COMMITTED'
    assert third['actions'][0]['progress']['next_step'] == 3
    assert third['actions'][0]['candidate_id'] not in {row['candidate_id'] for row in first['actions']}
    portfolio = PersistentResearchPortfolioOwner(after_restart.runtime)
    replay = portfolio.verify_replay()
    assert replay['replay_verified'] is True
    assert replay['event_count'] == 3
    assert replay['candidate_count'] == 3
    assert replay['theorems_proved_by_journal'] == 0
    progress = after_restart.get_autonomous_open_frontier_progress()
    assert progress['exists'] is True
    assert progress['progress']['next_step'] == 3
    assert progress['replay_verified'] is True
    assert progress['system_tree_unchanged'] is True
    assert after_restart.runtime.verify_frozen_system_tree() == initial
    # Preview evaluates evidence without changing the single shared portfolio.
    before_preview = portfolio.load().get('digest')
    preview = after_restart.run_autonomous_open_frontier_cycle(action_budget=1, persist=False)
    assert preview['status'] == 'OPEN_FRONTIER_READ_ONLY_PREVIEW'
    assert portfolio.load().get('digest') == before_preview


def test_c130_frozen_system_fails_closed_on_tampering_and_file_addition(tmp_path, monkeypatch):
    """A research run is rejected before opening its external commit journal."""
    import os
    import shutil
    from source.organs.orchestration.api import LawSpaceAPI
    from source.organs.research.research_cycle import PersistentResearchPortfolioOwner

    monkeypatch.setenv('PHI_STATE_DIR', str(tmp_path / 'outside-memory'))
    monkeypatch.setenv('PYTHONDONTWRITEBYTECODE', '1')
    import sys
    monkeypatch.setattr(sys, 'dont_write_bytecode', True)
    isolated = tmp_path / 'sealed-copy'
    # Fast hardlink clone; always unlink changed file before writing, so the
    # original release bytes cannot be modified by this negative control.
    shutil.copytree(ROOT, isolated, copy_function=os.link)
    api = LawSpaceAPI(isolated)
    assert api.runtime.verify_frozen_system_tree()['status'] == 'PASS_FROZEN_SYSTEM_TREE'
    extra = isolated / 'unregistered_scientific_modifier.py'
    extra.write_text('print("should never load")\n', encoding='utf-8')
    with pytest.raises(RuntimeError, match='FROZEN_SYSTEM_FILE_SET_MUTATION'):
        api.run_autonomous_open_frontier_cycle(action_budget=1)
    extra.unlink()
    extra_dir = isolated / 'unregistered_scientific_directory'
    extra_dir.mkdir()
    with pytest.raises(RuntimeError, match='FROZEN_SYSTEM_DIRECTORY_SET_MUTATION'):
        api.run_autonomous_open_frontier_cycle(action_budget=1)
    extra_dir.rmdir()
    target = isolated / 'README.md'
    data = target.read_bytes()
    target.unlink()  # break the hardlink before touching bytes
    target.write_bytes(data + b'\n# changed\n')
    with pytest.raises(RuntimeError, match='FROZEN_SYSTEM_FILE_CHANGED:README.md'):
        api.run_autonomous_open_frontier_cycle(action_budget=1)
    assert not PersistentResearchPortfolioOwner(api.runtime).path.exists()


def test_c133_all_science_breadth_and_residual_depth_persisted(tmp_path, monkeypatch):
    """All original sciences remain visible; a depth revisit follows its OWN receipt."""
    from source.organs.orchestration.api import LawSpaceAPI
    from source.organs.research.research_cycle import PersistentResearchPortfolioOwner
    monkeypatch.setenv('PHI_STATE_DIR', str(tmp_path / 'c133-external-memory'))
    monkeypatch.setenv('PYTHONDONTWRITEBYTECODE', '1')
    import sys
    monkeypatch.setattr(sys, 'dont_write_bytecode', True)
    api = LawSpaceAPI(ROOT)
    first = api.run_autonomous_open_frontier_cycle(action_budget=3, persist=True)
    domains = set(first['available_scientific_domain_ids'])
    assert {'mathematics', 'physics', 'biology', 'chemistry',
            'materials_science', 'astronomy', 'earth_systems'}.issubset(domains)
    assert first['scientific_domain_filter_applied'] is False
    assert all(x['frozen_action']['exploration_lane'] == 'BREADTH_DISCOVERY'
               for x in first['actions'])
    previous = {x['candidate_id']: x['native_owner_receipt'] for x in first['actions']}
    fresh = LawSpaceAPI(ROOT)
    depth = fresh.run_autonomous_open_frontier_cycle(action_budget=1, persist=True)
    action = depth['actions'][0]
    assert action['frozen_action']['exploration_lane'] == 'DEPTH_REVISIT'
    assert action['candidate_id'] in previous
    assert action['frozen_action']['previous_owner_receipt_digest'] == previous[action['candidate_id']]['digest']
    assert action['frozen_action']['required_obligation'] == previous[action['candidate_id']]['next_obligation']
    assert action['progress']['depth_step_count'] == 1
    assert action['progress']['breadth_step_count'] == 3
    fifth = LawSpaceAPI(ROOT).run_autonomous_open_frontier_cycle(action_budget=1, persist=True)
    assert fifth['actions'][0]['frozen_action']['exploration_lane'] == 'BREADTH_DISCOVERY'
    assert fifth['actions'][0]['candidate_id'] not in previous
    assert PersistentResearchPortfolioOwner(fresh.runtime).verify_replay()['replay_verified']
    assert fresh.runtime.verify_frozen_system_tree()['status'] == 'PASS_FROZEN_SYSTEM_TREE'


def test_c133_nonexistent_science_provider_stays_open_for_birth():
    """No fixed connector whitelist as a hypothesis deletion rule or fake access."""
    from source.organs.observations.source_capabilities import match_source_provider
    from source.organs.foundation.schema import digest_payload
    row = match_source_provider({
        'domain_id':'unregistered_future_science',
        'needed_observable':'yet_to_be_invented_instrument',
        'axis_id':'future_axis'}, ROOT)
    assert row['status'] == 'NO_CAPABLE_PROVIDER'
    assert row['next_research_obligation'] == 'CAPABILITY_GAP'
    born = row['research_local_connector_birth']
    assert born['scientific_hypothesis_rejected'] is False
    assert born['provider_installed'] is False
    assert born['external_authorization_required'] is True
    assert row['digest'] == digest_payload({k:v for k,v in row.items() if k != 'digest'})


def test_c133_no_hard_five_resolution_limit_in_method_navigation():
    from source.organs.orchestration.api import LawSpaceAPI
    selected = LawSpaceAPI(ROOT).choose_internal_research_methods({
        'question':'Research all requested Fourier resolutions',
        'dynamics_specification':{
            'kind':'fourier_galerkin', 'resolutions':list(range(1, 14)),
        },
    })
    assert selected['selected_primary_method'] == 'run_universal_dynamics_research'
    assert selected['primary_route_status'] == 'READY'
    assert selected['scientific_claim_issued_by_method_choice'] is False


def test_c133_existing_mathematical_owner_accepts_six_shells_and_thirteen_real_modes():
    """Test the actual executor, not merely the API navigation contract."""
    from source.organs.mathematics.mathematical_invention import (
        AutonomousMathematicalCandidateBirthEngine, FunctionalEstimateCalculus)
    modes = [{'axis': f'x{i}', 'wavevector': [i,0,0],
              'polarization': [0,1,0]} for i in range(1,14)]
    result = FunctionalEstimateCalculus.derive_projected_fourier_flow(
        modes=modes, viscosity='1')
    assert len(result['coordinates']) == 13
    assert len(result['evolution']) == 13
    nested = {'kind': 'fourier_galerkin',
              'resolutions': [{'modes':modes[:i]} for i in range(1,7)]}
    research = AutonomousMathematicalCandidateBirthEngine().investigate_typed_dynamics(
        question='Sealed six nested Fourier shells without supplied solution',
        specification=nested, research_budget=1)
    assert research['status'] == 'EXACT_FINITE_DYNAMIC_RELATIONS_WITH_OPEN_FRONTIER'
    assert len(research['resolution_transfers']) == 5
    assert len(research['dissipative_quadratic_hierarchies']) == 6


def test_c135_sealed_u1_u2_u5_route_to_real_existing_owners_without_claim_inflation(tmp_path, monkeypatch):
    """An archived candidate must reach the correct native owner, not generic birth."""
    import json
    from source.organs.foundation.schema import digest_payload
    from source.organs.observations.source_capabilities import execute_universal_obligation_step
    monkeypatch.setenv('PHI_STATE_DIR', str(tmp_path / 'out-of-tree-science'))
    by_stage = {}
    with (ROOT / 'data/frontiers/ATLAS_ACTIVE_CANDIDATES_CURRENT.jsonl').open() as stream:
        for line in stream:
            row = json.loads(line)
            stage = row['promotion_path']['next_gate'][:2]
            if stage in ('U1', 'U2', 'U5') and stage not in by_stage:
                by_stage[stage] = row
            if len(by_stage) == 3:
                break
    assert set(by_stage) == {'U1', 'U2', 'U5'}
    statuses = {}
    for stage, row in by_stage.items():
        receipt = execute_universal_obligation_step(ROOT, obligation_record={
            'candidate_id': row['candidate_id'],
            'required_obligation': row['promotion_path']['next_gate'],
            'candidate_record': row,
            'source': 'SEALED_ACTIVE_CANDIDATE_REGISTRY',
        })
        assert receipt['digest'] == digest_payload({k: v for k, v in receipt.items() if k != 'digest'})
        assert receipt['owner_input_contract']['candidate_record_digest'] == row['record_digest']
        assert receipt['knowledge_state_mutated'] is False
        assert receipt['scientific_promotion_allowed'] is False
        statuses[stage] = receipt
    assert statuses['U1']['execution_status'] == 'NATIVE_TYPED_HYPOTHESIS_BINDING_GAP_IDENTIFIED'
    assert statuses['U1']['residual']['missing_axes']
    assert statuses['U2']['execution_status'] == 'EXACT_DIMENSIONAL_OPERATOR_EXECUTED_READ_ONLY'
    assert statuses['U2']['produced_object']['quantity_projection']['quantity_count'] > 0
    assert statuses['U2']['next_obligation'] in ('FUNCTION_LANGUAGE_BIRTH', 'EVIDENCE_VERIFICATION', 'FRONTIER_CONTINUATION')
    assert statuses['U5']['execution_status'] == 'NATIVE_U5_ATTEMPT_EXECUTED_FAIL_CLOSED'
    assert statuses['U5']['verification_status'] in ('U5_BLOCKED', 'U5_DATA_PENDING', 'U5_FAIL')
    assert statuses['U5']['produced_object']['u5_attempt']['promotion_allowed'] is False


def test_c135_typed_research_birth_followup_and_forged_candidate_rejected(tmp_path, monkeypatch):
    import copy, json
    import pytest
    from source.organs.observations.source_capabilities import execute_universal_obligation_step
    monkeypatch.setenv('PHI_STATE_DIR', str(tmp_path / 'science'))
    with (ROOT / 'data/frontiers/ATLAS_ACTIVE_CANDIDATES_CURRENT.jsonl').open() as stream:
        row = next(json.loads(x) for x in stream if 'U1_TYPED_HYPOTHESIS_BINDING' in x)
    record = {'candidate_id': row['candidate_id'], 'candidate_record': row,
              'required_obligation': 'SEMANTIC_BRIDGE_BIRTH', 'source': 'SEALED_ACTIVE_CANDIDATE_REGISTRY'}
    result = execute_universal_obligation_step(ROOT, obligation_record=record)
    assert result['execution_status'] == 'NATIVE_RESEARCH_LOCAL_UNKNOWN_CLASSIFIED_READ_ONLY'
    assert result['produced_object']['canonical_axis_status'] == 'NOT_CANONICAL'
    assert result['produced_object']['claim_boundary']['canonical_axis_created'] is False
    assert result['next_obligation'] == 'OBSERVABLE_CONTRACT'
    invalid = copy.deepcopy(row)
    invalid['payload']['axis_ids'].append('unattested.dummy')
    with pytest.raises(ValueError, match='digest mismatch'):
        execute_universal_obligation_step(ROOT, obligation_record={**record,'candidate_record':invalid})
    with pytest.raises(ValueError, match='ID mismatch'):
        execute_universal_obligation_step(ROOT, obligation_record={**record,'candidate_id':'OTHER'})
    missing = execute_universal_obligation_step(ROOT, obligation_record={
        'candidate_id':row['candidate_id'], 'required_obligation':'U1_TYPED_HYPOTHESIS_BINDING'})
    assert missing['execution_status'] == 'TYPED_HYPOTHESIS_BLOCKED_FULL_CANDIDATE_REQUIRED'


def test_c135_massive_competing_frontier_resumes_with_real_typed_stage_receipts(tmp_path, monkeypatch):
    """Whole sealed frontier, stage competition, breadth/depth, and one event journal."""
    import sys
    from source.organs.orchestration.api import LawSpaceAPI
    from source.organs.research.research_cycle import PersistentResearchPortfolioOwner
    monkeypatch.setenv('PHI_STATE_DIR', str(tmp_path / 'unified-science'))
    monkeypatch.setattr(sys, 'dont_write_bytecode', True)
    api = LawSpaceAPI(ROOT)
    frozen = api.runtime.verify_frozen_system_tree()
    results = api.run_autonomous_open_frontier_cycle(action_budget=4, persist=True)
    assert results['active_candidate_count'] >= 4106 + 2382
    assert results['stage_routing_status'] == 'FULL_SEALED_RECORD_TO_EXISTING_TYPED_OWNERS'
    assert results['laws_promoted_by_this_cycle'] == 0
    assert len({a['candidate_id'] for a in results['actions'][:3]}) == 3
    assert [a['frozen_action']['exploration_lane'] for a in results['actions']] == [
        'BREADTH_DISCOVERY','BREADTH_DISCOVERY','BREADTH_DISCOVERY','DEPTH_REVISIT']
    assert any(a['native_owner_receipt']['execution_status'].startswith(('NATIVE_', 'EXACT_'))
               for a in results['actions'][:3])
    assert results['actions'][-1]['frozen_action']['required_obligation'] == (
        next(a for a in results['actions'][:3]
             if a['candidate_id'] == results['actions'][-1]['candidate_id'])['native_owner_receipt']['next_obligation'])
    api2 = LawSpaceAPI(ROOT)
    later = api2.run_autonomous_open_frontier_cycle(action_budget=2, persist=True)
    assert later['actions'][0]['progress']['next_step'] == 5
    assert api2.runtime.verify_frozen_system_tree() == frozen
    portfolio = PersistentResearchPortfolioOwner(api2.runtime)
    replay = portfolio.verify_replay()
    assert replay['replay_verified'] is True and replay['event_count'] == 6
    assert api2.get_autonomous_open_frontier_progress()['progress']['promotion_stage_visits']


def test_c135_native_generator_enters_same_research_portfolio_without_fake_law(tmp_path, monkeypatch):
    """A generated cross-science model keeps all bytes and joins ONE scientific journal."""
    import sys
    from source.organs.orchestration.api import LawSpaceAPI
    from source.organs.research.research_cycle import PersistentResearchPortfolioOwner
    from source.organs.foundation.schema import digest_payload
    monkeypatch.setenv('PHI_STATE_DIR', str(tmp_path / 'generated-science'))
    monkeypatch.setattr(sys, 'dont_write_bytecode', True)
    api = LawSpaceAPI(ROOT)
    before = api.runtime.verify_frozen_system_tree()
    result = api.run_autonomous_open_frontier_cycle(
        action_budget=1, generation_budget=2, generation_domains=['mechanics'], persist=True)
    born = result['native_generation_intake']
    assert born['new_candidate_count'] == 2
    assert born['requested_count'] == 2
    assert born['available_generated_count'] >= 2
    assert result['same_portfolio_owner_for_generation_and_research'] is True
    assert result['active_candidate_count'] >= 4106 + 2382 + 2
    assert result['laws_promoted_by_this_cycle'] == born['scientific_laws_promoted'] == 0
    portfolio = PersistentResearchPortfolioOwner(api.runtime)
    state = portfolio.load()
    for cid in born['candidate_ids']:
        obj = state['entries'][cid]['native_generated_candidate']
        assert obj['candidate_id'] == cid
        assert obj['digest'] == digest_payload({**obj,'digest':''})
        assert state['entries'][cid]['epistemic_status'] == 'GENERATED_COMPOSITE_HYPOTHESIS_UNRESOLVED'
    assert portfolio.verify_replay()['replay_verified'] is True
    assert api.runtime.verify_frozen_system_tree() == before
    duplicate = api.run_autonomous_open_frontier_cycle(
        action_budget=1, generation_budget=2, generation_domains=['mechanics'], persist=True)
    assert duplicate['native_generation_intake']['new_candidate_count'] == 0
    assert portfolio.verify_replay()['replay_verified'] is True


def test_exact_multi_pi_basis_and_native_receipt_handoff_without_world_invention():
    import json
    import copy
    import pytest
    from source.organs.observations.source_capabilities import execute_universal_obligation_step
    from source.organs.foundation.schema import digest_payload
    from source.organs.orchestration.api import LawSpaceAPI
    u2 = None
    with (ROOT/'data/frontiers/ATLAS_ACTIVE_CANDIDATES_CURRENT.jsonl').open() as stream:
        for line in stream:
            record = json.loads(line)
            if record.get('promotion_path',{}).get('next_gate') != 'U2_EXACT_DIMENSIONAL_QUALIFICATION':
                continue
            receipt = execute_universal_obligation_step(ROOT, obligation_record={
                'candidate_id':record['candidate_id'], 'candidate_record':record,
                'required_obligation':'DIMENSIONAL_QUALIFICATION'})
            if receipt['verification_status'] == 'FUNCTION_FORM_REQUIRED_P_GT_1':
                u2 = record, receipt
                break
    assert u2 is not None, 'native multi-Pi candidate required'
    record, receipt = u2
    obj = receipt['produced_object']
    assert len(obj['pi_basis']) == obj['nullity'] > 1
    assert obj['pi_basis_exactly_verified'] is True
    handoff = {'candidate_id':record['candidate_id'], 'candidate_record':record,
               'required_obligation':'FUNCTION_LANGUAGE_BIRTH', 'previous_owner_receipt':receipt}
    result = execute_universal_obligation_step(ROOT, obligation_record=handoff)
    assert result['execution_status'] == 'NATIVE_MULTI_PI_IMPLICIT_FORM_COMPILED_READ_ONLY'
    assert result['produced_object']['pi_basis'] == obj['pi_basis']
    assert result['produced_object']['function_identified'] is False
    assert result['produced_object']['claim_boundary']['scientific_law_established'] is False
    assert result['owner_input_contract']['previous_owner_receipt_digest'] == receipt['digest']
    assert result['next_obligation'] == 'OBSERVABLE_CONTRACT'
    assert result['digest'] == digest_payload({k:v for k,v in result.items() if k!='digest'})
    damaged = copy.deepcopy(receipt)
    damaged['produced_object']['pi_basis'] = []
    with pytest.raises(ValueError,match='previous owner receipt digest'):
        execute_universal_obligation_step(ROOT, obligation_record={**handoff, 'previous_owner_receipt':damaged})
    wrong = copy.deepcopy(receipt)
    wrong['candidate_id'] = 'OTHER'
    wrong['digest'] = digest_payload({k:v for k,v in wrong.items() if k!='digest'})
    with pytest.raises(ValueError,match='previous owner receipt digest or candidate identity'):
        execute_universal_obligation_step(ROOT, obligation_record={**handoff,'previous_owner_receipt':wrong})


def test_generator_autoresumes_from_same_portfolio_after_restart(tmp_path, monkeypatch):
    import sys
    from source.organs.orchestration.api import LawSpaceAPI
    from source.organs.research.research_cycle import PersistentResearchPortfolioOwner
    monkeypatch.setenv('PHI_STATE_DIR', str(tmp_path/'research'))
    monkeypatch.setattr(sys, 'dont_write_bytecode', True)
    first = LawSpaceAPI(ROOT).run_autonomous_open_frontier_cycle(
        action_budget=1, generation_budget=2, generation_offset=None, generation_domains=['mechanics'], persist=True)
    second = LawSpaceAPI(ROOT).run_autonomous_open_frontier_cycle(
        action_budget=1, generation_budget=2, generation_offset=None, generation_domains=['mechanics'], persist=True)
    a = first['native_generation_intake']; b = second['native_generation_intake']
    assert a['new_candidate_count'] == b['new_candidate_count'] == 2
    assert a['generation_offset'] == 0 and b['generation_offset'] == 2
    assert not set(a['candidate_ids']) & set(b['candidate_ids'])
    assert b['generation_offset_auto_resumed_from_shared_memory'] is True
    owner = PersistentResearchPortfolioOwner(LawSpaceAPI(ROOT).runtime)
    state = owner.load()
    assert all(cid in state['entries'] for cid in a['candidate_ids'] + b['candidate_ids'])
    assert owner.verify_replay()['replay_verified'] is True
    assert second['laws_promoted_by_this_cycle'] == 0
