"""Neural AST topology birth: preregistered synthetic family comparison, research only.

Neuron field and disabled-neuron control receive same calibration observations and
same finite number of expression evaluations. Old Atlas prediction is retained.
The future responses are generated ONLY after all freeze receipts and future
prediction vectors exist. Neither procedure receives a law name or hidden law.
"""
from __future__ import annotations
from pathlib import Path
import hashlib,json,os,tempfile
import numpy as np
from source.lawspace.cognitive_genesis import AtlasGenesisBrain,fingerprint

FAMILIES=('sin_interaction','cos_interaction','linear','bilinear','three_axis_stress')
SEEDS=(521069,624073,725077,826081)
SEARCH_BUDGET=36
LEGACY_BUDGET=26
EXPLORE_BUDGET=6

def features(seed,n,arity,calibration):
    rng=np.random.default_rng(seed)
    X=rng.uniform(-.82,.82,size=(n,arity)) if calibration else rng.uniform(-.74,.74,size=(n,arity))
    return X

def response(family,X):
    a,b=X[:,0],X[:,1]
    if family=='sin_interaction':return np.sin(a*b)+.05*a
    if family=='cos_interaction':return np.cos(a*b)+.03*b
    if family=='linear':return .9*a+.3*b
    if family=='bilinear':return a*b+.02*a
    if family=='three_axis_stress':return np.sin(a*b-X[:,2])+.03*a
    raise ValueError('unknown world family')

def run():
    raw=[]
    with tempfile.TemporaryDirectory() as tmp:
        for family in FAMILIES:
            arity=3 if family=='three_axis_stress' else 2
            for ix,seed in enumerate(SEEDS):
                train_seed=seed+arity*23
                X=features(train_seed,180,arity,True)
                y=response(family,X)
                future=features(train_seed+900001,120,arity,False)
                brain=AtlasGenesisBrain(Path(tmp)/f'memory_{family}_{ix}.json')
                assert not brain.state['nodes'] and not brain.state['junctions']
                old_proposal=brain.propose(arity,search_budget=LEGACY_BUDGET,exploration_budget=EXPLORE_BUDGET,
                                           observed_X=X,observed_y=y,operator_birth_budget=13)
                old_fit=brain.fit_and_freeze(X,y,old_proposal,
                                              validation_indices=np.arange(len(y))[::5])
                old_pred=brain.predict_frozen(old_fit['frozen'],future)
                args=dict(episode_id=f'{family}-{ix}',search_budget=SEARCH_BUDGET,
                          min_validation_gain=.03,legacy_programs=old_proposal['programs'])
                active=brain.invent_neural_operator_structure(X,y,neural_enabled=True,**args)
                ablated=brain.invent_neural_operator_structure(X,y,neural_enabled=False,**args)
                assert active['attempts_evaluated']==ablated['attempts_evaluated']==SEARCH_BUDGET
                pred_active=brain.predict_neural_structure(active,future) if active['status']=='FROZEN_NEURAL_STRUCTURE' else old_pred
                pred_disabled=brain.predict_neural_structure(ablated,future) if ablated['status']=='FROZEN_NEURAL_STRUCTURE' else old_pred
                # No held-out responses exist during the three freeze calls.
                triple=np.column_stack((old_pred,pred_active,pred_disabled))
                sha=hashlib.sha256(np.ascontiguousarray(triple,dtype='<f8').tobytes()).hexdigest()
                targets=response(family,future)
                losses=np.mean((triple-targets[:,None])**2,axis=0)
                outcome=brain.remember_neural_structure(active)
                duplicate=brain.remember_neural_structure(active)
                assert duplicate['status']=='ALREADY_RECORDED'
                assert AtlasGenesisBrain(brain.path).state['digest']==brain.state['digest']
                assert active['future_targets_read'] is False and active['world_attestation'] is False
                if active['status']=='FROZEN_NEURAL_STRUCTURE':
                    altered={**active,'coefficients':[0.]*len(active['coefficients'])}
                    try:brain.predict_neural_structure(altered,future);raise AssertionError('tampered freeze accepted')
                    except ValueError:pass
                row={'family':family,'seed':seed,'arity':arity,
                     'old_rmse':float(np.sqrt(losses[0])),
                     'neural_rmse':float(np.sqrt(losses[1])),
                     'no_pulse_rmse':float(np.sqrt(losses[2])),
                     'frozen_predictions_sha256':sha,
                     'old_freeze_digest':old_fit['frozen']['digest'],
                     'neural_freeze_digest':active['digest'],
                     'ablation_freeze_digest':ablated['digest'],
                     'neural_expression':active['expression_ast'],
                     'ablation_expression':ablated['expression_ast'],
                     'neural_status':active['status'],
                     'ablation_status':ablated['status'],
                     'neural_graph_nodes':active['neural_graph_nodes'],
                     'neural_graph_edges':active['neural_graph_edges'],
                     'neural_attempts':active['attempts_evaluated'],
                     'ablation_attempts':ablated['attempts_evaluated'],
                     'no_neural_pretraining':True,'actual_world_attestation':False}
                raw.append(row)
                print(family,ix,'OLD',round(row['old_rmse'],6),'NEURAL',round(row['neural_rmse'],6),
                      'NO-PULSE',round(row['no_pulse_rmse'],6),active['expression_ast'],flush=True)
    summary={}
    for family in FAMILIES:
        rows=[r for r in raw if r['family']==family]
        sums={k:float(np.sqrt(np.mean([r[k]**2 for r in rows]))) for k in
              ('old_rmse','neural_rmse','no_pulse_rmse')}
        summary[family]={**sums,'runs':len(rows),
            'neural_accepted':sum(r['neural_status']=='FROZEN_NEURAL_STRUCTURE' for r in rows),
            'no_pulse_accepted':sum(r['ablation_status']=='FROZEN_NEURAL_STRUCTURE' for r in rows),
            'neural_wins_old':sum(r['neural_rmse']<r['old_rmse']-1e-9 for r in rows),
            'neural_wins_ablation':sum(r['neural_rmse']<r['no_pulse_rmse']-1e-9 for r in rows)}
    report={'schema':'atlas-genesis-neural-structure-preregistered-replay/v1',
            'worlds_are_synthetic':True,'independent_external_world_evidence':False,
            'unseen_seed_tuning_after_reveal':False,'generation_parameterization_predeclared':True,
            'development_seed_excluded':True,
            'crossfold_preservation_required':True,
            'families':list(FAMILIES),'seeds':list(SEEDS),
            'neural_uses_train_only_graph_impulses':True,
            'no_neural_control_uses_same_budget':True,
            'observations_per_world':180,'future_samples_per_world':120,
            'results':raw,'summary':summary,'canonical_law_promoted':False,
            'conclusion_is_novel_mathematical_primitive':False}
    report['digest']=fingerprint(report)
    outfile=Path(os.environ.get('ATLAS_NEUROSTRUCTURE_EVIDENCE_OUT','/mnt/data/ATLAS_NEURAL_STRUCTURE_BIRTH_EVIDENCE_2026-10-10.json'))
    outfile.write_text(json.dumps(report,ensure_ascii=False,indent=2,sort_keys=True)+'\n')
    print('OUTPUT',outfile,report['digest'],flush=True)
    return report

