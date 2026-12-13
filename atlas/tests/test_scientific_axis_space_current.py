import numpy as np
from pathlib import Path
from source.lawspace.scientific_axis_space import AtlasLawSpaceSearchOwner, ScientificAxisSpaceOwner

ZERO=(0,0,0,0,0)

def _spec(dim,*tags,**extra):
    return {"dimension":tuple(dim),"quantity_kind":"test_quantity","tags":list(tags),**extra}

def _assert_exact(names, X, y, target, specs):
    from unittest.mock import patch
    def forbidden(*a, **kw):
        raise AssertionError('fitting used by exact discovery')
    owner=AtlasLawSpaceSearchOwner()
    kwargs=dict(variable_names=names, values=X, target_name=target, quantity_specs=specs,
                hypothesis_budget=32)
    with patch.object(np.linalg,'lstsq',forbidden), patch.object(np.linalg,'pinv',forbidden), patch.object(np,'polyfit',forbidden):
        r=owner.discover(**kwargs,target_values=y)
        changed=owner.discover(**kwargs,target_values=np.asarray(y)[::-1])
    assert r['status']=='EXACT_SYMBOLIC_MODEL_REQUIRED_NOT_A_FITTED_LAW'
    assert not r['model_fit_performed'] and r['selected_relation'] is None
    assert not r['hypotheses_ranked_or_selected_by_observations']
    assert not r['target_expression_visible'] and not r['known_law_catalog_used']
    assert not r['claim_boundary']['scientific_law_established']
    assert r['structural_hypothesis_frontier']==changed['structural_hypothesis_frontier']
    assert r['expression_hypothesis_frontier']==changed['expression_hypothesis_frontier']
    assert r['structural_hypothesis_frontier']['next_address']==32
    assert r['expression_hypothesis_frontier']['next_address']==32
    return r


def test_scientific_axis_contract_is_atlas_native_not_symbolic_regression():
    c = AtlasLawSpaceSearchOwner().contract()
    assert c['expression_tree_is_primary_search_space'] is False
    assert c['target_expression_visible'] is False
    assert c['known_law_catalog_required'] is False
    assert c['fixed_global_axis_ceiling'] is None
    assert c['benchmark_variable_dictionary_in_owner'] is False
    legacy=ScientificAxisSpaceOwner().contract()
    assert legacy['compatibility_adapter'] is True
    assert legacy['authoritative_owner']=='ATLAS-LAW-SPACE-SEARCH/1.0.1'


def test_gaussian_state_scaling_birth():
    rng=np.random.default_rng(1); theta=rng.uniform(-3,3,160); sigma=rng.uniform(.5,2,160)
    X=np.column_stack([theta,sigma]); y=np.exp(-0.5*(theta/sigma)**2)/(np.sqrt(2*np.pi)*sigma)
    specs={'theta':_spec(ZERO,'periodic_angle'),'sigma':_spec(ZERO),'prob':_spec(ZERO)}
    r=_assert_exact(('theta','sigma'),X,y,'prob',specs)
    assert r['expression_hypothesis_frontier']['candidates']
    assert r['next_obligation']=='EXACT_SYMBOLIC_LAW_AND_IDENTITY_CERTIFICATE'


def test_relativistic_spacetime_axis_birth():
    rng=np.random.default_rng(2); x=rng.uniform(.2,3,160); c=np.full(160,3.0); u=rng.uniform(.1,2.0,160); t=rng.uniform(.2,3,160)
    X=np.column_stack([x,c,u,t]); y=(t-u*x/c**2)/np.sqrt(1-u**2/c**2)
    specs={'x':_spec((1,0,0,0,0),'position_scalar'),'c':_spec((1,-1,0,0,0),'velocity','invariant_speed'),'u':_spec((1,-1,0,0,0),'velocity'),'t':_spec((0,1,0,0,0),'time'),'t1':_spec((0,1,0,0,0),'time')}
    r=_assert_exact(('x','c','u','t'),X,y,'t1',specs)
    # Semantic tags cannot introduce a hidden named coordinate or select a law.
    stripped={k:{'dimension':v['dimension']} for k,v in specs.items()}
    anonymous=_assert_exact(('x','c','u','t'),X,y,'t1',stripped)
    assert anonymous['structural_hypothesis_frontier']==r['structural_hypothesis_frontier']
    assert anonymous['expression_hypothesis_frontier']==r['expression_hypothesis_frontier']


def test_orientational_thermal_additive_short_circuit():
    rng=np.random.default_rng(3); n0=rng.uniform(.5,2,160); kb=np.full(160,1.2); T=rng.uniform(1,4,160); th=rng.uniform(-2,2,160); pd=rng.uniform(.2,1,160); Ef=rng.uniform(.2,1,160)
    X=np.column_stack([n0,kb,T,th,pd,Ef]); y=n0*(1+pd*Ef*np.cos(th)/(kb*T))
    specs={
      'n_0':_spec(ZERO,'state_density'),'kb':_spec((2,-2,1,-1,0),'boltzmann_constant'),'T':_spec((0,0,0,1,0),'temperature'),
      'theta':_spec(ZERO,'periodic_angle'),'p_d':_spec((3,-2,1,0,-1),'dipole_moment'),'Ef':_spec((-1,0,0,0,1),'electric_field'),'n':_spec(ZERO),
    }
    r=_assert_exact(('n_0','kb','T','theta','p_d','Ef'),X,y,'n',specs)
    assert r['dimensional_qualification']['exact_arithmetic']
    assert r['canonical_axis_bindings']==[]


def test_evidence_born_rational_response():
    rng=np.random.default_rng(4); n=rng.uniform(.1,1,160); a=rng.uniform(.1,1,160); X=np.column_stack([n,a]); y=1+n*a/(1-n*a/3)
    specs={'n':_spec(ZERO),'alpha':_spec(ZERO),'theta':_spec(ZERO,'periodic_angle')}
    r=_assert_exact(('n','alpha'),X,y,'theta',specs)
    assert r['structural_hypothesis_frontier']['candidates']
    assert r['relation_hypothesis'] is None


def test_reusable_scientific_coordinates_live_in_canonical_atlas_registry():
    from source.lawspace.domains import DOMAIN_REGISTRIES
    physics=DOMAIN_REGISTRIES['physics']
    required={
        'state_difference_coordinate','typed_additive_coordinate','dimensionless_ratio_coordinate',
        'euclidean_distance_coordinate','euclidean_norm_coordinate','dot_product_coordinate',
        'thermal_energy_coordinate','phase_action_coordinate','quantum_action_phase_coordinate',
        'coherent_superposition_intensity_coordinate','relativistic_beta_coordinate',
        'relativistic_pair_coupling_coordinate','relativistic_spacetime_coordinate',
        'periodic_response_coordinate','evidence_born_response_coordinate',
    }
    assert required <= set(physics.axes)


def test_public_api_exposes_authoritative_atlas_law_space_and_compat_adapter_only():
    from source.lawspace.api import LawSpaceAPI
    api=LawSpaceAPI(Path(__file__).resolve().parents[1])
    assert {'get_atlas_law_space_search_contract','search_atlas_law_space'} <= set(api.READ_TOOLS)
    current=api.get_atlas_law_space_search_contract()
    legacy=api.get_scientific_axis_space_contract()
    assert current['owner_id']=='ATLAS-LAW-SPACE-SEARCH/1.0.1'
    assert current['axis_persistence_policy'].startswith('CANONICAL_AXES_ARE_APPEND_ONLY')
    assert legacy['compatibility_adapter'] is True
    assert legacy['authoritative_owner']==current['owner_id']


def test_core_convergence_exact_kernel_uses_canonical_seven_dimensional_basis():
    from source.lawspace.scientific_axis_space import AtlasLawSpaceSearchOwner
    rng=np.random.default_rng(21)
    x=rng.uniform(.5,2.0,120)
    current=rng.uniform(.2,1.7,120)
    amount=rng.uniform(.4,1.4,120)
    X=np.column_stack([x,current,amount])
    y=x.copy()
    specs={
        'x':_spec((1,0,0,0,0,0,0)),
        'current':_spec((0,0,0,1,0,0,0)),
        'amount':_spec((0,0,0,0,0,1,0)),
        'target':_spec((1,0,0,0,0,0,0)),
    }
    r=AtlasLawSpaceSearchOwner().discover(variable_names=('x','current','amount'),values=X,target_values=y,target_name='target',quantity_specs=specs)
    q=r['dimensional_qualification']
    assert q['canonical_basis']==['L','M','T','I','Theta','N','J']
    assert q['exact_arithmetic'] is True
    assert q['legacy_dimension_padding_used'] is False
    assert q['relation_kernel_with_target']['rank']==3
    assert q['relation_kernel_with_target']['nullity']==1
    assert q['relation_kernel_with_target']['groups']==[{'x': -1, 'target': 1}]


def test_legacy_five_dimensional_descriptor_is_boundary_compatibility_only():
    rng=np.random.default_rng(22); x=rng.uniform(.4,2.0,100); y=2*x
    specs={'x':_spec((1,0,0,0,0)),'y':_spec((1,0,0,0,0))}
    r=AtlasLawSpaceSearchOwner().discover(variable_names=('x',),values=x[:,None],target_values=y,target_name='y',quantity_specs=specs)
    assert r['dimensional_qualification']['legacy_dimension_padding_used'] is True
    assert r['dimensional_qualification']['canonical_basis']==['L','M','T','I','Theta','N','J']
    assert AtlasLawSpaceSearchOwner().contract()['dimension_authority']=='EXACT_RATIONAL_7D_KERNEL_VIA_PHI_COMPILER_OWNER'


def test_local_law_space_execution_budgets_are_shells_not_scientific_ceilings():
    contract = AtlasLawSpaceSearchOwner().contract()['fair_local_search_shell']
    assert contract['shell_zero_preserves_15_13_behavior'] is False
    assert contract['observations_do_not_generate_coefficients_or_rank_hypotheses'] is True
    assert contract['fixed_maximum_shell'] is None
    assert contract['feature_caps_are_per_shell_execution_budgets'] is True
    assert contract['support_order_grows_without_fixed_ceiling'] is True
    assert contract['exponent_order_grows_without_fixed_ceiling'] is True
    assert contract['sparse_term_budget_grows_without_fixed_ceiling'] is True


def test_conservation_invariant_canonicalization_uses_composition_not_constancy_alone():
    from source.lawspace.scientific_axis_space import canonicalize_conserved_invariant
    specific = [
        {'coefficient':'1','powers':{'g':1,'h':1}},
        {'coefficient':'0.5','powers':{'v':2}},
    ]
    blocked=canonicalize_conserved_invariant(specific)
    assert blocked['status']=='CANONICALIZATION_BLOCKED_COMPOSITION_LAW_REQUIRED'
    r=canonicalize_conserved_invariant(
        specific,
        trajectory_constant_factors=('m',),
        extensive_carrier_powers={'m':1},
        normalization_anchor=0,
    )
    assert r['status']=='CANONICAL_ADDITIVE_EXTENSIVE_INVARIANT'
    assert r['canonical_terms']==[
        {'coefficient':{'numerator':1,'denominator':1},'powers':{'g':1,'h':1,'m':1}},
        {'coefficient':{'numerator':1,'denominator':2},'powers':{'m':1,'v':2}},
    ]
    assert r['claim_boundary']['constancy_alone_selects_canonical_form'] is False


