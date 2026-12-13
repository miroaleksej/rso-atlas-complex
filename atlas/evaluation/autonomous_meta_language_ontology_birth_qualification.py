"""Qualification for FINAL-009 Autonomous Meta-Language / Ontology Birth.

Mechanism qualification only.  It demonstrates constructor-program birth beyond
FINAL-008's fixed representation-definition language on frozen grouped evidence.
It does not establish unrestricted free ontology birth, AGI, world novelty, or
scientific truth.
"""
from __future__ import annotations
from pathlib import Path
from typing import Any, Mapping
from collections import defaultdict

from source.lawspace.api import LawSpaceAPI
from source.lawspace.knowledge_evolution import UniversalProofMechanismMemoryOwner
from source.lawspace.mathematical_invention import MathematicalInventionKernel
from source.lawspace.schema import digest_payload

OWNER_ID="ATLAS-AUTONOMOUS-META-LANGUAGE-ONTOLOGY-BIRTH-QUALIFICATION/1.0.0"


def _rows3():
    rows=[]
    for case in range(8):
        label='A' if case%2==0 else 'B'
        triples=[(0,0,0),(0,1,1),(1,0,1),(1,1,0)] if label=='A' else [(0,0,1),(0,1,0),(1,0,0),(1,1,1)]
        for a,b,c in triples:
            rows.append({'case':f'case_{case}','u':f'u{a}','v':f'v{b}','w':f'w{c}','label':label})
    return rows


def _rows4():
    rows=[]
    for case in range(10):
        label='A' if case%2==0 else 'B'; wanted=0 if label=='A' else 1
        for a in (0,1):
            for b in (0,1):
                for c in (0,1):
                    d=a^b^c^wanted
                    rows.append({'case':f'z{case}','p':f'p{a}','q':f'q{b}','r':f'r{c}','s':f's{d}','label':label})
    return rows


def _negative():
    rows=[]; triples=[(0,0,0),(0,1,1),(1,0,1),(1,1,0)]
    for case in range(8):
        label='A' if case%2==0 else 'B'
        for a,b,c in triples:
            rows.append({'case':f'n{case}','u':f'u{a}','v':f'v{b}','w':f'w{c}','label':label})
    return rows


def _failure(kernel, problem, rows):
    grouped=defaultdict(list)
    for r in rows: grouped[r['case']].append(r)
    residual=[]
    for g,rs in grouped.items():
        residual.extend([
            {'environment_id':g,'mode':'residual','residual':1.0,'label':rs[0]['label']},
            {'environment_id':g,'mode':'latent','residual':1.0,'label':rs[0]['label']},
        ])
    return kernel.representation_failure_detector.detect(
        frozen_problem=problem,
        revision_history=[{'goal_closure_gain':0.0,'attempt':i} for i in range(3)],
        residual_rows=residual,
    )


def _run_case(kernel, problem, rows):
    failure=_failure(kernel,problem,rows)
    f8b=kernel.representation_language_birth.synthesize(
        failure_receipt=failure,frozen_problem=problem,evidence_rows=rows,target_field='label',group_field='case')
    f8v=kernel.representation_language_birth.validate(birth_receipt=f8b,evidence_rows=rows) if f8b.get('status')=='GENERATED_REPRESENTATION_CLASS_PROPOSED' else None
    birth=kernel.meta_language_ontology_birth.synthesize(
        failure_receipt=failure,prior_language_validation=f8v,frozen_problem=problem,
        evidence_rows=rows,target_field='label',group_field='case')
    validation=kernel.meta_language_ontology_birth.validate(
        birth_receipt=birth,evidence_rows=rows,prior_max_constructor_arity=2) if birth.get('status')=='META_LANGUAGE_CONSTRUCTOR_PORTFOLIO_BORN' else None
    return failure,f8v,birth,validation


