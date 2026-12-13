from copy import deepcopy
import pytest
from source.lawspace.schema import digest_payload
from source.lawspace.theory_compiler import HierarchicalObservationalTheoryOwner
from source.lawspace.long_horizon_scientific_cycle import HierarchicalObservationalExperimentOwner, HierarchicalObservationalTheoryRevisionOwner


def theory():
    return HierarchicalObservationalTheoryOwner().compile(
        theory_id='integrity-control', universal_layer={'x': 1}, host_layer={'x': 1},
        regime_layer={'x': 1}, feasible_domain_layer={'x': 1},
        competing_explanations=[{'id': 'a'}, {'id': 'b'}], evidence_digest='test-only',
        predictions=[{'prediction': 'p', 'falsification': 'f', 'defense': 'd', 'heldout_refit_allowed': False}],
        experimental_models=[{'experiment_id': 'e', 'observable': 'o', 'cost': 1,
            'predictions': {'a': {'kind': 'categorical', 'value': 'A'}, 'b': {'kind': 'categorical', 'value': 'B'}}}])


def test_unknown_outcome_requests_expansion_not_nearest_theory():
    frozen = HierarchicalObservationalExperimentOwner().freeze(theory=theory(), cost_budget=2)
    result = HierarchicalObservationalTheoryRevisionOwner().revise(frozen_experiment=frozen,
        measurement={'experiment_id': 'e', 'freeze_digest': frozen['freeze_digest'], 'value': 'OUTSIDE'})
    assert result['status'] == 'REPRESENTATION_EXPANSION_REQUIRED'
    assert result['surviving_explanation_ids'] == []
    assert result['leading_explanation_id'] is None


def test_mutated_frozen_predictions_are_rejected():
    frozen = HierarchicalObservationalExperimentOwner().freeze(theory=theory(), cost_budget=2)
    changed = deepcopy(frozen)
    changed['selected_experiment']['predictions']['a']['value'] = 'CHANGED'
    with pytest.raises(ValueError, match='digest'):
        HierarchicalObservationalTheoryRevisionOwner().revise(frozen_experiment=changed,
            measurement={'experiment_id': 'e', 'freeze_digest': frozen['freeze_digest'], 'value': 'CHANGED'})


@pytest.mark.parametrize('change', ['missing_prediction', 'negative_cost', 'bad_theory_digest'])
def test_invalid_portfolio_is_rejected(change):
    t = theory()
    if change == 'missing_prediction':
        del t['experimental_models'][0]['predictions']['b']
    elif change == 'negative_cost':
        t['experimental_models'][0]['cost'] = -1
    if change != 'bad_theory_digest':
        t['digest'] = digest_payload({k: v for k, v in t.items() if k != 'digest'})
    else:
        t['digest'] = 'unverified'
    if change == 'missing_prediction':
        result = HierarchicalObservationalExperimentOwner().freeze(theory=t, cost_budget=2)
        assert result['status'] == 'BLOCKED_INCOMPLETE_EXPERIMENT_PREDICTIONS'
        assert result['selected_experiment'] is None
        return
    with pytest.raises(ValueError):
        HierarchicalObservationalExperimentOwner().freeze(theory=t, cost_budget=2)


# Cross-domain integrity boundary. This exercises the real Atlas API / verifier,
# not a new inference algorithm. Numeric labels here are software controls only.
def _integrity_control_input():
    from source.lawspace.scientific_verification import blind_target_commitment
    ids=[f'blind-{i}' for i in range(12)]
    labels={k:float(i*i)/11 for i,k in enumerate(ids)}
    salt='blind_evaluator_only_secret_at_least_32_chars_A'
    trial={
       'study_id':'INTEGRITY_SOFTWARE_CONTROL_001',
       'source_class':'SYNTHETIC_CONTROL',
       'research_engine_digest':'a'*64,'fitted_state_digest':'b'*64,
       'training_source_digest':'c'*64,'holdout_features_digest':'d'*64,
       'selection_protocol_digest':'e'*64,
       'holdout_target_commitment':blind_target_commitment(labels,evaluator_secret=salt),
       'training_ids':[f'train-{i}' for i in range(12)],
       'holdout_ids':ids,
       'hypothesis_origin':'UNKNOWN','candidate_model_id':'atlas-control',
       'models':[
          {'model_id':'atlas-control','model_class':'ATLAS_CANDIDATE','predictions':dict(labels)},
          {'model_id':'fixed-baseline','model_class':'EXTERNAL_BASELINE','predictions':{k:0. for k in ids}},
          {'model_id':'null','model_class':'NEGATIVE_NULL_CONTROL','predictions':{k:-1. for k in ids}},
       ]}
    return trial,{'study_id':trial['study_id'],'targets':labels,'evaluator_secret':salt}


