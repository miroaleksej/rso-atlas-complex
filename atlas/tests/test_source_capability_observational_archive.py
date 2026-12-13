"""Domain-neutral source-capability and observational-archive freeze regression."""
import pytest
from source.lawspace.research_cycle import AdaptiveResearchKernelOwner


def observational_request():
    return {
        "source_capability": {
            "class": "OBSERVATIONAL_ARCHIVE",
            "source_id": "ARCHIVE-X",
            "supports_arbitrary_state_intervention": False,
            "supports_natural_sample_retrieval": True,
        },
        "observational_archive_request": {
            "archive_id": "ARCHIVE-X",
            "source_manifest_digest": "MANIFEST-DIGEST",
            "measurement_adapter_owner": "DOMAIN-MEASUREMENT-ADAPTER/1.0.0",
            "selection_rule": "PRECOMMITTED",
            "selection_seed": "S1",
            "natural_samples_only": True,
            "outcomes_inspected_prefreeze": False,
            "sample_contracts": [
                {"sample_id": "A", "locator": {"index": 10}, "role": "FRESH"},
                {"sample_id": "B", "locator": {"index": 20}, "role": "FRESH"},
            ],
            "transforms": [{"kind": "SCALE", "value": 2}],
            "observable_contract": {"raw_fields": ["u", "v"]},
        },
    }


def test_legacy_source_capability_preserves_forward_oracle_behavior_but_marks_assumption():
    row = AdaptiveResearchKernelOwner._source_capability_contract({})
    assert row["class"] == "FORWARD_ORACLE"
    assert row["legacy_assumption_used"] is True
    assert row["arbitrary_state_probe_protocol_allowed"] is True


def test_explicit_observational_archive_forbids_arbitrary_intervention():
    row = AdaptiveResearchKernelOwner._source_capability_contract(observational_request())
    assert row["class"] == "OBSERVATIONAL_ARCHIVE"
    assert row["supports_arbitrary_state_intervention"] is False
    assert row["natural_sample_freeze_required"] is True
    assert row["arbitrary_state_probe_protocol_allowed"] is False


def test_observational_archive_cannot_claim_forward_intervention():
    req = observational_request()
    req["source_capability"]["supports_arbitrary_state_intervention"] = True
    with pytest.raises(ValueError, match="arbitrary-state intervention"):
        AdaptiveResearchKernelOwner._source_capability_contract(req)


def test_observational_protocol_freezes_natural_samples_before_outcomes():
    req = observational_request()
    source = AdaptiveResearchKernelOwner._source_capability_contract(req)
    row = AdaptiveResearchKernelOwner._freeze_observational_archive_protocol(
        req, source_capability=source, freeze_basis_digest="FAMILY-FREEZE",
    )
    assert row["status"] == "OBSERVATIONAL_ARCHIVE_PROTOCOL_FROZEN_AWAITING_FRESH_MEASUREMENTS"
    assert row["sample_ids"] == ["A", "B"]
    assert row["fresh_measurement_status"] == "NOT_ACQUIRED"
    assert row["outcomes_inspected_prefreeze"] is False
    assert row["claim_boundary"]["atlas_generated_arbitrary_world_states"] is False
    assert row["claim_boundary"]["scientific_law_established"] is False


def test_observational_protocol_rejects_prefreeze_outcome_inspection():
    req = observational_request()
    req["observational_archive_request"]["outcomes_inspected_prefreeze"] = True
    source = AdaptiveResearchKernelOwner._source_capability_contract(req)
    with pytest.raises(ValueError, match="must not be inspected"):
        AdaptiveResearchKernelOwner._freeze_observational_archive_protocol(
            req, source_capability=source, freeze_basis_digest="FAMILY-FREEZE",
        )


def test_observational_protocol_rejects_outcome_bearing_sample_contract():
    req = observational_request()
    req["observational_archive_request"]["sample_contracts"][0]["target_value"] = 1.23
    source = AdaptiveResearchKernelOwner._source_capability_contract(req)
    with pytest.raises(ValueError, match="outcome-bearing field"):
        AdaptiveResearchKernelOwner._freeze_observational_archive_protocol(
            req, source_capability=source, freeze_basis_digest="FAMILY-FREEZE",
        )


