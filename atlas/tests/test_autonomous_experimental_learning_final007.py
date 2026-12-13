from __future__ import annotations

import base64
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from interfaces.world_attestor_service import AttestorConfig, build_server
from source.lawspace.discriminating_experiment_autopilot import DiscriminatingExperimentAutopilotOwner
from source.lawspace.measurement_adapters import NASAExoplanetArchiveTAPAdapter
from source.lawspace.schema import digest_payload
from source.lawspace.scientific_verification import ARTIFACT_VERIFIER_OWNER_ID, TRUST_STORE_SCHEMA, seal_trust_store_document


class _FakeKernel:
    def design(self, **kwargs):
        protocol = {
            "measurement_id": "M-FINAL007",
            "observable_id": "FINAL_TYPED_OBSERVATION",
            "experiment_id": "Q-FINAL007",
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
                "status": "DISCRIMINATING_EXPERIMENT_SELECTED",
                "digest": "s" * 64,
                "frontier_freeze_digest": "f" * 64,
                "selected_experiment": {"experiment_id": "Q-FINAL007"},
                "theory_promotion_allowed": False,
            },
            "attestation_bridge": {
                "status": "WORLD_ATTESTATION_PENDING_EXTERNAL_MEASUREMENT",
                "measurement_protocol": protocol,
            },
        }


def _revision_spec():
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


def _theory(digest_char: str):
    return {
        "digest": digest_char * 64,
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
    def log_message(self, fmt, *args): return
    def do_GET(self):
        raw = type(self).body
        self.send_response(200); self.send_header("Content-Type", "text/csv")
        self.send_header("Content-Length", str(len(raw))); self.end_headers(); self.wfile.write(raw)


def _server(handler):
    srv = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    t = threading.Thread(target=srv.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True); t.start()
    return srv, t


def _trust(private, path: Path):
    pub = base64.b64encode(private.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)).decode("ascii")
    doc = seal_trust_store_document({"schema": TRUST_STORE_SCHEMA, "keys": {"final007-world": {
        "public_key_b64": pub, "trust_tier": "WORLD", "roles": ["ARTIFACT"],
        "authorized_owners": [ARTIFACT_VERIFIER_OWNER_ID], "private_key_shipped": False,
        "external_service_required": True, "purpose": "FINAL007 QUALIFICATION CONTROL", "status": "ACTIVE",
    }}, "deployment_policy": {"world_private_keys_must_not_be_present_in_release": True}})
    path.write_text(json.dumps(doc), encoding="utf-8")


def test_final007_plans_provider_before_world_and_revises_research_representation(tmp_path, monkeypatch):
    provider, provider_t = _server(_Provider)
    signer = None; signer_t = None
    monkeypatch.setenv("PHI_STATE_DIR", str(tmp_path / "state"))
    try:
        endpoint = f"http://127.0.0.1:{provider.server_address[1]}/TAP/sync"
        adapter = NASAExoplanetArchiveTAPAdapter(endpoint=endpoint, allow_loopback_http=True)
        root = Path(__file__).resolve().parents[1]
        owner = DiscriminatingExperimentAutopilotOwner(root, kernel=_FakeKernel())
        planning = owner.design_and_plan(
            question="Which frozen theory survives the external observation?",
            candidate_theory=_theory("c"), baseline_theories=[_theory("b")],
            cost_budget=3.0, adapters=[adapter],
        )
        assert planning["status"] == "AUTONOMOUS_EXPERIMENT_PLAN_READY"
        assert planning["measurement_plan"]["world_result_observed"] is False
        assert planning["measurement_plan"]["selected"]["provider_id"] == "NASA-EXOPLANET-ARCHIVE"
        assert planning["claim_boundary"]["arbitrary_network_search_used"] is False

        private = Ed25519PrivateKey.generate(); trust_path = tmp_path / "trust.json"; _trust(private, trust_path)
        priv_b64 = base64.b64encode(private.private_bytes(serialization.Encoding.Raw, serialization.PrivateFormat.Raw, serialization.NoEncryption())).decode("ascii")
        cfg = AttestorConfig("final007-world", "ARTIFACT", ARTIFACT_VERIFIER_OWNER_ID, priv_b64, None, ("127.0.0.1",), True, 1024 * 1024)
        signer = build_server("127.0.0.1", 0, cfg)
        signer_t = threading.Thread(target=signer.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True); signer_t.start()

        cycle = owner.execute_world_learning_cycle(
            planning, adapter=adapter,
            signer_endpoint=f"http://127.0.0.1:{signer.server_address[1]}/v1/sign",
            key_id="final007-world", verifier_owner=ARTIFACT_VERIFIER_OWNER_ID,
            proposer_owner="FINAL007-QUAL-CONSUMER", trust_store_path=trust_path,
            allow_loopback_http=True,
        )
        assert cycle["status"] == "AUTONOMOUS_WORLD_CYCLE_REPRESENTATION_REVISED"
        revision = cycle["representation_revision"]
        assert revision["world_verification"]["scientific_candidate_allowed"] is True
        assert revision["research_region"]["research_local_axis_ids"] == ["sy_snum"]
        assert revision["claim_boundary"]["canonical_axis_registry_mutated"] is False
        assert cycle["claim_boundary"]["scientific_law_promoted"] is False
    finally:
        if signer: signer.shutdown(); signer.server_close()
        if signer_t: signer_t.join(timeout=2)
        provider.shutdown(); provider.server_close(); provider_t.join(timeout=2)


def test_final007_fails_closed_without_typed_measurement_requirements(tmp_path):
    owner = DiscriminatingExperimentAutopilotOwner(Path(__file__).resolve().parents[1], kernel=_FakeKernel())
    out = owner.design_and_plan(
        question="Q", candidate_theory={"digest": "c" * 64}, baseline_theories=[{"digest": "b" * 64}],
        cost_budget=1.0, adapters=[],
    )
    assert out["status"] == "MEASUREMENT_REQUIREMENTS_MISSING_FROM_FROZEN_THEORY"
    assert out["measurement_plan"] is None