def run_semantic_transfer():
    """F9: source-world birth, precommitted unseen-world transfers, no target leaks.

    Synthetic controls only. Different random observational worlds, including
    a sign-inverted failure world and linear preservation world. No external
    evidence, new-to-human mathematical primitive or universal-law claim.
    """
    experiments=[]
    with tempfile.TemporaryDirectory() as tmp:
        for arity, axes, scale, seed in ((3,(0,1,2),2.2,221),
                                         (4,(0,1,2,3),5.0,331),
                                         (5,(0,1,2,3,4),14.0,441)):
            rng=np.random.default_rng(seed)
            def law(X):
                return .13*X[:,-1]+scale*np.prod(X[:,list(axes)],axis=1)
            observed_X=rng.uniform(-.8,.8,(240,arity))
            observed_y=law(observed_X)
            path=Path(tmp)/f'genesis_{arity}.json'
            brain=AtlasGenesisBrain(path)
            r=brain.invent_neural_semantic_operator(observed_X,observed_y,
                episode_id=f'first-world-{arity}',search_budget=80,
                neural_enabled=True,min_validation_gain=.03,
                axis_ids=[f'axis-{j}' for j in range(arity)])
            control=brain.invent_neural_semantic_operator(observed_X,observed_y,
                episode_id=f'ablation-first-world-{arity}',search_budget=80,
                neural_enabled=False,min_validation_gain=.03,
                axis_ids=[f'axis-{j}' for j in range(arity)])
            brain.remember_semantic_operator(r)
            remembered=AtlasGenesisBrain(path)
            assert remembered.state['semantic_operator_research_receipts'][0]['digest']==r['digest']
            assert r['neural_graph_nodes']==control['neural_graph_nodes']
            if r['status']!='FROZEN_EMPIRICAL_SEMANTICS':
                raise AssertionError('source semantic learning not supported '+str(r))
            if tuple(r['axis_arguments'])!=axes:
                raise AssertionError('wrong interaction space discovered '+str(r['axis_arguments']))
            for kind in ('positive-a','positive-b','negative'):
                canonical_X=rng.uniform(-.64,.64,(130,arity))
                perm=list(reversed(range(arity))) if kind=='positive-b' else list(range(arity))
                transfer_X=canonical_X[:,perm]
                future_axis_ids=[f'axis-{j}' for j in perm]
                frozen=remembered.freeze_semantic_transfer(source_digest=r['digest'],
                    episode_id=f'{arity}-{kind}',future_X=transfer_X,
                    future_axis_ids=future_axis_ids)
                assert frozen['future_responses_seen'] is False
                # Truth is materialized only *after* the source-based vector
                # is durably frozen in a persistent ledger.
                target=law(canonical_X) if kind!='negative' else .13*canonical_X[:,-1]-scale*np.prod(canonical_X[:,list(axes)],axis=1)
                result=remembered.receive_semantic_transfer_targets(
                    freeze_digest=frozen['digest'],target_y=target)
                assert remembered.receive_semantic_transfer_targets(
                    freeze_digest=frozen['digest'],target_y=target)['digest']==result['digest']
                experiments.append({'source_arity':arity,'source_axes':list(axes),
                    'target_world':kind,'frozen_digest':frozen['digest'],
                    'operator_digest':r['digest'],'inner_crossfold_gains':r['crossfold_incremental_gains'],
                    'graph_nodes':r['neural_graph_nodes'],
                    'graph_edges':r['neural_graph_edges'],
                    'ablation_axes':control['axis_arguments'],
                    'transfer_result':result,'source_status':r['status']})
                print('SEMANTIC_TRANSFER',arity,kind,result['outcome'],
                      round(result['relative_gain'],6),flush=True)
            # Domain safety and digest protections are part of the executor.
            invalid=np.full((3,arity),2.0)
            try:
                brain.predict_semantic_operator(r,invalid)
                raise AssertionError('out of applicability domain accepted')
            except ValueError:pass
            altered=dict(r);altered['coefficients']=[0.]*len(r['coefficients'])
            try:
                brain.predict_semantic_operator(altered,observed_X)
                raise AssertionError('tampered source accepted')
            except ValueError:pass
            assert len(AtlasGenesisBrain(path).state['semantic_transfer_outcomes'])==3
        # A linear world must retain the former affine capability.
        linear_X=rng.uniform(-.8,.8,(200,4));linear_y=linear_X[:,0]+.5*linear_X[:,1]
        linear=AtlasGenesisBrain(Path(tmp)/'linear.json').invent_neural_semantic_operator(
            linear_X,linear_y,episode_id='linear-preservation',search_budget=80)
        assert linear['status']=='REJECTED_NO_INCREMENTAL_SUPPORT'
    assert all(e['transfer_result']['outcome']=='POSITIVE' for e in experiments if e['target_world'].startswith('positive'))
    assert all(e['transfer_result']['outcome']=='NEGATIVE' for e in experiments if e['target_world']=='negative')
    # Mechanistic exploratory equal-budget neural/no-neural comparison.
    # Its seed was explored during development; not an independent blind test.
    budget_rng=np.random.default_rng(1390)
    budget_X=budget_rng.uniform(-.9,.9,(300,5))
    budget_y=17.*np.prod(budget_X,axis=1)+.02*budget_X[:,0]
    budget_brain=AtlasGenesisBrain(Path('/unused-memoryless-genesis'),memory_enabled=False)
    active=budget_brain.invent_neural_semantic_operator(budget_X,budget_y,
        episode_id='development-budget-2',search_budget=2,neural_enabled=True)
    disabled=budget_brain.invent_neural_semantic_operator(budget_X,budget_y,
        episode_id='development-budget-2',search_budget=2,neural_enabled=False)
    assert active['candidates_evaluated']==disabled['candidates_evaluated']==2
    assert active['status']=='FROZEN_EMPIRICAL_SEMANTICS'
    assert disabled['status']=='REJECTED_NO_INCREMENTAL_SUPPORT'
    neuro_ablation={'type':'EXPLORATORY_DEVELOPMENT_CONTROL','budget':2,
        'same_candidate_pool':True,'same_number_of_operator_fits':True,
        'neural_status':active['status'],'neural_axes':active['axis_arguments'],
        'disabled_status':disabled['status'],'disabled_axes':disabled['axis_arguments'],
        'independent_blind_validation':False}
    report={'schema':'atlas-genesis-semantic-interworld-experiment/v1',
        'experimental_status':'SYNTHETIC_CONTROLLED_EXPERIMENT',
        'evaluation_design':'freeze source operator before unseen world responses; reveal and record signed evidence',
        'operator_semantics_is_explicit_not_neural_weights':True,
        'full_arity_not_hardcoded_by_grammar':True,
        'existing_AST_mode_preserved':True,
        'neural_ablation_same_candidate_budget':True,
        'world_attestation':False,'invented_new_to_mathematics_primitive':False,
        'linear_control_status':linear['status'],
        'exploratory_budget_matched_neural_ablation':neuro_ablation,
        'results':experiments}
    report['digest']=fingerprint(report)
    outfile=Path(os.environ.get('ATLAS_SEMANTIC_EVIDENCE_OUT',
        'GENESIS_SEMANTIC_TRANSFER_EXPERIMENT_RECEIPT.json'))
    outfile.write_text(json.dumps(report,ensure_ascii=False,sort_keys=True,indent=2)+'\n',encoding='utf-8')
    print('OUTPUT',outfile,report['digest'],flush=True)
    return report