def test_observational_protocol_requires_unique_sample_ids():
    req = observational_request()
    req["observational_archive_request"]["sample_contracts"][1]["sample_id"] = "A"
    source = AdaptiveResearchKernelOwner._source_capability_contract(req)
    with pytest.raises(ValueError, match="must be unique"):
        AdaptiveResearchKernelOwner._freeze_observational_archive_protocol(
            req, source_capability=source, freeze_basis_digest="FAMILY-FREEZE",
        )


def test_protocol_digest_changes_when_prefrozen_sample_selection_changes():
    req1 = observational_request()
    req2 = observational_request()
    req2["observational_archive_request"]["sample_contracts"][1]["locator"]["index"] = 21
    source1 = AdaptiveResearchKernelOwner._source_capability_contract(req1)
    source2 = AdaptiveResearchKernelOwner._source_capability_contract(req2)
    a = AdaptiveResearchKernelOwner._freeze_observational_archive_protocol(req1, source_capability=source1, freeze_basis_digest="F")
    b = AdaptiveResearchKernelOwner._freeze_observational_archive_protocol(req2, source_capability=source2, freeze_basis_digest="F")
    assert a["digest"] != b["digest"]


def test_resident_observational_gap_reuses_existing_blind_archive_protocol(tmp_path, monkeypatch):
    """Movement-only evidence is a gap, never a manufactured force law."""
    from pathlib import Path
    from source.lawspace.api import LawSpaceAPI
    from source.lawspace.schema import digest_payload
    monkeypatch.setenv("PHI_STATE_DIR", str(tmp_path))
    root = Path(__file__).resolve().parents[1]
    source = observational_request()
    evidence = {
        "source": "SYNTHETIC_MOTION_ONLY_OBSERVATIONS",
        "status": "UNOBSERVED_RESPONSE_AXIS_NOT_IDENTIFIABLE",
        "observed_channels": ["position", "time"],
        "unobserved_channels_not_assumed": ["calibrated_action", "inertial_scale"],
        "observation_digest": digest_payload({"samples": [[0, 0], [1, 1], [2, 4]]}),
        "independent_world_attestation": False,
    }
    original = dict(
        phase="REPRESENTATION_GAP", episode_id="MOTION-ONLY-BLIND-1", domain_id="physics",
        question="What additional measured response and context would distinguish these motions?",
        gap_evidence=evidence, **source,
    )
    api = LawSpaceAPI(root)
    result = api.run_universal_observational_cycle(original)
    assert result["entry_mode"] == "ATTESTED_REPRESENTATION_GAP"
    assert result["phi_space"]["named_law_catalog_read"] is False
    assert result["observational_probe_design"]["status"] == "OBSERVATIONAL_ARCHIVE_PROTOCOL_FROZEN_AWAITING_FRESH_MEASUREMENTS"
    assert result["observational_probe_design"]["sample_ids"] == ["A", "B"]
    assert result["result"]["scientific_law_established"] is False
    assert result["source_capability"]["arbitrary_state_probe_protocol_allowed"] is False
    assert result["digest"] == digest_payload({k:v for k,v in result.items() if k not in ("digest", "atlas_claim")})
    assert api.run_universal_observational_cycle(original)["digest"] == result["digest"]
    with pytest.raises(ValueError, match="future outcomes"):
        api.run_universal_observational_cycle({**original,"future_responses":[1,2,3]})
    with pytest.raises(ValueError, match="gap evidence"):
        api.run_universal_observational_cycle({**original,"gap_evidence":{}})
    with pytest.raises(ValueError, match="capability"):
        api.run_universal_observational_cycle({**original,"source_capability":{}})
    with pytest.raises(ValueError, match="blind"):
        api.run_universal_observational_cycle({**original,"blind_no_named_law_catalog":False})