def test_integrity_trial_freeze_and_reveal_remain_software_evidence():
    from source.lawspace.api import LawSpaceAPI
    from pathlib import Path
    api=LawSpaceAPI(Path(__file__).resolve().parents[1])
    trial,reveal=_integrity_control_input()
    freeze=api.freeze_blind_scientific_trial(trial)
    assert freeze['status']=='PREDICTIONS_FROZEN_HOLDOUT_SEQUESTERED'
    assert not freeze['world_attestation_established']
    assert 'targets' not in freeze and 'evaluator_secret' not in freeze
    result=api.adjudicate_blind_scientific_trial(freeze,reveal)
    assert result['candidate_beats_baseline_and_null']
    assert result['evidence_tier']=='SOFTWARE_CONTROL_ONLY'
    assert result['claim_boundary']['new_scientific_law_established'] is False
    assert result['claim_boundary']['candidate_generation_proven_unhinted_from_local_claim'] is False
    assert result['comparison']['primary_mse']==0.0
    assert result['digest']==digest_payload({k:v for k,v in result.items() if k!='digest'})


def test_integrity_trial_rejects_answer_keys_or_extra_fields():
    from source.lawspace.scientific_verification import freeze_blind_scientific_trial
    trial,_=_integrity_control_input()
    trial['true_equation']='y=x*x'
    with pytest.raises(ValueError,match='answer-bearing'):
        freeze_blind_scientific_trial(trial)


def test_integrity_trial_rejects_holdout_leakage_and_missing_baselines():
    from source.lawspace.scientific_verification import freeze_blind_scientific_trial
    trial,_=_integrity_control_input()
    trial['training_ids'][0]=trial['holdout_ids'][0]
    with pytest.raises(ValueError,match='overlap'):
        freeze_blind_scientific_trial(trial)
    trial,_=_integrity_control_input()
    trial['models']=trial['models'][:2]
    with pytest.raises(ValueError,match='baseline and null'):
        freeze_blind_scientific_trial(trial)


def test_integrity_trial_rejects_postfreeze_prediction_tampering():
    from source.lawspace.scientific_verification import freeze_blind_scientific_trial,adjudicate_blind_scientific_trial
    trial,reveal=_integrity_control_input()
    freeze=freeze_blind_scientific_trial(trial)
    freeze['models'][0]['predictions']['blind-1']=99999.
    with pytest.raises(ValueError,match='altered'):
        adjudicate_blind_scientific_trial(freeze,reveal)


def test_integrity_trial_rejects_evaluator_commitment_mismatch():
    from source.lawspace.scientific_verification import freeze_blind_scientific_trial,adjudicate_blind_scientific_trial
    trial,reveal=_integrity_control_input()
    freeze=freeze_blind_scientific_trial(trial)
    reveal['targets']['blind-5']+=1.
    with pytest.raises(ValueError,match='commitment mismatch'):
        adjudicate_blind_scientific_trial(freeze,reveal)


def test_integrity_retrospective_and_prospective_cannot_self_attest():
    from source.lawspace.scientific_verification import freeze_blind_scientific_trial,adjudicate_blind_scientific_trial
    for kind,tier in [('RETROSPECTIVE_REAL','RETROSPECTIVE_OBSERVATIONAL_ONLY'),('PROSPECTIVE_REAL','PROSPECTIVE_UNATTESTED_REVIEW_REQUIRED')]:
        trial,reveal=_integrity_control_input()
        trial['source_class']=kind
        result=adjudicate_blind_scientific_trial(freeze_blind_scientific_trial(trial),reveal)
        assert result['evidence_tier']==tier
        assert not result['claim_boundary']['world_evidence_established']
        assert not result['claim_boundary']['new_scientific_law_established']