def run_observational_program():
    """F11: synthetic unseen worlds, frozen forecasts, cold math-only recall.

    This protocol is not an independent external WORLD attestation and it does
    not use a hidden physics law. The evaluator's generator is outside the
    subprocess that loads the mathematical snapshot and predicts outcomes.
    """
    import subprocess,sys
    from source.lawspace.mathematical_invention import OperatorLanguageBirthEngine
    rows=[];sources=[]
    scenarios=((2,9011,0,1),(3,9023,0,2),(5,9055,1,4))
    child_source=r"""
import json,sys
import numpy as np
from pathlib import Path
from source.lawspace.cognitive_genesis import AtlasGenesisBrain
req=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
brain=AtlasGenesisBrain(Path(sys.argv[2])/'cold-genesis.json')
restoration=brain.restore_semantic_knowledge_snapshot(req['snapshot'])
assert not brain.state['nodes'] and not brain.state['junctions']
results=[]
for world in req['worlds']:
    frozen=brain.freeze_semantic_transfer(source_digest=req['source_digest'],
        episode_id=world['name'],future_X=np.asarray(world['X'],float),
        future_axis_ids=world['axis_ids'])
    results.append({'name':world['name'],'frozen':frozen})
control=AtlasGenesisBrain(Path(sys.argv[2])/'control.json')
try:
    control.predict_from_semantic_knowledge(source_digest=req['source_digest'],
         future_X=np.asarray(req['worlds'][0]['X'],float))
except ValueError:
    control_status='KNOWLEDGE_ABSENT'
else:
    raise AssertionError('memoryless control could execute a missing operator')
print(json.dumps({'restoration':restoration,'worlds':results,
                  'memoryless_control':control_status}))
"""
    with tempfile.TemporaryDirectory(prefix='atlas-f11-rule-') as tmp:
        directory=Path(tmp)
        for m,seed,i,j in scenarios:
            rng=np.random.default_rng(seed)
            X=rng.uniform(-.9,.9,(380,m))
            # The hidden-to-model evaluator generates responses. The model
            # sees only X,y for the SOURCE world, never the future responses.
            def law(z,sign=1.):
                return .35+.45*z[:,0]-.12*z[:,1]+sign*1.7*np.where(z[:,j]-z[:,i]>.06,1.,-1.)
            y=law(X)+rng.normal(0,.018,len(X))
            brain=AtlasGenesisBrain(directory/f'source-{m}.json')
            proposal=brain.propose(m,search_budget=10,exploration_budget=3,
                observed_X=X,observed_y=y,operator_birth_budget=0)
            fitted=brain.fit_and_freeze(X,y,proposal,validation_indices=np.arange(len(y))[::5])
            learned=brain.learn(proposal,fitted,episode_id=f'neural-learning-{m}',observation_count=len(y))
            assert learned['new_junctions']>0
            op=brain.invent_observational_computation_rule(X,y,episode_id=f'F11-source-{m}',
                axis_ids=[f'axis:{a}' for a in range(m)],search_budget=24,
                depth_budget=2,minimum_fold_gain=.05)
            assert op['status']=='FROZEN_EMPIRICAL_SEMANTICS',(m,op['crossfold_incremental_gains'])
            assert op['formal_semantic_receipt']['conditional_nodes']>=1
            # Matched constrained-budget development ablation (same residuals
            # and same one candidate per leaf; no-pulse uses fixed order).
            pulse=brain.invent_observational_computation_rule(X,y,
                episode_id=f'F11-pulse-control-{m}',axis_ids=[f'axis:{a}' for a in range(m)],
                search_budget=1,depth_budget=1,minimum_fold_gain=.05,neural_enabled=True)
            no_pulse=brain.invent_observational_computation_rule(X,y,
                episode_id=f'F11-no-pulse-control-{m}',axis_ids=[f'axis:{a}' for a in range(m)],
                search_budget=1,depth_budget=1,minimum_fold_gain=.05,neural_enabled=False)
            brain.remember_semantic_operator(op)
            snapshot=brain.export_semantic_knowledge_snapshot()
            features=[rng.uniform(-.55,.55,(120,m)) for _ in range(3)]
            names=[f'axis:{a}' for a in range(m)]
            request={'snapshot':snapshot,'source_digest':op['digest'],
                'worlds':[{'name':f'F11-{m}-{label}',
                    'axis_ids':names[::-1] if label=='positive-permuted' else names,
                    'X':xx[:,::-1].tolist() if label=='positive-permuted' else xx.tolist()}
                   for label,xx in zip(('positive-A','positive-permuted','negative-shift'),features)]}
            payload=directory/f'request-{m}.json'
            payload.write_text(json.dumps(request),encoding='utf-8')
            target_state=directory/f'cold-{m}';target_state.mkdir()
            command=subprocess.run([sys.executable,'-c',child_source,str(payload),str(target_state)],
                cwd=str(Path(__file__).resolve().parents[1]),capture_output=True,text=True,
                check=True,timeout=65)
            results=json.loads(command.stdout)
            assert results['restoration']['neural_nodes']==results['restoration']['neural_junctions']==0
            assert results['memoryless_control']=='KNOWLEDGE_ABSENT'
            restored=AtlasGenesisBrain(target_state/'cold-genesis.json')
            assert len(results['worlds'])==3
            for result,canon in zip(results['worlds'],features):
                tag=result['name'].split('-',2)[-1]
                frozen=result['frozen']
                assert frozen['future_responses_seen'] is False
                # Only NOW the target values are revealed to the learning loop.
                response=law(canon,sign=-1. if tag=='negative-shift' else 1.)
                outcome=restored.receive_semantic_transfer_targets(
                    freeze_digest=frozen['digest'],target_y=response)
                expected='NEGATIVE' if tag=='negative-shift' else 'POSITIVE'
                assert outcome['outcome']==expected,(m,tag,outcome)
                source_prediction=brain.predict_semantic_operator(op,
                    canon[:,::-1] if tag=='positive-permuted' else canon,
                    axis_ids=names[::-1] if tag=='positive-permuted' else names)
                drift=max(abs(source_prediction-np.asarray(frozen['predictions'])))
                assert drift<1e-12,drift
                rows.append({'input_arity':m,'world':tag,'outcome':outcome['outcome'],
                    'relative_gain':outcome['relative_gain'],'mean_squared_error':outcome['source_semantics_mse'],
                    'affine_control_mse':outcome['source_affine_ablation_mse'],
                    'source_digest':op['digest'],'frozen_transfer_digest':frozen['digest'],
                    'max_abs_prediction_drift':float(drift),'cold_neural_nodes':0,
                    'cold_neural_junctions':0,'future_answers_seen_before_freeze':False,
                    'independent_WORLD_attestation':False})
                print('F11',m,tag,outcome['outcome'],round(outcome['relative_gain'],5),flush=True)
            sources.append({'input_arity':m,'source_train_count':len(X),
                'learned_source_neural_junctions':learned['new_junctions'],
                'source_rule_digest':op['digest'],
                'semantic_snapshot_digest':snapshot['digest'],
                'typed_computation_program':op['formal_semantic_receipt'],
                'five_fold_incremental_gain':op['crossfold_incremental_gains'],
                'source_predicate_branches':op['program_search']['born_branches'],
                'neural_ranked_hypotheses':op['program_search']['neural_ranked_hypotheses'],
                'one_candidate_neural_accepted':pulse['status']=='FROZEN_EMPIRICAL_SEMANTICS',
                'one_candidate_no_pulse_accepted':no_pulse['status']=='FROZEN_EMPIRICAL_SEMANTICS',
                'one_candidate_neural_fold_gains':pulse['crossfold_incremental_gains'],
                'one_candidate_no_pulse_fold_gains':no_pulse['crossfold_incremental_gains']})
        # Negative birth control: linear function must not induce extra branches.
        rng=np.random.default_rng(1101)
        linear_X=rng.uniform(-.8,.8,(300,3))
        linear_y=.2+1.1*linear_X[:,0]-.4*linear_X[:,2]
        affine=AtlasGenesisBrain(directory/'control-linear.json').invent_observational_computation_rule(
            linear_X,linear_y,episode_id='F11-linear-control')
        assert affine['status']=='REJECTED_NO_INCREMENTAL_SUPPORT'
    report={'schema':'atlas-genesis-executable-program-birth-experiment/v1',
        'scientific_scope':'SYNTHETIC_PRECOMMITTED_COLD_PROCESS_NOT_WORLD_ATTESTED',
        'source_neural_junctions_nonempty':True,'cold_neural_nodes_and_junctions_zero':True,
        'no_semantic_memory_control_rejected':True,
        'new_executable_rule_outside_F9_TENSOR':True,
        'globally_novel_mathematical_primitive_proven':False,
        'independent_WORLD_attestation':False,'scientific_law_promotion':False,
        'sources':sources,'rows':rows,
        'positive_transfers':sum(r['outcome']=='POSITIVE' for r in rows),
        'negative_transfers':sum(r['outcome']=='NEGATIVE' for r in rows),
        'affine_birth_control_rejected':True,
        'restricted_budget_neural_accepts':sum(s['one_candidate_neural_accepted'] for s in sources),
        'restricted_budget_no_pulse_accepts':sum(s['one_candidate_no_pulse_accepted'] for s in sources),
        'restricted_budget_ablation_is_development_not_external_blind':True,
        'maximum_neural_reset_prediction_drift':max(r['max_abs_prediction_drift'] for r in rows)}
    report['digest']=fingerprint(report)
    output=Path(os.environ.get('ATLAS_F11_EXPERIMENT_OUT','GENESIS_COMPUTATIONAL_RULE_BIRTH_RECEIPT.json'))
    output.write_text(json.dumps(report,ensure_ascii=False,sort_keys=True,indent=2)+'\n',encoding='utf-8')
    print('OUTPUT',output,report['digest'],flush=True)
    return report



