import base64
import json
import os
import sys
import tempfile
import types
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from source.lawspace.domain_plugins import ScienceDomainPluginRegistry, DOMAIN_OWNER_CONTRACT_SCHEMA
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


def sealed(payload):
    out = dict(payload)
    out["digest"] = digest_payload(out)
    return out


def manifest(module_name="final005_test_domain", class_name="StrictDomainOwner"):
    return {
        "schema": "phi-domain-plugin-manifest/v1",
        "domain_id": "final005_test",
        "domain_role": "natural_science",
        "description_ru": "FINAL-005 qualification domain",
        "axis_schema_version": "1.0.0",
        "common_rules_owner": COMMON_RULES_OWNER,
        "axes": [{"axis_id": "x", "value_kind": "TEXT", "allowed_values": [], "required_for": [], "forbidden_for": [], "provenance": "FINAL005"}],
        "entity_profiles": [],
        "constraints": [],
        "owner": {"module": module_name, "class": class_name, "contract_schema": DOMAIN_OWNER_CONTRACT_SCHEMA},
    }


def make_owner(module_name, *, valid=True):
    class StrictDomainOwner:
        owner_id = "FINAL005-TEST-DOMAIN/1.0.0"
        domain_id = "final005_test"

        def contract(self):
            forbidden = {
                "override_verification_failure": True,
                "local_scientific_promotion": True,
                "stamp_atlas_native": True,
                "stamp_established_law": True,
                "world_private_key_handling": True,
            }
            if not valid:
                forbidden.pop("override_verification_failure")
            payload = {
                "schema": DOMAIN_OWNER_CONTRACT_SCHEMA,
                "owner_id": self.owner_id,
                "domain_id": self.domain_id,
                "generic_scientific_rules_implemented_locally": False,
                "common_scientific_rules": {"owner_id": COMMON_RULES_OWNER},
                "provides": {
                    "axes": True,
                    "entity_profiles": False,
                    "domain_constraints": False,
                    "likelihood_or_forward_model": False,
                    "measurement_adapter": False,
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


class Adapter:
    def contract(self):
        payload = {
            "schema": "phi-measurement-adapter-contract/v1",
            "adapter_id": "FINAL005-TEST-ADAPTER/1",
            "domain_id": "final005_test",
            "execution_mode": "QUALIFICATION_EXTERNAL_CAPABILITY",
            "claim_boundary": {
                "adapter_response_is_world_evidence": False,
                "adapter_may_promote_scientific_law": False,
                "canonical_registry_mutation_allowed": False,
                "world_private_key_handling_allowed": False,
            },
        }
        return {**payload, "digest": digest_payload(payload)}

    def execute(self, request):
        content = {"measurement": 1.25, "sigma": 0.05, "request_id": request["request_id"]}
        return {
            "request_digest": request["digest"],
            "artifact_id": "final005-measurement-artifact",
            "artifact_content_digest": content_addressed_digest(content),
            "provenance": "FINAL005_QUALIFICATION_EXTERNAL_ADAPTER",
            "measurement": content,
        }


def measurement_request():
    req = {
        "schema": "phi-measurement-request/v1",
        "request_id": "MR-FINAL005",
        "measurement_protocol": {"observable": "x", "units": "1"},
        "frontier_freeze_digest": "freeze-final005",
        "selection_digest": "selection-final005",
        "candidate_theory_digest": "candidate-final005",
        "baseline_theory_digests": ["baseline-final005"],
        "question": "FINAL-005 ecosystem qualification",
        "status": "MEASUREMENT_REQUEST_READY",
        "world_result_observed": False,
        "theory_promotion_allowed": False,
        "canonical_registry_mutation_allowed": False,
    }
    req["digest"] = digest_payload(req)
    return req


def write_plugin(td, *, valid=True):
    module_name = "final005_test_domain_good" if valid else "final005_test_domain_bad"
    mod = types.ModuleType(module_name)
    cls = make_owner(module_name, valid=valid)
    setattr(mod, "StrictDomainOwner", cls)
    sys.modules[module_name] = mod
    doc = manifest(module_name)
    Path(td, "final005_test.json").write_text(json.dumps(doc), encoding="utf-8")
    return module_name


def world_artifact_receipt(content_digest, trust_path, private):
    proposer = "FINAL005-MEASUREMENT-CONSUMER/1.0.0"
    artifact = {
        "artifact_id": "final005-measurement-artifact",
        "artifact_class": "INTERNAL_MEASUREMENT",
        "producer_owner": "FINAL005-EXTERNAL-MEASUREMENT-ADAPTER",
        "verifier_owner": ARTIFACT_VERIFIER_OWNER_ID,
        "content_digest": content_digest,
        "provenance": "FINAL005_EXTERNAL_WORLD_ATTESTATION_CONTROL",
        "independent_from_candidate_fit": True,
    }
    unsigned = IndependentArtifactVerifier().verify(artifact, proposer_owner=proposer)
    trust = ScientificVerifierTrustProvisioningOwner()
    sign_req = trust.prepare_unsigned_attestation(
        unsigned,
        digest_key="artifact_verification_digest",
        key_id="final005-world-artifact-key",
        attestation_owner=ARTIFACT_VERIFIER_OWNER_ID,
        trust_store_path=trust_path,
    )
    signature = private.sign(sign_req["signing_message_ascii"].encode("ascii"))
    signed = trust.finalize_external_attestation(
        sign_req, base64.b64encode(signature).decode("ascii"), trust_store_path=trust_path
    )
    return proposer, signed


def test_strict_domain_owner_contract_passes_and_bad_contract_blocks():
    with tempfile.TemporaryDirectory() as td:
        good = write_plugin(td, valid=True)
        out = ScienceDomainPluginRegistry().get_domain_contract("final005_test", td)
        assert out["domain_owner_status"] == "READY"
        assert out["owner_contract_validation"]["status"] == "PASS_DOMAIN_OWNER_CONTRACT_V1"
        sys.modules.pop(good, None)
    with tempfile.TemporaryDirectory() as td:
        bad = write_plugin(td, valid=False)
        out = ScienceDomainPluginRegistry().get_domain_contract("final005_test", td)
        assert out["domain_owner_status"] == "BLOCKED_DOMAIN_OWNER_CONTRACT"
        assert out["owner_contract_validation"]["gates"]["FORBIDDEN_KEYS_COMPLETE_TRUE"] is False
        sys.modules.pop(bad, None)


def test_measurement_bus_world_binding_and_scientific_verification():
    with tempfile.TemporaryDirectory() as td, tempfile.TemporaryDirectory() as state, tempfile.TemporaryDirectory() as trust_dir:
        module_name = write_plugin(td, valid=True)
        old_state = os.environ.get("PHI_STATE_DIR")
        old_trust = os.environ.get("PHI_SCIENTIFIC_VERIFIER_TRUST_STORE_PATH")
        os.environ["PHI_STATE_DIR"] = state
        private = Ed25519PrivateKey.generate()
        public_b64 = base64.b64encode(private.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)).decode("ascii")
        trust_doc = seal_trust_store_document({
            "schema": TRUST_STORE_SCHEMA,
            "keys": {
                "final005-world-artifact-key": {
                    "public_key_b64": public_b64,
                    "trust_tier": "WORLD",
                    "roles": ["ARTIFACT"],
                    "authorized_owners": [ARTIFACT_VERIFIER_OWNER_ID],
                    "private_key_shipped": False,
                    "external_service_required": True,
                    "purpose": "FINAL005_EPHEMERAL_EXTERNAL_ATTESTATION_CONTROL",
                    "status": "ACTIVE",
                }
            },
        })
        trust_path = Path(trust_dir, "trust.json")
        trust_path.write_text(json.dumps(trust_doc), encoding="utf-8")
        os.environ["PHI_SCIENTIFIC_VERIFIER_TRUST_STORE_PATH"] = str(trust_path)
        try:
            bus = MeasurementBusOwner(Path(td, "runtime-root"))
            adapter = Adapter()
            frozen = bus.freeze_request(measurement_request(), adapter=adapter, domain_manifest_dir=td)
            executed = bus.execute(frozen, adapter=adapter)
            assert executed["world_attested"] is False
            content_digest = executed["adapter_response"]["artifact_content_digest"]
            proposer, signed = world_artifact_receipt(content_digest, trust_path, private)
            binding = bus.bind_world_attestation(executed, signed)
            assert binding["status"] == "WORLD_ATTESTED_MEASUREMENT_BOUND"
            bundle = {
                "proposer_owner": proposer,
                "evidence_class": "INTERNAL_MEASUREMENT",
                "claim_values": {},
                "source_receipts": [],
                "claim_receipts": [],
                "artifact_receipts": [signed],
                "required_artifact_ids": ["final005-measurement-artifact"],
            }
            verified = ScientificVerificationCore().verify_bundle(bundle)
            assert verified["world_attestation_ready"] is True
            assert verified["scientific_candidate_allowed"] is True
            state_view = bus.state()
            assert state_view["measurement_execution_count"] == 1
            assert state_view["world_attested_binding_count"] == 1
        finally:
            if old_state is None: os.environ.pop("PHI_STATE_DIR", None)
            else: os.environ["PHI_STATE_DIR"] = old_state
            if old_trust is None: os.environ.pop("PHI_SCIENTIFIC_VERIFIER_TRUST_STORE_PATH", None)
            else: os.environ["PHI_SCIENTIFIC_VERIFIER_TRUST_STORE_PATH"] = old_trust
            sys.modules.pop(module_name, None)


def test_trust_store_rejects_role_key_reuse_and_private_fields():
    private = Ed25519PrivateKey.generate()
    public_b64 = base64.b64encode(private.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)).decode("ascii")
    doc = seal_trust_store_document({
        "schema": TRUST_STORE_SCHEMA,
        "keys": {
            "source": {"public_key_b64": public_b64, "trust_tier": "WORLD", "roles": ["SOURCE"], "authorized_owners": ["SRC"], "private_key_shipped": False, "external_service_required": True, "purpose": "TEST"},
            "claim": {"public_key_b64": public_b64, "trust_tier": "WORLD", "roles": ["CLAIM"], "authorized_owners": ["CLM"], "private_key_shipped": False, "external_service_required": True, "purpose": "TEST", "private_key_b64": "forbidden"},
        },
    })
    report = ScientificVerifierTrustProvisioningOwner().validate_document(doc)
    assert report["valid"] is False
    assert any("reused across verifier roles" in x for x in report["errors"])
    assert any("private key fields forbidden" in x for x in report["errors"])