def test_blind_integrity_contract_is_exposed_by_shared_rules():
    from source.lawspace.scientific_rules import CommonScientificRulesCore
    from source.lawspace.scientific_verification import ScientificVerificationCore
    assert ScientificVerificationCore().contract()['blind_discovery_protocol']['answer_bearing_fields_rejected_at_freeze']
    assert CommonScientificRulesCore().contract()['generic_rules']['synthetic_controls_are_not_scientific_discoveries']


def test_outside_support_frozen_trial_blocks_before_cognitive_memory_mutation(monkeypatch, tmp_path):
    """An inadmissible new world cannot partially update the brain."""
    import numpy as np, pytest
    from source.lawspace.api import LawSpaceAPI
    from source.lawspace.cognitive_core import PhiCognitiveCore
    def deny_early_cognitive_commit(*args, **kwargs):
        raise AssertionError('cognitive memory mutated before OOD admissibility')
    monkeypatch.setattr(PhiCognitiveCore,'run_generated_axis_cycle',deny_early_cognitive_commit)
    t=np.arange(160,dtype=float)
    request={
        'phase':'FROZEN','episode_id':'OOE-PREFLIGHT-CONTROL','world_id':'UNSEEN_GENERIC_WORLD',
        'time_semantics':'EVENT_INDEXED',
        'observations':{
          'time':t.tolist(),'time_unit':'trial',
          'inputs':{'measured_axis':{'unit':'1','values':np.linspace(-1.,1.,160).tolist()}},
          'responses':{'response':{'unit':'1','values':np.sin(t/17).tolist()}}},
        'future':{'time':[160.,161.],'time_unit':'trial',
          'inputs':{'measured_axis':{'unit':'1','values':[10.,10.]}}},
    }
    with pytest.raises(ValueError,match='outside frozen input applicability envelope'):
        LawSpaceAPI(tmp_path).run_universal_observational_cycle(request)


def test_sequential_gaussian_noise_accumulates_frozen_evidence_through_atlas_api():
    """Synthetic software control; this is not an externally measured law."""
    import random
    from pathlib import Path
    from source.lawspace.api import LawSpaceAPI
    t = HierarchicalObservationalTheoryOwner().compile(
        theory_id='gaussian-noise-control', universal_layer={'x': 1}, host_layer={'x': 1},
        regime_layer={'x': 1}, feasible_domain_layer={'x': 1},
        competing_explanations=[{'id':'truth'}, {'id':'alternative'}], evidence_digest='synthetic-control',
        predictions=[{'prediction':'p', 'falsification':'f', 'defense':'d', 'heldout_refit_allowed': False}],
        experimental_models=[{'experiment_id':'probe', 'observable':'y', 'cost':1,
            'predictions':{
                'truth': {'kind':'gaussian','mean':1.0,'sigma':1.0},
                'alternative':{'kind':'gaussian','mean':-1.0,'sigma':1.0},
            }}])
    frozen = HierarchicalObservationalExperimentOwner().freeze(theory=t, cost_budget=2)
    assert frozen['status'] == 'HIERARCHICAL_OBSERVATIONAL_EXPERIMENT_FROZEN'
    api=LawSpaceAPI(Path(__file__).resolve().parents[1]); state=None
    rng=random.Random(104729)
    for i in range(80):
        observed=1.0 + rng.gauss(0,1.0)
        state=api.revise_phi_observational_theory_sequential(
            frozen_experiment=frozen,
            measurement={'experiment_id':'probe', 'freeze_digest':frozen['freeze_digest'],
                         'observation_id':f'g{i}', 'value':observed},
            prior_state=state)
    assert state['observation_count'] == 80
    assert state['posterior_weights']['truth'] > 0.999999
    assert state['posterior_weights']['alternative'] < 1e-6
    assert state['full_hypothesis_support_retained']
    assert not state['claim_boundary']['posterior_implies_physical_truth']
    assert state['digest'] == digest_payload({k:v for k,v in state.items() if k!='digest'})


