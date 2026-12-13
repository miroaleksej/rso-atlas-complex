"""Release qualification for FINAL-006 external evidence path.

This qualification executes the real transport/provenance protocol with local
HTTP fixtures so release qualification never depends on Internet availability:

    frozen measurement request -> external-provider adapter -> content digest
    -> separate WORLD signer -> independent refetch -> Ed25519 signature
    -> public trust-store verification -> ScientificVerificationCore.

The provider fixture and ephemeral WORLD key are qualification controls only.
They do not constitute a NASA observation, production WORLD identity or a
scientific discovery.  The actual NASA Exoplanet Archive adapter uses the same
code path and is exercised by ``evaluation.nasa_exoplanet_archive_live_smoke``
when outbound network access is available.
"""
from __future__ import annotations

import base64
import json
import os
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Mapping

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from interfaces.world_attestor_service import AttestorConfig, build_server
from source.lawspace.api import LawSpaceAPI
from source.lawspace.execution_policy import load_execution_policy, validate_execution_policy
from source.lawspace.measurement_adapters import MeasurementBusOwner, NASAExoplanetArchiveTAPAdapter
from source.lawspace.schema import digest_payload
from source.lawspace.scientific_verification import (
    ARTIFACT_VERIFIER_OWNER_ID,
    IndependentArtifactVerifier,
    ScientificVerificationCore,
    ScientificVerifierTrustProvisioningOwner,
    TRUST_STORE_SCHEMA,
    seal_trust_store_document,
)

SCHEMA = "phi-external-evidence-path-qualification/v1"
OWNER_ID = "EXTERNAL-EVIDENCE-PATH-QUALIFICATION/1.0.0"
PATCH_ID = "ATLAS-EXTERNAL-EVIDENCE-PATH-FINAL-006"


def _measurement_request() -> Mapping[str, Any]:
    row = {
        "schema": "phi-measurement-request/v1",
        "request_id": "MR-FINAL006-NASA-TAP-CONTROL",
        "measurement_protocol": {
            "provider_request": {
                "provider_id": "NASA-EXOPLANET-ARCHIVE",
                "table": "pscomppars",
                "columns": ["pl_name", "hostname", "pl_orbper", "pl_rade", "st_mass"],
                "filters": [{"column": "pl_orbper", "op": ">", "value": 0}],
                "order_by": {"column": "pl_name", "direction": "ASC"},
                "limit": 2,
            }
        },
        "frontier_freeze_digest": "FINAL006-FROZEN-FRONTIER",
        "selection_digest": "FINAL006-DISCRIMINATING-SELECTION",
        "candidate_theory_digest": "FINAL006-CANDIDATE",
        "baseline_theory_digests": ["FINAL006-BASELINE"],
        "question": "FINAL-006 external scientific evidence-path qualification",
        "status": "MEASUREMENT_REQUEST_READY",
        "world_result_observed": False,
        "theory_promotion_allowed": False,
        "canonical_registry_mutation_allowed": False,
    }
    return {**row, "digest": digest_payload(row)}


