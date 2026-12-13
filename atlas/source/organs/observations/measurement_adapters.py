"""Small explicit adapters; scientific selection and adjudication live elsewhere."""
from __future__ import annotations

import csv
import datetime as _dt
import hashlib
import io
import json
import re
import urllib.parse
import urllib.request
from copy import deepcopy
from pathlib import Path
from typing import Any, Mapping, Protocol

from source.organs.foundation.schema import digest_payload
from source.organs.foundation.domain_plugins import ScienceDomainPluginRegistry
from source.organs.foundation.domains import DOMAIN_REGISTRIES
from source.organs.foundation.runtime import LawSpaceRuntime
from source.organs.verification.scientific_verification import (
    ARTIFACT_VERIFIER_OWNER_ID,
    ExternalWorldAttestationClient,
    IndependentArtifactVerifier,
    ScientificVerifierTrustProvisioningOwner,
)
from source.organs.foundation.execution_policy import load_execution_policy, require_action


class LocalEvidenceArchive:
    """Replay existing bytes, never describe a local copy as a new acquisition."""
    adapter_id = "LOCAL-EVIDENCE-ARCHIVE/1"
    source_class = "OBSERVATIONAL_ARCHIVE"

    def __init__(self, root, source_id):
        self.root = Path(root).resolve()
        self.source_id = source_id
        self.configuration = {"archive_identity": source_id}

    def _path(self, request):
        path = (self.root / request["path"]).resolve()
        if self.root not in path.parents:
            raise ValueError("archive path escapes declared root")
        return path

    def preflight(self, contract):
        if contract["evidence_mode"] == "PROSPECTIVE_REQUEST":
            raise ValueError("existing local archive requires retrospective evidence mode")
        for sample in contract["samples"]:
            self._path(sample["request"])
            if not sample.get("expected_sha256"):
                raise ValueError("local replay requires frozen SHA-256")
        return []

    def acquire(self, request, *, idempotency_key=None):
        return self._path(request).read_bytes()


class TabularJSONMeasurement:
    """Typed column projection, not fitting; useful for any tabular domain.

    Cases declare observation_column and feature_columns, plus explicit unit
    labels. Unit conversion belongs in a different, explicitly bound adapter.
    """
    adapter_id = "TABULAR-JSON-MEASUREMENT/1"

    def preflight(self, contract):
        for case in contract["cases"]:
            features = case["feature_columns"]
            required = {f for form in contract["forms"] if form["case_id"] == case["case_id"] for f in form["feature_ids"]}
            if not required <= set(features):
                raise ValueError("missing feature column mapping")
            if case["observation_column"] in features.values():
                raise ValueError("observed target cannot be a predictor")
            columns = {case["observation_column"], *features.values()}
            if any(not case["units"].get(x) for x in columns):
                raise ValueError("explicit column units required")
        return []

    def measure(self, evidence, cases):
        data = json.loads(evidence)
        result = {}
        for case in cases:
            columns = {case["observation_column"], *case["feature_columns"].values()}
            if any(data["units"][x] != case["units"][x] for x in columns):
                raise ValueError("measurement unit mismatch")
            result[case["case_id"]] = {
                "observed": data["columns"][case["observation_column"]],
                "features": {key: data["columns"][column] for key, column in case["feature_columns"].items()}}
        return result


MEASUREMENT_ADAPTER_CONTRACT_SCHEMA = "phi-measurement-adapter-contract/v1"
MEASUREMENT_BUS_SCHEMA = "phi-measurement-bus/v1"
MEASUREMENT_BUS_OWNER = "MEASUREMENT-BUS/1.0.0"


def _sealed(payload: Mapping[str, Any]) -> dict[str, Any]:
    out = deepcopy(dict(payload))
    out.pop("digest", None)
    out["digest"] = digest_payload(out)
    return out


def _sha256_hex(value: Any) -> bool:
    return bool(re.fullmatch(r"[0-9a-f]{64}", str(value or "").strip().lower()))


class MeasurementExecutionAdapter(Protocol):
    def contract(self) -> Mapping[str, Any]: ...
    def execute(self, request: Mapping[str, Any]) -> Mapping[str, Any]: ...
    # Optional FINAL-007 capability.  Autonomous planning calls this only when
    # the contract explicitly declares support; adapters remain responsible for
    # compiling a typed intent into their own bounded provider protocol.
    def compile_measurement_intent(self, request: Mapping[str, Any]) -> Mapping[str, Any]: ...


