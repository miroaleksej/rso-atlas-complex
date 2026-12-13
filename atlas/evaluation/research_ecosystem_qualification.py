"""Release qualification for FINAL-005 research ecosystem closure.

The positive WORLD path is an ephemeral deployment-mechanics control: private
keys are generated only inside the qualification process and are never written
to the release. It proves the external public-key/signature protocol, not a
scientific fact or a real independent world measurement.
"""
from __future__ import annotations

import base64
import json
import os
import sys
import tempfile
import types
from pathlib import Path
from typing import Any, Mapping

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from source.lawspace.api import LawSpaceAPI
from source.lawspace.domain_plugins import ScienceDomainPluginRegistry, DOMAIN_OWNER_CONTRACT_SCHEMA
from source.lawspace.execution_policy import load_execution_policy, validate_execution_policy
from source.lawspace.measurement_adapters import MeasurementBusOwner
from source.lawspace.schema import digest_payload
from source.lawspace.scientific_rules import OWNER_ID as COMMON_RULES_OWNER
from source.lawspace.scientific_verification import (
    ARTIFACT_VERIFIER_OWNER_ID,
    IndependentArtifactVerifier,
    ScientificVerificationCore,
    ScientificVerifierTrustProvisioningOwner,
    TRUST_STORE_SCHEMA,
    content_addressed_digest,
    seal_trust_store_document,
)

SCHEMA = "phi-research-ecosystem-qualification/v1"
OWNER_ID = "RESEARCH-ECOSYSTEM-QUALIFICATION/1.0.0"


def _strict_owner(module_name: str, *, valid: bool = True):
    class StrictDomainOwner:
        owner_id = "FINAL005-QUAL-DOMAIN/1.0.0"
        domain_id = "final005_qual"

        def contract(self) -> Mapping[str, Any]:
            forbidden = {
                "override_verification_failure": True,
                "local_scientific_promotion": True,
                "stamp_atlas_native": True,
                "stamp_established_law": True,
                "world_private_key_handling": True,
            }
            if not valid:
                forbidden.pop("local_scientific_promotion")
            payload = {
                "schema": DOMAIN_OWNER_CONTRACT_SCHEMA,
                "owner_id": self.owner_id,
                "domain_id": self.domain_id,
                "generic_scientific_rules_implemented_locally": False,
                "common_scientific_rules": {"owner_id": COMMON_RULES_OWNER},
                "provides": {
                    "axes": True, "entity_profiles": False, "domain_constraints": False,
                    "likelihood_or_forward_model": False, "measurement_adapter": False,
                    "engineering_regime_models": False,
                },
                "forbidden": forbidden,
                "claim_boundary": {
                    "domain_model_is_natural_law": False,
                    "axis_is_physical_dimension_claim": False,
                    "engineering_accept_is_law": False,
                },
            }
            return {**payload, "digest": digest_payload(payload)}
    StrictDomainOwner.__module__ = module_name
    return StrictDomainOwner


def _write_plugin(directory: Path, *, valid: bool) -> str:
    module_name = "final005_qual_owner_good" if valid else "final005_qual_owner_bad"
    mod = types.ModuleType(module_name)
    setattr(mod, "StrictDomainOwner", _strict_owner(module_name, valid=valid))
    sys.modules[module_name] = mod
    doc = {
        "schema": "phi-domain-plugin-manifest/v1",
        "domain_id": "final005_qual",
        "domain_role": "natural_science",
        "description_ru": "FINAL-005 qualification domain",
        "axis_schema_version": "1.0.0",
        "common_rules_owner": COMMON_RULES_OWNER,
        "axes": [{"axis_id": "x", "value_kind": "TEXT", "allowed_values": [], "required_for": [], "forbidden_for": [], "provenance": "FINAL005"}],
        "entity_profiles": [], "constraints": [],
        "owner": {"module": module_name, "class": "StrictDomainOwner", "contract_schema": DOMAIN_OWNER_CONTRACT_SCHEMA},
    }
    (directory / "final005_qual.json").write_text(json.dumps(doc), encoding="utf-8")
    return module_name