class _MutableTAPHandler(BaseHTTPRequestHandler):
    payload = (
        b"pl_name,hostname,pl_orbper,pl_rade,st_mass\n"
        b"Control b,Control,3.14159,1.20,1.00\n"
        b"Control c,Control,7.50000,1.80,1.00\n"
    )

    def log_message(self, fmt: str, *args: Any) -> None:
        return

    def do_GET(self) -> None:  # noqa: N802
        raw = type(self).payload
        self.send_response(200)
        self.send_header("Content-Type", "text/csv; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)


def _start_provider() -> tuple[ThreadingHTTPServer, threading.Thread, str]:
    server = ThreadingHTTPServer(("127.0.0.1", 0), _MutableTAPHandler)
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
    thread.start()
    endpoint = f"http://127.0.0.1:{server.server_address[1]}/TAP/sync"
    return server, thread, endpoint


def _world_trust(private: Ed25519PrivateKey, path: Path, *, key_id: str) -> None:
    public_b64 = base64.b64encode(
        private.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    ).decode("ascii")
    doc = seal_trust_store_document({
        "schema": TRUST_STORE_SCHEMA,
        "deployment_policy": {"world_private_keys_must_not_be_present_in_release": True},
        "keys": {
            key_id: {
                "public_key_b64": public_b64,
                "trust_tier": "WORLD",
                "roles": ["ARTIFACT"],
                "authorized_owners": [ARTIFACT_VERIFIER_OWNER_ID],
                "private_key_shipped": False,
                "external_service_required": True,
                "purpose": "FINAL006_EPHEMERAL_EXTERNAL_ATTESTATION_PROTOCOL_CONTROL",
                "status": "ACTIVE",
            }
        },
    })
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _contains_private_key_field(value: Any) -> bool:
    forbidden = {"private_key", "private_key_b64", "private_key_seed", "secret_key", "seed", "secret"}
    if isinstance(value, Mapping):
        return bool(forbidden & set(value)) or any(_contains_private_key_field(v) for v in value.values())
    if isinstance(value, (list, tuple)):
        return any(_contains_private_key_field(v) for v in value)
    return False


def run_release_qualification(root: str | Path | None = None) -> Mapping[str, Any]:
    root = Path(root or Path(__file__).resolve().parents[1])
    checks: dict[str, bool] = {}
    details: dict[str, Any] = {}

    policy = dict(load_execution_policy(root))
    validate_execution_policy(policy)
    checks["policy_allows_provider_fetch_but_never_equates_it_with_world_attestation"] = (
        policy.get("external_provider_fetch") is True
        and policy.get("external_provider_fetch_is_world_attestation") is False
        and policy.get("external_world_attestation_request") is True
        and policy.get("external_world_attestation_requires_https") is True
        and policy.get("external_world_attestation_loopback_http_qualification_only") is True
        and policy.get("automatic_scientific_law_promotion") is False
    )

    live_contract = NASAExoplanetArchiveTAPAdapter().contract()
    checks["nasa_tap_adapter_is_real_external_read_only_provider_contract"] = (
        live_contract.get("adapter_id") == "NASA-EXOPLANET-ARCHIVE-TAP/1.0.0"
        and live_contract.get("provider_endpoint") == "https://exoplanetarchive.ipac.caltech.edu/TAP/sync"
        and live_contract.get("execution_mode") == "LIVE_EXTERNAL_SCIENTIFIC_DATA_PROVIDER"
        and live_contract.get("claim_boundary", {}).get("adapter_response_is_world_evidence") is False
    )

    old_state = os.environ.get("PHI_STATE_DIR")
    old_trust = os.environ.get("PHI_SCIENTIFIC_VERIFIER_TRUST_STORE_PATH")
    provider_server = signer_server = None
    provider_thread = signer_thread = None
    try:
        with tempfile.TemporaryDirectory() as state_dir_s, tempfile.TemporaryDirectory() as trust_dir_s:
            os.environ["PHI_STATE_DIR"] = state_dir_s
            trust_path = Path(trust_dir_s) / "world-trust.json"

            provider_server, provider_thread, provider_endpoint = _start_provider()
            adapter = NASAExoplanetArchiveTAPAdapter(endpoint=provider_endpoint, allow_loopback_http=True)
            query = adapter.build_query(_measurement_request())
            checks["structured_provider_request_compiles_to_bounded_tap_query"] = (
                query.get("table") == "pscomppars"
                and query.get("limit") == 2
                and "SELECT TOP 2" in str(query.get("adql"))
                and str(query.get("query_url", "")).startswith(provider_endpoint + "?")
            )

            bus = MeasurementBusOwner(root)
            frozen = bus.freeze_request(_measurement_request(), adapter=adapter)
            checks["provider_request_freezes_against_builtin_astronomy_registry"] = (
                frozen.get("status") == "MEASUREMENT_EXECUTION_FROZEN"
                and frozen.get("domain_id") == "astronomy"
                and frozen.get("domain_binding_kind") == "BUILTIN_DOMAIN_REGISTRY"
            )
            executed = bus.execute(frozen, adapter=adapter)
            response = dict(executed.get("adapter_response") or {})
            checks["external_provider_bytes_are_content_addressed_but_not_world_attested"] = (
                executed.get("status") == "MEASUREMENT_RESPONSE_BOUND_NOT_WORLD_ATTESTED"
                and executed.get("world_attested") is False
                and response.get("provider_id") == "NASA-EXOPLANET-ARCHIVE"
                and response.get("record_count") == 2
                and len(str(response.get("artifact_content_digest", ""))) == 64
                and response.get("claim_boundary", {}).get("requires_independent_world_attestor") is True
            )

            private = Ed25519PrivateKey.generate()
            private_b64 = base64.b64encode(
                private.private_bytes(serialization.Encoding.Raw, serialization.PrivateFormat.Raw, serialization.NoEncryption())
            ).decode("ascii")
            key_id = "final006-ephemeral-world-artifact"
            _world_trust(private, trust_path, key_id=key_id)
            os.environ["PHI_SCIENTIFIC_VERIFIER_TRUST_STORE_PATH"] = str(trust_path)
            trust_validation = ScientificVerifierTrustProvisioningOwner().validate_document(
                json.loads(trust_path.read_text(encoding="utf-8"))
            )
            checks["world_public_key_is_externally_provisionable_without_private_material"] = (
                trust_validation.get("valid") is True
                and trust_validation.get("world_key_count") == 1
                and not _contains_private_key_field(json.loads(trust_path.read_text(encoding="utf-8")))
            )

            signer_config = AttestorConfig(
                key_id=key_id,
                role="ARTIFACT",
                owner=ARTIFACT_VERIFIER_OWNER_ID,
                private_key_b64=private_b64,
                auth_token=None,
                allowed_refetch_hosts=("127.0.0.1",),
                require_refetch=True,
                maximum_refetch_bytes=1024 * 1024,
            )
            signer_contract = signer_config.contract()
            checks["reference_world_signer_declares_external_secret_and_independent_refetch"] = (
                signer_contract.get("private_key_source") == "EXTERNAL_ENVIRONMENT_OR_SECRET_MANAGER"
                and signer_contract.get("private_key_exported_to_atlas") is False
                and signer_contract.get("require_independent_refetch") is True
            )
            signer_server = build_server("127.0.0.1", 0, signer_config)
            signer_thread = threading.Thread(target=signer_server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
            signer_thread.start()
            signer_endpoint = f"http://127.0.0.1:{signer_server.server_address[1]}/v1/sign"

            proposer = "FINAL006-EXTERNAL-MEASUREMENT-CONSUMER/1.0.0"
            attested = bus.request_external_world_artifact_attestation(
                executed,
                signer_endpoint=signer_endpoint,
                key_id=key_id,
                verifier_owner=ARTIFACT_VERIFIER_OWNER_ID,
                proposer_owner=proposer,
                trust_store_path=trust_path,
                allow_loopback_http=True,
            )
            signed = dict(attested.get("artifact_receipt") or {})
            checks["separate_signer_refetches_and_public_key_verifies_same_artifact"] = (
                attested.get("status") == "EXTERNAL_WORLD_ATTESTATION_VERIFIED_AND_BOUND"
                and attested.get("world_attested") is True
                and IndependentArtifactVerifier.receipt_valid(
                    signed, require_world_attestation=True, trust_store_path=trust_path
                )
                and attested.get("world_binding", {}).get("status") == "WORLD_ATTESTED_MEASUREMENT_BOUND"
            )
            checks["atlas_world_attestation_path_contains_no_private_key_material"] = (
                not _contains_private_key_field(attested)
                and attested.get("claim_boundary", {}).get("world_private_key_used_by_atlas") is False
            )

            bundle = {
                "proposer_owner": proposer,
                "evidence_class": "LOCAL_SNAPSHOT",
                "claim_values": {},
                "source_receipts": [],
                "claim_receipts": [],
                "artifact_receipts": [signed],
                "required_artifact_ids": [response["artifact_id"]],
            }
            verified = ScientificVerificationCore().verify_bundle(bundle)
            checks["world_artifact_reenters_authoritative_scientific_verification"] = (
                verified.get("evidence_ready_for_domain") is True
                and verified.get("world_attestation_ready") is True
                and verified.get("scientific_candidate_allowed") is True
                and verified.get("claim_boundary", {}).get("verification_is_scientific_promotion") is False
            )

            # Tamper control: after Atlas has frozen/executed one exact byte stream,
            # the independent signer must reject a changed provider response.
            frozen2 = bus.freeze_request(_measurement_request(), adapter=adapter)
            executed2 = bus.execute(frozen2, adapter=adapter)
            original_payload = _MutableTAPHandler.payload
            _MutableTAPHandler.payload = original_payload.replace(b"3.14159", b"3.14160")
            tamper_blocked = False
            try:
                bus.request_external_world_artifact_attestation(
                    executed2,
                    signer_endpoint=signer_endpoint,
                    key_id=key_id,
                    verifier_owner=ARTIFACT_VERIFIER_OWNER_ID,
                    proposer_owner=proposer,
                    trust_store_path=trust_path,
                    allow_loopback_http=True,
                )
            except Exception:
                tamper_blocked = True
            finally:
                _MutableTAPHandler.payload = original_payload
            checks["independent_refetch_blocks_provider_byte_drift_after_execution"] = tamper_blocked

            api = LawSpaceAPI(root)
            ecosystem = api.get_research_ecosystem_status()
            checks["operational_metrics_expose_external_fetch_and_attestation_without_auto_law"] = (
                ecosystem.get("metrics", {}).get("live_external_provider_executions", 0) >= 2
                and ecosystem.get("metrics", {}).get("external_world_attestation_requests", 0) >= 1
                and ecosystem.get("metrics", {}).get("world_attested_measurements", 0) >= 1
                and ecosystem.get("metrics", {}).get("automatic_law_promotions") == 0
            )
            checks["api_exposes_thin_external_path_without_signing_key_api"] = (
                "get_nasa_exoplanet_archive_tap_contract" in LawSpaceAPI.READ_TOOLS
                and "build_nasa_exoplanet_archive_tap_query" in LawSpaceAPI.READ_TOOLS
                and "get_external_world_attestation_client_contract" in LawSpaceAPI.READ_TOOLS
                and "request_external_measurement_world_attestation" in LawSpaceAPI.MUTATION_TOOLS
                and api.get_external_world_attestation_client_contract().get("private_key_operations_exposed") is False
            )

            service_source = (root / "interfaces" / "world_attestor_service.py").read_text(encoding="utf-8")
            checks["reference_signer_reads_private_key_only_from_external_environment_contract"] = (
                "PHI_WORLD_ATTESTOR_PRIVATE_KEY_B64" in service_source
                and "private_key_source\": \"EXTERNAL_ENVIRONMENT_OR_SECRET_MANAGER" in service_source
                and "source/lawspace" not in str((root / "interfaces" / "world_attestor_service.py").relative_to(root)).replace("\\", "/")
            )

            details = {
                "patch_id": PATCH_ID,
                "nasa_provider_adapter_id": live_contract.get("adapter_id"),
                "provider_control_query_digest": query.get("digest"),
                "measurement_execution_digest": executed.get("digest"),
                "external_attestation_digest": attested.get("digest"),
                "scientific_verification_digest": verified.get("verification_digest"),
                "reference_signer_contract_digest": signer_contract.get("digest"),
                "qualification_provider_is_live_nasa": False,
                "qualification_world_key_is_production_identity": False,
                "live_network_smoke_is_separate_from_release_gate": True,
            }
    finally:
        if signer_server is not None:
            signer_server.shutdown(); signer_server.server_close()
        if signer_thread is not None:
            signer_thread.join(timeout=2)
        if provider_server is not None:
            provider_server.shutdown(); provider_server.server_close()
        if provider_thread is not None:
            provider_thread.join(timeout=2)
        if old_state is None:
            os.environ.pop("PHI_STATE_DIR", None)
        else:
            os.environ["PHI_STATE_DIR"] = old_state
        if old_trust is None:
            os.environ.pop("PHI_SCIENTIFIC_VERIFIER_TRUST_STORE_PATH", None)
        else:
            os.environ["PHI_SCIENTIFIC_VERIFIER_TRUST_STORE_PATH"] = old_trust

    passed = sum(bool(v) for v in checks.values())
    payload = {
        "schema": SCHEMA,
        "owner_id": OWNER_ID,
        "patch_id": PATCH_ID,
        "status": "PASS_EXTERNAL_EVIDENCE_PATH_FINAL_006" if passed == len(checks) else "FAIL_EXTERNAL_EVIDENCE_PATH_FINAL_006",
        "checks": checks,
        "passed": passed,
        "total": len(checks),
        "details": details,
        "claim_boundary": {
            "qualification_http_provider_fixture_is_nasa_world_measurement": False,
            "qualification_ephemeral_world_key_is_production_world_identity": False,
            "https_provider_fetch_is_world_attestation": False,
            "world_artifact_signature_is_scientific_law": False,
            "scientific_verification_is_scientific_promotion": False,
            "automatic_scientific_law_promotion": False,
            "real_external_provider_live_smoke_requires_network": True,
        },
    }
    payload["digest"] = digest_payload(payload)
    return payload


if __name__ == "__main__":
    result = run_release_qualification()
    print(f"external_evidence_path: {result['status']} {result['passed']}/{result['total']} digest={result['digest']}")
    if result["passed"] != result["total"]:
        for name, ok in result["checks"].items():
            if not ok:
                print("FAIL", name)
        raise SystemExit(1)