def test_sequential_no_separation_does_not_fake_identification():
    t = HierarchicalObservationalTheoryOwner().compile(
        theory_id='no-separation', universal_layer={'x': 1}, host_layer={'x': 1},
        regime_layer={'x': 1}, feasible_domain_layer={'x': 1},
        competing_explanations=[{'id':'a'}, {'id':'b'}], evidence_digest='synthetic-control',
        predictions=[{'prediction':'p', 'falsification':'f', 'defense':'d', 'heldout_refit_allowed': False}],
        experimental_models=[{'experiment_id':'same', 'observable':'y', 'cost':1,
          'predictions': {'a': {'kind':'gaussian','mean':0.5,'sigma':0.2},
                          'b': {'kind':'gaussian','mean':0.5,'sigma':0.2}}}])
    frozen=HierarchicalObservationalExperimentOwner().freeze(theory=t, cost_budget=2)
    assert frozen['status'] == 'NO_DISCRIMINATING_OBSERVATIONAL_EXPERIMENT_WITHIN_BUDGET'


def test_sequential_requires_protocol_and_forbids_replayed_observations():
    t = HierarchicalObservationalTheoryOwner().compile(
        theory_id='replay-control', universal_layer={'x': 1}, host_layer={'x': 1},
        regime_layer={'x': 1}, feasible_domain_layer={'x': 1},
        competing_explanations=[{'id':'a'}, {'id':'b'}], evidence_digest='synthetic-control',
        predictions=[{'prediction':'p', 'falsification':'f', 'defense':'d', 'heldout_refit_allowed': False}],
        experimental_models=[{'experiment_id':'p', 'observable':'y', 'cost':1,
          'predictions': {'a': {'kind':'gaussian','mean':0.0,'sigma':1.0},
                          'b': {'kind':'gaussian','mean':2.0,'sigma':1.0}}}])
    frozen=HierarchicalObservationalExperimentOwner().freeze(theory=t, cost_budget=2)
    owner=HierarchicalObservationalTheoryRevisionOwner()
    measurement={'experiment_id':'p','freeze_digest':frozen['freeze_digest'],
                 'observation_id':'S1','value':0.12}
    previous=owner.revise_sequential(frozen_experiment=frozen,measurement=measurement)
    with pytest.raises(ValueError,match='duplicate'):
        owner.revise_sequential(frozen_experiment=frozen,measurement=measurement,prior_state=previous)
    modified=deepcopy(frozen)
    modified['selected_experiment']['predictions']['a']['mean']=200.0
    with pytest.raises(ValueError,match='digest'):
        owner.revise_sequential(frozen_experiment=modified,measurement=measurement)
    wrong=dict(measurement,freeze_digest='spoof')
    with pytest.raises(ValueError,match='binding'):
        owner.revise_sequential(frozen_experiment=frozen,measurement=wrong)


def test_sequential_categorical_prediction_difference_can_be_erased_by_noise():
    """Predicted labels differ, but symmetric binary 50% noise makes laws indistinct."""
    t=HierarchicalObservationalTheoryOwner().compile(
        theory_id='uninformative-noise', universal_layer={'x':1}, host_layer={'x':1},
        regime_layer={'x':1}, feasible_domain_layer={'x':1},
        competing_explanations=[{'id':'a'}, {'id':'b'}], evidence_digest='synthetic-control',
        predictions=[{'prediction':'p','falsification':'f','defense':'d','heldout_refit_allowed':False}],
        experimental_models=[{'experiment_id':'binary','observable':'o','cost':1,
           'predictions': {'a':{'kind':'categorical','value':'YES','error_probability':0.5},
                            'b':{'kind':'categorical','value':'NO','error_probability':0.5}}}])
    frozen=HierarchicalObservationalExperimentOwner().freeze(theory=t,cost_budget=2)
    assert frozen['status']=='HIERARCHICAL_OBSERVATIONAL_EXPERIMENT_FROZEN'
    owner=HierarchicalObservationalTheoryRevisionOwner(); prior=None
    for i in range(30):
        prior=owner.revise_sequential(frozen_experiment=frozen,
            measurement={'experiment_id':'binary','freeze_digest':frozen['freeze_digest'],
                         'observation_id':f'noise-{i}','value':'YES' if i%2 else 'NO'},prior_state=prior)
    assert prior['posterior_weights']=={'a':0.5,'b':0.5}