class NASAExoplanetArchiveTAPAdapter:
    """Read-only NASA Exoplanet Archive TAP adapter.

    The adapter retrieves exact CSV bytes from the public NASA Exoplanet Archive
    TAP service.  It performs no fit, no claim adjudication and no attestation.
    A successful HTTPS response therefore remains ``NOT_WORLD_ATTESTED`` until
    an independent WORLD verifier refetches/signs the content-addressed receipt.
    """

    adapter_id = "NASA-EXOPLANET-ARCHIVE-TAP/1.0.0"
    provider_id = "NASA-EXOPLANET-ARCHIVE"
    domain_id = "astronomy"
    default_endpoint = "https://exoplanetarchive.ipac.caltech.edu/TAP/sync"
    allowed_tables = {"ps", "pscomppars"}
    allowed_operators = {"=", "!=", "<", "<=", ">", ">=", "IS NULL", "IS NOT NULL"}
    _identifier = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")

    def __init__(
        self,
        *,
        endpoint: str | None = None,
        timeout_seconds: float = 30.0,
        maximum_size_bytes: int = 8 * 1024 * 1024,
        maximum_rows: int = 5000,
        allow_loopback_http: bool = False,
    ) -> None:
        self.endpoint = str(endpoint or self.default_endpoint)
        self.timeout_seconds = float(timeout_seconds)
        self.maximum_size_bytes = int(maximum_size_bytes)
        self.maximum_rows = int(maximum_rows)
        self.allow_loopback_http = bool(allow_loopback_http)
        if self.timeout_seconds <= 0 or self.maximum_size_bytes < 1024 or self.maximum_rows < 1:
            raise ValueError("invalid NASA TAP adapter limits")
        self._validate_endpoint(self.endpoint)

    def _validate_endpoint(self, url: str) -> None:
        parsed = urllib.parse.urlparse(str(url))
        host = (parsed.hostname or "").lower()
        loopback = host in {"127.0.0.1", "localhost", "::1"}
        if parsed.scheme == "https" and host == "exoplanetarchive.ipac.caltech.edu":
            return
        if self.allow_loopback_http and parsed.scheme == "http" and loopback:
            return
        raise ValueError("NASA TAP endpoint must be official HTTPS; loopback HTTP is qualification-only")

    @classmethod
    def _column(cls, value: Any) -> str:
        text = str(value or "").strip()
        if not cls._identifier.fullmatch(text):
            raise ValueError(f"invalid TAP identifier: {text!r}")
        return text

    @staticmethod
    def _literal(value: Any) -> str:
        if value is None:
            return "NULL"
        if isinstance(value, bool):
            return "1" if value else "0"
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            if isinstance(value, float) and (value != value or value in (float("inf"), float("-inf"))):
                raise ValueError("non-finite TAP literal")
            return repr(value)
        return "'" + str(value).replace("'", "''") + "'"

    def _provider_request(self, request: Mapping[str, Any]) -> Mapping[str, Any]:
        protocol = dict(request.get("measurement_protocol") or {})
        provider = protocol.get("provider_request")
        if not isinstance(provider, Mapping):
            raise ValueError("measurement_protocol.provider_request is required for NASA TAP adapter")
        provider = dict(provider)
        declared_provider = str(provider.get("provider_id", self.provider_id)).strip()
        if declared_provider != self.provider_id:
            raise ValueError("provider_id does not match NASA Exoplanet Archive adapter")
        return provider

    def build_query(self, request: Mapping[str, Any]) -> Mapping[str, Any]:
        provider = dict(self._provider_request(request))
        table = str(provider.get("table", "pscomppars")).strip().lower()
        if table not in self.allowed_tables:
            raise ValueError(f"unsupported NASA TAP table: {table!r}")
        raw_columns = list(provider.get("columns") or ())
        if not raw_columns:
            raise ValueError("NASA TAP provider_request.columns must be non-empty")
        columns = [self._column(x) for x in raw_columns]
        if len(columns) != len(set(columns)):
            raise ValueError("duplicate NASA TAP columns")
        if len(columns) > 64:
            raise ValueError("too many NASA TAP columns")
        limit = int(provider.get("limit", min(256, self.maximum_rows)))
        if limit < 1 or limit > self.maximum_rows:
            raise ValueError("NASA TAP limit outside adapter bound")
        clauses: list[str] = []
        filters = list(provider.get("filters") or ())
        if len(filters) > 32:
            raise ValueError("too many NASA TAP filters")
        for f0 in filters:
            if not isinstance(f0, Mapping):
                raise ValueError("NASA TAP filters must be objects")
            f = dict(f0)
            col = self._column(f.get("column"))
            op = str(f.get("op", "=")).strip().upper()
            if op not in self.allowed_operators:
                raise ValueError(f"unsupported NASA TAP operator: {op!r}")
            if op in {"IS NULL", "IS NOT NULL"}:
                clauses.append(f"{col} {op}")
            else:
                clauses.append(f"{col} {op} {self._literal(f.get('value'))}")
        if table == "ps" and provider.get("default_flag_only") is True:
            clauses.append("default_flag = 1")
        order_by = provider.get("order_by")
        order_sql = ""
        if order_by:
            if not isinstance(order_by, Mapping):
                raise ValueError("order_by must be an object")
            order_col = self._column(order_by.get("column"))
            direction = str(order_by.get("direction", "ASC")).upper()
            if direction not in {"ASC", "DESC"}:
                raise ValueError("order_by.direction must be ASC or DESC")
            order_sql = f" ORDER BY {order_col} {direction}"
        adql = f"SELECT TOP {limit} {','.join(columns)} FROM {table}"
        if clauses:
            adql += " WHERE " + " AND ".join(clauses)
        adql += order_sql
        query_url = self.endpoint + "?" + urllib.parse.urlencode({"query": adql, "format": "csv"})
        provider_core = {
            "provider_id": self.provider_id,
            "table": table,
            "columns": columns,
            "filters": filters,
            "limit": limit,
            "default_flag_only": bool(provider.get("default_flag_only", False)),
            "order_by": dict(order_by) if isinstance(order_by, Mapping) else None,
            "adql": adql,
            "query_url": query_url,
        }
        return {**provider_core, "digest": digest_payload(provider_core)}

    def compile_measurement_intent(self, request: Mapping[str, Any]) -> Mapping[str, Any]:
        """Compile a typed astronomy intent into bounded TAP fields.

        The planner never emits raw ADQL.  Theory/domain semantics must already
        name the observables/context required for discrimination; this adapter
        only lowers that frozen intent to its allow-listed TAP grammar.
        """
        protocol = dict(request.get("measurement_protocol") or {})
        intent0 = protocol.get("measurement_intent")
        if not isinstance(intent0, Mapping):
            raise ValueError("measurement_protocol.measurement_intent required for autonomous planning")
        intent = dict(intent0)
        if str(intent.get("domain_id", "")).strip() != self.domain_id:
            raise ValueError("measurement intent domain is not astronomy")
        if str(intent.get("protocol_kind", "")).upper() != "TABULAR_ARCHIVE_QUERY":
            raise ValueError("NASA adapter requires TABULAR_ARCHIVE_QUERY intent")
        observables = [self._column(x) for x in list(intent.get("observable_fields") or ())]
        contexts = [self._column(x) for x in list(intent.get("context_fields") or ())]
        entities = [self._column(x) for x in list(intent.get("entity_fields") or ())]
        if not observables:
            raise ValueError("autonomous NASA intent requires observable_fields")
        columns = list(dict.fromkeys([*entities, *contexts, *observables]))
        table = str(intent.get("table_preference", "pscomppars")).strip().lower()
        if table not in self.allowed_tables:
            raise ValueError("measurement intent table_preference unsupported by NASA adapter")
        row_limit = int(intent.get("row_limit", min(256, self.maximum_rows)))
        if row_limit < 1 or row_limit > self.maximum_rows:
            raise ValueError("measurement intent row_limit outside adapter bound")
        provider_request = {
            "provider_id": self.provider_id,
            "table": table,
            "columns": columns,
            "filters": [dict(x) for x in list(intent.get("filters") or ())],
            "limit": row_limit,
            "default_flag_only": bool(intent.get("default_flag_only", table == "ps")),
            "order_by": dict(intent.get("order_by")) if isinstance(intent.get("order_by"), Mapping) else None,
        }
        lowered_protocol = dict(protocol)
        lowered_protocol["provider_request"] = provider_request
        lowered_protocol["provider_selection"] = {
            "adapter_id": self.adapter_id,
            "provider_id": self.provider_id,
            "selection_basis": "TYPED_INTENT_CAPABILITY_MATCH",
            "abstract_request_digest": request.get("digest"),
        }
        core = {k: v for k, v in dict(request).items() if k not in {"digest", "request_id"}}
        core["measurement_protocol"] = lowered_protocol
        core["status"] = "MEASUREMENT_REQUEST_READY"
        core["world_result_observed"] = False
        core["theory_promotion_allowed"] = False
        core["canonical_registry_mutation_allowed"] = False
        request_id = "MR-" + digest_payload(core)[:24].upper()
        compiled = {**core, "request_id": request_id}
        compiled["digest"] = digest_payload(compiled)
        # Force the bounded query builder to validate the compiled protocol now,
        # before provider selection is frozen.
        query = self.build_query(compiled)
        return _sealed({
            "schema": "phi-compiled-measurement-protocol/v1",
            "status": "MEASUREMENT_PROTOCOL_COMPILED",
            "adapter_id": self.adapter_id,
            "provider_id": self.provider_id,
            "abstract_request_digest": request.get("digest"),
            "measurement_intent_digest": digest_payload(intent),
            "compiled_request": compiled,
            "provider_request_digest": query.get("digest"),
            "representation_revision_spec": dict(intent.get("representation_revision") or {}),
            "claim_boundary": {
                "provider_selected_before_world_result": True,
                "raw_network_query_invented_outside_adapter": False,
                "compiled_protocol_is_world_evidence": False,
                "scientific_law_promoted": False,
            },
        })

    def contract(self) -> Mapping[str, Any]:
        payload = {
            "schema": MEASUREMENT_ADAPTER_CONTRACT_SCHEMA,
            "adapter_id": self.adapter_id,
            "domain_id": self.domain_id,
            "execution_mode": "LIVE_EXTERNAL_SCIENTIFIC_DATA_PROVIDER",
            "provider_id": self.provider_id,
            "provider_endpoint": self.endpoint,
            "provider_protocol": "IVOA_TAP_SYNC_ADQL_CSV",
            "supported_tables": sorted(self.allowed_tables),
            "maximum_rows": self.maximum_rows,
            "maximum_size_bytes": self.maximum_size_bytes,
            "autonomous_planning": {
                "supported": True,
                "protocol_kinds": ["TABULAR_ARCHIVE_QUERY"],
                "requires_typed_measurement_intent": True,
                "raw_provider_query_generation_allowed": False,
                "external_world_attestation_compatible": True,
                "planning_priority": 100,
            },
            "claim_boundary": {
                "adapter_response_is_world_evidence": False,
                "adapter_may_promote_scientific_law": False,
                "canonical_registry_mutation_allowed": False,
                "world_private_key_handling_allowed": False,
            },
        }
        return _sealed(payload)

    def execute(self, request: Mapping[str, Any]) -> Mapping[str, Any]:
        query = dict(self.build_query(request))
        req = urllib.request.Request(
            query["query_url"],
            headers={"User-Agent": "Atlas/0.15.29 FINAL-006 NASA-Exoplanet-TAP"},
        )
        with urllib.request.urlopen(req, timeout=self.timeout_seconds) as response:
            final_url = str(response.geturl())
            self._validate_endpoint(final_url.split("?", 1)[0])
            declared = response.headers.get("Content-Length")
            if declared and int(declared) > self.maximum_size_bytes:
                raise ValueError("NASA TAP response exceeds declared maximum size")
            chunks: list[bytes] = []
            size = 0
            while True:
                block = response.read(min(1024 * 1024, self.maximum_size_bytes + 1))
                if not block:
                    break
                size += len(block)
                if size > self.maximum_size_bytes:
                    raise ValueError("NASA TAP response exceeds maximum size")
                chunks.append(block)
            raw = b"".join(chunks)
            media_type = str(response.headers.get_content_type() or "text/csv")
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise ValueError("NASA TAP CSV is not UTF-8") from exc
        reader = csv.DictReader(io.StringIO(text))
        header = list(reader.fieldnames or ())
        missing = sorted(set(query["columns"]) - set(header))
        if missing:
            raise ValueError(f"NASA TAP response missing requested columns: {missing}")
        rows = [dict(row) for row in reader]
        if len(rows) > int(query["limit"]):
            raise ValueError("NASA TAP response exceeded frozen row limit")
        content_digest = hashlib.sha256(raw).hexdigest()
        retrieved_at = _dt.datetime.now(_dt.timezone.utc).isoformat()
        artifact_id = "NASA-EXOPLANET-TAP-" + digest_payload({
            "request_digest": request.get("digest"),
            "provider_request_digest": query["digest"],
            "content_digest": content_digest,
        })[:24].upper()
        return {
            "request_digest": request.get("digest"),
            "artifact_id": artifact_id,
            "artifact_class": "LOCAL_SNAPSHOT",
            "artifact_content_digest": content_digest,
            "producer_owner": self.adapter_id,
            "provenance": "LIVE_EXTERNAL_PROVIDER:NASA_EXOPLANET_ARCHIVE_TAP",
            "provider_id": self.provider_id,
            "provider_request_digest": query["digest"],
            "external_locator": query["query_url"],
            "retrieval_method": "LIVE_EXTERNAL_RESOLUTION",
            "retrieved_at": retrieved_at,
            "media_type": media_type,
            "table": query["table"],
            "columns": header,
            "record_count": len(rows),
            "measurement": {"columns": header, "rows": rows},
            "claim_boundary": {
                "https_transport_is_world_attestation": False,
                "content_digest_is_authentication": False,
                "requires_independent_world_attestor": True,
            },
        }


