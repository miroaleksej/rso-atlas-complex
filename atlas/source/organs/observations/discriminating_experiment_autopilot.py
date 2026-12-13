"""Autonomous experiment orchestration over the existing discriminating kernel.

The owner compiles provider-neutral intent from frozen theories, selects only a
registered capable adapter, and leaves WORLD attestation and representation
revision to their existing authorities.  It is not a second scientific solver.
"""
from __future__ import annotations
import json
import os
import math
from pathlib import Path
from typing import Any, Mapping, Sequence
from source.organs.foundation.schema import digest_payload
from source.organs.foundation.execution_policy import load_execution_policy, require_action
from source.organs.observations.discriminating_experiment import AutomaticDiscriminatingExperimentKernel
from source.organs.foundation.runtime import LawSpaceRuntime

SCHEMA = "phi-discriminating-experiment-autopilot/v2"
QUEUE_SCHEMA = "phi-discriminating-measurement-request-queue/v1"

def _with_digest(payload: Mapping[str, Any]) -> dict[str, Any]:
    row=dict(payload); row.pop("digest",None); row["digest"]=digest_payload(row); return row

class DiscriminatingExperimentAutopilotOwner:
    owner_id="DISCRIMINATING-EXPERIMENT-AUTOPILOT/2.0.0"
    def __init__(self, root: str|Path, kernel: Any|None=None) -> None:
        self.root=Path(root); self.runtime=LawSpaceRuntime(self.root); self.kernel=kernel or AutomaticDiscriminatingExperimentKernel(self.root)
    def _policy(self): return load_execution_policy(self.root)
    def _queue_path(self) -> Path:
        return self.runtime.external_state_path("discriminating_measurement_requests")

    def queue_state(self) -> Mapping[str, Any]:
        path=self._queue_path()
        if not path.is_file():
            return _with_digest({"schema":"phi-discriminating-measurement-request-queue/v1","status":"NO_MEASUREMENT_REQUESTS","request_count":0,"requests":[]})
        import json
        state=json.loads(path.read_text(encoding="utf-8")); core={k:v for k,v in state.items() if k!="digest"}
        if state.get("digest") and state.get("digest")!=digest_payload(core): raise ValueError("measurement request queue digest mismatch")
        rows=list(state.get("requests",()))
        return _with_digest({"schema":"phi-discriminating-measurement-request-queue/v1","status":"MEASUREMENT_REQUEST_QUEUE_READY","request_count":len(rows),"requests":rows})

    def contract(self) -> Mapping[str, Any]:
        payload = {
            "schema": SCHEMA,
            "owner_id": self.owner_id,
            "pipeline": [
                "COMPILE_OR_RECEIVE_COMPETING_THEORIES",
                "FREEZE_FRONTIER",
                "SELECT_DISCRIMINATING_EXPERIMENT",
                "EMIT_MEASUREMENT_REQUEST",
            ],
            "world_result_used_before_selection": False,
            "theory_promotion_allowed": False,
            "canonical_registry_mutation_allowed": False,
            "live_queue_inside_sealed_release": False,
        }
        return _with_digest(payload)
    def design(
        self,
        *,
        question: str,
        candidate_theory: Mapping[str, Any],
        baseline_theories: Sequence[Mapping[str, Any]],
        cost_budget: float,
    ) -> Mapping[str, Any]:
        require_action(self._policy(), "DISCRIMINATING_EXPERIMENT_AUTOPILOT")
        result = dict(self.kernel.design(
            question=str(question),
            candidate_theory=dict(candidate_theory),
            baseline_theories=tuple(dict(x) for x in baseline_theories),
            cost_budget=float(cost_budget),
        ))
        selection = dict(result.get("selection") or {})
        bridge = dict(result.get("attestation_bridge") or {})
        protocol = bridge.get("measurement_protocol")
        ready = (
            selection.get("status") == "DISCRIMINATING_EXPERIMENT_SELECTED"
            and isinstance(protocol, Mapping)
        )
        request = None
        if ready:
            core = {
                "measurement_protocol": dict(protocol),
                "frontier_freeze_digest": selection.get("frontier_freeze_digest"),
                "selection_digest": selection.get("digest"),
                "candidate_theory_digest": candidate_theory.get("digest"),
                "baseline_theory_digests": [x.get("digest") for x in baseline_theories],
                "question": str(question),
            }
            request = {
                "schema": "phi-measurement-request/v1",
                "request_id": "MR-" + digest_payload(core)[:24].upper(),
                **core,
                "status": "MEASUREMENT_REQUEST_READY",
                "world_result_observed": False,
                "theory_promotion_allowed": False,
                "canonical_registry_mutation_allowed": False,
            }
            request["digest"] = digest_payload(request)
        status = (
            "MEASUREMENT_REQUEST_READY"
            if ready
            else str(selection.get("status") or result.get("status") or "MEASUREMENT_REQUEST_NOT_AVAILABLE")
        )
        return _with_digest({
            "schema": SCHEMA,
            "owner_id": self.owner_id,
            "status": status,
            "design_receipt": result,
            "measurement_request": request,
            "mutation_performed": False,
            "claim_boundary": {
                "experiment_selection_is_world_result": False,
                "measurement_request_is_world_evidence": False,
                "theory_promotion_allowed": False,
                "scientific_law_promoted": False,
                "canonical_registry_mutated": False,
            },
        })
    @staticmethod
    def _synthesize_measurement_intent(*,candidate_theory:Mapping[str,Any],baseline_theories:Sequence[Mapping[str,Any]])->Mapping[str,Any]:
        theories=[dict(candidate_theory),*[dict(x) for x in baseline_theories]]; reqs=[]
        for theory in theories:
            req=theory.get("measurement_requirements")
            if not isinstance(req,Mapping): return _with_digest({"schema":"phi-measurement-intent-synthesis/v1","status":"MEASUREMENT_REQUIREMENTS_MISSING_FROM_FROZEN_THEORY","measurement_intent":None,"claim_boundary":{"provider_selected":False,"world_result_observed":False}})
            reqs.append(dict(req))
        domains={str(r.get("domain_id","")).strip() for r in reqs}; kinds={str(r.get("protocol_kind","")).upper().strip() for r in reqs}
        if len(domains)!=1 or "" in domains or len(kinds)!=1 or "" in kinds: return _with_digest({"schema":"phi-measurement-intent-synthesis/v1","status":"INCOMPATIBLE_MEASUREMENT_REQUIREMENTS","measurement_intent":None})
        for key in ("filters","table_preference","default_flag_only","order_by","representation_revision"):
            vals=[r.get(key) for r in reqs if r.get(key) not in (None,[],{},"")]
            if vals and any(digest_payload(v)!=digest_payload(vals[0]) for v in vals[1:]): return _with_digest({"schema":"phi-measurement-intent-synthesis/v1","status":f"INCOMPATIBLE_{key.upper()}_REQUIREMENTS","measurement_intent":None})
        union=lambda name: sorted({str(x).strip() for r in reqs for x in r.get(name,()) if str(x).strip()})
        limits=[int(r["row_limit"]) for r in reqs if r.get("row_limit") is not None]
        intent={"domain_id":next(iter(domains)),"protocol_kind":next(iter(kinds)),"observable_fields":union("observable_fields"),"context_fields":union("context_fields"),"entity_fields":union("entity_fields"),"filters":list(next((r.get("filters") for r in reqs if r.get("filters") not in (None,[])),[])),"table_preference":next((r.get("table_preference") for r in reqs if r.get("table_preference")),None),"default_flag_only":next((r.get("default_flag_only") for r in reqs if r.get("default_flag_only") is not None),False),"order_by":next((r.get("order_by") for r in reqs if r.get("order_by")),None),"row_limit":min(limits) if limits else 256,"representation_revision":dict(next((r.get("representation_revision") for r in reqs if isinstance(r.get("representation_revision"),Mapping)),{})),"synthesis_basis":"FROZEN_COMPETING_THEORY_MEASUREMENT_REQUIREMENTS"}
        return _with_digest({"schema":"phi-measurement-intent-synthesis/v1","status":"MEASUREMENT_INTENT_SYNTHESIZED" if intent["observable_fields"] else "MEASUREMENT_OBSERVABLE_REQUIREMENT_MISSING","measurement_intent":intent if intent["observable_fields"] else None,"theory_requirement_digests":[digest_payload(r) for r in reqs],"claim_boundary":{"provider_selected":False,"world_result_observed":False,"scientific_law_promoted":False}})
    def design_and_plan(self,*,question:str,candidate_theory:Mapping[str,Any],baseline_theories:Sequence[Mapping[str,Any]],cost_budget:float,adapters:Sequence[Any])->Mapping[str,Any]:
        require_action(self._policy(),"AUTONOMOUS_PROVIDER_SELECTION")
        design=dict(self.design(question=question,candidate_theory=candidate_theory,baseline_theories=baseline_theories,cost_budget=cost_budget))
        if design.get("status")!="MEASUREMENT_REQUEST_READY": return _with_digest({"schema":"phi-autonomous-experiment-planning/v1","owner_id":self.owner_id,"status":"AUTONOMOUS_EXPERIMENT_PLANNING_BLOCKED_DESIGN","design":design,"intent_synthesis":None,"measurement_plan":None,"claim_boundary":{"world_result_observed":False,"scientific_law_promoted":False}})
        synthesis=dict(self._synthesize_measurement_intent(candidate_theory=candidate_theory,baseline_theories=baseline_theories)); intent=synthesis.get("measurement_intent")
        if not isinstance(intent,Mapping): return _with_digest({"schema":"phi-autonomous-experiment-planning/v1","owner_id":self.owner_id,"status":str(synthesis.get("status")),"design":design,"intent_synthesis":synthesis,"measurement_plan":None,"claim_boundary":{"world_result_observed":False,"scientific_law_promoted":False}})
        abstract=dict(design["measurement_request"]); protocol=dict(abstract.get("measurement_protocol") or {}); protocol["measurement_intent"]=dict(intent); core={k:v for k,v in abstract.items() if k not in {"digest","request_id"}}; core["measurement_protocol"]=protocol; core["request_id"]="MR-"+digest_payload(core)[:24].upper(); abstract=dict(core); abstract["digest"]=digest_payload(abstract); design["measurement_request"]=abstract; design["digest"]=digest_payload({k:v for k,v in design.items() if k!="digest"})
        from source.organs.observations.measurement_adapters import MeasurementBusOwner
        plan=dict(MeasurementBusOwner(self.root).plan_request(abstract,adapters=tuple(adapters))); status="AUTONOMOUS_EXPERIMENT_PLAN_READY" if plan.get("status")=="AUTONOMOUS_MEASUREMENT_PLAN_READY" else str(plan.get("status"))
        return _with_digest({"schema":"phi-autonomous-experiment-planning/v1","owner_id":self.owner_id,"status":status,"design":design,"intent_synthesis":synthesis,"measurement_plan":plan,"claim_boundary":{"world_result_observed":False,"provider_selected_before_world_result":plan.get("status")=="AUTONOMOUS_MEASUREMENT_PLAN_READY","arbitrary_network_search_used":False,"scientific_law_promoted":False,"canonical_registry_mutated":False}})
    def execute_world_learning_cycle(self,planning_receipt:Mapping[str,Any],*,adapter:Any,signer_endpoint:str,key_id:str,verifier_owner:str,proposer_owner:str,trust_store_path:str|Path|None=None,auth_token:str|None=None,allow_loopback_http:bool=False)->Mapping[str,Any]:
        row=dict(planning_receipt); embedded=str(row.pop("digest",""))
        if planning_receipt.get("schema")!="phi-autonomous-experiment-planning/v1" or planning_receipt.get("status")!="AUTONOMOUS_EXPERIMENT_PLAN_READY" or not embedded or embedded!=digest_payload(row): raise ValueError("autonomous experiment planning receipt is not ready/digest-bound")
        from source.organs.observations.measurement_adapters import MeasurementBusOwner
        from source.organs.research.closed_loop_research import ClosedLoopResearchOwner
        bus=MeasurementBusOwner(self.root); execution=dict(bus.execute_plan(dict(planning_receipt.get("measurement_plan") or {}),adapter=adapter)); receipt=dict(execution.get("execution_receipt") or {})
        attestation=dict(bus.request_external_world_artifact_attestation(receipt,signer_endpoint=str(signer_endpoint),key_id=str(key_id),verifier_owner=str(verifier_owner),proposer_owner=str(proposer_owner),trust_store_path=trust_store_path,auth_token=auth_token,allow_loopback_http=allow_loopback_http))
        revision=dict(ClosedLoopResearchOwner(self.root).revise_from_attested_measurement(execution,dict(attestation["artifact_receipt"]),trust_store_path=trust_store_path)); status="AUTONOMOUS_WORLD_CYCLE_REPRESENTATION_REVISED" if revision.get("status") in {"WORLD_MEASUREMENT_RESEARCH_LOCAL_REPRESENTATION_REVISED","WORLD_MEASUREMENT_RESEARCH_LOCAL_REPRESENTATION_LANGUAGE_BORN"} else "AUTONOMOUS_WORLD_CYCLE_COMPLETED_REPRESENTATION_UNRESOLVED"
        return _with_digest({"schema":"phi-autonomous-world-learning-cycle/v1","owner_id":self.owner_id,"status":status,"planning_digest":planning_receipt.get("digest"),"autonomous_execution":execution,"external_world_attestation":attestation,"representation_revision":revision,"claim_boundary":{"external_world_private_key_used_by_atlas":False,"research_local_revision_is_canonical_axis":False,"scientific_law_promoted":False,"canonical_registry_mutated":False,"human_authorization_performed":False}})

    def design_and_enqueue_archival_discrimination(
        self, *, question: str, candidate_operator: Mapping[str, Any],
        competing_operators: Sequence[Mapping[str, Any]],
        unlabeled_measurement_points: Sequence[Sequence[float]],
        source_capability: Mapping[str, Any], cost_budget: float = 1.0,
    ) -> Mapping[str, Any]:
        """Execute existing frozen discrimination design, then queue it fairly.

        The response is a research plan, not acquired WORLD evidence.
        No candidate is promoted merely for winning a predictive comparison.
        """
        require_action(self._policy(), "DISCRIMINATING_EXPERIMENT_AUTOPILOT")
        freeze = dict(self.kernel.design_observational_discrimination(
            question=question, candidate_operator=candidate_operator,
            competing_operators=competing_operators,
            unlabeled_measurement_points=unlabeled_measurement_points,
            source_capability=source_capability, cost_budget=cost_budget))
        if freeze.get("status") != "DISCRIMINATING_MEASUREMENT_REQUEST_FROZEN":
            return _with_digest({"schema": "phi-fair-archival-discrimination-planning/v1",
                                 "status": str(freeze.get("status", "DISCRIMINATION_UNRESOLVED")),
                                 "freeze": freeze, "enqueue_result": None,
                                 "world_observed": False, "scientific_law_promoted": False})
        queued = self.enqueue_archival_discrimination(freeze)
        return _with_digest({"schema": "phi-fair-archival-discrimination-planning/v1",
                             "status": "ARCHIVAL_DISCRIMINATION_QUEUED",
                             "freeze": freeze, "enqueue_result": queued,
                             "world_observed": False, "scientific_law_promoted": False})

    def enqueue_archival_discrimination(self, freeze: Mapping[str, Any], *, noise_standard_deviations: Sequence[float] | None = None) -> Mapping[str, Any]:
        """Retain a previously frozen archive-bound query in the existing queue.

        This is not a laboratory measurement or a new experiment selector.
        Original finite-state request rows and all their evidence are preserved.
        """
        require_action(self._policy(), "DISCRIMINATING_EXPERIMENT_AUTOPILOT")
        frozen = dict(freeze)
        if (frozen.get("schema") != "atlas-empirical-discrimination-freeze/v1"
                or frozen.get("status") != "DISCRIMINATING_MEASUREMENT_REQUEST_FROZEN"
                or frozen.get("source_class") != "OBSERVATIONAL_ARCHIVE"
                or not isinstance(frozen.get("archival_evidence_binding"), Mapping)
                or frozen.get("digest") != digest_payload({k: v for k, v in frozen.items() if k != "digest"})
                or frozen.get("freeze_digest") != digest_payload({k: v for k, v in frozen.items() if k not in {"digest", "freeze_digest"}})):
            raise ValueError("intact frozen content-addressed archival request required")
        # The noise law must be frozen before the measurement becomes visible.
        # Uncalibrated user-provided scales are assumptions, never WORLD evidence.
        noise_scales = None
        if noise_standard_deviations is not None:
            preds = list(frozen.get("frozen_predictions") or ())
            noise_scales = [float(x) for x in noise_standard_deviations]
            if (len(noise_scales) != len(preds) or len(preds) < 2 or
                    any(not math.isfinite(x) or x <= 0 for x in noise_scales)):
                raise ValueError("one precommitted positive Gaussian noise scale per frozen operator required")
        path = self._queue_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.is_file():
            doc = json.loads(path.read_text(encoding="utf-8"))
            if (doc.get("schema") != QUEUE_SCHEMA or
                    doc.get("digest") != digest_payload({k: v for k, v in doc.items() if k != "digest"})):
                raise ValueError("existing measurement queue digest mismatch")
        else:
            doc = {"schema": QUEUE_SCHEMA, "owner_id": self.owner_id,
                   "requests": [], "request_count": 0,
                   "mutable_state_inside_sealed_tree": False,
                   "scientific_law_promoted": False}
        rows = list(doc.get("requests", ()))
        request_id = "AR-" + str(frozen["digest"])[:24].upper()
        if any(x.get("request_id") == request_id for x in rows):
            row = next(x for x in rows if x.get("request_id") == request_id)
            if row.get("frozen_gaussian_noise_scales") != noise_scales:
                raise ValueError("existing frozen request cannot change its noise model")
            return _with_digest({"schema": QUEUE_SCHEMA, "status": "IDEMPOTENT_ARCHIVAL_REQUEST_ALREADY_QUEUED",
                                 "request_id": request_id, "queue_path": str(path), "queued": True,
                                 "scientific_law_promoted": False})
        body = {"schema": "phi-archival-discrimination-queue-entry/v1", "request_id": request_id,
                "freeze": frozen, "attempt_count": 0,
                "frozen_gaussian_noise_scales": noise_scales,
                "status": "PENDING_RETROSPECTIVE_ARCHIVE_REPLAY", "execution_receipt": None}
        entry = _with_digest(body)
        rows.append(entry)
        doc.update(requests=rows, request_count=len(rows))
        doc.pop("digest", None)
        doc["digest"] = digest_payload(doc)
        tmp = path.with_suffix(path.suffix + ".tmp")
        tmp.write_text(json.dumps(doc, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
        os.replace(tmp, path)
        return _with_digest({"schema": QUEUE_SCHEMA, "status": "ARCHIVAL_DISCRIMINATION_QUEUED",
                             "request_id": request_id, "queue_path": str(path), "queued": True,
                             "scientific_law_promoted": False})

    @staticmethod
    def _revise_authenticated_archive(freeze: Mapping[str, Any], receipt: Mapping[str, Any],
                                      noise_scales: Sequence[float], prior: Mapping[str, Any] | None) -> Mapping[str, Any]:
        """Bridge existing archive verifier to existing sequential Bayesian owner.

        No new inference engine. The frozen noise specification is a hypothesis,
        not independently calibrated instrument noise.
        """
        from source.organs.foundation.theory_compiler import HierarchicalObservationalTheoryOwner
        from source.organs.research.long_horizon_scientific_cycle import (
            HierarchicalObservationalExperimentOwner, HierarchicalObservationalTheoryRevisionOwner)
        digests = list(freeze["frozen_operator_digests"])
        if (receipt.get("archive_evidence_verified") is not True or
                receipt.get("freeze_digest") != freeze.get("digest") or
                len(noise_scales) != len(digests) or len(digests) < 2 or
                len(set(digests)) != len(digests)):
            raise ValueError("verified archive, unchanged operator identities, and frozen noise required")
        predictions = dict(zip(digests, (
            {"kind": "gaussian", "mean": float(mu), "sigma": float(sigma)}
            for mu, sigma in zip(freeze["frozen_predictions"], noise_scales))))
        if not all(math.isfinite(x["mean"]) and math.isfinite(x["sigma"]) and x["sigma"] > 0 for x in predictions.values()):
            raise ValueError("nonfinite frozen Gaussian prediction")
        experiment_id = "ARCHIVE-" + freeze["digest"][:24]
        t = HierarchicalObservationalTheoryOwner().compile(
            theory_id="ARCHIVE-BRIDGE-" + digest_payload(digests)[:24],
            universal_layer={"operator_ids": digests},
            host_layer={"archive_source_id": freeze["source_id"]},
            regime_layer={"frozen_axis_values": freeze["selected_axis_values"]},
            feasible_domain_layer={"source_class": "OBSERVATIONAL_ARCHIVE"},
            competing_explanations=[{"id": d} for d in digests],
            predictions=[{"prediction": "Gaussian forecast frozen before archival reveal",
                          "falsification": "verified archive response has poor likelihood",
                          "defense": "retain alternatives and noise uncertainty",
                          "heldout_refit_allowed": False}],
            evidence_digest=freeze["digest"],
            experimental_models=[{"experiment_id": experiment_id, "observable": "archival_response",
                                  "cost": 1, "predictions": predictions}])
        frozen = HierarchicalObservationalExperimentOwner().freeze(theory=t, cost_budget=1)
        if frozen.get("status") != "HIERARCHICAL_OBSERVATIONAL_EXPERIMENT_FROZEN":
            raise ValueError("archive predictions do not identify different noise distributions")
        evidence = dict(receipt["evidence"])
        measurement_id = "ARCHIVE-" + digest_payload({"source": evidence["source_file_sha256"],
                                                        "measurement": evidence["measurement_id"]})
        revision = HierarchicalObservationalTheoryRevisionOwner().revise_sequential(
            frozen_experiment=frozen,
            measurement={"experiment_id": experiment_id, "freeze_digest": frozen["freeze_digest"],
                         "observation_id": measurement_id, "value": receipt["observed_value"]},
            prior_state=prior)
        return _with_digest({"schema": "atlas-archive-sequential-evidence-bridge/v1",
                             "status": "RETROSPECTIVE_NOISY_EVIDENCE_UPDATED",
                             "archival_receipt_digest": receipt["digest"],
                             "frozen_archive_digest": freeze["digest"],
                             "noise_model_independently_calibrated": False,
                             "sequential_revision": revision,
                             "claim_boundary": {"real_archived_data": True,
                                 "new_independent_measurement": False,
                                 "correct_noise_distribution_proven": False,
                                 "new_physical_law_proven": False}})

    def advance_archival_discrimination(self) -> Mapping[str, Any]:
        """Perform ONE fair scheduled retrospective reveal via the old verifier.

        Infinite triangular dovetail revisits every fixed pending ordinal, even
        under unlimited later arrivals and even when earlier archives fail.
        Liveness requires repeated calls and eventual availability of evidence.
        """
        require_action(self._policy(), "DISCRIMINATING_EXPERIMENT_AUTOPILOT")
        import math
        path = self._queue_path()
        if not path.is_file():
            return _with_digest({"schema": QUEUE_SCHEMA, "status": "NO_ARCHIVAL_REQUESTS", "executed": False})
        doc = json.loads(path.read_text(encoding="utf-8"))
        if (doc.get("schema") != QUEUE_SCHEMA or
                doc.get("digest") != digest_payload({k: v for k, v in doc.items() if k != "digest"})):
            raise ValueError("measurement queue digest mismatch")
        rows = list(doc.get("requests", ()))
        archival_indices = []
        for idx, row in enumerate(rows):
            if row.get("schema") == "phi-archival-discrimination-queue-entry/v1":
                if row.get("digest") != digest_payload({k: v for k, v in row.items() if k != "digest"}):
                    raise ValueError("archival queue entry digest mismatch")
                archival_indices.append(idx)
        pending = [i for i in archival_indices if rows[i].get("status") != "RETROSPECTIVE_ARCHIVE_OBSERVATION_SCORED"]
        if not pending:
            return _with_digest({"schema": QUEUE_SCHEMA, "status": "NO_PENDING_ARCHIVAL_REQUESTS",
                                 "executed": False, "archival_request_count": len(archival_indices)})
        epoch = int(doc.get("archival_execution_epoch", 0)) + 1
        stage = (math.isqrt(8 * (epoch - 1) + 1) - 1) // 2
        ordinal = (epoch - 1) - stage * (stage + 1) // 2
        protected_idx = archival_indices[ordinal] if ordinal < len(archival_indices) else None
        if protected_idx in pending:
            idx = protected_idx
        else:
            idx = min(pending, key=lambda i: (int(rows[i].get("attempt_count", 0)), i))
        entry = dict(rows[idx]); entry.pop("digest", None)
        entry["attempt_count"] = int(entry["attempt_count"]) + 1
        try:
            receipt = dict(self.kernel.assess_observational_discrimination_from_archive(freeze=entry["freeze"]))
            if receipt.get("archive_evidence_verified") is not True:
                raise ValueError("archive verifier returned no authenticated archival evidence")
            entry["execution_receipt"] = receipt
            entry["status"] = "RETROSPECTIVE_ARCHIVE_OBSERVATION_SCORED"
            noise = entry.get("frozen_gaussian_noise_scales")
            if noise is not None:
                binding = entry["freeze"]["archival_evidence_binding"]
                cohort = digest_payload({
                    "operators": entry["freeze"]["frozen_operator_digests"],
                    "archive_sha256": binding["archive_sha256"],
                    "archive_section": binding["archive_section"],
                    "response_column": binding["archive_response_column"],
                })
                state_by_cohort = dict(doc.get("sequential_archival_inference", {}))
                previous = state_by_cohort.get(cohort)
                prior = previous["sequential_revision"] if previous is not None else None
                try:
                    bridge = self._revise_authenticated_archive(entry["freeze"], receipt, noise, prior)
                    entry["sequential_revision_receipt"] = bridge
                    state_by_cohort[cohort] = bridge
                    doc["sequential_archival_inference"] = state_by_cohort
                    entry["revision_status"] = "RETROSPECTIVE_NOISY_EVIDENCE_UPDATED"
                except (ValueError, KeyError, TypeError, OverflowError) as revision_error:
                    # Do not discard a real archive measurement because inference was blocked.
                    entry["revision_status"] = "NOISY_INFERENCE_BLOCKED"
                    entry["revision_error"] = f"{type(revision_error).__name__}: {revision_error}"
            entry.pop("last_error", None)
        except (ValueError, OSError, KeyError, TypeError, json.JSONDecodeError) as exc:
            entry["status"] = "ARCHIVE_EXECUTION_BLOCKED_RETRYABLE"
            entry["execution_receipt"] = None
            entry["last_error"] = f"{type(exc).__name__}: {exc}"
        rows[idx] = _with_digest(entry)
        doc.update(requests=rows, request_count=len(rows), archival_execution_epoch=epoch)
        doc.pop("digest", None)
        doc["digest"] = digest_payload(doc)
        tmp = path.with_suffix(path.suffix + ".tmp")
        tmp.write_text(json.dumps(doc, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
        os.replace(tmp, path)
        return _with_digest({"schema": QUEUE_SCHEMA, "status": entry["status"],
                             "selected_request_id": entry["request_id"],
                             "attempt_count": entry["attempt_count"],
                             "archival_epoch": epoch, "dovetail_stage": stage,
                             "dovetail_ordinal": ordinal,
                             "execution_receipt": entry["execution_receipt"],
                             "sequential_revision_receipt": entry.get("sequential_revision_receipt"),
                             "revision_status": entry.get("revision_status", "NO_PRECOMMITTED_NOISE_MODEL"),
                             "last_error": entry.get("last_error"),
                             "claim_boundary": {"retrospective_archive_only": True,
                                                "new_prospective_measurement_performed": False,
                                                "independent_world_attested": False,
                                                "scientific_law_promoted": False}})

    def queue(self, design_receipt: Mapping[str, Any]) -> Mapping[str, Any]:
        require_action(self._policy(), "DISCRIMINATING_EXPERIMENT_AUTOPILOT")
        request = design_receipt.get("measurement_request")
        if not isinstance(request, Mapping) or design_receipt.get("status") != "MEASUREMENT_REQUEST_READY":
            return _with_digest({
                "schema": QUEUE_SCHEMA,
                "owner_id": self.owner_id,
                "status": "MEASUREMENT_REQUEST_QUEUE_BLOCKED_NO_READY_REQUEST",
                "queued": False,
                "canonical_registry_mutated": False,
            })
        request = dict(request)
        embedded = str(request.get("digest", ""))
        if not embedded or embedded != digest_payload({k: v for k, v in request.items() if k != "digest"}):
            raise ValueError("measurement request digest mismatch")
        path = self._queue_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.is_file():
            doc = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(doc, Mapping) or doc.get("schema") != QUEUE_SCHEMA:
                raise ValueError("invalid measurement-request queue")
            rows = [dict(x) for x in doc.get("requests", ())]
        else:
            rows = []
        if any(str(x.get("request_id")) == str(request.get("request_id")) for x in rows):
            return _with_digest({
                "schema": QUEUE_SCHEMA,
                "owner_id": self.owner_id,
                "status": "IDEMPOTENT_MEASUREMENT_REQUEST_ALREADY_QUEUED",
                "queued": True,
                "request_id": request.get("request_id"),
                "queue_path": str(path),
                "canonical_registry_mutated": False,
            })
        rows.append(request)
        body = {
            "schema": QUEUE_SCHEMA,
            "owner_id": self.owner_id,
            "requests": rows,
            "request_count": len(rows),
            "mutable_state_inside_sealed_tree": False,
            "scientific_law_promoted": False,
        }
        body["digest"] = digest_payload(body)
        tmp = path.with_suffix(path.suffix + ".tmp")
        tmp.write_text(json.dumps(body, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        os.replace(tmp, path)
        return _with_digest({
            "schema": QUEUE_SCHEMA,
            "owner_id": self.owner_id,
            "status": "MEASUREMENT_REQUEST_QUEUED",
            "queued": True,
            "request_id": request.get("request_id"),
            "queue_path": str(path),
            "queue_digest": body["digest"],
            "canonical_registry_mutated": False,
            "theory_promotion_allowed": False,
        })