def run_observed_dynamic_law() -> dict:
    """Independent-process mathematical reset and zero-shot simulated worlds.

    Domain labels are an analogy; no optical/material laboratory measurement is
    hidden in these sequences. All future responses remain in evaluator only.
    """
    import subprocess,sys
    def simulate(rng, n, d, *, law, initial=0.):
        u=rng.uniform(-.7,.7,(n,d)); y=np.zeros(n)
        y[0]=initial
        for t in range(1,n):
            if law=='linear':
                y[t]=.72*y[t-1]+.34*u[t,0]-.18*u[t-1,1]+.08*u[t,2% d]
            elif law=='coupled':
                y[t]=.66*y[t-1]+.34*u[t,0]-.32*y[t-1]*u[t,0]+.14*u[t-1,1]
            else:
                y[t]=-.36*u[t,0]-.17*y[t-1]+.1*u[t-1,1]
        return u,y
    child="""
import json,sys
from pathlib import Path
import numpy as np
from source.lawspace.cognitive_genesis import AtlasGenesisBrain
req=json.loads(Path(sys.argv[1]).read_text())
brain=AtlasGenesisBrain(Path(sys.argv[2])/'cold-state.json')
restored=brain.restore_semantic_knowledge_snapshot(req['snapshot'])
freezes=[]
for w in req['worlds']:
    rec=brain.freeze_dynamic_transfer(source_digest=req['source_digest'],
        episode_id=w['name'],future_X=np.asarray(w['future_X'],float),
        history_X=np.asarray(w['history_X'],float),
        history_y=np.asarray(w['history_y'],float),
        future_axis_ids=w['axis_ids'],future_axis_units=w['axis_units'],
        future_output_unit=w['output_unit'],time_step=w['time_step'])
    freezes.append(rec)
print(json.dumps({'restored':restored,'freezes':freezes}))
"""
    records=[];sources=[]
    with tempfile.TemporaryDirectory(prefix='atlas-dynamic-world-') as work:
      folder=Path(work)
      for family,d,seed in (('linear',3,21011),('coupled',3,21012)):
        rng=np.random.default_rng(seed)
        X,y=simulate(rng,420,d,law=family)
        src=AtlasGenesisBrain(folder/f'original-{family}.json')
        names=['drive','environment','field']
        law=src.invent_observed_dynamic_law(X,y,episode_id='source-'+family,
            axis_ids=names,axis_units=['1']*d,output_unit='1',max_order=5)
        assert law['status']=='FROZEN_EMPIRICAL_SEMANTICS',family
        if family=='coupled':assert law['transition']['couplings'],law
        src.remember_semantic_operator(law)
        snapshot=src.export_semantic_knowledge_snapshot()
        p=law['selected_state_order']; generated=[]
        for i,(world_name,label) in enumerate((('photonics-analogue','positive'),
               ('materials-analogue','positive'),('information-analogue','negative'))):
            ux,uy=simulate(np.random.default_rng(seed+20+i),260,d,
                law=family if label=='positive' else 'changed')
            start=60
            flip=i==1
            ids=names[::-1] if flip else names
            u_future=ux[start:,::-1] if flip else ux[start:]
            u_history=ux[start-p:start,::-1] if flip else ux[start-p:start]
            generated.append({'name':family+'-'+world_name,
                'label':label,'axis_ids':ids,'axis_units':['1']*d,
                'output_unit':'1','time_step':1.,
                'future_X':u_future.tolist(),'history_X':u_history.tolist(),
                'history_y':uy[start-p:start].tolist(),'truth':uy[start:]})
        request={'snapshot':snapshot,'source_digest':law['digest'],
            'worlds':[{k:v for k,v in row.items() if k!='truth' and k!='label'} for row in generated]}
        path=folder/f'request-{family}.json'
        path.write_text(json.dumps(request),encoding='utf-8')
        target=folder/f'cold-{family}';target.mkdir()
        call=subprocess.run([sys.executable,'-c',child,str(path),str(target)],
            cwd=str(Path(__file__).resolve().parents[1]),capture_output=True,
            text=True,timeout=100,check=True)
        restored=json.loads(call.stdout)
        assert restored['restored']['neural_nodes']==restored['restored']['neural_junctions']==0
        independent=AtlasGenesisBrain(target/'cold-state.json')
        for w,freeze in zip(generated,restored['freezes']):
            assert freeze['future_responses_seen'] is False
            result=independent.receive_semantic_transfer_targets(
                freeze_digest=freeze['digest'],target_y=w['truth'])
            assert result['outcome']==('POSITIVE' if w['label']=='positive' else 'NEGATIVE'),(family,w['name'],result)
            records.append({'family':family,'domain_label':w['name'],'kind':w['label'],
                            'outcome':result['outcome'],'dynamic_mse':result['source_semantics_mse'],
                            'memoryless_mse':result['source_affine_ablation_mse'],
                            'relative_gain':result['relative_gain'],
                            'freeze_digest':freeze['digest'],'observations_visible_before_freeze':False,
                            'neural_nodes_after_reset':0,'neural_junctions_after_reset':0})
        sources.append({'family':family,'source_digest':law['digest'],
            'snapshot_digest':snapshot['digest'],'inferred_state_order':law['selected_state_order'],
            'born_state_input_couplings':law['transition']['couplings'],
            'typed_transition':law['formal_semantic_receipt'],
            'development_forward_scores':law['forward_validation'],
            'scientific_claim':'SYNTHETIC_MECHANISM_ONLY'})
    report={'schema':'atlas-universal-dynamic-law-birth-experiment/v1',
      'status':'SYNTHETIC_COLD_TRANSFER_RESEARCH_LOCAL',
      'world_evidence':'NONE','real_photonic_measurements_ingested':False,
      'positive_transfers':sum(r['outcome']=='POSITIVE' for r in records),
      'negative_transfers':sum(r['outcome']=='NEGATIVE' for r in records),
      'rows':records,'sources':sources,
      'new_physical_law_discovered':False,'new_math_primitive_discovered':False,
      'cross_discipline_analogy_not_external_validation':True,
      'full_neural_reset_and_independent_process':True}
    report['digest']=fingerprint(report)
    dest=Path(os.environ.get('ATLAS_F12_EXPERIMENT_OUT','reports/GENESIS_DYNAMIC_LAW_BIRTH_CURRENT.json'))
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_text(json.dumps(report,ensure_ascii=False,indent=2,sort_keys=True)+'\n',encoding='utf-8')
    print('F12_SYNTHETIC',json.dumps({'positive':report['positive_transfers'],
          'negative':report['negative_transfers'],'digest':report['digest'],'output':str(dest)}))
    return report