def test_c6_operational_geometry_respects_noise_and_observational_equivalence():
    from source.lawspace.api import LawSpaceAPI
    from pathlib import Path
    api=LawSpaceAPI(Path(__file__).resolve().parents[1])
    experiments=[{'weight':2.,'outcomes':['yes','no'],'predictions':{
       'a':{'kind':'categorical','value':'yes','error_probability':0.1},
       'b':{'kind':'categorical','value':'yes','error_probability':0.1},
       'c':{'kind':'categorical','value':'no','error_probability':0.1}}},
       {'weight':1.,'predictions':{
       'a':{'kind':'gaussian','mean':0.,'sigma':1.},
       'b':{'kind':'gaussian','mean':0.,'sigma':1.},
       'c':{'kind':'gaussian','mean':1.,'sigma':1.}}}]
    d=api.assess_phi_operational_law_geometry(experiments=experiments,hypothesis_ids=['a','b','c'])
    m=d['distance_matrix']
    assert m['a']['b']==0 and m['a']['c']>0 and m['b']['c']>0
    assert m['a']['c']==m['c']['a']
    swapped=deepcopy(experiments)
    swapped[0]['outcomes']=['no','yes']
    for pred in swapped[0]['predictions'].values():
        pred['value']='no' if pred['value']=='yes' else 'yes'
    d2=api.assess_phi_operational_law_geometry(experiments=swapped,hypothesis_ids=['a','b','c'])
    assert abs(d2['distance_matrix']['a']['c']-m['a']['c'])<1e-15
    assert not d['claim_boundary']['unique_fundamental_geometry_claimed']


def test_c6_noise_calibration_diagnostic_is_not_noise_proof():
    from source.lawspace.api import LawSpaceAPI
    from pathlib import Path
    api=LawSpaceAPI(Path(__file__).resolve().parents[1])
    preds=[{'mean':0.,'sigma':1.} for _ in range(10)]
    diagnostic=api.diagnose_phi_gaussian_noise(frozen_predictions=preds,
        heldout_observations=[0.,.4,-.5,.2,.7,-.2,.5,-.7,.1,.3],
        observation_source_digest='training-excluded-heldout-control')
    assert diagnostic['count']==10
    assert diagnostic['claim_boundary']['Gaussian_noise_proven'] is False
    with pytest.raises(ValueError):
        api.diagnose_phi_gaussian_noise(frozen_predictions=preds,
            heldout_observations=[1.],observation_source_digest='x')


def test_c9_unknown_law_extension_fiber_certificates_and_discriminating_axis():
    """Previously invisible joint-law coordinate is found from coarse marginals."""
    from pathlib import Path
    from source.lawspace.api import LawSpaceAPI
    api = LawSpaceAPI(Path(__file__).resolve().parents[1])
    assert 'derive_phi_operational_extension_fiber' in api.READ_TOOLS
    r = api.derive_phi_operational_extension_fiber(
        outcomes=['00', '01', '10', '11'],
        known_protocols=[
            {'protocol_id':'A=1','event_outcomes':['10','11'],'probability':'1/2'},
            {'protocol_id':'B=1','event_outcomes':['01','11'],'probability':'1/2'},
        ],
        reference_distribution={k:'1/4' for k in ('00','01','10','11')},
        candidate_probes=[
            {'probe_id':'repeat-A','event_outcomes':['10','11']},
            {'probe_id':'new-joint-coincidence','event_outcomes':['00','11']},
        ],
    )
    assert r['status']=='NONUNIQUE_COMPATIBLE_LAW_EXTENSIONS'
    assert r['unobserved_fiber_dimension']==1
    assert r['certified_slice_is_entire_fiber']
    assert r['exact_parameter_interval']==['-1/4','1/4']
    assert r['proposed_discriminating_experiment']['probe_id']=='new-joint-coincidence'
    assert r['proposed_discriminating_experiment']['endpoint_predictions']==['0','1']
    assert not r['claim_boundary']['physical_law_discovered']
    for model in r['distinct_extension_witnesses']:
        from fractions import Fraction
        assert sum(Fraction(x) for x in model.values()) == 1
        assert Fraction(model['10'])+Fraction(model['11'])==Fraction(1,2)
        assert Fraction(model['01'])+Fraction(model['11'])==Fraction(1,2)


