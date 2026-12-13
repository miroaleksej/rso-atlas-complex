"""Focused genesis qualification, deliberately outside Atlas' original tests/."""
from __future__ import annotations
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import numpy as np
from source.lawspace.cognitive_genesis import AtlasGenesisBrain, calc, fingerprint
from source.lawspace.api import LawSpaceAPI


def run():
    with TemporaryDirectory() as d:
        path=Path(d)/'genesis.json'
        a=AtlasGenesisBrain(path)
        b=AtlasGenesisBrain(Path(d)/'control.json',memory_enabled=False)
        assert not a.state['nodes'] and not b.state['nodes']
        assert not a.state['junctions'] and not b.state['junctions']
        assert not a.state['pretrained_weights_loaded']
        X=np.array([[-1.,-.8],[-.6,.1],[-.2,.4],[.4,.2],[.8,-.5],[.9,.7],[-.3,-.7],[.5,.6],[.2,-.2]])
        y=.2+1.1*X[:,0] - .3*X[:,1] + .7*X[:,0]**2
        p=a.propose(2,search_budget=15,exploration_budget=5)
        fitted=a.fit_and_freeze(X,y,p,validation_indices=np.array([2,5,7,8]))
        frozen=fitted['frozen']
        pred=a.predict_frozen(frozen,np.array([[.25,-.4],[.7,.3]]))
        assert len(pred)==2 and np.isfinite(pred).all()
        bad=dict(frozen);bad['coefficients']=[0.]*len(bad['coefficients'])
        try: a.predict_frozen(bad, X[:2]);raise AssertionError('tampered freeze passed')
        except ValueError: pass
        receipt=a.learn(p,fitted,episode_id='GENESIS-TEST',observation_count=len(X))
        assert receipt['worlds_seen']==1
        loaded=AtlasGenesisBrain(path)
        assert loaded.state['digest']==a.state['digest']
        repeat=loaded.learn(p,fitted,episode_id='GENESIS-TEST',observation_count=len(X))
        assert repeat['status']=='EXPERIENCE_ALREADY_RECORDED'
        assert loaded.state['digest']==a.state['digest']
        api=LawSpaceAPI(Path(__file__).resolve().parents[1])
        assert api.get_phi_neural_genesis_contract()['contract']['no_loaded_scientific_knowledge']
        assert not [x for x in set(api.READ_TOOLS)|set(api.MUTATION_TOOLS)|set(api.REGRESSION_TOOLS) if not callable(getattr(type(api),x,None))]
        assert not (Path(__file__).resolve().parents[1]/'tests'/'test_genesis.py').exists()
        return {'status':'PASS_GENESIS_INTEGRITY','case_count':8,'blank_start':True,
            'frozen_tamper_rejected':True,'replay_idempotent':True,
            'restored_state_exact':True,'api_complete':True}

if __name__=='__main__':print(json.dumps(run(),indent=2))
