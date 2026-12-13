"""Qualification for FINAL-008 Autonomous Representation Language Birth.

This is a mechanism qualification.  It demonstrates that Atlas can diagnose a
stalled representation class, synthesize a research-local representation
signature from a minimal DSL, and pass a non-renaming/goal-closure holdout gate.
It does not claim world-novel mathematics or AGI.
"""
from __future__ import annotations
from pathlib import Path
from typing import Any, Mapping
from source.lawspace.api import LawSpaceAPI
from source.lawspace.knowledge_evolution import UniversalProofMechanismMemoryOwner
from source.lawspace.mathematical_invention import MathematicalInventionKernel
from source.lawspace.schema import digest_payload

OWNER_ID="ATLAS-AUTONOMOUS-REPRESENTATION-LANGUAGE-BIRTH-QUALIFICATION/1.0.0"

def _rows():
    rows=[]
    for idx in range(3):
        nodes=[f"a{idx}{j}" for j in range(1,5)]
        for a,b in ((nodes[0],nodes[1]),(nodes[1],nodes[2]),(nodes[2],nodes[3])):
            rows.append({"case_id":f"C{idx}","left":a,"right":b,"outcome":"CONNECTED","environment_id":f"C{idx}"})
    for idx in range(3,6):
        nodes=[f"b{idx}{j}" for j in range(1,5)]
        for a,b in ((nodes[0],nodes[1]),(nodes[1],nodes[0]),(nodes[2],nodes[3])):
            rows.append({"case_id":f"C{idx}","left":a,"right":b,"outcome":"DISCONNECTED","environment_id":f"C{idx}"})
    return rows

def run_release_qualification(root: str|Path|None=None) -> Mapping[str,Any]:
    root=Path(root or Path(__file__).resolve().parents[1])
    kernel=MathematicalInventionKernel(root); rows=_rows()
    blocked=kernel.representation_failure_detector.detect(
        frozen_problem="blind structural classification",revision_history=[{"goal_gap_before":1.0,"goal_gap_after":1.0}],residual_rows=rows,
    )
    failure=kernel.representation_failure_detector.detect(
        frozen_problem="blind structural classification",
        revision_history=[{"goal_gap_before":1.0,"goal_gap_after":1.0},{"goal_gap_before":1.0,"goal_gap_after":1.0}],residual_rows=rows,
    )
    birth=kernel.representation_language_birth.synthesize(
        failure_receipt=failure,frozen_problem="blind structural classification",evidence_rows=rows,target_field="outcome",group_field="case_id",
    )
    validation=kernel.representation_language_birth.validate(birth_receipt=birth,evidence_rows=rows)
    rep=dict(birth.get("representation_class") or {}); definition=dict(rep.get("definition") or {})
    memory_ids={str(x.get("mechanism_id")) for x in UniversalProofMechanismMemoryOwner().canonical_seed()}
    api=LawSpaceAPI(root)
    api_result=api.birth_phi_representation_language(failure_receipt=failure,frozen_problem="blind structural classification",evidence_rows=rows,target_field="outcome",group_field="case_id")
    checks={
        "class_failure_does_not_fire_on_single_failed_revision": blocked.get("warranted") is False,
        "persistent_stalled_goal_gap_triggers_class_inadequacy_hypothesis": failure.get("warranted") is True and failure.get("status")=="REPRESENTATION_CLASS_INADEQUACY_HYPOTHESIS",
        "representation_class_is_content_addressed_and_research_local": str(rep.get("representation_class_id","")).startswith("BORN-R-") and rep.get("canonical") is False and rep.get("research_local") is True,
        "representation_definition_language_has_full_semantics": all(k in definition for k in ("carrier","relations","operations","equivalence","observation_map","candidate_invariants","composition_rules")),
        "named_representation_catalog_not_selected": definition.get("known_representation_name") is None and birth.get("claim_boundary",{}).get("named_representation_selected") is False,
        "relation_arity_is_inferred_from_evidence": bool(definition.get("relations")) and definition["relations"][0].get("arity")==2,
        "non_renaming_gate_passes": validation.get("non_renaming_gate") is True,
        "axis_only_ablation_is_inadequate": float(validation.get("axis_only_ablation_accuracy",1.0)) < 0.5,
        "born_representation_improves_holdout_goal_closure": float(validation.get("born_representation_holdout_accuracy",0.0)) >= 0.75 and float(validation.get("goal_closure_gain",0.0)) > 0.0,
        "validated_class_remains_noncanonical": validation.get("accepted") is True and validation.get("claim_boundary",{}).get("validated_research_local_class_is_canonical") is False,
        "common_memory_contains_representation_language_mechanisms": {"PM-REPRESENTATION-CLASS-FAILURE","PM-REPRESENTATION-LANGUAGE-BIRTH","PM-NON-RENAMING-GOAL-CLOSURE"} <= memory_ids,
        "read_only_api_exposes_birth_and_validation": isinstance(api_result.get("birth"),Mapping) and isinstance(api_result.get("validation"),Mapping) and api_result["validation"].get("accepted") is True,
        "final007_axis_mode_preserved_while_final008_mode_exists": "AUTONOMOUS_REPRESENTATION_LANGUAGE" in (root/"source/organs/research/closed_loop_research.py").read_text(encoding="utf-8") and "ADAPTIVE_CONTEXT_AXIS" in (root/"source/organs/research/closed_loop_research.py").read_text(encoding="utf-8"),
    }
    payload={"schema":"phi-autonomous-representation-language-birth-qualification/v1","owner_id":OWNER_ID,"status":"PASS_AUTONOMOUS_REPRESENTATION_LANGUAGE_BIRTH_FINAL_008" if all(checks.values()) else "FAIL_AUTONOMOUS_REPRESENTATION_LANGUAGE_BIRTH_FINAL_008","passed":sum(bool(v) for v in checks.values()),"total":len(checks),"checks":checks,"failure":failure,"birth":birth,"validation":validation,"claim_boundary":{"qualification_proves_world_novel_representation":False,"qualification_proves_agi":False}}
    payload["digest"]=digest_payload(payload); return payload

if __name__=="__main__":
    r=run_release_qualification(); print(f"autonomous_representation_language_birth: {r['status']} {r['passed']}/{r['total']} digest={r['digest']}")
    for k,v in r["checks"].items():
        if not v: print("FAIL",k)
    raise SystemExit(0 if r["status"].startswith("PASS") else 1)
