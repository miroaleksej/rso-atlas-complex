"""Independent protection/compatibility checks for unified Genesis algebra.

Synthetic analytic probes are only EXTERNAL evaluation, never scientific memory
or pretrained neural weights. Does not modify tests/, data/, or canonical state.
"""
from __future__ import annotations
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from source.lawspace.cognitive_genesis import AtlasGenesisBrain, token, calc, fingerprint


def run():
    with TemporaryDirectory() as path:
        X=np.linspace(0.4,2.0,90)[:,None]
        val=np.arange(0,len(X),5)
        brain=AtlasGenesisBrain(Path(path)/'brain.json')
        assert not brain.state['nodes'] and not brain.state['junctions']
        assert not brain.state['training_archive_loaded']
        assert not brain.state['pretrained_weights_loaded']
        assert not brain.state['external_sci_knowledge_loaded']
        cases={
            'reciprocal-square':2/X[:,0]**2,
            'exponential':np.exp(X[:,0]),
            'logarithm':np.log(X[:,0]),
            'polynomial':X[:,0]**2,
        }
        results={}
        for name,y in cases.items():
            original=brain.propose(1,search_budget=26,exploration_budget=6,
                                   observed_X=X,observed_y=y,operator_birth_budget=0)
            joint=brain.propose(1,search_budget=26,exploration_budget=6,
                                observed_X=X,observed_y=y,operator_birth_budget=13)
            assert len(original['programs'])==26
            assert len(joint['programs'])<=39
            assert [token(p) for p in joint['programs'][:26]]==[token(p) for p in original['programs']]
            assert joint['mathematical_invention_language_birth_digest']
            assert joint['legacy_search_candidates_preserved']==26
            f0=brain.fit_and_freeze(X,y,original,validation_indices=val)
            f1=brain.fit_and_freeze(X,y,joint,validation_indices=val)
            xf=np.linspace(0.45,1.95,40)[:,None]
            old_pred=brain.predict_frozen(f0['frozen'],xf)
            new_pred=brain.predict_frozen(f1['frozen'],xf)
            ground={'reciprocal-square':2/xf[:,0]**2,
                    'exponential':np.exp(xf[:,0]),
                    'logarithm':np.log(xf[:,0]),
                    'polynomial':xf[:,0]**2}[name]
            old_rmse=float(np.sqrt(np.mean((old_pred-ground)**2)))
            new_rmse=float(np.sqrt(np.mean((new_pred-ground)**2)))
            if name in ('reciprocal-square','exponential','logarithm'):
                assert new_rmse<old_rmse, (name,old_rmse,new_rmse)
            assert f1['frozen']['target_access_before_freeze'] is False
            assert f1['frozen']['world_attestation'] is False
            assert f1['frozen']['mathematical_invention_language_birth_digest']==joint['mathematical_invention_language_birth_digest']
            try:
                corrupted=dict(f1['frozen']);corrupted['coefficients']=[1.0]
                brain.predict_frozen(corrupted,xf)
                raise AssertionError('unbound frozen coefficients accepted')
            except ValueError:pass
            results[name]={'old_rmse':old_rmse,'unified_rmse':new_rmse,
                           'winner_expression':f1['frozen']['program'],
                           'born_candidates':joint['additional_operator_birth_candidates']}
        # A new mathematical representation can be serialized without changing
        # old memorized program format or the sealed scientific ledger.
        p=brain.propose(1,search_budget=26,exploration_budget=6,
                         observed_X=X,observed_y=np.exp(X[:,0]))
        f=brain.fit_and_freeze(X,np.exp(X[:,0]),p,validation_indices=val)
        brain.learn(p,f,episode_id='UNIFIED-OBSERVATION-ONLY',observation_count=len(X))
        brain.save()
        restored=AtlasGenesisBrain(brain.path)
        assert restored.state['digest']==brain.state['digest']
        assert len(restored.state['junctions'])>=1
        assert not restored.state['external_sci_knowledge_loaded']
        return {'status':'PASS_GENESIS_UNIFIED_LAWSPACE_QUALIFICATION',
                'legacy_candidates_preserved':True,
                'operator_language_owned_by':'MathematicalInvention.FunctionLanguageBirthEngine',
                'no_preloaded_laws':True,
                'no_WORLD_or_law_promotion':True,
                'memory_roundtrip':True,
                'cases':results}

if __name__=='__main__':
    print(json.dumps(run(),ensure_ascii=False,indent=2))
