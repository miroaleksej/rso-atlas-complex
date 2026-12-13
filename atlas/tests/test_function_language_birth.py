import numpy as np

from source.lawspace.mathematical_invention import FunctionLanguageBirthEngine, MathematicalInventionKernel
from source.lawspace.query_research import QueryDrivenResearchOwner, predict_function_hypothesis


def _zero_dims(names):
    return {name: [0, 0, 0, 0, 0, 0, 0] for name in names}


def _surface(seed=2718, n=240):
    rng = np.random.default_rng(seed)
    x = rng.uniform(-2.5, 2.5, (n, 4))
    obs = {f"x{i}": x[:, i] for i in range(4)}
    dims = _zero_dims([*obs, "y"])
    return rng, x, obs, dims


def test_mathematical_invention_kernel_exposes_function_language_component_without_new_owner():
    import pathlib
    root = pathlib.Path(__file__).resolve().parents[1]
    kernel = MathematicalInventionKernel(root)
    contract = kernel.contract()
    assert contract["owner_id"].startswith("PHI-MATHEMATICAL-INVENTION-KERNEL/")
    assert contract["components"]["function_language_birth"] == "FUNCTION-LANGUAGE-BIRTH/1.0.0-COMPONENT"
    c = kernel.function_language.contract()
    assert c["authority"] == contract["owner_id"]
    assert c["fixed_global_language_catalog_is_primary_space"] is False


def test_observed_polynomial_or_trigonometric_data_cannot_create_scientific_law():
    q = QueryDrivenResearchOwner()
    for case in ('polynomial', 'periodic', 'localized', 'noise'):
        rng, x, obs, dims = _surface(seed=19)
        if case == 'polynomial':
            y = 0.8 + 0.4*x[:, 0] - 0.25*x[:, 1] + 0.7*x[:, 0]*x[:, 1]
        elif case == 'periodic':
            y = 1.2*np.sin(3*x[:, 0]) + 0.35*np.cos(2*x[:, 1])
        elif case == 'localized':
            y = np.exp(-1.5*((x[:, 0]-0.7)**2+(x[:, 1]+0.5)**2))
        else:
            y = rng.normal(size=len(x))
        obs['y'] = y
        out = q.search_function_forms(
            observations=obs, dimensions=dims, target_name='y',
            axis_names=[f'x{i}' for i in range(4)],
            hypothesis_budget=100, return_limit=20, permutation_count=5,
            function_language_birth=True)
        assert out['status'] == 'EXACT_SYMBOLIC_FUNCTION_CERTIFICATE_REQUIRED'
        assert out['dimension_kernel']['exact_rational_kernel_authority'] is True
        assert out['hypotheses'] == [] and out['selected_hypothesis'] is None
        assert out['regression_performed'] is False
        assert out['approximation_performed'] is False
        assert out['function_language_birth']['status'] == 'DISABLED_NUMERICAL_FITTING_FOR_LAW_DISCOVERY'
        assert out['claim_boundary']['law_established'] is False
        assert out['next_obligation'] == 'EXACT_SYMBOLIC_LAW_AND_IDENTITY_CERTIFICATE'


def test_operator_language_birth_uses_translation_meta_primitives_not_differential_catalog():
    import pathlib
    root = pathlib.Path(__file__).resolve().parents[1]
    kernel = MathematicalInventionKernel(root)
    c = kernel.operator_language.contract()
    assert c["authority"] == kernel.contract()["owner_id"]
    assert c["named_differential_operator_catalog_used"] is False
    assert c["fixed_derivative_order_catalog_used"] is False
    assert c["fixed_global_operator_rank_ceiling"] is None
    language = kernel.operator_language.invent(
        coordinate_dimensions={"t":[0,0,1,0,0,0,0],"x":[1,0,0,0,0,0,0],"y":[1,0,0,0,0,0,0]},
        field_dimensions={
            "u":[1,0,-1,0,0,0,0],"v":[1,0,-1,0,0,0,0],
            "p":[-1,1,-2,0,0,0,0],"rho":[-3,1,0,0,0,0,0],"nu":[2,0,-1,0,0,0,0],
        },
        target_field="u", search_shell_budget=6,
    )
    assert language["status"] == "GENERATED_OPERATOR_LANGUAGE"
    assert language["target_action"]["coordinate"] == "t"
    assert language["target_action"]["moment_rank"] == 1
    assert all(row["coordinate"] != "t" for row in language["generated_signatures"])
    ranks={row["moment_rank"] for row in language["generated_signatures"]}
    assert {1,2,3}.issubset(ranks)
    assert language["search_may_resume_beyond_budget"] is True
    assert language["claim_boundary"]["resource_budget_is_scientific_rank_ceiling"] is False


def test_operator_language_can_expand_pointwise_carrier_depth_without_named_term_catalog():
    import pathlib
    root = pathlib.Path(__file__).resolve().parents[1]
    kernel = MathematicalInventionKernel(root)
    common = dict(
        coordinate_dimensions={"t":[0,0,1,0,0,0,0],"x":[1,0,0,0,0,0,0]},
        field_dimensions={
            "u":[1,0,-1,0,0,0,0],"a":[1,0,-1,0,0,0,0],
            "c":[0,0,0,0,0,0,0],"d":[0,0,0,0,0,0,0],
        },
        target_field="u", search_shell_budget=5,
    )
    depth1 = kernel.operator_language.invent(**common, carrier_factor_budget=1)
    depth2 = kernel.operator_language.invent(**common, carrier_factor_budget=2)
    wanted = {
        "kind":"POINTWISE_MONOMIAL_X_LOCAL_TRANSLATION_MOMENT_RESPONSE",
        "response_field":"u","coordinate":"x","moment_rank":1,
        "carrier_factors":[{"field":"c","power":1},{"field":"u","power":1}],
        "carrier_factor_count":2,
    }
    def has(language):
        return any(all(row.get(k)==v for k,v in wanted.items()) for row in language["generated_signatures"])
    assert has(depth1) is False
    assert has(depth2) is True
    assert depth2["generated_signature_count"] > depth1["generated_signature_count"]
    assert depth2["claim_boundary"]["carrier_factor_budget_is_scientific_ceiling"] is False


def test_genesis_explicit_semantics_executes_in_existing_mathematical_invention_space(tmp_path):
    from source.lawspace.cognitive_genesis import AtlasGenesisBrain, fingerprint
    from source.lawspace.mathematical_invention import OperatorLanguageBirthEngine
    rng=np.random.default_rng(991)
    X=rng.uniform(-.8,.8,(200,4))
    y=2.4*X[:,0]*X[:,1]*X[:,2]+.04*X[:,3]
    brain=AtlasGenesisBrain(tmp_path/'genesis.json')
    frozen=brain.invent_neural_semantic_operator(X,y,episode_id='source-1',
        axis_ids=['a','b','c','d'],search_budget=24)
    assert frozen['status']=='FROZEN_EMPIRICAL_SEMANTICS'
    assert frozen['axis_arguments']==[0,1,2]
    formal=frozen['formal_semantic_receipt']
    assert formal['authority']==OperatorLanguageBirthEngine.synthesize_tensor_coordinate_semantics(
        axis_ids=['a','b','c','d'],axis_arguments=[0,1,2])['authority']
    assert frozen['digest']==fingerprint({k:v for k,v in frozen.items() if k!='digest'})
    assert brain.remember_semantic_operator(frozen)['status']=='SEMANTICS_RECORDED'
    assert brain.remember_semantic_operator(frozen)['status']=='ALREADY_RECORDED'
    restored=AtlasGenesisBrain(brain.path)
    future=rng.uniform(-.6,.6,(80,4))
    transfer=restored.freeze_semantic_transfer(source_digest=frozen['digest'],episode_id='other-world',
        future_X=future[:,::-1],future_axis_ids=['d','c','b','a'])
    assert transfer['axis_binding']=='EXPLICIT_ID_MAPPING'
    y_new=2.4*future[:,0]*future[:,1]*future[:,2]+.04*future[:,3]
    evidence=restored.receive_semantic_transfer_targets(freeze_digest=transfer['digest'],target_y=y_new)
    assert evidence['outcome']=='POSITIVE'
    negative=restored.freeze_semantic_transfer(source_digest=frozen['digest'],episode_id='sign-change-world',
        future_X=future,future_axis_ids=['a','b','c','d'])
    failed=restored.receive_semantic_transfer_targets(freeze_digest=negative['digest'],
        target_y=-2.4*future[:,0]*future[:,1]*future[:,2]+.04*future[:,3])
    assert failed['outcome']=='NEGATIVE'
    assert len(AtlasGenesisBrain(brain.path).state['semantic_transfer_outcomes'])==2
    assert restored.semantic_knowledge_landscape()['operators'][0]['positive_transfers']==1
    assert restored.semantic_knowledge_landscape()['operators'][0]['negative_transfers']==1
    altered=dict(frozen);altered['coefficients']=[0.]*len(altered['coefficients'])
    import pytest
    with pytest.raises(ValueError):brain.predict_semantic_operator(altered,future)
    with pytest.raises(ValueError):brain.predict_semantic_operator(frozen,future,axis_ids=['a','b','wrong','d'])


def test_genesis_semantic_lifecycle_uses_existing_public_owner(tmp_path,monkeypatch):
    from pathlib import Path
    from source.lawspace.api import LawSpaceAPI
    from pathlib import Path
    monkeypatch.setenv('PHI_STATE_DIR',str(tmp_path))
    api=LawSpaceAPI(Path(__file__).resolve().parents[1]);rng=np.random.default_rng(88)
    X=rng.uniform(-.8,.8,(135,3));y=2*X[:,0]*X[:,1]*X[:,2]+.08*X[:,0]
    future=rng.uniform(-.5,.5,(16,3))
    receipt=api.run_phi_neural_genesis_neurostructural_birth({'observed_X':X.tolist(),
        'observed_y':y.tolist(),'future_X':future.tolist(),'episode_id':'F9-API',
        'birth_mode':'SEMANTIC_K_ARY','structure_budget':18,'axis_ids':['u','v','w']})
    assert receipt['structure_freeze']['status']=='FROZEN_EMPIRICAL_SEMANTICS'
    assert receipt['external_semantics_not_neural_weights'] is True
    transfer=api.run_phi_neural_genesis_semantic_transfer({'source_digest':receipt['structure_freeze']['digest'],
        'episode_id':'F9-NEXT','future_X':future[:,::-1].tolist(),'future_axis_ids':['w','v','u']})
    feedback=api.record_phi_neural_genesis_semantic_transfer_outcome({
        'freeze_digest':transfer['frozen_transfer']['digest'],
        'observed_future_y':(2*np.prod(future,axis=1)+.08*future[:,0]).tolist()})
    assert feedback['outcome']['outcome']=='POSITIVE'


def test_f10_semantic_knowledge_survives_full_blank_neural_state(tmp_path):
    """Do not confuse cached neural predictions with executable stored mathematics."""
    from source.lawspace.cognitive_genesis import AtlasGenesisBrain, fingerprint
    import pytest
    rng=np.random.default_rng(1601)
    X=rng.uniform(-.8,.8,(220,4))
    y=.13*X[:,3]+4*np.prod(X[:,:3],axis=1)
    source=AtlasGenesisBrain(tmp_path/'trained-neural.json')
    proposed=source.propose(4,search_budget=12,exploration_budget=3,observed_X=X,observed_y=y,
                            operator_birth_budget=0)
    fitted=source.fit_and_freeze(X,y,proposed,validation_indices=np.arange(len(y))[::5])
    learned=source.learn(proposed,fitted,episode_id='learned-junctions',observation_count=len(y))
    assert learned['new_junctions']>0 and source.state['nodes']
    op=source.invent_neural_semantic_operator(X,y,episode_id='semantic-source',search_budget=24,
                                             axis_ids=['alpha','beta','gamma','delta'])
    assert op['status']=='FROZEN_EMPIRICAL_SEMANTICS'
    source.remember_semantic_operator(op)
    snapshot=source.export_semantic_knowledge_snapshot()
    assert 'nodes' not in snapshot and 'junctions' not in snapshot
    assert snapshot['neural_graph'] is None and snapshot['neural_parameters'] is None
    assert 'semantic_operator_research_receipts' in source.state
    fresh=AtlasGenesisBrain(tmp_path/'fresh-neural.json')
    assert fresh.restore_semantic_knowledge_snapshot(snapshot)['neural_junctions']==0
    restored=AtlasGenesisBrain(fresh.path)
    assert not restored.state['junctions'] and not restored.state['nodes']
    assert restored.state['worlds_seen']==0 and restored.state['observations_seen']==0
    target=rng.uniform(-.58,.58,(100,4))
    expected=source.predict_semantic_operator(op,target)
    predicted=restored.predict_from_semantic_knowledge(source_digest=op['digest'],
        future_X=target[:,::-1],future_axis_ids=['delta','gamma','beta','alpha'])
    assert np.allclose(predicted,expected,rtol=0,atol=2e-15)
    with pytest.raises(ValueError,match='absent'):
        AtlasGenesisBrain(tmp_path/'control.json').predict_from_semantic_knowledge(
            source_digest=op['digest'],future_X=target)
    with pytest.raises(ValueError,match='fresh blank'):
        restored.restore_semantic_knowledge_snapshot(snapshot)
    with pytest.raises(ValueError,match='unaligned'):
        restored.predict_from_semantic_knowledge(source_digest=op['digest'],future_X=target,
                                               future_axis_ids=['a','b','c','d'])
    bad=dict(snapshot);bad['operators']=[{**snapshot['operators'][0], 'coefficients':[0]*6}]
    bad['digest']=fingerprint({k:v for k,v in bad.items() if k!='digest'})
    with pytest.raises(ValueError,match='altered'):
        AtlasGenesisBrain(tmp_path/'tamper.json').restore_semantic_knowledge_snapshot(bad)


def test_f10_semantic_knowledge_cannot_leak_target_responses_through_recall(tmp_path,monkeypatch):
    import pytest
    from source.lawspace.api import LawSpaceAPI
    from pathlib import Path
    monkeypatch.setenv('PHI_STATE_DIR',str(tmp_path/'fresh-state'))
    api=LawSpaceAPI(Path(__file__).resolve().parents[1])
    assert hasattr(api,'export_phi_neural_genesis_semantic_knowledge')
    with pytest.raises(ValueError,match='future answers'):
        api.recall_phi_neural_genesis_semantic_knowledge({'future_y':[1], 'future_X':[[1,2,3]]})


def test_f11_births_executable_conditional_program_and_restores_without_neural_memory(tmp_path):
    import pytest
    from source.lawspace.cognitive_genesis import AtlasGenesisBrain, fingerprint
    from source.lawspace.mathematical_invention import OperatorLanguageBirthEngine
    rng=np.random.default_rng(24017)
    X=rng.uniform(-.9,.9,(360,4))
    y=.25+.45*X[:,0]-.15*X[:,1]+1.8*np.where(X[:,2]-X[:,0]>.09,1.,-1.)+rng.normal(0,.025,len(X))
    source=AtlasGenesisBrain(tmp_path/'source.json')
    op=source.invent_observational_computation_rule(X,y,episode_id='born-rule',
        axis_ids=['alpha','beta','gamma','delta'])
    assert op['status']=='FROZEN_EMPIRICAL_SEMANTICS'
    assert op['program']['tag']=='conditional'
    assert all(g>.5 for g in op['crossfold_incremental_gains'])
    assert op['operator_arity']>=2
    assert op['formal_semantic_receipt']['authority']==OperatorLanguageBirthEngine.compile_observational_program(
        axis_ids=op['axis_ids'],program=op['program'])['authority']
    source.remember_semantic_operator(op)
    snapshot=source.export_semantic_knowledge_snapshot()
    assert snapshot['neural_parameters'] is snapshot['neural_graph'] is None
    fresh=AtlasGenesisBrain(tmp_path/'empty.json')
    fresh.restore_semantic_knowledge_snapshot(snapshot)
    assert fresh.state['nodes']=={} and fresh.state['junctions']==[]
    future=rng.uniform(-.65,.65,(150,4))
    expected=source.predict_semantic_operator(op,future)
    observed=fresh.predict_from_semantic_knowledge(source_digest=op['digest'],
         future_X=future[:,::-1],future_axis_ids=['delta','gamma','beta','alpha'])
    np.testing.assert_array_equal(observed,expected)
    frozen=fresh.freeze_semantic_transfer(source_digest=op['digest'],episode_id='future-A',future_X=future)
    truth=.25+.45*future[:,0]-.15*future[:,1]+1.8*np.where(future[:,2]-future[:,0]>.09,1.,-1.)
    outcome=fresh.receive_semantic_transfer_targets(freeze_digest=frozen['digest'],target_y=truth)
    assert outcome['outcome']=='POSITIVE' and outcome['relative_gain']>.3
    neg=fresh.freeze_semantic_transfer(source_digest=op['digest'],episode_id='future-B',future_X=future)
    badtruth=.25+.45*future[:,0]-.15*future[:,1]-1.8*np.where(future[:,2]-future[:,0]>.09,1.,-1.)
    assert fresh.receive_semantic_transfer_targets(freeze_digest=neg['digest'],target_y=badtruth)['outcome']=='NEGATIVE'
    with pytest.raises(ValueError, match='absent'):
        AtlasGenesisBrain(tmp_path/'without-knowledge.json').predict_from_semantic_knowledge(
            source_digest=op['digest'],future_X=future)
    bad=dict(op);bad['program']={**op['program'],'threshold':123.0}
    with pytest.raises(ValueError,match='tampered'):
        source.predict_semantic_operator(bad,future)
    # A forged self-consistent receipt must still be rejected by formal meaning.
    forged=dict(op);forged['formal_semantic_receipt']={**op['formal_semantic_receipt'],'codomain':'COMPLEX'}
    forged['digest']=fingerprint({k:v for k,v in forged.items() if k!='digest'})
    forged_snapshot={**snapshot,'operators':[forged]}
    forged_snapshot['digest']=fingerprint({k:v for k,v in forged_snapshot.items() if k!='digest'})
    with pytest.raises(ValueError,match='inconsistent'):
        AtlasGenesisBrain(tmp_path/'tampered.json').restore_semantic_knowledge_snapshot(forged_snapshot)


