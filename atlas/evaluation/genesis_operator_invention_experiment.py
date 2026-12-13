"""Predeclared synthetic blind replay for operator induction; NOT independent WORLD.

No law-specific expression is passed to the learner; targets generated only here.
The experiment compares the exact legacy Genesis system to a separate learned
operator, using identical observational train inputs and untouched test targets.
"""
from __future__ import annotations
import json
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from source.lawspace.cognitive_genesis import AtlasGenesisBrain
from source.lawspace.mathematical_invention import FunctionLanguageBirthEngine


def observed_coordinates(seed:int,n:int, *, calibration:bool=False):
    rng=np.random.default_rng(seed)
    X=rng.uniform(-0.90,0.90,size=(n,2))
    if calibration:
        X[:4]=np.array([[-1.,-1.],[-1.,1.],[1.,-1.],[1.,1.]])
    return X

def hidden_response(kind:str,X:np.ndarray):
    if kind=='nonseparable':
        y=np.sin(2.9*X[:,0]*X[:,1])+0.07*X[:,0]
    elif kind=='rational_interaction':
        y=1./(1.+0.7*X[:,0]*X[:,1])+0.03*X[:,1]
    elif kind=='additive_null':
        y=0.9*X[:,0]+0.3*X[:,1]
    else:raise ValueError(kind)
    return y


def observed_world(kind:str,seed:int,n:int,*,calibration:bool=False):
    X=observed_coordinates(seed,n,calibration=calibration)
    return X, hidden_response(kind,X)


def evaluate():
    catalogue={op for ops in FunctionLanguageBirthEngine().contract()['candidate_operations'].values() for op in ops}
    assert 'OBSERVATION_BORN_MULTIVARIATE_INTERACTION' not in catalogue
    assert 'OBSERVATION_BORN_MULTIVARIATE_INTERACTION' not in set(('square','sin','cos','tanh','abs','mul','add','sub'))
    observations=[]
    with TemporaryDirectory() as tmp:
        for mode in ('nonseparable','rational_interaction','additive_null'):
            for run in range(8):
                seed=911+run*50+len(mode)*100
                X,y=observed_world(mode,seed,280,calibration=True)
                Xtest=observed_coordinates(seed+100000,180)
                brain=AtlasGenesisBrain(Path(tmp)/f'brain_{mode}_{run}.json')
                assert not brain.state['nodes'] and not brain.state['junctions']
                proposal=brain.propose(2,search_budget=26, exploration_budget=6,
                                       observed_X=X,observed_y=y,operator_birth_budget=13)
                baseline=brain.fit_and_freeze(X,y,proposal,validation_indices=np.arange(len(y))[::5])
                p_base=brain.predict_frozen(baseline['frozen'],Xtest)
                born=brain.invent_observational_operator(X,y,search_budget=10,
                                    episode_id=f'{mode}-{run}',min_validation_gain=0.03,
                                    legacy_programs=proposal['programs'])
                if born['status']=='FROZEN_RESEARCH_LOCAL_OPERATOR':
                    p_new=brain.predict_invented_operator(born,Xtest)
                else:p_new=p_base
                # Test outcomes are computed ONLY after both frozen predictions.
                # Precommit the two prediction vectors without knowing test Y.
                prediction_receipt_digest=hashlib.sha256(
                    np.ascontiguousarray(np.column_stack((p_base,p_new)),dtype='<f8').tobytes()
                ).hexdigest()
                ytest=hidden_response(mode,Xtest)
                row={'mode':mode,'run':run,'train_seed':seed,'test_seed':seed+100000,
                     'test_size':len(Xtest),'frozen_prediction_vectors_sha256':prediction_receipt_digest,
                     'baseline_rmse':float(np.sqrt(np.mean((p_base-ytest)**2))),
                     'learned_rmse':float(np.sqrt(np.mean((p_new-ytest)**2))),
                     'new_operator_status':born['status'],
                     'order':born['order'],'axes':born['axis_pair'],
                     'inner_gain':born['relative_inner_gain'],
                     'born_digest':born['digest'],
                     'prior_base_frozen_digest':baseline['frozen']['digest']}
                assert born['test_targets_read'] is False
                assert born['external_world_attestation'] is False
                assert born['scientific_law_promotion'] is False
                if born['status']=='FROZEN_RESEARCH_LOCAL_OPERATOR':
                    mutated={**born,'coefficients':[0]*len(born['coefficients'])}
                    try:brain.predict_invented_operator(mutated,Xtest);raise AssertionError('tampered operator accepted')
                    except ValueError:pass
                    Xoutside=Xtest[:3].copy();Xoutside[0,int(born['axis_pair'][0])]=5.0
                    try:brain.predict_invented_operator(born,Xoutside);raise AssertionError('extrapolating out of bounds accepted')
                    except ValueError:pass
                record=brain.remember_invented_operator(born)
                assert record['status']=='NEW_RESEARCH_OPERATOR_REMEMBERED'
                again=brain.remember_invented_operator(born)
                assert again['status']=='RESEARCH_OPERATOR_ALREADY_RECORDED'
                restored=AtlasGenesisBrain(brain.path)
                assert len(restored.state['born_operator_research_receipts'])==1
                assert restored.state['digest']==brain.state['digest']
                observations.append(row)
                print(mode,run,'baseline',round(row['baseline_rmse'],6),'born',round(row['learned_rmse'],6),born['status'],born['order'],flush=True)
    summary={}
    for mode in ('nonseparable','rational_interaction','additive_null'):
        sub=[x for x in observations if x['mode']==mode]
        summary[mode]={'baseline_pooled_rmse':float(np.sqrt(np.mean([x['baseline_rmse']**2 for x in sub]))),
                       'learned_pooled_rmse':float(np.sqrt(np.mean([x['learned_rmse']**2 for x in sub]))),
                       'born_count':sum(x['new_operator_status']=='FROZEN_RESEARCH_LOCAL_OPERATOR' for x in sub),
                       'run_count':len(sub),
                       'wins':sum(x['learned_rmse']<x['baseline_rmse']-1e-10 for x in sub)}
    for mode,row in summary.items():
        sub=[x for x in observations if x['mode']==mode]
        diffs=np.asarray([x['baseline_rmse']**2-x['learned_rmse']**2 for x in sub])
        boot=np.random.default_rng(932018)
        bs=np.mean(diffs[boot.integers(0,len(diffs),size=(10000,len(diffs)))],axis=1)
        row['paired_mse_gain_mean']=float(diffs.mean())
        row['paired_bootstrap_95pct_interval']=[float(v) for v in np.quantile(bs,[0.025,0.975])]
    return {'schema':'atlas-observational-operator-invention-experiment/v1',
            'status':'COMPLETED_SYNTHETIC_EVALUATION',
            'source_release':'F8_RESTORED_UNIFIED_LAWSPACE_2026-10-09',
            'world_attestation':False,'new_scientific_law_verified':False,
            'mathematical_novelty_claim':False,
            'original_genesis_search_unchanged':True,
            'old_named_operation_invention_unchanged':True,
            'operator_in_shared_genesis_space_not_parallel_engine':True,
            'predeclared_seeds':True,'test_targets_used_for_selection':False,
            'results':observations,'summary':summary}