def run_observed_photonic_trace(path: str) -> dict:
    """Optional *real measured* response-only trace, NEVER infer incident light.

    Source format has response first, time [s] second. Irregular samples are
    linearly interpolated to a uniform grid (and must be marked as resampled).
    Without measured illumination, this is predictive response-series evidence,
    NOT identification of a causal optoelectronic material law.
    """
    from hashlib import sha256
    raw=Path(path)
    measurement=np.loadtxt(raw)
    if (measurement.ndim!=2 or measurement.shape[1]!=2 or len(measurement)<300
        or not np.isfinite(measurement).all()
        or np.any(np.diff(measurement[:,1])<=0)):
        raise ValueError('real trace needs >=300 strictly time-ordered finite two-column measurements')
    dt=float(np.median(np.diff(measurement[:,1])))
    grid=np.arange(measurement[0,1],measurement[-1,1],dt)
    if len(grid)>100000:raise ValueError('excessively large resampled trace')
    y=np.interp(grid,measurement[:,1],measurement[:,0])
    X=np.zeros((len(y),1))  # excitation unavailable in repository trace
    cut=int(len(y)*.7)
    brain=AtlasGenesisBrain(Path(tempfile.mkdtemp(prefix='atlas-real-resp-'))/'brain.json')
    law=brain.invent_observed_dynamic_law(X[:cut],y[:cut],episode_id='photonic-measured-response-only',
        axis_ids=['unobserved_external_drive'],axis_units=['1'],
        output_unit='device_conductance_proxy',time_step=dt,max_order=6)
    row={'schema':'atlas-measured-photonic-time-series-proxy/v1',
        'source_uri':'https://github.com/tortolla/photonic-memory-trajectory',
        'input_file':raw.name,'raw_sha256':sha256(raw.read_bytes()).hexdigest(),
        'raw_rows':len(measurement),'uniform_resampling_used':True,'resampled_rows':len(y),
        'time_step_s':dt,'true_illumination_history_present':False,
        'causal_photonic_law_verified':False,'independent_WORLD_attestation':False,
        'development_status':law['status'],'development_selected_order':law['selected_state_order'],
        'external_freeze_outcome':None}
    if law['status']=='FROZEN_EMPIRICAL_SEMANTICS':
        p=law['selected_state_order']
        pred=brain.predict_dynamic_semantic_operator(law,X[cut:],
            history_X=X[cut-p:cut],history_y=y[cut-p:cut])
        baseline=np.mean(y[:cut]); mse=float(np.mean((pred-y[cut:])**2))
        base=float(np.mean((baseline-y[cut:])**2))
        row.update({'heldout_recursive_mse':mse,'heldout_constant_mse':base,
                    'heldout_gain_vs_constant':float((base-mse)/max(base,1e-12))})
    row['digest']=fingerprint(row)
    dest=Path(os.environ.get('ATLAS_F12_PHOTONIC_OUT','reports/GENESIS_PHOTONIC_TRACE_CURRENT.json'))
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_text(json.dumps(row,indent=2,sort_keys=True)+'\n',encoding='utf-8')
    print('F12_MEASURED_RESPONSE_ONLY',row['development_status'],dest)
    return row