class _Adapter:
    def contract(self) -> Mapping[str, Any]:
        payload = {
            "schema": "phi-measurement-adapter-contract/v1",
            "adapter_id": "FINAL005-QUAL-ADAPTER/1",
            "domain_id": "final005_qual",
            "claim_boundary": {
                "adapter_response_is_world_evidence": False,
                "adapter_may_promote_scientific_law": False,
                "canonical_registry_mutation_allowed": False,
                "world_private_key_handling_allowed": False,
            },
        }
        return {**payload, "digest": digest_payload(payload)}

    def execute(self, request: Mapping[str, Any]) -> Mapping[str, Any]:
        content = {"observed": 2.0, "sigma": 0.1, "request_id": request["request_id"]}
        return {
            "request_digest": request["digest"],
            "artifact_id": "final005-qual-measurement",
            "artifact_content_digest": content_addressed_digest(content),
            "provenance": "FINAL005_EPHEMERAL_EXTERNAL_MEASUREMENT_CONTROL",
            "measurement": content,
        }


def _request() -> Mapping[str, Any]:
    row = {
        "schema": "phi-measurement-request/v1",
        "request_id": "MR-FINAL005-QUAL",
        "measurement_protocol": {"observable": "x", "units": "1"},
        "frontier_freeze_digest": "FINAL005-FREEZE",
        "selection_digest": "FINAL005-SELECTION",
        "candidate_theory_digest": "FINAL005-CANDIDATE",
        "baseline_theory_digests": ["FINAL005-BASELINE"],
        "question": "FINAL-005 ecosystem qualification",
        "status": "MEASUREMENT_REQUEST_READY",
        "world_result_observed": False,
        "theory_promotion_allowed": False,
        "canonical_registry_mutation_allowed": False,
    }
    return {**row, "digest": digest_payload(row)}