def test_law_space_blind_formula_and_family_withheld_experiment_current():
    # Same examiner's control corpus; the historical fit-score benchmark is not
    # a qualification of exact science. Test frozen structure under a changed
    # target and a different input sample, without selecting a hidden answer.
    from evaluation.law_space_blind_recovery_experiment import build_cases, _family_case
    cases=build_cases()
    assert len(cases)==14
    for i,case in enumerate(cases):
        X,y=case.make(np.random.default_rng(20261003+i),16,False)
        a=_assert_exact(case.variable_names,X,y,case.target_name,case.quantity_specs)
        X2,y2=case.make(np.random.default_rng(20261099+i),17,True)
        b=_assert_exact(case.variable_names,X2,y2,case.target_name,case.quantity_specs)
        assert a['structural_hypothesis_frontier']==b['structural_hypothesis_frontier']
        assert a['expression_hypothesis_frontier']==b['expression_hypothesis_frontier']
    reports=[]
    for family,domain in [('LINEAR','transport'),('INVERSE_SQUARE','radiative'),('EXPONENTIAL','attenuation')]:
        x,y=_family_case(np.random.default_rng(77),family,domain,n=16)
        reports.append(_assert_exact(('x',),x[:,None],y,'y',{'x':_spec(ZERO),'y':_spec(ZERO)}))
    assert all(r['structural_hypothesis_frontier']==reports[0]['structural_hypothesis_frontier'] for r in reports)


def test_cross_domain_navigation_discovers_interaction_without_axis_formula_hint():
    from source.lawspace.scientific_axis_space import navigate_interdisciplinary_research_space
    rng = np.random.default_rng(709)
    n=210
    x=rng.normal(size=n); z=rng.normal(size=n); old=rng.normal(size=n)
    y=.5*old+1.8*x*z+.04*rng.normal(size=n)
    receipt=navigate_interdisciplinary_research_space(
        training_response=y, incumbent_axes={'previous':old},
        available_axes={'unlabeled_one':x, 'unlabeled_two':z},
        axis_domains={'unlabeled_one':'physics','unlabeled_two':'biology'},
    )
    assert receipt['status']=='TRAIN_ONLY_RESEARCH_COURSE_PROPOSED'
    assert receipt['best_supported_candidate_id'].startswith('CROSS::')
    assert receipt['candidate_assessments'][0]['mean_forward_relative_mse_gain']>.9
    assert receipt['new_law_established'] is False
    assert receipt['independent_future_responses_used'] is False
    assert receipt['deferred_regions_are_false'] is False


def test_interdisciplinary_navigation_null_controls_and_deferred_frontier():
    from source.lawspace.scientific_axis_space import navigate_interdisciplinary_research_space
    rng=np.random.default_rng(710);n=180
    x=rng.normal(size=n);z=rng.normal(size=n);old=rng.normal(size=n)
    y=3*old
    features={'x':x,'z':z,**{f'deferred_{i}':rng.normal(size=n) for i in range(15)}}
    domains={key:('physics' if key=='x' else 'biology') for key in features}
    r=navigate_interdisciplinary_research_space(
        training_response=y, incumbent_axes={'old':old}, available_axes=features,
        axis_domains=domains, pulse_axis_budget=3,pulse_bridge_budget=1,
    )
    assert len(r['deferred_axis_ids'])==14
    assert not any(c['evidence_state']=='POSITIVE_TRAIN_ONLY' for c in r['candidate_assessments'])
    assert r['new_law_established'] is False
    assert r['best_supported_candidate_id'] is None


def test_navigation_early_prefix_prevents_holdout_from_changing_region():
    from source.lawspace.scientific_axis_space import navigate_interdisciplinary_research_space
    rng=np.random.default_rng(711);n=120
    x=rng.normal(size=n);z=rng.normal(size=n);m=rng.normal(size=n)
    y=x*z+.2*m
    inputs=dict(incumbent_axes={'m':m}, available_axes={'x':x,'z':z,'other':rng.normal(size=n)},
                axis_domains={'x':'physics','z':'biology','other':'chemistry'},
                pulse_axis_budget=2,pulse_bridge_budget=1)
    a=navigate_interdisciplinary_research_space(training_response=y,**inputs)
    altered=y.copy();altered[-15:]=1e6*rng.normal(size=15)
    b=navigate_interdisciplinary_research_space(training_response=altered,**inputs)
    assert a['evaluated_axis_ids']==b['evaluated_axis_ids']
    assert a['deferred_axis_ids']==b['deferred_axis_ids']
    assert a['candidate_assessments'][0]['candidate_id']!=None


def test_navigation_refuses_future_leak_and_is_public_api():
    from source.lawspace.api import LawSpaceAPI
    import pytest
    root=Path(__file__).resolve().parents[1]
    api=LawSpaceAPI(root)
    assert 'plan_interdisciplinary_research_course' in api.READ_TOOLS
    rng=np.random.default_rng(712); n=90
    x=rng.normal(size=n)
    request={'training_response':x, 'incumbent_axes':{},'available_axes':{'axis':x},
             'axis_domains':{'axis':'metrology'}}
    r=api.plan_interdisciplinary_research_course(request)
    assert r['digest'] and r['scientific_promotion'] is False
    with pytest.raises(ValueError,match='future'):
        api.plan_interdisciplinary_research_course({**request,'future_responses':[999]})


def test_navigation_preserves_nonlinear_gap_as_operator_birth_request():
    from source.lawspace.scientific_axis_space import navigate_interdisciplinary_research_space
    rng=np.random.default_rng(713);n=210
    X=rng.normal(size=(n,40));old=rng.normal(size=n)
    y=.2*old+1.8*(X[:,30]**2)+.12*rng.normal(size=n)
    axes={f'a{j}':X[:,j] for j in range(40)}
    domains={a:['physics','biology','chemistry'][j%3] for j,a in enumerate(axes)}
    r=navigate_interdisciplinary_research_space(
        training_response=y,incumbent_axes={'old':old},available_axes=axes,
        axis_domains=domains,pulse_axis_budget=10,pulse_bridge_budget=4)
    assert 'a30' in r['evaluated_axis_ids']
    assert 'a30' in r['nonlinear_unresolved_axis_ids']
    assert r['nonlinear_operator_birth_required'] is True
    assert r['next_action']=='REQUEST_EXISTING_OPERATOR_LANGUAGE_BIRTH_IN_LOCAL_REGION'
    assert r['new_law_established'] is False


def test_unmeasured_cross_science_gap_is_research_question_not_law():
    from source.lawspace.scientific_axis_space import map_unmeasured_interdisciplinary_gaps
    kwargs=dict(axis_domains={'water':'hydrology','ion':'chemistry','root':'biology','surface':'materials'},
                grounded_relations=[
                    {'axis_a':'water','axis_b':'ion','evidence_digest':'a'*64},
                    {'axis_a':'ion','axis_b':'root','evidence_digest':'b'*64},
                    {'axis_a':'ion','axis_b':'surface','evidence_digest':'c'*64},
                ],pulse_budget=1)
    r=map_unmeasured_interdisciplinary_gaps(**kwargs)
    assert r['candidate_count']==3
    assert r['evaluated_candidates'][0]['numerical_gain_estimate'] is None
    assert r['evaluated_candidates'][0]['measured_joint_response'] is False
    assert len(r['deferred_candidate_ids'])==2
    assert r['new_scientific_law_established'] is False
    observed=map_unmeasured_interdisciplinary_gaps(**{**kwargs,'known_joint_observations':[('water','root')]})
    assert observed['candidate_count']==2
    assert map_unmeasured_interdisciplinary_gaps(axis_domains=kwargs['axis_domains'],grounded_relations=[])['status']=='NO_GROUNDED_CROSS_DOMAIN_PATH'


def test_unmeasured_gap_rejects_missing_evidence_and_withheld_answers():
    import pytest
    from source.lawspace.api import LawSpaceAPI
    api=LawSpaceAPI(Path(__file__).resolve().parents[1])
    with pytest.raises(ValueError, match='provenance digest'):
        api.plan_unmeasured_interdisciplinary_frontier({
            'axis_domains':{'a':'physics','b':'biology'},
            'grounded_relations':[{'axis_a':'a','axis_b':'b'}],
        })
    with pytest.raises(ValueError,match='withheld'):
        api.plan_unmeasured_interdisciplinary_frontier({'axis_domains':{},'grounded_relations':[],'future_responses':[5]})


def test_practical_benefit_is_not_inferred_from_predictive_score():
    from source.lawspace.scientific_axis_space import assess_research_practical_impact
    r=assess_research_practical_impact(application_goal='Drinkable water',performance_metrics=[
        {'metric_id':'forecast_mse','better':'lower','baseline':1.0,'candidate':0.1,
         'uncertainty':0.01,'role':'benefit','evidence_scope':'SYNTHETIC_SOFTWARE_CONTROL',
         'evidence_digest':'a'*64}
    ])
    assert r['status']=='PRACTICAL_APPLICATION_EVIDENCE_PENDING'
    assert r['metric_assessments'][0]['improvement'] is None
    assert r['independent_deployment_validation_established'] is False


def test_practical_navigation_preserves_safety_cost_and_uncertainty():
    from source.lawspace.scientific_axis_space import assess_research_practical_impact
    kwargs={'application_goal':'Water output at bounded energy',
            'performance_metrics':[
                {'metric_id':'liters','better':'higher','baseline':10,'candidate':12,
                 'uncertainty':0.3,'role':'benefit','unit':'L','evidence_digest':'c'*64,
                 'evidence_scope':'OBSERVED_RESEARCH_LOCAL'},
                {'metric_id':'cost','better':'lower','baseline':3,'candidate':4,
                 'uncertainty':0.1,'role':'cost','unit':'USD','evidence_digest':'d'*64,
                 'evidence_scope':'OBSERVED_RESEARCH_LOCAL'}],
            'deployment_constraints':[{'metric_id':'cost','minimum_conservative_improvement':0}]}
    r=assess_research_practical_impact(**kwargs)
    assert r['status']=='PRACTICAL_APPLICATION_EVIDENCE_PENDING'
    assert 'cost:CONSTRAINT_NOT_MET' in r['unresolved_obligations']
    fixed={**kwargs,'performance_metrics':[kwargs['performance_metrics'][0],
         {**kwargs['performance_metrics'][1],'candidate':2}]}
    good=assess_research_practical_impact(**fixed)
    assert good['status']=='PRELIMINARY_PRACTICAL_RESEARCH_CANDIDATE'
    assert good['independent_deployment_validation_established'] is False


def test_general_native_method_birth_without_solution_hint():
    from source.lawspace.api import LawSpaceAPI
    import pytest
    api=LawSpaceAPI(Path(__file__).resolve().parents[1])
    rng=np.random.default_rng(1901)
    X=rng.normal(size=(180,3))
    y=np.where(X[:,0]>0, 1+X[:,1], -1-X[:,1])+0.02*rng.normal(size=len(X))
    request={'training_inputs':X.tolist(),'training_response':y.tolist(),
             'axis_ids':['a','b','c'],'episode_id':'METHOD-BIRTH-BLIND-UNIT',
             'search_budget':12,'depth_budget':2}
    r=api.invent_research_computation_method(request)
    assert r['status']=='FROZEN_EMPIRICAL_SEMANTICS'
    assert r['algorithm_structure_born_from_observations'] is True
    assert r['scientific_law_promotion'] is False
    assert r['global_mathematical_novelty_claim'] is False
    assert r['validation_design']=='CHRONOLOGICAL'
    assert len(r['folds'])==3
    with pytest.raises(ValueError,match='withheld'):
        api.invent_research_computation_method({**request,'target_formula':'if a>0 then ...'})


def test_integrated_captain_routes_existing_organs_and_preserves_old_api():
    from source.lawspace.api import LawSpaceAPI
    api=LawSpaceAPI(Path(__file__).resolve().parents[1])
    r=api.plan_interdisciplinary_research_course({
        'unmeasured_frontier':{'axis_domains':{'A':'physics','B':'chemistry','C':'biology'},
            'grounded_relations':[{'axis_a':'A','axis_b':'B','evidence_digest':'e'*64},
                                  {'axis_a':'B','axis_b':'C','evidence_digest':'f'*64}]},
        'practical_application':{'application_goal':'Public benefit', 'performance_metrics':[]},
    })
    assert r['next_action']=='DESIGN_INDEPENDENT_CROSS_DOMAIN_MEASUREMENT'
    assert r['measured_navigation'] is None
    assert r['unmeasured_frontier']['candidate_count']==1
    assert r['new_law_established'] is False
    assert r['all_older_hypotheses_retained'] is True
    assert all(tool in api.READ_TOOLS for tool in
        ('plan_unmeasured_interdisciplinary_frontier','assess_research_application',
         'invent_research_computation_method'))