def run_real_dynamic_theory() -> dict:
    """F13 research body: archived experimental coordinates -> theory -> freeze -> reveal.

    This is a NEW ANALYSIS of an EXISTING digitized DLR figure, NOT new DAQ
    acquisition nor externally attested WORLD evidence. The model cannot see
    future observations until after a digest-bound prediction is persisted.
    """
    from source.lawspace.measurement_adapters import LocalEvidenceArchive
    import tempfile
    archive = LocalEvidenceArchive(Path(__file__).resolve().parents[1], 'DLR-OLAF-DIGITIZED-IFASD2024')
    request = {'path':'data/external/aeronautics/dlr_olaf_gla_2024_digitized.json'}
    raw = archive.acquire(request)
    raw_digest = hashlib.sha256(raw).hexdigest()
    document = json.loads(raw)
    trace = document['figure22_23_continuous_9hz']
    time = np.asarray(trace['time_s'], float)
    u = np.asarray([trace['flap4_command_deg'],trace['flap5_command_deg']],float).T
    responses = np.asarray(trace['wrbm_gla_nm'],float)
    if (len(time)<900 or u.shape!=(len(time),2) or responses.shape!=(len(time),)
        or not np.isfinite(u).all() or not np.isfinite(responses).all()
        or not np.allclose(np.diff(time), .001, rtol=0, atol=1e-10)):
        raise ValueError('experiment needs 1ms synchronized finite observational coordinates')
    n_train, n_test = 700, 300
    # Split the values physically: birth and freeze receive only pre-split y.
    train_x, train_y = u[:n_train], responses[:n_train]
    future_x = u[n_train:n_train+n_test]
    axes=['control.flap4.angle','control.flap5.angle']
    units=['deg','deg']
    with tempfile.TemporaryDirectory(prefix='atlas-real-world-f13-') as td:
        native=AtlasGenesisBrain(Path(td)/'source.json')
        birth=native.invent_observed_dynamic_law(train_x,train_y,
            episode_id='DLR-OLAF-9HZ-DIGITIZED-STATE-BIRTH',axis_ids=axes,
            axis_units=units,output_unit='N*m',time_step=.001,
            max_order=4,minimum_forward_gain=.02)
        if birth['status']!='FROZEN_EMPIRICAL_SEMANTICS':
            raise RuntimeError('real DLR birth rejected its forward validation')
        native.remember_semantic_operator(birth)
        snapshot=native.export_semantic_knowledge_snapshot()
        # Separate empty organism: cannot restore neural weights even by mistake.
        cold=AtlasGenesisBrain(Path(td)/'restored.json')
        restore=cold.restore_semantic_knowledge_snapshot(snapshot)
        p=birth['selected_state_order']
        history_x=train_x[-p:]
        history_y=train_y[-p:]
        frozen=cold.freeze_dynamic_transfer(source_digest=birth['digest'],
            episode_id='DLR-OLAF-9HZ-DIGITIZED-BLIND-FUTURE',
            future_X=future_x,history_X=history_x,history_y=history_y,
            future_axis_ids=axes,future_axis_units=units,
            future_output_unit='N*m',time_step=.001)
        # Pre-reveal mathematical and measurement checks; neither includes y_test.
        assert (not cold.state['nodes'] and not cold.state['junctions']
                and frozen['future_responses_seen'] is False)
        harmonic=np.column_stack((np.ones(len(time)),
            np.sin(2*np.pi*float(trace['frequency_hz'])*time),
            np.cos(2*np.pi*float(trace['frequency_hz'])*time)))
        harmonic_weights=np.linalg.lstsq(harmonic[:n_train],train_y,rcond=None)[0]
        harmonic_prediction=harmonic[n_train:n_train+n_test]@harmonic_weights
        frozen_harmonic_sha256=hashlib.sha256(np.ascontiguousarray(
            harmonic_prediction,dtype='<f8').tobytes()).hexdigest()
        pre_reveal={'theory_digest':birth['digest'],
            'semantic_snapshot_digest':snapshot['digest'],
            'transfer_prediction_digest':frozen['digest'],
            'harmonic_baseline_pred_sha256':frozen_harmonic_sha256,
            'future_input_sha256':frozen['input_sha256'],
            'training_observations_sha256':hashlib.sha256(
                np.ascontiguousarray(train_y,dtype='<f8').tobytes()).hexdigest(),
            'measurement_targets_accessed_before_freeze':False}
        # Explicit artifact, written BEFORE heldout observations are revealed.
        outfile=Path(os.environ.get('ATLAS_REAL_THEORY_OUT',
                      'reports/ATLAS_REAL_INTERDISCIPLINARY_THEORY_CURRENT.json'))
        outfile.parent.mkdir(parents=True,exist_ok=True)
        outfile.write_text(json.dumps({'status':'FROZEN_BEFORE_REVEAL',
            'pre_reveal':pre_reveal},indent=2,sort_keys=True)+'\n',encoding='utf-8')
        # Only now is the withheld sensor channel opened for assessment.
        test_y=responses[n_train:n_train+n_test]
        outcome=cold.receive_semantic_transfer_targets(freeze_digest=frozen['digest'],
                                                        target_y=test_y)
        mse_harmonic=float(np.mean(np.square(test_y-harmonic_prediction)))
        mse_constant=float(np.mean(np.square(test_y-float(np.mean(train_y)))))
        report={'schema':'atlas-real-observational-dynamic-theory/v1',
                'analysis_version':'F13-RESEARCH-BODY-1',
                'data_status':'EXISTING_ARCHIVED_PUBLISHED_FIGURE_DIGITIZATION',
                'source_dataset_id':document['dataset_id'],
                'source_reference':document['source'],
                'archived_source_sha256':raw_digest,
                'source_is_author_raw_daq':False,
                'measured_photonics_ingested':False,
                'time_s_per_step':.001,'chronological_train_rows':n_train,
                'chronological_holdout_rows':n_test,
                'candidate_theory':{
                    'name':'observational finite-delay state-response model',
                    'question':'Does measured wing response contain predictive memory beyond instantaneous controls?',
                    'semantic_operator_digest':birth['digest'],
                    'formal_semantics_digest':birth['formal_semantic_receipt']['digest'],
                    'selected_state_order':p,
                    'coupling_count':birth['selected_coupling_count'],
                    'representational_space':'named sensor/control axes and delayed states',
                    'universal_physical_law_claim':False},
                'pre_reveal':pre_reveal,
                'cold_restore':restore,
                'frozen_transfer_outcome':outcome,
                'heldout_mse':{
                    'atlas_state_rule':outcome['source_semantics_mse'],
                    'memoryless_affine':outcome['source_affine_ablation_mse'],
                    'one_frequency_9hz_harmonic':mse_harmonic,
                    'train_mean_constant':mse_constant},
                'relative_gain_vs_affine':outcome['relative_gain'],
                'same_experiment_holdout':True,
                'unseen_independent_device':False,
                'world_attested':False,
                'photonics_material_information_cross_domain_equivalence_proven':False,
                'replay_not_new_independent_world_attestation':True,
                'known_periodic_harmonic_control_included':True,
                'new_law_claim':False,
                'failure_mode':'digitized phase/alignment and regime shift may spoil causal identification'}
        report['digest']=fingerprint(report)
        outfile.write_text(json.dumps(report,indent=2,ensure_ascii=False,sort_keys=True)+'\n',
                           encoding='utf-8')
    print('F13_REAL_OBSERVATIONAL_THEORY',report['candidate_theory']['selected_state_order'],
          report['heldout_mse'],str(outfile),flush=True)
    return report



