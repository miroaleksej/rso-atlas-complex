"""Release qualification for FINAL-007 autonomous experimental learning.

This is a controlled infrastructure qualification, not a scientific discovery.
It proves the closed software chain:

    frozen competing theories -> provider-neutral measurement intent
    -> capability-matched adapter -> bounded provider protocol -> measurement
    -> independent WORLD artifact attestation -> ScientificVerificationCore
    -> research-local representation revision.

The provider server and ephemeral WORLD key are qualification fixtures only.
"""
from __future__ import annotations

import base64
import json
import os
import inspect
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Mapping

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from interfaces.world_attestor_service import AttestorConfig, build_server
from source.lawspace.api import LawSpaceAPI
from source.lawspace.discriminating_experiment_autopilot import DiscriminatingExperimentAutopilotOwner
from source.lawspace.execution_policy import POLICY_SCHEMA, load_execution_policy, validate_execution_policy
from source.lawspace.measurement_adapters import MeasurementBusOwner, NASAExoplanetArchiveTAPAdapter
from source.lawspace.research_cycle import ScientificResearchCycleOwner
from source.lawspace.schema import digest_payload
from source.lawspace.scientific_verification import ARTIFACT_VERIFIER_OWNER_ID, TRUST_STORE_SCHEMA, seal_trust_store_document

OWNER_ID = "ATLAS-AUTONOMOUS-EXPERIMENTAL-LEARNING-QUALIFICATION/1.0.0"
SCHEMA = "phi-autonomous-experimental-learning-qualification/v1"


class _Kernel:
    def design(self, **kwargs):
        protocol = {
            "measurement_id": "M-FINAL007-QUAL",
            "observable_id": "FINAL_TYPED_OBSERVATION",
            "experiment_id": "Q-FINAL007-QUAL",
            "initial_state": "S0",
            "actions": ["OBSERVE_TYPED_EXTERNAL_ARCHIVE"],
            "measurement_owner": "PENDING_TYPED_WORLD_ACTION_OR_EXPERIMENT_OWNER",
            "protocol_digest": "p" * 64,
            "required_result_fields": ["data_digest", "uncertainty", "environment_id", "measurement_owner"],
        }
        return {
            "status": "DISCRIMINATING_EXPERIMENT_SELECTED",
            "digest": "d" * 64,
            "selection": {
                "status": "DISCRIMINATING_EXPERIMENT_SELECTED", "digest": "s" * 64,
                "frontier_freeze_digest": "f" * 64,
                "selected_experiment": {"experiment_id": "Q-FINAL007-QUAL"},
                "theory_promotion_allowed": False,
            },
            "attestation_bridge": {
                "status": "WORLD_ATTESTATION_PENDING_EXTERNAL_MEASUREMENT",
                "measurement_protocol": protocol,
            },
        }


def _revision_spec() -> Mapping[str, Any]:
    core = {
        "schema": "phi-representation-revision-spec/v1",
        "mode": "ADAPTIVE_CONTEXT_AXIS",
        "domain_id": "astronomy",
        "outcome_field": "discoverymethod",
        "context_fields": ["sy_snum"],
        "study_id_field": "hostname",
        "minimum_coverage": 1.0,
        "minimum_information_gain_bits": 0.05,
        "minimum_independent_study_support": 2,
        "maximum_grouped_permutation_p": 0.05,
        "minimum_loso_gain": 0.0,
    }
    return {**core, "digest": digest_payload(core)}


def _theory(ch: str) -> Mapping[str, Any]:
    return {
        "digest": ch * 64,
        "measurement_requirements": {
            "domain_id": "astronomy",
            "protocol_kind": "TABULAR_ARCHIVE_QUERY",
            "observable_fields": ["discoverymethod"],
            "context_fields": ["sy_snum"],
            "entity_fields": ["hostname", "pl_name"],
            "table_preference": "pscomppars",
            "filters": [],
            "row_limit": 8,
            "representation_revision": _revision_spec(),
        },
    }


