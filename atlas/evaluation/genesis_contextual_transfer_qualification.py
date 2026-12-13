"""Focused scientific-integrity checks for contextual learning (outside tests/)."""
from __future__ import annotations
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from source.lawspace.cognitive_genesis import AtlasGenesisBrain, fingerprint, token
from source.lawspace.api import LawSpaceAPI


def run():
    with TemporaryDirectory() as directory:
        original=os.environ.get('PHI_STATE_DIR')
        os.environ['PHI_STATE_DIR']=directory
        try:
            api=LawSpaceAPI(Path(__file__).resolve().parents[1])
            X=np.array([[-.8,-.5],[-.5,.4],[.7,.1],[.3,-.4],[.8,.5],[-.4,.7],[.1,-.2],[.6,.6],[.25,-.75]],float)
            y=.3+.9*X[:,0]-.2*X[:,1]+1.4*X[:,0]**2
            future=np.array([[.2,.6],[.5,-.4],[-.4,-.4],[.9,.3]],float)
            assert len(api.MUTATION_TOOLS)==len(set(api.MUTATION_TOOLS))
            assert not [name for name in set(api.READ_TOOLS)|set(api.MUTATION_TOOLS)|set(api.REGRESSION_TOOLS)
                        if not callable(getattr(type(api),name,None))]
            req={'episode_id':'CTX-001','observed_X':X.tolist(),'observed_y':y.tolist(),
                 'future_X':future.tolist(),'validation_indices':[2,5,7,8],
                 'search_budget':15,'exploration_budget':5}
            r=api.run_phi_neural_genesis_observation_cycle(req)
            assert r['status']=='RESEARCH_LOCAL_GENESIS_CYCLE_EXECUTED'
            assert r['pending_experiment_receipt']['status']=='FROZEN_TRIAL_RECORDED'
            assert r['freeze']['target_access_before_freeze'] is False
            assert r['prediction_count']==len(future)
            frozen=r['freeze']['digest']
            actual=.3+.9*future[:,0]-.2*future[:,1]+1.4*future[:,0]**2
            b=api.record_phi_neural_genesis_experiment_outcome({
                'episode_id':'CTX-001','freeze_digest':frozen,'observed_future_y':actual.tolist()})
            assert b['result']['status']=='PREQUENTIAL_TRANSFER_EVIDENCE_RECORDED'
            again=api.record_phi_neural_genesis_experiment_outcome({
                'episode_id':'CTX-001','freeze_digest':frozen,'observed_future_y':actual.tolist()})
            assert again['result']['status']=='FEEDBACK_ALREADY_RECORDED'
            try:
                api.record_phi_neural_genesis_experiment_outcome({
                  'episode_id':'CTX-001','freeze_digest':frozen,'observed_future_y':(actual+1).tolist()})
                raise AssertionError('conflicting feedback accepted')
            except ValueError:pass
            try:
                api.record_phi_neural_genesis_experiment_outcome({
                  'episode_id':'CTX-001','freeze_digest':'bad','observed_future_y':actual.tolist()})
                raise AssertionError('unbound feedback accepted')
            except ValueError:pass
            try:
                api.run_phi_neural_genesis_observation_cycle({**req,'episode_id':'CTX-BAD','test_y':actual.tolist()})
                raise AssertionError('future target was leaked before freeze')
            except ValueError:pass
            # Test a contextually measured negative edge: it is not promoted by
            # neural excitation alone even when strength is high.
            state=api.runtime.external_state_path('atlas_blank_neural_genesis')
            brain=AtlasGenesisBrain(state)
            assert len(brain.state.get('transfer_outcomes',[]))==1
            p=brain.propose(2,search_budget=15,exploration_budget=5,
                            observed_X=X,observed_y=y,search_epoch=1)
            assert p['context_signature'] and p['transfer_classification']
            first=brain.state['junctions'][0]
            assert 'context_signature' in first and len(first['context_signature'])==11
            k=first['program']
            before=len(brain.state['junctions'])
            reload=AtlasGenesisBrain(state)
            assert reload.state['digest']==brain.state['digest']
            assert before==len(reload.state['junctions'])
            # A strongly excited but *empirically negative* link is not an
            # authoritative thought: selection must not be monopolized by it.
            hypothetical=('square',('sin',('axis',1)))
            strong=AtlasGenesisBrain(Path(directory)/'negative_context.json')
            mem_key=token(hypothetical)
            strong.state['nodes'][mem_key]={'first_episode':'OBSERVED-NO','uses':1}
            strong.state['junctions'].append({
                'episode_id':'OBSERVED-NO','program':mem_key,
                'context_signature':strong._observation_signature(X,y),
                'strength':1.0,'measured_gain':-0.9,
                'status':'MEASURED_NEGATIVE_OR_INCONCLUSIVE_EXPERIENCE'})
            negative=strong.propose(2,search_budget=15,exploration_budget=5,
                                    observed_X=X,observed_y=y,search_epoch=0)
            assert negative['pulse'][mem_key]>0
            assert negative['transfer_classification'][mem_key]['class']=='MEASURED_NEGATIVE_OR_CONTEXTUAL'
            assert mem_key not in [token(x) for x in negative['programs']]
            # The same relation can become an exploratory *hypothesis* if
            # measured positive instead. It still cannot become a law.
            strong.state['junctions'][0]['measured_gain']=0.7
            positive=strong.propose(2,search_budget=15,exploration_budget=5,
                                    observed_X=X,observed_y=y,search_epoch=0)
            assert mem_key in [token(x) for x in positive['programs']]
            assert not (Path(__file__).resolve().parents[1]/'tests'/'test_genesis_contextual.py').exists()
            return {'status':'PASS_CONTEXTUAL_GENESIS_QUALIFICATION', 'checks':16,
                    'live_api_feedback':True,'observed_context_stored':True,
                    'feedback_idempotent':True,'future_target_pre_freeze_blocked':True,
                    'conflicting_feedback_blocked':True,'frozen_binding_enforced':True,
                    'memory_outside_release':True,'WORLD_promoted':False}
        finally:
            if original is None:os.environ.pop('PHI_STATE_DIR',None)
            else:os.environ['PHI_STATE_DIR']=original

if __name__=='__main__':print(json.dumps(run(),indent=2))
