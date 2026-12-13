"""Prospective matched-budget Genesis contextual-transfer experiment: no pretraining.

The hidden worlds are PROCEDURALLY GENERATED, not independently attested
physical experiments. The oracle receives its own seed and never passes its
private equation parameters to the brain. Test responses are calculated only
AFTER both prediction vectors have been frozen and digest-bound.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import tempfile
from pathlib import Path

import numpy as np
from source.lawspace.cognitive_genesis import AtlasGenesisBrain, calc, emit_programs, fingerprint, model_fit, model_predict, token, to_tuple, depth

PROTOCOL = {'schema':'atlas-blank-genesis-contextual-transfer/v1', 'seed':20270119,
 'development_worlds':24,'stationary_test_worlds':24,'shifted_test_worlds':16,
 'initial_samples':5,'active_samples':4,'hidden_samples':80,
 'candidate_budget':15,'novelty_budget':5,'world_axis_count':2,
 'scoring':'PAIRED_PREQUENTIAL_HIDDEN_RMSE','no_pretrained_data':True,
 'no_holdout_refit':True,'matched_world_queries':True,
 'worlds_synthetic_not_independent_world_attestation':True}


def _stable_seed(tag:str)->int:
 return int(hashlib.sha256((str(PROTOCOL['seed'])+'|'+tag).encode()).hexdigest()[:15],16)


class PrivateWorld:
    """Law expression and coefficients never appear in brain inputs."""
    def __init__(self, identifier:int, *, shifted: bool=False):
        self.id=identifier
        rng=np.random.default_rng(_stable_seed('world:'+str(identifier)))
        lib=[]; gen=emit_programs(PROTOCOL['world_axis_count'])
        for _ in range(85): lib.append(next(gen))
        # Predeclared stationary / shifted regimes, not chosen from results.
        # Expression probabilities are intentionally unknown to the agent.
        ids=[4,5,6,8,11,14,17,20,26,34,45,57,69,81]
        if shifted: ids=[j for j in range(30,85,5)]
        probs=(np.arange(1,len(ids)+1)**-1.12).astype(float)
        probs/=probs.sum()
        ix=int(rng.choice(len(ids),p=probs))
        self.expr=lib[ids[ix]]
        self.coeff=rng.normal(size=4)
        self.coeff[3]=rng.choice([-1,1])*rng.uniform(.55,1.75)
        self.shifted=shifted

    def response(self, X:np.ndarray)->np.ndarray:
        X=np.asarray(X,float)
        # Fixed world noise is not applied to hidden query; this isolates
        # structural forecasting error from measurement-noise randomness.
        return model_predict(X,calc(self.expr,X),self.coeff)


def proposal_disagreement(brain:AtlasGenesisBrain, proposals:list[tuple], X:np.ndarray,y:np.ndarray, pool:np.ndarray)->np.ndarray:
    candidates=[]
    for expr in proposals:
        try:
            c=model_fit(X,y,calc(expr,X))
            q=model_predict(pool,calc(expr,pool),c)
            if np.all(np.isfinite(q)):candidates.append(q)
        except (FloatingPointError, np.linalg.LinAlgError, ValueError):pass
    if len(candidates)<2:return np.var(pool,axis=1)
    return np.var(np.stack(candidates),axis=0) + .001*np.sum(np.square(pool),axis=1)


def run_world(brain:AtlasGenesisBrain, control:AtlasGenesisBrain, world:PrivateWorld,
              *, learn:bool, diagnostic:bool=True)->dict:
    rng=np.random.default_rng(_stable_seed('actions:'+str(world.id)))
    xi=rng.uniform(-1,1,size=(PROTOCOL['initial_samples'], PROTOCOL['world_axis_count']))
    yi=world.response(xi)
     # Initial observations: choose actions using the *shared fixed generic search*.
    # Neither learned policy can bias the measurements seen by the other.
    common=AtlasGenesisBrain(Path('/nonexistent-genesis-baseline'),memory_enabled=False)
    reference=common.propose(PROTOCOL['world_axis_count'],search_budget=PROTOCOL['candidate_budget'],exploration_budget=PROTOCOL['novelty_budget'])
    action_trace=[]
    for j in range(PROTOCOL['active_samples']):
        pool=rng.uniform(-1,1,size=(64,2))
        variance=proposal_disagreement(common,reference['programs'],xi,yi,pool)
        ix=int(np.argmax(variance))
        x=pool[ix:ix+1]; y=world.response(x)
        action_trace.append({'step':j,'selected_action':list(map(float,x[0])), 'uncertainty':float(variance[ix])})
        xi=np.concatenate((xi,x));yi=np.concatenate((yi,y))
    # Both agents get precisely the same observed data and equal candidate budgets.
    p=brain.propose(PROTOCOL['world_axis_count'],search_budget=PROTOCOL['candidate_budget'],
                    exploration_budget=PROTOCOL['novelty_budget'], observed_X=xi, observed_y=yi,search_epoch=world.id)
    c=control.propose(PROTOCOL['world_axis_count'],search_budget=PROTOCOL['candidate_budget'],
                      exploration_budget=PROTOCOL['novelty_budget'],observed_X=xi,observed_y=yi,search_epoch=world.id)
    v=np.array([2,5,7,8], dtype=int)
    a=brain.fit_and_freeze(xi,yi,p,validation_indices=v)
    b=control.fit_and_freeze(xi,yi,c,validation_indices=v)
    Xt=rng.uniform(-1,1,size=(PROTOCOL['hidden_samples'],2))
    # Store predictions and their digests BEFORE asking the oracle for targets.
    ap=brain.predict_frozen(a['frozen'],Xt)
    bp=control.predict_frozen(b['frozen'],Xt)
    pr={'world':world.id,'X_sha256':hashlib.sha256(Xt.astype('<f8').tobytes()).hexdigest(),
        'treated_prediction_sha256':hashlib.sha256(ap.astype('<f8').tobytes()).hexdigest(),
        'control_prediction_sha256':hashlib.sha256(bp.astype('<f8').tobytes()).hexdigest(),
        'treated_freeze_digest':a['frozen']['digest'],'control_freeze_digest':b['frozen']['digest'],
        'target_access_before_freeze':False}
    pr['digest']=fingerprint(pr)
    true=world.response(Xt)
    amse=float(np.mean((ap-true)**2)); bmse=float(np.mean((bp-true)**2))
    transfer_receipt=None
    if learn:
        brain.learn(p,a,episode_id='GENESIS-'+str(world.id),observation_count=len(yi))
        transfer_receipt=brain.observe_transfer_outcome(
            episode_id='GENESIS-'+str(world.id), prior_context=p['context_signature'],
            program=a['frozen']['program'],treated_mse=amse,control_mse=bmse,
            freeze_digest=a['frozen']['digest'])
    # Control does not write memory between worlds; normal within-world fitting
    # remains identical. No test target is used in synaptic updates.
    return {'world_id':world.id,'phase':'shift' if world.shifted else 'stationary',
        'treated_rmse':float(np.sqrt(amse)),'control_rmse':float(np.sqrt(bmse)),
        'delta_mse':bmse-amse,
        'treated_expression':a['frozen']['program'],'control_expression':b['frozen']['program'],
        'hidden_oracle_expression':token(world.expr), # Audit field revealed ONLY in report after scoring
        'same_observations':True,'prediction_freezes':pr,
        'treated_evaluated_programs':a['frozen']['evaluated_programs'],
        'control_evaluated_programs':b['frozen']['evaluated_programs'],
        'contextual_transfer':p['transfer_classification'],
        'transfer_receipt':transfer_receipt,
        'chosen_actions':action_trace if diagnostic else [],
        'brain_memory_nodes_after':len(brain.state['nodes']),
        'brain_memory_junctions_after':len(brain.state['junctions'])}


def bootstrap_ci(deltas:np.ndarray,seed:int=5703)->list[float]:
    rng=np.random.default_rng(seed)
    n=len(deltas)
    draws = np.mean(deltas[rng.integers(0,n,size=(2000,n))],axis=1)
    return [float(np.quantile(draws,.025)),float(np.quantile(draws,.975))]


def run(output:Path)->dict:
  output=Path(output);output.mkdir(exist_ok=True,parents=True)
  experiment_dir=output/'external_blank_memory'
  experiment_dir.mkdir(exist_ok=True)
  treatment=AtlasGenesisBrain(experiment_dir/'treatment.json',memory_enabled=True)
  control=AtlasGenesisBrain(experiment_dir/'control_never_persisted.json',memory_enabled=False)
  assert treatment.state['nodes']=={} and treatment.state['junctions']==[]
  assert control.state['nodes']=={} and control.state['junctions']==[]
  initial=fingerprint({'treated':treatment.state,'control':control.state})
  rows=[]
  for i in range(PROTOCOL['development_worlds']):
      rows.append(run_world(treatment,control,PrivateWorld(i),learn=True,diagnostic=False))
  # State is now learned exclusively from developmental observations.
  dev_state=treatment.state['digest']
  for i in range(PROTOCOL['development_worlds'],PROTOCOL['development_worlds']+PROTOCOL['stationary_test_worlds']):
      rows.append(run_world(treatment,control,PrivateWorld(i),learn=True,diagnostic=(i<27)))
  for i in range(PROTOCOL['development_worlds']+PROTOCOL['stationary_test_worlds'],sum(PROTOCOL[k] for k in ('development_worlds','stationary_test_worlds','shifted_test_worlds'))):
      rows.append(run_world(treatment,control,PrivateWorld(i,shifted=True),learn=True,diagnostic=(i<51)))
  groups={}
  for label, rs in [('development',rows[:24]),('stationary_test',rows[24:48]),('shifted_test',rows[48:])]:
      a=np.array([x['treated_rmse'] for x in rs]); b=np.array([x['control_rmse'] for x in rs]); d=np.array([x['delta_mse'] for x in rs])
      groups[label]={'n':len(rs),'treated_mean_rmse':float(a.mean()),'control_mean_rmse':float(b.mean()),
         'treated_pooled_rmse':float(np.sqrt(np.mean(a*a))), 'control_pooled_rmse':float(np.sqrt(np.mean(b*b))),
         'mean_delta_mse_control_minus_treatment':float(d.mean()),'improved_world_fraction':float(np.mean(d>0)),
         'bootstrap_95_delta_mse':bootstrap_ci(d)}
  # Exact reboot verifies persistent external neuronal memory vs genesis reset.
  restored=AtlasGenesisBrain(experiment_dir/'treatment.json')
  restore_match=restored.state['digest']==treatment.state['digest']
  # Causal lesion: kill learned junctions, preserve all other components.
  lesioned=AtlasGenesisBrain(experiment_dir/'lesion.json',memory_enabled=False)
  lesioned.state=json.loads(json.dumps(treatment.state))
  lesioned.state['junctions']=[]
  test_probe=restored.propose(2,search_budget=15,exploration_budget=5)
  no_mem_probe=lesioned.propose(2,search_budget=15,exploration_budget=5)
  lesion={'original_pulse_top_max':max(test_probe['pulse'].values(),default=0),
          'lesioned_pulse_top_max':max(no_mem_probe['pulse'].values(),default=0),
          'original_proposals':[token(x) for x in test_probe['programs']],
          'lesioned_proposals':[token(x) for x in no_mem_probe['programs']],
          'proposals_diverge': [token(x) for x in test_probe['programs']] != [token(x) for x in no_mem_probe['programs']]}
  report={'schema':'atlas-blank-genesis-contextual-transfer-receipt/v1','status':'COMPLETE_SYNTHETIC_PROOF_OF_CONCEPT_NOT_WORLD_ATTESTED',
   'preregistered_protocol':PROTOCOL,'protocol_digest':fingerprint(PROTOCOL), 'genesis_initial_state_digest':initial,
   'development_end_state_digest':dev_state,
   'result':groups, 'final_memory':{'nodes':len(treatment.state['nodes']), 'junctions':len(treatment.state['junctions']),
          'observations_seen':treatment.state['observations_seen'],'worlds_seen':treatment.state['worlds_seen'],
          'synapse_digest':treatment.state['digest'],'restore_digest_matches':restore_match},
   'lesion':lesion,'world_records':rows,
   'claim_boundary':{'historical_scientific_atlas_kb_loaded':False,'pretrained_weights_loaded':False,
                     'scientific_discovery_proved':False,'agi_proved':False,'independently_attested_world':False,
                     'world_generator_uses_same_generic_primitive_language':True,
                     'evaluation_target_sequestering_os_enforced':False,
                     'holdout_targets_used_for_training':False,
                     'repeated_worlds_are_generated_randomly_and_not_manually_selected':True,
                     'online_test_outcomes_update_only_future_episodes':True,
                     'equal_candidate_budget':True,'same_active_queries_from_shared_control':True,
                     'research_conclusion':'MATCHED_ACTION_PAIRED_ABLATION_ONLY'}}
  report['digest']=fingerprint(report)
  (output/'GENESIS_EXPERIMENT_RECEIPT.json').write_text(json.dumps(report,ensure_ascii=False,indent=2,sort_keys=True)+'\n',encoding='utf-8')
  return report

if __name__=='__main__':
  ap=argparse.ArgumentParser();ap.add_argument('--output',required=True);ap.add_argument('--seed',type=int,default=20270119);args=ap.parse_args()
  PROTOCOL['seed']=args.seed
  r=run(Path(args.output))
  print(json.dumps({'summary':r['result'],'final_memory':r['final_memory'],'lesion':{k:v for k,v in r['lesion'].items() if 'proposals' not in k},'receipt_digest':r['digest']},ensure_ascii=False,indent=2))
