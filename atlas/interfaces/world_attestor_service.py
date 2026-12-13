#!/usr/bin/env python3
"""Reference external WORLD attestation service for Atlas FINAL-006.

This process is deliberately outside ``source/lawspace``.  It owns no research,
verification or promotion logic.  It receives a digest-bound signing request,
independently refetches an externally located artifact when configured to do so,
and signs only the canonical receipt digest with an Ed25519 private key supplied
through the process environment/secret manager.

No production WORLD private key belongs in the Atlas repository.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Mapping

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from source.lawspace.schema import digest_payload

SERVICE_SCHEMA = "phi-external-world-attestor-service/v1"
RESPONSE_SCHEMA = "phi-external-attestation-signature-response/v1"


def _sealed(payload: Mapping[str, Any]) -> dict[str, Any]:
    out = dict(payload)
    out.pop("digest", None)
    out["digest"] = digest_payload(out)
    return out


def _truthy(name: str, default: bool = False) -> bool:
    raw = os.environ.get(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class AttestorConfig:
    key_id: str
    role: str
    owner: str
    private_key_b64: str = field(repr=False)
    auth_token: str | None = field(repr=False)
    allowed_refetch_hosts: tuple[str, ...]
    require_refetch: bool
    maximum_refetch_bytes: int

    @classmethod
    def from_env(cls) -> "AttestorConfig":
        key_id = os.environ.get("PHI_WORLD_ATTESTOR_KEY_ID", "").strip()
        role = os.environ.get("PHI_WORLD_ATTESTOR_ROLE", "").strip().upper()
        owner = os.environ.get("PHI_WORLD_ATTESTOR_OWNER", "").strip()
        private_key_b64 = os.environ.get("PHI_WORLD_ATTESTOR_PRIVATE_KEY_B64", "").strip()
        auth_token = os.environ.get("PHI_WORLD_ATTESTOR_AUTH_TOKEN", "").strip() or None
        allowed = tuple(
            x.strip().lower()
            for x in os.environ.get(
                "PHI_WORLD_ATTESTOR_ALLOWED_REFETCH_HOSTS",
                "exoplanetarchive.ipac.caltech.edu",
            ).split(",")
            if x.strip()
        )
        require_refetch = _truthy("PHI_WORLD_ATTESTOR_REQUIRE_REFETCH", True)
        maximum = int(os.environ.get("PHI_WORLD_ATTESTOR_MAX_REFETCH_BYTES", str(8 * 1024 * 1024)))
        if not key_id or role not in {"SOURCE", "CLAIM", "ARTIFACT"} or not owner or not private_key_b64:
            raise ValueError("WORLD attestor requires key id, SOURCE/CLAIM/ARTIFACT role, owner and private key env")
        try:
            raw = base64.b64decode(private_key_b64, validate=True)
            Ed25519PrivateKey.from_private_bytes(raw)
        except Exception as exc:
            raise ValueError("PHI_WORLD_ATTESTOR_PRIVATE_KEY_B64 must be raw 32-byte Ed25519 seed in base64") from exc
        if len(raw) != 32:
            raise ValueError("WORLD attestor private key seed must be 32 bytes")
        if maximum < 1024:
            raise ValueError("PHI_WORLD_ATTESTOR_MAX_REFETCH_BYTES too small")
        return cls(key_id, role, owner, private_key_b64, auth_token, allowed, require_refetch, maximum)

    def private_key(self) -> Ed25519PrivateKey:
        return Ed25519PrivateKey.from_private_bytes(base64.b64decode(self.private_key_b64, validate=True))

    def contract(self) -> Mapping[str, Any]:
        payload = {
            "schema": SERVICE_SCHEMA,
            "service_role": self.role,
            "key_id": self.key_id,
            "attestation_owner": self.owner,
            "private_key_source": "EXTERNAL_ENVIRONMENT_OR_SECRET_MANAGER",
            "private_key_exported_to_atlas": False,
            "require_independent_refetch": self.require_refetch,
            "allowed_refetch_hosts": list(self.allowed_refetch_hosts),
            "claim_boundary": {
                "service_is_scientific_promotion_owner": False,
                "signature_is_natural_law": False,
                "signature_authenticates_attestor": True,
            },
        }
        return _sealed(payload)


def _validate_signing_request(signing_request: Mapping[str, Any], config: AttestorConfig) -> None:
    req = dict(signing_request)
    embedded = str(req.pop("digest", ""))
    if signing_request.get("schema") != "phi-external-attestation-signing-request/v1":
        raise ValueError("unsupported signing request schema")
    if not embedded or embedded != digest_payload(req):
        raise ValueError("signing request digest mismatch")
    if str(signing_request.get("key_id", "")) != config.key_id:
        raise PermissionError("key id not owned by this attestor")
    if str(signing_request.get("role", "")).upper() != config.role:
        raise PermissionError("attestation role not owned by this attestor")
    if str(signing_request.get("attestation_owner", "")) != config.owner:
        raise PermissionError("attestation owner mismatch")
    message = str(signing_request.get("signing_message_ascii", ""))
    digest_key = str(signing_request.get("digest_key", ""))
    receipt = dict(signing_request.get("unsigned_receipt") or {})
    if not message or message != str(receipt.get(digest_key, "")):
        raise ValueError("signing message is not bound to unsigned receipt digest")
    # The signer is an independent verifier, not a signing oracle for arbitrary
    # attacker-supplied hashes.  Recompute the canonical *receipt* digest, not
    # merely the outer transport envelope digest.
    roles = {
        "SOURCE": ("source_verification_digest", "phi-source-verification-receipt/v8.0"),
        "CLAIM": ("claim_verification_digest", "phi-claim-verification-receipt/v8.0"),
        "ARTIFACT": ("artifact_verification_digest", "phi-artifact-verification-receipt/v8.0"),
    }
    expected_key, expected_schema = roles[config.role]
    if digest_key != expected_key or receipt.get("schema") != expected_schema:
        raise PermissionError("receipt role/digest schema does not match WORLD key")
    if (receipt.get("attestation_key_id") != config.key_id
            or receipt.get("attestation_owner") != config.owner
            or receipt.get("attestation_signature")):
        raise PermissionError("receipt attestor identity or unsigned state is inconsistent")
    body = {k: v for k, v in receipt.items()
            if k not in {digest_key, "attestation_signature"}}
    if digest_payload(body) != message:
        raise PermissionError("unsigned receipt content digest mismatch")


def _refetch_artifact(signing_request: Mapping[str, Any], config: AttestorConfig) -> Mapping[str, Any]:
    if config.role != "ARTIFACT" or not config.require_refetch:
        return {
            "performed": False,
            "reason": "REFETCH_NOT_REQUIRED_FOR_CONFIGURED_ROLE",
        }
    receipt = dict(signing_request.get("unsigned_receipt") or {})
    locator = str(receipt.get("external_locator", "")).strip()
    expected = str(receipt.get("content_digest", "")).strip().lower()
    if not locator or len(expected) != 64:
        raise PermissionError("ARTIFACT WORLD attestation requires external_locator and content_digest")
    parsed = urllib.parse.urlparse(locator)
    host = (parsed.hostname or "").lower()
    if parsed.scheme not in {"https", "http"} or not host:
        raise PermissionError("artifact locator must be HTTP(S)")
    loopback = host in {"127.0.0.1", "localhost", "::1"}
    if parsed.scheme != "https" and not loopback:
        raise PermissionError("non-loopback WORLD artifact locator must use HTTPS")
    if host not in set(config.allowed_refetch_hosts):
        raise PermissionError(f"artifact locator host is not allow-listed: {host}")
    request = urllib.request.Request(locator, headers={"User-Agent": "Atlas-External-WORLD-Attestor/1.0"})
    # Reject redirects *before* following them: checking the final URL after
    # urlopen() is too late and can cause a pre-validation SSRF fetch.
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, request, fp, code, msg, headers, newurl):
            raise PermissionError("WORLD artifact refetch redirects are forbidden")

    opener = urllib.request.build_opener(NoRedirect())
    with opener.open(request, timeout=30.0) as response:
        final_url = str(response.geturl())
        final_host = (urllib.parse.urlparse(final_url).hostname or "").lower()
        if final_host not in set(config.allowed_refetch_hosts):
            raise PermissionError("artifact refetch redirected outside allow-list")
        chunks: list[bytes] = []
        size = 0
        while True:
            block = response.read(min(1024 * 1024, config.maximum_refetch_bytes + 1))
            if not block:
                break
            size += len(block)
            if size > config.maximum_refetch_bytes:
                raise PermissionError("artifact refetch exceeds configured size limit")
            chunks.append(block)
        raw = b"".join(chunks)
    actual = hashlib.sha256(raw).hexdigest()
    if actual != expected:
        raise PermissionError("independent refetch digest does not match unsigned artifact receipt")
    return {
        "performed": True,
        "locator": locator,
        "final_url": final_url,
        "size_bytes": len(raw),
        "content_digest": actual,
        "retrieved_at": datetime.now(timezone.utc).isoformat(),
        "digest_match": True,
    }


def sign_request(signing_request: Mapping[str, Any], config: AttestorConfig) -> Mapping[str, Any]:
    _validate_signing_request(signing_request, config)
    validation = _refetch_artifact(signing_request, config)
    message = str(signing_request["signing_message_ascii"]).encode("ascii")
    signature = config.private_key().sign(message)
    payload = {
        "schema": RESPONSE_SCHEMA,
        "signing_request_digest": signing_request.get("digest"),
        "key_id": config.key_id,
        "role": config.role,
        "attestation_owner": config.owner,
        "signature_b64": base64.b64encode(signature).decode("ascii"),
        "independent_validation": validation,
        "claim_boundary": {
            "private_key_returned": False,
            "signature_establishes_natural_law": False,
            "atlas_must_verify_signature_against_public_trust_store": True,
        },
    }
    return _sealed(payload)


def build_server(host: str, port: int, config: AttestorConfig) -> ThreadingHTTPServer:
    if host not in {"127.0.0.1", "localhost", "::1"} and not config.auth_token:
        raise PermissionError("non-loopback reference signer requires PHI_WORLD_ATTESTOR_AUTH_TOKEN")

    class Handler(BaseHTTPRequestHandler):
        server_version = "AtlasWorldAttestor/1.0"

        def _send(self, code: int, payload: Mapping[str, Any]) -> None:
            raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def log_message(self, fmt: str, *args: Any) -> None:
            return

        def do_GET(self) -> None:  # noqa: N802
            if self.path == "/healthz":
                self._send(200, config.contract())
            else:
                self._send(404, {"status": "NOT_FOUND"})

        def do_POST(self) -> None:  # noqa: N802
            if self.path != "/v1/sign":
                self._send(404, {"status": "NOT_FOUND"})
                return
            if config.auth_token:
                if self.headers.get("Authorization", "") != "Bearer " + config.auth_token:
                    self._send(401, {"status": "UNAUTHORIZED"})
                    return
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if length <= 0 or length > 2 * 1024 * 1024:
                    raise ValueError("invalid request size")
                doc = json.loads(self.rfile.read(length).decode("utf-8"))
                signing_request = doc.get("signing_request") if isinstance(doc, Mapping) else None
                if not isinstance(signing_request, Mapping):
                    raise ValueError("signing_request object required")
                self._send(200, sign_request(signing_request, config))
            except PermissionError as exc:
                self._send(403, {"status": "BLOCKED", "error": str(exc)[:500]})
            except Exception as exc:
                self._send(400, {"status": "REJECTED", "error": str(exc)[:500]})

    return ThreadingHTTPServer((host, int(port)), Handler)


def main() -> None:
    parser = argparse.ArgumentParser(description="Reference external WORLD attestation signer")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8787)
    args = parser.parse_args()
    config = AttestorConfig.from_env()
    server = build_server(args.host, args.port, config)
    print(json.dumps({
        "status": "WORLD_ATTESTOR_REFERENCE_SERVICE_READY",
        "host": server.server_address[0],
        "port": server.server_address[1],
        "contract": config.contract(),
    }, ensure_ascii=False), flush=True)
    server.serve_forever(poll_interval=0.2)


if __name__ == "__main__":
    main()