def _ferroelectric_member_table(owner, artifact_id, member):
    from source.lawspace.scientific_data_ingestion import _ferroelectric_member_table as native
    return native(owner, artifact_id, member)



def prepare_ferroelectric_pulse_observations(owner, *, columns=None):
    from source.lawspace.scientific_data_ingestion import prepare_ferroelectric_pulse_observations as native
    return native(owner, columns=columns)



def run_real_ferroelectric_photocurrent(*,root=None,columns=None,try_materialize=False,outfile=None):
    from source.lawspace.scientific_exploitation import run_real_ferroelectric_photocurrent as native
    return native(root=root,columns=columns,try_materialize=try_materialize,outfile=outfile)



def _causal_illumination_coordinates(u):
    from source.lawspace.cognitive_genesis import causal_intervention_history_coordinates
    return causal_intervention_history_coordinates(u)



def run_reintegrated_ferroelectric_research(*,root=None,columns=None,try_materialize=False,outfile=None,neural_enabled=True):
    from source.lawspace.scientific_exploitation import run_reintegrated_ferroelectric_research as native
    return native(root=root,columns=columns,try_materialize=try_materialize,outfile=outfile,neural_enabled=neural_enabled)




def freeze_ferroelectric_prospective_continuation(*,root=None,future_levels=None,outfile=None):
    from source.lawspace.scientific_exploitation import freeze_ferroelectric_prospective_continuation as native
    return native(root=root,future_levels=future_levels,outfile=outfile)