def test_resident_gap_forward_probe_requires_intervention_capability(tmp_path, monkeypatch):
    from pathlib import Path
    from source.lawspace.api import LawSpaceAPI
    monkeypatch.setenv("PHI_STATE_DIR", str(tmp_path))
    api = LawSpaceAPI(Path(__file__).resolve().parents[1])
    request = {
        "episode_id":"BLIND-ORACLE-PROBE", "phase":"REPRESENTATION_GAP",
        "domain_id":"physics", "question":"Which response distinguishes unknown models?",
        "gap_evidence":{"status":"OBSERVATIONALLY_INDISTINGUISHABLE", "source":"SYNTHETIC_CONTROL"},
        "source_capability":{"class":"FORWARD_ORACLE", "source_id":"SYNTHETIC-ORACLE",
                             "supports_arbitrary_state_intervention":True},
    }
    result = api.run_universal_observational_cycle(request)
    assert result["source_capability"]["arbitrary_state_probe_protocol_allowed"] is True
    assert result["operator_probe_design"]["status"] == "OPERATOR_PROBE_PROTOCOL_FROZEN_AWAITING_ATTESTED_RESPONSES"
    assert result["claim_boundary"]["atlas_generated_operator_responses"] is False
    assert result["result"]["scientific_law_established"] is False
    with pytest.raises(ValueError, match="intervention capability"):
        api.run_universal_observational_cycle({**request,"source_capability":{
            "class":"FORWARD_ORACLE","supports_arbitrary_state_intervention":False}})


def test_observation_only_gap_autoroutes_through_existing_adaptive_research(tmp_path, monkeypatch):
    """Without response labels, the organism derives a real measurement gap itself."""
    from pathlib import Path
    from source.lawspace.api import LawSpaceAPI
    from source.lawspace.schema import digest_payload
    monkeypatch.setenv("PHI_STATE_DIR", str(tmp_path))
    archive = observational_request()
    data = {"time":list(range(12)), "inputs": {
        "q7":{"unit":"m", "values":[float(i*i) for i in range(12)]},
        "q2":{"unit":"s", "values":[float(i) for i in range(12)]},
    }}
    request = {**archive, "phase":"REPRESENTATION_GAP", "episode_id":"AUTO-GAP-X",
        "domain_id":"physics", "question":"Which additional observable could separate models?",
        "observations":data}
    result = LawSpaceAPI(Path(__file__).resolve().parents[1]).run_universal_observational_cycle(request)
    evidence=result["gap_evidence"]
    assert evidence["status"]=="UNOBSERVED_RESPONSE_NO_CAUSAL_IDENTIFICATION"
    assert evidence["observed_channels"]==["q2", "q7"]
    assert evidence["measured_channel_rank"]==2
    assert evidence["independent_world_attestation"] is False
    assert evidence["digest"]==digest_payload({k:v for k,v in evidence.items() if k!="digest"})
    assert result["entry_mode"]=="ATTESTED_REPRESENTATION_GAP"
    assert result["phi_space"]["named_law_catalog_read"] is False
    assert result["observational_probe_design"]["status"]=="OBSERVATIONAL_ARCHIVE_PROTOCOL_FROZEN_AWAITING_FRESH_MEASUREMENTS"
    assert result["result"]["scientific_law_established"] is False
    assert not (tmp_path/"universal_knowledge_state.json").exists()
    again=LawSpaceAPI(Path(__file__).resolve().parents[1]).run_universal_observational_cycle(request)
    assert again["digest"]==result["digest"]


def test_observation_only_rank_confounded_does_not_claim_hidden_force():
    from source.lawspace.mathematical_invention import FunctionLanguageBirthEngine
    example={"time":list(range(9)), "inputs":{
        "sensor_a":{"unit":"m", "values":[float(i) for i in range(9)]},
        "sensor_b":{"unit":"m", "values":[2.*i for i in range(9)]},
        "frozen":{"unit":"m", "values":[3.0]*9},
    }}
    row=FunctionLanguageBirthEngine.diagnose_unresolved_observation_channels(example)
    assert row["measured_channel_rank"]==1
    assert row["measured_channel_nullity"]==2
    assert row["constant_channels"]==["frozen"]
    assert row["rank_is_not_structural_parameter_identifiability"] is True
    assert row["unobserved_physical_axes_not_inferred"] is True


