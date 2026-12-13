from __future__ import annotations

import base64
import json
import os
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from interfaces.world_attestor_service import AttestorConfig, build_server
from source.lawspace.measurement_adapters import MeasurementBusOwner, NASAExoplanetArchiveTAPAdapter
from source.lawspace.schema import digest_payload
from source.lawspace.scientific_verification import (
    ARTIFACT_VERIFIER_OWNER_ID,
    IndependentArtifactVerifier,
    TRUST_STORE_SCHEMA,
    seal_trust_store_document,
)


def _request():
    row = {
        "schema": "phi-measurement-request/v1",
        "request_id": "MR-TEST-FINAL006",
        "measurement_protocol": {"provider_request": {
            "provider_id": "NASA-EXOPLANET-ARCHIVE",
            "table": "pscomppars",
            "columns": ["pl_name", "hostname", "pl_orbper"],
            "filters": [{"column": "pl_orbper", "op": ">", "value": 0}],
            "limit": 1,
        }},
        "frontier_freeze_digest": "F", "selection_digest": "S",
        "candidate_theory_digest": "C", "baseline_theory_digests": ["B"],
        "question": "FINAL006 test", "status": "MEASUREMENT_REQUEST_READY",
        "world_result_observed": False, "theory_promotion_allowed": False,
        "canonical_registry_mutation_allowed": False,
    }
    return {**row, "digest": digest_payload(row)}


class _Provider(BaseHTTPRequestHandler):
    body = b"pl_name,hostname,pl_orbper\nTest b,Test,2.5\n"
    def log_message(self, fmt, *args): return
    def do_GET(self):
        raw = type(self).body
        self.send_response(200); self.send_header("Content-Type", "text/csv")
        self.send_header("Content-Length", str(len(raw))); self.end_headers(); self.wfile.write(raw)


def _server(handler):
    srv = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    t = threading.Thread(target=srv.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True); t.start()
    return srv, t


def _trust(private, path: Path, key_id="k"):
    pub = base64.b64encode(private.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)).decode("ascii")
    doc = seal_trust_store_document({"schema": TRUST_STORE_SCHEMA, "keys": {key_id: {
        "public_key_b64": pub, "trust_tier": "WORLD", "roles": ["ARTIFACT"],
        "authorized_owners": [ARTIFACT_VERIFIER_OWNER_ID], "private_key_shipped": False,
        "external_service_required": True, "purpose": "FINAL006 TEST", "status": "ACTIVE",
    }}, "deployment_policy": {"world_private_keys_must_not_be_present_in_release": True}})
    path.write_text(json.dumps(doc), encoding="utf-8")


def test_nasa_adapter_rejects_arbitrary_endpoint_and_query_injection():
    with pytest.raises(ValueError):
        NASAExoplanetArchiveTAPAdapter(endpoint="https://example.com/TAP/sync")
    adapter = NASAExoplanetArchiveTAPAdapter()
    bad = dict(_request()); bad["measurement_protocol"] = {"provider_request": {
        "provider_id": "NASA-EXOPLANET-ARCHIVE", "table": "pscomppars",
        "columns": ["pl_name; DROP TABLE ps"], "limit": 1,
    }}
    bad["digest"] = digest_payload({k: v for k, v in bad.items() if k != "digest"})
    with pytest.raises(ValueError):
        adapter.build_query(bad)


def test_nasa_adapter_uses_builtin_astronomy_and_response_is_not_world(tmp_path, monkeypatch):
    srv, t = _server(_Provider)
    monkeypatch.setenv("PHI_STATE_DIR", str(tmp_path / "state"))
    try:
        endpoint = f"http://127.0.0.1:{srv.server_address[1]}/TAP/sync"
        adapter = NASAExoplanetArchiveTAPAdapter(endpoint=endpoint, allow_loopback_http=True)
        bus = MeasurementBusOwner(Path(__file__).resolve().parents[1])
        frozen = bus.freeze_request(_request(), adapter=adapter)
        assert frozen["domain_binding_kind"] == "BUILTIN_DOMAIN_REGISTRY"
        executed = bus.execute(frozen, adapter=adapter)
        assert executed["world_attested"] is False
        assert executed["status"] == "MEASUREMENT_RESPONSE_BOUND_NOT_WORLD_ATTESTED"
        assert executed["adapter_response"]["record_count"] == 1
    finally:
        srv.shutdown(); srv.server_close(); t.join(timeout=2)