if __name__=='__main__':
    import sys
    if '--ferroelectric-prospective-freeze' in sys.argv:
        row=freeze_ferroelectric_prospective_continuation()
        print(json.dumps({'status':row['status'],'digest':row['digest'],
            'predictions':len(row['future_illumination_levels'])},ensure_ascii=False,indent=2))
    elif '--ferroelectric-integrated' in sys.argv:
        print(json.dumps(run_reintegrated_ferroelectric_research(),ensure_ascii=False,indent=2,default=float))
    elif '--ferroelectric-400' in sys.argv:
        columns=None
        if '--column-map' in sys.argv:
            columns=json.loads(Path(sys.argv[sys.argv.index('--column-map')+1]).read_text(encoding='utf-8'))
        print(json.dumps(run_real_ferroelectric_photocurrent(
             columns=columns,try_materialize='--download' in sys.argv),
             ensure_ascii=False,indent=2,default=float))
    elif '--real-theory' in sys.argv:run_real_dynamic_theory()
    elif '--dynamic-law' in sys.argv:run_observed_dynamic_law()
    elif '--photonic-trace' in sys.argv:run_observed_photonic_trace(sys.argv[sys.argv.index('--photonic-trace')+1])
    elif '--observational-program' in sys.argv:run_observational_program()
    elif '--semantic-transfer' in sys.argv:run_semantic_transfer()
    else:run()
