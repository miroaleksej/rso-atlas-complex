"""Measurement-driven orchestration of the existing axis-modeling owner.

The adapter is an explicitly supplied measurement capability, not a truth oracle
available to the search owner. A digest binds an answer to its frozen request;
it is integrity evidence, not independent world attestation. Validation used by
axis selection is development data. Final evaluation is revealed once after fit.
"""
from __future__ import annotations

from copy import deepcopy
import json
import math
import os
from pathlib import Path
from typing import Any, Mapping, Protocol

from source.organs.mathematics.axis_modeling import AxisModelingDataset, AxisModelingOwner
from source.organs.mathematics.adaptive_axis import AdaptiveAxisDiscoveryOwner
from source.organs.foundation.execution_policy import load_execution_policy, require_action
from source.organs.foundation.runtime import LawSpaceRuntime
from source.organs.verification.scientific_verification import IndependentArtifactVerifier, ScientificVerificationCore
from source.organs.foundation.schema import digest_payload


def seal(payload: Mapping[str, Any]) -> dict[str, Any]:
    row = deepcopy(dict(payload))
    row.pop("digest", None)
    row["digest"] = digest_payload(row)
    return row


class MeasurementAdapter(Protocol):
    def measure(self, request: Mapping[str, Any]) -> Mapping[str, Any]: ...

    def reveal_holdout(self, request: Mapping[str, Any]) -> Mapping[str, Any]: ...


