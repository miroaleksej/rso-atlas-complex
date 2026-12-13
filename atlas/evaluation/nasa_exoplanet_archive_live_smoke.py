"""Optional live-network smoke for the first FINAL-006 external data provider.

This is deliberately NOT a release gate.  It contacts the public NASA Exoplanet
Archive TAP endpoint, freezes one bounded read-only request and verifies exact
response/request/content binding.  A successful fetch remains NOT_WORLD_ATTESTED
until a separately operated WORLD signer independently refetches and signs it.
"""
from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any, Mapping

from source.lawspace.measurement_adapters import MeasurementBusOwner, NASAExoplanetArchiveTAPAdapter
from source.lawspace.schema import digest_payload


def _request() -> Mapping[str, Any]:
    row = {
        "schema": "phi-measurement-request/v1",
        "request_id": "MR-NASA-EXOPLANET-ARCHIVE-LIVE-SMOKE",
        "measurement_protocol": {"provider_request": {
            "provider_id": "NASA-EXOPLANET-ARCHIVE",
            "table": "pscomppars",
            "columns": ["pl_name", "hostname", "pl_orbper", "pl_rade", "st_mass"],
            "filters": [{"column": "pl_orbper", "op": ">", "value": 0}],
            "order_by": {"column": "pl_name", "direction": "ASC"},
            "limit": 3,
        }},
        "frontier_freeze_digest": "LIVE-SMOKE-NETWORK-ONLY",
        "selection_digest": "LIVE-SMOKE-NETWORK-ONLY",
        "candidate_theory_digest": "LIVE-SMOKE-NOT-A-SCIENTIFIC-CANDIDATE",
        "baseline_theory_digests": [],
        "question": "NASA Exoplanet Archive live provider connectivity/content-binding smoke",
        "status": "MEASUREMENT_REQUEST_READY",
        "world_result_observed": False,
        "theory_promotion_allowed": False,
        "canonical_registry_mutation_allowed": False,
    }
    return {**row, "digest": digest_payload(row)}


def run_live_smoke(root: str | Path | None = None) -> Mapping[str, Any]:
    root = Path(root or Path(__file__).resolve().parents[1])
    old_state = os.environ.get("PHI_STATE_DIR")
    try:
        with tempfile.TemporaryDirectory() as state_dir:
            os.environ["PHI_STATE_DIR"] = state_dir
            adapter = NASAExoplanetArchiveTAPAdapter(timeout_seconds=20.0, maximum_size_bytes=2 * 1024 * 1024, maximum_rows=10)
            bus = MeasurementBusOwner(root)
            frozen = bus.freeze_request(_request(), adapter=adapter)
            try:
                executed = bus.execute(frozen, adapter=adapter)
            except Exception as exc:
                payload = {
                    "schema": "phi-nasa-exoplanet-archive-live-smoke/v1",
                    "status": "LIVE_PROVIDER_FETCH_UNAVAILABLE",
                    "provider_endpoint": adapter.default_endpoint,
                    "error_type": type(exc).__name__,
                    "error": str(exc)[:1000],
                    "release_gate": False,
                    "world_attested": False,
                    "claim_boundary": {
                        "network_unavailability_is_scientific_falsification": False,
                        "live_https_fetch_is_world_attestation": False,
                        "live_smoke_is_release_qualification": False,
                    },
                }
                payload["digest"] = digest_payload(payload)
                return payload
            response = dict(executed.get("adapter_response") or {})
            payload = {
                "schema": "phi-nasa-exoplanet-archive-live-smoke/v1",
                "status": "LIVE_PROVIDER_FETCH_PASS_NOT_WORLD_ATTESTED",
                "provider_endpoint": adapter.default_endpoint,
                "query_url": response.get("external_locator"),
                "provider_request_digest": response.get("provider_request_digest"),
                "artifact_id": response.get("artifact_id"),
                "artifact_content_digest": response.get("artifact_content_digest"),
                "record_count": response.get("record_count"),
                "columns": response.get("columns"),
                "release_gate": False,
                "world_attested": False,
                "claim_boundary": {
                    "live_https_fetch_is_world_attestation": False,
                    "content_digest_is_source_authentication": False,
                    "independent_world_attestor_still_required": True,
                    "scientific_law_promoted": False,
                },
            }
            payload["digest"] = digest_payload(payload)
            return payload
    finally:
        if old_state is None:
            os.environ.pop("PHI_STATE_DIR", None)
        else:
            os.environ["PHI_STATE_DIR"] = old_state


if __name__ == "__main__":
    result = run_live_smoke()
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    if result["status"] != "LIVE_PROVIDER_FETCH_PASS_NOT_WORLD_ATTESTED":
        raise SystemExit(2)