class MeasurementBusOwner:
    """Freeze -> execute -> bind external attestation without claiming truth.

    The bus is a transport/provenance owner. An adapter response digest proves
    integrity and exact request binding only. WORLD status appears only after an
    independently signed artifact receipt passes ScientificVerificationCore's
    existing trust model.
    """

    owner_id = MEASUREMENT_BUS_OWNER

    def __init__(self, root: str | Path) -> None:
        self.root = Path(root)
        self.runtime = object.__new__(LawSpaceRuntime)
        self.runtime.root = self.root

    def _state_path(self) -> Path:
        return self.runtime.external_state_path("measurement_bus")

    @staticmethod
    def builtin_adapters() -> tuple[MeasurementExecutionAdapter, ...]:
        """Return shipped adapter capabilities without performing network I/O."""
        return (NASAExoplanetArchiveTAPAdapter(),)

    def adapter_catalog(self, adapters: tuple[MeasurementExecutionAdapter, ...] | list[MeasurementExecutionAdapter] | None = None) -> Mapping[str, Any]:
        rows = []
        for adapter in tuple(adapters) if adapters is not None else self.builtin_adapters():
            contract = dict(self._adapter_contract(adapter))
            planning = dict(contract.get("autonomous_planning") or {})
            rows.append({
                "adapter_id": contract.get("adapter_id"), "domain_id": contract.get("domain_id"),
                "provider_id": contract.get("provider_id"), "execution_mode": contract.get("execution_mode"),
                "autonomous_planning": planning, "contract_digest": contract.get("digest"),
            })
        return _sealed({
            "schema": "phi-measurement-adapter-catalog/v1", "owner_id": self.owner_id,
            "status": "MEASUREMENT_ADAPTER_CATALOG_READY", "adapters": rows,
            "adapter_count": len(rows), "network_io_performed": False,
        })

    @staticmethod
    def _adapter_contract(adapter: MeasurementExecutionAdapter) -> Mapping[str, Any]:
        if not callable(getattr(adapter, "contract", None)) or not callable(getattr(adapter, "execute", None)):
            raise TypeError("measurement adapter must implement contract() and execute()")
        contract = dict(adapter.contract())
        embedded = str(contract.get("digest", ""))
        core = {k: v for k, v in contract.items() if k != "digest"}
        boundary = dict(contract.get("claim_boundary", {}) or {})
        gates = {
            "SCHEMA_CURRENT": contract.get("schema") == MEASUREMENT_ADAPTER_CONTRACT_SCHEMA,
            "DIGEST_VALID": bool(embedded) and embedded == digest_payload(core),
            "ADAPTER_ID_DECLARED": bool(str(contract.get("adapter_id", "")).strip()),
            "DOMAIN_ID_DECLARED": bool(str(contract.get("domain_id", "")).strip()),
            "RESPONSE_NOT_WORLD_EVIDENCE": boundary.get("adapter_response_is_world_evidence") is False,
            "NO_SCIENTIFIC_PROMOTION": boundary.get("adapter_may_promote_scientific_law") is False,
            "NO_CANONICAL_MUTATION": boundary.get("canonical_registry_mutation_allowed") is False,
            "NO_WORLD_PRIVATE_KEY_HANDLING": boundary.get("world_private_key_handling_allowed") is False,
        }
        if not all(gates.values()):
            raise ValueError(f"invalid measurement adapter contract: {gates}")
        return contract

    def contract(self) -> Mapping[str, Any]:
        payload = {
            "schema": MEASUREMENT_BUS_SCHEMA,
            "owner_id": self.owner_id,
            "pipeline": ["MEASUREMENT_INTENT", "PROTOCOL_COMPILE", "PROVIDER_SELECT", "MEASUREMENT_REQUEST", "FREEZE", "ADAPTER_EXECUTE", "RESPONSE_BIND", "EXTERNAL_ATTESTATION_BIND", "REPRESENTATION_REVISION_HANDOFF"],
            "mutable_state_location": "LawSpaceRuntime.external_state_path('measurement_bus')",
            "adapter_contract_schema": MEASUREMENT_ADAPTER_CONTRACT_SCHEMA,
            "claim_boundary": {
                "request_freeze_is_world_observation": False,
                "adapter_execution_is_world_attestation": False,
                "response_digest_is_world_attestation": False,
                "world_attestation_requires_external_world_tier_signature": True,
                "measurement_bus_may_promote_scientific_law": False,
                "measurement_bus_may_mutate_canonical_law_registry": False,
            },
        }
        return _sealed(payload)

    @staticmethod
    def _valid_measurement_request(request: Mapping[str, Any]) -> None:
        row = dict(request)
        embedded = str(row.pop("digest", ""))
        if row.get("schema") != "phi-measurement-request/v1" or row.get("status") != "MEASUREMENT_REQUEST_READY":
            raise ValueError("measurement request is not ready")
        if not embedded or embedded != digest_payload(row):
            raise ValueError("measurement request digest mismatch")
        if row.get("world_result_observed") is not False or row.get("theory_promotion_allowed") is not False or row.get("canonical_registry_mutation_allowed") is not False:
            raise ValueError("measurement request violates fail-closed claim boundary")


    def plan_request(
        self,
        measurement_request: Mapping[str, Any],
        *,
        adapters: list[MeasurementExecutionAdapter] | tuple[MeasurementExecutionAdapter, ...],
    ) -> Mapping[str, Any]:
        """Autonomously compile and select a capable provider before observation.

        Selection is capability-based and deterministic.  The bus never invents
        provider syntax itself and never falls back to arbitrary network search.
        """
        require_action(load_execution_policy(self.root), "AUTONOMOUS_MEASUREMENT_PROTOCOL_SYNTHESIS")
        self._valid_measurement_request(measurement_request)
        protocol = dict(measurement_request.get("measurement_protocol") or {})
        intent = protocol.get("measurement_intent")
        if not isinstance(intent, Mapping):
            return _sealed({
                "schema": "phi-autonomous-measurement-plan/v1",
                "owner_id": self.owner_id,
                "status": "MEASUREMENT_INTENT_REQUIRED",
                "abstract_request_digest": measurement_request.get("digest"),
                "candidates": [], "selected": None,
                "claim_boundary": {"provider_selected": False, "world_result_observed": False, "scientific_law_promoted": False},
            })
        intent = dict(intent)
        domain_id = str(intent.get("domain_id", "")).strip()
        protocol_kind = str(intent.get("protocol_kind", "")).upper().strip()
        candidates: list[dict[str, Any]] = []
        compiled_by_id: dict[str, Mapping[str, Any]] = {}
        for adapter in adapters:
            contract = dict(self._adapter_contract(adapter))
            planning = dict(contract.get("autonomous_planning") or {})
            adapter_id = str(contract.get("adapter_id"))
            gates = {
                "AUTONOMOUS_PLANNING_SUPPORTED": planning.get("supported") is True,
                "DOMAIN_MATCH": str(contract.get("domain_id", "")) == domain_id,
                "PROTOCOL_KIND_SUPPORTED": protocol_kind in {str(x).upper() for x in planning.get("protocol_kinds", ())},
                "EXTERNAL_ATTESTATION_COMPATIBLE": planning.get("external_world_attestation_compatible") is True,
                "COMPILER_PRESENT": callable(getattr(adapter, "compile_measurement_intent", None)),
            }
            compiled = None
            error = None
            if all(gates.values()):
                try:
                    compiled = dict(adapter.compile_measurement_intent(measurement_request))
                    cr = dict(compiled.get("compiled_request") or {})
                    self._valid_measurement_request(cr)
                    if compiled.get("adapter_id") != adapter_id:
                        raise ValueError("compiled protocol adapter_id mismatch")
                    compiled_by_id[adapter_id] = compiled
                except Exception as exc:
                    error = f"{type(exc).__name__}: {exc}"
            eligible = all(gates.values()) and compiled is not None and error is None
            candidates.append({
                "adapter_id": adapter_id,
                "provider_id": contract.get("provider_id"),
                "contract_digest": contract.get("digest"),
                "planning_priority": int(planning.get("planning_priority", 1000000)),
                "gates": gates,
                "eligible": eligible,
                "compile_error": error,
                "compiled_protocol_digest": None if compiled is None else compiled.get("digest"),
            })
        eligible = [x for x in candidates if x["eligible"]]
        eligible.sort(key=lambda x: (int(x["planning_priority"]), str(x["adapter_id"])))
        if not eligible:
            status = "NO_CAPABLE_PROVIDER"
            selected = None
        else:
            chosen = eligible[0]
            compiled = dict(compiled_by_id[str(chosen["adapter_id"])])
            selected = {**chosen, "compiled_protocol": compiled, "compiled_request": compiled.get("compiled_request"),
                        "representation_revision_spec": compiled.get("representation_revision_spec", {})}
            status = "AUTONOMOUS_MEASUREMENT_PLAN_READY"
        return _sealed({
            "schema": "phi-autonomous-measurement-plan/v1",
            "owner_id": self.owner_id,
            "status": status,
            "abstract_request_digest": measurement_request.get("digest"),
            "measurement_intent_digest": digest_payload(intent),
            "domain_id": domain_id,
            "protocol_kind": protocol_kind,
            "candidates": candidates,
            "selected": selected,
            "world_result_observed": False,
            "claim_boundary": {
                "provider_selected_before_world_result": True,
                "arbitrary_network_search_used": False,
                "plan_is_world_evidence": False,
                "scientific_law_promoted": False,
                "canonical_registry_mutated": False,
            },
        })

    def execute_plan(self, plan: Mapping[str, Any], *, adapter: MeasurementExecutionAdapter) -> Mapping[str, Any]:
        """Execute exactly the provider/request frozen by ``plan_request``."""
        row = dict(plan); embedded = str(row.pop("digest", ""))
        if plan.get("schema") != "phi-autonomous-measurement-plan/v1" or plan.get("status") != "AUTONOMOUS_MEASUREMENT_PLAN_READY":
            raise ValueError("autonomous measurement plan is not ready")
        if not embedded or embedded != digest_payload(row):
            raise ValueError("autonomous measurement plan digest mismatch")
        selected = dict(plan.get("selected") or {})
        contract = dict(self._adapter_contract(adapter))
        if contract.get("adapter_id") != selected.get("adapter_id") or contract.get("digest") != selected.get("contract_digest"):
            raise ValueError("runtime adapter does not match frozen autonomous plan")
        compiled = dict(selected.get("compiled_request") or {})
        self._valid_measurement_request(compiled)
        frozen = self.freeze_request(compiled, adapter=adapter)
        execution = self.execute(frozen, adapter=adapter)
        return _sealed({
            "schema": "phi-autonomous-measurement-execution/v1",
            "owner_id": self.owner_id,
            "status": "AUTONOMOUS_MEASUREMENT_EXECUTED_AWAITING_WORLD_ATTESTATION",
            "plan_digest": plan.get("digest"),
            "frozen_execution": frozen,
            "execution_receipt": execution,
            "representation_revision_spec": selected.get("representation_revision_spec", {}),
            "claim_boundary": {
                "measurement_executed": True, "world_attested": False,
                "representation_revision_allowed_before_world_attestation": False,
                "scientific_law_promoted": False, "canonical_registry_mutated": False,
            },
        })

    def freeze_request(
        self,
        measurement_request: Mapping[str, Any],
        *,
        adapter: MeasurementExecutionAdapter,
        domain_manifest_dir: str | Path | None = None,
    ) -> Mapping[str, Any]:
        self._valid_measurement_request(measurement_request)
        adapter_contract = dict(self._adapter_contract(adapter))
        domain_id = str(adapter_contract["domain_id"])
        registry = ScienceDomainPluginRegistry()
        manifests = registry.manifests(domain_manifest_dir)
        if domain_id in manifests and not (
            domain_id in DOMAIN_REGISTRIES
            and bool(dict(manifests[domain_id]).get("builtin_domain_consolidation", False))
        ):
            domain_binding_kind = "DOMAIN_PLUGIN_MANIFEST"
            domain_binding_digest = digest_payload(dict(manifests[domain_id]))
        elif domain_id in DOMAIN_REGISTRIES:
            domain_binding_kind = "BUILTIN_DOMAIN_REGISTRY"
            domain_binding_digest = str(DOMAIN_REGISTRIES[domain_id].digest)
        else:
            raise ValueError(f"measurement adapter domain {domain_id!r} is not registered")
        payload = {
            "schema": "phi-frozen-measurement-execution/v1",
            "owner_id": self.owner_id,
            "status": "MEASUREMENT_EXECUTION_FROZEN",
            "request": dict(measurement_request),
            "request_digest": measurement_request.get("digest"),
            "adapter_contract": adapter_contract,
            "adapter_contract_digest": adapter_contract.get("digest"),
            "domain_id": domain_id,
            "domain_binding_kind": domain_binding_kind,
            "domain_binding_digest": domain_binding_digest,
            "mutation_performed": False,
            "claim_boundary": {
                "measurement_observed": False,
                "world_attested": False,
                "scientific_law_promoted": False,
                "canonical_registry_mutated": False,
            },
        }
        return _sealed(payload)

    @staticmethod
    def _validate_frozen(frozen: Mapping[str, Any]) -> None:
        row = dict(frozen)
        embedded = str(row.pop("digest", ""))
        if frozen.get("schema") != "phi-frozen-measurement-execution/v1" or frozen.get("status") != "MEASUREMENT_EXECUTION_FROZEN":
            raise ValueError("invalid frozen measurement execution")
        if not embedded or embedded != digest_payload(row):
            raise ValueError("frozen measurement execution digest mismatch")
        MeasurementBusOwner._valid_measurement_request(dict(frozen.get("request") or {}))

    def _load_state(self) -> dict[str, Any]:
        path = self._state_path()
        if not path.is_file():
            return _sealed({"schema": "phi-measurement-bus-state/v1", "owner_id": self.owner_id, "events": []})
        doc = json.loads(path.read_text(encoding="utf-8"))
        embedded = str(doc.get("digest", ""))
        core = {k: v for k, v in dict(doc).items() if k != "digest"}
        if doc.get("schema") != "phi-measurement-bus-state/v1" or not embedded or embedded != digest_payload(core):
            raise ValueError("measurement bus state digest mismatch")
        return dict(doc)

    def _record(self, event: Mapping[str, Any]) -> None:
        state = self._load_state()
        events = [dict(x) for x in state.get("events", ())]
        events.append(dict(event))
        doc = _sealed({"schema": "phi-measurement-bus-state/v1", "owner_id": self.owner_id, "events": events})
        path = self._state_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(path.suffix + ".tmp")
        tmp.write_text(json.dumps(doc, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        tmp.replace(path)

    def execute(self, frozen: Mapping[str, Any], *, adapter: MeasurementExecutionAdapter) -> Mapping[str, Any]:
        require_action(load_execution_policy(self.root), "MEASUREMENT_ADAPTER_EXECUTION")
        self._validate_frozen(frozen)
        current_contract = dict(self._adapter_contract(adapter))
        if str(current_contract.get("execution_mode", "")).startswith("LIVE_EXTERNAL"):
            require_action(load_execution_policy(self.root), "EXTERNAL_PROVIDER_FETCH")
        if current_contract.get("digest") != frozen.get("adapter_contract_digest"):
            raise ValueError("measurement adapter contract changed after freeze")
        raw = adapter.execute(deepcopy(dict(frozen["request"])))
        if not isinstance(raw, Mapping):
            raise TypeError("measurement adapter execute() must return a mapping")
        response = dict(raw)
        if str(response.get("request_digest", "")) != str(frozen.get("request_digest", "")):
            raise ValueError("measurement response is not bound to frozen request")
        if not str(response.get("artifact_id", "")).strip():
            raise ValueError("measurement response artifact_id required")
        if not _sha256_hex(response.get("artifact_content_digest")):
            raise ValueError("measurement response requires SHA-256 artifact_content_digest")
        if not str(response.get("provenance", "")).strip():
            raise ValueError("measurement response provenance required")
        payload = {
            "schema": "phi-measurement-execution-receipt/v1",
            "owner_id": self.owner_id,
            "status": "MEASUREMENT_RESPONSE_BOUND_NOT_WORLD_ATTESTED",
            "frozen_execution_digest": frozen.get("digest"),
            "request_digest": frozen.get("request_digest"),
            "adapter_contract_digest": current_contract.get("digest"),
            "domain_id": frozen.get("domain_id"),
            "adapter_response": response,
            "world_attested": False,
            "mutation_performed": True,
            "claim_boundary": {
                "adapter_response_is_world_evidence": False,
                "response_digest_is_authentication": False,
                "scientific_law_promoted": False,
                "canonical_registry_mutated": False,
            },
        }
        receipt = _sealed(payload)
        self._record({
            "event": "MEASUREMENT_EXECUTED",
            "receipt_digest": receipt["digest"],
            "request_digest": receipt["request_digest"],
            "adapter_id": current_contract.get("adapter_id"),
            "execution_mode": current_contract.get("execution_mode"),
            "provider_id": response.get("provider_id"),
            "artifact_id": response.get("artifact_id"),
            "world_attested": False,
        })
        return receipt

    def request_external_world_artifact_attestation(
        self,
        execution_receipt: Mapping[str, Any],
        *,
        signer_endpoint: str,
        key_id: str,
        verifier_owner: str,
        proposer_owner: str,
        trust_store_path: str | Path | None = None,
        auth_token: str | None = None,
        allow_loopback_http: bool = False,
    ) -> Mapping[str, Any]:
        """Ask an external signer to independently attest one bound response.

        Atlas never receives the WORLD private key.  The external service signs
        only the content-addressed artifact receipt; this method then verifies
        the signature against the provisioned public trust store and binds the
        resulting receipt back to the measurement execution.
        """
        require_action(load_execution_policy(self.root), "EXTERNAL_WORLD_ATTESTATION_REQUEST")
        row = dict(execution_receipt)
        embedded = str(row.pop("digest", ""))
        if execution_receipt.get("schema") != "phi-measurement-execution-receipt/v1" or not embedded or embedded != digest_payload(row):
            raise ValueError("measurement execution receipt digest mismatch")
        response = dict(execution_receipt.get("adapter_response") or {})
        locator = str(response.get("external_locator", "")).strip()
        parsed = urllib.parse.urlparse(locator)
        if parsed.scheme != "https" and not (allow_loopback_http and parsed.scheme == "http" and (parsed.hostname or "").lower() in {"127.0.0.1", "localhost", "::1"}):
            raise ValueError("external measurement attestation requires HTTPS locator; loopback HTTP is qualification-only")
        artifact = {
            "artifact_id": response.get("artifact_id"),
            "artifact_class": response.get("artifact_class", "LOCAL_SNAPSHOT"),
            "producer_owner": response.get("producer_owner") or dict(execution_receipt.get("adapter_contract") or {}).get("adapter_id") or "MEASUREMENT-ADAPTER",
            "verifier_owner": str(verifier_owner),
            "content_digest": response.get("artifact_content_digest"),
            "provenance": response.get("provenance"),
            "independent_from_candidate_fit": True,
            "external_locator": locator,
            "provider_id": response.get("provider_id"),
            "provider_request_digest": response.get("provider_request_digest"),
            "retrieval_method": response.get("retrieval_method"),
            "qualification_loopback_http": bool(allow_loopback_http),
        }
        unsigned = IndependentArtifactVerifier(trusted_verifier_owners=(str(verifier_owner),)).verify(
            artifact, proposer_owner=str(proposer_owner)
        )
        if unsigned.get("verified") is not True:
            raise ValueError("artifact receipt is not eligible for external WORLD attestation")
        trust = ScientificVerifierTrustProvisioningOwner()
        signing_request = trust.prepare_unsigned_attestation(
            unsigned,
            digest_key="artifact_verification_digest",
            key_id=str(key_id),
            attestation_owner=str(verifier_owner),
            trust_store_path=trust_store_path,
        )
        client = ExternalWorldAttestationClient()
        signature_response = client.request_signature(
            signing_request,
            endpoint=str(signer_endpoint),
            auth_token=auth_token,
            allow_loopback_http=allow_loopback_http,
        )
        signed = trust.finalize_external_attestation(
            signing_request,
            str(signature_response["signature_b64"]),
            trust_store_path=trust_store_path,
        )
        binding = self.bind_world_attestation(
            execution_receipt, signed, trust_store_path=trust_store_path
        )
        payload = {
            "schema": "phi-external-world-measurement-attestation/v1",
            "owner_id": self.owner_id,
            "status": "EXTERNAL_WORLD_ATTESTATION_VERIFIED_AND_BOUND",
            "execution_receipt_digest": execution_receipt.get("digest"),
            "signing_request_digest": signing_request.get("digest"),
            "signature_response_digest": signature_response.get("digest"),
            "artifact_receipt": signed,
            "world_binding": binding,
            "world_attested": True,
            "claim_boundary": {
                "external_signature_establishes_natural_law": False,
                "scientific_verification_still_required": True,
                "world_private_key_used_by_atlas": False,
                "scientific_law_promoted": False,
            },
        }
        out = _sealed(payload)
        self._record({
            "event": "EXTERNAL_WORLD_ATTESTATION_COMPLETED",
            "receipt_digest": out["digest"],
            "request_digest": execution_receipt.get("request_digest"),
            "artifact_id": response.get("artifact_id"),
            "signer_endpoint_host": urllib.parse.urlparse(str(signer_endpoint)).hostname,
            "world_attested": True,
        })
        return out

    def bind_world_attestation(
        self, execution_receipt: Mapping[str, Any], artifact_receipt: Mapping[str, Any], *,
        trust_store_path: str | Path | None = None,
    ) -> Mapping[str, Any]:
        row = dict(execution_receipt)
        embedded = str(row.pop("digest", ""))
        if execution_receipt.get("schema") != "phi-measurement-execution-receipt/v1" or not embedded or embedded != digest_payload(row):
            raise ValueError("measurement execution receipt digest mismatch")
        if not IndependentArtifactVerifier.receipt_valid(
            artifact_receipt, require_world_attestation=True, trust_store_path=trust_store_path
        ):
            raise ValueError("artifact receipt is not valid WORLD attestation")
        response = dict(execution_receipt.get("adapter_response") or {})
        if str(artifact_receipt.get("artifact_id", "")) != str(response.get("artifact_id", "")):
            raise ValueError("world artifact receipt id does not match measurement response")
        if str(artifact_receipt.get("content_digest", "")).lower() != str(response.get("artifact_content_digest", "")).lower():
            raise ValueError("world artifact digest does not match measurement response")
        payload = {
            "schema": "phi-world-attested-measurement-binding/v1",
            "owner_id": self.owner_id,
            "status": "WORLD_ATTESTED_MEASUREMENT_BOUND",
            "execution_receipt_digest": execution_receipt.get("digest"),
            "request_digest": execution_receipt.get("request_digest"),
            "artifact_receipt_id": artifact_receipt.get("artifact_receipt_id"),
            "artifact_verification_digest": artifact_receipt.get("artifact_verification_digest"),
            "artifact_content_digest": artifact_receipt.get("content_digest"),
            "world_attested": True,
            "mutation_performed": True,
            "claim_boundary": {
                "world_attestation_authenticates_external_verifier_not_natural_law": True,
                "scientific_verification_still_required": True,
                "scientific_law_promoted": False,
                "canonical_registry_mutated": False,
            },
        }
        receipt = _sealed(payload)
        self._record({"event": "WORLD_ATTESTATION_BOUND", "receipt_digest": receipt["digest"], "request_digest": receipt["request_digest"], "world_attested": True})
        return receipt

    def state(self) -> Mapping[str, Any]:
        state = self._load_state()
        events = list(state.get("events", ()))
        payload = {
            "schema": "phi-measurement-bus-state-view/v1",
            "owner_id": self.owner_id,
            "status": "MEASUREMENT_BUS_STATE_READY",
            "event_count": len(events),
            "measurement_execution_count": sum(x.get("event") == "MEASUREMENT_EXECUTED" for x in events),
            "live_external_provider_execution_count": sum(
                x.get("event") == "MEASUREMENT_EXECUTED" and str(x.get("execution_mode", "")).startswith("LIVE_EXTERNAL")
                for x in events
            ),
            "external_world_attestation_request_count": sum(x.get("event") == "EXTERNAL_WORLD_ATTESTATION_COMPLETED" for x in events),
            "world_attested_binding_count": sum(x.get("event") == "WORLD_ATTESTATION_BOUND" for x in events),
            "state_digest": state.get("digest"),
            "mutable_state_inside_sealed_release": False,
        }
        return _sealed(payload)


def built_in_adapter_contract():
    payload = {
        "schema": "phi-built-in-experiment-adapters/v1",
        "adapters": [
            {
                "adapter_id": LocalEvidenceArchive.adapter_id,
                "role": "RETROSPECTIVE_DIGEST_BOUND_LOCAL_EVIDENCE_REPLAY",
                "source_class": LocalEvidenceArchive.source_class,
                "scientific_selection_owner": False,
            },
            {
                "adapter_id": TabularJSONMeasurement.adapter_id,
                "role": "TYPED_TABULAR_MEASUREMENT_PROJECTION",
                "source_class": None,
                "scientific_selection_owner": False,
            },
        ],
        "claim_boundary": {
            "adapter_is_truth_oracle": False,
            "adapter_performs_model_fitting": False,
            "adapter_can_promote_scientific_claim": False,
        },
    }
    return {**payload, "digest": digest_payload(payload)}