class ClosedLoopResearchOwner:
    """Residual -> generated coordinate -> intervention -> refit -> heldout test."""

    owner_id = "CLOSED-LOOP-AXIS-RESEARCH/1.0.0"

    def __init__(self, root: str | Path | None = None) -> None:
        self.modeling = AxisModelingOwner()
        self.root = Path(root or Path(__file__).resolve().parents[3])
        self.runtime = object.__new__(LawSpaceRuntime)
        self.runtime.root = self.root

    def _revision_state_path(self) -> Path:
        return self.runtime.external_state_path("autonomous_representation_revisions")

    def _record_revision(self, receipt: Mapping[str, Any]) -> None:
        path = self._revision_state_path(); path.parent.mkdir(parents=True, exist_ok=True)
        if path.is_file():
            state = json.loads(path.read_text(encoding="utf-8"))
            core = {k: v for k, v in dict(state).items() if k != "digest"}
            if state.get("schema") != "phi-autonomous-representation-revision-state/v1" or state.get("digest") != digest_payload(core):
                raise ValueError("autonomous representation revision state digest mismatch")
            rows = [dict(x) for x in state.get("revisions", ())]
        else:
            rows = []
        rows.append({
            "revision_digest": receipt.get("digest"),
            "status": receipt.get("status"),
            "world_verification_digest": receipt.get("world_verification", {}).get("verification_digest"),
            "research_local_axis_ids": receipt.get("research_region", {}).get("research_local_axis_ids", []),
            "research_local_representation_class_ids": receipt.get("research_region", {}).get("research_local_representation_class_ids", []),
            "canonical_registry_mutated": False,
        })
        body = {"schema": "phi-autonomous-representation-revision-state/v1", "owner_id": self.owner_id, "revisions": rows}
        body["digest"] = digest_payload(body)
        tmp = path.with_suffix(path.suffix + ".tmp")
        tmp.write_text(json.dumps(body, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        os.replace(tmp, path)

    def revision_state(self) -> Mapping[str, Any]:
        """Digest-validated external state for autonomous research-local revisions."""
        path = self._revision_state_path()
        if not path.is_file():
            payload = {
                "schema": "phi-autonomous-representation-revision-state-view/v1",
                "owner_id": self.owner_id,
                "status": "NO_AUTONOMOUS_REPRESENTATION_REVISIONS",
                "revision_count": 0,
                "research_local_revision_count": 0,
                "canonical_mutation_count": 0,
                "state_digest": None,
            }
            return seal(payload)
        state = json.loads(path.read_text(encoding="utf-8"))
        core = {k: v for k, v in dict(state).items() if k != "digest"}
        if state.get("schema") != "phi-autonomous-representation-revision-state/v1" or state.get("digest") != digest_payload(core):
            raise ValueError("autonomous representation revision state digest mismatch")
        rows = [dict(x) for x in state.get("revisions", ())]
        payload = {
            "schema": "phi-autonomous-representation-revision-state-view/v1",
            "owner_id": self.owner_id,
            "status": "AUTONOMOUS_REPRESENTATION_REVISION_STATE_READY",
            "revision_count": len(rows),
            "research_local_revision_count": sum(1 for x in rows if x.get("status") in {"WORLD_MEASUREMENT_RESEARCH_LOCAL_REPRESENTATION_REVISED","WORLD_MEASUREMENT_RESEARCH_LOCAL_REPRESENTATION_LANGUAGE_BORN","WORLD_MEASUREMENT_RESEARCH_LOCAL_META_LANGUAGE_ONTOLOGY_BORN"}),
            "representation_language_birth_count": sum(1 for x in rows if x.get("status") == "WORLD_MEASUREMENT_RESEARCH_LOCAL_REPRESENTATION_LANGUAGE_BORN"),
            "meta_language_ontology_birth_count": sum(1 for x in rows if x.get("status") == "WORLD_MEASUREMENT_RESEARCH_LOCAL_META_LANGUAGE_ONTOLOGY_BORN"),
            "canonical_mutation_count": sum(1 for x in rows if x.get("canonical_registry_mutated") is True),
            "state_digest": state.get("digest"),
        }
        return seal(payload)

    @staticmethod
    def _response(response: Mapping[str, Any], request: Mapping[str, Any]) -> dict[str, Any]:
        row = deepcopy(dict(response))
        if row.get("digest") != seal(row)["digest"]:
            raise ValueError("measurement response digest mismatch")
        if row.get("request_digest") != request["digest"]:
            raise ValueError("measurement response is not bound to frozen request")
        if not row.get("provenance"):
            raise ValueError("measurement provenance required")
        return row

    def revise_from_attested_measurement(
        self,
        autonomous_execution: Mapping[str, Any],
        artifact_receipt: Mapping[str, Any],
        *,
        trust_store_path: str | Path | None = None,
    ) -> Mapping[str, Any]:
        """Turn independently attested measurement rows into research-local representation revision.

        The revision specification must have been frozen inside the autonomous
        measurement plan before observation.  This method may mount/persist a
        research-local axis but never mutates the canonical axis registry and
        never performs scientific-law promotion.
        """
        require_action(load_execution_policy(self.root), "AUTONOMOUS_REPRESENTATION_REVISION")
        outer = dict(autonomous_execution); embedded = str(outer.pop("digest", ""))
        if autonomous_execution.get("schema") != "phi-autonomous-measurement-execution/v1" or not embedded or embedded != digest_payload(outer):
            raise ValueError("autonomous measurement execution digest mismatch")
        execution = dict(autonomous_execution.get("execution_receipt") or {})
        erow = dict(execution); eembedded = str(erow.pop("digest", ""))
        if execution.get("schema") != "phi-measurement-execution-receipt/v1" or not eembedded or eembedded != digest_payload(erow):
            raise ValueError("measurement execution receipt digest mismatch")
        if not IndependentArtifactVerifier.receipt_valid(artifact_receipt, require_world_attestation=True, trust_store_path=trust_store_path):
            raise ValueError("representation revision requires valid WORLD artifact attestation")
        response = dict(execution.get("adapter_response") or {})
        if str(artifact_receipt.get("artifact_id", "")) != str(response.get("artifact_id", "")):
            raise ValueError("WORLD artifact id does not match measurement response")
        if str(artifact_receipt.get("content_digest", "")).lower() != str(response.get("artifact_content_digest", "")).lower():
            raise ValueError("WORLD artifact digest does not match measurement response")
        proposer = str(artifact_receipt.get("proposer_owner", "")).strip()
        bundle = {
            "proposer_owner": proposer,
            "evidence_class": "INTERNAL_MEASUREMENT",
            "claim_values": {}, "source_receipts": [], "claim_receipts": [],
            "artifact_receipts": [dict(artifact_receipt)],
            "required_artifact_ids": [str(response.get("artifact_id"))],
        }
        verification = ScientificVerificationCore().verify_bundle(bundle, trust_store_path=trust_store_path)
        if verification.get("scientific_candidate_allowed") is not True or verification.get("world_attestation_ready") is not True:
            raise ValueError("WORLD measurement did not pass authoritative scientific verification")
        spec = dict(autonomous_execution.get("representation_revision_spec") or {})
        spec_core = {k: v for k, v in spec.items() if k != "digest"}
        if spec.get("schema") != "phi-representation-revision-spec/v1" or not spec.get("digest") or spec.get("digest") != digest_payload(spec_core):
            raise ValueError("frozen representation_revision_spec is required")
        revision_mode=str(spec.get("mode", "")).upper()
        if revision_mode not in {"ADAPTIVE_CONTEXT_AXIS","AUTONOMOUS_REPRESENTATION_LANGUAGE","AUTONOMOUS_META_LANGUAGE_ONTOLOGY"}:
            raise ValueError("unsupported representation revision mode")
        domain_id = str(spec.get("domain_id", "")).strip()
        outcome_field = str(spec.get("outcome_field", "")).strip()
        context_fields = [str(x).strip() for x in spec.get("context_fields", ()) if str(x).strip()]
        study_field = str(spec.get("study_id_field", "")).strip()
        rows = [dict(x) for x in dict(response.get("measurement") or {}).get("rows", ()) if isinstance(x, Mapping)]
        if not domain_id or not outcome_field or not context_fields or not study_field or len(rows) < 2:
            raise ValueError("representation revision spec/measurement rows incomplete")
        records = []
        for index, row in enumerate(rows):
            if outcome_field not in row or study_field not in row or any(field not in row for field in context_fields):
                raise ValueError("measurement row missing frozen representation revision field")
            outcome = str(row[outcome_field]).strip()
            study_id = str(row[study_field]).strip()
            if not outcome or not study_id:
                raise ValueError("representation revision outcome/study id must be non-empty")
            records.append({
                "record_id": f"{response.get('artifact_id')}:{index}",
                "study_id": study_id,
                "outcome_class": outcome,
                "context": {field: row[field] for field in context_fields},
            })
        adaptive = AdaptiveAxisDiscoveryOwner()
        scan = adaptive.scan(
            domain_id=domain_id, evidence_records=records,
            minimum_coverage=float(spec.get("minimum_coverage", 0.60)),
            minimum_information_gain_bits=float(spec.get("minimum_information_gain_bits", 0.05)),
            minimum_independent_study_support=int(spec.get("minimum_independent_study_support", 2)),
            maximum_grouped_permutation_p=float(spec.get("maximum_grouped_permutation_p", 0.05)),
            minimum_loso_gain=float(spec.get("minimum_loso_gain", 0.0)),
        )
        ready = [dict(x) for x in scan.get("candidate_axes", ()) if x.get("causal_readiness_pass") is True]
        proposal = admission = None
        research_region = adaptive.mount_research_region(domain_id=domain_id, provisional_admissions=[])
        status = "WORLD_MEASUREMENT_REPRESENTATION_GAP_PRESERVED"
        if len(ready) == 1:
            source_dimension = str(ready[0]["context_dimension"])
            p = adaptive.build_proposal_from_scan(scan_result=scan, source_dimension=source_dimension, evidence_records=records)
            proposal = p.to_dict()
            admission = dict(adaptive.admit_provisional_axis(scan_result=scan, source_dimension=source_dimension, proposal=p))
            research_region = dict(adaptive.mount_research_region(domain_id=domain_id, provisional_admissions=[admission]))
            if admission.get("research_region_mount_allowed") is True:
                status = "WORLD_MEASUREMENT_RESEARCH_LOCAL_REPRESENTATION_REVISED"
        elif len(ready) > 1:
            status = "WORLD_MEASUREMENT_MULTIPLE_REPRESENTATIONS_REQUIRE_DISCRIMINATION"

        representation_language_birth = None
        representation_language_validation = None
        meta_language_ontology_birth = None
        meta_language_ontology_validation = None
        if revision_mode in {"AUTONOMOUS_REPRESENTATION_LANGUAGE","AUTONOMOUS_META_LANGUAGE_ONTOLOGY"} and status != "WORLD_MEASUREMENT_RESEARCH_LOCAL_REPRESENTATION_REVISED":
            from source.organs.mathematics.mathematical_invention import MathematicalInventionKernel
            invention = MathematicalInventionKernel(self.root)
            history = [dict(x) for x in spec.get("prior_revision_history", ()) if isinstance(x, Mapping)]
            history.append({
                "revision_kind":"ADAPTIVE_CONTEXT_AXIS",
                "goal_closure_gain": 0.0 if not ready else float(max((x.get("information_gain_bits",0.0) or 0.0) for x in ready)),
                "status": status,
            })
            residual_rows=[]
            for idx,row in enumerate(rows):
                residual_rows.append({**dict(row), "environment_id": str(row.get(study_field, idx)), "case_id": str(row.get(study_field, idx))})
            failure = invention.representation_failure_detector.detect(
                frozen_problem=str(spec.get("frozen_problem") or autonomous_execution.get("measurement_request",{}).get("question") or "WORLD_MEASUREMENT_REPRESENTATION_GAP"),
                revision_history=history, residual_rows=residual_rows,
            )
            representation_language_birth = invention.representation_language_birth.synthesize(
                failure_receipt=failure,
                frozen_problem=str(spec.get("frozen_problem") or autonomous_execution.get("measurement_request",{}).get("question") or "WORLD_MEASUREMENT_REPRESENTATION_GAP"),
                evidence_rows=rows, target_field=outcome_field, group_field=study_field,
            )
            if representation_language_birth.get("status") == "GENERATED_REPRESENTATION_CLASS_PROPOSED":
                representation_language_validation = invention.representation_language_birth.validate(
                    birth_receipt=representation_language_birth, evidence_rows=rows
                )
                if representation_language_validation.get("accepted") is True:
                    rid=representation_language_birth.get("representation_class",{}).get("representation_class_id")
                    research_region={**dict(research_region), "research_local_representation_class_ids":[rid] if rid else [], "representation_language_birth_digest":representation_language_birth.get("digest"), "representation_language_validation_digest":representation_language_validation.get("digest")}
                    status="WORLD_MEASUREMENT_RESEARCH_LOCAL_REPRESENTATION_LANGUAGE_BORN"
            if revision_mode == "AUTONOMOUS_META_LANGUAGE_ONTOLOGY" and not (representation_language_validation or {}).get("accepted"):
                meta_language_ontology_birth = invention.meta_language_ontology_birth.synthesize(
                    failure_receipt=failure,
                    prior_language_validation=representation_language_validation,
                    frozen_problem=str(spec.get("frozen_problem") or autonomous_execution.get("measurement_request",{}).get("question") or "WORLD_MEASUREMENT_REPRESENTATION_GAP"),
                    evidence_rows=rows,
                    target_field=outcome_field,
                    group_field=study_field,
                )
                if meta_language_ontology_birth.get("status") == "META_LANGUAGE_CONSTRUCTOR_PORTFOLIO_BORN":
                    meta_language_ontology_validation = invention.meta_language_ontology_birth.validate(
                        birth_receipt=meta_language_ontology_birth,
                        evidence_rows=rows,
                        prior_max_constructor_arity=int(spec.get("prior_max_constructor_arity", 2)),
                    )
                    if meta_language_ontology_validation.get("accepted") is True:
                        oid=(meta_language_ontology_validation.get("ontology_object") or {}).get("ontology_object_id")
                        research_region={
                            **dict(research_region),
                            "research_local_ontology_object_ids":[oid] if oid else [],
                            "meta_language_ontology_birth_digest":meta_language_ontology_birth.get("digest"),
                            "meta_language_ontology_validation_digest":meta_language_ontology_validation.get("digest"),
                        }
                        status="WORLD_MEASUREMENT_RESEARCH_LOCAL_META_LANGUAGE_ONTOLOGY_BORN"
        payload = {
            "schema": "phi-autonomous-world-representation-revision/v1",
            "owner_id": self.owner_id,
            "status": status,
            "autonomous_execution_digest": autonomous_execution.get("digest"),
            "artifact_receipt_id": artifact_receipt.get("artifact_receipt_id"),
            "world_verification": verification,
            "representation_revision_spec": spec,
            "adaptive_axis_scan": scan,
            "research_local_axis_proposal": proposal,
            "provisional_admission": admission,
            "research_region": research_region,
            "representation_language_birth": representation_language_birth,
            "representation_language_validation": representation_language_validation,
            "meta_language_ontology_birth": meta_language_ontology_birth,
            "meta_language_ontology_validation": meta_language_ontology_validation,
            "mutation_performed": status in {"WORLD_MEASUREMENT_RESEARCH_LOCAL_REPRESENTATION_REVISED","WORLD_MEASUREMENT_RESEARCH_LOCAL_REPRESENTATION_LANGUAGE_BORN","WORLD_MEASUREMENT_RESEARCH_LOCAL_META_LANGUAGE_ONTOLOGY_BORN"},
            "claim_boundary": {
                "world_attestation_is_scientific_law": False,
                "research_local_revision_is_canonical_axis": False,
                "research_local_representation_class_is_canonical": False,
                "research_local_meta_language_ontology_is_canonical": False,
                "canonical_axis_registry_mutated": False,
                "scientific_law_promoted": False,
                "human_authorization_performed": False,
            },
        }
        receipt = seal(payload)
        self._record_revision(receipt)
        return receipt

    def run(self, request: Mapping[str, Any], adapter: MeasurementAdapter) -> Mapping[str, Any]:
        req = deepcopy(dict(request))
        dataset = deepcopy(req["dataset"])
        ds = AxisModelingDataset.from_mapping(dataset)
        ds.validate()
        budget = req.get("measurement_budget", 3)
        tolerance = float(req.get("final_nrmse_tolerance", 0.25))
        if isinstance(budget, bool) or not isinstance(budget, int) or budget < 1:
            raise ValueError("measurement_budget must be a positive integer")
        if not math.isfinite(tolerance) or tolerance <= 0:
            raise ValueError("final_nrmse_tolerance must be finite and positive")
        validation = tuple(req.get("validation_regime_ids", ()))
        if not validation or not set(validation).issubset(set(ds.regime_ids)):
            raise ValueError("explicit development validation regimes required")
        holdout_commitment = str(req.get("holdout_dataset_digest", ""))
        if len(holdout_commitment) != 64 or any(c not in '0123456789abcdef' for c in holdout_commitment):
            raise ValueError("pre-search final holdout digest commitment required")
        policy = seal({
            "initial_dataset_digest": digest_payload(dataset),
            "measurement_budget": budget, "final_nrmse_tolerance": tolerance,
            "validation_regime_ids": list(validation),
            "holdout_dataset_digest": holdout_commitment,
            "representation_class": "EXISTING_AXIS_MODELING_RESIDUAL_LOCALIZATION",
            "scientific_promotion_allowed": False,
        })
        def fit() -> Mapping[str, Any]:
            return self.modeling.run({"dataset": dataset, "seed": int(req.get("seed", 0)),
                                      "ood_regime_ids": list(validation),
                                      "combination_materialization_budget": 0})

        model = fit()
        initial_digest = model["digest"]
        journal: list[dict[str, Any]] = []
        stop = "MEASUREMENT_BUDGET_EXHAUSTED"
        for index in range(budget):
            candidate = model.get("best_axis_birth")
            if not candidate or candidate.get("ood_rmse_fractional_improvement", 0) <= 0:
                stop = "NO_USEFUL_RESIDUAL_AXIS_CANDIDATE"
                break
            observed = [dict(zip((a["axis_id"] for a in dataset["axes"]), vals))
                        for vals in zip(*(a["values"] for a in dataset["axes"]))]
            design = self.modeling.design_discriminating_experiment(model, observed_points=observed)
            selected = design.get("selected_experiment")
            if not selected or selected["prediction_span"] <= 1e-12:
                stop = "NO_DISCRIMINATING_MEASUREMENT_AVAILABLE"
                break
            point = dict(selected["axis_values"])
            # Evaluate the actual selected best model, which can differ from other
            # candidates used to rank the experiment frontier.
            predictions = self.modeling.predict_frozen_axis_candidate(model, point)
            experiment = seal({
                "round": index, "policy_digest": policy["digest"],
                "model_digest": model["digest"], "design_digest": design["digest"],
                "previous_round_digest": journal[-1]["digest"] if journal else None,
                "axis_values": point,
                "predictions": {k: predictions[k] for k in ("baseline_prediction", "augmented_prediction")},
            })
            response = self._response(adapter.measure(deepcopy(experiment)), experiment)
            if response.get("axis_values") != point:
                raise ValueError("response measured a different point")
            value = float(response["observed"])
            sigma = response.get("sigma")
            if not math.isfinite(value):
                raise ValueError("nonfinite measured target")
            if dataset.get("sigma") is not None:
                if sigma is None or not math.isfinite(float(sigma)) or float(sigma) <= 0:
                    raise ValueError("measured uncertainty required")
                dataset["sigma"].append(float(sigma))
            dataset["y"].append(value)
            dataset["regime_ids"].append("ACQUIRED_TRAIN_" + experiment["digest"][:12])
            for axis in dataset["axes"]:
                axis["values"].append(point[axis["axis_id"]])
            updated = fit()
            journal.append(seal({
                "experiment": experiment, "response": response,
                "axis_before": {k: candidate.get(k) for k in
                                ("axis_id", "source_axis_id", "generated_coordinate", "frozen_model")},
                "baseline_absolute_error": abs(value - predictions["baseline_prediction"]),
                "candidate_absolute_error": abs(value - predictions["augmented_prediction"]),
                "revised_model_digest": updated["digest"],
                "fit_data_digest": digest_payload(dataset),
                "axis_semantic_admission": model.get("semantic_axis_admission"),
            }))
            model = updated

        # Nothing may be fitted or selected after this request.
        final_freeze = seal({"policy_digest": policy["digest"], "model_digest": model["digest"],
                             "journal_digest": digest_payload(journal),
                             "fit_data_digest": digest_payload(dataset)})
        response = self._response(adapter.reveal_holdout(deepcopy(final_freeze)), final_freeze)
        holdout = response["dataset"]
        if digest_payload(holdout) != holdout_commitment:
            raise ValueError("final holdout differs from pre-search commitment")
        hds = AxisModelingDataset.from_mapping(holdout)
        hds.validate()
        if set(hds.regime_ids) & set(dataset["regime_ids"]):
            raise ValueError("final holdout regimes overlap development data")
        if (hds.observable_id, hds.observable_units) != (ds.observable_id, ds.observable_units):
            raise ValueError("final observable semantics changed")
        if [(a.axis_id, a.domain, a.units) for a in hds.axes] != [(a.axis_id, a.domain, a.units) for a in ds.axes]:
            raise ValueError("final axis semantics changed")
        before_points = {tuple(p.values()) for p in
                         [dict(zip((a["axis_id"] for a in dataset["axes"]), vals))
                          for vals in zip(*(a["values"] for a in dataset["axes"]))]}
        if before_points & set(zip(*(a.values for a in hds.axes))):
            raise ValueError("final holdout repeats development input points")
        evaluation = self.modeling.evaluate_frozen_axis_candidate(model, holdout)
        supported = (bool(journal) and evaluation.get("augmented_nrmse", math.inf) <= tolerance
                     and evaluation.get("fractional_rmse_improvement", 0) > 0)
        return seal({
            "owner": self.owner_id, "schema": "phi-closed-loop-axis-research/v1",
            "status": "CLOSED_LOOP_HELDOUT_SUPPORTED_NOT_LAW" if supported else "CLOSED_LOOP_REPRESENTATION_GAP",
            "policy": policy, "initial_model_digest": initial_digest,
            "rounds": journal, "stop_reason": stop, "final_freeze": final_freeze,
            "holdout_response_digest": response["digest"], "final_evaluation": evaluation,
            "final_axis": model.get("best_axis_birth"),
            "final_axis_semantic_admission": model.get("semantic_axis_admission"),
            "claim_boundary": {"law_established": False, "causality_established": False,
                               "canonical_registry_mutated": False,
                               "final_holdout_used_for_refit": False,
                               "digest_is_world_attestation": False,
                               "whole_pipeline_null_calibrated": False,
                               "new_physical_observable_discovered": False},
        })