def test_c9_unique_fiber_and_inconsistent_evidence_fail_closed():
    from pathlib import Path
    from source.lawspace.api import LawSpaceAPI
    import pytest
    api = LawSpaceAPI(Path(__file__).resolve().parents[1])
    base={'00':'1/2','01':'0','10':'0','11':'1/2'}
    r=api.derive_phi_operational_extension_fiber(
        outcomes=list(base), reference_distribution=base,
        known_protocols=[
            {'protocol_id':n,'event_outcomes':[n],'probability':base[n]}
            for n in base])
    assert r['status']=='UNIQUE_EXTENSION_IN_SUPPLIED_FINITE_CHART'
    assert r['unobserved_fiber_dimension']==0
    bad=[{'protocol_id':'A1','event_outcomes':['10','11'],'probability':'1/2'}]
    with pytest.raises(ValueError,match='reference witness'):
        api.derive_phi_operational_extension_fiber(
            outcomes=list(base),known_protocols=bad,
            reference_distribution={'00':'0','01':'0','10':'0','11':'1'})
    with pytest.raises(ValueError,match='finite exact rational'):
        api.derive_phi_operational_extension_fiber(
            outcomes=list(base),known_protocols=[{'protocol_id':'invalid','event_outcomes':['00'],'probability':'nan'}],
            reference_distribution=base)


def test_c9_unrelated_relabel_preserves_witness_structure():
    from pathlib import Path
    from source.lawspace.api import LawSpaceAPI
    api = LawSpaceAPI(Path(__file__).resolve().parents[1])
    symbols=['xy','xx','zy','zz']
    r=api.derive_phi_operational_extension_fiber(
       outcomes=symbols,
       known_protocols=[
          {'protocol_id':'coarse-one','event_outcomes':['zy','zz'],'probability':'1/2'},
          {'protocol_id':'coarse-two','event_outcomes':['xx','zz'],'probability':'1/2'},
       ],reference_distribution={k:'1/4' for k in symbols},
       candidate_probes=[{'probe_id':'joint','event_outcomes':['xy','zz']}])
    assert r['unobserved_fiber_dimension']==1
    assert r['proposed_discriminating_experiment']['prediction_gap']=='1'


def test_exact_frozen_support_preflight_uses_rational_bounds_and_is_read_only(monkeypatch, tmp_path):
    from source.lawspace.api import LawSpaceAPI
    from source.organs.research.research_cycle import ScientificResearchCycleOwner
    from pathlib import Path
    monkeypatch.setenv('PHI_STATE_DIR', str(tmp_path / 'state'))
    def deny_write(*args, **kwargs):
        raise AssertionError('research mutation before applicability preflight')
    monkeypatch.setattr(ScientificResearchCycleOwner, 'research_universal_dynamics_cycle', deny_write)
    monkeypatch.setattr(ScientificResearchCycleOwner, 'retain_specialized_research_result', deny_write)
    api = LawSpaceAPI(Path(__file__).resolve().parents[1])
    request = {'phase':'FROZEN', 'episode_id':'exact-support', 'persist':True,
        'observations':{'inputs':{'x':{'unit':'1','dimension':[0]*7,'values':['0','1/3']}},
                        'responses':{'y':{'dimension':[0]*7,'values':['0','1/9']}}},
        'future':{'inputs':{'x':{'unit':'1','values':['383333333333333333333333333333333334/1000000000000000000000000000000000000']}}}}
    with pytest.raises(ValueError, match='outside frozen input applicability envelope'):
        api.run_universal_observational_cycle(request)
    request['future']['inputs']['x']['values'] = ['23/60']  # exactly upper support boundary
    request['persist'] = False
    request['observations']['responses']['y'].pop('dimension')
    result = api.run_universal_observational_cycle(request)
    assert result['status'] == 'EXACT_OBSERVATIONAL_MODEL_REQUIRED'
    assert result['input_support_preflight']['physical_applicability_proved'] is False
    assert result['fit_performed'] is False
    request['future']['inputs']['x']['unit'] = 'm'
    with pytest.raises(ValueError, match='units changed'):
        api.run_universal_observational_cycle(request)
    assert not list((tmp_path / 'state').rglob('*.json'))