def test_f11_affine_world_does_not_force_birth_and_legacy_composition_still_exists(tmp_path):
    from source.lawspace.cognitive_genesis import AtlasGenesisBrain
    rng=np.random.default_rng(72)
    X=rng.uniform(-.9,.9,(300,3))
    y=.4+1.3*X[:,0]-.9*X[:,2]
    brain=AtlasGenesisBrain(tmp_path/'source.json')
    op=brain.invent_observational_computation_rule(X,y,episode_id='affine-control')
    assert op['status']=='REJECTED_NO_INCREMENTAL_SUPPORT'
    # Rejecting the new route does not disable the F10 tensor interpreter.
    assert callable(brain.invent_neural_semantic_operator)


def test_f11_born_program_is_reachable_through_existing_atlas_api(tmp_path,monkeypatch):
    from pathlib import Path
    from source.lawspace.api import LawSpaceAPI
    monkeypatch.setenv('PHI_STATE_DIR',str(tmp_path/'science-state'))
    api=LawSpaceAPI(Path(__file__).resolve().parents[1])
    rng=np.random.default_rng(651)
    X=rng.uniform(-.9,.9,(320,3));F=rng.uniform(-.55,.55,(24,3))
    y=.35*X[:,0]+1.9*np.where(X[:,2]>X[:,0],1.,-1.)
    receipt=api.run_phi_neural_genesis_neurostructural_birth({
        'observed_X':X.tolist(),'observed_y':y.tolist(),'future_X':F.tolist(),
        'episode_id':'api-birth','axis_ids':['u','v','w'],
        'birth_mode':'OBSERVATIONAL_PROGRAM','structure_budget':24})
    op=receipt['program_freeze'];assert op['status']=='FROZEN_EMPIRICAL_SEMANTICS'
    assert receipt['program_executes_outside_neural_weights']
    exported=api.export_phi_neural_genesis_semantic_knowledge()['snapshot']
    assert any(r['digest']==op['digest'] for r in exported['operators'])
    assert exported['neural_graph'] is None
    monkeypatch.setenv('PHI_STATE_DIR',str(tmp_path/'new-state'))
    fresh=LawSpaceAPI(Path(__file__).resolve().parents[1])
    assert fresh.restore_phi_neural_genesis_semantic_knowledge({'snapshot':exported})['restoration']['neural_junctions']==0
    recalled=fresh.recall_phi_neural_genesis_semantic_knowledge({'source_digest':op['digest'],
        'future_X':F.tolist()})
    np.testing.assert_allclose(recalled['predictions'],receipt['new_predictions'],rtol=0,atol=1e-12)


def test_f12_observed_dynamic_law_cold_semantic_transfer_and_counterexample(tmp_path):
    """Chronological birth, reset, positive/negative worlds, original F10 memory."""
    import numpy as np
    import pytest
    from source.lawspace.cognitive_genesis import AtlasGenesisBrain
    from source.lawspace.mathematical_invention import OperatorLanguageBirthEngine as Math
    rng=np.random.default_rng(1206)
    def world(seed, *, sign=1., n=360):
        rand=np.random.default_rng(seed)
        X=rand.uniform(-.9,.9,(n,3));y=np.zeros(n)
        for t in range(1,n):
            y[t]=sign*(.73*y[t-1]+.39*X[t,0]-.21*X[t-1,1]+.16*X[t,2])
        return X,y
    X,y=world(21)
    original=AtlasGenesisBrain(tmp_path/'src.json')
    born=original.invent_observed_dynamic_law(X,y,episode_id='source-physical-history',
        axis_ids=['illumination','temperature','potential'],
        axis_units=['W','K','V'],output_unit='conductance',max_order=5)
    assert born['status']=='FROZEN_EMPIRICAL_SEMANTICS'
    assert born['selected_state_order']==1
    assert len(born['forward_validation'])==15
    assert all(r['gain']>0 for r in born['forward_validation'][0]['folds'])
    assert born['formal_semantic_receipt']['state_dimension']==4
    assert original.remember_semantic_operator(born)['status']=='SEMANTICS_RECORDED'
    snapshot=original.export_semantic_knowledge_snapshot()
    assert snapshot['neural_parameters'] is None
    assert snapshot['raw_observations'] is None
    fresh=AtlasGenesisBrain(tmp_path/'cold.json')
    recovery=fresh.restore_semantic_knowledge_snapshot(snapshot)
    assert recovery['neural_nodes']==recovery['neural_junctions']==0
    # Original source and independent cold compute exactly the same model.
    for seed,sign,expected in [(31,1.,'POSITIVE'),(32,1.,'POSITIVE'),(33,-1.,'NEGATIVE')]:
        xf,yf=world(seed,sign=sign)
        k=born['selected_state_order'];cut=80
        forward=xf[cut:]; hx=xf[cut-k:cut]; hy=yf[cut-k:cut]
        future_axis_ids=['potential','temperature','illumination']
        unit_ids=['V','K','W']
        freeze=fresh.freeze_dynamic_transfer(source_digest=born['digest'],episode_id=f'domain-{seed}',
            future_X=forward[:,::-1],history_X=hx[:,::-1],history_y=hy,
            future_axis_ids=future_axis_ids,future_axis_units=unit_ids,
            future_output_unit='conductance',time_step=1.)
        warm=original.predict_dynamic_semantic_operator(born,forward,history_X=hx,history_y=hy)
        assert np.allclose(freeze['predictions'],warm,atol=1e-12)
        assert freeze['future_responses_seen'] is False
        reveal=fresh.receive_semantic_transfer_targets(freeze_digest=freeze['digest'],target_y=yf[cut:])
        assert reveal['outcome']==expected, (expected,reveal)
    assert fresh.semantic_knowledge_landscape()['operators'][0]['positive_transfers']==2
    assert fresh.semantic_knowledge_landscape()['operators'][0]['negative_transfers']==1
    with pytest.raises(ValueError,match='units mismatch'):
        fresh.freeze_dynamic_transfer(source_digest=born['digest'],episode_id='wrong-units',
            future_X=xf[80:],history_X=xf[79:80],history_y=yf[79:80],
            future_axis_ids=['illumination','temperature','potential'],
            future_axis_units=['J','K','V'],future_output_unit='conductance',time_step=1.)
    with pytest.raises(ValueError,match='time-step mismatch'):
        fresh.freeze_dynamic_transfer(source_digest=born['digest'],episode_id='wrong-time',
            future_X=xf[80:],history_X=xf[79:80],history_y=yf[79:80],
            future_axis_ids=['illumination','temperature','potential'],
            future_axis_units=['W','K','V'],future_output_unit='conductance',time_step=2.)
    altered=dict(snapshot); altered['operators']=[dict(snapshot['operators'][0])]
    altered['operators'][0]['transition']=dict(altered['operators'][0]['transition'])
    altered['operators'][0]['transition']['coefficients']=[0.]*len(born['transition']['coefficients'])
    with pytest.raises(ValueError):AtlasGenesisBrain(tmp_path/'other.json').restore_semantic_knowledge_snapshot(altered)
    with pytest.raises(ValueError): AtlasGenesisBrain(tmp_path/'empty.json').freeze_dynamic_transfer(
        source_digest=born['digest'],episode_id='absent',future_X=xf[80:],
        history_X=xf[79:80],history_y=yf[79:80])


def test_f12_memoryless_and_noncausal_control_do_not_birth_dynamic_law(tmp_path):
    import numpy as np
    from source.lawspace.cognitive_genesis import AtlasGenesisBrain
    rng=np.random.default_rng(1248)
    X=rng.uniform(-1,1,(360,2))
    y=.25+1.2*X[:,0]-.35*X[:,1]
    brain=AtlasGenesisBrain(tmp_path/'control.json')
    born=brain.invent_observed_dynamic_law(X,y,episode_id='memoryless',max_order=4)
    assert born['status']=='REJECTED_NO_INCREMENTAL_SUPPORT'
    assert born['transition'] is None
    assert brain.remember_semantic_operator(born)['status']=='SEMANTICS_RECORDED'
    # Even rejected empirical hypotheses retain provenance but are not exported
    # as scientific mathematical capabilities.
    assert brain.export_semantic_knowledge_snapshot()['operators']==[]


def test_f12_nonlinear_state_coupling_born_from_residuals(tmp_path):
    import numpy as np
    from source.lawspace.cognitive_genesis import AtlasGenesisBrain
    rng=np.random.default_rng(55)
    X=rng.uniform(-.9,.9,(420,2));y=np.zeros(len(X))
    for t in range(1,len(X)):
        y[t]=.67*y[t-1]+.4*X[t,0]-.28*y[t-1]*X[t,0]+.16*X[t-1,1]
    born=AtlasGenesisBrain(tmp_path/'nl.json').invent_observed_dynamic_law(
        X,y,episode_id='coupling-source',max_order=4)
    assert born['status']=='FROZEN_EMPIRICAL_SEMANTICS'
    assert born['selected_state_order']==1
    assert born['transition']['couplings']==[[1,0]]
    assert born['formal_semantic_receipt']['coupling_edges']==[[1,0]]
    plain=min(r for r in born['forward_validation'] if r['order']==1 and r['coupling_budget']==0)
    coupled=min(r for r in born['forward_validation'] if r['order']==1 and r['coupling_budget']==1)
    assert coupled['score']>plain['score']+.03


def test_f12_legacy_public_api_dynamic_birth_restore_freeze_and_feedback(tmp_path,monkeypatch):
    import numpy as np
    from pathlib import Path
    from source.lawspace.api import LawSpaceAPI
    rng=np.random.default_rng(210)
    X=rng.uniform(-.9,.9,(320,2)); y=np.zeros(len(X))
    for t in range(1,len(X)): y[t]=.74*y[t-1]+.3*X[t,0]-.12*X[t-1,1]
    root=Path(__file__).resolve().parents[1]
    monkeypatch.setenv('PHI_STATE_DIR',str(tmp_path/'trained'))
    api=LawSpaceAPI(root)
    result=api.run_phi_neural_genesis_neurostructural_birth({'birth_mode':'DYNAMIC_LAW',
        'observed_X':X.tolist(),'observed_y':y.tolist(),
        'future_X':X[-16:].tolist(),'episode_id':'dynamic-api-source',
        'axis_ids':['optical_drive','conductivity'],
        'axis_units':['1','1'],'output_unit':'1','max_order':3})
    freeze=result['dynamic_law_freeze']
    assert freeze['status']=='FROZEN_EMPIRICAL_SEMANTICS'
    snapshot=api.export_phi_neural_genesis_semantic_knowledge()['snapshot']
    monkeypatch.setenv('PHI_STATE_DIR',str(tmp_path/'cold'))
    cold=LawSpaceAPI(root)
    restored=cold.restore_phi_neural_genesis_semantic_knowledge({'snapshot':snapshot})
    assert restored['restoration']['neural_junctions']==0
    k=freeze['selected_state_order'];cut=200
    recall=cold.recall_phi_neural_genesis_semantic_knowledge({'birth_mode':'DYNAMIC_LAW',
        'source_digest':freeze['digest'],'future_X':X[cut:].tolist(),
        'future_history_X':X[cut-k:cut].tolist(),
        'future_history_y':y[cut-k:cut].tolist(),
        'future_axis_ids':['optical_drive','conductivity'],
        'future_axis_units':['1','1'],'future_output_unit':'1','time_step':1.})
    assert recall['neural_graph_junctions']==0
    transfer=cold.run_phi_neural_genesis_semantic_transfer({'birth_mode':'DYNAMIC_LAW',
        'source_digest':freeze['digest'],'episode_id':'different-temporal-segment',
        'future_X':X[cut:].tolist(),
        'future_history_X':X[cut-k:cut].tolist(),'future_history_y':y[cut-k:cut].tolist(),
        'future_axis_ids':['optical_drive','conductivity'],
        'future_axis_units':['1','1'],'future_output_unit':'1','time_step':1.})
    assert np.allclose(recall['predictions'],transfer['frozen_transfer']['predictions'])
    feedback=cold.record_phi_neural_genesis_semantic_transfer_outcome({
        'freeze_digest':transfer['frozen_transfer']['digest'],
        'observed_future_y':y[cut:].tolist()})
    assert feedback['outcome']['outcome']=='POSITIVE'


def test_f12_optional_photonic_trace_reader_is_explicitly_not_causal(tmp_path,monkeypatch):
    import numpy as np
    from evaluation.genesis_neurostructural_birth_experiment import run_observed_photonic_trace
    rng=np.random.default_rng(174)
    times=np.cumsum(.08+.002*rng.uniform(-1,1,520))
    response=np.zeros(len(times))
    for t in range(1,len(times)): response[t]=.92*response[t-1]+.06*rng.normal()
    path=tmp_path/'synthetic_two_column_format.txt'
    np.savetxt(path,np.column_stack((response,times)))
    monkeypatch.setenv('ATLAS_F12_PHOTONIC_OUT',str(tmp_path/'result.json'))
    result=run_observed_photonic_trace(str(path))
    assert result['uniform_resampling_used'] is True
    assert result['raw_rows']==520
    assert result['true_illumination_history_present'] is False
    assert result['causal_photonic_law_verified'] is False
    assert result['independent_WORLD_attestation'] is False


def test_real_observational_dynamic_theory_executable_after_cold_reset(tmp_path, monkeypatch):
    """One real *archived figure* cycle, not an independently attested discovery."""
    from evaluation.genesis_neurostructural_birth_experiment import run_real_dynamic_theory
    from source.lawspace.scientific_data_ingestion import ScientificDataIngestionOwner
    monkeypatch.setenv('ATLAS_REAL_THEORY_OUT', str(tmp_path/'real_observation.json'))
    result = run_real_dynamic_theory()
    assert result['chronological_holdout_rows'] == 300
    assert result['candidate_theory']['selected_state_order'] > 0
    assert result['cold_restore']['neural_nodes'] == 0
    assert result['cold_restore']['neural_junctions'] == 0
    assert result['pre_reveal']['measurement_targets_accessed_before_freeze'] is False
    assert result['frozen_transfer_outcome']['outcome'] == 'POSITIVE'
    assert result['heldout_mse']['atlas_state_rule'] < result['heldout_mse']['memoryless_affine']
    assert result['world_attested'] is False
    ingestion = ScientificDataIngestionOwner(tmp_path)
    row = ingestion._artifacts['FERROELECTRIC-PHOTOCURRENT-400-PULSES-2026'].inspect(ingestion)
    assert row['status']=='BLOCKED_EXTERNAL_ARTIFACT_NOT_MATERIALIZED'


def test_f14_authentic_ferroelectric_artifact_missing_fails_closed(tmp_path):
    from evaluation.genesis_neurostructural_birth_experiment import run_real_ferroelectric_photocurrent
    result = run_real_ferroelectric_photocurrent(root=tmp_path)
    assert result['status'] == 'DATA_PENDING_AUTHENTIC_EXPERIMENT_BYTES'
    assert result['measured_photocurrent_analyzed'] is False
    assert result['synthetic_substitution'] is False
    assert result['world_attested'] is False


def test_f14_scientific_zip_input_and_measurement_schema_required(tmp_path):
    import zipfile
    from dataclasses import replace
    from source.lawspace.scientific_data_ingestion import (ScientificDataIngestionOwner,
        FERROELECTRIC_PHOTOCURRENT_FIG4_2026)
    p=tmp_path/'data/external/photonic/ferroelectric_photocurrent_fig4_2026.zip'
    p.parent.mkdir(parents=True)
    with zipfile.ZipFile(p,'w') as archive:
        archive.writestr('fig4/simulated_photocurrent_400pulses.csv','time_s,current\n0,0\n')
    import hashlib
    modified=replace(FERROELECTRIC_PHOTOCURRENT_FIG4_2026,
                     expected_md5=hashlib.md5(p.read_bytes()).hexdigest())
    owner=ScientificDataIngestionOwner(tmp_path)
    owner._artifacts[modified.artifact_id]=modified
    receipt=modified.inspect(owner)
    assert receipt['status']=='BLOCKED_SCHEMA_PROFILE_MISMATCH'
    assert receipt['checks']['published_md5'] is True