def test_research_compass_autonomously_routes_math_method_only_when_residual_requires_it():
    from source.lawspace.api import LawSpaceAPI
    api=LawSpaceAPI(Path(__file__).resolve().parents[1])
    rng=np.random.default_rng(313);n=180
    x=rng.normal(size=n);z=rng.normal(size=n);old=rng.normal(size=n)
    y=.1*old+2*x*x+0.01*rng.normal(size=n)
    request={'training_response':y,'incumbent_axes':{'old':old},
             'available_axes':{'x':x,'z':z},'axis_domains':{'x':'physics','z':'chemistry'},
             'pulse_axis_budget':2,'pulse_bridge_budget':1,
             'method_observations':{'training_inputs':np.column_stack([x,z,old]).tolist(),
                 'training_response':y.tolist(),'episode_id':'SELF-SELECT-BIRTH',
                 'axis_ids':['x','z','old'],'search_budget':8,'depth_budget':2}}
    r=api.plan_interdisciplinary_research_course(request)
    assert r['measured_navigation']['nonlinear_operator_birth_required'] is True
    assert r['computation_birth_triggered_by_nonlinear_evidence'] is True
    assert r['computation_method_birth']['status']=='FROZEN_EMPIRICAL_SEMANTICS'
    assert r['computation_method_birth']['independent_WORLD_attestation'] is False
    # A perfectly explained model has no justification for spending this birth
    # pulse; retain the data for the next epoch instead of inventing a solution.
    plain={**request,'training_response':old}
    other=api.plan_interdisciplinary_research_course(plain)
    assert other['computation_method_birth'] is None
    assert other['unused_method_observations_are_deferred'] is True


def test_atlas_captain_traverses_real_persistent_junction_frontier_in_slices():
    from source.lawspace.api import LawSpaceAPI
    api=LawSpaceAPI(Path(__file__).resolve().parents[1])
    r=api.plan_interdisciplinary_research_course({'registered_theory_junction_frontier':{'pair_rank_start':0,'step_budget':2}})
    assert r['registered_theory_junction_frontier']['schema']=='phi-theory-junction-frontier/v1'
    assert r['registered_theory_junction_frontier']['materialized_junction_count'] <= 2
    assert r['native_frontier_next_rank']==2
    assert r['next_action']=='ADVANCE_ATLAS_NATIVE_UNRESOLVED_THEORY_JUNCTION_FRONTIER'
    assert r['new_law_established'] is False
    assert not any(x['claim_boundary']['junction_residual_is_new_law'] for x in r['registered_theory_junction_frontier']['junctions'])


def test_grouped_transfer_detects_training_world_dependence_without_heldout_answers():
    import numpy as np
    from source.lawspace.scientific_axis_space import grouped_forward_axis_evidence
    rng=np.random.default_rng(38771)
    n=72
    t=rng.normal(size=n)
    x=rng.normal(size=n)
    groups=[f'world_{i//24}' for i in range(n)]
    # One local source relation reverses in a different observed training world.
    y=.5*t+np.where(np.arange(n)<48,1.,-1.)*x+rng.normal(0,.03,n)
    r=grouped_forward_axis_evidence(y,{'incumbent':t},{'candidate':x},groups)
    e=r['candidate_assessments']['candidate']
    assert e['groups_evaluated']==3
    assert e['status']=='REGIME_DEPENDENT_TRANSFER_MISSING_COORDINATE'
    assert e['future_worlds_read'] is False
    assert r['scientific_promotion'] is False