class _Provider(BaseHTTPRequestHandler):
    body = (
        b"hostname,pl_name,sy_snum,discoverymethod\n"
        b"H1,P1,1,Transit\nH2,P2,1,Transit\nH3,P3,1,Transit\nH4,P4,1,Transit\n"
        b"H5,P5,2,Imaging\nH6,P6,2,Imaging\nH7,P7,2,Imaging\nH8,P8,2,Imaging\n"
    )
    def log_message(self, fmt, *args):
        return
    def do_GET(self):
        raw = type(self).body
        self.send_response(200)
        self.send_header("Content-Type", "text/csv")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers(); self.wfile.write(raw)


def _server(handler):
    srv = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    t = threading.Thread(target=srv.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
    t.start(); return srv, t


def _trust(private: Ed25519PrivateKey, path: Path) -> None:
    pub = base64.b64encode(private.public_key().public_bytes(
        serialization.Encoding.Raw, serialization.PublicFormat.Raw
    )).decode("ascii")
    doc = seal_trust_store_document({
        "schema": TRUST_STORE_SCHEMA,
        "keys": {"final007-qual-world": {
            "public_key_b64": pub, "trust_tier": "WORLD", "roles": ["ARTIFACT"],
            "authorized_owners": [ARTIFACT_VERIFIER_OWNER_ID], "private_key_shipped": False,
            "external_service_required": True, "purpose": "FINAL007_EPHEMERAL_QUALIFICATION_CONTROL", "status": "ACTIVE",
        }},
        "deployment_policy": {"world_private_keys_must_not_be_present_in_release": True},
    })
    path.write_text(json.dumps(doc), encoding="utf-8")


def run_release_qualification(root: str | Path | None = None) -> dict[str, Any]:
    root = Path(root or Path(__file__).resolve().parents[1]).resolve()
    checks: dict[str, bool] = {}
    details: dict[str, Any] = {}
    old_state = os.environ.get("PHI_STATE_DIR")
    provider = signer = None
    provider_t = signer_t = None
    try:
        with tempfile.TemporaryDirectory(prefix="atlas-final007-") as td:
            td = Path(td)
            os.environ["PHI_STATE_DIR"] = str(td / "state")
            policy = dict(load_execution_policy(root))
            validate_execution_policy(policy)
            checks["policy_v6_current_and_auto_law_closed"] = (
                policy.get("schema") == POLICY_SCHEMA == "phi-runtime-execution-policy/v6"
                and policy.get("automatic_measurement_protocol_synthesis") is True
                and policy.get("automatic_provider_selection") is True
                and policy.get("autonomous_representation_revision") is True
                and policy.get("autonomous_representation_revision_may_canonicalize") is False
                and policy.get("automatic_scientific_law_promotion") is False
            )

            provider, provider_t = _server(_Provider)
            endpoint = f"http://127.0.0.1:{provider.server_address[1]}/TAP/sync"
            adapter = NASAExoplanetArchiveTAPAdapter(endpoint=endpoint, allow_loopback_http=True)
            bus = MeasurementBusOwner(root)
            catalog = bus.adapter_catalog([adapter])
            checks["adapter_catalog_is_read_only_capability_surface"] = (
                catalog.get("adapter_count") == 1 and catalog.get("network_io_performed") is False
                and catalog.get("adapters", [])[0].get("autonomous_planning", {}).get("supported") is True
            )
            cycle_source = inspect.getsource(ScientificResearchCycleOwner._research_acceleration_progression)
            checks["scientific_research_cycle_routes_typed_u5_pending_to_autonomous_plan"] = (
                "measurement_requirements" in cycle_source
                and ".design_and_plan(" in cycle_source
                and "AUTONOMOUS_EXPERIMENT_PLAN_READY" in cycle_source
                and "EXECUTE_CAPABILITY_MATCHED_PLAN_WITH_EXTERNAL_WORLD_ATTESTATION" in cycle_source
            )

            owner = DiscriminatingExperimentAutopilotOwner(root, kernel=_Kernel())
            planning = owner.design_and_plan(
                question="Which frozen theory survives the external observation?",
                candidate_theory=_theory("c"), baseline_theories=[_theory("b")],
                cost_budget=3.0, adapters=[adapter],
            )
            intent = dict(planning.get("intent_synthesis") or {})
            plan = dict(planning.get("measurement_plan") or {})
            selected = dict(plan.get("selected") or {})
            checks["measurement_intent_synthesized_from_frozen_theories"] = (
                planning.get("status") == "AUTONOMOUS_EXPERIMENT_PLAN_READY"
                and intent.get("status") == "MEASUREMENT_INTENT_SYNTHESIZED"
                and intent.get("measurement_intent", {}).get("domain_id") == "astronomy"
            )
            checks["provider_selected_before_world_result"] = (
                plan.get("status") == "AUTONOMOUS_MEASUREMENT_PLAN_READY"
                and plan.get("world_result_observed") is False
                and selected.get("provider_id") == "NASA-EXOPLANET-ARCHIVE"
            )
            checks["provider_selection_uses_capability_match_not_arbitrary_network_search"] = (
                plan.get("claim_boundary", {}).get("arbitrary_network_search_used") is False
                and selected.get("gates", {}).get("DOMAIN_MATCH") is True
                and selected.get("gates", {}).get("PROTOCOL_KIND_SUPPORTED") is True
            )
            compiled = dict(selected.get("compiled_request") or {})
            provider_request = dict(compiled.get("measurement_protocol", {}).get("provider_request") or {})
            checks["adapter_compiles_bounded_provider_protocol"] = (
                provider_request.get("provider_id") == "NASA-EXOPLANET-ARCHIVE"
                and provider_request.get("table") == "pscomppars"
                and "query" not in provider_request and "adql" not in provider_request
                and set(provider_request.get("columns", ())) == {"hostname", "pl_name", "sy_snum", "discoverymethod"}
            )
            checks["representation_revision_spec_frozen_prefetch"] = (
                selected.get("representation_revision_spec", {}).get("schema") == "phi-representation-revision-spec/v1"
                and selected.get("representation_revision_spec", {}).get("digest") == _revision_spec()["digest"]
            )

            missing = owner.design_and_plan(
                question="Q", candidate_theory={"digest": "c" * 64}, baseline_theories=[{"digest": "b" * 64}],
                cost_budget=1.0, adapters=[adapter],
            )
            checks["missing_typed_measurement_requirements_fail_closed"] = missing.get("status") == "MEASUREMENT_REQUIREMENTS_MISSING_FROM_FROZEN_THEORY"
            no_provider = owner.design_and_plan(
                question="Q", candidate_theory=_theory("c"), baseline_theories=[_theory("b")],
                cost_budget=1.0, adapters=[],
            )
            checks["no_capable_provider_fails_closed"] = no_provider.get("status") == "NO_CAPABLE_PROVIDER"

            private = Ed25519PrivateKey.generate(); trust_path = td / "trust.json"; _trust(private, trust_path)
            priv_b64 = base64.b64encode(private.private_bytes(
                serialization.Encoding.Raw, serialization.PrivateFormat.Raw, serialization.NoEncryption()
            )).decode("ascii")
            cfg = AttestorConfig(
                "final007-qual-world", "ARTIFACT", ARTIFACT_VERIFIER_OWNER_ID, priv_b64,
                None, ("127.0.0.1",), True, 1024 * 1024,
            )
            signer = build_server("127.0.0.1", 0, cfg)
            signer_t = threading.Thread(target=signer.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True); signer_t.start()

            cycle = owner.execute_world_learning_cycle(
                planning, adapter=adapter,
                signer_endpoint=f"http://127.0.0.1:{signer.server_address[1]}/v1/sign",
                key_id="final007-qual-world", verifier_owner=ARTIFACT_VERIFIER_OWNER_ID,
                proposer_owner="FINAL007-QUAL-CONSUMER", trust_store_path=trust_path,
                allow_loopback_http=True,
            )
            execution = dict(cycle.get("autonomous_execution") or {})
            attestation = dict(cycle.get("external_world_attestation") or {})
            revision = dict(cycle.get("representation_revision") or {})
            checks["raw_measurement_remains_nonworld_before_external_attestation"] = (
                execution.get("execution_receipt", {}).get("world_attested") is False
                and execution.get("status") == "AUTONOMOUS_MEASUREMENT_EXECUTED_AWAITING_WORLD_ATTESTATION"
            )
            checks["external_world_attestation_is_independent_and_bound"] = (
                attestation.get("status") == "EXTERNAL_WORLD_ATTESTATION_VERIFIED_AND_BOUND"
                and attestation.get("claim_boundary", {}).get("world_private_key_used_by_atlas") is False
            )
            checks["world_measurement_reenters_scientific_verification"] = (
                revision.get("world_verification", {}).get("world_attestation_ready") is True
                and revision.get("world_verification", {}).get("scientific_candidate_allowed") is True
            )
            checks["world_result_drives_adaptive_axis_discovery"] = (
                revision.get("adaptive_axis_scan", {}).get("scan_summary", {}).get("causal_ready_candidate_dimensions") == ["sy_snum"]
            )
            checks["representation_revised_research_locally"] = (
                cycle.get("status") == "AUTONOMOUS_WORLD_CYCLE_REPRESENTATION_REVISED"
                and revision.get("research_region", {}).get("research_local_axis_ids") == ["sy_snum"]
            )
            checks["representation_revision_never_canonicalizes"] = (
                revision.get("claim_boundary", {}).get("canonical_axis_registry_mutated") is False
                and cycle.get("claim_boundary", {}).get("canonical_registry_mutated") is False
                and cycle.get("claim_boundary", {}).get("scientific_law_promoted") is False
            )
            state_matches = list(Path(os.environ["PHI_STATE_DIR"]).rglob("autonomous_representation_revisions.json"))
            checks["representation_learning_persists_outside_sealed_release"] = (
                len(state_matches) == 1 and state_matches[0].is_file() and root not in state_matches[0].resolve().parents
            )
            ecosystem_status = LawSpaceAPI(root).get_research_ecosystem_status()
            checks["operational_status_counts_autonomous_revision_without_canonical_mutation"] = (
                ecosystem_status.get("metrics", {}).get("autonomous_representation_revisions") == 1
                and ecosystem_status.get("metrics", {}).get("autonomous_canonical_axis_mutations") == 0
                and ecosystem_status.get("metrics", {}).get("registered_autonomous_measurement_adapters", 0) >= 1
                and ecosystem_status.get("metrics", {}).get("automatic_law_promotions") == 0
            )

            api_read = {"get_autonomous_measurement_adapter_catalog", "plan_autonomous_measurement_request", "design_autonomous_experiment_plan", "run_autonomous_experimental_learning_qualification"}
            api_mut = {"execute_autonomous_measurement_plan", "revise_representation_from_world_measurement", "execute_autonomous_world_learning_cycle"}
            checks["lawspace_api_exposes_autonomous_learning_with_mutation_split"] = api_read <= set(LawSpaceAPI.READ_TOOLS) and api_mut <= set(LawSpaceAPI.MUTATION_TOOLS)

            details = {
                "planning_digest": planning.get("digest"),
                "measurement_plan_digest": plan.get("digest"),
                "world_attestation_digest": attestation.get("digest"),
                "representation_revision_digest": revision.get("digest"),
                "ephemeral_provider_and_world_key_are_qualification_controls_only": True,
            }
    finally:
        if signer:
            signer.shutdown(); signer.server_close()
        if signer_t:
            signer_t.join(timeout=2)
        if provider:
            provider.shutdown(); provider.server_close()
        if provider_t:
            provider_t.join(timeout=2)
        if old_state is None:
            os.environ.pop("PHI_STATE_DIR", None)
        else:
            os.environ["PHI_STATE_DIR"] = old_state

    passed = sum(bool(v) for v in checks.values())
    payload = {
        "schema": SCHEMA, "owner_id": OWNER_ID,
        "status": "PASS_AUTONOMOUS_EXPERIMENTAL_LEARNING_FINAL_007" if passed == len(checks) else "FAIL_AUTONOMOUS_EXPERIMENTAL_LEARNING_FINAL_007",
        "checks": checks, "passed": passed, "total": len(checks), "details": details,
        "claim_boundary": {
            "qualification_fixture_is_scientific_discovery": False,
            "qualification_world_key_is_production_identity": False,
            "research_local_representation_revision_is_canonical_axis": False,
            "automatic_scientific_law_promotion": False,
            "real_external_measurement_organization_bundled": False,
        },
    }
    payload["digest"] = digest_payload(payload)
    return payload


if __name__ == "__main__":
    result = run_release_qualification()
    print(f"autonomous_experimental_learning: {result['status']} {result['passed']}/{result['total']} digest={result['digest']}")
    if result["passed"] != result["total"]:
        for name, ok in result["checks"].items():
            if not ok:
                print("FAIL", name)
        raise SystemExit(1)