def test_f14_measured_light_memory_end_to_end_fixture_not_world_evidence(tmp_path,monkeypatch):
    """Synthetic fixture tests correct orchestration, not photonic measurements."""
    import io,zipfile,hashlib
    from dataclasses import replace
    from source.lawspace import scientific_data_ingestion as sdi
    from evaluation import genesis_neurostructural_birth_experiment as study
    rng=np.random.default_rng(12)
    pulses=rng.choice([.1,.5,1.],size=400)
    times=np.arange(8001)*.25
    latent=0.
    response=[]
    for t in times:
        latent=.965*latent+.035*pulses[min(int(t//5.),399)]
        response.append(2.+latent+.00002*t)
    pulse_csv='index,light_fraction\n'+''.join(f'{k},{v:.8f}\n' for k,v in enumerate(pulses))
    measured_csv='time_s,photocurrent_native\n'+''.join(
        f'{t:.8f},{r:.11f}\n' for t,r in zip(times,response))
    dest=tmp_path/'data/external/photonic/ferroelectric_photocurrent_fig4_2026.zip'
    dest.parent.mkdir(parents=True)
    with zipfile.ZipFile(dest,'w',compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr('fig4/pulse_sequence_input.csv',pulse_csv)
        archive.writestr('fig4/measured_photocurrent_400pulses.csv',measured_csv)
        archive.writestr('fig4/simulated_photocurrent_400pulses.csv','time_s,current\n0,99999\n')
    fixture_art=replace(sdi.FERROELECTRIC_PHOTOCURRENT_FIG4_2026,
        expected_md5=hashlib.md5(dest.read_bytes()).hexdigest())
    monkeypatch.setattr(sdi,'FERROELECTRIC_PHOTOCURRENT_FIG4_2026',fixture_art)
    monkeypatch.setattr(sdi.ScientificDataIngestionOwner,'ARTIFACTS',tuple(
        fixture_art if x.artifact_id==fixture_art.artifact_id else x
        for x in sdi.ScientificDataIngestionOwner.ARTIFACTS))
    obs=study.prepare_ferroelectric_pulse_observations(sdi.ScientificDataIngestionOwner(tmp_path))
    assert obs['response'].shape==(400,)
    assert obs['virtual_nodes'].shape==(400,10)
    assert len(obs['sample_counts'])==400
    assert np.max(obs['response'])<5.  # simulated node=99999 must never contaminate
    result=study.run_real_ferroelectric_photocurrent(root=tmp_path)
    assert result['status']=='OBSERVATIONAL_EVALUATION_COMPLETE'
    assert result['artifact_md5_verified'] is True
    assert result['pre_reveal']['cold_restore']['neural_nodes']==0
    assert result['pre_reveal']['cold_restore']['neural_junctions']==0
    assert result['train_pulses']==280 and result['heldout_pulses']==120
    assert result['computing_application']['heldout_classifications']==120
    assert result['world_attested'] is False
    assert result['new_fundamental_law'] is False
    # SC9: audit is computed only AFTER the unchanged training freeze; the
    # simulated fixture must never be mislabeled an independent WORLD experiment.
    audit=result['retrospective_physical_intervention_audit']
    assert audit['heldout_samples']==120
    assert audit['frozen_operator_digest']==result['frozen_transfer_receipt']['digest']
    assert audit['new_independent_interventional_claim'] is False
    assert audit['qualification'].endswith('CAUSAL_IDENTITY_OPEN')
    assert sum(x['n_pulses'] for x in audit['rmse_by_manipulated_light_level'])==120
    assert len(audit['previous_pulse_conditioned_means'])==9
    assert len(audit['ten_pulse_block_bootstrap_gain_interval_95pct_diagnostic'])==2


def test_f16_input_history_coordinates_never_use_future_observations():
    from evaluation.genesis_neurostructural_birth_experiment import _causal_illumination_coordinates
    rng=np.random.default_rng(23)
    u=rng.choice([.1,.5,1.],size=400)
    first=_causal_illumination_coordinates(u)
    updated=u.copy();updated[220:]=1.-.5*updated[220:]
    second=_causal_illumination_coordinates(updated)
    assert set(first)==set(second) and len(first)>=4
    for axis in first:
        assert np.array_equal(first[axis][:220],second[axis][:220])
        assert np.isfinite(first[axis]).all()
    # Current pulse never enters a delayed coordinate, but may enter the
    # explicitly contemporaneous difference when that intervention is known.
    for axis in first:
        if axis.startswith('exposure_history_'):
            assert first[axis][0]==0.




def test_f16_public_api_authenticated_multiorgan_research_and_replay(tmp_path,monkeypatch):
    import pathlib
    from source.lawspace.api import LawSpaceAPI
    root=pathlib.Path(__file__).resolve().parents[1]
    original=root/'data/external/photonic/ferroelectric_photocurrent_fig4_2026.zip'
    if not original.is_file():
        import pytest
        pytest.skip('authentic published input not materialized in this distribution')
    monkeypatch.setenv('PHI_STATE_DIR',str(tmp_path/'mutable'))
    api=LawSpaceAPI(root)
    outcome=api.run_integrated_ferroelectric_research()
    assert outcome['status']=='RESEARCH_REINTEGRATION_EXECUTED'
    assert outcome['axis_birth']['best_axis_birth']
    if not outcome['axis_birth']['provisional_axis_accepted']:
        assert outcome['axis_birth']['rejected_generated_axis_not_executed']
    assert outcome['cold_restoration']['neural_junctions']==0
    assert outcome['cold_restoration']['operator_count']>=1
    assert outcome['neural_axis_priority']['search_budget']==outcome['no_pulse_axis_priority']['search_budget']==1
    assert outcome['full_waveform_evidence']['time_resolved_model']['born_dynamic_channels']>0
    assert len(outcome['full_waveform_evidence']['time_resolved_model']['frozen_reconstructed_pulse_integral_predictions'])==80
    assert outcome['memory_is_external_to_sealed_release']
    assert outcome['portable_semantic_knowledge_snapshot']['digest']
    assert outcome['independent_world_attestation'] is False
    assert outcome['historically_revealed_holdout_pulses']==120
    replay=api.run_integrated_ferroelectric_research()
    # The provisional junction can alter the NEXT neural search.  A rejected
    # candidate must neither erase previously learned executable operators nor
    # be misrepresented as independent improvement.
    assert replay['previously_acquired_semantics_retained']['operator_count']>=1
    assert outcome['dynamic_candidate']['digest'] in replay['previously_acquired_semantics_retained']['source_digests']
    assert replay['independent_world_attestation'] is False
    # The four F16 photonic organ states are still present. The native F22
    # organism also persists their signed result in ONE shared knowledge state;
    # an exact four-file count was an obsolete pre-integration assumption.
    state_files={p.name for p in (tmp_path/'mutable').rglob('*.json')}
    assert state_files=={
        'photonic_cognitive_state.json', 'photonic_genesis_state.json',
        'photonic_neural_state.json', 'photonic_research_receipt.json',
        'universal_knowledge_state.json',
    }
    shared=api.get_shared_research_organ_experiences()
    assert shared['count']>=1
    assert any(row['organ_scope']=='PHOTONIC_EXPERIMENT' and
               row['source_method']=='run_integrated_ferroelectric_research'
               for row in shared['experiences'])


def test_universal_observation_cycle_is_typed_frozen_and_revisable_without_future_target(tmp_path, monkeypatch):
    """Existing organism owners, two-phase numeric freeze, cold semantic execution."""
    from source.lawspace.api import LawSpaceAPI
    monkeypatch.setenv("PHI_STATE_DIR", str(tmp_path / "mutable"))
    from pathlib import Path
    n, h = 180, 28
    rng = np.random.default_rng(618)
    u = rng.uniform(.2, .8, n+h)
    y = np.zeros(n+h)
    for i in range(1, n+h):
        y[i] = .72*y[i-1]+.41*u[i]+.1*u[i-1]
    api = LawSpaceAPI(Path(__file__).resolve().parents[1])
    def diagnostic(request):
        return api.run_universal_observational_cycle({**request,"empirical_diagnostic_mode":True})
    freeze = {"episode_id": "UNIVERSAL-ORGANISM-SYNTHETIC-618", "phase": "FROZEN",
              "world_id": "UNKNOWN_SYNTHETIC_DYNAMIC_WORLD",
              "observations": {"time": list(map(float, range(n))),
                  "inputs": {"stimulus": {"unit": "1", "values": u[:n].tolist()}},
                  "responses": {"signal": {"unit": "volt", "values": y[:n].tolist()}},
                  "provenance": {"measurement_kind": "SYNTHETIC_QUALIFICATION"}},
              "future": {"time": list(map(float, range(n, n+h))),
                         "inputs": {"stimulus": {"unit": "1", "values": u[n:].tolist()}}}}
    with __import__('pytest').raises(ValueError):
        diagnostic({**freeze, "future_responses": {"signal": y[n:].tolist()}})
    frozen = diagnostic(freeze)
    assert frozen["phase"] == "FROZEN"
    assert frozen["cold_restore"]["neural_junctions"] == 0
    assert frozen["cold_restore"]["neural_nodes"] == 0
    assert frozen["numeric_predictions"]["signal"]["affine"]
    assert frozen["causal_representation"]["axis_modeling_digest"]
    with __import__('pytest').raises(ValueError):
        diagnostic(freeze)
    with __import__('pytest').raises(ValueError):
        diagnostic({"phase":"REVISED", "episode_id":freeze["episode_id"],
             "frozen_digest":"invalid", "measured_responses":{"signal":y[n:].tolist()}})
    revised = diagnostic({"phase":"REVISED", "episode_id":freeze["episode_id"],
             "frozen_digest":frozen["digest"], "measured_responses":{"signal":y[n:].tolist()}})
    assert revised["scores"]["signal"]["dynamic_beats_control"] is True
    assert revised["scientific_promotion"] is False
    assert diagnostic({"phase":"REVISED", "episode_id":freeze["episode_id"],
             "frozen_digest":frozen["digest"], "measured_responses":{"signal":y[n:].tolist()}})["memory_commit"]["status"] == "RESEARCH_EPISODE_ALREADY_RECORDED"


def test_universal_observation_cycle_blocks_multirate_implicit_projection_and_future_units(tmp_path, monkeypatch):
    from source.lawspace.api import LawSpaceAPI
    from pathlib import Path
    import pytest
    monkeypatch.setenv("PHI_STATE_DIR", str(tmp_path / "mutable"))
    api = LawSpaceAPI(Path(__file__).resolve().parents[1])
    n = 165
    base = {"episode_id":"MALFORMED-UNIVERSAL", "phase":"FROZEN",
            "observations": {"time":list(map(float, range(n))),
                "inputs":{"x":{"unit":"m", "values":[1.]*n}},
                "responses":{"y":{"unit":"s", "values":[1.]*n}}},
            "future":{"time":[n+.25, n+1.25],
                      "inputs":{"x":{"unit":"m", "values":[1.,1.]}}}}
    with pytest.raises(ValueError, match="irregular/multirate"):
        api.run_universal_observational_cycle(base)
    base["future"]["time"] = [float(n), float(n+1)]
    base["future"]["inputs"]["x"]["unit"] = "cm"
    with pytest.raises(ValueError, match="units changed"):
        api.run_universal_observational_cycle(base)


def test_universal_event_relations_compute_outside_neural_weights_and_transfer(tmp_path, monkeypatch):
    """Two unnamed event worlds, same typed algebra, old operator never refitted."""
    from source.lawspace.api import LawSpaceAPI
    from source.lawspace.mathematical_invention import OperatorLanguageBirthEngine as Math
    from pathlib import Path
    import pytest
    monkeypatch.setenv("PHI_STATE_DIR", str(tmp_path / "persistent"))
    api = LawSpaceAPI(Path(__file__).resolve().parents[1])
    def diagnostic(request):
        return api.run_universal_observational_cycle({**request,"empirical_diagnostic_mode":True})
    rng = np.random.default_rng(1978)

    def scenario(episode, width, n=180, horizon=20):
        a = rng.uniform(-width, width, n+horizon)
        b = rng.uniform(-width, width, n+horizon)
        steps = rng.uniform(.8, 1.2, n+horizon)
        moments = np.cumsum(steps)
        # The initial interval is unknown: explicitly use the same causal
        # initial condition as the Atlas event-indexed interpreter.
        steps[0] = steps[1]
        y = 1.8*a*b + .13*steps
        freeze = {"phase": "FROZEN", "episode_id": episode,
            "world_id": "SYNTHETIC_INDEPENDENT_EVENT_STREAM",
            "time_semantics": "EVENT_INDEXED", "axis_search_budget": 1,
            "observations": {"time": moments[:n].tolist(), "time_unit": "s",
                "inputs": {"alpha": {"unit": "V", "values": a[:n].tolist()},
                           "beta": {"unit": "A", "values": b[:n].tolist()}},
                "responses": {"z": {"unit": "V*A", "values": y[:n].tolist()}},
                "provenance": {"source": "CONTROLLED_SYNTHETIC_EVENT_WORLD"}},
            "future": {"time": moments[n:].tolist(), "time_unit": "s",
                "inputs": {"alpha": {"unit": "V", "values": a[n:].tolist()},
                           "beta": {"unit": "A", "values": b[n:].tolist()}}}}
        return freeze, y[n:]

    first, truth1 = scenario("F18_EVENT_WORLD_A", 1.0)
    with pytest.raises(ValueError, match="target outcomes"):
        diagnostic({**first, "future_responses": {"z": truth1.tolist()}})
    source = diagnostic(first)
    assert source["time_semantics"] == "EVENT_INDEXED"
    assert source["cross_world_semantic_transfer"]["eligible_prior_candidates"] == 0
    assert "atlas:product:alpha|beta" in source["causal_representation"]["selected"]
    frozen_model = source["portable_coordinate_models"]["z"]
    assert any(e["operation"] == "POINTWISE_PRODUCT" for e in frozen_model["expressions"])
    assert any(e["unit"] == "(V)*(A)" for e in frozen_model["expressions"])
    if source["cold_restore"] is not None:
        assert source["cold_restore"]["neural_junctions"] == 0
    in_history = {"alpha": first["observations"]["inputs"]["alpha"]["values"],
                  "beta": first["observations"]["inputs"]["beta"]["values"]}
    in_future = {"alpha": first["future"]["inputs"]["alpha"]["values"],
                 "beta": first["future"]["inputs"]["beta"]["values"]}
    times = np.asarray(first["observations"]["time"])
    future_times = np.asarray(first["future"]["time"])
    in_history["atlas:event_elapsed"] = np.r_[times[1]-times[0], np.diff(times)].tolist()
    in_future["atlas:event_elapsed"] = np.diff(np.r_[times[-1], future_times]).tolist()
    units = {"alpha": "V", "beta": "A", "atlas:event_elapsed": "s"}
    expected = Math.execute_frozen_coordinate_model(frozen_model, in_history, in_future, units)
    assert np.allclose(expected, source["numeric_predictions"]["z"]["affine"], atol=1e-12, rtol=0)
    with pytest.raises(ValueError, match="tampered"):
        Math.execute_frozen_coordinate_model({**frozen_model, "coefficients": [0.]},
                                              in_history, in_future, units)
    with pytest.raises(ValueError, match="types mismatch"):
        Math.execute_frozen_coordinate_model(frozen_model, in_history, in_future,
                                             {**units, "alpha": "mV"})
    revised = diagnostic({"phase": "REVISED", "episode_id": first["episode_id"],
        "frozen_digest": source["digest"], "measured_responses": {"z": truth1.tolist()}})
    assert revised["scientific_promotion"] is False
    second, truth2 = scenario("F18_EVENT_WORLD_B", .85)
    freeze_b = diagnostic(second)
    attempts = freeze_b["cross_world_semantic_transfer"]["attempts"]
    assert any(a["status"] == "PRE_REVEAL_EXECUTED" and a["source_episode"] == first["episode_id"]
               for a in attempts)
    label = next(a["prediction_label"] for a in attempts if a["status"] == "PRE_REVEAL_EXECUTED")
    assert float(np.mean((np.asarray(freeze_b["numeric_predictions"]["z"][label])-truth2)**2)) < 0.005
    assert freeze_b["world_attested"] is False
    # A changed causal law must NOT be silently promoted by earlier success.
    third, _ = scenario("F18_EVENT_WORLD_C_CHANGED_LAW", .85)
    times3 = np.r_[third["observations"]["time"], third["future"]["time"]]
    u3 = np.r_[third["observations"]["inputs"]["alpha"]["values"],
               third["future"]["inputs"]["alpha"]["values"]]
    v3 = np.r_[third["observations"]["inputs"]["beta"]["values"],
               third["future"]["inputs"]["beta"]["values"]]
    elapsed3 = np.r_[times3[1]-times3[0], np.diff(times3)]
    altered = -1.8*u3*v3 + .13*elapsed3
    third["observations"]["responses"]["z"]["values"] = altered[:180].tolist()
    frozen_c = diagnostic(third)
    attempts_c = frozen_c["cross_world_semantic_transfer"]["attempts"]
    transferred = next(a["prediction_label"] for a in attempts_c
                       if a["status"] == "PRE_REVEAL_EXECUTED" and a["source_episode"] == first["episode_id"])
    revised_c = diagnostic({"phase": "REVISED",
        "episode_id": third["episode_id"], "frozen_digest": frozen_c["digest"],
        "measured_responses": {"z": altered[180:].tolist()}})
    assert revised_c["scores"]["z"]["mse"][transferred] > revised_c["scores"]["z"]["mse"]["affine"]
    assert revised_c["scientific_promotion"] is False


def test_universal_event_time_does_not_fake_continuous_or_implicit_resampling(tmp_path, monkeypatch):
    from source.lawspace.api import LawSpaceAPI
    from pathlib import Path
    import pytest
    monkeypatch.setenv("PHI_STATE_DIR", str(tmp_path / "persistent"))
    api = LawSpaceAPI(Path(__file__).resolve().parents[1])
    t = np.cumsum(np.tile([.8, 1.2], 82)).tolist()
    base = {"phase": "FROZEN", "episode_id": "F18-STRICT-TIME",
        "observations": {"time": t, "inputs": {"x": {"unit": "m", "values": [.2]*len(t)}},
             "responses": {"y": {"unit": "N", "values": [1.]*len(t)}}},
        "future": {"time": [t[-1]+.9, t[-1]+2.2],
            "inputs": {"x": {"unit": "m", "values": [.2,.2]}}}}
    with pytest.raises(ValueError, match="irregular/multirate"):
        api.run_universal_observational_cycle(base)
    with pytest.raises(ValueError, match="matching explicit time units"):
        api.run_universal_observational_cycle({**base, "time_semantics": "EVENT_INDEXED"})


def test_f18_relation_birth_can_compose_three_typed_domains_without_domain_solver(tmp_path, monkeypatch):
    from source.lawspace.api import LawSpaceAPI
    from pathlib import Path
    import pytest
    monkeypatch.setenv("PHI_STATE_DIR", str(tmp_path / "persistent"))
    rng = np.random.default_rng(2421)
    n, horizon = 180, 18
    u = rng.uniform(-1.,1.,size=(n+horizon,3))
    y = 2.4 * u[:,0]*u[:,1]*u[:,2]
    ids = ["voltage", "pressure", "concentration"]
    units = ["V", "Pa", "mol/L"]
    request = {"phase":"FROZEN", "episode_id":"F18_THREE_TYPED_RELATIONS",
        "coordinate_interaction_arity":3, "axis_search_budget":1,
        "observations":{"time":list(map(float,range(n))),
            "inputs":{name:{"unit":unit,"values":u[:n,j].tolist()}
                      for j,(name,unit) in enumerate(zip(ids,units))},
            "responses":{"response":{"unit":"A","values":y[:n].tolist()}},
            "provenance":{"kind":"SYNTHETIC_THREE_DOMAIN_CONTROL"}},
        "future":{"time":list(map(float,range(n,n+horizon))),
            "inputs":{name:{"unit":unit,"values":u[n:,j].tolist()}
                      for j,(name,unit) in enumerate(zip(ids,units))}}}
    frozen=LawSpaceAPI(Path(__file__).resolve().parents[1]).run_universal_observational_cycle(request)
    expression="atlas:product:concentration|pressure|voltage"
    assert expression in frozen["causal_representation"]["selected"]
    selected = frozen["portable_coordinate_models"]["response"]["expressions"]
    assert len(next(e for e in selected if e["axis_id"] == expression)["source_axes"]) == 3
    prediction = frozen["numeric_predictions"]["response"]["affine"]
    assert np.mean((np.asarray(prediction)-y[n:])**2) < 0.02
    assert frozen["scientific_promotion"] is False
    # Candidate enumeration is a resource budget, never a hidden universal order ceiling.
    with pytest.raises(ValueError, match="computation budget"):
        LawSpaceAPI(Path(__file__).resolve().parents[1]).run_universal_observational_cycle(
            {**request,"episode_id":"F18_SMALL_RESOURCE_BUDGET", "coordinate_shell_resource_limit":2})


def test_f19_graph_quantity_binding_contradiction_and_rule_birth(tmp_path, monkeypatch):
    """F18 is preserved; declarative ontology transport + contradiction-triggered Genesis reuse."""
    from source.lawspace.api import LawSpaceAPI
    from source.lawspace.schema import digest_payload
    from pathlib import Path
    import pytest
    monkeypatch.setenv("PHI_STATE_DIR", str(tmp_path / "atlas-memory"))
    api = LawSpaceAPI(Path(__file__).resolve().parents[1])
    rng = np.random.default_rng(20261013)
    n, h = 168, 16
    def world(episode, names, out, law, label=""):
        a = rng.uniform(-.7,.7,n+h)
        b = rng.uniform(-.7,.7,n+h)
        y = law(a,b)
        x = {names[0]: {"unit":"V", "values":a[:n].tolist()},
             names[1]: {"unit":"A", "values":b[:n].tolist()}}
        xf = {names[0]: {"unit":"V", "values":a[n:].tolist()},
              names[1]: {"unit":"A", "values":b[n:].tolist()}}
        return {"episode_id":episode, "phase":"FROZEN", "axis_search_budget":1,
            "rule_search_budget":4, "world_id":"SYNTHETIC_F19_"+label,
            "observations":{"time":list(map(float,range(n))), "inputs":x,
                "input_quantity_ids": {names[0]:"measurement:voltage",names[1]:"measurement:current"},
                "response_quantity_ids":{out:"measurement:result"},
                "responses":{out:{"unit":"N", "values":y[:n].tolist()}},
                "provenance":{"kind":"CONTROLLED_SYNTHETIC"}},
            "future":{"time":list(map(float,range(n,n+h))), "inputs":xf}}, y[n:]
    first, truth1 = world("F19-A",("voltage","current"),"result",lambda a,b:1.4*a*b)
    source=api.run_universal_observational_cycle(first)
    graph=source["typed_relation_graph"]
    assert graph["digest"]==digest_payload({k:v for k,v in graph.items() if k!="digest"})
    assert any(edge["role"]=="COMPUTATION_ARGUMENT" for edge in graph["edges"])
    second, truth2 = world("F19-B",("v","i"),"force",lambda a,b:1.4*a*b)
    frozen=api.run_universal_observational_cycle(second)
    attempts=frozen["cross_world_semantic_transfer"]["attempts"]
    good=[a for a in attempts if a["source_episode"]=="F19-A" and a["status"]=="PRE_REVEAL_EXECUTED"]
    assert good and good[0]["quantity_binding"]=={"voltage":"v", "current":"i"}
    pred=np.asarray(frozen["numeric_predictions"]["force"][good[0]["prediction_label"]])
    assert np.mean((pred-truth2)**2)<.002
    assert frozen["world_attested"] is False
    bad, truth3 = world("F19-C",("a","b"),"r",lambda a,b:-1.4*a*b)
    frozen_bad=api.run_universal_observational_cycle(bad)
    rev=api.run_universal_observational_cycle({"phase":"REVISED", "episode_id":"F19-C",
        "frozen_digest":frozen_bad["digest"], "measured_responses":{"r":truth3.tolist()}})
    assert rev["semantic_contradictions"]
    assert rev["independent_experiment_status"]=="NEW_PHYSICAL_WORLD_DATA_REQUIRED"
    assert not rev["scientific_promotion"]
    # Contradiction reuses the old F11 typed conditional rule machinery;
    # it must train on a new sequence, not refit to F19-C revealed targets.
    future, _=world("F19-D",("other_v","other_i"),"force",
                    lambda a,b:2.1*np.abs(a)+.15*b)
    frozen_next=api.run_universal_observational_cycle(future)
    assert "force" in frozen_next["observational_rule_birth"]
    assert frozen_next["observational_rule_birth"]["force"]["validation_design"]=="CHRONOLOGICAL"
    assert frozen_next["observational_rule_birth"]["force"]["status"]=="FROZEN_EMPIRICAL_SEMANTICS"
    assert "observational_program" in frozen_next["numeric_predictions"]["force"]
    assert frozen_next["cold_restore"]["neural_nodes"]==0
    assert frozen_next["cold_restore"]["neural_junctions"]==0
    assert frozen_next["scientific_promotion"] is False
    # An attestation/claim cannot be inferred from metadata aliases.
    wrong, _ = world("F19-E",("a2","b2"),"res",lambda a,b:a*b)
    wrong["observations"]["input_quantity_ids"]["a2"]="different_physical_quantity"
    other = api.run_universal_observational_cycle(wrong)
    assert other["observational_rule_birth"] == {}
    assert not any(a.get("source_episode")=="F19-A" and a["status"]=="PRE_REVEAL_EXECUTED"
                   for a in other["cross_world_semantic_transfer"]["attempts"])
    with pytest.raises(ValueError, match="nonunique"):
        dup, _=world("F19-DUP",("a","b"),"r",lambda a,b:a+b)
        dup["observations"]["input_quantity_ids"]["b"]="measurement:voltage"
        api.run_universal_observational_cycle(dup)


def test_f21_revised_failure_executes_train_only_representation_birth_and_cold_math(tmp_path, monkeypatch):
    """Failing hypothesis opens a *real* research action; the revealed holdout is not refit."""
    from pathlib import Path
    from source.lawspace.api import LawSpaceAPI
    from source.lawspace.research_cycle import ScientificResearchCycleOwner
    from source.lawspace.mathematical_invention import OperatorLanguageBirthEngine
    from source.lawspace.schema import digest_payload
    monkeypatch.setenv("PHI_STATE_DIR", str(tmp_path / "mutable"))
    api = LawSpaceAPI(Path(__file__).resolve().parents[1])
    owner = ScientificResearchCycleOwner(api.runtime)
    n = 180
    rng = np.random.default_rng(2104)
    u = rng.uniform(-1, 1, n)
    y = .1*u + .9*np.r_[np.repeat(u[0], 5), u[:-5]]
    freeze = {
        "episode_id": "F21-TRAIN-ONLY", "digest": "historical-frozen-token",
        "world_id": "HIDDEN-SYNTHETIC-MEMORY", "response_units": {"z": "V"},
        "typed_input_domains": {"u": "metrology"},
        "raw_training_channels": {"time": list(map(float, range(n))),
            "inputs": {"u": {"unit": "V", "values": u.tolist()}},
            "responses": {"z": {"unit": "V", "values": y.tolist()}}},
        "coordinate_language": {"evaluated": ["u:causal_lag_1", "u:causal_lag_2"]},
        "causal_representation": {"selected": []}}
    scores = {"z": {"mse": {"affine": 1., "dynamic": 2.}, "dynamic_beats_control": False}}
    r = owner._execute_post_reveal_representation_continuation(freeze, scores)
    assert r["executed"] is True
    assert r["status"] == "TRAIN_ONLY_EXECUTABLE_REPRESENTATION_BORN"
    assert r["source_observation_scope"] == "ORIGINAL_TRAIN_ONLY_EXCLUDES_REVEALED_HOLDOUT"
    assert "u:causal_lag_5" in r["examined_expressions"]
    assert r["axis_modeling_digest"] and r["cognitive_episode_digest"]
    assert r["new_world_required"] and not r["scientific_promotion"]
    model = r["executable_mathematical_proposal"]
    assert model["digest"] == digest_payload({k:v for k,v in model.items() if k != "digest"})
    # Execute new unseen inputs on the mathematical space alone, no neural graph.
    v = rng.uniform(-1,1,25)
    pred = OperatorLanguageBirthEngine.execute_frozen_coordinate_model(
        model, {"u":u}, {"u":v}, {"u":"V"})
    true = .1*v + .9*np.r_[u[-5:],v[:-5]]
    affine = np.linalg.lstsq(np.column_stack([np.ones(n),u]), y, rcond=None)[0]
    baseline = np.column_stack([np.ones(len(v)),v])@affine
    assert np.mean((pred-true)**2) < .15*np.mean((baseline-true)**2)
    assert r["digest"] == digest_payload({k:v for k,v in r.items() if k != "digest"})
    # Changing the *revealed* evidence magnitude is not an input to fitting.
    other = owner._execute_post_reveal_representation_continuation(
        freeze, {"z":{"mse":{"affine":1000.,"dynamic":9999.}, "dynamic_beats_control":False}})
    assert other["executable_mathematical_proposal"]["digest"] == model["digest"]


def test_f21_unknown_rejected_continuation_and_interworld_computation(tmp_path, monkeypatch):
    """UNKNOWN -> executable axis research -> FROZEN transfer; no target refit."""
    from pathlib import Path
    from source.lawspace.api import LawSpaceAPI
    monkeypatch.setenv("PHI_STATE_DIR", str(tmp_path / "memory"))
    api = LawSpaceAPI(Path(__file__).resolve().parents[1])
    n,h=180,24
    rng=np.random.default_rng(557)
    def world(name, factor):
        x=rng.uniform(-1,1,n+h)
        target=factor*(.13*x+.87*np.r_[np.repeat(x[0],5),x[:-5]])
        req={"episode_id":name,"phase":"FROZEN","axis_search_budget":1,
             "coordinate_tranche_budget":2,"candidate_history_order":2,
             "max_state_order":1,"world_id":"CONTROLLED_SYNTHETIC",
             "observations":{"time":list(map(float,range(n))),
                 "inputs":{"u":{"unit":"V","values":x[:n].tolist()}},
                 "responses":{"z":{"unit":"V","values":target[:n].tolist()}},
                 "input_quantity_ids":{"u":"voltage:input"},
                 "response_quantity_ids":{"z":"voltage:output"},
                 "provenance":{"kind":"CONTROLLED_SYNTHETIC"}},
             "future":{"time":list(map(float,range(n,n+h))),
                       "inputs":{"u":{"unit":"V","values":x[n:].tolist()}}}}
        return req,target[n:]
    first,y1=world("F21-TRIAL-A",1)
    frozen=api.run_universal_observational_cycle(first)
    assert "dynamic" not in frozen["numeric_predictions"]["z"]
    revised=api.run_universal_observational_cycle({"phase":"REVISED",
        "episode_id":first["episode_id"],"frozen_digest":frozen["digest"],
        "measured_responses":{"z":y1.tolist()}})
    cont=revised["representation_continuation"]
    assert cont["status"]=="TRAIN_ONLY_EXECUTABLE_REPRESENTATION_BORN"
    assert any(expr.get("operation") == "CAUSAL_LAG" and expr.get("lag") == 5 for expr in cont["executable_mathematical_proposal"]["expressions"])
    assert len(cont["executable_mathematical_proposal"]["expressions"]) >= len(frozen["portable_coordinate_models"]["z"]["expressions"]) + 1
    assert cont["revealed_holdout_used_for_fitting"] is False
    again=api.run_universal_observational_cycle({"phase":"REVISED",
        "episode_id":first["episode_id"],"frozen_digest":frozen["digest"],
        "measured_responses":{"z":y1.tolist()}})
    assert again["memory_commit"]["status"]=="RESEARCH_EPISODE_ALREADY_RECORDED"
    assert again["representation_continuation"]["digest"]==cont["digest"]
    second,y2=world("F21-TRIAL-B",1)
    nxt=api.run_universal_observational_cycle(second)
    transfers=[r for r in nxt["cross_world_semantic_transfer"]["attempts"]
               if r.get("source_kind")=="EXECUTED_TRAIN_ONLY_RESEARCH_CONTINUATION"
               and r["status"]=="PRE_REVEAL_EXECUTED"]
    assert transfers and transfers[0]["training_on_target_world"] is False
    p=np.asarray(nxt["numeric_predictions"]["z"][transfers[0]["prediction_label"]])
    b=np.asarray(nxt["numeric_predictions"]["z"]["affine"])
    assert np.mean((p-y2)**2)<.01*np.mean((b-y2)**2)
    third,y3=world("F21-TRIAL-C",-1)
    bad=api.run_universal_observational_cycle(third)
    label=next(r["prediction_label"] for r in bad["cross_world_semantic_transfer"]["attempts"]
               if r.get("source_kind")=="EXECUTED_TRAIN_ONLY_RESEARCH_CONTINUATION"
               and r["status"]=="PRE_REVEAL_EXECUTED")
    assert np.mean((np.asarray(bad["numeric_predictions"]["z"][label])-y3)**2) > np.mean(
        (np.asarray(bad["numeric_predictions"]["z"]["affine"])-y3)**2)
    bad_rev=api.run_universal_observational_cycle({"phase":"REVISED",
        "episode_id":third["episode_id"],"frozen_digest":bad["digest"],
        "measured_responses":{"z":y3.tolist()}})
    assert bad_rev["semantic_contradictions"]
    assert not bad_rev["scientific_promotion"]


def test_continual_research_preserves_full_incumbent_after_success(tmp_path, monkeypatch):
    """Positive evidence must continue research without downgrading a strong model."""
    from pathlib import Path
    from source.lawspace.api import LawSpaceAPI
    from source.lawspace.research_cycle import ScientificResearchCycleOwner
    from source.lawspace.schema import digest_payload
    monkeypatch.setenv("PHI_STATE_DIR", str(tmp_path / "persistent"))
    owner = ScientificResearchCycleOwner(LawSpaceAPI(Path(__file__).resolve().parents[1]).runtime)
    rng = np.random.default_rng(221)
    n = 180
    u = rng.uniform(-1, 1, n)
    lag = np.r_[np.repeat(u[0], 5), u[:-5]]
    y = .2*u + .8*lag
    expression = {"axis_id": "u:causal_lag_5", "operation": "CAUSAL_LAG",
                  "source_axes": ["u"], "lag": 5, "unit": "V"}
    model = {"schema": "atlas-frozen-coordinate-computation/v1",
             "input_axis_ids": ["u"], "input_units": {"u": "V"},
             "output_axis_id": "z", "output_unit": "V",
             "expressions": [expression], "coefficients": [0., .2, .8],
             "historical_input_bounds": {"u": [-1, 1]},
             "epistemic_status": "FROZEN_COMPUTATIONAL_HYPOTHESIS_NOT_SCIENTIFIC_LAW"}
    model["digest"] = digest_payload(model)
    freeze = {"episode_id": "CONTINUAL-POSITIVE", "digest": "train-only-freeze",
              "world_id": "SYNTHETIC_POSITIVE", "response_units": {"z": "V"},
              "typed_input_domains": {"u": "metrology"},
              "raw_training_channels": {"time": list(map(float, range(n))),
                  "inputs": {"u": {"unit": "V", "values": u.tolist()}},
                  "responses": {"z": {"unit": "V", "values": y.tolist()}}},
              "coordinate_language": {"evaluated": ["u:causal_lag_5"], "research_round": 0},
              "causal_representation": {"selected": ["u:causal_lag_5"]},
              "portable_coordinate_models": {"z": model}}
    result = owner._execute_post_reveal_representation_continuation(
        freeze, {"z": {"mse": {"affine": 1.0, "dynamic": .1},
                       "dynamic_beats_control": True}})
    assert result["executed"] is True
    assert result["search_reason"] == "POSITIVE_EVIDENCE_FURTHER_SEARCH"
    assert result["research_frontier"]["incumbent_model_digest"] == model["digest"]
    assert result["research_frontier"]["incumbent_feature_count"] == 2
    assert result["research_frontier"]["success_does_not_stop_exploration"] is True
    assert result["research_frontier"]["failure_does_not_discard_prior_knowledge"] is True
    assert result["executable_mathematical_proposal"] is None
    assert result["forward_validation"]
    assert result["new_world_required"] is True


def test_observational_residual_operator_born_after_fixed_shell_fails_and_cold_executes(tmp_path, monkeypatch):
    """New mathematical language feature, train-only birth; old semantics remain."""
    from pathlib import Path
    from source.lawspace.api import LawSpaceAPI
    from source.lawspace.research_cycle import ScientificResearchCycleOwner
    from source.lawspace.mathematical_invention import OperatorLanguageBirthEngine as Math
    from source.lawspace.schema import digest_payload
    monkeypatch.setenv("PHI_STATE_DIR", str(tmp_path / "independent_memory"))
    rng = np.random.default_rng(442)
    n = 220
    u = rng.uniform(-1, 1, n)
    y = np.sin(3 * u) + .14 * u
    owner = ScientificResearchCycleOwner(LawSpaceAPI(Path(__file__).resolve().parents[1]).runtime)
    freeze = {"episode_id":"BORN-SEMANTICS","digest":"precommitted-train",
              "world_id":"CONTROLLED_SYNTHETIC", "response_units":{"out":"A"},
              "typed_input_domains":{"u":"metrology"},
              "raw_training_channels":{"time":list(map(float,range(n))),
                  "inputs":{"u":{"unit":"V","values":u.tolist()}},
                  "responses":{"out":{"unit":"A","values":y.tolist()}}},
              "coordinate_language":{"evaluated":[],"research_round":0},
              "causal_representation":{"selected":[]},
              "portable_coordinate_models":{}}
    score = {"out":{"mse":{"affine":1.,"dynamic":2.},"dynamic_beats_control":False}}
    result = owner._execute_post_reveal_representation_continuation(freeze,score)
    born = result["semantic_operator_birth"]
    assert born["status"] == "NEW_EXECUTABLE_LANGUAGE_RULE_PROPOSED"
    assert not born["grammar_exhaustion_proven"] and not born["scientific_promotion"]
    model = result["executable_mathematical_proposal"]
    assert model and model["expressions"][-1]["operation"] == "OBSERVED_RESIDUAL_INTERPOLANT"
    assert not result["revealed_holdout_used_for_fitting"]
    assert all(row["accepted_for_further_research"] for row in born["candidates"]
               if row["status"] == "EVALUATED")
    other = owner._execute_post_reveal_representation_continuation(freeze,
        {"out":{"mse":{"affine":900.,"dynamic":999.},"dynamic_beats_control":False}})
    assert other["executable_mathematical_proposal"]["digest"] == model["digest"]
    v = rng.uniform(-.85, .85, 65)
    pred = Math.execute_frozen_coordinate_model(model,{"u":u},{"u":v},{"u":"V"})
    control = np.column_stack([np.ones(len(v)),v]) @ np.linalg.lstsq(
        np.column_stack([np.ones(n),u]), y, rcond=None)[0]
    truth = np.sin(3*v)+.14*v
    assert np.mean((pred-truth)**2) < .25*np.mean((control-truth)**2)
    # Truncated, modified and mistyped programs must be rejected, not repaired.
    import copy
    altered = copy.deepcopy(model)
    altered["expressions"][-1]["knots_y"][0] += .01
    import pytest
    with pytest.raises(ValueError, match="tampered"):
        Math.execute_frozen_coordinate_model(altered,{"u":u},{"u":v},{"u":"V"})
    with pytest.raises(ValueError, match="types mismatch"):
        Math.execute_frozen_coordinate_model(model,{"u":u},{"u":v},{"u":"W"})


def test_observed_residual_operator_rejects_degenerate_and_preserves_known_algebra():
    from source.lawspace.mathematical_invention import OperatorLanguageBirthEngine as Math
    import pytest
    x=np.linspace(-1,1,100)
    with pytest.raises(ValueError,match="nontrivial"):
        Math.derive_observational_residual_operator("x","m",x,np.zeros(100))
    expr={"axis_id":"p","operation":"POINTWISE_PRODUCT","source_axes":["x","x"],"unit":"(m)*(m)"}
    assert np.allclose(Math.evaluate_typed_coordinate_relation(expr,{"x":x},{"x":"m"}),x*x)


























def test_f22_numeric_residual_correlation_delegation_preserves_original_semantics():
    """Old Neural attention values survive relocation to the numeric module."""
    import numpy as np
    from source.lawspace.scientific_axis_space import candidate_residual_correlations
    rng=np.random.default_rng(7432)
    residual=rng.standard_normal(180)
    candidates={"ZERO":np.zeros(180),"POSITIVE":residual+0.02*rng.standard_normal(180),
                "NEGATIVE":-residual,"NOISE":rng.standard_normal(180)}
    result=candidate_residual_correlations(residual,candidates)
    for key,values in candidates.items():
        old=(float(np.corrcoef(values,residual)[0,1])
             if np.std(values)>1e-12 and np.std(residual)>1e-12 else 0.0)
        assert result[key]==(abs(old) if np.isfinite(old) else 0.0)


def test_f22_probe_controls_best_of_many_and_long_memory_hac():
    """Numerical comparison remains conservative when memory and axes grow."""
    import numpy as np
    from source.lawspace.scientific_axis_space import frozen_prediction_probe_comparison
    rng=np.random.default_rng(74224)
    n=125
    noise=rng.standard_normal(n)
    for t in range(1,n):
        noise[t]+=0.88*noise[t-1]
    observed=noise*.02
    # Positive and negative aliases differ negligibly relative to measurement noise.
    preds={'PHYSICAL':np.zeros(n),'ALIAS':np.full(n,.0001)}
    preds.update({f'WRONG_{i}':np.full(n,1.+i*.2) for i in range(5)})
    comparison=frozen_prediction_probe_comparison(observed,preds)
    assert comparison['decision_axis'] is None
    assert comparison['decision_status']=='DISCRIMINATING_PROBE_INDETERMINATE'
    controls=comparison['decision_thresholds']
    assert controls['familywise_comparisons']==21
    assert controls['familywise_corrected_z_score']>controls['minimum_z_score']
    assert controls['hac_max_lag']>2
    assert not comparison['physical_causality_established']
    assert comparison['refit_performed'] is False


def test_integrated_observational_competition_preserves_all_frozen_alternatives():
    """Domain-neutral pure-math contract; these are software controls, not discoveries."""
    import numpy as np
    from source.lawspace.scientific_axis_space import (
        build_observational_competition, adjudicate_observational_competition)
    t = np.arange(16, dtype=float)
    predictions = {"measurement":{
        "incumbent":(1.0+t*.1).tolist(),
        "alternative":(2.0+t*.1).tolist(),
        "equivalent":(1.0+t*.1).tolist(),
    }}
    frozen=build_observational_competition(numeric_predictions=predictions, future_times=t)
    rows=frozen["channels"]["measurement"]
    assert len(rows["candidate_ids"])==3
    assert any(row["numerically_coincident"] for row in rows["pairwise_prediction_disagreements"])
    assert rows["probe_time_indices"]
    assert frozen["future_response_access"] is False
    # SI-small signals must not be dismissed as numerically identical.
    micro=build_observational_competition(numeric_predictions={"tiny":{
        "a":[1.e-20]*16,"b":[2.e-20]*16}}, future_times=t)
    assert micro["channels"]["tiny"]["probe_time_indices"]
    assert not micro["channels"]["tiny"]["pairwise_prediction_disagreements"][0]["numerically_coincident"]
    scored=adjudicate_observational_competition(
        frozen_competition=frozen, numeric_predictions=predictions,
        measured_responses={"measurement":(1.0+t*.1).tolist()})
    selection=scored["channels"]["measurement"]["selection"]
    assert selection["decision_status"]=="DISCRIMINATING_PROBE_INDETERMINATE"
    assert selection["decision_axis"] is None
    assert set(scored["channels"]["measurement"]["mse_by_frozen_candidate"]) == set(rows["candidate_ids"])
    assert scored["mechanism_identification_established"] is False
    invalid={"measurement": {"incumbent": [1.]}}
    import pytest
    with pytest.raises(ValueError):
        build_observational_competition(numeric_predictions=invalid, future_times=t)
    with pytest.raises(ValueError):
        adjudicate_observational_competition(frozen_competition=frozen,
            numeric_predictions={"measurement": {"incumbent": [1.]*16}},
            measured_responses={"measurement": [1.]*16})


def test_full_organism_routes_observation_to_competing_predictions_without_claim(tmp_path, monkeypatch):
    """Only a software end-to-end control: the correct formula is not given to Atlas."""
    from source.lawspace.api import LawSpaceAPI
    from source.lawspace.schema import digest_payload
    import numpy as np
    monkeypatch.setenv('PHI_STATE_DIR',str(tmp_path/'external-memory'))
    api=LawSpaceAPI(__import__('pathlib').Path(__file__).resolve().parents[1])
    t=np.arange(170,dtype=float)
    future=np.arange(170,178,dtype=float)
    x=np.sin(t/11.)
    training=np.cos(t/13.)
    observation={
        'episode_id':'TEST-UNIVERSAL-INTEGRATION-'+tmp_path.name,
        'phase':'FROZEN',
        'observations':{'time':t.tolist(),
            'inputs':{'input':{'unit':'1','values':x.tolist()}},
            'responses':{'response':{'unit':'1','values':training.tolist()}},
            'provenance':{'class':'SYNTHETIC_SOFTWARE_CONTROL_NOT_PHYSICS'}},
        'future':{'time':future.tolist(),
            'inputs':{'input':{'unit':'1','values':np.sin(future/11.).tolist()}}},
        'coordinate_tranche_budget':4,
    }
    import pytest
    with pytest.raises(ValueError,match='future measured responses'):
        api.run_autonomous_research({'question':'Explore unknown measured relationship',
            'observational_episode':{**observation,'future_responses':{'response':[0]*8}}})
    receipt=api.run_autonomous_research({'question':'Explore unknown measured relationship',
        'required_domains':[],'commit_resident_state':False,'require_fresh_candidates':False,
        'observational_episode':observation})
    assert receipt['digest']==digest_payload({k:v for k,v in receipt.items() if k!='digest'})
    assert receipt['new_law_established'] is False
    assert receipt['independent_world_evidence_established'] is False
    frozen=receipt['observational_cycle']
    # The pre-reveal observation must be visible to the mind in the SAME
    # organism pulse, not only a disconnected second branch.
    feedback = receipt['research_cycle']['adaptive_intelligence']['specialized_organ_feedback']
    assert feedback['total_observational_episodes'] >= 1
    assert any(row['receipt_digest'] == frozen['digest']
               for row in feedback['pending_observational_actions'])
    assert all(row['scientific_promotion'] is False
               for row in feedback['pending_observational_actions'])
    assert frozen['future_response_access'] is False
    assert set(frozen['observational_competition']['channels']['response']['candidate_ids']) == set(frozen['numeric_predictions']['response'])
    revision=api.run_universal_observational_cycle({
        'episode_id':observation['episode_id'],'phase':'REVISED',
        'frozen_digest':frozen['digest'],
        'measured_responses':{'response':np.cos(future/13.).tolist()}})
    assert revision['observational_competition']['status']=='POSTFREEZE_PREDICTION_DISCRIMINATION_EVALUATED'
    assert revision['observational_competition']['scientific_law_established'] is False
    assert revision['scientific_promotion'] is False


def test_local_compositional_research_finds_train_residual_region_without_formula_hint():
    """Synthetic software control: target equation exists only in control world."""
    from source.lawspace.mathematical_invention import OperatorLanguageBirthEngine as Math
    rng=np.random.default_rng(6301)
    n=220
    x=rng.uniform(-1.0,1.0,n)
    z=rng.uniform(-1.0,1.0,n)
    y=1.3+0.25*z+(1.1+0.8*z)*x*x+0.002*rng.normal(size=n)
    axes={"coord_p":x,"coord_q":z}
    units={"coord_p":"1","coord_q":"1"}
    design=np.column_stack([np.ones(n),x,z])
    residual=y-design@np.linalg.lstsq(design,y,rcond=None)[0]
    frontier=Math.nominate_local_composition_frontier(
        source_axes=axes,source_units=units,response_residual=residual,source_budget=2)
    scored=Math.prioritize_local_composition_region(
        expressions=frontier["expressions"],source_axes=axes,source_units=units,
        incumbent_design=design,training_target=y,budget=16)
    selected=set(scored["selected"])
    assert "atlas:product:coord_p|coord_p" in selected
    assert scored["deferred"] and not scored["search_complete"]
    expr=frontier["expressions"]["atlas:product:coord_p|coord_p"]
    assert expr["operation"]=="POINTWISE_PRODUCT"
    assert np.allclose(Math.evaluate_typed_coordinate_relation(expr,axes,units),x*x)
    # A previous researched structure becomes a proper typed source on the
    # next pulse. The target relation is NOT supplied to any Atlas API.
    axes2={**axes,"born_previous":x*x}
    units2={**units,"born_previous":"(1)*(1)"}
    design2=np.column_stack([design,x*x])
    previous_residual=y-design2@np.linalg.lstsq(design2,y,rcond=None)[0]
    frontier2=Math.nominate_local_composition_frontier(
        source_axes=axes2,source_units=units2,response_residual=previous_residual,
        research_round=1,source_budget=3)
    candidate=frontier2["expressions"]["atlas:product:born_previous|coord_q"]
    nested=Math.evaluate_typed_coordinate_relation(candidate,axes2,units2)
    assert np.allclose(nested,x*x*z)
    scored2=Math.prioritize_local_composition_region(
        expressions=frontier2["expressions"],source_axes=axes2,source_units=units2,
        incumbent_design=design2,training_target=y,budget=18,research_round=1)
    assert "atlas:product:born_previous|coord_q" in scored2["selected"]
    # Baseline is preserved; the born coordinate must improve forward transfer.
    splits=((125,160),(160,188),(188,n))
    gains=[]
    for lo,hi in splits:
        b=np.linalg.lstsq(design2[:lo],y[:lo],rcond=None)[0]
        d=np.column_stack([design2,nested])
        c=np.linalg.lstsq(d[:lo],y[:lo],rcond=None)[0]
        gains.append(np.mean((y[lo:hi]-design2[lo:hi]@b)**2)/
                     np.mean((y[lo:hi]-d[lo:hi]@c)**2))
    assert min(gains)>5


def test_local_compositional_research_scale_invariance_and_open_deferred_family():
    from source.lawspace.mathematical_invention import OperatorLanguageBirthEngine as Math
    rng=np.random.default_rng(4563)
    n=160
    axes={f"feature_{i}":rng.normal(size=n) for i in range(8)}
    units={key:"1" for key in axes}
    target=axes["feature_6"]*axes["feature_6"]
    residual=target-float(np.mean(target))
    frontier=Math.nominate_local_composition_frontier(
        source_axes=axes,source_units=units,response_residual=residual,
        research_round=0,source_budget=3)
    assert frontier["deferred_sources"]
    assert not frontier["source_budget_is_global_ceiling"]
    later=Math.nominate_local_composition_frontier(
        source_axes=axes,source_units=units,response_residual=residual,
        research_round=5,source_budget=3)
    assert later["searched_sources"]!=frontier["searched_sources"] or len(frontier["deferred_sources"])==0
    assert any(k.count("feature_")>=2 for k in frontier["expressions"] if k.startswith("atlas:product:"))
    subset={k:v for k,v in frontier["expressions"].items() if k.startswith("atlas:product:")}
    design=np.column_stack([np.ones(n),*axes.values()])
    result=Math.prioritize_local_composition_region(
        expressions=subset,source_axes=axes,source_units=units,
        incumbent_design=design,training_target=1e-20*target,budget=4)
    assert result["selected"] or result["invalid_or_equivalent"]


def test_local_region_ranking_does_not_see_last_training_holdout():
    from source.lawspace.mathematical_invention import OperatorLanguageBirthEngine as Math
    rng=np.random.default_rng(20261014)
    n=160
    q=rng.uniform(-1,1,n)
    z=rng.uniform(-1,1,n)
    y=.8+q*q+z*.2
    axes={"q":q,"z":z}; units={"q":"1","z":"1"}
    design=np.column_stack([np.ones(n),q,z])
    frontier=Math.nominate_local_composition_frontier(
        source_axes=axes,source_units=units,response_residual=y,
        calibration_count=85,source_budget=2)
    a=Math.prioritize_local_composition_region(
        expressions=frontier["expressions"],source_axes=axes,source_units=units,
        incumbent_design=design,training_target=y,budget=12)
    changed=y.copy();changed[-24:]+=1e8
    b=Math.prioritize_local_composition_region(
        expressions=frontier["expressions"],source_axes=axes,source_units=units,
        incumbent_design=design,training_target=changed,budget=12)
    assert a["selected"] == b["selected"]
    assert a["training_only_scores"] == b["training_only_scores"]
    assert a["exploration_selected"] == b["exploration_selected"]


def test_f22_authentic_photonic_prospective_freeze_is_only_conditional(tmp_path):
    from evaluation.genesis_neurostructural_birth_experiment import freeze_ferroelectric_prospective_continuation
    from pathlib import Path
    root=Path(__file__).resolve().parents[1]
    result=freeze_ferroelectric_prospective_continuation(
        root=root,outfile=tmp_path/'prospective.json')
    assert result['status']=='NUMERIC_PREDICTIONS_FROZEN_NO_FUTURE_MEASUREMENTS'
    assert result['forecast_targets_observed'] is False
    assert result['claim_boundary']['prospective_experiment_passed'] is False
    assert result['atlas_freeze_receipt']['future_responses_seen'] is False
    assert len(result['future_pulse_indices_1_based'])==24
    assert result['restored_neural_nodes']==0
    assert len(result['competing_model_frozen_predictions'])==4
    assert result['digest'] == __import__('json').loads((tmp_path/'prospective.json').read_text())['digest']


def test_default_empirical_operator_birth_chronological_audit_and_cold_restore(tmp_path):
    """Default scientific mathematics: proposal, separate temporal audit, cold replay."""
    import numpy as np
    from source.lawspace.cognitive_genesis import AtlasGenesisBrain

    rng = np.random.default_rng(14284)
    x = rng.uniform(-0.85, 0.85, size=(200, 2))
    y = 0.9 * x[:, 0] * x[:, 1] + .24 * x[:, 0] - .15 * x[:, 1]
    brain = AtlasGenesisBrain(tmp_path / 'original-brain.json')
    frozen = brain.invent_observational_operator(
        x, y, search_budget=10, episode_id='AUTO-DEFAULT-CONTROL',
        validation_style='CHRONOLOGICAL')
    assert frozen['validation_design'] == 'CHRONOLOGICAL'
    assert frozen['historical_audit_is_independent_physical_world'] is False
    assert frozen['status'] == 'FROZEN_RESEARCH_LOCAL_OPERATOR'
    assert frozen['historical_audit_relative_gain'] > 0.3
    brain.remember_invented_operator(frozen)
    snapshot = brain.export_semantic_knowledge_snapshot()
    cold = AtlasGenesisBrain(tmp_path / 'cold-brain.json')
    restored = cold.restore_semantic_knowledge_snapshot(snapshot)
    assert restored['empirical_research_operator_count'] == 1
    assert restored['neural_nodes'] == restored['neural_junctions'] == 0
    stored = cold.state['born_operator_research_receipts'][0]
    assert np.array_equal(brain.predict_invented_operator(frozen, x[:20]),
                          cold.predict_invented_operator(stored, x[:20]))
    import pytest
    with pytest.raises(ValueError, match='applicability'):
        cold.predict_invented_operator(stored,np.array([[7.0,0.0]]))
    # If all current operators suffice, an invention attempt must be allowed
    # to yield a negative receipt instead of manufacturing novelty.
    linear_y = .2 + .75 * x[:, 0] - .33 * x[:, 1]
    rejected = brain.invent_observational_operator(
        x, linear_y, search_budget=10, episode_id='AUTO-DEFAULT-LINEAR',
        validation_style='CHRONOLOGICAL')
    assert rejected['status'] == 'REJECTED_INSUFFICIENT_VALIDATION_GAIN'
    assert rejected['scientific_law_promotion'] is False


def test_f22_unified_observational_operator_birth_1d_3d_null_and_no_combinatorial_pool(tmp_path):
    """Finite-tranche native math: 1D, true 3D, negative evidence, cold replay."""
    from source.lawspace.cognitive_genesis import AtlasGenesisBrain, _interaction_search_shells
    import numpy as np
    brain=AtlasGenesisBrain(tmp_path/'atlas-shared-operator-state.json')
    # A very wide axis space must never pre-materialize n-choose-k candidates.
    rows=list(_interaction_search_shells(100,6))
    assert len(rows)==6 and len({len(axes) for axes,_ in rows})>=5

    rng=np.random.default_rng(39)
    one=rng.uniform(-.7,.7,(240,1))
    nonlinear=.6+3*one[:,0]**2
    unary=brain.invent_observational_operator(one[:170],nonlinear[:170],
        episode_id='F22-UNARY',search_budget=12,validation_style='CHRONOLOGICAL')
    assert unary['status']=='FROZEN_RESEARCH_LOCAL_OPERATOR'
    assert unary['operator_arity']==1 and unary['axis_tuple']==[0]
    assert np.sqrt(np.mean((brain.predict_invented_operator(unary,one[170:])-nonlinear[170:])**2))<0.001

    rng=np.random.default_rng(471)
    x=rng.uniform(-.85,.85,(320,3))
    y=1.5*x[:,0]*x[:,1]*x[:,2]+.08*x[:,1]
    multi=brain.invent_observational_operator(x[:220],y[:220],
        episode_id='F22-TERNARY',search_budget=12,validation_style='CHRONOLOGICAL')
    assert multi['status']=='FROZEN_RESEARCH_LOCAL_OPERATOR'
    assert multi['operator_arity']==3 and multi['axis_tuple']==[0,1,2]
    born_rmse=np.sqrt(np.mean((brain.predict_invented_operator(multi,x[220:])-y[220:])**2))
    assert born_rmse<0.002
    brain.remember_invented_operator(unary)
    brain.remember_invented_operator(multi)
    cold=AtlasGenesisBrain(tmp_path/'cold-atlas.json')
    cold.restore_semantic_knowledge_snapshot(brain.export_semantic_knowledge_snapshot())
    assert cold.state['born_operator_research_receipts'][1]['digest']==multi['digest']
    assert np.array_equal(brain.predict_invented_operator(multi,x[220:]),
                          cold.predict_invented_operator(cold.state['born_operator_research_receipts'][1],x[220:]))
    linear=.35+.7*x[:,0]-.2*x[:,1]+.3*x[:,2]
    negative=brain.invent_observational_operator(x[:220],linear[:220],
        episode_id='F22-NULL',search_budget=12,validation_style='CHRONOLOGICAL')
    assert negative['status']=='REJECTED_INSUFFICIENT_VALIDATION_GAIN'
    assert negative['external_world_attestation'] is False


def test_f22_photonic_authentic_negative_control_is_not_world_discovery():
    """Real published measurements cannot be laundered into fresh WORLD evidence."""
    from evaluation.genesis_operator_invention_experiment import evaluate_default_operator_birth_extension
    from pathlib import Path
    report=evaluate_default_operator_birth_extension(Path(__file__).resolve().parents[1])
    real=report['published_physical_retrospective']
    assert real['operator_birth_status']=='REJECTED_INSUFFICIENT_VALIDATION_GAIN'
    assert real['negative_result_retained']
    assert real['history_count']==280 and real['historical_holdout_count']==120
    assert real['affine_rmse_nA']>0 and real['ar1_recursive_rmse_nA']>0
    assert real['archived_pulse_series_is_new_independent_world'] is False
    assert report['claim_boundary']['new_physical_law_verified'] is False


def test_f22_binary_basis_coefficient_order_unchanged_by_fair_kary_search():
    import numpy as np
    from source.lawspace.cognitive_genesis import _interaction_columns
    x=np.array([[.2,.4],[.3,.7]])
    z,terms=_interaction_columns(x,(0,1),[[0.,1.],[0.,1.]],4)
    assert terms==[[1,1],[1,2],[1,3],[2,1],[2,2],[3,1]]
    assert z.shape==(2,6)


def test_f22_all_observed_arity_birth_is_default_and_continues_search(tmp_path):
    """A finite budget must not become a hidden max-axis cap or lose next tranche."""
    from source.lawspace.cognitive_genesis import AtlasGenesisBrain, _interaction_search_shells
    from source.lawspace.mathematical_invention import OperatorLanguageBirthEngine
    import numpy as np

    first = list(_interaction_search_shells(20, 6))
    next_page = list(_interaction_search_shells(20, 6, offset=6))
    assert len(first) == len(next_page) == 6
    assert len(first[0][0]) == 20
    assert all(x not in first for x in next_page)

    rng = np.random.default_rng(12025)
    x = rng.uniform(-.65, .65, (360, 7))
    y = 70*np.prod(x, axis=1) + .17*x[:, 1]
    brain = AtlasGenesisBrain(tmp_path/'genesis.json')
    born = brain.invent_observational_operator(x[:270],y[:270],
        search_budget=12, episode_id='SEVEN_AXIS_NO_CAP', validation_style='CHRONOLOGICAL')
    assert born['status'] == 'FROZEN_RESEARCH_LOCAL_OPERATOR'
    assert born['operator_arity'] == 7
    assert born['axis_tuple'] == list(range(7))
    assert born['arities_evaluated'] == list(range(1, 8))
    assert np.sqrt(np.mean((brain.predict_invented_operator(born,x[270:])-y[270:])**2))<.003
    brain.remember_invented_operator(born)
    cold = AtlasGenesisBrain(tmp_path/'cold.json')
    cold.restore_semantic_knowledge_snapshot(brain.export_semantic_knowledge_snapshot())
    assert np.array_equal(cold.predict_invented_operator(
        cold.state['born_operator_research_receipts'][-1],x[270:]),
        brain.predict_invented_operator(born,x[270:]))

    ids=[f'ax{i}' for i in range(14)]
    units={key:'1' for key in ids}
    page = OperatorLanguageBirthEngine.page_observational_coordinate_language(
        ids,units,max_lag=2,max_arity=14,budget=21)
    continued = OperatorLanguageBirthEngine.page_observational_coordinate_language(
        ids,units,max_lag=2,max_arity=14,budget=21,offset=21)
    assert page['candidate_count']==16425
    assert len(page['selected'])==21
    assert sorted({len(a['source_axes']) for a in page['selected'].values()})==list(range(1,15))
    assert not set(page['selected']) & set(continued['selected'])
    assert not page['deferred_names_complete']
    assert page['deferred_count']==page['candidate_count']-21


def test_existing_universal_cycle_orchestrates_neural_ast_and_function_language(tmp_path, monkeypatch):
    """Existing research API is the single entrance; no auxiliary owner or engine."""
    from source.lawspace.api import LawSpaceAPI
    import numpy as np
    from pathlib import Path
    monkeypatch.setenv('PHI_STATE_DIR', str(tmp_path/'atlas-state'))
    rng = np.random.default_rng(1615)
    n, h = 180, 12
    coordinates = rng.uniform(-.65, .65, (n+h, 2))
    a,b = coordinates.T
    observations = np.sin(a*b)+.02*a
    api = LawSpaceAPI(Path(__file__).resolve().parents[1])
    frozen = api.run_universal_observational_cycle({
        'episode_id':'UNIFIED-ORGANISM-NEURAL-LANGUAGE-1615',
        'phase':'FROZEN', 'world_id':'SYNTHETIC_NOT_PHYSICAL',
        'coordinate_tranche_budget':2, 'axis_search_budget':1,
        'neural_structure_search_budget':36,
        'observations':{
            'time':list(map(float,range(n))),
            'inputs':{'a':{'unit':'1','values':a[:n].tolist()},
                      'b':{'unit':'1','values':b[:n].tolist()}},
            'responses':{'z':{'unit':'1','values':observations[:n].tolist()}},
            'provenance':{'source':'SYNTHETIC_ORGANISM_REGRESSION'}},
        'future':{'time':list(map(float,range(n,n+h))),
                  'inputs':{'a':{'unit':'1','values':a[n:].tolist()},
                            'b':{'unit':'1','values':b[n:].tolist()}}}
    })
    assert frozen['function_language_birth']['z']['component']=='FUNCTION-LANGUAGE-BIRTH'
    assert frozen['function_language_birth']['z']['evidence_partition']=='HISTORICAL_FORWARD_FIT_THEN_PROBE'
    candidate=frozen['automatic_neural_structure_birth']['z']
    assert candidate['structure']['validation_style']=='CHRONOLOGICAL'
    assert candidate['structure']['neural_graph_nodes']>=2
    assert candidate['independent_world_evidence'] is False
    assert frozen['numeric_predictions']['z']['affine']
    assert frozen['automatic_empirical_operator_birth']['z']['automatic_default_attempt']
    if candidate['status']=='RESEARCH_LOCAL_PROSPECTIVE_PREDICTION':
        assert frozen['cold_restore']['portable_neural_ast_count']>=1
        assert 'neural_structural_ast' in frozen['numeric_predictions']['z']
        assert frozen['portable_semantic_memory']['neural_graph'] is None
        assert frozen['portable_semantic_memory']['neural_parameters'] is None
        assert all('graph_pulses' not in row for row in
                   frozen['portable_semantic_memory']['neural_ast_research_operators'])
    assert frozen['scientific_promotion'] is False
    assert frozen['independent_blind_claim'] is False


def test_mathematical_ast_survives_neural_reset_with_forward_chronology(tmp_path):
    from source.lawspace.cognitive_genesis import AtlasGenesisBrain
    import numpy as np
    rng=np.random.default_rng(1521)
    X=rng.uniform(-.8,.8,(190,2)); a,b=X.T
    y=a*b+.02*a
    brain=AtlasGenesisBrain(tmp_path/'live.json')
    trial=brain.invent_neural_operator_structure(X,y,episode_id='chrono-neural-ast',
                                                search_budget=28,
                                                validation_style='CHRONOLOGICAL')
    assert trial['status']=='FROZEN_NEURAL_STRUCTURE'
    assert len(trial['five_fold_legacy_preservation_gains'])==5
    brain.remember_neural_structure(trial)
    snapshot=brain.export_semantic_knowledge_snapshot()
    assert snapshot['neural_graph'] is None and snapshot['neural_parameters'] is None
    portable=snapshot['neural_ast_research_operators'][0]
    assert 'graph_pulses' not in portable
    cold=AtlasGenesisBrain(tmp_path/'cold.json')
    info=cold.restore_semantic_knowledge_snapshot(snapshot)
    assert info['neural_nodes']==info['neural_junctions']==0
    assert info['portable_neural_ast_count']==1
    np.testing.assert_array_equal(brain.predict_neural_structure(trial,X[:12]),
        cold.predict_neural_structure(cold.state['neurostructural_research_receipts'][0],X[:12]))


def test_existing_mathematical_invention_binds_physical_neural_ast_dimensions():
    """Dimensional semantics, not merely the AST numerical evaluation."""
    from source.lawspace.mathematical_invention import OperatorLanguageBirthEngine
    math = OperatorLanguageBirthEngine
    v=(2,1,-3,-1,0,0,0)  # voltage
    i=(0,0,0,1,0,0,0)     # current
    p=(2,1,-3,0,0,0,0)   # power
    typ = math.check_neural_ast_dimensions(
        ('mul',('axis',0),('axis',1)),
        input_units=['V','A'], output_unit='W',
        input_dimensions=[v,i], output_dimension=p)
    assert typ['status']=='DIMENSIONALLY_WELL_TYPED'
    assert typ['expression_dimension']==list(p)
    assert typ['regression_coefficient_dimensions'][-1]==[0.]*7
    assert typ['regression_coefficient_dimensions'][1]==list(i)
    assert math.check_neural_ast_dimensions(
        ('sin',('axis',0)), input_units=['V'], output_unit='W',
        input_dimensions=[v],output_dimension=p)['status']=='DIMENSIONALLY_INVALID'
    assert math.check_neural_ast_dimensions(
        ('add',('axis',0),('axis',1)),input_units=['V','A'],output_unit='W',
        input_dimensions=[v,i],output_dimension=p)['status']=='DIMENSIONALLY_INVALID'
    assert math.check_neural_ast_dimensions(
        ('mul',('axis',0),('axis',1)),input_units=['V','A'],output_unit='W')\
        ['status']=='PENDING_DIMENSION_DECLARATION'
    assert math.check_neural_ast_dimensions(
        ('sin',('axis',0)),input_units=['1'],output_unit='1')\
        ['status']=='DIMENSIONALLY_WELL_TYPED'


def test_existing_neural_ast_search_excludes_dimensionally_invalid_programs(tmp_path):
    import numpy as np
    from source.lawspace.cognitive_genesis import AtlasGenesisBrain
    from source.lawspace.mathematical_invention import OperatorLanguageBirthEngine
    v=(2,1,-3,-1,0,0,0)
    i=(0,0,0,1,0,0,0)
    rng=np.random.default_rng(8828)
    X=rng.uniform(.3,1.2,(180,2))
    y=2.5*X[:,0]*X[:,1]+.01*rng.standard_normal(len(X))
    b=AtlasGenesisBrain(tmp_path/'n.json')
    receipt=b.invent_neural_operator_structure(X,y,episode_id='physical-typed',
        search_budget=28, validation_style='CHRONOLOGICAL',axis_dimensions=[v,i])
    assert receipt['status']=='FROZEN_NEURAL_STRUCTURE'
    typ=OperatorLanguageBirthEngine.check_neural_ast_dimensions(
        receipt['expression_ast'],input_units=['V','A'],output_unit='W',
        input_dimensions=[v,i], output_dimension=[2,1,-3,0,0,0,0])
    assert typ['status']=='DIMENSIONALLY_WELL_TYPED'
    assert receipt['world_attestation'] is False


def test_universal_cycle_frozen_physical_ast_has_actual_si_binding(tmp_path, monkeypatch):
    from pathlib import Path
    import numpy as np
    from source.lawspace.api import LawSpaceAPI
    monkeypatch.setenv('PHI_STATE_DIR', str(tmp_path/'state'))
    voltage=[2,1,-3,-1,0,0,0]
    current=[0,0,0,1,0,0,0]
    power=[2,1,-3,0,0,0,0]
    rng=np.random.default_rng(2917)
    n=180; h=8
    X=rng.uniform(.2,1.2,(n,2))
    future=np.full((h,2),.7)
    y=3.*X[:,0]*X[:,1] + .005*rng.standard_normal(n)
    freeze=LawSpaceAPI(Path(__file__).resolve().parents[1]).run_universal_observational_cycle({
        'episode_id':'typed-physical-one-organism','phase':'FROZEN',
        'world_id':'SYNTHETIC_TYPED_EXPERIMENT_NOT_WORLD_ATTESTED',
        'coordinate_tranche_budget':2,'axis_search_budget':1,
        'neural_structure_search_budget':32,
        'observations':{'time':list(range(n)),
            'inputs':{'V':{'unit':'V','dimension':voltage,'values':X[:,0].tolist()},
                      'I':{'unit':'A','dimension':current,'values':X[:,1].tolist()}},
            'responses':{'P':{'unit':'W','dimension':power,'values':y.tolist()}}},
        'future':{'time':list(range(n,n+h)),
            'inputs':{'V':{'unit':'V','values':future[:,0].tolist()},
                      'I':{'unit':'A','values':future[:,1].tolist()}}}})
    ast=freeze['automatic_neural_structure_birth']['P']
    assert ast['status'] != 'PENDING_MATHEMATICAL_DIMENSION_BINDING'
    if ast['status']=='RESEARCH_LOCAL_PROSPECTIVE_PREDICTION':
        assert ast['dimensional_binding']['status']=='DIMENSIONALLY_WELL_TYPED'
        assert 'neural_structural_ast' in freeze['numeric_predictions']['P']
        assert freeze['cold_restore']['portable_neural_ast_count']>=1
    assert freeze['scientific_promotion'] is False
    assert freeze['typed_input_dimensions']=={'I':current,'V':voltage}


def test_evidence_directed_24_axis_birth_recovers_noninitial_interaction_without_future_labels(tmp_path):
    """A preregistered random 24-axis software world with a late sparse triple."""
    from source.lawspace.cognitive_genesis import AtlasGenesisBrain
    import numpy as np
    rng=np.random.default_rng(610245)
    n=280
    X=rng.uniform(-.75,.75,(n+50,24))
    y=.6+X@np.array([.027*(-1)**j for j in range(24)])+2.3*X[:,5]*X[:,15]*X[:,22]
    brain=AtlasGenesisBrain(tmp_path/'genesis.json',memory_enabled=False)
    frozen=brain.invent_observational_operator(X[:n],y[:n],search_budget=48,
        validation_style='CHRONOLOGICAL',episode_id='F22-RANDOM-24-SOFTWARE-CONTROL')
    assert frozen['status']=='FROZEN_RESEARCH_LOCAL_OPERATOR'
    assert frozen['axis_tuple']==[5,15,22]
    pred=brain.predict_invented_operator(frozen,X[n:])
    baseline=np.c_[np.ones(n),X[:n]]
    wc=np.linalg.lstsq(baseline,y[:n],rcond=None)[0]
    linear=np.c_[np.ones(50),X[n:]]@wc
    assert np.mean((pred-y[n:])**2) < .01 * np.mean((linear-y[n:])**2)
    assert frozen['historical_audit_relative_gain']>.8
    assert frozen['scientific_law_promotion'] is False


def test_one_owner_evidence_bound_existing_eda_probe_preserves_non_success(tmp_path,monkeypatch):
    """No new scientific owner; an unavailable tool becomes a shared-memory fact."""
    from pathlib import Path
    from source.lawspace.api import LawSpaceAPI
    from source.lawspace.research_cycle import ScientificResearchCycleOwner
    monkeypatch.setenv('PHI_STATE_DIR',str(tmp_path/'external-state'))
    owner=ScientificResearchCycleOwner(LawSpaceAPI(Path(__file__).resolve().parents[1]).runtime)
    none=owner.execute_available_research_capabilities({})
    assert none['status']=='NO_ADMISSIBLE_SPECIALIZED_ACTION'
    preview=owner.execute_available_research_capabilities({
        'eda_chip_design':{},'commit_resident_state':False})
    assert preview['status']=='PREVIEW_REQUIRES_COMMIT_AUTHORIZATION'
    first=owner.execute_available_research_capabilities({'eda_chip_design':{},
        'specialized_execution_budget':1,'commit_resident_state':True})
    assert first['status']=='EXISTING_SPECIALIZED_ORGANS_EXECUTED'
    evidence=first['executions'][0]
    assert evidence['organ']=='EDA'
    assert evidence['method']=='get_eda_chip_backend_status'
    assert evidence['optimization_executed'] is False
    second=owner.execute_available_research_capabilities({'eda_chip_design':{},
        'specialized_execution_budget':1,'commit_resident_state':True})
    from source.lawspace.schema import digest_payload
    assert first['digest']==digest_payload({k:v for k,v in first.items() if k!='digest'})
    assert second['executions'][0]['receipt_digest']==evidence['receipt_digest']
    assert second['executions'][0]['knowledge_commit_status'] != 'RESEARCH_ORGAN_EXPERIENCE_COMMITTED'


def test_high_dimensional_operator_birth_500_axes_with_freeze_and_restore(tmp_path):
    """500 measured coordinates: no fixed p<=32 ceiling, historical-only support."""
    import numpy as np
    from source.lawspace.cognitive_genesis import AtlasGenesisBrain
    rng=np.random.default_rng(67500)
    X=rng.uniform(-.8,.8,(910,500))
    active=(179,304,332)
    y=.2+X[:,active]@np.array([.27,-.24,.22])+2.4*np.prod(X[:,active],axis=1)
    brain=AtlasGenesisBrain(tmp_path/'highdim.json',memory_enabled=False)
    frozen=brain.invent_observational_operator(X[:750],y[:750],search_budget=36,
        validation_style='CHRONOLOGICAL',episode_id='HIGH-DIM-SOFTWARE-500')
    assert frozen['status']=='FROZEN_RESEARCH_LOCAL_OPERATOR'
    assert tuple(frozen['axis_tuple'])==active
    assert frozen['input_arity']==500
    assert set(active).issubset(frozen['train_only_sparse_affine_axes'])
    assert len(frozen['coefficients'])==502
    assert np.mean((brain.predict_invented_operator(frozen,X[750:])-y[750:])**2)<2e-5
    assert frozen['external_world_attestation'] is False


def test_high_dimensional_additive_world_rejects_spurious_interaction(tmp_path):
    """Wider observed space alone must not cause a false nonlinear law."""
    import numpy as np
    from source.lawspace.cognitive_genesis import AtlasGenesisBrain
    rng=np.random.default_rng(70051)
    X=rng.uniform(-.8,.8,(740,500))
    y=.31+.4*X[:,67]-.35*X[:,481]
    brain=AtlasGenesisBrain(tmp_path/'additive.json',memory_enabled=False)
    frozen=brain.invent_observational_operator(X[:680],y[:680],search_budget=24,
        min_validation_gain=.03,validation_style='CHRONOLOGICAL',episode_id='HIGH-DIM-ADDITIVE')
    assert frozen['status']=='REJECTED_INSUFFICIENT_VALIDATION_GAIN'
    assert frozen['scientific_law_promotion'] is False


def test_high_dimensional_pure_interaction_500_axes_uses_residual_energy(tmp_path):
    """A symmetric 3-way effect needs nonlinear evidence, not marginal means."""
    import numpy as np
    from source.lawspace.cognitive_genesis import AtlasGenesisBrain
    rng=np.random.default_rng(712001)
    X=rng.uniform(-.8,.8,(1000,500));axes=(71,220,405)
    y=2.4*np.prod(X[:,axes],axis=1)+rng.normal(0,.008,len(X))
    brain=AtlasGenesisBrain(tmp_path/'pure-500.json',memory_enabled=False)
    frozen=brain.invent_observational_operator(X,y,search_budget=36,
        validation_style='CHRONOLOGICAL',episode_id='PURE-500-CHRONOLOGICAL')
    assert frozen['status']=='FROZEN_RESEARCH_LOCAL_OPERATOR'
    assert tuple(frozen['axis_tuple'])==axes
    assert set(axes).issubset(frozen['train_only_sparse_affine_axes'])
    assert frozen['historical_audit_relative_gain']>.9
    assert frozen['scientific_law_promotion'] is False


def test_high_dimensional_1024_axes_does_not_truncate_scientific_domain(tmp_path):
    """The accepted operator carries all 1024 measured axes, not a capped schema."""
    import numpy as np
    from source.lawspace.cognitive_genesis import AtlasGenesisBrain
    rng=np.random.default_rng(671024)
    X=rng.uniform(-.8,.8,(900,1024))
    axes=(475,770,963)
    y=.2+X[:,axes]@np.array([.27,-.24,.22])+2.4*np.prod(X[:,axes],axis=1)
    brain=AtlasGenesisBrain(tmp_path/'thousand.json',memory_enabled=False)
    frozen=brain.invent_observational_operator(X[:760],y[:760],search_budget=36,
        validation_style='CHRONOLOGICAL',episode_id='1024-OPEN-DOMAIN')
    assert frozen['input_arity']==1024
    assert tuple(frozen['axis_tuple'])==axes
    assert frozen['status']=='FROZEN_RESEARCH_LOCAL_OPERATOR'
    assert len(frozen['coefficients'])==1026
    assert np.mean((brain.predict_invented_operator(frozen,X[760:])-y[760:])**2)<1e-5


def test_autonomous_conditional_representation_birth_when_marginal_and_variance_cues_vanish(tmp_path):
    """A zero-marginal/constant-variance effect must trigger a real language change."""
    import numpy as np
    from source.lawspace.cognitive_genesis import AtlasGenesisBrain
    rng=np.random.default_rng(59202)
    X=rng.normal(size=(1320,24))
    y=1.4*np.prod(np.sign(X[:,[5,13,22]]),axis=1)+rng.normal(0,.065,len(X))
    brain=AtlasGenesisBrain(tmp_path/'birth.json',memory_enabled=True)
    born=brain.invent_observational_operator(X[:1100],y[:1100],
        episode_id='blind-24-way-switch',search_budget=48,
        validation_style='CHRONOLOGICAL',min_validation_gain=.08)
    assert born['status']=='FROZEN_RESEARCH_LOCAL_OPERATOR'
    assert born['axis_tuple']==[5,13,22]
    assert born['representation_family']=='CONDITIONAL_THRESHOLD_MOMENT'
    assert born['historical_audit_relative_gain']>.7
    # Domain applicability must be preserved instead of secretly extrapolating.
    domain=np.asarray(born['domain_bounds'])
    covered=np.all((X[1100:]>=domain[:,0])&(X[1100:]<=domain[:,1]),axis=1)
    assert covered.sum()>=195
    pred=brain.predict_invented_operator(born,X[1100:][covered])
    w=np.linalg.lstsq(np.column_stack((np.ones(1100),X[:1100])),y[:1100],rcond=None)[0]
    null=np.column_stack((np.ones(int(covered.sum())),X[1100:][covered]))@w
    assert np.mean((pred-y[1100:][covered])**2)<.1*np.mean((null-y[1100:][covered])**2)
    assert not born['scientific_law_promotion']
    assert brain.remember_invented_operator(born)['status']=='NEW_RESEARCH_OPERATOR_REMEMBERED'
    cold=AtlasGenesisBrain(tmp_path/'birth.json',memory_enabled=True)
    stored=cold.state['born_operator_research_receipts'][-1]
    assert stored['digest']==born['digest']
    np.testing.assert_array_equal(pred,cold.predict_invented_operator(stored,X[1100:][covered]))
    # The SAME MathematicalInvention / Genesis organs also switch to a
    # finite-field representation for genuinely binary high-dimensional axes.
    # No mean / residual variance oracle is available to axis selection.
    rg=np.random.default_rng(77312)
    bx=rg.integers(0,2,size=(1380,500),dtype=np.uint8).astype(float)*2-1
    by=1.8*np.prod(bx[:,[87,306,477]],axis=1)+rg.normal(0,.025,len(bx))
    bf=brain.invent_observational_operator(bx[:1200],by[:1200],
        episode_id='blind-500-bitwise-switch',search_budget=24,
        validation_style='CHRONOLOGICAL',min_validation_gain=.08)
    assert bf['status']=='FROZEN_RESEARCH_LOCAL_OPERATOR'
    assert bf['representation_family']=='BINARY_FINITE_FIELD_JOINT'
    assert bf['axis_tuple']==[87,306,477]
    bp=brain.predict_invented_operator(bf,bx[1200:])
    assert np.mean((bp-by[1200:])**2)<.005
    assert brain.remember_invented_operator(bf)['status']=='NEW_RESEARCH_OPERATOR_REMEMBERED'


def test_autonomous_conditional_representation_does_not_promote_white_noise(tmp_path):
    import numpy as np
    from source.lawspace.cognitive_genesis import AtlasGenesisBrain
    brain=AtlasGenesisBrain(tmp_path/'null.json',memory_enabled=False)
    for seed in (110000,110001):
        rng=np.random.default_rng(seed)
        X=rng.normal(size=(850,24));y=rng.normal(size=850)
        born=brain.invent_observational_operator(X,y,episode_id=str(seed),
            validation_style='CHRONOLOGICAL',search_budget=16,min_validation_gain=.08)
        assert born['status']=='REJECTED_INSUFFICIENT_VALIDATION_GAIN'
        assert born['scientific_law_promotion'] is False


def test_conditional_threshold_search_can_reach_fifty_continuous_axes(tmp_path):
    """The old dimension-40 short circuit wrongly hid an affordable triple."""
    import numpy as np
    from source.lawspace.cognitive_genesis import AtlasGenesisBrain
    rng=np.random.default_rng(885310)
    X=rng.uniform(-0.7,0.7,(450,50))
    y=.4+2.0*np.prod(np.sign(X[:,[0,11,31]]),axis=1)+rng.normal(0,.015,450)
    brain=AtlasGenesisBrain(tmp_path/'research.json',memory_enabled=False)
    born=brain.invent_observational_operator(X[:380],y[:380],
        episode_id='50-continuous-axes',search_budget=32,
        validation_style='CHRONOLOGICAL',min_validation_gain=.04)
    assert born['status']=='FROZEN_RESEARCH_LOCAL_OPERATOR'
    assert born['representation_family']=='CONDITIONAL_THRESHOLD_MOMENT'
    assert born['axis_tuple']==[0,11,31]
    assert born['scientific_law_promotion'] is False


def test_f22_3_random_typed_axis_birth_freeze_reveal_and_external_memory(tmp_path, monkeypatch):
    """Predeclared synthetic worlds, not physical-law attestation.

    Test the existing universal observation/mathematical language circuit with
    more than the former 48-coordinate neural attention ceiling. Targets for
    the last 24 rows are constructed by this evaluator but never passed into
    FROZEN; measurement reveal occurs only after its receipt is committed.
    """
    import numpy as np
    import pytest
    from pathlib import Path
    from source.lawspace.api import LawSpaceAPI
    from source.lawspace.schema import digest_payload

    for seed, p, kind, tranche in (
        (202610160217, 8, 'triple', 60),
    ):
        monkeypatch.setenv('PHI_STATE_DIR', str(tmp_path / str(seed)))
        rng = np.random.default_rng(seed)
        n, horizon = 190, 24
        x = rng.uniform(-.6, .6, (n+horizon, p))
        hidden_axes = tuple(sorted(map(int, rng.choice(p, 3, replace=False))))
        linear_weights = rng.uniform(-.02, .02, p)
        y = .4 + x @ linear_weights
        if kind == 'triple':
            y = y + 2.8 * np.prod(x[:, hidden_axes], axis=1)
        input_channels = {f'u_{j:02d}': {'unit': '1', 'values': x[:n, j].tolist()}
                          for j in range(p)}
        future_channels = {f'u_{j:02d}': {'unit': '1', 'values': x[n:, j].tolist()}
                           for j in range(p)}
        episode = f'F22-3-RANDOM-AXES-{seed}'
        request = {
            'phase': 'FROZEN', 'episode_id': episode,
            'world_id': 'SEALED_SYNTHETIC_CONTROL_NOT_WORLD_ATTESTATION',
            'coordinate_tranche_budget': tranche,
            'coordinate_interaction_arity': 3, 'axis_search_budget': 2,
            'operator_birth_search_budget': 16, 'neural_structure_search_budget': 8,
            'observations': {
                'time': list(range(n)), 'inputs': input_channels,
                'responses': {'response': {'unit': '1', 'values': y[:n].tolist()}},
                'provenance': {'kind': 'SYNTHETIC_BLIND_COMPUTATION', 'seed': seed}},
            'future': {'time': list(range(n, n+horizon)), 'inputs': future_channels}}
        api = LawSpaceAPI(Path(__file__).resolve().parents[1])
        with pytest.raises(ValueError, match='no target outcomes'):
            api.run_universal_observational_cycle({**request, 'future_responses': {'response': y[n:].tolist()}})
        frozen = api.run_universal_observational_cycle(request)
        assert frozen['status'] == 'EXECUTABLE_RESEARCH_PREDICTIONS_FROZEN'
        assert frozen['digest'] == digest_payload({k:v for k,v in frozen.items() if k not in ('digest', 'memory_commit')})
        assert frozen['scientific_promotion'] is False
        assert frozen['independent_blind_claim'] is False
        assert frozen['automatic_empirical_operator_birth']['response']['status'] == 'EMPIRICAL_OPERATOR_REJECTED_BY_HISTORICAL_EVIDENCE'
        predicted = np.asarray(frozen['numeric_predictions']['response']['affine'])
        mse = float(np.mean((predicted - y[n:])**2))
        control = np.linalg.lstsq(np.c_[np.ones(n), x[:n]], y[:n], rcond=None)[0]
        linear_mse = float(np.mean((np.c_[np.ones(horizon), x[n:]] @ control - y[n:])**2))
        if kind == 'triple':
            required = 'atlas:product:' + '|'.join(f'u_{j:02d}' for j in hidden_axes)
            assert required in frozen['causal_representation']['selected']
            assert mse < 1e-16 and linear_mse > .005
        else:
            # The attention organ can retain exploratory nonlinear hypotheses,
            # but the observations require no nonlinear law to make predictions.
            assert mse < 1e-16 and linear_mse < 1e-16
        with pytest.raises(ValueError, match='digest does not match'):
            api.run_universal_observational_cycle({
                'phase': 'REVISED', 'episode_id': episode,
                'frozen_digest': 'TAMPERED',
                'measured_responses': {'response': y[n:].tolist()}})
        revised = api.run_universal_observational_cycle({
            'phase': 'REVISED', 'episode_id': episode,
            'frozen_digest': frozen['digest'],
            'measured_responses': {'response': y[n:].tolist()},
            'measurement_provenance': {'kind': 'SYNTHETIC_SEALED_HOLDOUT_REVEAL'}})
        assert revised['memory_commit']['status'] == 'RESEARCH_EPISODE_EVIDENCE_COMMITTED'
        assert abs(revised['scores']['response']['mse']['affine'] - mse) < 1e-16
        assert revised['scientific_promotion'] is False
        same = api.run_universal_observational_cycle({
            'phase': 'REVISED', 'episode_id': episode, 'frozen_digest': frozen['digest'],
            'measured_responses': {'response': y[n:].tolist()}})
        assert same['memory_commit']['status'] == 'RESEARCH_EPISODE_ALREADY_RECORDED'
        assert same['digest'] == revised['digest']


def test_f226_anonymous_seven_axis_search_uses_training_evidence_not_lexical_prefix(tmp_path):
    """The old seven-axis lexical shell missed late-index essential interactions."""
    from source.lawspace.cognitive_genesis import AtlasGenesisBrain, _evidence_directed_interaction_shells
    rng = np.random.default_rng(20261017)
    X = rng.uniform(-1.0, 1.0, (340, 7))
    y = 1.7 * X[:, 5] * X[:, 6] + 0.02*X[:, 0]
    candidates = list(_evidence_directed_interaction_shells(X[:200], y[:200], 48, 0))
    assert any(tuple(pair) == (5, 6) for pair, order in candidates if order >= 2)
    brain = AtlasGenesisBrain(tmp_path / 'weightless.json', memory_enabled=False)
    frozen = brain.invent_observational_operator(
        X[:270], y[:270], episode_id='ANON-F226',
        search_budget=48, validation_style='CHRONOLOGICAL', min_validation_gain=0.06)
    assert frozen['status'] == 'FROZEN_RESEARCH_LOCAL_OPERATOR'
    assert set(frozen['axis_tuple']) == {5, 6}
    predicted = brain.predict_invented_operator(frozen, X[270:])
    assert np.mean((predicted-y[270:])**2) < 1e-4
    assert frozen['scientific_law_promotion'] is False


def test_f226_existing_ontology_projects_all_law_passports_without_false_validation():
    from source.lawspace.constraint_atlas import (
        ConstraintAtlasOwner, audit_native_law_corpus, reconcile_native_law_corpus_ontology)
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    ontology = ConstraintAtlasOwner(root).compile_quantity_ontology()
    corpus = audit_native_law_corpus(root/'data/passports/known_laws.jsonl')
    old_unknown = corpus['dimension_status_counts'].get('DECLARED_UNKNOWN', 0)
    reconciliation = reconcile_native_law_corpus_ontology(corpus, ontology)
    graph = reconciliation['typed_law_quantity_graph']
    assert graph['passport_count'] == corpus['source_total']
    assert graph['cross_law_junction_kind_count'] > 0
    assert graph['passport_dimensions_newly_validated'] == 0
    assert reconciliation['unknown_dimension_passports'] == old_unknown
    assert all(not row['same_individual_quantity_or_validity_chart_proven']
               for row in graph['canonical_quantity_kind_nodes'])
    assert any(len(row['source_owner_ids']) > 1 for row in graph['canonical_quantity_kind_nodes'])


def test_f226_nonlinear_single_axis_remains_available_with_seven_distractor_channels(tmp_path):
    """The upgraded multi-axis scheduler may not erase an older unary nonlinear skill."""
    from source.lawspace.cognitive_genesis import AtlasGenesisBrain
    rng = np.random.default_rng(20261018)
    X = rng.uniform(-1.0, 1.0, (340, 7))
    y = 1.3 * X[:, 6]**2 + .1 * X[:, 0]
    brain = AtlasGenesisBrain(tmp_path / 'genesis.json', memory_enabled=False)
    frozen = brain.invent_observational_operator(
        X[:260], y[:260], search_budget=48, min_validation_gain=.06,
        validation_style='CHRONOLOGICAL', episode_id='NONLINEAR-RETENTION')
    assert frozen['status']=='FROZEN_RESEARCH_LOCAL_OPERATOR'
    assert frozen['axis_tuple'] == [6]
    pred=brain.predict_invented_operator(frozen, X[260:])
    assert np.mean((pred-y[260:])**2) < 1e-6
    assert frozen['scientific_law_promotion'] is False


def test_f227_historical_axis_equivalence_detects_confounded_channels_without_causal_claim():
    """Two measurements of the same changing signal are not two identifiable causes."""
    from source.lawspace.schema import digest_payload
    rng = np.random.default_rng(22701)
    X = rng.normal(size=(180, 5))
    X[:, 4] = 3 * X[:, 1]
    seen = FunctionLanguageBirthEngine.identify_axis_support_equivalence(X[:130], [1, 2])
    assert seen['status'] == 'OBSERVATIONALLY_UNIDENTIFIABLE_AXIS_SUPPORT'
    assert seen['unidentifiable_selected_axes'] == [1]
    assert seen['measured_design_rank'] == 4
    assert seen['future_targets_inspected'] is False
    assert seen['digest'] == digest_payload({k: v for k, v in seen.items() if k != 'digest'})
    unique = FunctionLanguageBirthEngine.identify_axis_support_equivalence(X[:130], [2, 3])
    assert unique['status'] == 'SELECTED_AXES_DISTINGUISHABLE_ON_HISTORICAL_OBSERVATIONS'
    assert not unique['unidentifiable_selected_axes']


def test_f227_born_operator_retains_prediction_and_reports_identifiability(tmp_path):
    from source.lawspace.cognitive_genesis import AtlasGenesisBrain
    rng = np.random.default_rng(22702)
    X = rng.uniform(-1, 1, (310, 5))
    X[:, 4] = 2 * X[:, 2]
    y = 1.8 * X[:, 2] * X[:, 3] + .05 * X[:, 0]
    brain = AtlasGenesisBrain(tmp_path / 'born.json', memory_enabled=False)
    frozen = brain.invent_observational_operator(
        X[:260], y[:260], search_budget=36, min_validation_gain=.03,
        validation_style='CHRONOLOGICAL', episode_id='F227-CONFOUNDED')
    assert frozen['status'] == 'FROZEN_RESEARCH_LOCAL_OPERATOR'
    assert frozen['axis_support_identifiability']['measured_design_rank'] == 4
    assert frozen['axis_support_identifiability']['measured_design_nullity'] == 1
    assert frozen['physical_axis_identity_established'] is False
    assert all(frozen[k] is False for k in ('test_targets_read','scientific_law_promotion'))
    future = brain.predict_invented_operator(frozen, X[260:])
    assert np.isfinite(future).all()
    tampered = dict(frozen)
    tampered['axis_support_identifiability'] = {}
    import pytest
    with pytest.raises(ValueError,match='changed'):
        brain.predict_invented_operator(tampered, X[260:])


def test_f227_cross_law_composition_is_conditional_and_chart_bound():
    from source.lawspace.constraint_atlas import derive_typed_law_network_consequences
    dimensions = {'F': [1,1,-2,0,0,0,0], 'm':[0,1,0,0,0,0,0],
                  'a':[1,0,-2,0,0,0,0], 'W':[2,1,-2,0,0,0,0],
                  's':[1,0,0,0,0,0,0]}
    sources = [
        {'law_id':'mechanical_response','equation':'F=m*a','chart_id':'same_experiment'},
        {'law_id':'work_by_force','equation':'W=F*s','chart_id':'same_experiment'},
    ]
    discovered = derive_typed_law_network_consequences(laws=sources, axis_dimensions=dimensions)
    assert discovered['status'] == 'CONDITIONAL_CONSEQUENCES_FOUND'
    assert any(x['polynomial_zero'] == 'W - a*m*s' for x in discovered['derived_consequences'])
    assert all(x['new_natural_law_established'] is False for x in discovered['derived_consequences'])
    incompatible = [dict(row) for row in sources]
    incompatible[1]['chart_id'] = 'another_object_and_context'
    withheld = derive_typed_law_network_consequences(laws=incompatible, axis_dimensions=dimensions)
    assert withheld['status'] == 'UNRESOLVED_LAW_NETWORK_FRONTIER'
    assert any(x['reason']=='VALIDITY_CHARTS_NOT_DECLARED_COMPATIBLE'
               for x in withheld['unresolved_interfaces'])


def test_f227_wide_lawspace_identifiability_is_resource_bounded_and_fail_closed():
    rng = np.random.default_rng(22703)
    X = rng.normal(size=(90, 500))
    X[:, 400] = 2 * X[:, 23]
    check = FunctionLanguageBirthEngine.identify_axis_support_equivalence(X, [23, 78])
    assert check['status'] == 'UNRESOLVED_HIGH_DIMENSIONAL_CONDITIONAL_IDENTIFIABILITY'
    assert check['measured_design_rank'] is None
    assert check['measured_design_nullity_lower_bound'] >= 411
    assert check['unidentifiable_selected_axes'] == [23]
    assert check['dense_identifiability_refinement_pending'] is True


def test_f228_identifiability_invents_frozen_discriminating_query_without_future_targets(tmp_path):
    from pathlib import Path
    import pytest
    from source.lawspace.cognitive_genesis import AtlasGenesisBrain
    from source.lawspace.discriminating_experiment import AutomaticDiscriminatingExperimentKernel
    from source.lawspace.api import LawSpaceAPI
    rng = np.random.default_rng(22801)
    X = rng.uniform(-1, 1, (180, 3)); X[:, 1] = X[:, 0]
    y = 1.2 * X[:, 0] ** 2 + .02 * X[:, 2]
    brain = AtlasGenesisBrain(tmp_path/'genesis.json', memory_enabled=False)
    frozen = brain.invent_observational_operator(X, y, search_budget=2,
        min_validation_gain=.001, episode_id='F228-ALIAS-TRAIN')
    assert frozen['status'] == 'FROZEN_RESEARCH_LOCAL_OPERATOR'
    assert frozen['axis_support_identifiability']['status'] == 'OBSERVATIONALLY_UNIDENTIFIABLE_AXIS_SUPPORT'
    root = Path(__file__).resolve().parents[1]
    api = LawSpaceAPI(root)
    points = [[.2, .85, -.1], [-.8, .1, .3], [.1, .1, 0.]]
    freeze = api.design_identifiability_discrimination(
        question='which channel controls response', frozen_operator=frozen,
        historical_inputs=X.tolist(), unlabeled_measurement_points=points,
        source_capability={'class':'OBSERVATIONAL_ARCHIVE','source_id':'CONTROL-F228'},
        cost_budget=1.0)
    assert freeze['status'] == 'DISCRIMINATING_MEASUREMENT_REQUEST_FROZEN'
    assert freeze['historical_identifiability'][0]['status'] == 'OBSERVATIONALLY_UNIDENTIFIABLE_AXIS_SUPPORT'
    assert freeze['frozen_predictions'][0] != freeze['frozen_predictions'][1]
    assert freeze['observed_target_accessed_prefreeze'] is False
    selected = freeze['selected_axis_values']; observed = 1.2*selected[0]**2 + .02*selected[2]
    receipt = api.assess_identifiability_discrimination(
        freeze=freeze, selected_axis_values=selected, observed_value=observed,
        evidence={'source_id':'CONTROL-F228','measurement_id':'CONTROL-M1'})
    assert receipt['candidate_beats_all_baselines'] is True
    assert receipt['frozen_predictions_refitted'] is False
    assert receipt['world_attestation_ready'] is False
    corrupt = dict(freeze); corrupt['frozen_predictions'] = [0., 0.]
    with pytest.raises(ValueError, match='altered'):
        api.assess_identifiability_discrimination(freeze=corrupt,
            selected_axis_values=selected, observed_value=observed,
            evidence={'source_id':'CONTROL-F228','measurement_id':'CONTROL-M1'})
    with pytest.raises(ValueError,match='different measurement'):
        api.assess_identifiability_discrimination(freeze=freeze,
            selected_axis_values=[.1,.1,0.], observed_value=observed,
            evidence={'source_id':'CONTROL-F228','measurement_id':'CONTROL-M1'})
    with pytest.raises(ValueError,match='authorization'):
        api.design_identifiability_discrimination(question='x', frozen_operator=frozen,
            historical_inputs=X.tolist(), unlabeled_measurement_points=points,
            source_capability={'class':'FORWARD_ORACLE','source_id':'BLOCKED'})
    with pytest.raises(ValueError,match='bound'):
        api.design_identifiability_discrimination(question='x', frozen_operator=frozen,
            historical_inputs=np.zeros_like(X).tolist(), unlabeled_measurement_points=points,
            source_capability={'class':'OBSERVATIONAL_ARCHIVE','source_id':'CONTROL-F228'})


def test_f228_no_physically_available_discriminator_fails_closed(tmp_path):
    from pathlib import Path
    from source.lawspace.cognitive_genesis import AtlasGenesisBrain
    from source.lawspace.discriminating_experiment import AutomaticDiscriminatingExperimentKernel
    rng=np.random.default_rng(22802)
    X=rng.uniform(-1,1,(160,3)); X[:,1]=X[:,0]
    y=X[:,0]**2+.015*X[:,2]
    frozen=AtlasGenesisBrain(tmp_path/'genesis.json',memory_enabled=False).invent_observational_operator(
        X,y,search_budget=2,min_validation_gain=.001)
    assert frozen['status']=='FROZEN_RESEARCH_LOCAL_OPERATOR'
    candidate_points=X[120:130].copy()
    result=AutomaticDiscriminatingExperimentKernel(Path(__file__).resolve().parents[1]).design_identifiability_discrimination(
        question='test observational ambiguity',frozen_operator=frozen,historical_inputs=X,
        unlabeled_measurement_points=candidate_points,
        source_capability={'class':'OBSERVATIONAL_ARCHIVE','source_id':'SAME-CHANNELS'})
    assert result['status']=='OBSERVATIONALLY_NON_DISTINCT'
    assert result['selected_axis_values'] is None
    assert result['scientific_law_promoted'] is False


def test_f228_discriminator_entered_from_existing_scientific_owner(tmp_path):
    from pathlib import Path
    from source.lawspace.cognitive_genesis import AtlasGenesisBrain
    from source.lawspace.research_cycle import ScientificResearchCycleOwner
    rng=np.random.default_rng(22803);X=rng.uniform(-1,1,(170,3));X[:,1]=X[:,0]
    y=X[:,0]**2+.01*X[:,2]
    frozen=AtlasGenesisBrain(tmp_path/'brain.json',memory_enabled=False).invent_observational_operator(
        X,y,search_budget=2,min_validation_gain=.001)
    assert frozen['status']=='FROZEN_RESEARCH_LOCAL_OPERATOR'
    root=Path(__file__).resolve().parents[1]
    from source.lawspace.runtime import LawSpaceRuntime
    cycle=ScientificResearchCycleOwner(LawSpaceRuntime(root))
    result=cycle.run_universal_observational_cycle({
        'phase':'IDENTIFIABILITY_DISCRIMINATION', 'episode_id':'F228-CYCLE',
        'frozen_operator':frozen,'historical_inputs':X.tolist(),
        'unlabeled_measurement_points':[[.1,.8,0.],[.8,.1,.1]],
        'source_capability':{'class':'OBSERVATIONAL_ARCHIVE','source_id':'CONTROL-F228'}})
    assert result['status']=='DISCRIMINATING_MEASUREMENT_REQUEST_FROZEN'
    assert result['measurement_performed'] is False


def test_f229_real_archival_discrimination_is_bound_to_original_measurement_bytes():
    """No new scientific simulator: freeze Genesis operators and read actual DLR rows after selection."""
    import copy
    import hashlib
    import json
    from pathlib import Path
    import pytest
    import numpy as np
    from source.lawspace.api import LawSpaceAPI
    from source.lawspace.cognitive_genesis import AtlasGenesisBrain

    root = Path(__file__).resolve().parents[1]
    archive = root / 'data/external/aeronautics/dlr_olaf_gla_2024_digitized.json'
    measured = json.loads(archive.read_bytes())['figure22_23_continuous_9hz']
    X = np.column_stack([measured[k] for k in ('time_s','flap4_command_deg','flap5_command_deg')])
    y = np.array(measured['wrbm_gla_nm'], dtype=float)
    train = np.arange(len(y)) % 5 != 0
    row_indices = np.flatnonzero(~train).tolist()
    brain = AtlasGenesisBrain(root/'data/runtime/unused_f229.json', memory_enabled=False)
    operators = [brain.invent_observational_operator(
        X[train], y[train], search_budget=b, min_validation_gain=.005,
        episode_id=f'DLR-ARCHIVE-{b}') for b in (8, 24)]
    assert all(row['status'] == 'FROZEN_RESEARCH_LOCAL_OPERATOR' for row in operators)
    archive_sha = hashlib.sha256(archive.read_bytes()).hexdigest()
    cap = {'class': 'OBSERVATIONAL_ARCHIVE', 'source_id': 'DLR-2024-IFASD-FIG22-23',
           'archive_sha256': archive_sha,
           'archive_relative_path': 'aeronautics/dlr_olaf_gla_2024_digitized.json',
           'archive_section': 'figure22_23_continuous_9hz',
           'archive_feature_columns': ['time_s','flap4_command_deg','flap5_command_deg'],
           'archive_response_column': 'wrbm_gla_nm',
           'archive_pool_row_indices': row_indices}
    from source.lawspace.discriminating_experiment import AutomaticDiscriminatingExperimentKernel
    kernel = AutomaticDiscriminatingExperimentKernel(root)
    freeze = kernel.design_observational_discrimination(
        question='Which frozen prediction reproduces the held-out public physical measurement?',
        candidate_operator=operators[1], competing_operators=[operators[0]],
        unlabeled_measurement_points=X[row_indices].tolist(), source_capability=cap)
    assert freeze['status'] == 'DISCRIMINATING_MEASUREMENT_REQUEST_FROZEN'
    assert freeze['observed_target_accessed_prefreeze'] is False
    api = LawSpaceAPI(root)
    receipt = api.execute_archival_identifiability_discrimination(freeze=freeze)
    assert receipt['archive_evidence_verified'] is True
    assert receipt['evidence']['source_file_sha256'] == archive_sha
    assert receipt['observed_value'] == y[row_indices[freeze['selected_index']]]
    assert receipt['frozen_predictions_refitted'] is False
    assert receipt['world_attestation_ready'] is False
    assert receipt['independent_facility_transfer_confirmed'] is False
    assert receipt['new_prospective_measurement_performed'] is False
    assert len(receipt['absolute_errors']) == 2
    changed = copy.deepcopy(freeze); changed['selected_index'] += 1
    with pytest.raises(ValueError, match='altered'):
        api.execute_archival_identifiability_discrimination(freeze=changed)
    incorrect_sha = dict(cap, archive_sha256='0'*64)
    bad_sha_freeze = kernel.design_observational_discrimination(
        question='Wrong hash must fail after freeze',
        candidate_operator=operators[1], competing_operators=[operators[0]],
        unlabeled_measurement_points=X[row_indices].tolist(), source_capability=incorrect_sha)
    with pytest.raises(ValueError, match='bytes changed'):
        api.execute_archival_identifiability_discrimination(freeze=bad_sha_freeze)
    changed_pool = dict(cap, archive_pool_row_indices=list(reversed(row_indices)))
    swapped_freeze = kernel.design_observational_discrimination(
        question='Wrong row binding must fail after freeze',
        candidate_operator=operators[1], competing_operators=[operators[0]],
        unlabeled_measurement_points=X[row_indices].tolist(), source_capability=changed_pool)
    with pytest.raises(ValueError, match='input pool differs'):
        api.execute_archival_identifiability_discrimination(freeze=swapped_freeze)
    forbidden = dict(cap, archive_relative_path='../other.json')
    forbidden_freeze = kernel.design_observational_discrimination(
        question='Traversal must fail', candidate_operator=operators[1],
        competing_operators=[operators[0]], unlabeled_measurement_points=X[row_indices].tolist(),
        source_capability=forbidden)
    with pytest.raises(ValueError, match='outside permitted external root'):
        api.execute_archival_identifiability_discrimination(freeze=forbidden_freeze)


def test_f229_external_world_attestation_does_not_appear_from_local_archive():
    import json
    from pathlib import Path
    from source.lawspace.discriminating_experiment_autopilot import DiscriminatingExperimentAutopilotOwner
    root = Path(__file__).resolve().parents[1]
    registry = json.loads((root/'data/world_trust/attestors.json').read_text())
    assert registry['attestors'] == []
    assert registry['private_key_policy']['external_signer_required'] is True
    assert registry['empty_registry_semantics']['world_attestation_ready'] is False
    assert callable(DiscriminatingExperimentAutopilotOwner.execute_world_learning_cycle)


def test_residual_composition_discovers_unpaired_nonlinear_carrier_without_named_law():
    from source.lawspace.api import LawSpaceAPI
    rng=np.random.default_rng(4201)
    X=rng.uniform(-.6,.6,(240,3))
    X[:,2]=rng.uniform(.8,2,(240,))
    target=3.0*np.sin(X[:,0])*X[:,2] + .5*np.abs(X[:,1])*X[:,1]
    train=np.arange(240)%4!=0
    api=LawSpaceAPI(__import__('pathlib').Path(__file__).resolve().parents[1])
    out=api.discover_residual_function_composition(
        coordinates=X,residuals=target,calibration_mask=train,dimensionless_axes=[0],
        baseline_digest="calibration-baseline-digest",max_terms=6,empirical_diagnostic_mode=True)
    assert out['status']=='FROZEN_RESEARCH_LOCAL_COMPOSITION'
    corrected=api.predict_residual_function_composition(receipt=out, coordinates=X,
                        baseline_digest="calibration-baseline-digest")
    assert np.sqrt(np.mean((corrected[~train]-target[~train])**2)) < .14
    assert out['claim_boundary']['physical_law_discovered'] is False
    assert 'sin' in [r[1] for r in out['primitive_signatures']]
    try:
        api.predict_residual_function_composition(receipt=out,coordinates=X,baseline_digest='another-baseline-digest')
        assert False, 'missing baseline binding rejection'
    except ValueError: pass


def test_residual_composition_rejects_no_signal_and_dimensionless_misuse():
    from source.lawspace.mathematical_invention import FunctionLanguageBirthEngine
    rng=np.random.default_rng(153)
    X=rng.normal(size=(160,2)); train=np.arange(len(X))%5!=0
    owner=FunctionLanguageBirthEngine()
    res=owner.discover_residual_composition(coordinates=X,residuals=np.zeros(len(X)),
        calibration_mask=train, dimensionless_axes=[],baseline_digest="zero-residual-baseline",empirical_diagnostic_mode=True)
    assert res['status']=='UNRESOLVED_NO_AUDIT_GAIN'
    try:
        owner.discover_residual_composition(coordinates=X,residuals=np.zeros(len(X)),
            calibration_mask=train,dimensionless_axes=[3],baseline_digest="zero-residual-baseline",empirical_diagnostic_mode=True)
        assert False, 'invalid unit axis accepted'
    except ValueError: pass