if __name__=='__main__':
    out=evaluate()
    here=Path(__file__).resolve().parent.parent
    target=here/'EMPIRICAL_OPERATOR_INVENTION_EXPERIMENT_RECEIPT.json'
    target.write_text(json.dumps(out,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    print(json.dumps(out['summary'],indent=2))


def evaluate_default_operator_birth_extension(root: Path | None = None) -> dict:
    """F22: the same native invention API in 1D/3D and authenticated physical data.

    The physical experiment is a RETROSPECTIVE 280/120 split of the already
    published device trace, not an independent instrument run or untouched
    physical discovery.  Prediction hashes are computed before the scoring
    targets are used by the evaluator; this is program-order isolation only.
    """
    from source.lawspace.schema import digest_payload
    from source.lawspace.scientific_data_ingestion import ScientificDataIngestionOwner
    from evaluation.genesis_neurostructural_birth_experiment import prepare_ferroelectric_pulse_observations
    from itertools import combinations
    from tempfile import TemporaryDirectory
    root=Path(root or Path(__file__).resolve().parents[1])

    def rmse(pred,truth):
        return float(np.sqrt(np.mean(np.square(np.asarray(pred)-np.asarray(truth)))))
    cases=[]
    with TemporaryDirectory() as temp:
        for label,dimensions,train_count,total,seed in (
            ('UNIVARIATE_CURVATURE',1,170,240,39),
            ('THREE_AXIS_IRREDUCIBLE_INTERACTION',3,220,320,471),
            ('AFFINE_NEGATIVE_CONTROL',3,220,320,472),
        ):
            rng=np.random.default_rng(seed)
            x=rng.uniform(-.7,.7,(total,dimensions)) if dimensions==1 else rng.uniform(-.85,.85,(total,dimensions))
            def measured(features):
                if label=='UNIVARIATE_CURVATURE':
                    return .6+3*np.square(features[:,0])
                if label=='THREE_AXIS_IRREDUCIBLE_INTERACTION':
                    return 1.5*features[:,0]*features[:,1]*features[:,2]+.08*features[:,1]
                return .35+.7*features[:,0]-.2*features[:,1]+.3*features[:,2]
            train_x=x[:train_count]; train_y=measured(train_x)
            brain=AtlasGenesisBrain(Path(temp)/f'{label}.json')
            born=brain.invent_observational_operator(train_x,train_y,search_budget=12,
                validation_style='CHRONOLOGICAL',episode_id=label)
            affine=np.linalg.lstsq(np.column_stack([np.ones(train_count),train_x]),train_y,rcond=None)[0]
            p_affine=np.column_stack([np.ones(total-train_count),x[train_count:]])@affine
            p_born=(brain.predict_invented_operator(born,x[train_count:])
                    if born['status']=='FROZEN_RESEARCH_LOCAL_OPERATOR' else p_affine)
            baseline_pair=None
            if dimensions==3:
                def design(q):
                    return np.column_stack([np.ones(len(q)),q,*[
                        q[:,a]*q[:,b] for a,b in combinations(range(3),2)]])
                w=np.linalg.lstsq(design(train_x),train_y,rcond=None)[0]
                baseline_pair=design(x[train_count:])@w
            frozen_digest=hashlib.sha256(np.column_stack(
                [p_affine,p_born] + ([baseline_pair] if baseline_pair is not None else [])
            ).astype('<f8').tobytes()).hexdigest()
            # The synthetic generator is invoked on the held-out inputs only now.
            target=measured(x[train_count:])
            brain.remember_invented_operator(born)
            if born['status']=='FROZEN_RESEARCH_LOCAL_OPERATOR':
                snapshot=brain.export_semantic_knowledge_snapshot()
                cold=AtlasGenesisBrain(Path(temp)/f'{label}-cold.json')
                cold.restore_semantic_knowledge_snapshot(snapshot)
                preserved=cold.state['born_operator_research_receipts'][0]
                replay=cold.predict_invented_operator(preserved,x[train_count:])
                if not np.array_equal(p_born,replay):
                    raise AssertionError('invented mathematical semantics changed after cold restore')
            else:
                # Negative results are research memory, not portable executable
                # semantics; semantic restore intentionally excludes them.
                assert brain.state['born_operator_research_receipts'][0]['digest']==born['digest']
            row={'case':label,'dataset_class':'SYNTHETIC_MATHEMATICAL_CONTROL',
                'training_count':train_count,'holdout_count':len(target),'born_status':born['status'],
                'operator_arity':born['operator_arity'],'operator_axis_indices':born['axis_tuple'],
                'operator_order':born['order'],'born_digest':born['digest'],
                'frozen_predictions_sha256':frozen_digest,'affine_rmse':rmse(p_affine,target),
                'born_rmse':rmse(p_born,target),
                'pairwise_complete_baseline_rmse':rmse(baseline_pair,target) if baseline_pair is not None else None,
                'negative_operator_preserved':born['status']!='FROZEN_RESEARCH_LOCAL_OPERATOR',
                'memory_replay_equal':True,'fresh_world_evidence':False}
            cases.append(row)

        prior=json.loads((root/'reports'/'ATLAS_FERROELECTRIC_400_PULSE_CURRENT.json').read_text(encoding='utf-8'))
        owner=ScientificDataIngestionOwner(root)
        contract=prior['measurement_contract']
        physical=prepare_ferroelectric_pulse_observations(owner,columns={
            'pulse_level_column':contract['pulse_column'],
            'time_column':contract['time_column'],
            'current_column':contract['current_column'],
            'pulse_origin_s':contract['time_origin_s'],
            'baseline_correction':contract['baseline_correction']['method'],
            'baseline_training_pulses':contract['baseline_correction']['training_pulses'],
        })
        if not (physical['pulse_sha256']==contract['pulse_sha256'] and
                physical['measurement_sha256']==contract['measurement_sha256']):
            raise ValueError('physical data content drifted from authenticated F22 measurement contract')
        u=np.asarray(physical['input'],float)
        # Input-only causal coordinates: no measured future photocurrent enters X.
        x=np.column_stack([u,np.r_[u[0],u[:-1]],
            np.r_[u[0],u[0],u[:-2]],np.r_[u[0],u[0],u[0],u[:-3]]])
        train=280
        historical_response=np.asarray(physical['response'],float)*1e9  # A -> nA
        known_y=historical_response[:train].copy()
        born=AtlasGenesisBrain(Path(temp)/'historical-physical.json').invent_observational_operator(
            x[:train],known_y,search_budget=18,validation_style='CHRONOLOGICAL',
            episode_id='ER-MNO3-HISTORICAL-280-120-CHECK')
        null_coeff=np.linalg.lstsq(np.column_stack([np.ones(train),x[:train]]),known_y,rcond=None)[0]
        affine_prediction=np.column_stack([np.ones(len(x)-train),x[train:]])@null_coeff
        p_birth=affine_prediction
        if born['status']=='FROZEN_RESEARCH_LOCAL_OPERATOR':
            p_birth=AtlasGenesisBrain.predict_invented_operator(born,x[train:])
        ar_coeff=np.linalg.lstsq(np.column_stack([np.ones(train-1),u[1:train],known_y[:-1]]),
                                known_y[1:],rcond=None)[0]
        last=float(known_y[-1]);p_ar=[]
        for value in u[train:]:
            last=float(np.array([1.0,value,last])@ar_coeff)
            p_ar.append(last)
        p_const=np.full(len(x)-train,float(np.mean(known_y)))
        forecast_matrix=np.column_stack([affine_prediction,p_birth,p_ar,p_const]).astype('<f8')
        forecast_hash=hashlib.sha256(forecast_matrix.tobytes()).hexdigest()
        # The holdout was PUBLISHED BEFORE this program, so this is NOT blind
        # WORLD evidence even though the scoring operation follows the freeze.
        heldout_response=historical_response[train:]
        real={'dataset':'ErMnO3_Chong_2026_400_measured_pulses',
              'dataset_class':'RETROSPECTIVE_PUBLISHED_PHYSICAL_DATA',
              'artifact_sha256':prior['artifact_sha256'],
              'history_count':train,'historical_holdout_count':len(heldout_response),
              'operator_search_budget':18,'operator_birth_status':born['status'],
              'operator_arity':born['operator_arity'],'born_digest':born['digest'],
              'inner_gain':born['relative_inner_gain'],
              'chronological_internal_audit_gain':born['historical_audit_relative_gain'],
              'predictions_sha256_pre_scoring':forecast_hash,
              'affine_rmse_nA':rmse(affine_prediction,heldout_response),
              'born_or_fallback_rmse_nA':rmse(p_birth,heldout_response),
              'ar1_recursive_rmse_nA':rmse(p_ar,heldout_response),
              'constant_rmse_nA':rmse(p_const,heldout_response),
              'operator_selected_for_publication':False,
              'archived_pulse_series_is_new_independent_world':False,
              'future_physical_responses_obtained':False,
              'negative_result_retained':born['status']!='FROZEN_RESEARCH_LOCAL_OPERATOR'}
    report={'schema':'atlas-f22-default-operator-birth-cross-domain/v1',
            'status':'COMPLETE_RESEARCH_LOCAL_EVIDENCE_WITH_EXTERNAL_WORLD_PENDING',
            'reuses_existing_api':'AtlasGenesisBrain.invent_observational_operator',
            'new_owner_created':False,
            'synthetic_controls':cases,'published_physical_retrospective':real,
            'independent_physical_experiment_status':'NOT_RUN_NO_FRESH_MEASUREMENTS',
            'openroad_external_experiment_status':'NOT_RUN_BACKEND_UNAVAILABLE',
            'claim_boundary':{
                'new_operator_class_in_atlas_executable':True,
                'unprecedented_mathematical_operation_invented':False,
                'new_physical_law_verified':False,
                'independent_device_validation_performed':False,
                'historic_physical_holdout_is_independent_WORLD':False,
                'prospective_experiment_win_proven':False}}
    report['digest']=digest_payload(report)
    return report


def write_default_operator_birth_extension(root:Path | None=None) -> dict:
    root=Path(root or Path(__file__).resolve().parents[1])
    record=evaluate_default_operator_birth_extension(root)
    target=root/'reports'/'ATLAS_F22_AUTONOMOUS_OPERATOR_BIRTH_CURRENT.json'
    target.write_text(json.dumps(record,ensure_ascii=False,sort_keys=True,indent=2)+'\n',encoding='utf-8')
    return record
