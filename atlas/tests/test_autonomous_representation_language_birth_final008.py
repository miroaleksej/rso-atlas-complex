from pathlib import Path
from evaluation.autonomous_representation_language_birth_qualification import run_release_qualification
from source.lawspace.mathematical_invention import MathematicalInventionKernel

def test_final008_qualification_passes():
    root=Path(__file__).resolve().parents[1]
    out=run_release_qualification(root)
    assert out["status"]=="PASS_AUTONOMOUS_REPRESENTATION_LANGUAGE_BIRTH_FINAL_008"
    assert out["passed"]==out["total"]

def test_final008_does_not_birth_class_without_stalled_history():
    root=Path(__file__).resolve().parents[1]
    kernel=MathematicalInventionKernel(root)
    residual=[{"environment_id":"E1","x":1},{"environment_id":"E2","x":2},{"environment_id":"E3","x":3},{"environment_id":"E4","x":4}]
    failure=kernel.representation_failure_detector.detect(frozen_problem="Q",revision_history=[{"goal_closure_gain":0.0}],residual_rows=residual)
    out=kernel.representation_language_birth.synthesize(failure_receipt=failure,frozen_problem="Q",evidence_rows=[{"case":"A","x":1,"y":0}]*4,target_field="y",group_field="case")
    assert failure["warranted"] is False
    assert out["status"]=="REPRESENTATION_LANGUAGE_BIRTH_BLOCKED_NO_CLASS_FAILURE"


def test_group_constant_metadata_is_not_inferred_as_relation_argument(tmp_path):
    kernel=MathematicalInventionKernel(tmp_path)
    rows=[]
    for idx in range(4):
        nodes=[f"p{idx}_{j}" for j in range(4)]
        for a,b in ((nodes[0],nodes[1]),(nodes[1],nodes[2]),(nodes[2],nodes[3])):
            rows.append({"trial":f"P{idx}","src":a,"dst":b,"label":"COHERENT","environment_id":f"P{idx}"})
    for idx in range(4):
        nodes=[f"n{idx}_{j}" for j in range(4)]
        for a,b in ((nodes[0],nodes[1]),(nodes[1],nodes[0]),(nodes[2],nodes[3])):
            rows.append({"trial":f"N{idx}","src":a,"dst":b,"label":"FRAGMENTED","environment_id":f"N{idx}"})
    failure=kernel.representation_failure_detector.detect(
        frozen_problem="fresh structural blind task",
        revision_history=[{"goal_gap_before":1.0,"goal_gap_after":1.0},{"goal_gap_before":1.0,"goal_gap_after":1.0}],
        residual_rows=rows,
    )
    birth=kernel.representation_language_birth.synthesize(
        failure_receipt=failure,frozen_problem="fresh structural blind task",
        evidence_rows=rows,target_field="label",group_field="trial",
    )
    relation=birth["representation_class"]["definition"]["relations"][0]
    assert set(relation["argument_fields"])=={"src","dst"}
    validation=kernel.representation_language_birth.validate(birth_receipt=birth,evidence_rows=rows)
    assert validation["accepted"] is True
    assert validation["goal_closure_gain"]>0.0