def test_observation_only_gap_cannot_use_target_or_bad_measurements(tmp_path, monkeypatch):
    from pathlib import Path
    from source.lawspace.api import LawSpaceAPI
    monkeypatch.setenv("PHI_STATE_DIR", str(tmp_path))
    api=LawSpaceAPI(Path(__file__).resolve().parents[1])
    req={**observational_request(),"phase":"REPRESENTATION_GAP","episode_id":"NEG-GAP",
         "domain_id":"physics","question":"What measurement is missing?",
         "observations":{"time":list(range(7)), "inputs":{"q":{"unit":"m","values":list(range(7))}}}}
    for bad in (
        {"responses":{"y":{"unit":"N", "values":[1]*7}}},
        {"time":[0,1,2,3,4,5,5]},
        {"inputs":{"q":{"unit":"m","values":[1,2,3]}}},
    ):
        poisoned={**req, "observations":{**req["observations"], **bad}}
        with pytest.raises(ValueError):
            api.run_universal_observational_cycle(poisoned)
    with pytest.raises(ValueError, match="capability"):
        api.run_universal_observational_cycle({**req,"source_capability":None})
    with pytest.raises(ValueError, match="future outcomes"):
        api.run_universal_observational_cycle({**req,"future_responses":[1,2,3]})


def test_c18_junction_uses_current_observable_specs_and_not_stale_key():
    from source.organs.observations.source_capabilities import derive_theory_junction_residual_contract
    left = {"candidate_id":"AA", "payload":{"axis_ids":["physical.same"]}, "domain_ids":["physics"], "source_owner_ids":["OWNER"]}
    right = {"candidate_id":"BB", "payload":{"axis_ids":["physical.same"]}, "domain_ids":["physics"], "source_owner_ids":["OWNER"]}
    obs = {"observable_specs":[{"observable_id":"shared_measurement", "source_owner_id":"OWNER"}],
           "response_observable_ids":["shared_measurement"]}
    receipt=derive_theory_junction_residual_contract(left,right,left_observable_contract=obs,right_observable_contract=obs)
    assert receipt["shared_observable_ids"] == ["shared_measurement"]
    assert receipt["primary_gap"] == "PREDICTION_COMPATIBILITY_OR_CONFLICT_ON_SHARED_OBSERVABLE"
    assert receipt["scientific_promotion_allowed"] is False


def test_c18_junction_does_not_invent_a_shared_response_from_shared_axis():
    from source.organs.observations.source_capabilities import derive_theory_junction_residual_contract
    left={"candidate_id":"AA", "payload":{"axis_ids":["physics.energy"]},"domain_ids":["physics"]}
    right={"candidate_id":"BB", "payload":{"axis_ids":["physics.energy"]},"domain_ids":["physics"]}
    a={"observable_specs":[{"observable_id":"spectral_response"}]}
    b={"observable_specs":[{"observable_id":"thermodynamic_response"}]}
    receipt=derive_theory_junction_residual_contract(left,right,left_observable_contract=a,right_observable_contract=b)
    assert receipt["shared_observable_ids"] == []
    assert receipt["primary_gap"] == "SHARED_COORDINATE_COMPOSITION_OR_REGIME_GAP"


def test_c18_existing_api_preserves_unresolved_junctions_and_detects_identity(tmp_path):
    from source.organs.orchestration.api import LawSpaceAPI
    from source.organs.foundation.schema import digest_payload
    from source.ai.knowledge_evolution import _empty_state
    import json
    root=tmp_path
    (root/'data'/'knowledge').mkdir(parents=True)
    jid='THEORY-JUNCTION-TEST'
    state={
      'theory_junction_residuals':[{'junction_id':jid,'left_candidate_id':'A','right_candidate_id':'B','shared_observable_ids':[]}],
      'candidate_discriminating_observable_contracts':[
        {'candidate_id':c,'observable_specs':[{'observable_id':'metric','source_owner_id':'SAME','formula_digest':'F'}]}
        for c in ('A','B')],
      'candidate_measurement_projection_contracts':[],
      'candidate_prediction_lowerings':[],
    }
    state = {**_empty_state(), **state}
    state['digest'] = digest_payload({k: v for k, v in state.items() if k != 'digest'})
    (root/'data'/'knowledge'/'knowledge_evolution_state.json').write_text(json.dumps(state))
    receipt=LawSpaceAPI(root).assess_phi_theory_junction_prediction_readiness([jid])
    assert receipt['shared_response_identified_count']==1
    assert receipt['legacy_shared_response_missed_count']==1
    assert receipt['rows'][0]['status']=='SAME_SOURCE_OWNER_REUSE_NOT_A_NOVEL_PREDICTION'
    assert receipt['qualified_novel_numeric_predictions']==0
    assert receipt['scientific_promotion_allowed'] is False