def test_external_signer_refetch_and_world_binding(tmp_path, monkeypatch):
    srv, t = _server(_Provider)
    signer = None; signer_t = None
    monkeypatch.setenv("PHI_STATE_DIR", str(tmp_path / "state"))
    try:
        endpoint = f"http://127.0.0.1:{srv.server_address[1]}/TAP/sync"
        adapter = NASAExoplanetArchiveTAPAdapter(endpoint=endpoint, allow_loopback_http=True)
        root = Path(__file__).resolve().parents[1]
        bus = MeasurementBusOwner(root)
        executed = bus.execute(bus.freeze_request(_request(), adapter=adapter), adapter=adapter)
        private = Ed25519PrivateKey.generate(); trust_path = tmp_path / "trust.json"; _trust(private, trust_path)
        priv_b64 = base64.b64encode(private.private_bytes(serialization.Encoding.Raw, serialization.PrivateFormat.Raw, serialization.NoEncryption())).decode("ascii")
        cfg = AttestorConfig("k", "ARTIFACT", ARTIFACT_VERIFIER_OWNER_ID, priv_b64, None, ("127.0.0.1",), True, 1024 * 1024)
        signer = build_server("127.0.0.1", 0, cfg)
        signer_t = threading.Thread(target=signer.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True); signer_t.start()
        receipt = bus.request_external_world_artifact_attestation(
            executed, signer_endpoint=f"http://127.0.0.1:{signer.server_address[1]}/v1/sign",
            key_id="k", verifier_owner=ARTIFACT_VERIFIER_OWNER_ID, proposer_owner="TEST-CONSUMER",
            trust_store_path=trust_path, allow_loopback_http=True,
        )
        assert receipt["status"] == "EXTERNAL_WORLD_ATTESTATION_VERIFIED_AND_BOUND"
        assert IndependentArtifactVerifier.receipt_valid(receipt["artifact_receipt"], require_world_attestation=True, trust_store_path=trust_path)
    finally:
        if signer: signer.shutdown(); signer.server_close()
        if signer_t: signer_t.join(timeout=2)
        srv.shutdown(); srv.server_close(); t.join(timeout=2)


def test_external_signer_refetch_blocks_changed_provider_bytes(tmp_path, monkeypatch):
    original = _Provider.body
    srv, t = _server(_Provider)
    signer = None; signer_t = None
    monkeypatch.setenv("PHI_STATE_DIR", str(tmp_path / "state"))
    try:
        endpoint = f"http://127.0.0.1:{srv.server_address[1]}/TAP/sync"
        adapter = NASAExoplanetArchiveTAPAdapter(endpoint=endpoint, allow_loopback_http=True)
        root = Path(__file__).resolve().parents[1]; bus = MeasurementBusOwner(root)
        executed = bus.execute(bus.freeze_request(_request(), adapter=adapter), adapter=adapter)
        private = Ed25519PrivateKey.generate(); trust_path = tmp_path / "trust.json"; _trust(private, trust_path)
        priv_b64 = base64.b64encode(private.private_bytes(serialization.Encoding.Raw, serialization.PrivateFormat.Raw, serialization.NoEncryption())).decode("ascii")
        cfg = AttestorConfig("k", "ARTIFACT", ARTIFACT_VERIFIER_OWNER_ID, priv_b64, None, ("127.0.0.1",), True, 1024 * 1024)
        signer = build_server("127.0.0.1", 0, cfg)
        signer_t = threading.Thread(target=signer.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True); signer_t.start()
        _Provider.body = original.replace(b"2.5", b"2.6")
        with pytest.raises(Exception):
            bus.request_external_world_artifact_attestation(
                executed, signer_endpoint=f"http://127.0.0.1:{signer.server_address[1]}/v1/sign",
                key_id="k", verifier_owner=ARTIFACT_VERIFIER_OWNER_ID, proposer_owner="TEST-CONSUMER",
                trust_store_path=trust_path, allow_loopback_http=True,
            )
    finally:
        _Provider.body = original
        if signer: signer.shutdown(); signer.server_close()
        if signer_t: signer_t.join(timeout=2)
        srv.shutdown(); srv.server_close(); t.join(timeout=2)