def test_grouped_transfer_does_not_change_legacy_navigation_without_groups():
    import numpy as np
    from source.lawspace.scientific_axis_space import navigate_interdisciplinary_research_space
    r=np.random.default_rng(389)
    n=90
    data=dict(training_response=r.normal(size=n), incumbent_axes={'a':r.normal(size=n)},
              available_axes={'b':r.normal(size=n)},axis_domains={'b':['synthetic']})
    legacy=navigate_interdisciplinary_research_space(**data)
    assert legacy['observed_world_group_transfer'] is None
    extended=navigate_interdisciplinary_research_space(**data,
               observed_training_world_ids=[str(i//30) for i in range(n)])
    assert extended['observed_world_group_transfer']['candidate_assessments']['b']['groups_evaluated']==3
    assert extended['independent_future_responses_used'] is False
    assert extended['missing_regime_research_obligations'] == [] or all(
        o['law_admitted'] is False and o['value_assigned_without_evidence'] is False
        for o in extended['missing_regime_research_obligations'])


def test_grouped_transfer_rejects_misaligned_provenance():
    import numpy as np, pytest
    from source.lawspace.scientific_axis_space import grouped_forward_axis_evidence
    with pytest.raises(ValueError,match='align'):
        grouped_forward_axis_evidence(np.arange(40,dtype=float),{}, {'x':np.arange(40,dtype=float)},['a']*39)


def test_grouped_transfer_supports_shared_structure_without_special_domain_rules():
    import numpy as np
    from source.lawspace.scientific_axis_space import grouped_forward_axis_evidence
    rng=np.random.default_rng(3221)
    n=120
    background=rng.normal(size=n)
    missing=rng.normal(size=n)
    y=2.*background+.9*missing+rng.normal(0,.07,n)
    names=[f'independent_world_{j//24}' for j in range(n)]
    r=grouped_forward_axis_evidence(y,{'baseline':background},{'candidate':missing},names)
    assert r['candidate_assessments']['candidate']['status']=='GROUP_TRANSFER_SUPPORTED_PROVISIONAL'
    assert r['candidate_assessments']['candidate']['groups_evaluated']==5
    assert r['independent_future_responses_used'] is False


def test_frozen_gain_moment_decomposition_positive_negative_and_invalid_inputs():
    import numpy as np, pytest
    from source.lawspace.scientific_axis_space import decompose_frozen_prediction_gain
    y = np.array([2., -1., 0., 4.])
    baseline = np.zeros(4)
    good = decompose_frozen_prediction_gain(observed_response=y,
        incumbent_prediction=baseline, revised_prediction=y*.75)
    bad = decompose_frozen_prediction_gain(observed_response=y,
        incumbent_prediction=baseline, revised_prediction=-y*.75)
    for row in (good, bad):
        assert row['identity_numerical_error'] < 1e-12
        assert row['future_residual_alignment_known'] is False
        assert row['new_scientific_law_established'] is False
    assert good['positive_transfer_observed'] is True
    assert bad['positive_transfer_observed'] is False
    with pytest.raises(ValueError, match='matching'):
        decompose_frozen_prediction_gain(observed_response=y,
            incumbent_prediction=baseline, revised_prediction=np.ones(3))


def test_grouped_transfer_reports_exact_moments_on_complete_observed_worlds():
    import numpy as np
    from source.lawspace.scientific_axis_space import grouped_forward_axis_evidence
    rng = np.random.default_rng(617)
    n=120
    x = rng.normal(size=n)
    y = x*np.where(np.arange(n) < 72, 1., -1.)+rng.normal(0,.02,n)
    result = grouped_forward_axis_evidence(y, {}, {'x':x},
              [f'world_{j//24}' for j in range(n)])
    assessment = result['candidate_assessments']['x']
    assert len(assessment['prediction_correction_moments_by_training_world']) == 5
    for world, moment in assessment['prediction_correction_moments_by_training_world'].items():
        assert abs(moment['observed_absolute_mse_gain']
            - (assessment['incumbent_mse_by_world'][world]
               - assessment['augmented_mse_by_world'][world])) < 1e-12
        assert moment['identity_numerical_error'] < 1e-12
    assert assessment['moments_are_post_evaluation_diagnostics_not_target_blind_forecasts'] is True
    assert result['independent_future_responses_used'] is False


def test_measured_transfer_regime_nomination_is_training_world_only():
    from source.lawspace.scientific_axis_space import screen_measurable_regime_descriptors
    rng = np.random.default_rng(17)
    groups = np.repeat([f'world-{i}' for i in range(8)], 16)
    helpful = np.repeat(np.linspace(-2, 2, 8), 16) + rng.normal(0, .1, len(groups))
    irrelevant = rng.normal(size=len(groups))
    gain = {f'world-{i}': (i - 3.5) * .65 for i in range(8)}
    r = screen_measurable_regime_descriptors(
        observed_axes={'regime': helpful, 'irrelevant': irrelevant},
        observed_world_ids=groups, world_gain_by_candidate={'c': gain})
    assert r['status'] == 'PROVISIONAL_CONTEXT_NOMINATED_FOR_INDEPENDENT_TEST'
    assert r['nominees'][0]['measurable_world_descriptor'] == 'regime'
    assert r['nominees'][0]['maximum_axis_search_permutation_p'] <= .05
    assert r['nominees'][0]['future_world_values_imputed'] is False
    assert r['law_established'] is False
    # The selection does not read or require anything outside the training worlds.
    assert r == screen_measurable_regime_descriptors(
        observed_axes={'regime': helpful, 'irrelevant': irrelevant},
        observed_world_ids=groups, world_gain_by_candidate={'c': gain})


def test_measured_transfer_regime_unknown_with_too_few_worlds():
    from source.lawspace.scientific_axis_space import screen_measurable_regime_descriptors
    groups = ['a'] * 20 + ['b'] * 20 + ['c'] * 20
    r = screen_measurable_regime_descriptors(
        observed_axes={'x': np.arange(60, dtype=float)}, observed_world_ids=groups,
        world_gain_by_candidate={'c': {'a': 1., 'b': -1., 'c': 0.}})
    assert r['status'] == 'INSUFFICIENT_INDEPENDENT_TRAINING_WORLDS'
    assert not r['nominees']


def test_measured_transfer_regime_rejects_nonfinite_input():
    from source.lawspace.scientific_axis_space import screen_measurable_regime_descriptors
    groups = [str(i // 10) for i in range(60)]
    vals = np.arange(60, dtype=float)
    vals[5] = float('nan')
    import pytest
    with pytest.raises(ValueError):
        screen_measurable_regime_descriptors(
            observed_axes={'x': vals}, observed_world_ids=groups,
            world_gain_by_candidate={'c': {str(i): 0. for i in range(6)}})


def test_native_landscape_uses_measured_cross_section_not_patient_time():
    from source.lawspace.scientific_axis_space import map_observational_lawspace_landscape
    rng=np.random.default_rng(9127)
    n=120
    a=rng.normal(size=n); b=rng.normal(size=n)
    y=1.5*a-.4*b+.6*a*b+rng.normal(scale=.3,size=n)
    got=map_observational_lawspace_landscape(
        observed_axes={'a':a,'b':b},observed_response=y,
        born_coordinates=[{'axis_id':'atlas:product:a|b','operation':'POINTWISE_PRODUCT','source_axes':['a','b']}],
        future_axes={'a':a[:10], 'b':b[:10]},sample_semantics='INDEPENDENT_SAMPLES',fold_count=4)
    assert len(got['regions'])==4
    assert got['born_axis_evidence'][0]['train_oof_mse_change']>0
    assert got['new_law_established'] is False
    assert got['independent_future_responses_used'] is False
    assert got['time_lags_assumed'] is False
    assert got['empirical_input_applicability']['input_count']==10
    assert got['next_discriminating_research_action']['expected_numeric_improvement'] is None


def test_native_landscape_rejects_invalid_temporal_semantics_and_unmeasured_axes():
    import pytest
    from source.lawspace.scientific_axis_space import map_observational_lawspace_landscape
    axes={'x':np.linspace(-1,1,90),'z':np.cos(np.linspace(0,7,90))}
    y=np.sin(np.linspace(0,7,90))
    with pytest.raises(ValueError,match='independent'):
        map_observational_lawspace_landscape(observed_axes=axes,observed_response=y,sample_semantics='EVENT_INDEXED')
    with pytest.raises(ValueError,match='future input'):
        map_observational_lawspace_landscape(observed_axes=axes,observed_response=y,future_axes={'x':[.1], 'missing':[.3]})
    with pytest.raises(ValueError,match='invalid measured'):
        map_observational_lawspace_landscape(observed_axes={**axes,'atlas:event_elapsed':np.arange(90)},observed_response=y)


def test_native_landscape_future_outcomes_cannot_enter_api(tmp_path):
    import pytest
    from source.lawspace.api import LawSpaceAPI
    rng=np.random.default_rng(22); x=rng.normal(size=85); z=rng.normal(size=85)
    api=object.__new__(LawSpaceAPI)
    request={'observed_axes':{'x':x,'z':z},'observed_response':3*x+z,'sample_semantics':'INDEPENDENT_SAMPLES'}
    with pytest.raises(ValueError,match='future outcomes'):
        api.map_observational_lawspace_landscape({**request,'future_responses':np.ones(3)})
    got=api.map_observational_lawspace_landscape(request)
    assert got['new_law_established'] is False
    assert got['digest']


def test_observational_landscape_option_returns_native_executable_equations_without_changing_original_contract(monkeypatch):
    from source.lawspace.api import LawSpaceAPI
    from source.organs.mathematics import scientific_axis_space as owner
    rng=np.random.default_rng(96312); n=95
    a=rng.normal(size=n); b=rng.normal(size=n)
    y=4.0+3*a-2*b+0.1*rng.normal(size=n)
    api=object.__new__(LawSpaceAPI)
    req={'observed_axes':{'a':a,'b':b},'observed_response':y,
         'sample_semantics':'INDEPENDENT_SAMPLES','fold_count':4}
    prior=api.map_observational_lawspace_landscape(req)
    args={**req,'include_equations':True,'equation_dimensions':{'a':[0]*7,'b':[0]*7},
          'equation_target_dimensions':[0]*7,'equation_return_limit':10,'equation_hypothesis_budget':15}
    both=api.map_observational_lawspace_landscape({**args,'empirical_diagnostic_mode':True})
    assert both['landscape']==prior and both['claim_boundary']['empirical_landscape_diagnostic_only']
    def forbidden(*a,**kw): raise AssertionError('numerical landscape or fitting in exact lane')
    monkeypatch.setattr(owner,'map_observational_lawspace_landscape',forbidden)
    monkeypatch.setattr(np.linalg,'lstsq',forbidden)
    monkeypatch.setattr(np.linalg,'pinv',forbidden)
    combined=api.map_observational_lawspace_landscape(args)
    assert combined['landscape'] is None and combined['equations']==[]
    assert combined['structural_hypotheses']
    assert combined['native_equation_research']['model_fit_performed'] is False
    assert not combined['claim_boundary']['new_natural_law_established']
    assert not combined['claim_boundary']['equations_are_native_atlas_fits']
    assert combined['digest']


def test_observational_equation_request_requires_dimensions_and_excludes_hidden_answers():
    import numpy as np
    import pytest
    from source.lawspace.api import LawSpaceAPI
    a=np.linspace(-1,1,85); b=np.cos(a)
    api=object.__new__(LawSpaceAPI)
    req={'observed_axes':{'a':a,'b':b},'observed_response':a+b}
    with pytest.raises(ValueError,match='equation_dimensions'):
        api.map_observational_lawspace_landscape({**req,'include_equations':True})
    with pytest.raises(ValueError,match='future outcomes'):
        api.map_observational_lawspace_landscape({**req,'include_equations':True,
            'equation_dimensions':{'a':[0]*7,'b':[0]*7},
            'equation_target_dimensions':[0]*7,
            'future_responses':[1,2]})


def test_existing_mathematical_language_covers_two_to_thirty_two_axes_without_full_powerset():
    import numpy as np
    from source.lawspace.mathematical_invention import OperatorLanguageBirthEngine
    for dimension in (2, 3, 7, 14, 32):
        axis_names = [f"axis_{j}" for j in range(dimension)]
        units = {name: "1" for name in axis_names}
        tranche = OperatorLanguageBirthEngine.page_observational_coordinate_language(
            axis_names, units, max_lag=2, max_arity=dimension, budget=48)
        assert tranche["max_arity_available"] == dimension
        assert tranche["candidate_count"] == 4 * dimension + (2**dimension - 1 - dimension)
        assert len(tranche["selected"]) == min(48, tranche["candidate_count"])
        highest = [row for row in tranche["selected"].values()
                   if row["operation"] == "POINTWISE_PRODUCT" and len(row["source_axes"]) == dimension]
        if dimension >= 14:
            assert highest  # high-dimensional sampling reaches all-axis structure
            x = {name: np.full(9, 0.99) for name in axis_names}
            evaluated = OperatorLanguageBirthEngine.evaluate_typed_coordinate_relation(highest[0], x, units)
            assert np.allclose(evaluated, 0.99**dimension)
        assert tranche["deferred_count"] >= 0
        if dimension == 32:
            assert tranche["deferred_count"] > 4_000_000_000


def test_unified_typed_law_network_blind_elimination_and_rejections():
    """Restore hidden consequences from source laws, not an answer formula."""
    from source.lawspace.api import LawSpaceAPI
    from source.lawspace.constraint_atlas import derive_typed_law_network_consequences
    from sympy import Symbol, expand, sympify
    Z=(0,0,0,0,0,0,0)
    M=(0,1,0,0,0,0,0); A=(1,0,-2,0,0,0,0)
    F=(1,1,-2,0,0,0,0); S=(1,0,0,0,0,0,0)
    W=(2,1,-2,0,0,0,0)
    laws=[{'law_id':'N2','equation':'F=m*a','chart_id':'inertial_constant_force','domain_ids':['mechanics']},
          {'law_id':'WORK','equation':'W=F*s','chart_id':'inertial_constant_force','domain_ids':['energetics']}]
    request={'typed_law_network':{'laws':laws,'axis_dimensions':{'F':F,'m':M,'a':A,'s':S,'W':W}}}
    out=LawSpaceAPI('.').plan_interdisciplinary_research_course(request)
    result=out['typed_law_network']
    assert result['status']=='CONDITIONAL_CONSEQUENCES_FOUND'
    assert any(expand(sympify(x['polynomial_zero'])-sympify('W-a*m*s'))==0
               for x in result['derived_consequences'])
    assert all(not x['new_natural_law_established'] for x in result['derived_consequences'])
    assert out['next_action']=='CHECK_SOURCE_VALIDITY_AND_FREEZE_DISCRIMINATING_REAL_WORLD_PREDICTIONS'
    bad=[dict(laws[0]),{**laws[1],'chart_id':'rotating_frame'}]
    blocked=derive_typed_law_network_consequences(laws=bad,axis_dimensions=request['typed_law_network']['axis_dimensions'])
    assert not blocked['derived_consequences']
    assert blocked['unresolved_interfaces'][0]['reason']=='VALIDITY_CHARTS_NOT_DECLARED_COMPATIBLE'
    import pytest
    with pytest.raises(ValueError,match='dimension'):
        derive_typed_law_network_consequences(laws=[laws[0],{**laws[1],'equation':'W=F+m'}],axis_dimensions=request['typed_law_network']['axis_dimensions'])


def test_unified_typed_law_network_three_source_gas_mechanics_bridge():
    """Three established identities imply a fourth; no target is passed."""
    from source.lawspace.constraint_atlas import derive_typed_law_network_consequences
    from sympy import sympify, expand
    D={'P':(-1,1,-2,0,0,0,0),'V':(3,0,0,0,0,0,0),
       'n':(0,0,0,0,0,1,0),'R':(2,1,-2,0,-1,-1,0),
       'T':(0,0,0,0,1,0,0),'m':(0,1,0,0,0,0,0),
       'M':(0,1,0,0,0,-1,0),'rho':(-3,1,0,0,0,0,0)}
    laws=[{'law_id':'ideal_gas','equation':'P*V=n*R*T','chart_id':'ideal_gas_uniform','domain_ids':['thermodynamics']},
          {'law_id':'molar_amount','equation':'n=m/M','chart_id':'ideal_gas_uniform','domain_ids':['chemistry']},
          {'law_id':'density','equation':'rho=m/V','chart_id':'ideal_gas_uniform','domain_ids':['mechanics']}]
    r=derive_typed_law_network_consequences(laws=laws,axis_dimensions=D,max_sources=3)
    assert any(expand(sympify(x['polynomial_zero'])-sympify('M*P-R*T*rho'))==0 or
               expand(sympify(x['polynomial_zero'])+sympify('M*P-R*T*rho'))==0
               for x in r['derived_consequences']), r['derived_consequences']
    assert any(len(x['source_law_ids'])==3 for x in r['derived_consequences'])


def test_law_corpus_semantic_reconciliation_preserves_unknowns():
    """Ontology anchors are useful but must not manufacture physical typing."""
    from source.lawspace.api import LawSpaceAPI
    from source.lawspace.schema import digest_payload
    result = LawSpaceAPI('.').audit_law_corpus_executability()
    assert result['digest'] == digest_payload({k:v for k,v in result.items() if k!='digest'})
    assert result['source_total'] == 407
    assert result['structural_parse_pass'] == 407
    assert result['dimension_status_counts']['DECLARED_UNKNOWN'] == 386
    assert result['eligible_for_further_lowering_count'] == 21
    assert result['lowering_classification_counts']['VALIDATED_COMPLEX_OPERATOR_REQUIRES_SEMANTICS'] == 21
    assert result['scalar_lexical_candidate_count'] == 0
    recons = result['semantic_reconciliation']
    assert recons['unknown_dimension_passports'] == 386
    assert recons['candidate_canonical_kind_occurrences'] >= 500
    assert recons['unknown_passports_with_some_anchors'] >= 250
    assert recons['passports_newly_promoted_to_validated'] == 0
    assert len(recons['priority_queue']) == 386
    assert all(not row['passport_dimension_status_promoted'] for row in recons['priority_queue'])


def test_law_junction_blind_freeze_reveal_cross_science_and_commitment():
    """A held-out target is absent from all source and search inputs."""
    from source.lawspace.api import LawSpaceAPI
    from hashlib import sha256
    import pytest
    a = LawSpaceAPI('.')
    dim={'V':(2,1,-3,-1,0,0,0),'I':(0,0,0,1,0,0,0),
         'R':(2,1,-3,-2,0,0,0),'P':(2,1,-3,0,0,0,0)}
    laws=[{'law_id':'OHM', 'equation':'V=I*R', 'chart_id':'same_resistor', 'domain_ids':['electrical_circuits']},
          {'law_id':'POWER','equation':'P=V*I','chart_id':'same_resistor','domain_ids':['energetics']}]
    ident='blind_resistor'; hidden='P=I*I*R'
    commit=sha256((ident+'\n'+hidden).encode()).hexdigest()
    with pytest.raises(ValueError, match='held-out'):
        a.freeze_blind_law_junction(dict(case_id=ident,laws=laws,axis_dimensions=dim,
                                         heldout_commitment=commit,heldout_equation=hidden))
    freeze=a.freeze_blind_law_junction(dict(case_id=ident,laws=laws,axis_dimensions=dim,
                                             heldout_commitment=commit))
    assert freeze['truth_formula_access_during_discovery'] is False
    assert all('P' in c['result_axes'] and 'I' in c['result_axes'] and 'R' in c['result_axes']
               for c in freeze['discovery']['derived_consequences'] if 'V' in c['eliminated_axes'])
    r=a.reveal_blind_law_junction(freeze,dict(heldout_equation=hidden,expected_source_ids=['OHM','POWER']))
    assert r['exact_structural_recovery']
    assert not r['claim_boundary']['independently_discovered_new_natural_law']
    with pytest.raises(ValueError, match='commitment'):
        a.reveal_blind_law_junction(freeze,dict(heldout_equation='P=I*R'))
    forged={**freeze,'candidate_count':999}
    with pytest.raises(ValueError, match='mutated'):
        a.reveal_blind_law_junction(forged,dict(heldout_equation=hidden))
    mismatched=[laws[0],{**laws[1],'chart_id':'different_resistor'}]
    blocked=a.freeze_blind_law_junction(dict(case_id=ident,laws=mismatched,axis_dimensions=dim,
                                              heldout_commitment=commit))
    negative=a.reveal_blind_law_junction(blocked,dict(heldout_equation=hidden))
    assert not negative['exact_structural_recovery']


def test_law_network_corpus_gaps_continue_native_persisted_frontier():
    from source.lawspace.api import LawSpaceAPI
    a = LawSpaceAPI('.')
    out=a.plan_interdisciplinary_research_course({'audit_native_corpus':True})
    assert out['status']=='RESEARCH_LOCAL_NAVIGATION_NOT_SCIENTIFIC_PROMOTION'
    assert out['registered_theory_junction_frontier']['materialized_junction_count'] > 0
    frontier=out['epistemic_corpus_frontier']
    assert frontier['unknown_dimension_passports']==386
    assert frontier['unvalidated_priorities']
    assert not frontier['physical_law_discovered']
    assert not out['new_law_established']


def test_three_law_blind_cross_domain_nonzero_localization():
    """Gas, mole and mass-density identities compose only on nonzero volume."""
    from hashlib import sha256
    from source.lawspace.api import LawSpaceAPI
    api = LawSpaceAPI('.')
    dims={'p':(-1,1,-2,0,0,0,0),'vol':(3,0,0,0,0,0,0),
          'n':(0,0,0,0,0,1,0),'Rg':(2,1,-2,0,-1,-1,0),
          'T':(0,0,0,0,1,0,0),'m':(0,1,0,0,0,0,0),
          'M':(0,1,0,0,0,-1,0),'rho':(-3,1,0,0,0,0,0)}
    sources=[('GAS','p*vol=n*Rg*T','thermodynamics'),
             ('MOLES','m=n*M','chemistry'),
             ('DENSITY','rho*vol=m','mechanics')]
    laws=[{'law_id':ident,'equation':eq,'domain_ids':[domain],
           'chart_id':'same_gas','assumptions':['nonzero:vol']}
          for ident,eq,domain in sources]
    case='heldout_gas_density'; truth='p*M=rho*Rg*T'
    commitment=sha256((case+'\n'+truth).encode()).hexdigest()
    frozen=api.freeze_blind_law_junction({'case_id':case,'laws':laws,
                'axis_dimensions':dims,'heldout_commitment':commitment,'candidate_budget':96})
    revealed=api.reveal_blind_law_junction(frozen,{'heldout_equation':truth,
                           'expected_source_ids':['GAS','MOLES','DENSITY']})
    assert revealed['exact_structural_recovery']
    assert any('vol' in c['required_nonzero_factors']
               for c in frozen['discovery']['derived_consequences']
               if c['polynomial_zero'] in ('M*p - Rg*T*rho','-M*p + Rg*T*rho'))
    unqualified=[{**row,'assumptions':[]} for row in laws]
    blocked=api.freeze_blind_law_junction({'case_id':case,'laws':unqualified,
                'axis_dimensions':dims,'heldout_commitment':commitment,'candidate_budget':96})
    assert not api.reveal_blind_law_junction(blocked,{'heldout_equation':truth,
                  'expected_source_ids':['GAS','MOLES','DENSITY']})['exact_structural_recovery']


def test_existing_operator_semantics_are_reused_not_reinvented():
    """F22 must audit the existing non-scalar operator organ before claiming a missing backend."""
    from source.lawspace.api import LawSpaceAPI
    from source.lawspace.schema import digest_payload
    api=LawSpaceAPI('.')
    audit=api.audit_law_corpus_executability()
    coverage=audit['existing_operator_semantic_routes']
    execution=audit['existing_operator_execution_probe']
    assert coverage['passport_count']==audit['source_total']==407
    assert coverage['dimension_validated_passports']==21
    assert coverage['passports_with_existing_research_routes']>0
    assert coverage['source_operator_execution_certified_count']==0
    assert all(not r['source_operator_execution_certified'] for r in coverage['native_passports'])
    assert 'INTEGRAL' in coverage['operator_signature_counts']
    assert 'STATISTICAL_OR_LIKELIHOOD' in coverage['operator_signature_counts']
    assert execution['generated_candidate_count']>0
    assert execution['unmaterialized_candidate_count']>0
    assert any('integral_' in e['formula'] or 'partial_t' in e['formula'] for e in execution['candidate_examples'])
    assert all(e['dimensional_validation_status'].startswith('NOT_PROMOTED') for e in execution['candidate_examples'])
    for document in (audit,coverage,execution):
        assert document['digest']==digest_payload({k:v for k,v in document.items() if k!='digest'})
    plan=api.plan_interdisciplinary_research_course({'audit_native_corpus':True})
    assert plan['epistemic_corpus_frontier']['passports_with_operator_research_routes']==coverage['passports_with_existing_research_routes']
    assert not plan['new_law_established']


def test_f226_forward_and_inverse_typed_law_composition_on_unseen_values():
    """Two measured source laws compose; no target W=m*a*s is supplied."""
    import numpy as np
    import sympy as sp
    from source.lawspace.constraint_atlas import derive_typed_law_network_consequences
    dim={'F':(1,1,-2,0,0,0,0), 'm':(0,1,0,0,0,0,0),
         'a':(1,0,-2,0,0,0,0), 's':(1,0,0,0,0,0,0),
         'W':(2,1,-2,0,0,0,0)}
    source=[{'law_id':'N2','equation':'F=m*a','chart_id':'one_inertial_chart'},
            {'law_id':'WORK','equation':'W=F*s','chart_id':'one_inertial_chart'}]
    proof=derive_typed_law_network_consequences(laws=source,axis_dimensions=dim)
    w,m,a,s,F=sp.symbols('W m a s F')
    identities=[sp.sympify(row['polynomial_zero']) for row in proof['derived_consequences']]
    assert any(sp.expand(expr/(w-m*a*s)).is_number and
               sp.expand(expr/(w-m*a*s))!=0 for expr in identities)
    rng=np.random.default_rng(20261017)
    mass=rng.uniform(0.5,8,50); acceleration=rng.uniform(0.2,5,50)
    distance=rng.uniform(0.1,20,50)
    # Forward: source equations -> response. Reverse: response and two
    # measured coordinates -> the remaining coordinate under the same chart.
    force=mass*acceleration; work=force*distance
    assert np.allclose(work,mass*acceleration*distance)
    assert np.allclose(work/(mass*acceleration),distance)
    assert all(row['new_natural_law_established'] is False for row in proof['derived_consequences'])


def test_open_axis_space_native_exact_cycle(tmp_path, monkeypatch):
    from evaluation.unified_release_qualification import _native_open_axis_probe
    state=tmp_path/'research_state'
    monkeypatch.setenv('PHI_STATE_DIR',str(state))
    checks,metrics=_native_open_axis_probe(Path(__file__).resolve().parents[1],state)
    assert all(checks.values()), (checks,metrics)


def test_open_expression_space_native_exact_cycle(tmp_path, monkeypatch):
    from evaluation.unified_release_qualification import _native_expression_space_probe
    state=tmp_path/'research_state'; monkeypatch.setenv('PHI_STATE_DIR',str(state))
    checks,metrics=_native_expression_space_probe(Path(__file__).resolve().parents[1],state)
    assert all(checks.values()), (checks,metrics)


def test_recursive_law_operator_axis_native_cycle(tmp_path, monkeypatch):
    from evaluation.unified_release_qualification import _native_recursive_law_cycle_probe
    state=tmp_path/'research_state'; monkeypatch.setenv('PHI_STATE_DIR',str(state))
    checks,metrics=_native_recursive_law_cycle_probe(Path(__file__).resolve().parents[1],state)
    assert all(checks.values()), (checks,metrics)


def test_recursive_nonlocal_primitive_native_cycle(tmp_path, monkeypatch):
    from evaluation.unified_release_qualification import _native_recursive_primitive_probe
    state=tmp_path/'research_state'; monkeypatch.setenv('PHI_STATE_DIR',str(state))
    checks,metrics=_native_recursive_primitive_probe(Path(__file__).resolve().parents[1],state)
    assert all(checks.values()), (checks,metrics)


def test_physical_scalar_pi_and_exact_scientific_entry_without_fit(tmp_path, monkeypatch):
    """A one-Pi chart must advance; changing observations cannot change syntax."""
    from source.organs.orchestration.api import LawSpaceAPI
    from source.organs.research.candidates import CandidateGenerationPipeline
    from source.organs.mathematics.dimensional_law_birth import DimensionalScalarLawBirthOwner
    from source.organs.mathematics.axis_modeling import AxisModelingOwner
    from source.organs.research.query_research import QueryDrivenResearchOwner
    from pathlib import Path
    import numpy as np
    monkeypatch.setenv('PHI_STATE_DIR',str(tmp_path/'state'))
    def forbidden(*args, **kwargs):
        raise AssertionError('numerical fitting invoked in exact science')
    for name in ('lstsq','pinv'):
        monkeypatch.setattr(np.linalg,name,forbidden)
    monkeypatch.setattr(np,'polyfit',forbidden)
    monkeypatch.setattr(AxisModelingOwner,'_ridge_fit',staticmethod(forbidden))
    monkeypatch.setattr(AxisModelingOwner,'run',forbidden)
    monkeypatch.setattr(AxisModelingOwner,'discover_matched_axis_response',forbidden)
    api=LawSpaceAPI(Path(__file__).resolve().parents[1]); r=api.runtime
    pipeline=CandidateGenerationPipeline(r.catalog,r.bridges)
    record=pipeline.direct_quantity_subspace_record(['QTY-LENGTH','QTY-TIME','QTY-VELOCITY'],r.quantities)
    owner=DimensionalScalarLawBirthOwner()
    first=owner.explore_physical_subspace(record,r.catalog,quantity_registry=r.quantities,expression_budget=32)
    second=owner.explore_physical_subspace(record,r.catalog,quantity_registry=r.quantities,expression_budget=32,cursor=first['continuation'])
    assert first['dimension_certificate']['nullity']==1 and first['hypotheses'] and second['hypotheses']
    assert first['continuation']['offsets']['pi_1']==32 and second['continuation']['offsets']['pi_1']==64
    assert all(len(t['powers'])==1 for c in first['hypotheses']+second['hypotheses'] for t in c['representation_signature']['terms'])
    assert not first['fit_performed'] and not second['physical_law_established']
    q=QueryDrivenResearchOwner().search_function_forms(observations={'x':['1','2'],'y':['2','3']},dimensions={'x':[0]*7,'y':[0]*7},target_name='y',hypothesis_budget=101,return_limit=101)
    assert q['regression_performed'] is False and q['dimension_kernel']['nullity']==1
    dataset={'observable_id':'y','y':['1','4','9'],'axes':[{'axis_id':'x','values':['1','2','3']}]}
    request={'dataset':dataset,'quantity_specs':{'x':{'dimension':[0]*7},'y':{'dimension':[0]*7}},'hypothesis_budget':128}
    a=api.run_axis_modeling(request); b=api.discover_phi_matched_axis_response({**request,'dataset':{**dataset,'y':['9','8','7']}})
    assert a['status']==b['status']=='EXACT_AXIS_STRUCTURAL_RESEARCH_OPEN'
    for k in ('structural_hypothesis_frontier','expression_hypothesis_frontier'):
        assert a['exact_search'][k]==b['exact_search'][k]
    assert a['exact_search']['hypothesis_point_checks']!=b['exact_search']['hypothesis_point_checks']
    assert api.run_axis_modeling({'dataset':dataset})['status']=='OPEN_EXACT_AXIS_DESCRIPTORS_REQUIRED'
    expanded=api.run_axis_modeling_with_dynamic_expansion(request)
    assert expanded['canonical_registry_mutated'] is False
    assert expanded['modeling']['model_fit_performed'] is False
    # The exact dimension kernel guides generation on a dimensional carrier;
    # no law name, target formula, fitted coefficient or sample-derived exponent.
    d={'p':{'dimension':[-1,1,-2,0,0,0,0]},'rho':{'dimension':[-3,1,0,0,0,0,0]},'T':{'dimension':[0,0,0,0,1,0,0]},'c':{'dimension':[1,0,-1,0,0,0,0]}}
    z={'dataset':{'observable_id':'c','y':['2','3'],'axes':[{'axis_id':'p','values':['4','9']},{'axis_id':'rho','values':['1','1']},{'axis_id':'T','values':['300','300']}]},'quantity_specs':d,'hypothesis_budget':12}
    f=api.run_axis_modeling(z)['exact_search']['structural_hypothesis_frontier']
    assert f['dimension_kernel_address_count']==12 and f['candidates']
    assert any({tuple(t['powers']) for t in c['representation_signature']['terms']}=={(1,0,0,0),(0,1,0,2)} for c in f['candidates'])

    import pytest
    from source.organs.mathematics import scientific_axis_space as axis_module
    assert not hasattr(axis_module,'semantic_axes') and not hasattr(axis_module,'response_candidates')
    with pytest.raises(ValueError,match='quantity_specs'):
        axis_module.discover(('x',),[[1],[2]],[2,4],'y')
    legacy=axis_module.discover(('x',),[[1],[2]],[2,4],'y',quantity_specs={'x':{'dimension':[0]*7},'y':{'dimension':[0]*7}})
    assert legacy['selected_relation'] is None and not legacy['model_fit_performed']
    observation={'episode_id':'exact-observation-test','observations':{
        'inputs':{'x':{'dimension':[0]*7,'values':[1,2,3]}},
        'responses':{'y':{'dimension':[0]*7,'values':[1,4,9]}}},'hypothesis_budget':8,'persist':True}
    before=api.run_universal_observational_cycle(observation)
    after=LawSpaceAPI(Path(__file__).resolve().parents[1]).run_universal_observational_cycle(observation)
    assert before['status']==after['status']=='EXACT_OBSERVATION_FRONTIER_OPEN'
    assert not before['fit_performed'] and not before['scientific_promotion']
    x=before['structural_receipts'][0]; z=after['structural_receipts'][0]
    assert x['research_continuation']['next_hypothesis_address']==8
    assert z['research_continuation']['next_hypothesis_address']==16
    assert x['retained_candidate_ids'] and z['retained_candidate_ids']
    with pytest.raises(PermissionError,match='diagnostics'):
        api.run_autonomous_research({'question':'no fitter','observational_episode':{**observation,'empirical_diagnostic_mode':True}})
    with pytest.raises(ValueError,match='target outcomes'):
        api.run_universal_observational_cycle({**observation,'future_responses':{'y':[3]}})
    from fractions import Fraction
    import json
    from source.organs.foundation.schema import canonical_json,digest_payload
    rational={'q':Fraction(2,6),'large':Fraction(2**120+1,3)}
    wire=json.loads(canonical_json(rational))
    assert wire['q']=={'$atlas_exact_fraction':[1,3]}
    assert wire['large']['$atlas_exact_fraction']==[2**120+1,3]
    assert digest_payload(rational)==digest_payload(wire)
    from source.ai.knowledge_evolution import _load_state, _atomic_write_state
    state_path=tmp_path/'exact_fraction_state.json'
    state=_load_state(state_path)
    state['rational_control']=[rational]
    _atomic_write_state(state_path,state)
    assert _load_state(state_path)['rational_control']==[wire]
    adaptive={'target_variable':'z','predictor_variables':['x'],'dormant_axis_variables':['w'],
        'variable_dimensions':{k:[0]*7 for k in ('x','w','z')},
        'observations':[{'values':{'x':i,'w':i+1,'z':i*i}} for i in (1,2,3)],
        'hypothesis_budget':4,'persist':True}
    first=api.advance_adaptive_research(adaptive)
    second=LawSpaceAPI(Path(__file__).resolve().parents[1]).advance_adaptive_research(adaptive)
    assert first['status']==second['status']=='EXACT_ADAPTIVE_FRONTIER_OPEN'
    assert first['structural_receipt']['research_continuation']['next_hypothesis_address']==4
    assert second['structural_receipt']['research_continuation']['next_hypothesis_address']==8
    assert not first['fit_performed'] and not first['scientific_promotion']
    for receipt in (first,second):
        assert receipt['digest']==digest_payload({k:v for k,v in receipt.items() if k not in ('digest','atlas_claim')})
        assert receipt['result_digest']==digest_payload(receipt['result'])
        assert receipt['atlas_claim']['atlas_native'] and not receipt['atlas_claim']['scientific_truth_established']
        assert receipt['result']['best_hypothesis'] is None
        assert not receipt['sealed_holdout_used'] and receipt['result']['retained_candidate_ids']
    blocked=api.advance_adaptive_research({'primitive_field_discovery':True})
    assert blocked['status']=='EXACT_GOVERNING_MODEL_REQUIRED' and not blocked['fit_performed']
    assert blocked['digest']==digest_payload({k:v for k,v in blocked.items() if k not in ('digest','atlas_claim')})
    assert blocked['result']['proof_obligations'] and not blocked['atlas_claim']['scientific_truth_established']
    query=api.search_observations_for_law_candidates(observations={'x':[1,2,3],'y':[1,4,9]},
        dimensions={'x':[0]*7,'y':[0]*7},target_name='y',return_limit=4)
    assert query['selected_relation'] is None and not query['model_fit_performed']


def test_unknown_relation_scope_and_evidence_resume(tmp_path, monkeypatch):
    from source.organs.mathematics.scientific_axis_space import AtlasLawSpaceSearchOwner as S
    from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus as T
    from source.organs.research.research_cycle import ScientificResearchCycleOwner as C, PersistentResearchPortfolioOwner
    from source.organs.foundation.schema import digest_payload
    from source.organs.orchestration.api import LawSpaceAPI
    from fractions import Fraction
    from pathlib import Path
    import copy
    import numpy as np
    def forbidden(*a,**k): raise AssertionError('fit invoked')
    for n in ('lstsq','pinv'): monkeypatch.setattr(np.linalg,n,forbidden)
    monkeypatch.setattr(np,'polyfit',forbidden)
    monkeypatch.setenv('PHI_STATE_DIR',str(tmp_path/'state'))
    names=['x','y']; dims=[['0']*7]*2
    def poly(terms, context='scope'):
        return {'semantic_context':{'frozen_problem_statement':context,'carrier':{'coordinates':names,'dimensions':dims}},
                'representation_signature':{'operator_family':'EXACT_POLYNOMIAL_RELATION_HYPOTHESIS','coordinate_names':names,
                    'terms':[{'powers':p,'coefficient':c} for p,c in terms]}}
    p=poly([([1,0],'1'),([0,1],'-1')]); q=poly([([2,0],'3'),([1,1],'-6'),([0,2],'3')]); r=poly([([2,0],'1'),([1,1],'-1')])
    key=lambda c:S.scoped_relation_class(c)['class_digest']
    assert key(p)==key(q) and key(p)!=key(r)
    assert key(p)!=key(poly([([1,0],'1'),([0,1],'-1')],'another scope'))
    graph=copy.deepcopy(p);graph['representation_signature']={'operator_family':'EXACT_EXPRESSION_GRAPH_HYPOTHESIS','coordinate_names':names,'target_name':'y','tree':['axis','x']}
    assert key(p)==key(graph)
    graph['representation_signature']['tree']=['div',['mul',['axis','x'],['axis','x']],['axis','x']]
    assert key(p)!=key(graph)  # x != 0 guard preserved
    law=T.derive_exact_algebraic_laws(equations=['x*(y-x)'],hidden_variables=[],observable_variables=names,nonzero_assumptions=['x'])
    boxes=[{'row_id':'singular','coordinates':{'x':['0','0'],'y':['2','2']}},
           {'row_id':'excluded','coordinates':{'x':['1','1'],'y':['2','2']}},
           {'row_id':'unknown','coordinates':{'x':['1','2'],'y':['1','2']}}]
    check=T.check_exact_algebraic_law_observation_boxes(law,boxes)
    assert check['excluded_row_count']==1 and check['rows'][0]['scope_status']=='NONZERO_PREMISES_NOT_ESTABLISHED_ON_BOX'
    exp={'law':law,'check':check,'provenance':{'columns':['x','y','unbound_channel']}}
    exp['digest']=digest_payload(exp)
    p.update(candidate_id='TEST-SCOPE-UNKNOWN',representation_family_id='RATIONAL_HOMOGENEOUS_POLYNOMIAL',physical_observation_experiment=exp)
    p['digest']=digest_payload(p)
    root=Path(__file__).resolve().parents[1]; api=LawSpaceAPI(root)
    owner=PersistentResearchPortfolioOwner(api.runtime);owner.import_mathematical_candidate_objects(candidates=[p],persist=True)
    out=C(api.runtime).research_global_physical_axis_space(subspace_budget=1,expression_budget=4)
    first=out['physical_evidence_followup'][0]; assert first['scope_excluded_rows']==1 and first['dimension_known'] and first['new_hypothesis_ids']
    assert out['scoped_relation_equivalence']['removed_candidates']==0
    api=LawSpaceAPI(root); owner=PersistentResearchPortfolioOwner(api.runtime); after=owner.load()['entries']
    assert after[p['candidate_id']]['native_mathematical_candidate']==p
    assert after[first['residual_candidate_id']]['native_mathematical_candidate']['claim_boundary']['scientific_law_established'] is False
    second=C(api.runtime).research_global_physical_axis_space(subspace_budget=1,expression_budget=4)['physical_evidence_followup'][0]
    assert second['visit']==2 and second['expression_offsets'][first['axis_id']]==8
    assert owner.verify_replay()['replay_verified']


def test_low_level_operator_research_boundary_exact_and_open(tmp_path, monkeypatch):
    """Public, owner, autonomous and memory paths share the same exact boundary."""
    from pathlib import Path
    import numpy as np
    import pytest
    from source.organs.orchestration.api import LawSpaceAPI
    from source.organs.foundation.constraint_atlas import ConstraintAtlasOwner
    from source.organs.foundation.theory_compiler import TheoryCompilerKernel
    from source.organs.mathematics.mathematical_invention import FunctionLanguageBirthEngine
    from source.organs.foundation.schema import digest_payload
    monkeypatch.setenv('PHI_STATE_DIR', str(tmp_path/'state'))
    def forbidden(*args, **kwargs):
        raise AssertionError('implicit regression or numerical fitting')
    for name in ('lstsq', 'pinv'):
        monkeypatch.setattr(np.linalg, name, forbidden)
    monkeypatch.setattr(np, 'polyfit', forbidden)
    root=Path(__file__).resolve().parents[1]
    api=LawSpaceAPI(root)
    initial=api.get_shared_research_organ_experiences()['count']
    methods=[api.discover_residual_function_composition, api.discover_constraint_atlas_temporal_kernel,
             api.discover_constraint_atlas_spatial_nonlocal_kernel, api.synthesize_phi_executable_representation]
    # Distinct algebraic models: composition, causal lag, periodic signed lag and a linear action.
    specs=[
        {'equations':['z-x*x','y-z-x'], 'hidden_variables':['z'], 'observable_variables':['x','y']},
        {'equations':['z-2*a','y-z-3*b'], 'hidden_variables':['z'], 'observable_variables':['a','b','y']},
        {'equations':['z-a+b','y-z-c'], 'hidden_variables':['z'], 'observable_variables':['a','b','c','y']},
        {'equations':['z-3*a','y-z+2*b'], 'hidden_variables':['z'], 'observable_variables':['a','b','y']},
    ]
    import sympy as sp
    expected=['x*x+x-y','2*a+3*b-y','a-b+c-y','3*a-2*b-y']
    receipts=[]
    for method,spec,eq in zip(methods,specs,expected):
        open_=method(persist=True)
        assert open_['status']=='OPEN_EXACT_OPERATOR_PREMISES_REQUIRED' and not open_['fit_performed']
        assert not open_['candidate_removed'] and not open_['scientific_promotion_allowed']
        exact=method(exact_specification=spec,persist=True)
        assert exact['status']=='EXACT_CONDITIONAL_LAWS_DERIVED'
        assert exact['exact_replay']['verified'] and not exact['qualified_for_compilation']
        assert not exact['scientific_promotion_allowed'] and not exact['fit_performed']
        relation=exact['exact_certificate']['derived_relations'][0]['relation_zero']
        assert sp.expand(sp.sympify(relation)-sp.sympify(eq))==0 or sp.expand(sp.sympify(relation)+sp.sympify(eq))==0
        assert exact['digest']==digest_payload({k:v for k,v in exact.items() if k!='digest'})
        receipts.extend([open_['digest'],exact['digest']])
        with pytest.raises(ValueError,match='separate requests'):
            method(exact_specification=spec,empirical_diagnostic_mode=True)
        with pytest.raises(ValueError,match='boolean'):
            method(empirical_diagnostic_mode='true')
    # Direct owners cannot bypass the same policy.
    c=ConstraintAtlasOwner(root); f=FunctionLanguageBirthEngine(); t=TheoryCompilerKernel(root)
    direct=[f.discover_residual_composition(coordinates=[],residuals=[],calibration_mask=[],dimensionless_axes=[],baseline_digest=''),
            c.discover_temporal_convolution_kernel([],[],[],memory_horizon=0),
            c.discover_spatial_nonlocal_kernel([],[]),
            t.synthesis.synthesize(probe_rows=[],freeze_digest='')]
    assert all(r['status']=='OPEN_EXACT_OPERATOR_PREMISES_REQUIRED' for r in direct)
    assert api.discover_constraint_atlas_spatial_nonlocal_kernel(input_fields=[[1]],output_fields=[[2]])['digest'] != api.discover_constraint_atlas_spatial_nonlocal_kernel(input_fields=[[1]],output_fields=[[3]])['digest']
    a=api.run_universal_dynamics_research(question='open memory operator',specification={'kind':'partial_observation_memory','training':{},'holdout':{},'memory_horizon':1},persist=True)
    assert a['status']=='OPEN_EXACT_OPERATOR_PREMISES_REQUIRED'
    receipts.append(a['digest'])
    # Read back the original receipt IDs after creating a fresh API instance.
    stored=LawSpaceAPI(root).get_shared_research_organ_experiences()
    assert stored['count']==initial+9
    assert set(receipts)<={row['source_receipt_digest'] for row in stored['experiences']}


def test_explicit_operator_diagnostic_compilation_keeps_provenance(tmp_path, monkeypatch):
    from pathlib import Path
    import numpy as np
    from source.organs.orchestration.api import LawSpaceAPI
    from source.organs.foundation.schema import digest_payload
    from evaluation.theory_compiler_qualification import _operator_probe_rows
    monkeypatch.setenv('PHI_STATE_DIR',str(tmp_path/'state'))
    api=LawSpaceAPI(Path(__file__).resolve().parents[1])
    rows=_operator_probe_rows(); freeze=digest_payload(rows)
    r=api.synthesize_phi_executable_representation(probe_rows=rows,freeze_digest=freeze,
        empirical_diagnostic_mode=True,fit_tolerance_nrmse=1e-8,max_terms_per_output=8)
    assert r['result_kind']=='EMPIRICAL_DIAGNOSTIC' and not r['scientific_promotion_allowed']
    assert r['qualified_for_compilation']
    c=api.compile_phi_theory(theory_artifact=r,theory_freeze_digest=freeze)
    assert c['status']=='THEORY_EXECUTABLE_COMPILED'
    assert c['executable_ir']['source_result_kind']=='EMPIRICAL_DIAGNOSTIC'
    e=api.execute_phi_compiled_theory(compiled=c,runtime_request={'eigenpair_count':2})
    assert e['status']=='EXECUTION_PASS' and e['source_result_kind']=='EMPIRICAL_DIAGNOSTIC'
    assert not e['scientific_promotion_allowed']
    assert api.compile_phi_theory(theory_artifact={**r,'candidate_id':'TAMPERED'},theory_freeze_digest=freeze)['status']=='THEORY_NOT_EXECUTABLE'
    t=np.arange(60)/10; f=np.sin(t); y=np.convolve(f,[.3,.2,.1])[:len(f)]*.1
    k=api.discover_constraint_atlas_temporal_kernel(times=t,driving_signal=f,response_residual=y,
        memory_horizon=.4,empirical_diagnostic_mode=True)
    assert k['result_kind']=='EMPIRICAL_DIAGNOSTIC' and not k['scientific_promotion_allowed']
    rng=np.random.default_rng(4); fields=rng.normal(size=(6,16)); out=(fields+np.roll(fields,1,axis=1))/16
    k=api.discover_constraint_atlas_spatial_nonlocal_kernel(input_fields=fields,output_fields=out,
        empirical_diagnostic_mode=True)
    assert k['result_kind']=='EMPIRICAL_DIAGNOSTIC' and not k['scientific_promotion_allowed']


def test_implicit_model_birth_and_persistent_operator_feedback(tmp_path, monkeypatch):
    from pathlib import Path
    import copy
    import numpy as np
    import sympy as sp
    from source.organs.orchestration.api import LawSpaceAPI
    from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus as T
    from source.organs.research.research_cycle import PersistentResearchPortfolioOwner
    monkeypatch.setenv('PHI_STATE_DIR',str(tmp_path/'state'))
    def forbidden(*args,**kwargs): raise AssertionError('fit forbidden')
    monkeypatch.setattr(np.linalg,'lstsq',forbidden)
    monkeypatch.setattr(np.linalg,'pinv',forbidden)
    monkeypatch.setattr(np,'polyfit',forbidden)
    root=Path(__file__).resolve().parents[1]
    model={'equations':['y-x*(a+b)-x**2*(a*a+b*b)-a*b'],
           'hidden_variables':['a','b'],'observable_variables':['x','y']}
    api=LawSpaceAPI(root)
    r=api.discover_residual_function_composition(exact_specification=model,persist=True)
    b=r['constructive_axis_research']
    assert not r['fit_performed'] and not r['scientific_promotion_allowed']
    assert b['source_certificate']['status']=='NO_OBSERVABLE_LAW_FOLLOWS_FROM_PREMISES'
    assert b['status']=='EXACT_CONSERVATIVE_COEFFICIENT_AXES_BORN'
    assert len(b['born_axes'])==3 and T.verify_implicit_coefficient_axes(b)
    subs={sp.Symbol(a['axis_id']):sp.sympify(a['expression']) for a in b['born_axes']}
    relations=b['intrinsic_axis_certificate']['derived_relations']
    assert relations and all(sp.expand(sp.sympify(v['relation_zero']).subs(subs,simultaneous=True))==0 for v in relations)
    tamper=copy.deepcopy(b);tamper['born_axes'][0]['expression']='a'
    assert not T.verify_implicit_coefficient_axes(tamper)
    # The definition cannot alter the original model's admissible points;
    # checking several exact substitutions is a control, not a proof by samples.
    assert sp.expand(sp.sympify(b['rewritten_premises'][0]).subs(subs,simultaneous=True)-sp.sympify(model['equations'][0]))==0
    # Keep a genuinely different model and an inconsistent model open.
    empty=T.derive_implicit_coefficient_axes(equations=['a*a+1'],hidden_variables=['a'],observable_variables=['x'])
    assert not empty['born_axes']
    bad=T.derive_implicit_coefficient_axes(equations=['a','a-1','x*a'],hidden_variables=['a'],observable_variables=['x'])
    assert bad['status']=='OPEN_INCONSISTENT_SOURCE_REVISE_PREMISES'
    sources=[{'kind':'exact_symbolic_algebraic','algebraic_model':model}]
    visits=[]; candidate=None
    for i in range(5):
        api=LawSpaceAPI(root)
        out=api.run_universal_dynamics_research(question='Implicit coefficient frontier qualification',specification={
            'kind':'exact_structural_frontier_cycle','sources':sources if i==0 else []},research_budget=2,persist=True)
        visits.append(out['visited_kind'])
        assert out['research_continuation']['next_epoch']==i+1 and not out['search_complete']
        if out['visited_kind']=='internal_implicit_axis_algebra':
            candidate=out['lane_result']['generated_candidate']
            assert candidate['formal_verification']['verified']
    assert visits==['exact_symbolic_algebraic','internal_implicit_coefficient_feedback','internal_implicit_axis_algebra','internal_implicit_coefficient_feedback','internal_implicit_axis_algebra']
    assert candidate is not None
    owner=PersistentResearchPortfolioOwner(LawSpaceAPI(root).runtime)
    assert owner.verify_replay()['replay_verified']
    assert owner.load()['entries'][candidate['candidate_id']]['native_mathematical_candidate']==candidate


def test_direct_law_search_all_axes_and_persistent_charts(tmp_path, monkeypatch):
    """One scientific queue: no caller target, no answer or response-driven birth."""
    import sympy as sp
    from source.organs.orchestration.api import LawSpaceAPI
    from source.organs.research.research_cycle import PersistentResearchPortfolioOwner
    monkeypatch.setenv('PHI_STATE_DIR',str(tmp_path/'state'))
    def forbidden(*args,**kwargs): raise AssertionError('fit forbidden')
    monkeypatch.setattr(np.linalg,'lstsq',forbidden)
    monkeypatch.setattr(np.linalg,'pinv',forbidden)
    monkeypatch.setattr(np,'polyfit',forbidden)
    root=Path(__file__).resolve().parents[1]
    specs={'a':{'dimension':[2,1,-3,-2,0,0,0]},'b':{'dimension':[0,0,0,1,0,0,0]},'c':{'dimension':[2,1,-3,-1,0,0,0]}}
    owner=AtlasLawSpaceSearchOwner()
    kwargs=dict(variable_names=['b','c'],target_name='a',quantity_specs=specs,all_axes=True,hypothesis_budget=4)
    blind=owner.discover(**kwargs,values=np.empty((0,2)),target_values=[])
    changed=owner.discover(**kwargs,values=[[2,8],[3,10]],target_values=[4,4])
    assert blind['structural_hypothesis_frontier']==changed['structural_hypothesis_frontier']
    assert blind['expression_hypothesis_frontier']==changed['expression_hypothesis_frontier']
    same_dims=dict(specs);same_dims['b']={'dimension':[0]*7};same_dims['c']={'dimension':[0]*7}
    r=owner.discover(**{**kwargs,'quantity_specs':same_dims,'hypothesis_budget':16},values=np.empty((0,2)),target_values=[])
    assert any('a' not in c['representation_signature']['source_axis_names'] for c in r['structural_hypothesis_frontier']['candidates'])
    model={'quantity_specs':specs,'observation_rows':[{'a':2,'b':3,'c':6},{'a':4,'b':3,'c':12}],
        'governing_model':{'equations':['c-E*l','b-n*q*A*v','m*v-q*tau*E','a*n*q*q*tau*A-m*l'],
            'hidden_variables':['E','l','n','q','A','v','m','tau'],'observable_variables':['a','b','c'],
            'nonzero_assumptions':['m','l','n','q','A','tau']}}
    q='anonymous direct law research'; visits=[]; checks=[]; starts=[]; child_visits=0
    # Autonomous law followup now shares the FIFO with the original charts.
    # Preserve the previous four-root-visit criterion; do not prescribe how
    # many intervening mathematical sources the new scheduler must visit.
    for i in range(64):
        api=LawSpaceAPI(root)
        out=api.run_universal_dynamics_research(question=q,specification={'kind':'exact_direct_axis_laws',**({'axis_model':model} if i==0 else {})},research_budget=4,persist=True)
        assert not out['search_complete'] and not out['scientific_law_established']
        if out['visited_kind']=='internal_direct_law_closure': child_visits+=1
        if out['visited_kind']=='exact_direct_axis_laws' and out['lane_result']['direct_axis_chart']['phase']=='GENERATION_AND_INVESTIGATION':
            lane=out['lane_result']; visits.append(lane['direct_axis_chart']['temporary_explicit_chart_target'])
            checks.extend(lane['conditional_proof']['checks']); starts.append(lane['observation_research']['structural_hypothesis_frontier']['start_address'])
            assert lane['law_investigation']['investigated_classes']>=1
            if len(visits)==4: break
    assert visits==['a','b','c','a'] and starts==[0,0,0,4]
    assert child_visits>=1
    a,b,c=sp.symbols('a b c');goal=sp.Poly(a*b-c,a,b,c).monic()
    assert any(row['conditional_identity_verified'] and sp.Poly(sp.sympify(row['polynomial']),a,b,c).monic()==goal for row in checks)
    assert any(not row['conditional_identity_verified'] for row in checks)
    assert PersistentResearchPortfolioOwner(LawSpaceAPI(root).runtime).verify_replay()['replay_verified']


def test_direct_mixed_domain_laws_from_one_carrier(tmp_path, monkeypatch):
    """No per-law axis subsets; multiple known laws plus a mixed relation."""
    import sympy as sp
    from source.organs.orchestration.api import LawSpaceAPI
    from source.organs.research.research_cycle import PersistentResearchPortfolioOwner
    monkeypatch.setenv('PHI_STATE_DIR',str(tmp_path/'state'))
    def forbidden(*a,**k): raise AssertionError('fit forbidden')
    monkeypatch.setattr(np.linalg,'lstsq',forbidden);monkeypatch.setattr(np.linalg,'pinv',forbidden);monkeypatch.setattr(np,'polyfit',forbidden)
    root=Path(__file__).resolve().parents[1]
    dims={'a':(2,1,-3,-2,0,0,0),'b':(0,0,0,1,0,0,0),'c':(2,1,-3,-1,0,0,0),
        'd':(1,0,0,0,0,0,0),'e':(0,0,-1,0,0,0,0),'f':(3,0,-2,0,0,0,0)}
    axes={k:{'dimension':v} for k,v in dims.items()}
    api=LawSpaceAPI(root)
    r=api.run_universal_observational_cycle({'episode_id':'mixed six physical axes','observations':{'axes':axes},'persist':True,'hypothesis_budget':8})
    direct=r['structural_receipts'][0]['lane_result'];page=direct['observation_research']['structural_hypothesis_frontier'];syms=sp.symbols('a b c d e f'); sym=dict(zip(dims,syms));a,b,c,d,e,f=syms
    def poly(c):
        sig=c['representation_signature'];return sp.Poly(sum(sp.Rational(t['coefficient'])*sp.prod(sym[n]**p for n,p in zip(sig['coordinate_names'],t['powers'])) for t in sig['terms']),*syms).monic()
    goals=[sp.Poly(x,*syms).monic() for x in (a*b-c,d**3*e**2-f,a*b*f-c*d**3*e**2)]
    found=[next(c['candidate_id'] for c in page['candidates'] if poly(c)==g) for g in goals]
    assert len(set(found))==3 and direct['conditional_proof'] is None
    # Study the generated law itself, not an expected response: verify
    # exact scope, independent exponent directions and a distinguishing pair.
    source=next(c for c in page['candidates'] if c['candidate_id']==found[0])
    study=AtlasLawSpaceSearchOwner.investigate_direct_polynomial(source,source_scope='same mixed control',
        observation_rows=[dict(zip(dims,[2,3,6,1,1,1])),dict(zip(dims,[2,3,0,1,1,1]))])
    assert study['positive_dimensionless_quotient']['quotient_dimension']==2
    assert study['born_axis']['required_value']=='1'
    assert study['point_checks'][0]['zero'] and not study['point_checks'][1]['zero']
    assert not study['point_checks'][1]['guard_holds']
    assert study['singular_stratum']['equation_on_stratum']=='a*b'
    assert not study['claim_boundary']['scientific_law_established']
    axis=study['born_axis']; z=sp.Symbol(axis['axis_id'])
    assert sp.expand(sp.sympify(study['polynomial'])-sp.Rational(axis['reconstruction_scale'])*(sp.sympify(axis['definition']['denominator'])*(z-sp.Rational(axis['required_value']))-sp.sympify(axis['graph_equation'])))==0
    # Independent mathematical premises enter AFTER the blind candidates are frozen.
    model={'equations':['c-E*l','b-n*q*A*v','m*v-q*tau*E','a*n*q*q*tau*A-m*l',
        'G*d*d-f*M','G*d-M*w*w','w-e*d'],
        'hidden_variables':['E','l','n','q','A','v','m','tau','G','M','w'],
        'observable_variables':list(dims),'nonzero_assumptions':['m','l','n','q','A','tau','M','d']}
    # New question, same mathematical chart: previous candidates remain in common memory.
    api=LawSpaceAPI(root)
    p=api.run_universal_dynamics_research(question='independent premise investigation',specification={'kind':'exact_direct_axis_laws','axis_model':{'quantity_specs':axes,'governing_model':model}},research_budget=32,persist=True)
    checks=p['lane_result']['conditional_proof']['checks']
    assert all(any(x['candidate_id']==cid and x['conditional_identity_verified'] for x in checks) for cid in found)
    assert any(not x['conditional_identity_verified'] for x in checks)
    assert not p['scientific_law_established'] and not p['search_complete']
    assert PersistentResearchPortfolioOwner(LawSpaceAPI(root).runtime).verify_replay()['replay_verified']
    nine={**dims,'g':(0,1,0,0,0,0,0),'h':(1,0,-2,0,0,0,0),'i':(1,1,-2,0,0,0,0)}
    axes9={k:{'dimension':v} for k,v in nine.items()}
    owner=AtlasLawSpaceSearchOwner(); names=list(nine)
    result=owner.discover(variable_names=names[1:],target_name=names[0],quantity_specs=axes9,
        values=np.empty((0,8)),target_values=[],all_axes=True,hypothesis_budget=129)
    xs=sp.symbols(' '.join(names)); syms9=dict(zip(names,xs)); a,b,c,d,e,f,g,h,i=xs
    polynomials=[]
    for candidate in result['structural_hypothesis_frontier']['candidates']:
        sig=candidate['representation_signature']
        polynomials.append(sp.Poly(sum(sp.Rational(t['coefficient'])*sp.prod(syms9[n]**p for n,p in zip(sig['coordinate_names'],t['powers'])) for t in sig['terms']),*xs).monic())
    assert all(sp.Poly(v,*xs).monic() in polynomials for v in (a*b-c,d**3*e**2-f,g*h-i))
    assert result['structural_hypothesis_frontier']['subsets_per_coefficient_shell']==511


def test_direct_competing_closure_premises_and_replay(tmp_path, monkeypatch):
    """Birth alternatives without observing the response; never assume them true."""
    import sympy as sp
    from source.organs.orchestration.api import LawSpaceAPI
    from source.organs.research.research_cycle import PersistentResearchPortfolioOwner
    from source.organs.foundation.schema import digest_payload
    monkeypatch.setenv('PHI_STATE_DIR',str(tmp_path/'state'))
    def forbidden(*a,**k): raise AssertionError('fit forbidden')
    monkeypatch.setattr(np.linalg,'lstsq',forbidden)
    monkeypatch.setattr(np.linalg,'pinv',forbidden)
    monkeypatch.setattr(np,'polyfit',forbidden)
    root=Path(__file__).resolve().parents[1]
    # Anonymous carrier with two independent dimensionless directions.
    specs={'a':{'dimension':[-1,1,-2,0,0,0,0]},'b':{'dimension':[-3,1,0,0,0,0,0]},
           'c':{'dimension':[1,0,-1,0,0,0,0]},'d':{'dimension':[1,0,0,0,0,0,0]},
           'e':{'dimension':[-1,1,-1,0,0,0,0]}}
    rows=[{'a':2,'b':1,'c':1,'d':2,'e':1},{'a':8,'b':1,'c':2,'d':3,'e':2},
          {'a':0,'b':0,'c':1,'d':1,'e':1},dict.fromkeys(specs,1)]
    births={}; child_seen=set(); excluded=0; satisfied=0; undefined=0
    for i in range(6):
        api=LawSpaceAPI(root)
        r=api.run_universal_dynamics_research(question='Anonymous competing closure qualification',
            specification={'kind':'exact_direct_axis_laws',**({'axis_model':{'quantity_specs':specs,'observation_rows':rows}} if i==0 else {})},
            research_budget=12,persist=True)
        lane=r['lane_result']; study=lane['law_investigation']['latest']
        if r['visited_kind']=='internal_direct_law_closure':
            child_seen.add(r['visited_source'])
            assert lane['law_investigation']['proof_context']=='DEFINITION_GRAPH_ONLY'
        for c in lane['law_investigation']['competing_closure_premises']:
            assert c['digest']==digest_payload({k:v for k,v in c.items() if k!='digest'})
            assert not c['scientific_law_established'] and not c['coefficient_fit_performed']
            q,p=c['axis_ids']; assert study['born_axis']['axis_id']==q
            comp=next(x for x in study['independent_exponent_companions'] if x['axis_id']==p)
            # Identical candidate objects with or without observation values.
            child_spec=next(r['research_continuation']['lanes'][k]['source'] for k in r['born_sources']
                if {q,p}.issubset(r['research_continuation']['lanes'][k]['source'].get('axis_model',{}).get('quantity_specs',{})))
            blind=AtlasLawSpaceSearchOwner.direct_closure_premises(study,comp,quantity_specs=child_spec['axis_model']['quantity_specs'])
            assert [v['candidate'] for v in blind['alternatives']]==[v['candidate'] for v in c['alternatives']]
            if child_spec['axis_model']['observation_rows']:
                import pytest
                bad=dict(child_spec['axis_model']['observation_rows'][0]); bad[q]=str(sp.Rational(str(bad[q]))+1)
                with pytest.raises(ValueError,match='inconsistent'):
                    AtlasLawSpaceSearchOwner.direct_closure_premises(study,comp,
                        quantity_specs=child_spec['axis_model']['quantity_specs'],observation_rows=[bad])
            assert child_spec['definition_graph_only']
            for alt in c['alternatives']:
                assert alt['pullback_identity_verified'] and not alt['physical_premise_established']
                assert alt['relation'] not in child_spec['axis_model']['governing_model']['equations']
                assert not alt['candidate']['claim_boundary']['scientific_law_established']
                # Replay the cleared identity from recorded certificate.
                z,w=sp.symbols(q+' '+p); qd=study['born_axis']['definition']; pd=comp['definition']
                N,D,A,B=map(sp.sympify,[qd['numerator'],qd['denominator'],pd['numerator'],pd['denominator']])
                m,n=map(sp.sympify,alt['graph_multipliers'])
                assert sp.expand(D*B*sp.sympify(alt['relation'])-sp.sympify(alt['cleared_original_relation'])-m*(D*z-N)-n*(B*w-A))==0
                births[alt['candidate']['candidate_id']]=alt['candidate']
                excluded+=sum(not v['zero'] for v in alt['point_checks'])
                satisfied+=sum(v['zero'] for v in alt['point_checks'])
                if r['visited_kind']=='exact_direct_axis_laws':
                    undefined+=len(rows)-len(alt['point_checks'])
        assert not r['scientific_law_established'] and not r['search_complete']
    owner=PersistentResearchPortfolioOwner(LawSpaceAPI(root).runtime)
    assert births and child_seen and excluded and satisfied and undefined
    snapshot=owner.load()
    assert all(snapshot['entries'][cid]['native_mathematical_candidate']==v for cid,v in births.items())
    checks={obj['source_candidate_id']:obj['exact_conditional_proof']['check']
            for entry in snapshot['entries'].values()
            if (obj:=entry.get('native_mathematical_candidate',{})).get('exact_conditional_proof')}
    studied=set(births)&set(checks)
    assert studied and all(not checks[cid]['conditional_identity_verified'] for cid in studied)
    assert owner.verify_replay()['replay_verified']
    print('closure hypotheses checked in child graph',len(studied))
    print('closure qualification',len(births),len(child_seen),excluded,satisfied,undefined)