def run_release_qualification(root: str | Path | None = None) -> Mapping[str, Any]:
    root = Path(root or Path(__file__).resolve().parents[1])
    checks: dict[str, bool] = {}
    details: dict[str, Any] = {}

    policy = dict(load_execution_policy(root))
    validate_execution_policy(policy)
    checks["execution_policy_keeps_ecosystem_fail_closed"] = (
        policy.get("automatic_scientific_law_promotion") is False
        and policy.get("measurement_adapter_execution") is True
        and policy.get("measurement_adapter_response_is_world_evidence") is False
        and policy.get("domain_plugin_may_override_generic_verification") is False
        and policy.get("world_private_key_storage_inside_release") is False
    )

    registry = ScienceDomainPluginRegistry()
    reg_contract = registry.contract()
    checks["domain_plugin_registry_exposes_v1_owner_protocol"] = (
        reg_contract.get("domain_owner_contract_schema") == DOMAIN_OWNER_CONTRACT_SCHEMA
        and reg_contract.get("installation_contract", {}).get("domain_owner_may_override_scientific_verification") is False
    )
    pharma = registry.get_domain_contract("pharmaceutical")
    checks["legacy_domain_owner_remains_compatible_without_becoming_v1_proof"] = (
        pharma.get("domain_owner_status") == "READY"
        and str(pharma.get("owner_contract_protocol_status", "")).startswith("LEGACY_COMPATIBLE")
    )

    trust_owner = ScientificVerifierTrustProvisioningOwner()
    default_trust = trust_owner.state()
    checks["sealed_release_contains_no_default_world_keys"] = default_trust.get("world_key_count") == 0
    checks["trust_owner_exposes_no_private_key_operations"] = trust_owner.contract().get("private_key_operations_exposed") is False

    good_module = bad_module = None
    old_state = os.environ.get("PHI_STATE_DIR")
    old_trust = os.environ.get("PHI_SCIENTIFIC_VERIFIER_TRUST_STORE_PATH")
    try:
        with tempfile.TemporaryDirectory() as plugin_dir_s, tempfile.TemporaryDirectory() as state_dir_s, tempfile.TemporaryDirectory() as trust_dir_s:
            plugin_dir = Path(plugin_dir_s); trust_dir = Path(trust_dir_s)
            os.environ["PHI_STATE_DIR"] = state_dir_s
            good_module = _write_plugin(plugin_dir, valid=True)
            strict_good = registry.get_domain_contract("final005_qual", plugin_dir)
            checks["strict_domain_owner_v1_passes"] = strict_good.get("owner_contract_validation", {}).get("qualified") is True
            sys.modules.pop(good_module, None); good_module = None
            for f in plugin_dir.glob("*.json"): f.unlink()
            bad_module = _write_plugin(plugin_dir, valid=False)
            strict_bad = registry.get_domain_contract("final005_qual", plugin_dir)
            checks["strict_domain_owner_missing_forbidden_boundary_blocks"] = strict_bad.get("domain_owner_status") == "BLOCKED_DOMAIN_OWNER_CONTRACT"
            sys.modules.pop(bad_module, None); bad_module = None
            for f in plugin_dir.glob("*.json"): f.unlink()
            good_module = _write_plugin(plugin_dir, valid=True)

            private = Ed25519PrivateKey.generate()
            public_b64 = base64.b64encode(private.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)).decode("ascii")
            trust_doc = seal_trust_store_document({
                "schema": TRUST_STORE_SCHEMA,
                "keys": {
                    "final005-qual-world-artifact": {
                        "public_key_b64": public_b64, "trust_tier": "WORLD", "roles": ["ARTIFACT"],
                        "authorized_owners": [ARTIFACT_VERIFIER_OWNER_ID], "private_key_shipped": False,
                        "external_service_required": True, "purpose": "FINAL005_EPHEMERAL_DEPLOYMENT_MECHANICS_CONTROL", "status": "ACTIVE",
                    }
                },
            })
            trust_validation = trust_owner.validate_document(trust_doc)
            checks["external_world_public_key_document_is_digest_and_role_validated"] = trust_validation.get("valid") is True
            trust_path = trust_dir / "trust.json"
            trust_path.write_text(json.dumps(trust_doc), encoding="utf-8")
            os.environ["PHI_SCIENTIFIC_VERIFIER_TRUST_STORE_PATH"] = str(trust_path)

            bus = MeasurementBusOwner(root)
            adapter = _Adapter()
            frozen = bus.freeze_request(_request(), adapter=adapter, domain_manifest_dir=plugin_dir)
            checks["measurement_request_freezes_without_world_claim"] = frozen.get("status") == "MEASUREMENT_EXECUTION_FROZEN" and frozen.get("claim_boundary", {}).get("world_attested") is False
            executed = bus.execute(frozen, adapter=adapter)
            checks["adapter_response_is_request_bound_but_not_world_evidence"] = executed.get("status") == "MEASUREMENT_RESPONSE_BOUND_NOT_WORLD_ATTESTED" and executed.get("world_attested") is False

            proposer = "FINAL005-QUAL-MEASUREMENT-CONSUMER/1.0.0"
            artifact = {
                "artifact_id": "final005-qual-measurement", "artifact_class": "INTERNAL_MEASUREMENT",
                "producer_owner": "FINAL005-QUAL-EXTERNAL-ADAPTER", "verifier_owner": ARTIFACT_VERIFIER_OWNER_ID,
                "content_digest": executed["adapter_response"]["artifact_content_digest"],
                "provenance": "FINAL005_EPHEMERAL_EXTERNAL_WORLD_ATTESTATION_CONTROL",
                "independent_from_candidate_fit": True,
            }
            unsigned = IndependentArtifactVerifier().verify(artifact, proposer_owner=proposer)
            sign_req = trust_owner.prepare_unsigned_attestation(
                unsigned, digest_key="artifact_verification_digest", key_id="final005-qual-world-artifact",
                attestation_owner=ARTIFACT_VERIFIER_OWNER_ID, trust_store_path=trust_path,
            )
            def _contains_private_material_key(value):
                if isinstance(value, Mapping):
                    forbidden = {"private_key", "private_key_b64", "private_key_seed", "seed", "secret", "secret_key"}
                    return bool(forbidden & set(value)) or any(_contains_private_material_key(v) for v in value.values())
                if isinstance(value, (list, tuple)):
                    return any(_contains_private_material_key(v) for v in value)
                return False
            checks["atlas_prepares_unsigned_world_attestation_without_private_key"] = (
                sign_req.get("claim_boundary", {}).get("private_key_used_by_atlas") is False
                and not _contains_private_material_key(sign_req)
            )
            signature = private.sign(sign_req["signing_message_ascii"].encode("ascii"))
            signed = trust_owner.finalize_external_attestation(sign_req, base64.b64encode(signature).decode("ascii"), trust_store_path=trust_path)
            checks["external_signature_roundtrip_verifies"] = IndependentArtifactVerifier.receipt_valid(signed, require_world_attestation=True)
            bound = bus.bind_world_attestation(executed, signed)
            checks["measurement_bus_binds_world_attestation_without_promotion"] = (
                bound.get("status") == "WORLD_ATTESTED_MEASUREMENT_BOUND"
                and bound.get("claim_boundary", {}).get("scientific_law_promoted") is False
            )
            bundle = {
                "proposer_owner": proposer, "evidence_class": "INTERNAL_MEASUREMENT", "claim_values": {},
                "source_receipts": [], "claim_receipts": [], "artifact_receipts": [signed],
                "required_artifact_ids": ["final005-qual-measurement"],
            }
            verified = ScientificVerificationCore().verify_bundle(bundle)
            checks["world_attested_measurement_reenters_authoritative_verification"] = verified.get("world_attestation_ready") is True and verified.get("scientific_candidate_allowed") is True
            bus_state = bus.state()
            checks["measurement_bus_operational_metrics_are_external_state"] = (
                bus_state.get("measurement_execution_count") == 1
                and bus_state.get("world_attested_binding_count") == 1
                and bus_state.get("mutable_state_inside_sealed_release") is False
            )

            ecosystem_status = LawSpaceAPI(root).get_research_ecosystem_status()
            checks["ecosystem_status_reports_live_external_metrics_without_auto_law"] = (
                ecosystem_status.get("status") == "RESEARCH_ECOSYSTEM_RUNTIME_READY"
                and ecosystem_status.get("metrics", {}).get("measurement_executions") == 1
                and ecosystem_status.get("metrics", {}).get("world_attested_measurements") == 1
                and ecosystem_status.get("metrics", {}).get("world_trust_keys") == 1
                and ecosystem_status.get("metrics", {}).get("automatic_law_promotions") == 0
            )

            reused_doc = seal_trust_store_document({
                "schema": TRUST_STORE_SCHEMA,
                "keys": {
                    "src": {"public_key_b64": public_b64, "trust_tier": "WORLD", "roles": ["SOURCE"], "authorized_owners": ["SRC"], "private_key_shipped": False, "external_service_required": True, "purpose": "NEGATIVE"},
                    "clm": {"public_key_b64": public_b64, "trust_tier": "WORLD", "roles": ["CLAIM"], "authorized_owners": ["CLM"], "private_key_shipped": False, "external_service_required": True, "purpose": "NEGATIVE"},
                },
            })
            reused = trust_owner.validate_document(reused_doc)
            checks["world_key_material_cannot_be_reused_across_source_claim_roles"] = reused.get("valid") is False and any("reused across verifier roles" in x for x in reused.get("errors", ()))

            details = {
                "strict_plugin_digest": strict_good.get("digest"),
                "measurement_bus_contract_digest": bus.contract().get("digest"),
                "world_attestation_binding_digest": bound.get("digest"),
                "scientific_verification_digest": verified.get("verification_digest"),
                "ephemeral_world_control_only": True,
            }
    finally:
        if good_module: sys.modules.pop(good_module, None)
        if bad_module: sys.modules.pop(bad_module, None)
        if old_state is None: os.environ.pop("PHI_STATE_DIR", None)
        else: os.environ["PHI_STATE_DIR"] = old_state
        if old_trust is None: os.environ.pop("PHI_SCIENTIFIC_VERIFIER_TRUST_STORE_PATH", None)
        else: os.environ["PHI_SCIENTIFIC_VERIFIER_TRUST_STORE_PATH"] = old_trust

    required_read = {
        "get_measurement_bus_contract", "freeze_measurement_bus_request", "get_measurement_bus_state",
        "get_scientific_trust_provisioning_contract", "get_scientific_trust_state",
        "validate_scientific_trust_store_document", "get_research_ecosystem_status",
    }
    required_mutation = {"execute_measurement_bus_request", "bind_measurement_world_attestation"}
    checks["lawspace_api_exposes_ecosystem_surfaces_with_mutation_split"] = required_read <= set(LawSpaceAPI.READ_TOOLS) and required_mutation <= set(LawSpaceAPI.MUTATION_TOOLS)

    passed = sum(bool(v) for v in checks.values())
    payload = {
        "schema": SCHEMA,
        "owner_id": OWNER_ID,
        "status": "PASS_RESEARCH_ECOSYSTEM_FINAL_005" if passed == len(checks) else "FAIL_RESEARCH_ECOSYSTEM_FINAL_005",
        "checks": checks,
        "passed": passed,
        "total": len(checks),
        "details": details,
        "claim_boundary": {
            "qualification_ephemeral_world_key_is_production_world_identity": False,
            "qualification_measurement_is_scientific_discovery": False,
            "external_attestors_and_real_measurement_organizations_are_bundled": False,
            "automatic_scientific_law_promotion": False,
        },
    }
    payload["digest"] = digest_payload(payload)
    return payload


if __name__ == "__main__":
    result = run_release_qualification()
    print(f"research_ecosystem: {result['status']} {result['passed']}/{result['total']} digest={result['digest']}")
    if result["passed"] != result["total"]:
        for name, ok in result["checks"].items():
            if not ok:
                print("FAIL", name)
        raise SystemExit(1)