def run_release_qualification(root: str|Path|None=None) -> Mapping[str,Any]:
    root=Path(root or Path(__file__).resolve().parents[1]); kernel=MathematicalInventionKernel(root)
    p3='Frozen opaque three-field grouped classification with all lower-order projections stalled.'
    p4='Frozen opaque four-field grouped classification with all lower-order projections stalled.'
    f3,f8v3,b3,v3=_run_case(kernel,p3,_rows3())
    f4,f8v4,b4,v4=_run_case(kernel,p4,_rows4())
    fn,f8vn,bn,vn=_run_case(kernel,'Frozen no-signal grouped classification.',_negative())
    api=LawSpaceAPI(root)
    api_result=api.birth_phi_meta_language_ontology(
        failure_receipt=f3,prior_language_validation=f8v3,frozen_problem=p3,evidence_rows=_rows3(),target_field='label',group_field='case',prior_max_constructor_arity=2)
    memory_ids={str(x.get('mechanism_id')) for x in UniversalProofMechanismMemoryOwner().canonical_seed()}
    selected3=(v3 or {}).get('selected_constructor_program') or {}
    selected4=(v4 or {}).get('selected_constructor_program') or {}
    checks={
        'kernel_version_is_1_6': kernel.contract().get('owner_id')=='PHI-MATHEMATICAL-INVENTION-KERNEL/1.6.0',
        'meta_language_component_is_registered': kernel.contract().get('components',{}).get('autonomous_meta_language_ontology_birth')=='AUTONOMOUS-META-LANGUAGE-ONTOLOGY-BIRTH/1.0.0-COMPONENT',
        'final008_still_fails_hard_three_field_case': (f8v3 or {}).get('accepted') is False,
        'constructor_portfolio_uses_no_named_representation_catalog': b3.get('claim_boundary',{}).get('named_representation_selected') is False,
        'three_field_case_births_minimum_arity_three': (v3 or {}).get('accepted') is True and selected3.get('constructor_arity')==3,
        'three_field_case_improves_untouched_holdout': float((v3 or {}).get('goal_closure_gain',0.0))>0.0 and float((v3 or {}).get('born_ontology_holdout_accuracy',0.0))>=0.75,
        'four_field_unseen_case_births_arity_four_not_hardcoded_three': (v4 or {}).get('accepted') is True and selected4.get('constructor_arity')==4,
        'four_field_case_improves_untouched_holdout': float((v4 or {}).get('goal_closure_gain',0.0))>0.0 and float((v4 or {}).get('born_ontology_holdout_accuracy',0.0))>=0.75,
        'negative_no_signal_control_is_rejected': (vn or {}).get('accepted') is False and float((vn or {}).get('goal_closure_gain',0.0))<=0.0,
        'born_ontology_is_research_local_and_noncanonical': (v3 or {}).get('ontology_object',{}).get('research_local') is True and (v3 or {}).get('ontology_object',{}).get('canonical') is False,
        'common_memory_contains_final009_mechanisms': {'PM-META-CONSTRUCTOR-BIRTH','PM-ONTOLOGY-HOLDOUT-GATE','PM-ONTOLOGY-NONCANONICAL'} <= memory_ids,
        'read_only_api_exposes_birth_and_validation': isinstance(api_result.get('birth'),Mapping) and isinstance(api_result.get('validation'),Mapping) and api_result['validation'].get('accepted') is True,
        'closed_loop_supports_final009_mode': 'AUTONOMOUS_META_LANGUAGE_ONTOLOGY' in (root/'source/organs/research/closed_loop_research.py').read_text(encoding='utf-8'),
        'claim_boundary_denies_agi_proof': kernel.meta_language_ontology_birth.contract().get('claim_boundary',{}).get('program_synthesis_is_free_general_intelligence') is False,
    }
    payload={
        'schema':'phi-autonomous-meta-language-ontology-birth-qualification/v1','owner_id':OWNER_ID,
        'status':'PASS_AUTONOMOUS_META_LANGUAGE_ONTOLOGY_BIRTH_FINAL_009' if all(checks.values()) else 'FAIL_AUTONOMOUS_META_LANGUAGE_ONTOLOGY_BIRTH_FINAL_009',
        'passed':sum(bool(v) for v in checks.values()),'total':len(checks),'checks':checks,
        'three_field':{'failure':f3,'final008_validation':f8v3,'birth':b3,'validation':v3},
        'four_field':{'failure':f4,'final008_validation':f8v4,'birth':b4,'validation':v4},
        'negative':{'validation':vn},
        'claim_boundary':{'qualification_proves_unrestricted_free_ontology_birth':False,'qualification_proves_agi':False,'qualification_proves_world_novelty':False},
    }
    payload['digest']=digest_payload(payload); return payload

if __name__=='__main__':
    r=run_release_qualification(); print(f"autonomous_meta_language_ontology_birth: {r['status']} {r['passed']}/{r['total']} digest={r['digest']}")
    for k,v in r['checks'].items():
        if not v: print('FAIL',k)
    raise SystemExit(0 if r['status'].startswith('PASS') else 1)
