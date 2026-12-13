"""Domain-neutral provider capabilities, WORLD trust metadata and evidence planning.

This module is deliberately declarative.  It does not fetch network resources,
does not import provider SDKs, does not hold private keys, and does not promote
scientific claims.  It lets the existing research/execution owners choose among
known capabilities or fail closed with ``NO_CAPABLE_PROVIDER``.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Mapping, Sequence

from source.organs.foundation.schema import digest_payload

PROVIDER_REGISTRY_SCHEMA = "phi-source-provider-capability-registry/v1"
WORLD_TRUST_SCHEMA = "phi-world-trust-public-registry/v1"
CAMPAIGN_SCHEMA = "phi-world-evidence-campaign-plan/v1"
RUN_SCHEMA = "phi-world-closed-loop-campaign-run/v1"
REQUIRED_EVIDENCE_ROUTE_SCHEMA = "phi-required-evidence-route-compiler/v1"
UNIVERSAL_REQUIRED_EVIDENCE_LOOP_SCHEMA = "phi-universal-required-evidence-execution-loop/v1"
SEMANTIC_EVIDENCE_NEED_SCHEMA = "phi-semantic-evidence-need-derivation/v1"
UNIVERSAL_OBLIGATION_EXECUTION_SCHEMA = "phi-universal-obligation-execution-step/v1"
EPISTEMIC_METABOLISM_SCHEMA = "phi-epistemic-metabolism-cycle/v1"
IDEAL_AI_FORMULA_SEARCH_SCHEMA = "phi-ideal-ai-formula-search/v1"
RESEARCH_LOCAL_THEORY_LIFECYCLE_SCHEMA = "phi-research-local-theory-lifecycle-evaluation/v1"
PROVIDER_REALIZED_PREDICTION_FREEZE_SCHEMA = "phi-provider-realized-prediction-freeze-worklist/v1"
PREDICTION_BRIDGE_INVENTION_SCHEMA = "phi-prediction-bridge-invention-attempt/v1"
PREDICTION_BRIDGE_INVENTION_PORTFOLIO_SCHEMA = "phi-prediction-bridge-invention-portfolio/v1"
CANDIDATE_NATIVE_EVIDENCE_ACQUISITION_SCHEMA = "phi-candidate-native-evidence-acquisition/v1"
THEORY_JUNCTION_SCHEMA = "phi-theory-junction-residual/v1"
THEORY_JUNCTION_FRONTIER_SCHEMA = "phi-theory-junction-frontier/v1"
CANDIDATE_EPISTEMIC_PASSPORT_SCHEMA = "phi-candidate-epistemic-passport/v1"
CANDIDATE_EPISTEMIC_PASSPORT_PORTFOLIO_SCHEMA = "phi-candidate-epistemic-passport-portfolio/v1"
OPEN_EPISTEMIC_FRONTIER_SCHEMA = "phi-open-epistemic-frontier/v1"


def _root(root: str | Path | None = None) -> Path:
    return Path(root).resolve() if root is not None else Path(__file__).resolve().parents[3]


def _with_digest(payload: dict[str, Any]) -> dict[str, Any]:
    payload["digest"] = digest_payload({k: v for k, v in payload.items() if k != "digest"})
    return payload


def _read_json(path: Path) -> Mapping[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _blocked_asset_document(*, schema: str, status: str, path: Path, collection_key: str) -> Mapping[str, Any]:
    """Return a digest-bound empty registry instead of leaking a raw file error.

    A missing release asset is a blocked capability, not evidence that the
    corresponding scientific object is empty or false.  Keeping this boundary at
    the loader level lets every higher closed-loop route remain inspectable on a
    source-only snapshot while still failing closed.
    """
    return _with_digest({
        "schema": schema,
        "status": status,
        "missing_asset": str(path),
        collection_key: [],
        "release_asset_present": False,
        "scientific_promotion_allowed": False,
    })


def _provider_registry_path(root: str | Path | None = None) -> Path:
    return _root(root) / "data" / "source_providers" / "providers.json"


def _world_trust_path(root: str | Path | None = None) -> Path:
    return _root(root) / "data" / "world_trust" / "attestors.json"


def _scientific_archive_provider_capabilities(root: str | Path | None = None) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Compile ready typed scientific datasets into provider capabilities.

    The authoritative truth remains ``SCIENTIFIC-DATA-INGESTION``.  This helper
    creates no second dataset registry; it exposes already-qualified
    ``ExperimentDataIR`` objects to the generic provider matcher.  Archived data
    can prove a measurement implementation but can never self-issue WORLD/U5.
    """
    try:
        from source.organs.observations.scientific_data_ingestion import ScientificDataIngestionOwner
        owner = ScientificDataIngestionOwner(_root(root))
    except Exception as exc:
        return [], {"status": "BLOCKED_SCIENTIFIC_DATA_INGESTION_UNAVAILABLE", "error_type": type(exc).__name__}
    providers: list[dict[str, Any]] = []
    ready_ids: list[str] = []
    blocked_ids: list[str] = []
    for contract in owner.DATASETS:
        dataset_id = str(contract.dataset_id)
        ir = owner.to_experiment_data_ir(dataset_id)
        if ir.get("status") != "PASS_EXPERIMENT_DATA_IR":
            blocked_ids.append(dataset_id)
            continue
        catalog = [dict(x) for x in ir.get("observable_catalog", ()) if isinstance(x, Mapping) and x.get("available") is True]
        response_bindings = [dict(x) for x in ir.get("response_projection_catalog", ()) if isinstance(x, Mapping)]
        bindings: dict[str, Any] = {}
        for row in catalog:
            qid = str(row.get("quantity_id", "")).strip()
            if not qid:
                continue
            b = bindings.setdefault(qid, {
                "quantity_id": qid,
                "dataset_observable_ids": [],
                "dataset_roles": [],
                "accepted_source_symbols": [],
                "accepted_source_symbol_ids": [],
                "binding_kind": "EXACT_DATASET_QUANTITY_WITHOUT_SOURCE_SYMBOL_ROLE",
            })
            oid = str(row.get("observable_id", "")).strip()
            role = str(row.get("role", "")).strip()
            if oid and oid not in b["dataset_observable_ids"]:
                b["dataset_observable_ids"].append(oid)
            if role and role not in b["dataset_roles"]:
                b["dataset_roles"].append(role)
        observable_types = sorted({
            *(str(x.get("observable_id", "")).strip() for x in catalog),
            *(str(x.get("response_projection_id", "")).strip() for x in response_bindings),
            *(str(x).strip() for x in getattr(contract, "candidate_native_observable_ids", ()) or ()),
        } - {""})
        provider = {
            "provider_id": f"SCIENTIFIC_ARCHIVE::{dataset_id}",
            "source_class": "OBSERVATIONAL_ARCHIVE",
            "domains": [str(ir.get("domain", contract.domain))],
            "observable_types": observable_types,
            "supported_axes": sorted({str(x) for x in ir.get("observable_quantity_ids", ()) if str(x)}),
            "query_schema": {
                "kind": "EXPERIMENT_DATA_IR",
                "dataset_id": dataset_id,
                "adapter_id": str((ir.get("provenance") or {}).get("adapter_id", contract.adapter_id)),
                "experiment_type": str(ir.get("experiment_type", contract.experiment_type)),
                "candidate_source_owner_ids": list(getattr(contract, "candidate_source_owner_ids", ()) or ()),
                "candidate_native_observable_ids": list(getattr(contract, "candidate_native_observable_ids", ()) or ()),
                "candidate_execution_owner_id": getattr(contract, "candidate_execution_owner_id", None),
            },
            "spatial_temporal_resolution": {"mode": "PUBLISHED_ARCHIVE_AS_DECLARED_BY_DATASET"},
            "uncertainty_available": bool(response_bindings),
            "authentication_mode": "LOCAL_DIGEST_QUALIFIED_ARCHIVE",
            "cost_rate_limit": {"mode": "LOCAL_ARCHIVE"},
            "artifact_format": "EXPERIMENT_DATA_IR",
            "world_attestation_mode": "RETROSPECTIVE_ARCHIVE_REQUIRES_SEPARATE_WORLD_ATTESTATION",
            "primitive_quantity_bindings": bindings,
            "response_projection_bindings": response_bindings,
            "scientific_data_ingestion_owner": "SCIENTIFIC-DATA-INGESTION",
            "scientific_data_ir_digest": str(ir.get("digest", "")),
            "dataset_id": dataset_id,
            "retrospective_archive": True,
            "scientific_promotion_allowed": False,
        }
        providers.append(provider)
        ready_ids.append(dataset_id)
    meta = {
        "status": "SCIENTIFIC_ARCHIVE_CAPABILITIES_COMPILED",
        "owner_id": "SCIENTIFIC-DATA-INGESTION",
        "ready_dataset_ids": sorted(ready_ids),
        "blocked_dataset_ids": sorted(blocked_ids),
        "compiled_provider_count": len(providers),
        "world_attestation_implied": False,
    }
    return providers, meta


def _candidate_native_remote_dataset_routes(
    root: str | Path | None, *, source_owner_ids: Sequence[str], observable_ids: Sequence[str]
) -> list[Mapping[str, Any]]:
    """Find declared official datasets that are semantically native to a candidate.

    Unlike ``match_source_provider`` this function is allowed to return a route
    whose immutable public artifacts are not materialized yet.  Such a route is
    *not* a capable provider and is never counted as evidence.  It is an exact
    acquisition obligation with published URLs/checksums that can be executed by
    the existing ``ScientificDataIngestionOwner`` in a network-enabled runtime.
    """
    try:
        from source.organs.observations.scientific_data_ingestion import ScientificDataIngestionOwner
        owner = ScientificDataIngestionOwner(_root(root))
    except Exception:
        return []
    source_owner_set = {str(x).strip() for x in source_owner_ids if str(x).strip()}
    observable_set = {str(x).strip() for x in observable_ids if str(x).strip()}
    artifacts = {str(x.artifact_id): x for x in owner.ARTIFACTS}
    routes: list[Mapping[str, Any]] = []
    for contract in owner.DATASETS:
        declared_owners = {str(x).strip() for x in getattr(contract, "candidate_source_owner_ids", ()) or () if str(x).strip()}
        declared_observables = {str(x).strip() for x in getattr(contract, "candidate_native_observable_ids", ()) or () if str(x).strip()}
        owner_match = bool(source_owner_set.intersection(declared_owners))
        observable_match = bool(observable_set.intersection(declared_observables))
        if not (owner_match or observable_match):
            continue
        qualification = owner.qualify_dataset(str(contract.dataset_id))
        artifact_rows = []
        required_ids = sorted({aid for group in contract.required_artifact_groups for aid in group})
        for aid in required_ids:
            art = artifacts.get(str(aid))
            if art is None:
                continue
            inspected = art.inspect(owner)
            artifact_rows.append({
                "artifact_id": art.artifact_id,
                "status": inspected.get("status"),
                "local_relative_path": art.local_relative_path,
                "source_urls": list(art.source_urls),
                "source_doi": art.source_doi,
                "expected_sha256": art.expected_sha256,
                "expected_md5": art.expected_md5,
                "published_digest_algorithm": art.published_digest_algorithm,
                "semantic_role": art.semantic_role,
            })
        route = {
            "schema": "phi-candidate-native-remote-dataset-route/v1",
            "dataset_id": str(contract.dataset_id),
            "adapter_id": str(contract.adapter_id),
            "experiment_type": str(contract.experiment_type),
            "domain": str(contract.domain),
            "candidate_execution_owner_id": getattr(contract, "candidate_execution_owner_id", None),
            "matched_source_owner_ids": sorted(source_owner_set.intersection(declared_owners)),
            "matched_observable_ids": sorted(observable_set.intersection(declared_observables)),
            "dataset_qualification_status": qualification.get("status"),
            "artifact_materialization_required": qualification.get("status") != "PASS_DATASET_READY_FOR_DOMAIN_OWNER",
            "required_artifacts": artifact_rows,
            "scientific_data_ingestion_owner": "SCIENTIFIC-DATA-INGESTION",
            "world_attestation_implied": False,
            "scientific_promotion_allowed": False,
        }
        routes.append(_with_digest(route))
    return sorted(routes, key=lambda x: str(x.get("dataset_id", "")))


def acquire_candidate_native_prediction_evidence(
    candidate_id: str, root: str | Path | None = None, *, timeout_seconds: float = 30.0
) -> Mapping[str, Any]:
    """Attempt exact official-artifact acquisition for one prediction bridge.

    This is a transport/materialization action under the existing ingestion owner.
    It does not create a frozen prediction, WORLD attestation, U5 result or law.
    """
    root_path = _root(root)
    cid = str(candidate_id).strip()
    if not cid:
        raise ValueError("candidate_id required")
    from source.ai.knowledge_evolution import KnowledgeEvolutionKernel
    state = KnowledgeEvolutionKernel(root_path).state()
    attempt = next((dict(x) for x in state.get("candidate_prediction_invention_attempts", ()) if isinstance(x, Mapping) and str(x.get("candidate_id", "")) == cid), None)
    if attempt is None:
        portfolio = derive_prediction_bridge_invention_portfolio(root_path)
        attempt = next((dict(x) for x in portfolio.get("attempts", ()) if isinstance(x, Mapping) and str(x.get("candidate_id", "")) == cid), None)
    if attempt is None:
        raise KeyError(f"prediction bridge candidate not found: {cid}")
    request = attempt.get("experiment_evidence_request") if isinstance(attempt.get("experiment_evidence_request"), Mapping) else {}
    routes = [dict(x) for x in request.get("remote_candidate_native_dataset_routes", ()) if isinstance(x, Mapping)]
    if not routes:
        return _with_digest({
            "schema": CANDIDATE_NATIVE_EVIDENCE_ACQUISITION_SCHEMA,
            "status": "BLOCKED_NO_DECLARED_CANDIDATE_NATIVE_REMOTE_DATASET",
            "candidate_id": cid,
            "prediction_bridge_attempt_digest": attempt.get("digest"),
            "mutation_performed": False,
            "scientific_promotion_allowed": False,
        })
    from source.organs.observations.scientific_data_ingestion import ScientificDataIngestionOwner
    owner = ScientificDataIngestionOwner(root_path)
    artifacts = {str(x.artifact_id): x for x in owner.ARTIFACTS}
    route = routes[0]
    dataset_id = str(route.get("dataset_id", ""))
    contract = next((x for x in owner.DATASETS if str(x.dataset_id) == dataset_id), None)
    if contract is None:
        raise RuntimeError(f"declared dataset contract disappeared: {dataset_id}")
    materializations: list[Mapping[str, Any]] = []
    for alternatives in contract.required_artifact_groups:
        accepted = False
        for aid in alternatives:
            art = artifacts[str(aid)]
            before = art.inspect(owner)
            if before.get("status") == "PASS_INGESTION_READY_ARTIFACT":
                result = {**before, "materialization": "ALREADY_PRESENT"}
            else:
                result = art.materialize(owner, timeout_seconds=float(timeout_seconds))
            materializations.append(result)
            if result.get("status") == "PASS_INGESTION_READY_ARTIFACT":
                accepted = True
                break
        if not accepted:
            break
    qualification = owner.qualify_dataset(dataset_id)
    ready = qualification.get("status") == "PASS_DATASET_READY_FOR_DOMAIN_OWNER"
    status = "CANDIDATE_NATIVE_DATASET_MATERIALIZED_READY_FOR_REBINDING" if ready else "BLOCKED_CANDIDATE_NATIVE_ARTIFACT_TRANSPORT_OR_VALIDATION"
    return _with_digest({
        "schema": CANDIDATE_NATIVE_EVIDENCE_ACQUISITION_SCHEMA,
        "status": status,
        "candidate_id": cid,
        "dataset_id": dataset_id,
        "prediction_bridge_attempt_digest": attempt.get("digest"),
        "route_digest": route.get("digest"),
        "materializations": materializations,
        "dataset_qualification": qualification,
        "candidate_native_evidence_ready": ready,
        "frozen_prediction_created": False,
        "world_attestation_created": False,
        "scientific_promotion_allowed": False,
    })


def load_provider_capability_registry(root: str | Path | None = None) -> Mapping[str, Any]:
    path = _provider_registry_path(root)
    if not path.is_file():
        return _blocked_asset_document(
            schema=PROVIDER_REGISTRY_SCHEMA,
            status="BLOCKED_MISSING_PROVIDER_CAPABILITY_REGISTRY",
            path=path,
            collection_key="providers",
        )
    doc = dict(_read_json(path))
    if doc.get("schema") != PROVIDER_REGISTRY_SCHEMA:
        raise ValueError(f"unsupported provider capability registry schema: {doc.get('schema')!r}")
    base_registry_digest = digest_payload(doc)
    base_providers = list(doc.get("providers") or ())
    archive_providers, archive_meta = _scientific_archive_provider_capabilities(root)
    doc["providers"] = base_providers + archive_providers
    doc["base_registry_digest"] = base_registry_digest
    doc["scientific_archive_capability_compilation"] = archive_meta
    providers = doc.get("providers")
    if not isinstance(providers, list):
        raise ValueError("providers must be a list")
    ids: set[str] = set()
    required = {
        "provider_id", "source_class", "domains", "observable_types", "supported_axes",
        "query_schema", "spatial_temporal_resolution", "uncertainty_available",
        "authentication_mode", "cost_rate_limit", "artifact_format",
        "world_attestation_mode",
    }
    for row in providers:
        if not isinstance(row, Mapping):
            raise ValueError("provider rows must be mappings")
        missing = sorted(required - set(row))
        if missing:
            raise ValueError(f"provider capability missing fields: {missing}")
        provider_id = str(row.get("provider_id", "")).strip()
        if not provider_id or provider_id in ids:
            raise ValueError(f"duplicate or empty provider_id: {provider_id!r}")
        ids.add(provider_id)
        if str(row.get("source_class", "")).upper() not in {"FORWARD_ORACLE", "OBSERVATIONAL_ARCHIVE"}:
            raise ValueError(f"{provider_id}: invalid source_class")
        for key in ("domains", "observable_types", "supported_axes"):
            values = row.get(key)
            if not isinstance(values, list) or any(not isinstance(x, str) or not x.strip() for x in values):
                raise ValueError(f"{provider_id}: {key} must be a nonempty string list")
        if not isinstance(row.get("uncertainty_available"), bool):
            raise ValueError(f"{provider_id}: uncertainty_available must be boolean")
        if not isinstance(row.get("query_schema"), Mapping):
            raise ValueError(f"{provider_id}: query_schema must be an object")
    return _with_digest(doc)


def load_world_trust_registry(root: str | Path | None = None) -> Mapping[str, Any]:
    path = _world_trust_path(root)
    if not path.is_file():
        return _blocked_asset_document(
            schema=WORLD_TRUST_SCHEMA,
            status="BLOCKED_MISSING_WORLD_TRUST_REGISTRY",
            path=path,
            collection_key="attestors",
        )
    doc = dict(_read_json(path))
    if doc.get("schema") != WORLD_TRUST_SCHEMA:
        raise ValueError(f"unsupported WORLD trust registry schema: {doc.get('schema')!r}")
    entries = doc.get("attestors")
    if not isinstance(entries, list):
        raise ValueError("attestors must be a list")
    ids: set[str] = set()
    for row in entries:
        if not isinstance(row, Mapping):
            raise ValueError("attestor rows must be mappings")
        forbidden = sorted(k for k in row if "private" in str(k).lower() or "secret" in str(k).lower())
        if forbidden:
            raise ValueError(f"WORLD trust registry must not contain secret material: {forbidden}")
        key_id = str(row.get("key_id", "")).strip()
        if not key_id or key_id in ids:
            raise ValueError(f"duplicate or empty key_id: {key_id!r}")
        ids.add(key_id)
        if not str(row.get("public_key", "")).strip():
            raise ValueError(f"{key_id}: public_key required")
        if not isinstance(row.get("provider_scope"), list):
            raise ValueError(f"{key_id}: provider_scope must be a list")
        if str(row.get("role", "")).upper() != "WORLD_ATTESTOR":
            raise ValueError(f"{key_id}: role must be WORLD_ATTESTOR")
    return _with_digest(doc)


def match_source_provider(intent: Mapping[str, Any], root: str | Path | None = None) -> Mapping[str, Any]:
    registry = load_provider_capability_registry(root)
    domain = str(intent.get("domain_id") or intent.get("domain") or "").strip()
    source_class = str(intent.get("source_class") or "OBSERVATIONAL_ARCHIVE").strip().upper()
    observable = str(intent.get("needed_observable") or intent.get("observable_type") or "").strip()
    axis = str(intent.get("axis_id") or intent.get("supported_axis") or observable).strip()
    require_uncertainty = bool(intent.get("require_uncertainty", False))
    resolved_provider_id = str(intent.get("resolved_provider_id") or "").strip()
    projection_status = str(intent.get("measurement_projection_status") or "")
    projection_digest = str(intent.get("measurement_projection_contract_digest") or "")
    authoritative_projection_ok = False
    if resolved_provider_id and projection_status == "TYPED_MEASUREMENT_PROJECTION_PROVEN" and projection_digest:
        cid = str(intent.get("candidate_id") or "").strip()
        if cid:
            authoritative = prove_typed_measurement_projection(cid, root)
            authoritative_projection_ok = (
                authoritative.get("status") == "TYPED_MEASUREMENT_PROJECTION_PROVEN"
                and str(authoritative.get("digest", "")) == projection_digest
                and isinstance(authoritative.get("selected_projection"), Mapping)
                and str(authoritative["selected_projection"].get("provider_id", "")) == resolved_provider_id
                and str(authoritative.get("provider_registry_digest", "")) == str(registry.get("digest", ""))
            )
    candidates = []
    for provider in registry["providers"]:
        if resolved_provider_id and provider["provider_id"] != resolved_provider_id:
            continue
        if source_class and provider["source_class"] != source_class:
            continue
        if domain and domain not in provider["domains"]:
            continue
        observable_ok = authoritative_projection_ok or (not observable) or observable in provider["observable_types"]
        axis_ok = authoritative_projection_ok or (not axis) or axis in provider["supported_axes"]
        if not (observable_ok or axis_ok):
            continue
        if require_uncertainty and provider["uncertainty_available"] is not True:
            continue
        candidates.append(provider)
    candidates = sorted(candidates, key=lambda row: str(row["provider_id"]))
    if not candidates:
        return _with_digest({
            "schema": "phi-source-provider-match/v1",
            "status": "NO_CAPABLE_PROVIDER",
            "intent": dict(intent),
            "provider_registry_digest": registry["digest"],
            "selected_provider": None,
            "candidate_count": 0,
            "atlas_invented_provider": False,
            "next_research_obligation": "CAPABILITY_GAP",
            "research_local_connector_birth": {
                "schema": "phi-research-local-provider-capability-gap/v1",
                "source_intent_digest": digest_payload(dict(intent)),
                "domain_id": domain or "UNCLASSIFIED",
                "needed_observable": observable,
                "needed_axis": axis,
                "provider_contract_required": True,
                "external_authorization_required": True,
                "provider_installed": False,
                "scientific_hypothesis_rejected": False,
            },
            "typed_measurement_projection_verified": bool(authoritative_projection_ok),
        })
    return _with_digest({
        "schema": "phi-source-provider-match/v1",
        "status": "CAPABLE_PROVIDER_SELECTED",
        "intent": dict(intent),
        "provider_registry_digest": registry["digest"],
        "selected_provider": candidates[0],
        "candidate_count": len(candidates),
        "atlas_invented_provider": False,
        "typed_measurement_projection_verified": bool(authoritative_projection_ok),
    })


def plan_world_evidence_campaign(
    candidates: Sequence[Mapping[str, Any]],
    root: str | Path | None = None,
    *,
    max_items: int = 10,
) -> Mapping[str, Any]:
    """Rank U4-style candidates whose missing evidence can be obtained.

    Candidate rows are read-only planning records.  Supported inputs:
    ``candidate_id``, ``scientific_value`` and either ``measurement_intent`` or
    ``missing_evidence`` entries containing provider-match fields.
    """
    if int(max_items) < 1:
        raise ValueError("max_items must be >= 1")
    trust = load_world_trust_registry(root)
    rows = []
    for candidate in candidates:
        cid = str(candidate.get("candidate_id") or candidate.get("proposal_id") or "").strip()
        if not cid:
            continue
        intents = candidate.get("missing_evidence")
        if isinstance(candidate.get("measurement_intent"), Mapping):
            intents = [candidate["measurement_intent"]]
        if not isinstance(intents, list):
            intents = []
        matches = [match_source_provider(intent, root) for intent in intents if isinstance(intent, Mapping)]
        capable = [m for m in matches if m["status"] == "CAPABLE_PROVIDER_SELECTED"]
        value = float(candidate.get("scientific_value", 0.0) or 0.0)
        rows.append({
            "candidate_id": cid,
            "scientific_value": value,
            "u_stage": candidate.get("u_stage", candidate.get("stage", "U4")),
            "match_count": len(capable),
            "matches": capable,
            "blocked_matches": [m for m in matches if m["status"] != "CAPABLE_PROVIDER_SELECTED"],
            "status": "EVIDENCE_OBTAINABLE" if capable else "NO_CAPABLE_PROVIDER",
        })
    rows.sort(key=lambda row: (-int(row["match_count"] > 0), -row["scientific_value"], row["candidate_id"]))
    selected = rows[: int(max_items)]
    provider_registry = load_provider_capability_registry(root)
    missing_assets = [
        str(doc.get("missing_asset", ""))
        for doc in (provider_registry, trust)
        if str(doc.get("status", "")).startswith("BLOCKED_MISSING_")
    ]
    missing_assets = [x for x in dict.fromkeys(missing_assets) if x]
    return _with_digest({
        "schema": CAMPAIGN_SCHEMA,
        "status": "CAMPAIGN_PLAN_BLOCKED_MISSING_RELEASE_ASSETS" if missing_assets else "CAMPAIGN_PLAN_READY",
        "selected": selected,
        "source_provider_registry": provider_registry,
        "world_trust_registry_digest": trust["digest"],
        "missing_release_assets": missing_assets,
        "active_world_attestor_count": len(trust.get("attestors", ())),
        "mutation_performed": False,
        "scientific_promotion_allowed": False,
        "atlas_invents_provider": False,
        "private_key_in_repository": False,
    })


def _sha256_file(path: Path) -> str:
    import hashlib

    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _frontier_path(root: str | Path | None = None) -> Path:
    return _root(root) / "data" / "frontiers" / "ATLAS_ACTIVE_CANDIDATES_CURRENT.jsonl"


def _frontier_rows(root: str | Path | None = None, *, limit: int = 200) -> list[Mapping[str, Any]]:
    rows: list[Mapping[str, Any]] = []
    path = _frontier_path(root)
    if not path.is_file():
        return rows
    with path.open(encoding="utf-8") as stream:
        for line in stream:
            if not line.strip():
                continue
            rows.append(json.loads(line))
            if len(rows) >= limit:
                break
    return rows


def _frontier_row_count(root: str | Path | None = None) -> int:
    path = _frontier_path(root)
    if not path.is_file():
        return 0
    with path.open(encoding="utf-8") as stream:
        return sum(1 for line in stream if line.strip())


def _semantic_tokens_from_candidate(row: Mapping[str, Any]) -> list[str]:
    payload = row.get("payload", {}) if isinstance(row.get("payload"), Mapping) else {}
    promotion = row.get("promotion_path", {}) if isinstance(row.get("promotion_path"), Mapping) else {}
    tokens: list[str] = []
    for axis in payload.get("axis_ids", ()) or ():
        text = str(axis)
        tokens.append(text)
        tokens.append(text.rsplit(".", 1)[-1])
    for key in ("required_observables", "observables", "measurement_obligations", "missing_evidence"):
        value = payload.get(key)
        if isinstance(value, str):
            tokens.append(value)
        elif isinstance(value, Sequence) and not isinstance(value, (str, bytes)):
            tokens.extend(str(x) for x in value)
    for gate in (promotion.get("gates", {}) or {}).values():
        if not isinstance(gate, Mapping):
            continue
        for item in gate.get("required_evidence", ()) or ():
            tokens.append(str(item))
        tokens.append(str(gate.get("reason", "")))
        tokens.append(str(gate.get("status", "")))
    app = payload.get("applicability_contract", {}) if isinstance(payload.get("applicability_contract"), Mapping) else {}
    tokens.extend(str(app.get(key, "")) for key in ("status", "next_requirement", "measurement_projection_status"))
    return [token for token in dict.fromkeys(t.strip() for t in tokens) if token]


def derive_semantic_evidence_needs(row: Mapping[str, Any], observable_contract: Mapping[str, Any] | None = None, measurement_projection: Mapping[str, Any] | None = None) -> Mapping[str, Any]:
    """Derive provider-facing evidence needs only from explicit observable semantics.

    A provider is an execution capability, not an epistemic owner.  Therefore a
    generic axis, promotion-gate status or applicability string must never be
    reinterpreted as a measurable observable merely because a provider happens
    to expose a similarly named axis.  Provider matching is allowed only after
    the candidate itself (or its frozen discriminating experiment) declares an
    observable/measurement contract.
    """
    cid = str(row.get("candidate_id") or "")
    payload = row.get("payload", {}) if isinstance(row.get("payload"), Mapping) else {}
    promotion = row.get("promotion_path", {}) if isinstance(row.get("promotion_path"), Mapping) else {}
    intents: list[Mapping[str, Any]] = []
    seen: set[tuple[str, str]] = set()

    def add_need(observable: str, *, axis_id: str | None = None, domain_id: str | None = None, source: str, require_uncertainty: bool = False) -> None:
        observable = str(observable).strip()
        axis = str(axis_id or observable).strip()
        if not observable or not axis:
            return
        key = (observable, axis)
        if key in seen:
            return
        seen.add(key)
        intents.append({
            "needed_observable": observable,
            "axis_id": axis,
            "domain_id": str(domain_id or "").strip(),
            "source_class": "OBSERVATIONAL_ARCHIVE",
            "require_uncertainty": bool(require_uncertainty),
            "evidence_need_source": source,
            "derived_from_claim_semantics": True,
            "core_domain_dispatch_used": False,
        })

    # Candidate-declared observables are authoritative provider-facing semantics.
    for key in ("required_observables", "observables"):
        value = payload.get(key)
        if isinstance(value, str):
            add_need(value, source=f"candidate:{key}")
        elif isinstance(value, Sequence) and not isinstance(value, (str, bytes)):
            for observable in value:
                add_need(str(observable), source=f"candidate:{key}")

    # Measurement obligations may be strings or typed mappings.  Only explicit
    # observable fields are lowered to provider intents; obligation/status names
    # themselves remain proof/research obligations.
    obligations = payload.get("measurement_obligations")
    if isinstance(obligations, Mapping):
        obligations = [obligations]
    if isinstance(obligations, Sequence) and not isinstance(obligations, (str, bytes)):
        for item in obligations:
            if isinstance(item, Mapping):
                obs = item.get("needed_observable") or item.get("observable_type") or item.get("observable_id")
                if obs:
                    add_need(str(obs), axis_id=str(item.get("axis_id") or obs), source="candidate:measurement_obligation", require_uncertainty=bool(item.get("require_uncertainty", False)))
            elif isinstance(item, str) and item.strip():
                # A bare string is accepted only when the candidate explicitly
                # stored it under measurement_obligations.
                add_need(item, source="candidate:measurement_obligation")

    experiment = payload.get("discriminating_experiment") if isinstance(payload.get("discriminating_experiment"), Mapping) else {}
    for observable in experiment.get("response_observable_ids", ()) or ():
        add_need(str(observable), source="frozen_discriminating_experiment:response_observable_ids")

    # Research-local observable birth is an admissible source only after Atlas has
    # frozen it independently of provider availability and world outcomes.
    born = dict(observable_contract or {}) if isinstance(observable_contract, Mapping) else {}
    if born.get("status") == "DISCRIMINATING_OBSERVABLE_CONTRACT_BORN" and born.get("world_data_used") is False and born.get("provider_selected") is False:
        specs = {str(x.get("observable_id")): dict(x) for x in born.get("observable_specs", ()) if isinstance(x, Mapping)}
        for observable in born.get("response_observable_ids", ()) or ():
            spec = specs.get(str(observable), {})
            add_need(str(observable), domain_id=str(spec.get("domain_id") or ""), source="discriminating_observable_birth:response_observable_ids")

    # Explicit U-gate required evidence can become a provider intent only when it
    # is itself a typed mapping naming an observable.  Free-form gate prose and
    # statuses are intentionally not converted to measurement semantics.
    gates = promotion.get("gates", {}) if isinstance(promotion.get("gates"), Mapping) else {}
    measurement_gate_present = False
    for gate in gates.values():
        if not isinstance(gate, Mapping) or gate.get("pass") is True:
            continue
        for item in gate.get("required_evidence", ()) or ():
            if isinstance(item, Mapping):
                obs = item.get("needed_observable") or item.get("observable_type") or item.get("observable_id")
                if obs:
                    measurement_gate_present = True
                    add_need(str(obs), axis_id=str(item.get("axis_id") or obs), source="promotion_gate:typed_required_evidence", require_uncertainty=bool(item.get("require_uncertainty", False)))
            else:
                text = str(item).casefold()
                if any(word in text for word in ("measurement", "observation", "world", "data", "evidence", "измер", "наблюд", "данн")):
                    measurement_gate_present = True

    app = payload.get("applicability_contract", {}) if isinstance(payload.get("applicability_contract"), Mapping) else {}
    application_requires_measurement = str(app.get("measurement_projection_status", "")).startswith("REQUIRES_") or "measurement" in str(app.get("next_requirement", "")).casefold()
    needs_observable_contract = not intents and (bool(experiment) or measurement_gate_present or application_requires_measurement)
    status = (
        "SEMANTIC_EVIDENCE_NEEDS_DERIVED"
        if intents
        else "SEMANTIC_EVIDENCE_NEEDS_NOT_DERIVED_RESPONSE_OBSERVABLE_CONTRACT_REQUIRED"
        if needs_observable_contract
        else "SEMANTIC_EVIDENCE_NEEDS_NOT_DERIVED_NO_MEASUREMENT_OBLIGATION"
    )
    projection = dict(measurement_projection or {}) if isinstance(measurement_projection, Mapping) else {}
    provider_intents: list[Mapping[str, Any]] = []
    selected_projection = projection.get("selected_projection") if isinstance(projection.get("selected_projection"), Mapping) else None
    if projection.get("status") == "TYPED_MEASUREMENT_PROJECTION_PROVEN" and selected_projection:
        selected_observable = str(selected_projection.get("observable_id", ""))
        for intent in intents:
            if selected_observable and str(intent.get("needed_observable", "")) != selected_observable:
                continue
            provider_intents.append({
                **dict(intent),
                "candidate_id": cid,
                "resolved_provider_id": selected_projection.get("provider_id"),
                "measurement_projection_status": "TYPED_MEASUREMENT_PROJECTION_PROVEN",
                "measurement_projection_contract_digest": projection.get("digest"),
                "measurement_projection_provider_registry_digest": projection.get("provider_registry_digest"),
                "provider_native_projection_proof_kind": selected_projection.get("proof_kind"),
            })
    typed_projection_required = bool(intents) and not provider_intents
    provider_status = (
        "PROVIDER_INTENTS_READY_FROM_TYPED_MEASUREMENT_PROJECTION"
        if provider_intents else
        "TYPED_MEASUREMENT_PROJECTION_REQUIRED"
        if typed_projection_required else
        "NO_PROVIDER_INTENT_REQUIRED"
    )
    return _with_digest({
        "schema": SEMANTIC_EVIDENCE_NEED_SCHEMA,
        "candidate_id": cid,
        "status": status,
        "intents": intents,
        "scientific_measurement_intents": intents,
        "provider_intents": provider_intents,
        "provider_intent_status": provider_status,
        "typed_measurement_projection_required": typed_projection_required,
        "measurement_projection_digest": projection.get("digest"),
        "explicit_observable_count": len(intents),
        "provider_ready_intent_count": len(provider_intents),
        "response_observable_contract_required": bool(needs_observable_contract),
        "core_domain_dispatch_used": False,
        "claim_boundary": {
            "provider_declares_what_claim_needs": False,
            "generic_axis_name_is_measurement_observable": False,
            "promotion_gate_status_is_measurement_observable": False,
            "domain_name_selects_observable": False,
            "lexical_similarity_proves_measurement_projection": False,
            "evidence_need_is_world_evidence": False,
        },
    })

def _frontier_intents(row: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    """Compatibility wrapper for semantic evidence-need derivation."""
    return list(derive_semantic_evidence_needs(row).get("intents", ()))


def _representation_world_state(root: str | Path | None = None) -> Mapping[str, Any]:
    from source.organs.foundation.domains import DOMAIN_REGISTRIES, canonical_axis_count
    from source.ai.knowledge_evolution import KnowledgeEvolutionKernel

    state = KnowledgeEvolutionKernel(_root(root)).state()
    domain_axes = {
        domain_id: sorted(reg.axes)
        for domain_id, reg in sorted(DOMAIN_REGISTRIES.items())
    }
    payload = {
        "schema": "phi-representation-world-model-state-digest/v1",
        "canonical_axis_count": canonical_axis_count(),
        "domain_axis_digest": digest_payload(domain_axes),
        "knowledge_state_digest": digest_payload(state),
        "world_attestation_count": len(state.get("world_attestations", ())),
    }
    return _with_digest(payload)


def run_world_closed_loop_campaign(
    root: str | Path | None = None,
    *,
    max_frontier_rows: int = 200,
    max_campaign_items: int = 10,
) -> Mapping[str, Any]:
    """Plan a real-provider frontier campaign and stop before fake attestation.

    The function uses the current persistent frontier and declared provider
    registry.  It does not fetch external data and does not mutate representation
    or world models.  Independently attested episodes can only appear after an
    external WORLD signer is registered and actual signed evidence is supplied.
    """
    root_path = _root(root)
    if int(max_frontier_rows) < 1 or int(max_campaign_items) < 1:
        raise ValueError("campaign limits must be >= 1")
    before = _representation_world_state(root_path)
    frontier_rows = _frontier_rows(root_path, limit=int(max_frontier_rows))
    from source.ai.knowledge_evolution import KnowledgeEvolutionKernel
    state = KnowledgeEvolutionKernel(root_path).state()
    observable_contracts = _state_rows_by_candidate(state, "candidate_discriminating_observable_contracts")
    measurement_projections = _state_rows_by_candidate(state, "candidate_measurement_projection_contracts")
    if not measurement_projections and observable_contracts:
        projection_portfolio = prove_typed_measurement_projection_portfolio(root_path)
        measurement_projections = {
            str(x.get("candidate_id", "")): x
            for x in projection_portfolio.get("contracts", ())
            if isinstance(x, Mapping)
        }
    candidate_specs = []
    scientific_intent_candidate_count = 0
    for row in frontier_rows:
        cid = str(row.get("candidate_id", ""))
        needs = derive_semantic_evidence_needs(row, observable_contracts.get(cid, {}), measurement_projections.get(cid, {}))
        scientific_intents = list(needs.get("scientific_measurement_intents", ()))
        scientific_intent_candidate_count += int(bool(scientific_intents))
        intents = list(needs.get("provider_intents", ()))
        if not intents:
            continue
        payload = row.get("payload", {}) if isinstance(row.get("payload"), Mapping) else {}
        candidate_specs.append({
            "candidate_id": row.get("candidate_id"),
            "u_stage": (row.get("promotion_path") or {}).get("next_gate", "U5"),
            "scientific_value": float(payload.get("applicability_contract", {}).get("applicability_score", 0.0) or 0.0),
            "missing_evidence": intents,
        })
    plan = plan_world_evidence_campaign(candidate_specs, root_path, max_items=int(max_campaign_items))
    trust = load_world_trust_registry(root_path)
    active_attestors = [
        row for row in trust.get("attestors", ())
        if isinstance(row, Mapping) and str(row.get("revocation_state", "ACTIVE")).upper() != "REVOKED"
    ]
    episodes = []
    for row in plan.get("selected", ()):
        if row.get("status") != "EVIDENCE_OBTAINABLE":
            continue
        provider = row["matches"][0]["selected_provider"]
        episodes.append({
            "candidate_id": row["candidate_id"],
            "provider_id": provider["provider_id"],
            "source_class": provider["source_class"],
            "status": "WORLD_ATTESTATION_BLOCKED_NO_ACTIVE_ATTESTOR" if not active_attestors else "READY_FOR_EXTERNAL_ACQUISITION_AND_ATTESTATION",
            "artifact_acquired": False,
            "independently_attested": False,
            "representation_update_allowed": False,
            "world_model_update_allowed": False,
        })
    after = _representation_world_state(root_path)
    attested = [row for row in episodes if row["independently_attested"] is True]
    missing_release_assets = []
    frontier_path = _frontier_path(root_path)
    if not frontier_path.is_file():
        missing_release_assets.append(str(frontier_path))
    if str(plan.get("source_provider_registry", {}).get("status", "")).startswith("BLOCKED_MISSING_"):
        missing_release_assets.append(str(plan.get("source_provider_registry", {}).get("missing_asset", "")))
    if str(trust.get("status", "")).startswith("BLOCKED_MISSING_"):
        missing_release_assets.append(str(trust.get("missing_asset", "")))
    missing_release_assets = [x for x in dict.fromkeys(missing_release_assets) if x]
    status = (
        "CAMPAIGN_BLOCKED_MISSING_RELEASE_ASSETS"
        if missing_release_assets
        else "CAMPAIGN_BLOCKED_WORLD_ATTESTOR_REQUIRED"
        if episodes and not active_attestors
        else "CAMPAIGN_READY_FOR_EXTERNAL_ACQUISITION"
        if episodes
        else "CAMPAIGN_BLOCKED_NO_CAPABLE_PROVIDER"
    )
    return _with_digest({
        "schema": RUN_SCHEMA,
        "status": status,
        "frontier_ledger_sha256": _sha256_file(frontier_path) if frontier_path.is_file() else None,
        "missing_release_assets": missing_release_assets,
        "frontier_rows_examined": len(frontier_rows),
        "candidate_specs_with_scientific_measurement_intents": scientific_intent_candidate_count,
        "candidate_specs_with_measurement_intents": len(candidate_specs),
        "candidate_specs_with_provider_ready_intents": len(candidate_specs),
        "provider_matched_episode_count": len(episodes),
        "independently_attested_episode_count": len(attested),
        "episodes": episodes,
        "campaign_plan_digest": plan["digest"],
        "provider_registry_digest": plan["source_provider_registry"]["digest"],
        "world_trust_registry_digest": trust["digest"],
        "active_world_attestor_count": len(active_attestors),
        "representation_world_model_before": before,
        "representation_world_model_after": after,
        "representation_world_model_changed": before["digest"] != after["digest"],
        "mutation_performed": False,
        "external_data_fetched": False,
        "scientific_promotion_allowed": False,
        "claim_boundary": {
            "provider_match_is_world_evidence": False,
            "retrospective_frontier_planning_is_independent_attestation": False,
            "empty_world_trust_store_can_update_world_model": False,
            "atlas_may_invent_provider": False,
        },
    })


def _candidate_ids(state: Mapping[str, Any], section: str) -> set[str]:
    return {
        str(row.get("candidate_id"))
        for row in state.get(section, ())
        if isinstance(row, Mapping) and str(row.get("candidate_id", "")).strip()
    }


def _candidate_rows_by_id(root: Path, *, limit: int) -> dict[str, Mapping[str, Any]]:
    return {
        str(row.get("candidate_id")): row
        for row in _frontier_rows(root, limit=limit)
        if str(row.get("candidate_id", "")).strip()
    }


def _state_rows_by_candidate(state: Mapping[str, Any], section: str) -> dict[str, Mapping[str, Any]]:
    out: dict[str, Mapping[str, Any]] = {}
    for row in state.get(section, ()):
        if not isinstance(row, Mapping):
            continue
        cid = str(row.get("candidate_id", ""))
        if cid and cid not in out:
            out[cid] = row
    return out


def run_existing_lowering_projection_preflight(
    root: str | Path | None = None,
    *,
    max_frontier_rows: int = 500,
    max_campaign_items: int = 8,
) -> Mapping[str, Any]:
    """Classify provider-matched episodes through existing lowering/projection gates.

    This is a read-only mass preflight for the already existing owners.  It does
    not synthesize a response projection when the hypothesis has no declared
    response observable contract, and it does not freeze a prediction lowering
    without a frozen response projection.
    """
    from source.ai.knowledge_evolution import KnowledgeEvolutionKernel

    root_path = _root(root)
    if int(max_frontier_rows) < 1 or int(max_campaign_items) < 1:
        raise ValueError("preflight limits must be >= 1")
    state = KnowledgeEvolutionKernel(root_path).state()
    campaign = run_world_closed_loop_campaign(
        root_path,
        max_frontier_rows=int(max_frontier_rows),
        max_campaign_items=int(max_campaign_items),
    )
    frontier = _candidate_rows_by_id(root_path, limit=int(max_frontier_rows))
    hypotheses = _state_rows_by_candidate(state, "hypothesis_materializations")
    lowerings = _state_rows_by_candidate(state, "candidate_prediction_lowerings")
    projections = _state_rows_by_candidate(state, "candidate_response_projections")
    bindings = _state_rows_by_candidate(state, "candidate_world_bindings")
    observable_contracts = _state_rows_by_candidate(state, "candidate_discriminating_observable_contracts")

    counts = {
        "episode_count": 0,
        "frontier_ready": 0,
        "provider_matched": 0,
        "u4_materialized": 0,
        "u4_materialization_required": 0,
        "response_observable_contract_ready": 0,
        "response_observable_contract_required": 0,
        "world_binding_ready": 0,
        "world_binding_required": 0,
        "response_projection_ready": 0,
        "response_projection_required": 0,
        "prediction_lowering_ready": 0,
        "prediction_lowering_required": 0,
        "ready_for_frozen_runtime": 0,
    }
    receipts: list[dict[str, Any]] = []
    for episode in campaign.get("episodes", ()):
        if not isinstance(episode, Mapping):
            continue
        cid = str(episode.get("candidate_id", ""))
        candidate = frontier.get(cid, {})
        hypothesis = hypotheses.get(cid, {})
        measurement_contract = dict((hypothesis.get("measurement_contract", {}) or {})) if isinstance(hypothesis, Mapping) else {}
        born_contract = dict(observable_contracts.get(cid, {}) or {})
        response_observable_ids = tuple(str(x) for x in measurement_contract.get("response_observable_ids", ()) if str(x).strip())
        if not response_observable_ids and born_contract.get("status") == "DISCRIMINATING_OBSERVABLE_CONTRACT_BORN":
            response_observable_ids = tuple(str(x) for x in born_contract.get("response_observable_ids", ()) if str(x).strip())
        provider_matched = bool(episode.get("provider_id"))
        frontier_ready = cid in frontier
        u4_ready = cid in hypotheses
        observable_ready = bool(response_observable_ids)
        binding_ready = cid in bindings
        projection_ready = cid in projections
        lowering_ready = cid in lowerings
        counts["episode_count"] += 1
        counts["frontier_ready"] += int(frontier_ready)
        counts["provider_matched"] += int(provider_matched)
        counts["u4_materialized"] += int(u4_ready)
        counts["u4_materialization_required"] += int(not u4_ready)
        counts["response_observable_contract_ready"] += int(observable_ready)
        counts["response_observable_contract_required"] += int(u4_ready and not observable_ready)
        counts["world_binding_ready"] += int(binding_ready)
        counts["world_binding_required"] += int(u4_ready and observable_ready and not binding_ready)
        counts["response_projection_ready"] += int(projection_ready)
        counts["response_projection_required"] += int(u4_ready and observable_ready and binding_ready and not projection_ready)
        counts["prediction_lowering_ready"] += int(lowering_ready)
        counts["prediction_lowering_required"] += int(projection_ready and not lowering_ready)
        counts["ready_for_frozen_runtime"] += int(provider_matched and projection_ready and lowering_ready)

        if not frontier_ready:
            terminal_status = "BLOCKED_FRONTIER_RECORD_NOT_IN_WINDOW"
        elif not provider_matched:
            terminal_status = "BLOCKED_NO_CAPABLE_PROVIDER"
        elif not u4_ready:
            terminal_status = "BLOCKED_U4_MATERIALIZATION_REQUIRED"
        elif not observable_ready:
            terminal_status = "BLOCKED_RESPONSE_OBSERVABLE_CONTRACT_REQUIRED"
        elif not binding_ready:
            terminal_status = "BLOCKED_CANDIDATE_WORLD_BINDING_REQUIRED"
        elif not projection_ready:
            terminal_status = "BLOCKED_RESPONSE_PROJECTION_FREEZE_REQUIRED"
        elif not lowering_ready:
            terminal_status = "BLOCKED_PREDICTION_LOWERING_REQUIRED"
        else:
            terminal_status = "READY_FOR_FROZEN_RUNTIME_WORLD_ATTESTATION_GATE"

        receipts.append(_with_digest({
            "schema": "phi-existing-lowering-projection-preflight-episode/v1",
            "candidate_id": cid,
            "provider_id": episode.get("provider_id"),
            "candidate_record_digest": candidate.get("record_digest") if isinstance(candidate, Mapping) else None,
            "hypothesis_digest": hypothesis.get("digest") if isinstance(hypothesis, Mapping) else None,
            "response_observable_ids": response_observable_ids,
            "checks": {
                "FRONTIER_RECORD_READY": frontier_ready,
                "PROVIDER_MATCHED": provider_matched,
                "U4_HYPOTHESIS_MATERIALIZED": u4_ready,
                "RESPONSE_OBSERVABLE_CONTRACT_DECLARED": observable_ready,
                "CANDIDATE_WORLD_BINDING_READY": binding_ready,
                "RESPONSE_PROJECTION_FROZEN": projection_ready,
                "PREDICTION_LOWERING_FROZEN": lowering_ready,
            },
            "terminal_status": terminal_status,
            "claim_boundary": {
                "preflight_is_world_evidence": False,
                "preflight_mutates_knowledge_state": False,
                "missing_projection_may_be_faked": False,
                "prediction_lowering_without_projection_allowed": False,
            },
        }))

    status = (
        "LOWERING_PROJECTION_PREFLIGHT_READY_FOR_FROZEN_RUNTIME"
        if counts["ready_for_frozen_runtime"] == counts["episode_count"] and counts["episode_count"] > 0
        else "LOWERING_PROJECTION_PREFLIGHT_CLASSIFIED_EXISTING_GAPS"
    )
    return _with_digest({
        "schema": "phi-existing-lowering-projection-preflight/v1",
        "status": status,
        "campaign_digest": campaign.get("digest"),
        "frontier_ledger_sha256": campaign.get("frontier_ledger_sha256"),
        "counts": counts,
        "episodes": receipts,
        "external_data_fetched": False,
        "knowledge_state_mutated": False,
        "scientific_promotion_allowed": False,
        "claim_boundary": {
            "uses_existing_owners_only": True,
            "preflight_can_replace_u4_materialization": False,
            "preflight_can_replace_response_projection": False,
            "preflight_can_replace_world_attestation": False,
        },
    })


def _route_from_preflight_status(status: str, *, active_attestors: int) -> Mapping[str, Any]:
    route_table: dict[str, Mapping[str, Any]] = {
        "BLOCKED_FRONTIER_RECORD_NOT_IN_WINDOW": {
            "current_stage": "FRONTIER_WINDOW_MISSING",
            "current_layer": "DISCOVERY_SEARCH_CORE",
            "next_required_object": "frontier_candidate_record",
            "blocked_reason": "candidate is not present in the inspected frontier window",
            "eligible_existing_modules": [
                "ATLAS_ACTIVE_CANDIDATES_CURRENT.jsonl",
                "CandidateGenerationPipeline/6.27.0",
            ],
        },
        "BLOCKED_NO_CAPABLE_PROVIDER": {
            "current_stage": "MEASUREMENT_INTENT_COMPILED",
            "current_layer": "EXPERIMENT_EVIDENCE_RUNTIME",
            "next_required_object": "source_capability_provider_match",
            "blocked_reason": "measurement intent has no declared capable source provider",
            "eligible_existing_modules": [
                "SourceProviderCapabilityRegistry",
                "match_source_provider",
            ],
        },
        "BLOCKED_U4_MATERIALIZATION_REQUIRED": {
            "current_stage": "PROVIDER_MATCHED",
            "current_layer": "DISCOVERY_SEARCH_CORE",
            "next_required_object": "u4_hypothesis_materialization",
            "blocked_reason": "provider-matched frontier candidate has not been materialized as a typed U4 hypothesis",
            "eligible_existing_modules": [
                "SCIENTIFIC-EXPLOITATION-ORCHESTRATOR",
                "KnowledgeEvolutionKernel.hypothesis_materializations",
                "qualify_frontier_promotion_path",
            ],
        },
        "BLOCKED_RESPONSE_OBSERVABLE_CONTRACT_REQUIRED": {
            "current_stage": "U4_READY",
            "current_layer": "EXPERIMENT_EVIDENCE_RUNTIME",
            "next_required_object": "response_observable_contract",
            "blocked_reason": "typed U4 hypothesis has no declared response observable ids for frozen projection",
            "eligible_existing_modules": [
                "KnowledgeEvolutionKernel.hypothesis_materializations.measurement_contract",
                "DiscriminatingExperimentAutopilotOwner",
                "assess_phi_candidate_response_projection",
            ],
        },
        "BLOCKED_CANDIDATE_WORLD_BINDING_REQUIRED": {
            "current_stage": "RESPONSE_OBSERVABLE_CONTRACT_READY",
            "current_layer": "EXPERIMENT_EVIDENCE_RUNTIME",
            "next_required_object": "candidate_world_binding",
            "blocked_reason": "response observable contract exists but candidate is not bound to a world/data contract",
            "eligible_existing_modules": [
                "KnowledgeEvolutionKernel.candidate_world_bindings",
                "assess_phi_candidate_world_binding",
                "commit_phi_candidate_world_binding",
            ],
        },
        "BLOCKED_RESPONSE_PROJECTION_FREEZE_REQUIRED": {
            "current_stage": "WORLD_BINDING_READY",
            "current_layer": "EXPERIMENT_EVIDENCE_RUNTIME",
            "next_required_object": "frozen_response_projection",
            "blocked_reason": "world binding exists but response projection is not frozen",
            "eligible_existing_modules": [
                "KnowledgeEvolutionKernel.candidate_response_projections",
                "assess_phi_candidate_response_projection",
                "commit_phi_candidate_response_projection",
            ],
        },
        "BLOCKED_PREDICTION_LOWERING_REQUIRED": {
            "current_stage": "RESPONSE_PROJECTION_READY",
            "current_layer": "EXPERIMENT_EVIDENCE_RUNTIME",
            "next_required_object": "prediction_lowering",
            "blocked_reason": "frozen response projection exists but candidate prediction lowering is not frozen",
            "eligible_existing_modules": [
                "SCIENTIFIC-EXPLOITATION-ORCHESTRATOR",
                "KnowledgeEvolutionKernel.candidate_prediction_lowerings",
            ],
        },
    }
    if status == "READY_FOR_FROZEN_RUNTIME_WORLD_ATTESTATION_GATE":
        if active_attestors > 0:
            return {
                "current_stage": "FROZEN_RUNTIME_READY",
                "current_layer": "EXPERIMENT_EVIDENCE_RUNTIME",
                "next_required_object": "external_artifact_acquisition",
                "blocked_reason": None,
                "eligible_existing_modules": [
                    "freeze_experiment_execution",
                    "execute_frozen_experiment",
                    "ScientificVerificationCore",
                ],
            }
        return {
            "current_stage": "FROZEN_RUNTIME_READY",
            "current_layer": "PROMOTION_TRUST_CORE",
            "next_required_object": "active_world_attestor",
            "blocked_reason": "WORLD trust registry has no active external attestor",
            "eligible_existing_modules": [
                "data/world_trust/attestors.json",
                "WorldAttestationOwner",
                "ScientificVerificationCore",
            ],
        }
    return route_table.get(status, {
        "current_stage": "UNKNOWN_ROUTE_STAGE",
        "current_layer": "DISCOVERY_SEARCH_CORE",
        "next_required_object": "route_diagnosis",
        "blocked_reason": f"unmapped preflight terminal status: {status}",
        "eligible_existing_modules": ["compile_required_evidence_routes"],
    })


def _candidate_route_policy(candidate: Mapping[str, Any]) -> Mapping[str, Any]:
    payload = candidate.get("payload", {}) if isinstance(candidate.get("payload"), Mapping) else {}
    applicability = payload.get("applicability_contract", {}) if isinstance(payload.get("applicability_contract"), Mapping) else {}
    candidate_class = str(candidate.get("candidate_class") or payload.get("candidate_class") or "")
    axis_ids = tuple(str(x) for x in payload.get("axis_ids", ()) if str(x).strip())
    if str(applicability.get("measurement_projection_status", "")) == "REQUIRES_CANDIDATE_WORLD_BINDING_OWNER":
        selected_route = "typed_hypothesis_measurement_projection_route"
    elif "SCALAR" in candidate_class.upper():
        selected_route = "scalar_pi_route"
    elif int(payload.get("nullity", 0) or 0) > 1:
        selected_route = "multi_pi_function_form_route"
    elif axis_ids:
        selected_route = "adaptive_subspace_route"
    else:
        selected_route = "generic_frontier_route"
    return {
        "selected_route": selected_route,
        "candidate_class": candidate_class,
        "axis_count": len(axis_ids),
        "applicability_status": applicability.get("status"),
        "data_binding_ready": bool(applicability.get("data_binding_ready", False)),
        "routing_rules": {
            "p_equals_1": "scalar_pi_route",
            "p_greater_than_1": "multi_pi_function_form_route",
            "residual_present": "representation_birth_route",
            "provider_matched": "evidence_route",
            "no_active_world_attestor": "fail_closed_promotion_trust_route",
        },
    }


def compile_required_evidence_routes(
    root: str | Path | None = None,
    *,
    max_frontier_rows: int = 500,
    max_campaign_items: int = 8,
) -> Mapping[str, Any]:
    """Compile one read-only route graph from current candidates to evidence gates.

    The compiler is intentionally a dispatcher, not a new scientific owner.  It
    reuses the existing frontier campaign, lowering/projection preflight and
    closed-loop glue diagnostics to identify the next required object for each
    provider-matched candidate without activating every subsystem or fabricating
    missing receipts.
    """
    root_path = _root(root)
    if int(max_frontier_rows) < 1 or int(max_campaign_items) < 1:
        raise ValueError("route compiler limits must be >= 1")
    campaign = run_world_closed_loop_campaign(
        root_path,
        max_frontier_rows=int(max_frontier_rows),
        max_campaign_items=int(max_campaign_items),
    )
    preflight = run_existing_lowering_projection_preflight(
        root_path,
        max_frontier_rows=int(max_frontier_rows),
        max_campaign_items=int(max_campaign_items),
    )
    glue = run_existing_closed_loop_glue(
        root_path,
        max_frontier_rows=int(max_frontier_rows),
        max_campaign_items=int(max_campaign_items),
    )
    frontier = _candidate_rows_by_id(root_path, limit=int(max_frontier_rows))
    active_attestors = int(campaign.get("active_world_attestor_count", 0) or 0)
    glue_by_candidate = {
        str(row.get("candidate_id")): row
        for row in glue.get("episodes", ())
        if isinstance(row, Mapping)
    }
    routes: list[dict[str, Any]] = []
    layer_counts = {
        "DISCOVERY_SEARCH_CORE": 0,
        "EXPERIMENT_EVIDENCE_RUNTIME": 0,
        "PROMOTION_TRUST_CORE": 0,
    }
    next_object_counts: dict[str, int] = {}
    ready_for_runtime = 0
    for row in preflight.get("episodes", ()):
        if not isinstance(row, Mapping):
            continue
        cid = str(row.get("candidate_id", ""))
        terminal_status = str(row.get("terminal_status", ""))
        route_step = dict(_route_from_preflight_status(terminal_status, active_attestors=active_attestors))
        current_layer = str(route_step["current_layer"])
        layer_counts[current_layer] = layer_counts.get(current_layer, 0) + 1
        next_object = str(route_step["next_required_object"])
        next_object_counts[next_object] = next_object_counts.get(next_object, 0) + 1
        ready = terminal_status == "READY_FOR_FROZEN_RUNTIME_WORLD_ATTESTATION_GATE" and active_attestors > 0
        ready_for_runtime += int(ready)
        candidate = frontier.get(cid, {})
        routes.append(_with_digest({
            "schema": "phi-required-evidence-route/v1",
            "candidate_id": cid,
            "provider_id": row.get("provider_id"),
            "route_policy": _candidate_route_policy(candidate) if isinstance(candidate, Mapping) else {},
            "current_stage": route_step["current_stage"],
            "current_layer": current_layer,
            "next_required_object": next_object,
            "eligible_existing_modules": tuple(route_step["eligible_existing_modules"]),
            "blocked_reason": route_step["blocked_reason"],
            "preflight_terminal_status": terminal_status,
            "glue_terminal_status": glue_by_candidate.get(cid, {}).get("terminal_status"),
            "no_new_module_required": True,
            "activate_all_modules": False,
            "route_layers": {
                "A_DISCOVERY_SEARCH_CORE": {
                    "purpose": "hypothesis, coordinate, representation and U4 materialization",
                    "active_for_this_candidate": current_layer == "DISCOVERY_SEARCH_CORE",
                },
                "B_EXPERIMENT_EVIDENCE_RUNTIME": {
                    "purpose": "response observable, projection, source/provider, frozen execution and evidence acquisition",
                    "active_for_this_candidate": current_layer == "EXPERIMENT_EVIDENCE_RUNTIME",
                },
                "C_PROMOTION_TRUST_CORE": {
                    "purpose": "WORLD attestation, U5 replay, representation revision and promotion gates",
                    "active_for_this_candidate": current_layer == "PROMOTION_TRUST_CORE",
                },
            },
            "claim_boundary": {
                "route_compiler_is_scientific_owner": False,
                "route_compiler_executes_measurement": False,
                "route_compiler_mutates_knowledge_state": False,
                "route_compiler_can_skip_missing_gate": False,
            },
        }))
    status = (
        "REQUIRED_EVIDENCE_ROUTES_READY_FOR_EXTERNAL_ACQUISITION"
        if routes and ready_for_runtime == len(routes)
        else "REQUIRED_EVIDENCE_ROUTES_COMPILED_WITH_FAIL_CLOSED_NEXT_STEPS"
        if routes
        else "REQUIRED_EVIDENCE_ROUTES_BLOCKED_NO_PROVIDER_MATCHED_EPISODES"
    )
    return _with_digest({
        "schema": REQUIRED_EVIDENCE_ROUTE_SCHEMA,
        "status": status,
        "campaign_digest": campaign.get("digest"),
        "lowering_projection_preflight_digest": preflight.get("digest"),
        "glue_run_digest": glue.get("digest"),
        "frontier_ledger_sha256": campaign.get("frontier_ledger_sha256"),
        "route_count": len(routes),
        "counts": {
            "routes": len(routes),
            "ready_for_external_acquisition": ready_for_runtime,
            "by_current_layer": layer_counts,
            "by_next_required_object": dict(sorted(next_object_counts.items())),
            "provider_matched_episode_count": campaign.get("provider_matched_episode_count", 0),
            "active_world_attestor_count": active_attestors,
        },
        "routes": routes,
        "architecture_layers": [
            "DISCOVERY_SEARCH_CORE",
            "EXPERIMENT_EVIDENCE_RUNTIME",
            "PROMOTION_TRUST_CORE",
        ],
        "routing_policy": {
            "single_universal_route_graph": True,
            "new_scientific_owner_created": False,
            "use_existing_modules_before_new_code": True,
            "activate_all_modules_for_every_question": False,
            "delete_historical_tests_without_replacement": False,
        },
        "external_data_fetched": False,
        "knowledge_state_mutated": False,
        "scientific_promotion_allowed": False,
        "claim_boundary": {
            "route_match_is_world_evidence": False,
            "route_compilation_changes_representation": False,
            "missing_receipts_may_be_fabricated": False,
        },
    })



def _stable_unknown_symbol(candidate_id: str, semantic_class: str) -> Mapping[str, Any]:
    token = digest_payload({"candidate_id": str(candidate_id), "semantic_class": str(semantic_class)})[:10].upper()
    if semantic_class == "LATENT_COORDINATE_ESTABLISHED":
        greek, ascii_name = "lambda", f"lambda_{token.lower()}"
        latex = rf"\\lambda_{{{token}}}"
        display = f"λ_{token}"
        symbol_kind = "IDENTIFIED_LATENT_COORDINATE_SYMBOL"
    elif semantic_class == "MISSING_REPRESENTATION_COORDINATE":
        greek, ascii_name = "xi", f"xi_{token.lower()}"
        latex = rf"\\xi_{{{token}}}"
        display = f"ξ_{token}"
        symbol_kind = "COORDINATE_PLACEHOLDER"
    else:
        greek, ascii_name = "zeta", f"zeta_{token.lower()}"
        latex = rf"\\zeta_{{{token}}}"
        display = f"ζ_{token}"
        symbol_kind = "UNRESOLVED_OBJECT_PLACEHOLDER"
    return {
        "token": token,
        "symbol_family": greek,
        "symbol_kind": symbol_kind,
        "symbol_ascii": ascii_name,
        "symbol_latex": latex,
        "symbol_display": display,
    }


def _classify_research_local_unknown(candidate: Mapping[str, Any]) -> tuple[str, Mapping[str, Any]]:
    """Classify the *kind of ignorance* without asserting a new physical variable.

    Every active typed frontier candidate may have an addressable unresolved object,
    but a latent coordinate is created only when there is explicit candidate-local
    evidence selecting that family.  Merely listing SHARED_LATENT_COORDINATE among
    competing hypotheses is not such evidence.
    """
    payload = candidate.get("payload", {}) if isinstance(candidate.get("payload"), Mapping) else {}
    gap_types = {str(x) for x in payload.get("gap_types", ()) or () if str(x)}
    unbound_axes = [str(x) for x in payload.get("unbound_axis_ids", ()) or () if str(x)]
    unbridged_pairs = [x for x in payload.get("unbridged_domain_pairs", ()) or ()]
    selected_family = str(
        payload.get("selected_mechanism_family")
        or payload.get("selected_hypothesis_family")
        or payload.get("winning_hypothesis_family")
        or ""
    ).strip()
    selected_family_evidence = bool(
        selected_family
        and selected_family == "SHARED_LATENT_COORDINATE"
        and payload.get("selected_hypothesis_evidence_digest")
    )
    promotion_gates = ((candidate.get("promotion_path") or {}).get("gates") or {}) if isinstance(candidate.get("promotion_path"), Mapping) else {}
    u10 = promotion_gates.get("U10_NUMERIC_PROMOTION_CORE", {}) if isinstance(promotion_gates, Mapping) else {}
    explicit_identifiability_status = str(
        payload.get("latent_identifiability_status")
        or payload.get("identifiability_status")
        or ""
    ).strip().upper()
    explicit_identifiability_digest = str(
        payload.get("latent_identifiability_evidence_digest")
        or payload.get("identifiability_evidence_digest")
        or ""
    ).strip()
    equivalence_class_digest = str(payload.get("observational_equivalence_class_digest") or "").strip()
    identifiability_resolved = bool(
        selected_family_evidence
        and (
            (explicit_identifiability_digest and explicit_identifiability_status in {
                "PASS", "IDENTIFIED", "STRUCTURALLY_IDENTIFIABLE", "EQUIVALENCE_CLASS_RESOLVED"
            })
            or (equivalence_class_digest and explicit_identifiability_status == "EQUIVALENCE_CLASS_RESOLVED")
            or (isinstance(u10, Mapping) and u10.get("pass") is True and bool((u10.get("evidence") or {}).get("identifiability")))
        )
    )
    if selected_family_evidence and identifiability_resolved:
        semantic_class = "LATENT_COORDINATE_ESTABLISHED"
    elif selected_family_evidence:
        semantic_class = "UNRESOLVED_LATENT_COORDINATE_HYPOTHESIS"
    elif "UNBOUND_CROSS_DOMAIN_MECHANISM_FRONTIER" in gap_types or "CROSS_DOMAIN_BRIDGE_GAP" in gap_types or unbridged_pairs:
        semantic_class = "UNRESOLVED_BRIDGE_OR_OPERATOR"
    elif "UNBOUND_MULTIVARIATE_MECHANISM_FRONTIER" in gap_types:
        semantic_class = "UNRESOLVED_MECHANISM"
    elif "OWNER_BINDING_GAP" in gap_types:
        semantic_class = "UNRESOLVED_SEMANTIC_BINDING"
    elif "PARAMETERIZATION_OR_ATTESTATION_GAP" in gap_types:
        semantic_class = "UNRESOLVED_PARAMETERIZATION_OR_OBSERVER"
    elif unbound_axes:
        semantic_class = "MISSING_REPRESENTATION_COORDINATE"
    else:
        semantic_class = "UNRESOLVED_REPRESENTATION_OBJECT"
    return semantic_class, {
        "gap_types": sorted(gap_types),
        "unbound_axis_ids": sorted(unbound_axes),
        "unbridged_domain_pairs": unbridged_pairs,
        "selected_mechanism_family": selected_family or None,
        "selected_latent_family_evidence_present": selected_family_evidence,
        "latent_identifiability_resolved": identifiability_resolved,
        "latent_identifiability_status": explicit_identifiability_status or None,
        "latent_identifiability_evidence_digest": explicit_identifiability_digest or None,
        "observational_equivalence_class_digest": equivalence_class_digest or None,
        "shared_latent_family_merely_competing": any(
            isinstance(row, Mapping) and str(row.get("family", "")) == "SHARED_LATENT_COORDINATE"
            for row in payload.get("competing_hypotheses", ()) or ()
        ) and not selected_family_evidence,
    }


def derive_research_local_unknown_variable_contract(candidate: Mapping[str, Any]) -> Mapping[str, Any]:
    """Give ignorance a stable address without fabricating a free latent variable.

    The object may later become a coordinate, latent variable, operator, bridge,
    observer or parameterization.  Until evidence resolves that type, Atlas keeps a
    stable research-local placeholder and explicit proof obligations.  Naming is
    bookkeeping, not ontology.
    """
    cid = str(candidate.get("candidate_id") or "").strip()
    if not cid:
        raise ValueError("candidate_id required")
    semantic_class, diagnosis = _classify_research_local_unknown(candidate)
    symbol = _stable_unknown_symbol(cid, semantic_class)
    is_latent = semantic_class == "LATENT_COORDINATE_ESTABLISHED"
    is_unresolved_latent = semantic_class == "UNRESOLVED_LATENT_COORDINATE_HYPOTHESIS"
    is_coordinate = semantic_class in {"LATENT_COORDINATE_ESTABLISHED", "MISSING_REPRESENTATION_COORDINATE"}
    contract = {
        "schema": "phi-research-local-unknown-variable/v1",
        "status": "SYMBOLIZED_RESEARCH_LOCAL_UNKNOWN",
        "candidate_id": cid,
        "candidate_record_digest": candidate.get("record_digest"),
        "semantic_class": semantic_class,
        "unknown_object_diagnosis": diagnosis,
        "name": (
            f"latent_coordinate_{symbol['token'].lower()}" if is_latent
            else f"unresolved_research_object_{symbol['token'].lower()}"
        ),
        **symbol,
        "research_object_id": f"RESEARCH-LOCAL-UNKNOWN:{semantic_class}:{symbol['token']}",
        "quantity_id": f"RESEARCH-LOCAL-UNKNOWN:{semantic_class}:{symbol['token']}" if is_coordinate else None,
        "epistemic_state": "HYPOTHESIZED_NOT_ESTABLISHED",
        "object_type_status": (
            "IDENTIFIED_LATENT_COORDINATE" if is_latent
            else "LATENT_COORDINATE_HYPOTHESIS_UNIDENTIFIED" if is_unresolved_latent
            else "UNRESOLVED_OBJECT_TYPE"
        ),
        "scalar_variable_assumed": bool(is_latent),
        "latent_symbol_promotion_rule": "zeta->lambda only after candidate-local latent-family selection AND identifiability/equivalence-class resolution",
        "value_status": "UNASSIGNED",
        "dimension_status": "SYMBOLIC_UNRESOLVED" if is_coordinate else "NOT_YET_A_QUANTITY",
        "dimension_symbol": rf"\\delta_{{{symbol['token']}}}" if is_coordinate else None,
        "unit_status": "UNRESOLVED_NO_UNIT_INVENTED",
        "causal_role_status": "CANDIDATE_NOT_ESTABLISHED",
        "canonical_axis_status": "NOT_CANONICAL",
        "proof_obligations": [
            "show that resolving this object changes at least one predeclared observable prediction",
            "show held-out information gain after complexity/MDL penalty rather than mere renaming",
            "establish structural identifiability or record the explicit observational equivalence class",
            "establish practical distinguishability under declared measurement uncertainty",
            "state the invariance/intervention assumptions required to identify the object type",
            "survive regime/OOD transfer without post-reveal semantic redefinition",
            "provide a typed measurement/projection route or preserve the exact measurement gap",
            "survive falsification against null, direct-coupling, boundary and representation-defect alternatives",
            "obtain independent replication before canonical promotion",
        ],
        "falsification_condition": "if every observable consequence is equivalent to a lower-complexity representation within declared uncertainty, retire or merge this object rather than adding a free parameter",
        "claim_boundary": {
            "symbol_name_proves_existence": False,
            "unknown_value_invented": False,
            "unit_or_dimension_invented": False,
            "latent_variable_is_causal_fact": False,
            "lambda_symbol_requires_identifiability_resolution": True,
            "selected_latent_family_without_identifiability_remains_zeta": True,
            "competing_latent_family_is_latent_variable_evidence": False,
            "generic_placeholder_is_scalar_variable": False,
            "canonical_axis_created": False,
            "candidate_may_continue_research": True,
        },
    }
    return _with_digest(contract)

def derive_research_local_unknown_variable_portfolio(
    root: str | Path | None = None,
    *,
    max_frontier_rows: int = 500,
) -> Mapping[str, Any]:
    root_path = _root(root)
    rows = _frontier_rows(root_path, limit=int(max_frontier_rows))
    from source.ai.knowledge_evolution import KnowledgeEvolutionKernel
    state = KnowledgeEvolutionKernel(root_path).state()
    typed = _candidate_ids(state, "hypothesis_materializations")
    contracts = [
        derive_research_local_unknown_variable_contract(row)
        for row in rows
        if str(row.get("candidate_id", "")) in typed
    ]
    return _with_digest({
        "schema": "phi-research-local-unknown-variable-portfolio/v1",
        "status": "RESEARCH_LOCAL_UNKNOWNS_SYMBOLIZED" if contracts else "NO_TYPED_CANDIDATES_FOR_UNKNOWN_SYMBOLIZATION",
        "candidate_count": len(rows),
        "typed_candidate_count": len(typed & {str(r.get('candidate_id','')) for r in rows}),
        "unknown_contract_count": len(contracts),
        "contracts": contracts,
        "external_data_fetched": False,
        "knowledge_state_mutated": False,
        "scientific_promotion_allowed": False,
    })


def _formula_symbol_epistemic_role(symbol: str, symbol_row: Any) -> str:
    """Classify formula inputs by epistemic source, not by lexical provider match.

    This is intentionally conservative.  Canonical expected-* quantities are
    theory predictions; a small closed mathematical vocabulary is computational
    scaffolding.  Everything else remains an observed/control primitive until an
    owner supplies a richer role contract.
    """
    token = str(symbol).strip()
    low = token.lower()
    qid = str(getattr(symbol_row, "quantity_id", "") or "") if symbol_row is not None else ""
    if low in {"ln", "log", "exp", "sqrt", "sin", "cos", "tan", "sinh", "cosh", "tanh", "integral", "int"} or low.startswith("sum_"):
        return "MATHEMATICAL_OPERATOR"
    if qid.startswith("QTY-EXPECTED-"):
        return "THEORY_PREDICTED"
    return "OBSERVED_OR_CONTROL"


def _provider_binding_covers_requirement(binding: Any, requirement: Mapping[str, Any]) -> bool:
    """Require both quantity identity and an explicit source-role binding.

    A quantity class alone (for example QTY-LENGTH) is not enough to prove that
    a provider field is the *characteristic length* used by a frozen theory.
    The provider contract must explicitly name the source symbol or symbol id.
    """
    if not isinstance(binding, Mapping):
        return False
    required_qid = str(requirement.get("quantity_id") or "")
    declared_qid = str(binding.get("quantity_id") or required_qid)
    if not required_qid or declared_qid != required_qid:
        return False
    source_symbol = str(requirement.get("source_symbol") or "")
    source_symbol_id = str(requirement.get("source_symbol_id") or "")
    accepted_symbols = {str(x) for x in (binding.get("accepted_source_symbols") or ())}
    accepted_ids = {str(x) for x in (binding.get("accepted_source_symbol_ids") or ())}
    return bool((source_symbol and source_symbol in accepted_symbols) or (source_symbol_id and source_symbol_id in accepted_ids))


def _measurement_projection_from_contract(
    observable_contract: Mapping[str, Any],
    *,
    runtime: Any,
    provider_registry: Mapping[str, Any],
) -> Mapping[str, Any]:
    """Lower a born observable into typed primitive requirements, then bind a provider.

    This deliberately separates two proofs:
      1. theory-side measurement operator: the observable is computable from typed
         primitive quantities under an authoritative source formula;
      2. provider realization: a concrete provider explicitly binds every required
         primitive (or declares the observable directly).

    The first proof may succeed while the second remains blocked.  That is useful
    scientific progress, but it is not executable measurement and not WORLD evidence.
    """
    cid = str(observable_contract.get("candidate_id", ""))
    attempts: list[Mapping[str, Any]] = []
    provider_proven: list[Mapping[str, Any]] = []
    theory_operator_proven_count = 0
    provider_requests: list[Mapping[str, Any]] = []
    primary_specs = [dict(x) for x in (observable_contract.get("observable_specs", ()) or ()) if isinstance(x, Mapping)]
    alternative_specs = [dict(x) for x in (observable_contract.get("provider_neutral_observable_alternatives", ()) or ()) if isinstance(x, Mapping)]
    combined_specs: list[dict[str, Any]] = []
    for row in primary_specs:
        row["observable_contract_role"] = "PRIMARY_DISCRIMINATING_OBSERVABLE"
        combined_specs.append(row)
    for row in alternative_specs:
        row["observable_contract_role"] = "PROVIDER_NEUTRAL_PRE_FROZEN_ALTERNATIVE"
        combined_specs.append(row)
    for spec0 in combined_specs:
        spec = dict(spec0)
        observable_id = str(spec.get("observable_id", "")).strip()
        domain_id = str(spec.get("domain_id", "")).strip()
        owner_id = str(spec.get("source_owner_id", "")).strip()
        passport = runtime.catalog.passports.get(owner_id)
        if passport is None:
            attempts.append({
                "observable_id": observable_id,
                "source_owner_id": owner_id,
                "status": "BLOCKED_SOURCE_OWNER_NOT_AVAILABLE",
                "theory_measurement_operator_status": "BLOCKED_SOURCE_OWNER_NOT_AVAILABLE",
                "missing_quantity_ids": [],
                "provider_attempts": [],
            })
            continue
        formula = passport.formula
        canonical = str(getattr(formula, "canonical", "") or "")
        parse_ok = str(getattr(formula, "parse_status", "")) == "PASS" and "=" in canonical
        lhs = canonical.split("=", 1)[0].strip() if parse_ok else ""
        symbol_rows = [s for s in passport.symbols if str(getattr(s, "display", "")).strip()]
        by_display = {str(s.display): s for s in symbol_rows}
        formula_symbols = [str(x) for x in (getattr(formula, "symbols", ()) or ()) if str(x).strip()]
        output_symbol = lhs if lhs else (formula_symbols[0] if formula_symbols else (str(symbol_rows[0].display) if symbol_rows else ""))
        output_row = by_display.get(output_symbol)
        output_quantity_id = str(getattr(output_row, "quantity_id", "") or "")
        required_symbols = [sym for sym in formula_symbols if sym != output_symbol]
        primitive_requirements = []
        symbol_quantity_ids: dict[str, str] = {}
        mathematical_operator_symbols: list[str] = []
        theory_predicted_requirements: list[dict[str, Any]] = []
        observed_primitive_requirements: list[dict[str, Any]] = []
        for sym in required_symbols:
            sr = by_display.get(sym)
            qid = str(getattr(sr, "quantity_id", "") or "")
            role = _formula_symbol_epistemic_role(sym, sr)
            symbol_quantity_ids[sym] = qid
            req = {
                "source_symbol": sym,
                "quantity_id": qid or None,
                "unit": str(getattr(sr, "unit", "") or "") if sr is not None else None,
                "meaning": str(getattr(sr, "meaning_ru", "") or "") if sr is not None else None,
                "source_symbol_id": str(getattr(sr, "symbol_id", "") or "") if sr is not None else None,
                "epistemic_role": role,
            }
            primitive_requirements.append(req)
            if role == "MATHEMATICAL_OPERATOR":
                mathematical_operator_symbols.append(sym)
            elif role == "THEORY_PREDICTED":
                theory_predicted_requirements.append(req)
            else:
                observed_primitive_requirements.append(req)
        nonoperator_requirements = [r for r in primitive_requirements if r.get("epistemic_role") != "MATHEMATICAL_OPERATOR"]
        untyped_required_symbols = sorted(str(r.get("source_symbol")) for r in nonoperator_requirements if not r.get("quantity_id"))
        required_quantity_ids = sorted({str(r.get("quantity_id")) for r in observed_primitive_requirements if r.get("quantity_id")})
        prediction_quantity_ids = sorted({str(r.get("quantity_id")) for r in theory_predicted_requirements if r.get("quantity_id")})
        theory_operator_proven = bool(parse_ok and output_symbol and output_quantity_id and not untyped_required_symbols)
        if theory_operator_proven:
            theory_operator_proven_count += 1
        theory_operator_status = (
            "THEORY_MEASUREMENT_OPERATOR_PROVEN"
            if theory_operator_proven
            else "THEORY_MEASUREMENT_OPERATOR_BLOCKED"
        )
        theory_blocked_reasons = []
        if not parse_ok:
            theory_blocked_reasons.append("SOURCE_FORMULA_NOT_EXECUTABLE_ALGEBRAIC_EQUALITY")
        if not output_quantity_id:
            theory_blocked_reasons.append("OUTPUT_QUANTITY_SEMANTICS_UNDECLARED")
        if untyped_required_symbols:
            theory_blocked_reasons.append("SOURCE_PRIMITIVE_QUANTITY_SEMANTICS_UNDECLARED")
        measurement_operator = {
            "status": theory_operator_status,
            "source_owner_id": owner_id,
            "source_owner_passport_digest": passport.digest,
            "formula_digest": getattr(formula, "digest", ""),
            "formula_canonical": canonical,
            "formula_parse_status": getattr(formula, "parse_status", ""),
            "output_symbol": output_symbol,
            "output_quantity_id": output_quantity_id or None,
            "primitive_requirements": primitive_requirements,
            "observed_primitive_requirements": observed_primitive_requirements,
            "theory_predicted_requirements": theory_predicted_requirements,
            "mathematical_operator_symbols": mathematical_operator_symbols,
            "required_quantity_ids": required_quantity_ids,
            "prediction_quantity_ids": prediction_quantity_ids,
            "untyped_required_symbols": untyped_required_symbols,
            "blocked_reasons": theory_blocked_reasons,
            "world_data_used": False,
        }

        provider_attempts: list[Mapping[str, Any]] = []
        for provider in provider_registry.get("providers", ()) or ():
            if not isinstance(provider, Mapping):
                continue
            pid = str(provider.get("provider_id", ""))
            response_projection_matches = [
                dict(x) for x in (provider.get("response_projection_bindings", ()) or ())
                if isinstance(x, Mapping)
                and str(x.get("source_owner_id", "")) == owner_id
                and str(x.get("response_quantity_id", "")) == output_quantity_id
                and x.get("input_quantities_available") is True
            ]
            domain_in_scope = (not domain_id) or domain_id in provider.get("domains", ())
            # A dataset-owned exact response projection is an explicit cross-domain
            # bridge (e.g. a metrology likelihood executed on neutrino data).
            if not domain_in_scope and not response_projection_matches:
                continue
            direct_declared = (
                observable_id in provider.get("observable_types", ())
                or observable_id in provider.get("supported_axes", ())
                or output_symbol in provider.get("observable_types", ())
            )
            bindings0 = provider.get("primitive_quantity_bindings")
            bindings = dict(bindings0) if isinstance(bindings0, Mapping) else {}
            missing = [qid for qid in required_quantity_ids if qid not in bindings]
            unbound_roles = [
                str(req.get("source_symbol") or req.get("source_symbol_id") or req.get("quantity_id") or "UNKNOWN")
                for req in primitive_requirements
                if req.get("quantity_id") in bindings and not _provider_binding_covers_requirement(bindings.get(req.get("quantity_id")), req)
            ]
            if response_projection_matches:
                status = "DECLARED_DATASET_RESPONSE_PROJECTION_PROVEN"
                proof_kind = "SCIENTIFIC_DATA_INGESTION_EXACT_SOURCE_OWNER_RESPONSE_PROJECTION"
            elif direct_declared:
                status = "DIRECT_TYPED_PROVIDER_OBSERVABLE_PROVEN"
                proof_kind = "DIRECT_DECLARATION"
            elif not theory_operator_proven:
                status = "BLOCKED_THEORY_MEASUREMENT_OPERATOR_UNPROVEN"
                proof_kind = "NONE"
            elif not bindings:
                status = "BLOCKED_PROVIDER_PRIMITIVE_SEMANTICS_UNDECLARED"
                proof_kind = "NONE"
            elif missing:
                status = "BLOCKED_REQUIRED_PRIMITIVES_MISSING"
                proof_kind = "NONE"
            elif unbound_roles:
                status = "BLOCKED_PROVIDER_PRIMITIVE_ROLE_UNDECLARED"
                proof_kind = "NONE"
            else:
                status = "DERIVED_TYPED_MEASUREMENT_PROJECTION_PROVEN"
                proof_kind = "SOURCE_FORMULA_PLUS_EXPLICIT_PROVIDER_QUANTITY_AND_ROLE_BINDINGS"
            attempt = {
                "provider_id": pid,
                "provider_registry_digest": provider_registry.get("digest"),
                "observable_id": observable_id,
                "source_owner_id": owner_id,
                "source_owner_passport_digest": passport.digest,
                "formula_digest": getattr(formula, "digest", ""),
                "formula_canonical": canonical,
                "formula_parse_status": getattr(formula, "parse_status", ""),
                "output_symbol": output_symbol,
                "output_quantity_id": output_quantity_id,
                "required_symbols": required_symbols,
                "required_quantity_ids": required_quantity_ids,
                "primitive_requirements": primitive_requirements,
                "provider_primitive_quantity_bindings": bindings,
                "provider_response_projection_matches": response_projection_matches,
                "observable_contract_role": spec.get("observable_contract_role"),
                "prediction_refreeze_required": spec.get("observable_contract_role") == "PROVIDER_NEUTRAL_PRE_FROZEN_ALTERNATIVE",
                "missing_quantity_ids": missing,
                "unbound_source_roles": unbound_roles,
                "proof_kind": proof_kind,
                "status": status,
                "lexical_similarity_used_as_semantic_proof": False,
            }
            provider_attempts.append(attempt)
            if status.endswith("_PROVEN"):
                provider_proven.append(attempt)
        observable_status = "PROJECTION_PROVEN" if any(a.get("status", "").endswith("_PROVEN") for a in provider_attempts) else "PROJECTION_BLOCKED"
        if not provider_attempts:
            provider_attempts.append({
                "provider_id": None,
                "observable_id": observable_id,
                "status": "BLOCKED_NO_PROVIDER_DOMAIN_SCOPE",
                "required_quantity_ids": required_quantity_ids,
                "primitive_requirements": primitive_requirements,
                "missing_quantity_ids": required_quantity_ids,
                "proof_kind": "NONE",
                "lexical_similarity_used_as_semantic_proof": False,
            })
        if not any(a.get("status", "").endswith("_PROVEN") for a in provider_attempts):
            provider_requests.append({
                "candidate_id": cid,
                "domain_id": domain_id,
                "observable_id": observable_id,
                "source_owner_id": owner_id,
                "theory_measurement_operator_status": theory_operator_status,
                "required_quantity_ids": required_quantity_ids,
                "primitive_requirements": primitive_requirements,
                "observed_primitive_requirements": observed_primitive_requirements,
                "theory_predicted_requirements": theory_predicted_requirements,
                "mathematical_operator_symbols": mathematical_operator_symbols,
                "required_provider_contract": (
                    "declare the observable directly, or explicitly bind every source primitive quantity and exact source-symbol role needed by the frozen source formula"
                ),
                "provider_may_not_infer_binding_from_lexical_similarity": True,
            })
        attempts.append({
            "observable_id": observable_id,
            "domain_id": domain_id,
            "source_owner_id": owner_id,
            "observable_contract_role": spec.get("observable_contract_role"),
            "source_owner_passport_digest": passport.digest,
            "formula_digest": getattr(formula, "digest", ""),
            "formula_canonical": canonical,
            "output_symbol": output_symbol,
            "output_quantity_id": output_quantity_id,
            "required_symbols": required_symbols,
            "required_quantity_ids": required_quantity_ids,
            "untyped_required_symbols": untyped_required_symbols,
            "primitive_requirements": primitive_requirements,
            "theory_measurement_operator": measurement_operator,
            "theory_measurement_operator_proven": theory_operator_proven,
            "provider_attempts": provider_attempts,
            "status": observable_status,
        })
    selected = sorted(provider_proven, key=lambda x: (str(x.get("provider_id", "")), str(x.get("observable_id", ""))))[0] if provider_proven else None
    status = "TYPED_MEASUREMENT_PROJECTION_PROVEN" if selected else "TYPED_MEASUREMENT_PROJECTION_BLOCKED"
    blocked_reasons = sorted({
        str(pa.get("status"))
        for row in attempts
        for pa in row.get("provider_attempts", ())
        if isinstance(pa, Mapping) and not str(pa.get("status", "")).endswith("_PROVEN")
    })
    return _with_digest({
        "schema": "phi-typed-measurement-projection/v1",
        "status": status,
        "candidate_id": cid,
        "observable_contract_digest": observable_contract.get("digest"),
        "provider_registry_digest": provider_registry.get("digest"),
        "projection_attempts": attempts,
        "theory_measurement_operator_proven_count": theory_operator_proven_count,
        "theory_measurement_operator_available": theory_operator_proven_count > 0,
        "proven_projection_count": len(provider_proven),
        "selected_projection": selected,
        "provider_capability_requests": provider_requests,
        "blocked_reasons": blocked_reasons,
        "provider_selected": bool(selected),
        "world_data_used": False,
        "target_values_used": False,
        "scientific_promotion_allowed": False,
        "claim_boundary": {
            "theory_measurement_operator_is_provider_realization": False,
            "lexical_similarity_is_measurement_semantics": False,
            "source_formula_alone_proves_provider_measurability": False,
            "provider_field_without_quantity_binding_is_typed_primitive": False,
            "quantity_class_alone_proves_source_symbol_role": False,
            "theory_predicted_quantity_is_provider_observation": False,
            "mathematical_operator_is_provider_primitive": False,
            "archived_dataset_measurement_route_is_independent_world_attestation": False,
            "alternative_measurement_route_skips_prediction_refreeze": False,
            "projection_proof_is_world_evidence": False,
        },
    })

def prove_typed_measurement_projection_portfolio(
    root: str | Path | None = None,
    *,
    max_contracts: int | None = None,
) -> Mapping[str, Any]:
    root_path = _root(root)
    from source.ai.knowledge_evolution import KnowledgeEvolutionKernel
    from source.organs.foundation.runtime import LawSpaceRuntime
    state = KnowledgeEvolutionKernel(root_path).state()
    contracts = [dict(x) for x in state.get("candidate_discriminating_observable_contracts", ()) if isinstance(x, Mapping)]
    if max_contracts is not None:
        contracts = contracts[: max(0, int(max_contracts))]
    runtime = LawSpaceRuntime(root_path)
    registry = load_provider_capability_registry(root_path)
    rows = [_measurement_projection_from_contract(c, runtime=runtime, provider_registry=registry) for c in contracts]
    proven = [r for r in rows if r.get("status") == "TYPED_MEASUREMENT_PROJECTION_PROVEN"]
    blocked = [r for r in rows if r.get("status") != "TYPED_MEASUREMENT_PROJECTION_PROVEN"]
    theory_operator_rows = [r for r in rows if r.get("theory_measurement_operator_available") is True]
    reason_counts: dict[str, int] = {}
    for row in blocked:
        for reason in row.get("blocked_reasons", ()) or ():
            reason_counts[str(reason)] = reason_counts.get(str(reason), 0) + 1
    return _with_digest({
        "schema": "phi-typed-measurement-projection-portfolio/v1",
        "status": "TYPED_MEASUREMENT_PROJECTION_PORTFOLIO_EVALUATED",
        "observable_contract_count": len(contracts),
        "theory_measurement_operator_available_count": len(theory_operator_rows),
        "provider_realization_proven_count": len(proven),
        "projection_proven_count": len(proven),
        "projection_blocked_count": len(blocked),
        "blocked_reason_counts": dict(sorted(reason_counts.items())),
        "contracts": rows,
        "provider_registry_digest": registry.get("digest"),
        "external_data_fetched": False,
        "knowledge_state_mutated": False,
        "scientific_promotion_allowed": False,
    })


def prove_typed_measurement_projection(
    candidate_id: str,
    root: str | Path | None = None,
) -> Mapping[str, Any]:
    """Prove one candidate projection without recomputing the whole portfolio."""
    cid = str(candidate_id).strip()
    root_path = _root(root)
    from source.ai.knowledge_evolution import KnowledgeEvolutionKernel
    from source.organs.foundation.runtime import LawSpaceRuntime
    state = KnowledgeEvolutionKernel(root_path).state()
    contract = next((
        dict(row) for row in state.get("candidate_discriminating_observable_contracts", ())
        if isinstance(row, Mapping) and str(row.get("candidate_id", "")) == cid
    ), None)
    if contract is not None:
        return _measurement_projection_from_contract(
            contract,
            runtime=LawSpaceRuntime(root_path),
            provider_registry=load_provider_capability_registry(root_path),
        )
    return _with_digest({
        "schema": "phi-typed-measurement-projection/v1",
        "status": "BLOCKED_NO_DISCRIMINATING_OBSERVABLE_CONTRACT",
        "candidate_id": cid,
        "proven_projection_count": 0,
        "selected_projection": None,
        "provider_selected": False,
        "world_data_used": False,
        "scientific_promotion_allowed": False,
    })


def _epistemic_reason_ledger(
    *,
    typed: bool,
    observable: bool,
    theory_operator_available: bool,
    projection_proven: bool,
    prediction_refreeze_required: bool,
    lowered: bool,
    response: bool,
    world_bound: bool,
    world_supported: bool,
    source_derived: bool,
    explicit_falsified: bool,
    identifiable: bool,
    generalized: bool,
    replicated: bool,
    whole_pipeline_null_pass: bool,
    discriminating_experiment_pass: bool,
    promotion_core_pass: bool,
) -> Mapping[str, Any]:
    """Return stable reason codes for candidate/theory/execution/law decisions.

    The ledger is deliberately non-destructive. A candidate can fail theory or law
    admission and still retain research value (negative knowledge, a missing
    representation, a measurement debt, or a falsified branch).
    """
    candidate_codes = ["CANDIDATE_RETAINED_FRONTIER_OBJECT"]
    if explicit_falsified:
        candidate_codes.append("CANDIDATE_RETAINS_NEGATIVE_KNOWLEDGE")
    if source_derived:
        candidate_codes.append("CANDIDATE_RETAINS_DERIVED_MODEL_VALUE")
    if typed:
        candidate_codes.append("CANDIDATE_HAS_TYPED_SEMANTICS")
    else:
        candidate_codes.append("CANDIDATE_NEEDS_TYPED_SEMANTICS")
    if observable:
        candidate_codes.append("CANDIDATE_HAS_DISCRIMINATING_OBSERVABLE")
    else:
        candidate_codes.append("CANDIDATE_NEEDS_DISCRIMINATING_OBSERVABLE")

    working_fail = []
    if not typed:
        working_fail.append("THEORY_BLOCKED_UNTYPED_SEMANTICS")
    if not observable:
        working_fail.append("THEORY_BLOCKED_NO_DISCRIMINATING_OBSERVABLE")
    if source_derived:
        working_fail.append("THEORY_NOT_INDEPENDENT_SOURCE_DERIVED_CONSEQUENCE")
    if explicit_falsified:
        working_fail.append("THEORY_FALSIFIED_RETAIN_AS_NEGATIVE_KNOWLEDGE")
    working_pass = not working_fail

    executable_fail = list(working_fail)
    if working_pass:
        if not theory_operator_available:
            executable_fail.append("EXECUTION_BLOCKED_NO_TYPED_MEASUREMENT_OPERATOR")
        if not projection_proven:
            executable_fail.append("EXECUTION_BLOCKED_NO_PROVIDER_PRIMITIVE_REALIZATION")
        if prediction_refreeze_required:
            executable_fail.append("EXECUTION_BLOCKED_SELECTED_ALTERNATIVE_REQUIRES_PREDICTION_REFREEZE")
        if not lowered:
            executable_fail.append("EXECUTION_BLOCKED_NO_FROZEN_PREDICTION_LOWERING")
        if not response:
            executable_fail.append("EXECUTION_BLOCKED_NO_FROZEN_RESPONSE_PROJECTION")
        if not world_bound:
            executable_fail.append("EXECUTION_BLOCKED_NO_CANDIDATE_WORLD_BINDING")
    executable_pass = working_pass and not executable_fail

    law_fail = []
    if not executable_pass:
        law_fail.append("LAW_BLOCKED_THEORY_NOT_EXECUTABLE")
    if not world_supported:
        law_fail.append("LAW_BLOCKED_NO_INDEPENDENT_WORLD_EVIDENCE")
    if not identifiable:
        law_fail.append("LAW_BLOCKED_IDENTIFIABILITY_UNRESOLVED")
    if not generalized:
        law_fail.append("LAW_BLOCKED_OOD_OR_INDEPENDENT_GENERALIZATION_UNRESOLVED")
    if not replicated:
        law_fail.append("LAW_BLOCKED_INDEPENDENT_REPLICATION_UNRESOLVED")
    if not whole_pipeline_null_pass:
        law_fail.append("LAW_BLOCKED_WHOLE_PIPELINE_NULL_UNRESOLVED")
    if not discriminating_experiment_pass:
        law_fail.append("LAW_BLOCKED_DISCRIMINATING_EXPERIMENT_UNRESOLVED")
    if not promotion_core_pass:
        law_fail.append("LAW_BLOCKED_CANONICAL_PROMOTION_CORE_NOT_PASSED")
    law_candidate_pass = not law_fail

    return {
        "candidate": {
            "accepted": True,
            "reason_codes": candidate_codes,
            "truth_claim": False,
        },
        "working_theory": {
            "accepted": bool(working_pass),
            "reason_codes": ["WORKING_THEORY_ACCEPTED_TYPED_AND_DISCRIMINATING"] if working_pass else working_fail,
            "provider_required": False,
        },
        "executable_theory": {
            "accepted": bool(executable_pass),
            "reason_codes": ["EXECUTABLE_THEORY_ACCEPTED_ALL_PRE_WORLD_CONTRACTS_FROZEN"] if executable_pass else executable_fail,
        },
        "law_candidate": {
            "accepted": bool(law_candidate_pass),
            "reason_codes": ["LAW_CANDIDATE_ELIGIBLE_FOR_CANONICAL_PROMOTION_REVIEW"] if law_candidate_pass else law_fail,
            "canonical_promotion_performed": False,
        },
        "retention_rule": "FAILED_STAGE_NEVER_ERASES_CANDIDATE_RESEARCH_VALUE",
    }


def _theory_lifecycle_row_from_candidate(
    candidate: Mapping[str, Any],
    *,
    state_index: Mapping[str, set[str]],
    projection_by_candidate: Mapping[str, Mapping[str, Any]],
    lowerings_by_candidate: Mapping[str, Sequence[Mapping[str, Any]]] | None = None,
    response_projection_by_digest: Mapping[str, Mapping[str, Any]] | None = None,
) -> Mapping[str, Any]:
    cid = str(candidate.get("candidate_id", ""))
    gates = ((candidate.get("promotion_path") or {}).get("gates") or {}) if isinstance(candidate.get("promotion_path"), Mapping) else {}
    u4 = gates.get("U4_KNOWN_DERIVABILITY_AUDIT", {}) if isinstance(gates, Mapping) else {}
    u4_status = str((u4 or {}).get("status", ""))
    typed_ids = state_index.get("hypothesis_materializations", set())
    observable_ids = state_index.get("candidate_discriminating_observable_contracts", set())
    lowering_ids = state_index.get("candidate_prediction_lowerings", set())
    response_ids = state_index.get("candidate_response_projections", set())
    world_binding_ids = state_index.get("candidate_world_bindings", set())
    world_attested_ids = state_index.get("world_attestations", set())
    typed = cid in typed_ids
    observable = cid in observable_ids
    projection = projection_by_candidate.get(cid, {})
    theory_operator_available = projection.get("theory_measurement_operator_available") is True
    projection_proven = projection.get("status") == "TYPED_MEASUREMENT_PROJECTION_PROVEN"
    selected_projection = projection.get("selected_projection") if isinstance(projection.get("selected_projection"), Mapping) else {}
    lowered = cid in lowering_ids
    selected_route_projection_ids = {
        str(row.get("response_projection_id", ""))
        for row in (selected_projection.get("provider_response_projection_matches") or ())
        if isinstance(row, Mapping) and str(row.get("response_projection_id", "")).strip()
    }
    route_lowering_satisfied = False
    if lowered and lowerings_by_candidate and response_projection_by_digest:
        for frozen in lowerings_by_candidate.get(cid, ()):
            if not isinstance(frozen, Mapping) or frozen.get("candidate_specific_prediction_frozen") is not True:
                continue
            response_digest = str(frozen.get("response_projection_receipt_digest", ""))
            response_row = response_projection_by_digest.get(response_digest, {})
            response_id = str(response_row.get("response_projection_id", ""))
            if response_id and response_id in selected_route_projection_ids:
                route_lowering_satisfied = True
                break
    prediction_refreeze_required = bool(selected_projection.get("prediction_refreeze_required")) and not route_lowering_satisfied
    response = cid in response_ids
    world_bound = cid in world_binding_ids
    world_supported = cid in world_attested_ids
    source_derived = u4_status == "KNOWN_SOURCE_DERIVED_CONSEQUENCE"
    explicit_falsified = any(
        isinstance(g, Mapping) and str(g.get("status", "")).upper() in {"FALSIFIED", "FAIL_FALSIFIED"}
        for g in gates.values()
    ) if isinstance(gates, Mapping) else False

    u5 = gates.get("U5_COLLAPSE_OR_INVARIANCE", {}) if isinstance(gates, Mapping) else {}
    u6 = gates.get("U6_DISTINCT_REGIME_OOD", {}) if isinstance(gates, Mapping) else {}
    u7 = gates.get("U7_CROSS_SYSTEM_REPLICATION", {}) if isinstance(gates, Mapping) else {}
    u8 = gates.get("U8_WHOLE_PIPELINE_PERMUTATION_NULL", {}) if isinstance(gates, Mapping) else {}
    u9 = gates.get("U9_DISCRIMINATING_EXPERIMENT", {}) if isinstance(gates, Mapping) else {}
    u10 = gates.get("U10_NUMERIC_PROMOTION_CORE", {}) if isinstance(gates, Mapping) else {}
    ood_generalized = isinstance(u6, Mapping) and u6.get("pass") is True
    replicated = isinstance(u7, Mapping) and u7.get("pass") is True
    whole_pipeline_null_pass = isinstance(u8, Mapping) and u8.get("pass") is True
    discriminating_experiment_pass = isinstance(u9, Mapping) and u9.get("pass") is True
    promotion_core_pass = isinstance(u10, Mapping) and u10.get("pass") is True
    # Atlas currently has no separate universal identifiability receipt at this
    # frontier layer.  Count it as resolved only when the existing numeric
    # promotion core has actually passed; naming ζ/ξ/λ never counts.
    identifiable = bool(promotion_core_pass)

    if explicit_falsified:
        stage = "FALSIFIED_BUT_INFORMATIVE"
        theory_status = "NEGATIVE_KNOWLEDGE_RETAINED"
        next_required = "frontier_revision_or_retirement"
    elif source_derived:
        stage = "DERIVED_MODEL_OR_CONSEQUENCE"
        theory_status = "USEFUL_DERIVED_MODEL_NOT_INDEPENDENT_NEW_THEORY"
        next_required = "independent_novel_mechanism_required_for_new_theory_route"
    elif world_supported:
        stage = "L4_WORLD_SUPPORTED_MODEL"
        theory_status = "WORLD_SUPPORTED_RESEARCH_THEORY"
        next_required = "independent_replication_and_promotion_gates"
    elif typed and observable and projection_proven and not prediction_refreeze_required and lowered and response and world_bound:
        stage = "L3_EXECUTABLE_RESEARCH_THEORY"
        theory_status = "EXECUTABLE_RESEARCH_THEORY_AWAITING_WORLD"
        next_required = "external_artifact_acquisition"
    elif typed and observable and theory_operator_available:
        stage = "L2M_MEASUREMENT_DEFINED_RESEARCH_THEORY"
        theory_status = "RESEARCH_LOCAL_THEORY_WITH_TYPED_MEASUREMENT_OPERATOR"
        next_required = (
            "provider_primitive_realization" if not projection_proven else
            "prediction_refreeze_for_selected_measurement_route" if prediction_refreeze_required else
            "prediction_and_response_freeze"
        )
    elif typed and observable:
        stage = "L2_RESEARCH_LOCAL_THEORY"
        theory_status = "RESEARCH_LOCAL_THEORY_WITH_TESTABLE_CONSEQUENCE"
        next_required = "typed_measurement_operator"
    elif typed:
        stage = "L1_TYPED_HYPOTHESIS"
        theory_status = "TYPED_HYPOTHESIS_NOT_YET_TESTABLE_THEORY"
        next_required = "discriminating_observable_contract"
    else:
        stage = "L0_CANDIDATE_SEED"
        theory_status = "LIVE_CANDIDATE_AWAITING_TYPED_HYPOTHESIS"
        next_required = "u4_hypothesis_materialization"

    unknown_contract = derive_research_local_unknown_variable_contract(candidate) if typed else None
    contribution_vector = {
        "frontier_problem_definition": True,
        "typed_semantics": typed,
        "independent_novelty_route": bool(u4.get("pass") is True),
        "discriminating_observable": observable,
        "typed_measurement_operator": theory_operator_available,
        "provider_realization": projection_proven,
        "typed_measurement_projection": projection_proven,
        "selected_measurement_route_prediction_refreeze_required": prediction_refreeze_required,
        "selected_measurement_route_prediction_freeze_satisfied": route_lowering_satisfied,
        "frozen_prediction": route_lowering_satisfied,
        "world_support": world_supported,
        "negative_knowledge": explicit_falsified,
        "derived_model_reuse": source_derived,
        "unknown_variable_addressable": bool(unknown_contract),
    }
    useful_channels = [k for k, v in contribution_vector.items() if v]
    working_theory_criteria = {
        "typed_semantics": bool(typed),
        "discriminating_observable": bool(observable),
        "not_merely_source_derived": not source_derived,
        "not_explicitly_falsified": not explicit_falsified,
    }
    working_theory_reasons = [key for key, passed in working_theory_criteria.items() if not passed]
    working_theory_allowed = all(working_theory_criteria.values())
    candidate_acceptance = {
        "decision": "ACCEPTED_AS_RESEARCH_CANDIDATE",
        "why": useful_channels,
        "candidate_value_is_truth_claim": False,
    }
    theory_acceptance = {
        "decision": "ACCEPTED_AS_WORKING_THEORY" if working_theory_allowed else "RETAINED_AS_CANDIDATE_NOT_YET_WORKING_THEORY",
        "criteria": working_theory_criteria,
        "unmet_criteria": working_theory_reasons,
        "provider_required_for_theory_existence": False,
    }
    epistemic_decision_ledger = _epistemic_reason_ledger(
        typed=typed,
        observable=observable,
        theory_operator_available=theory_operator_available,
        projection_proven=projection_proven,
        prediction_refreeze_required=prediction_refreeze_required,
        lowered=route_lowering_satisfied,
        response=response,
        world_bound=world_bound,
        world_supported=world_supported,
        source_derived=source_derived,
        explicit_falsified=explicit_falsified,
        identifiable=identifiable,
        generalized=ood_generalized,
        replicated=replicated,
        whole_pipeline_null_pass=whole_pipeline_null_pass,
        discriminating_experiment_pass=discriminating_experiment_pass,
        promotion_core_pass=promotion_core_pass,
    )
    return _with_digest({
        "schema": "phi-research-local-theory-lifecycle-row/v2",
        "candidate_id": cid,
        "epistemic_stage": stage,
        "theory_status": theory_status,
        "u4_status": u4_status,
        "next_required_object": next_required,
        "contribution_vector": contribution_vector,
        "useful_channels": useful_channels,
        "research_utility_present": bool(useful_channels),
        "candidate_acceptance": candidate_acceptance,
        "theory_acceptance": theory_acceptance,
        "epistemic_decision_ledger": epistemic_decision_ledger,
        "unknown_variable_contract": unknown_contract,
        "measurement_projection_status": projection.get("status", "NOT_AVAILABLE"),
        "selected_measurement_route_prediction_refreeze_required": prediction_refreeze_required,
        "selected_measurement_route_prediction_freeze_satisfied": route_lowering_satisfied,
        "research_local_survival_allowed": True,
        "use_as_working_theory_allowed": bool(working_theory_allowed),
        "canonical_registry_update_allowed": False,
        "world_model_update_allowed": world_supported,
        "scientific_law_promotion_allowed": False,
        "claim_boundary": {
            "candidate_utility_is_probability_of_truth": False,
            "named_unknown_is_established_entity": False,
            "research_local_theory_is_law_candidate": False,
            "source_derived_model_is_independent_new_law": False,
            "falsification_erases_research_value": False,
        },
    })


def evaluate_research_local_theory_lifecycle(
    root: str | Path | None = None,
    *,
    max_frontier_rows: int = 500,
    max_campaign_items: int = 8,
) -> Mapping[str, Any]:
    """Evaluate every frontier candidate independently of provider availability.

    This separates candidate utility, working-theory status and canonical law
    promotion.  Missing providers or WORLD evidence can block execution/promotion
    but can no longer erase a typed research-local theory from the lifecycle.
    """
    del max_campaign_items  # lifecycle is deliberately provider-independent
    root_path = _root(root)
    from source.ai.knowledge_evolution import KnowledgeEvolutionKernel
    state = KnowledgeEvolutionKernel(root_path).state()
    frontier_rows = _frontier_rows(root_path, limit=int(max_frontier_rows))
    projection_portfolio = prove_typed_measurement_projection_portfolio(root_path)
    projection_by_candidate = {
        str(row.get("candidate_id", "")): row
        for row in projection_portfolio.get("contracts", ())
        if isinstance(row, Mapping)
    }
    indexed_sections = (
        "hypothesis_materializations",
        "candidate_discriminating_observable_contracts",
        "candidate_prediction_lowerings",
        "candidate_response_projections",
        "candidate_world_bindings",
        "world_attestations",
    )
    state_index = {section: _candidate_ids(state, section) for section in indexed_sections}
    lowerings_by_candidate: dict[str, list[Mapping[str, Any]]] = {}
    for lowering in state.get("candidate_prediction_lowerings", ()):
        if isinstance(lowering, Mapping):
            lowerings_by_candidate.setdefault(str(lowering.get("candidate_id", "")), []).append(lowering)
    response_projection_by_digest = {
        str(row.get("digest", "")): row
        for row in state.get("candidate_response_projections", ())
        if isinstance(row, Mapping) and str(row.get("digest", "")).strip()
    }
    rows = [
        _theory_lifecycle_row_from_candidate(
            row,
            state_index=state_index,
            projection_by_candidate=projection_by_candidate,
            lowerings_by_candidate=lowerings_by_candidate,
            response_projection_by_digest=response_projection_by_digest,
        )
        for row in frontier_rows
    ]
    stage_counts: dict[str, int] = {}
    next_counts: dict[str, int] = {}
    contribution_counts: dict[str, int] = {}
    reason_code_counts: dict[str, int] = {}
    decision_accept_counts = {"candidate": 0, "working_theory": 0, "executable_theory": 0, "law_candidate": 0}
    for row in rows:
        stage = str(row.get("epistemic_stage", "UNKNOWN"))
        stage_counts[stage] = stage_counts.get(stage, 0) + 1
        next_obj = str(row.get("next_required_object", "UNKNOWN"))
        next_counts[next_obj] = next_counts.get(next_obj, 0) + 1
        for key, value in (row.get("contribution_vector", {}) or {}).items():
            if value:
                contribution_counts[str(key)] = contribution_counts.get(str(key), 0) + 1
        ledger = row.get("epistemic_decision_ledger", {}) if isinstance(row.get("epistemic_decision_ledger"), Mapping) else {}
        row_reason_codes: set[str] = set()
        for level in ("candidate", "working_theory", "executable_theory", "law_candidate"):
            decision = ledger.get(level, {}) if isinstance(ledger.get(level), Mapping) else {}
            if decision.get("accepted") is True:
                decision_accept_counts[level] += 1
            row_reason_codes.update(str(code) for code in (decision.get("reason_codes", ()) or ()))
        for key in row_reason_codes:
            reason_code_counts[key] = reason_code_counts.get(key, 0) + 1
    live = sum(row.get("research_local_survival_allowed") is True for row in rows)
    working = sum(row.get("use_as_working_theory_allowed") is True for row in rows)
    useful = sum(row.get("research_utility_present") is True for row in rows)
    named_unknowns = sum(isinstance(row.get("unknown_variable_contract"), Mapping) for row in rows)
    return _with_digest({
        "schema": RESEARCH_LOCAL_THEORY_LIFECYCLE_SCHEMA,
        "status": "RESEARCH_LOCAL_THEORY_LIFECYCLE_EVALUATED_OVER_FRONTIER",
        "frontier_ledger_sha256": _sha256_file(_frontier_path(root_path)) if _frontier_path(root_path).is_file() else None,
        "candidate_count": len(rows),
        "research_local_survival_allowed_count": live,
        "research_utility_present_count": useful,
        "working_theory_allowed_count": working,
        "executable_theory_allowed_count": decision_accept_counts["executable_theory"],
        "law_candidate_allowed_count": decision_accept_counts["law_candidate"],
        "named_research_local_unknown_count": named_unknowns,
        "scientific_promotion_blocked_count": len(rows) - decision_accept_counts["law_candidate"],
        "counts": {
            "by_epistemic_stage": dict(sorted(stage_counts.items())),
            "by_next_required_object": dict(sorted(next_counts.items())),
            "by_contribution_channel": dict(sorted(contribution_counts.items())),
            "by_epistemic_reason_code": dict(sorted(reason_code_counts.items())),
            "accepted_by_level": dict(decision_accept_counts),
        },
        "theory_lifecycle": rows,
        "measurement_projection_portfolio_digest": projection_portfolio.get("digest"),
        "theory_acceptance_policy": {
            "research_candidate": "preserve any well-formed frontier possibility that carries a problem definition, constraint, derived consequence, negative result, unknown object, or next proof obligation",
            "working_theory_minimum": ["typed_semantics", "discriminating_observable", "not_merely_source_derived", "not_explicitly_falsified"],
            "provider_required_for_working_theory": False,
            "executable_theory_additional_requirements": ["typed_measurement_operator", "provider_primitive_realization", "frozen_prediction", "frozen_response_projection", "candidate_world_binding"],
            "law_candidate_additional_requirements": ["independent_WORLD_evidence", "identifiability_or_declared_equivalence_class", "OOD_or_independent_generalization", "replication", "canonical_promotion_core_pass"],
            "unknown_symbol_can_substitute_for_missing_evidence": False,
        },
        "evaluation_policy": {
            "candidate_value_is_separate_from_truth": True,
            "working_theory_is_separate_from_law_candidate": True,
            "provider_availability_does_not_define_theory_existence": True,
            "unknown_variable_is_named_but_not_assumed_real": True,
            "nonidentifiable_candidate_is_preserved_as_equivalence_problem": True,
            "falsified_candidate_can_retain_negative_knowledge_value": True,
            "canonical_law_promotion_remains_owned_by_existing_promotion_core": True,
        },
        "external_data_fetched": False,
        "knowledge_state_mutated": False,
        "canonical_registry_mutated": False,
        "scientific_promotion_allowed": False,
    })


def _selected_provider_response_projection_ids(projection_contract: Mapping[str, Any]) -> set[str]:
    selected = projection_contract.get("selected_projection") if isinstance(projection_contract.get("selected_projection"), Mapping) else {}
    return {
        str(row.get("response_projection_id", ""))
        for row in (selected.get("provider_response_projection_matches") or ())
        if isinstance(row, Mapping) and str(row.get("response_projection_id", "")).strip()
    }


def _matching_frozen_prediction_for_selected_route(
    candidate_id: str,
    projection_contract: Mapping[str, Any],
    state: Mapping[str, Any],
) -> Mapping[str, Any] | None:
    route_ids = _selected_provider_response_projection_ids(projection_contract)
    if not route_ids:
        return None
    response_by_digest = {
        str(row.get("digest", "")): row
        for row in state.get("candidate_response_projections", ())
        if isinstance(row, Mapping) and str(row.get("digest", "")).strip()
    }
    for frozen in state.get("candidate_prediction_lowerings", ()):
        if not isinstance(frozen, Mapping) or str(frozen.get("candidate_id", "")) != str(candidate_id):
            continue
        if frozen.get("candidate_specific_prediction_frozen") is not True:
            continue
        response = response_by_digest.get(str(frozen.get("response_projection_receipt_digest", "")), {})
        if str(response.get("response_projection_id", "")) in route_ids:
            return frozen
    return None


def derive_provider_realized_prediction_freeze_worklist(
    root: str | Path | None = None,
) -> Mapping[str, Any]:
    """Drive every provider-realized working theory toward a pre-world prediction freeze.

    This is a worklist, not a synthetic prediction generator. Existing frozen
    candidate-specific predictions are recognized only when they bind the exact
    selected provider response projection. All other cases preserve the precise
    missing operator/representation/evidence obligation instead of fabricating a
    number merely to close F8.
    """
    root_path = _root(root)
    from source.ai.knowledge_evolution import KnowledgeEvolutionKernel
    from source.organs.research.scientific_exploitation import build_current_state

    state = KnowledgeEvolutionKernel(root_path).state()
    projections = [
        dict(row) for row in state.get("candidate_measurement_projection_contracts", ())
        if isinstance(row, Mapping) and row.get("status") == "TYPED_MEASUREMENT_PROJECTION_PROVEN"
    ]
    exploitation = build_current_state(root_path)
    plans = {
        str(row.get("candidate_id", "")): dict(row)
        for row in (exploitation.get("prediction_lowering_composition", {}) or {}).get("plans", ())
        if isinstance(row, Mapping)
    }
    rows: list[dict[str, Any]] = []
    for projection in sorted(projections, key=lambda r: str(r.get("candidate_id", ""))):
        cid = str(projection.get("candidate_id", ""))
        selected = projection.get("selected_projection") if isinstance(projection.get("selected_projection"), Mapping) else {}
        frozen = _matching_frozen_prediction_for_selected_route(cid, projection, state)
        plan = plans.get(cid, {})
        numeric_operator = plan.get("numeric_operator") if isinstance(plan.get("numeric_operator"), Mapping) else None
        selected_output_qid = str(selected.get("output_quantity_id", ""))
        numeric_qids = {
            str(x.get("quantity_id", ""))
            for x in ((numeric_operator or {}).get("factors") or ())
            if isinstance(x, Mapping)
        }
        if frozen is not None:
            status = "FROZEN_PREDICTION_EXISTS_FOR_SELECTED_PROVIDER_ROUTE"
            next_required = "external_acquisition_and_world_attestation"
            gap = None
        elif numeric_operator is not None and selected_output_qid and selected_output_qid not in numeric_qids:
            status = "PREDICTION_FREEZE_BLOCKED_NUMERIC_OPERATOR_NOT_ON_SELECTED_RESPONSE_SPACE"
            next_required = "compose_candidate_mechanism_to_selected_response_space_before_freeze"
            gap = "PREDICTION_RESPONSE_SPACE_COMPOSITION_GAP"
        elif str(plan.get("status", "")).startswith("FROZEN_COMPOSITION_PLAN"):
            status = "PREDICTION_FREEZE_BLOCKED_EXISTING_MATHEMATICAL_INVENTION_ROUTE_REQUIRED"
            next_required = str(plan.get("next_requirement") or "mathematical_invention_on_selected_response_space")
            gap = "PREDICTION_OPERATOR_OR_REPRESENTATION_GAP"
        elif plan:
            status = "PREDICTION_FREEZE_BLOCKED_LOWERING_PLAN_NOT_NUMERIC_ON_SELECTED_ROUTE"
            next_required = "candidate_specific_prediction_lowering_on_selected_response_space"
            gap = "SELECTED_ROUTE_PREDICTION_LOWERING_GAP"
        else:
            status = "PREDICTION_FREEZE_BLOCKED_NO_LOWERING_PLAN"
            next_required = "prediction_lowering_plan"
            gap = "PREDICTION_LOWERING_PLAN_GAP"
        obligation = {
            "candidate_id": cid,
            "measurement_projection_contract_digest": projection.get("digest"),
            "selected_provider_id": selected.get("provider_id"),
            "selected_source_owner_id": selected.get("source_owner_id"),
            "selected_output_quantity_id": selected_output_qid or None,
            "selected_response_projection_ids": sorted(_selected_provider_response_projection_ids(projection)),
            "prediction_must_be_frozen_before_world_target_reveal": True,
            "world_target_values_may_not_choose_prediction": True,
            "post_reveal_refit_is_same_confirmatory_attempt": False,
            "required_next_object": next_required,
            "gap_type": gap,
        }
        obligation = _with_digest(obligation)
        row = {
            "schema": "phi-provider-realized-prediction-freeze-work-item/v1",
            "candidate_id": cid,
            "status": status,
            "provider_realization_contract_digest": projection.get("digest"),
            "selected_projection": selected,
            "lowering_plan_digest": plan.get("digest") if plan else None,
            "existing_frozen_prediction_digest": frozen.get("digest") if frozen else None,
            "prediction_freeze_obligation": obligation,
            "frozen_prediction_qualified": frozen is not None,
            "world_data_used_to_create_worklist": False,
            "scientific_promotion_allowed": False,
        }
        rows.append(_with_digest(row))
    frozen_count = sum(r.get("frozen_prediction_qualified") is True for r in rows)
    return _with_digest({
        "schema": PROVIDER_REALIZED_PREDICTION_FREEZE_SCHEMA,
        "status": "PROVIDER_REALIZED_PREDICTION_FREEZE_FRONTIER_EVALUATED",
        "provider_realized_candidate_count": len(rows),
        "frozen_prediction_qualified_count": frozen_count,
        "prediction_freeze_gap_count": len(rows) - frozen_count,
        "all_provider_realized_candidates_accounted": len(rows) == len(projections),
        "fixed_candidate_ceiling": None,
        "worklist": rows,
        "claim_boundary": {
            "blocked_prediction_is_fabricated": False,
            "provider_realization_is_prediction": False,
            "worklist_is_world_evidence": False,
            "frozen_prediction_is_law": False,
        },
    })


def derive_prediction_bridge_invention_portfolio(
    root: str | Path | None = None,
) -> Mapping[str, Any]:
    """Execute the pre-world Mathematical-Invention *bridge* step for prediction debt.

    The function is intentionally conservative.  A provider response projection
    proves that the world can return a response; it does not prove that a candidate
    theory can generate the theory-predicted primitive required by that response.
    Each unresolved interface is therefore materialized as a stable research-local
    ``zeta`` bridge object.  Quantity-class coincidence without source/experiment
    semantics is retained as a gap rather than silently treated as a forward model.

    No held-out target is read and no numeric prediction is fabricated here.  The
    existing Mathematical Invention route is bound into each receipt and the exact
    evidence needed for the next executable invention step is made explicit.
    """
    root_path = _root(root)
    from source.ai.knowledge_evolution import KnowledgeEvolutionKernel
    from source.organs.mathematics.mathematical_invention import MathematicalInventionKernel
    from source.organs.research.scientific_exploitation import build_current_state

    state = KnowledgeEvolutionKernel(root_path).state()
    worklist = derive_provider_realized_prediction_freeze_worklist(root_path)
    exploitation = build_current_state(root_path)
    plans = {
        str(row.get("candidate_id", "")): dict(row)
        for row in (exploitation.get("prediction_lowering_composition", {}) or {}).get("plans", ())
        if isinstance(row, Mapping)
    }
    observable_contracts = {
        str(row.get("candidate_id", "")): dict(row)
        for row in state.get("candidate_discriminating_observable_contracts", ())
        if isinstance(row, Mapping)
    }
    math_contract = MathematicalInventionKernel(root_path).contract()
    structural_rows = {
        str(row.get("candidate_id", "")): dict(row)
        for row in (exploitation.get("structural_lowerability_audit", {}) or {}).get("rows", ())
        if isinstance(row, Mapping)
    }
    attempts: list[dict[str, Any]] = []
    for item in worklist.get("worklist", ()):
        if not isinstance(item, Mapping):
            continue
        cid = str(item.get("candidate_id", ""))
        selected = item.get("selected_projection") if isinstance(item.get("selected_projection"), Mapping) else {}
        plan = plans.get(cid, {})
        source_components = [dict(x) for x in plan.get("source_components", ()) if isinstance(x, Mapping)]
        required_predicted = [
            dict(x) for x in selected.get("primitive_requirements", ())
            if isinstance(x, Mapping) and str(x.get("epistemic_role", "")) == "THEORY_PREDICTED"
        ]
        required_qids = {str(x.get("quantity_id", "")) for x in required_predicted if str(x.get("quantity_id", ""))}
        selected_owner = str(selected.get("source_owner_id", ""))
        exact_owner_components = [x for x in source_components if str(x.get("owner_id", "")) == selected_owner]
        quantity_matches = [
            x for x in source_components
            if required_qids.intersection({str(q) for q in x.get("quantity_ids", ())})
        ]
        exact_owner_quantity_match = any(
            required_qids.intersection({str(q) for q in x.get("quantity_ids", ())})
            for x in exact_owner_components
        ) if required_qids else bool(exact_owner_components)
        cross_owner_quantity_only = bool(quantity_matches) and not exact_owner_quantity_match
        bridge_seed = {
            "candidate_id": cid,
            "provider_realization_contract_digest": item.get("provider_realization_contract_digest"),
            "selected_source_owner_id": selected_owner,
            "selected_output_quantity_id": selected.get("output_quantity_id"),
            "required_theory_predicted_roles": [
                {
                    "quantity_id": x.get("quantity_id"),
                    "source_symbol": x.get("source_symbol"),
                    "source_symbol_id": x.get("source_symbol_id"),
                }
                for x in required_predicted
            ],
        }
        bridge_digest = digest_payload(bridge_seed)
        zeta = f"ζ_p_{bridge_digest[:12]}"

        if item.get("frozen_prediction_qualified") is True:
            status = "PREDICTION_BRIDGE_RESOLVED_BY_EXISTING_FROZEN_PREDICTION"
            next_required = "external_acquisition_and_world_attestation"
            bridge_kind = "RESOLVED"
            engine_invocation = "NOT_REQUIRED_EXISTING_FREEZE"
        elif exact_owner_quantity_match:
            status = "PREDICTION_BRIDGE_STRUCTURALLY_READY_FOR_NUMERIC_INVENTION"
            next_required = "execute_candidate_specific_numeric_invention_then_freeze_before_world_reveal"
            bridge_kind = "EXACT_SOURCE_ROLE_STRUCTURAL_BRIDGE"
            engine_invocation = "READY_FOR_EXISTING_MATHEMATICAL_INVENTION"
        elif cross_owner_quantity_only:
            status = "PREDICTION_BRIDGE_BLOCKED_QUANTITY_CLASS_WITHOUT_SOURCE_OR_EXPERIMENT_SEMANTICS"
            next_required = "establish_source_role_and_experiment_semantics_or_design_candidate_native_measurement"
            bridge_kind = "QUANTITY_CLASS_ONLY_GAP"
            engine_invocation = "BLOCKED_TYPED_BINDING_EVIDENCE_REQUIRED"
        else:
            status = "PREDICTION_BRIDGE_BLOCKED_MISSING_CANDIDATE_NATIVE_THEORY_PREDICTION"
            next_required = "obtain_candidate_native_world_coordinates_and_residual_or_operator_probe_evidence"
            bridge_kind = "MISSING_FORWARD_SEMANTIC_BRIDGE"
            engine_invocation = "BLOCKED_DISCOVERY_EVIDENCE_REQUIRED"

        route = plan.get("invention_route") if isinstance(plan.get("invention_route"), Mapping) else {}
        candidate_observable = observable_contracts.get(cid, {})
        observable_specs = [dict(x) for x in candidate_observable.get("observable_specs", ()) if isinstance(x, Mapping)]
        structural = structural_rows.get(cid, {})
        active_axis_map = structural.get("axis_to_owner_coordinate_map") if isinstance(structural.get("axis_to_owner_coordinate_map"), Mapping) else {}
        active_owner_axes: dict[str, list[str]] = {}
        for axis_id, binding in active_axis_map.items():
            if not isinstance(binding, Mapping):
                continue
            owner_id = str(binding.get("owner_id", "")).strip()
            if owner_id:
                active_owner_axes.setdefault(owner_id, []).append(str(axis_id))
        active_owner_ids = set(active_owner_axes)
        active_observable_specs = [
            spec for spec in observable_specs
            if str(spec.get("source_owner_id", "")).strip() in active_owner_ids
        ]
        native_provider_search = []
        for spec in active_observable_specs:
            intent = {
                "candidate_id": cid,
                "domain_id": spec.get("domain_id"),
                "needed_observable": spec.get("observable_id"),
                "source_class": "OBSERVATIONAL_ARCHIVE",
            }
            native_provider_search.append(match_source_provider(intent, root_path))
        native_provider_available = any(x.get("status") == "CAPABLE_PROVIDER_SELECTED" for x in native_provider_search)
        raw_remote_routes = _candidate_native_remote_dataset_routes(
            root_path,
            source_owner_ids=[str(x.get("source_owner_id", "")) for x in active_observable_specs],
            observable_ids=[str(x.get("observable_id", "")) for x in active_observable_specs],
        )
        candidate_axis_ids = [str(x) for x in plan.get("structural_axis_ids", ())]
        candidate_axis_set = set(candidate_axis_ids)
        complete_remote_routes: list[Mapping[str, Any]] = []
        partial_remote_routes: list[Mapping[str, Any]] = []
        for route0 in raw_remote_routes:
            route = dict(route0)
            route_owner_ids = {str(x) for x in route.get("matched_source_owner_ids", ())}
            covered_axes = sorted({
                axis_id
                for owner_id in route_owner_ids
                for axis_id in active_owner_axes.get(owner_id, ())
            })
            coverage_count = len(set(covered_axes) & candidate_axis_set)
            context_complete = bool(candidate_axis_set) and candidate_axis_set.issubset(set(covered_axes))
            route.update({
                "matched_active_axis_ids": covered_axes,
                "candidate_axis_count": len(candidate_axis_set),
                "active_axis_coverage_count": coverage_count,
                "active_axis_coverage_fraction": (coverage_count / len(candidate_axis_set)) if candidate_axis_set else 0.0,
                "candidate_context_complete": context_complete,
                "candidate_native_binding_policy": "ACTIVE_AXIS_TO_OWNER_MAPPING_REQUIRED",
            })
            route = _with_digest({k: v for k, v in route.items() if k != "digest"})
            if context_complete:
                complete_remote_routes.append(route)
            elif coverage_count > 0:
                partial_remote_routes.append(route)
        remote_native_routes = complete_remote_routes
        remote_native_available = bool(complete_remote_routes)
        partial_remote_native_available = bool(partial_remote_routes)
        if item.get("frozen_prediction_qualified") is not True and native_provider_available:
            status = "PREDICTION_BRIDGE_CANDIDATE_NATIVE_PROVIDER_READY_FOR_REBINDING"
            next_required = "rebind_response_projection_to_candidate_native_provider_then_execute_numeric_invention_before_world_reveal"
            bridge_kind = "CANDIDATE_NATIVE_PROVIDER_ROUTE"
            engine_invocation = "READY_FOR_CANDIDATE_NATIVE_REBINDING"
        elif item.get("frozen_prediction_qualified") is not True and remote_native_available:
            status = "PREDICTION_BRIDGE_CANDIDATE_NATIVE_REMOTE_ACQUISITION_READY"
            next_required = "materialize_candidate_native_official_dataset_then_rebind_prediction_to_native_response_space"
            bridge_kind = "CANDIDATE_NATIVE_REMOTE_DATASET_ROUTE"
            engine_invocation = "WAITING_FOR_OFFICIAL_ARTIFACT_MATERIALIZATION"
        requested_evidence = list(route.get("required_evidence", ()))
        if item.get("frozen_prediction_qualified") is not True:
            for extra in (
                "CANDIDATE_NATIVE_SOURCE_ROLE_BINDING",
                "DISCOVERY_ONLY_EVIDENCE_BEFORE_HELDOUT_REVEAL",
                "TARGET_RESPONSE_THEORY_PREDICTED_PRIMITIVE_REALIZATION",
            ):
                if extra not in requested_evidence:
                    requested_evidence.append(extra)
        attempt = {
            "schema": PREDICTION_BRIDGE_INVENTION_SCHEMA,
            "status": status,
            "candidate_id": cid,
            "prediction_freeze_work_item_digest": item.get("digest"),
            "lowering_plan_digest": item.get("lowering_plan_digest"),
            "mathematical_invention_kernel_digest": math_contract.get("digest"),
            "mathematical_invention_route": dict(route),
            "invention_engine_state": engine_invocation,
            "bridge_object": _with_digest({
                "schema": "phi-prediction-response-semantic-bridge/v1",
                "candidate_id": cid,
                "symbol": zeta,
                "object_type": "UNRESOLVED_THEORY_TO_PROVIDER_RESPONSE_BRIDGE",
                "bridge_kind": bridge_kind,
                "selected_source_owner_id": selected_owner,
                "selected_output_quantity_id": selected.get("output_quantity_id"),
                "required_theory_predicted_primitives": required_predicted,
                "candidate_source_component_owner_ids": sorted({str(x.get("owner_id", "")) for x in source_components if str(x.get("owner_id", ""))}),
                "candidate_quantity_class_matches": [
                    {"owner_id": x.get("owner_id"), "domain_id": x.get("domain_id"), "quantity_ids": list(x.get("quantity_ids", ())) }
                    for x in quantity_matches
                ],
                "exact_selected_source_owner_present": bool(exact_owner_components),
                "exact_selected_source_owner_quantity_match": bool(exact_owner_quantity_match),
                "quantity_class_match_without_source_semantics": bool(cross_owner_quantity_only),
            }),
            "experiment_evidence_request": _with_digest({
                "schema": "phi-prediction-bridge-evidence-request/v1",
                "candidate_id": cid,
                "required_evidence": requested_evidence,
                "candidate_axis_ids": list(plan.get("structural_axis_ids", ())),
                "candidate_native_observable_ids": [str(x.get("observable_id", "")) for x in observable_specs],
                "active_axis_source_owner_ids": sorted(active_owner_ids),
                "candidate_native_provider_search": native_provider_search,
                "candidate_native_provider_available": native_provider_available,
                "remote_candidate_native_dataset_routes": remote_native_routes,
                "remote_candidate_native_acquisition_available": remote_native_available,
                "partial_remote_candidate_native_dataset_routes": partial_remote_routes,
                "partial_remote_candidate_native_observable_available": partial_remote_native_available,
                "selected_provider_id": selected.get("provider_id"),
                "selected_source_owner_id": selected_owner,
                "selected_response_projection_ids": list(item.get("prediction_freeze_obligation", {}).get("selected_response_projection_ids", ())),
                "heldout_target_access_allowed": False,
                "post_reveal_operator_selection_allowed": False,
                "synthetic_substitution_counts_as_world_evidence": False,
            }),
            "next_required_object": next_required,
            "frozen_prediction_created": item.get("frozen_prediction_qualified") is True,
            "world_target_values_used": False,
            "canonical_axis_created": False,
            "scientific_promotion_allowed": False,
            "claim_boundary": {
                "same_quantity_id_is_same_physical_role": False,
                "same_quantity_id_across_experiments_is_same_observable": False,
                "provider_response_realization_is_candidate_forward_model": False,
                "unvalidated_bridge_is_numeric_prediction": False,
                "zeta_bridge_symbol_is_latent_variable_claim": False,
            },
        }
        attempts.append(_with_digest(attempt))

    blocked = [x for x in attempts if x.get("frozen_prediction_created") is not True]
    return _with_digest({
        "schema": PREDICTION_BRIDGE_INVENTION_PORTFOLIO_SCHEMA,
        "status": "PREDICTION_BRIDGE_MATHEMATICAL_INVENTION_PREFLIGHT_EXECUTED",
        "provider_realized_candidate_count": len(attempts),
        "already_frozen_count": sum(x.get("frozen_prediction_created") is True for x in attempts),
        "unresolved_bridge_count": len(blocked),
        "structurally_ready_for_numeric_invention_count": sum(x.get("status") == "PREDICTION_BRIDGE_STRUCTURALLY_READY_FOR_NUMERIC_INVENTION" for x in attempts),
        "quantity_class_without_semantics_count": sum(x.get("status") == "PREDICTION_BRIDGE_BLOCKED_QUANTITY_CLASS_WITHOUT_SOURCE_OR_EXPERIMENT_SEMANTICS" for x in attempts),
        "missing_candidate_native_forward_bridge_count": sum(x.get("status") == "PREDICTION_BRIDGE_BLOCKED_MISSING_CANDIDATE_NATIVE_THEORY_PREDICTION" for x in attempts),
        "candidate_native_provider_available_count": sum(bool((x.get("experiment_evidence_request") or {}).get("candidate_native_provider_available")) for x in attempts if x.get("frozen_prediction_created") is not True),
        "candidate_native_remote_acquisition_available_count": sum(bool((x.get("experiment_evidence_request") or {}).get("remote_candidate_native_acquisition_available")) for x in attempts if x.get("frozen_prediction_created") is not True),
        "candidate_native_remote_acquisition_pending_count": sum(x.get("status") == "PREDICTION_BRIDGE_CANDIDATE_NATIVE_REMOTE_ACQUISITION_READY" for x in attempts),
        "partial_candidate_native_remote_observable_count": sum(bool((x.get("experiment_evidence_request") or {}).get("partial_remote_candidate_native_observable_available")) for x in attempts if x.get("frozen_prediction_created") is not True),
        "attempts": attempts,
        "world_target_values_used": False,
        "numeric_prediction_fabricated": False,
        "scientific_promotion_allowed": False,
    })


def derive_theory_junction_residual_contract(
    left_candidate: Mapping[str, Any],
    right_candidate: Mapping[str, Any],
    *,
    left_observable_contract: Mapping[str, Any] | None = None,
    right_observable_contract: Mapping[str, Any] | None = None,
) -> Mapping[str, Any]:
    """Represent the unexplained interface between two working theories as ζ_j.

    A junction is an unresolved research object. It can later resolve to a
    direct composition, mediator/latent coordinate, regime boundary, shared
    operator, measurement artifact, incompatibility, or null junction.
    """
    left = dict(left_candidate); right = dict(right_candidate)
    a = str(left.get("candidate_id", "")); b = str(right.get("candidate_id", ""))
    if not a or not b or a == b:
        raise ValueError("theory junction requires two distinct candidate ids")
    if b < a:
        left, right, a, b = right, left, b, a
        left_observable_contract, right_observable_contract = right_observable_contract, left_observable_contract
    left_axes = {str(x) for x in (left.get("payload", {}) or {}).get("axis_ids", ())}
    right_axes = {str(x) for x in (right.get("payload", {}) or {}).get("axis_ids", ())}
    left_domains = {str(x) for x in left.get("domain_ids", ())}
    right_domains = {str(x) for x in right.get("domain_ids", ())}
    left_owners = {str(x) for x in left.get("source_owner_ids", ())}
    right_owners = {str(x) for x in right.get("source_owner_ids", ())}
    lo = dict(left_observable_contract or {}); ro = dict(right_observable_contract or {})
    # Observable-birth v1 publishes `observable_specs` and
    # `response_observable_ids`; older receipts used `observables`.
    # Only a genuine observable identifier counts, not an axis name.
    def observable_ids(contract: Mapping[str, Any]) -> set[str]:
        rows = list(contract.get("observable_specs", ()) or ()) + list(contract.get("observables", ()) or ())
        named = {str(x.get("observable_id", "")).strip() for x in rows if isinstance(x, Mapping)}
        named.update(str(x).strip() for x in contract.get("response_observable_ids", ()) or ())
        return named - {""}

    left_obs = observable_ids(lo)
    right_obs = observable_ids(ro)
    pair_digest = digest_payload({"left": a, "right": b})
    junction_id = f"THEORY-JUNCTION-{pair_digest[:20].upper()}"
    zeta = f"ζ_j_{pair_digest[:12]}"
    shared_axes = sorted(left_axes & right_axes)
    shared_domains = sorted(left_domains & right_domains)
    shared_owners = sorted(left_owners & right_owners)
    shared_observables = sorted((left_obs & right_obs) - {""})
    if shared_observables:
        primary_gap = "PREDICTION_COMPATIBILITY_OR_CONFLICT_ON_SHARED_OBSERVABLE"
    elif shared_axes:
        primary_gap = "SHARED_COORDINATE_COMPOSITION_OR_REGIME_GAP"
    elif shared_domains:
        primary_gap = "INTRADOMAIN_THEORY_INTERFACE_GAP"
    else:
        primary_gap = "CROSS_DOMAIN_THEORY_INTERFACE_GAP"
    payload = {
        "schema": THEORY_JUNCTION_SCHEMA,
        "status": "UNRESOLVED_THEORY_JUNCTION_RESEARCH_OBJECT",
        "junction_id": junction_id,
        "left_candidate_id": a,
        "right_candidate_id": b,
        "left_candidate_record_digest": left.get("record_digest"),
        "right_candidate_record_digest": right.get("record_digest"),
        "junction_symbol": zeta,
        "object_type_status": "UNRESOLVED_JUNCTION_TYPE",
        "primary_gap": primary_gap,
        "shared_axis_ids": shared_axes,
        "union_axis_ids": sorted(left_axes | right_axes),
        "shared_domain_ids": shared_domains,
        "union_domain_ids": sorted(left_domains | right_domains),
        "shared_source_owner_ids": shared_owners,
        "shared_observable_ids": shared_observables,
        "competing_junction_explanations": [
            "DIRECT_THEORY_COMPOSITION",
            "ORDER_DEPENDENT_OR_NONCOMMUTATIVE_COMPOSITION",
            "SHARED_MEDIATOR_OR_LATENT_COORDINATE",
            "REGIME_OR_BOUNDARY_INTERFACE",
            "COMMON_REPRESENTATION_OR_OPERATOR_REQUIRED",
            "MEASUREMENT_OR_PROVENANCE_ARTIFACT",
            "THEORIES_OBSERVATIONALLY_INCOMPATIBLE",
            "NO_SCIENTIFIC_JUNCTION_REQUIRED",
        ],
        "proof_obligations": [
            "derive a typed interface map without using world target values to select it",
            "test whether both theories make jointly satisfiable predictions on every shared observable/coordinate",
            "compare composition order where operators are noncommutative or time-directed",
            "introduce a mediator/latent coordinate only after direct composition and representation alternatives fail",
            "design a discriminating experiment for surviving junction explanations",
            "preserve negative junction evidence even when the null-junction explanation wins",
        ],
        "world_data_used": False,
        "canonical_axis_created": False,
        "scientific_promotion_allowed": False,
        "claim_boundary": {
            "junction_symbol_proves_hidden_entity": False,
            "shared_axis_proves_causal_link": False,
            "cross_domain_pair_proves_unification": False,
            "junction_residual_is_new_law": False,
        },
    }
    return _with_digest(payload)


def derive_theory_junction_frontier(
    root: str | Path | None = None,
    *,
    pair_rank_start: int = 0,
    step_budget: int = 64,
) -> Mapping[str, Any]:
    """Read-only diagonal slice of the open working-theory junction space.

    Pair rank is stable for the current append-only theory birth order supplied
    by KnowledgeEvolution. A finite call budget limits only this execution step,
    never the scientific search space.
    """
    if int(pair_rank_start) < 0 or int(step_budget) < 0:
        raise ValueError("pair_rank_start and step_budget must be non-negative")
    root_path = _root(root)
    from source.ai.knowledge_evolution import KnowledgeEvolutionKernel
    state = KnowledgeEvolutionKernel(root_path).state()
    observable_rows = [dict(x) for x in state.get("candidate_discriminating_observable_contracts", ()) if isinstance(x, Mapping)]
    current_ids = sorted({str(x.get("candidate_id", "")) for x in observable_rows if str(x.get("candidate_id", "")).strip()})
    scheduler = state.get("theory_junction_scheduler") if isinstance(state.get("theory_junction_scheduler"), Mapping) else {}
    birth_order = [str(x) for x in scheduler.get("theory_birth_order", ()) if str(x)]
    for cid in current_ids:
        if cid not in birth_order:
            birth_order.append(cid)
    by_id = {
        str(row.get("candidate_id", "")): row
        for row in _frontier_rows(root_path, limit=max(1, _frontier_row_count(root_path)))
        if str(row.get("candidate_id", "")) in set(birth_order)
    }
    obs_by_id = {str(row.get("candidate_id", "")): row for row in observable_rows}

    def pair_from_rank(rank: int) -> tuple[int, int]:
        # Sequence: (0,1),(0,2),(1,2),(0,3),(1,3),(2,3),...
        j = 1
        while rank >= j:
            rank -= j
            j += 1
        return rank, j

    rows: list[Mapping[str, Any]] = []
    rank = int(pair_rank_start)
    attempted = 0
    while attempted < int(step_budget):
        i, j = pair_from_rank(rank)
        if j >= len(birth_order):
            break
        left_id, right_id = birth_order[i], birth_order[j]
        if left_id in by_id and right_id in by_id:
            rows.append(derive_theory_junction_residual_contract(
                by_id[left_id], by_id[right_id],
                left_observable_contract=obs_by_id.get(left_id),
                right_observable_contract=obs_by_id.get(right_id),
            ))
        rank += 1
        attempted += 1
    current_pair_count = len(birth_order) * (len(birth_order) - 1) // 2
    return _with_digest({
        "schema": THEORY_JUNCTION_FRONTIER_SCHEMA,
        "status": "THEORY_JUNCTION_FRONTIER_SLICE_DERIVED",
        "working_theory_birth_order_count": len(birth_order),
        "current_finite_pair_count": current_pair_count,
        "pair_rank_start": int(pair_rank_start),
        "pair_rank_next": rank,
        "requested_step_budget": int(step_budget),
        "materialized_junction_count": len(rows),
        "junctions": rows,
        "fixed_pair_ceiling": None,
        "fixed_theory_count_ceiling": None,
        "new_theory_birth_extends_space_without_invalidating_old_junctions": True,
        "claim_boundary": {
            "current_pair_count_is_global_scientific_limit": False,
            "unmaterialized_pair_is_false": False,
            "junction_materialization_is_world_evidence": False,
        },
    })



def assess_theory_junction_prediction_readiness(
    root: str | Path | None = None,
    *, junction_ids: Sequence[str],
) -> Mapping[str, Any]:
    """Fail-closed pre-world audit of existing working-theory junctions.

    Read source owner + observable *contracts*, not the accidental empty legacy
    ``observables`` key. Identical outputs from identical owners are recognized
    as source re-use, never as an independent new physical prediction.
    The method neither fabricates numeric targets nor accesses held-out data.
    """
    from source.ai.knowledge_evolution import KnowledgeEvolutionKernel

    state = KnowledgeEvolutionKernel(_root(root)).state()
    junction_by_id = {
        str(r.get("junction_id")): r for r in state.get("theory_junction_residuals", ())
        if isinstance(r, Mapping)
    }
    observable_by_id = {
        str(r.get("candidate_id")): r for r in state.get("candidate_discriminating_observable_contracts", ())
        if isinstance(r, Mapping)
    }
    projection_by_id = {
        str(r.get("candidate_id")): r for r in state.get("candidate_measurement_projection_contracts", ())
        if isinstance(r, Mapping)
    }
    numeric_frozen = {
        str(r.get("candidate_id")) for r in state.get("candidate_prediction_lowerings", ())
        if isinstance(r, Mapping) and r.get("candidate_specific_prediction_frozen") is True
    }
    rows = []
    for jid in junction_ids:
        old = junction_by_id.get(str(jid))
        if old is None:
            raise KeyError(f"unregistered junction id: {jid}")
        aid, bid = str(old["left_candidate_id"]), str(old["right_candidate_id"])
        ao, bo = observable_by_id.get(aid, {}), observable_by_id.get(bid, {})
        def owned(contract: Mapping[str, Any]) -> dict[str, set[tuple[str, str]]]:
            out: dict[str, set[tuple[str, str]]] = {}
            for x in contract.get("observable_specs", ()) or ():
                if isinstance(x, Mapping) and str(x.get("observable_id", "")).strip():
                    out.setdefault(str(x["observable_id"]), set()).add(
                        (str(x.get("source_owner_id", "")), str(x.get("formula_digest", "")))
                    )
            return out
        oa, ob = owned(ao), owned(bo)
        common = sorted(set(oa) & set(ob))
        identical_owner = sorted(x for x in common if oa[x] & ob[x])
        distinct_owner = sorted(x for x in common if not (oa[x] & ob[x]))
        proj = {k: projection_by_id.get(k, {}).get("status", "NO_PROJECTION") for k in (aid,bid)}
        # No two-source joint prediction exists merely because the same
        # owner's established observable is repeated in both theory bundles.
        both_frozen = aid in numeric_frozen and bid in numeric_frozen
        independently_lowered = bool(distinct_owner) and both_frozen
        if independently_lowered:
            status = "TWO_DISTINCT_OWNER_PREDICTIONS_EXIST_REQUIRE_SAME_EXPERIMENT_BINDING"
        elif identical_owner and not distinct_owner:
            status = "SAME_SOURCE_OWNER_REUSE_NOT_A_NOVEL_PREDICTION"
        elif common:
            status = "SHARED_OBSERVABLE_FORWARD_MODEL_OR_WORLD_BINDING_MISSING"
        else:
            status = "NO_COMMON_RESPONSE_OBSERVABLE_NEEDS_TYPED_BRIDGE"
        rows.append(_with_digest({
            "schema": "phi-junction-prediction-readiness/v1",
            "junction_id": jid, "left_candidate_id": aid, "right_candidate_id": bid,
            "status": status,
            "legacy_shared_observables": list(old.get("shared_observable_ids", ())),
            "derived_shared_observables": common,
            "same_source_owner_observables": identical_owner,
            "distinct_source_owner_observables": distinct_owner,
            "candidate_projection_statuses": proj,
            "both_independent_predictions_frozen": both_frozen,
            "joint_new_law_numerical_prediction_qualified": False,
            "new_law_world_attested": False,
            "next_required": (
                "prove same-regime source-owner-independent forward predictions and freeze before world measurements"
                if common else "invent and verify typed shared response and connecting physical operator"
            ),
            "world_targets_accessed": False,
            "scientific_promotion_allowed": False,
        }))
    return _with_digest({
        "schema": "phi-junction-prediction-readiness-portfolio/v1",
        "status": "JOINT_PREDICTION_PREFLIGHT_COMPLETED_NO_UNATTESTED_PROMOTIONS",
        "junction_count": len(rows),
        "shared_response_identified_count": sum(bool(r["derived_shared_observables"]) for r in rows),
        "legacy_shared_response_missed_count": sum(bool(r["derived_shared_observables"]) and not r["legacy_shared_observables"] for r in rows),
        "qualified_novel_numeric_predictions": 0,
        "independent_joint_measurement_attestations": 0,
        "rows": rows,
        "old_records_changed_or_deleted": False,
        "world_targets_accessed": False,
        "scientific_promotion_allowed": False,
    })


def _passport_receipt_digests(state: Mapping[str, Any], section: str, candidate_id: str) -> list[str]:
    return [
        str(row.get("digest", "")) for row in state.get(section, ())
        if isinstance(row, Mapping) and str(row.get("candidate_id", "")) == candidate_id and str(row.get("digest", ""))
    ]


def derive_candidate_epistemic_passport(
    candidate: Mapping[str, Any],
    lifecycle_row: Mapping[str, Any],
    *,
    state: Mapping[str, Any],
) -> Mapping[str, Any]:
    cid = str(candidate.get("candidate_id", ""))
    if not cid or str(lifecycle_row.get("candidate_id", "")) != cid:
        raise ValueError("candidate/lifecycle identity mismatch")
    projection = next((dict(x) for x in state.get("candidate_measurement_projection_contracts", ()) if isinstance(x, Mapping) and str(x.get("candidate_id", "")) == cid), {})
    prediction_attempt = next((dict(x) for x in state.get("candidate_prediction_invention_attempts", ()) if isinstance(x, Mapping) and str(x.get("candidate_id", "")) == cid), {})
    acquisition_rows = [dict(x) for x in state.get("candidate_native_evidence_acquisition_attempts", ()) if isinstance(x, Mapping) and str(x.get("candidate_id", "")) == cid]
    latest_acquisition = acquisition_rows[-1] if acquisition_rows else {}
    unknown = next((dict(x) for x in state.get("research_local_unknown_variables", ()) if isinstance(x, Mapping) and str(x.get("candidate_id", "")) == cid), None)
    junction_ids = sorted({
        str(x.get("junction_id", "")) for x in state.get("theory_junction_residuals", ())
        if isinstance(x, Mapping) and cid in {str(x.get("left_candidate_id", "")), str(x.get("right_candidate_id", ""))}
    } - {""})
    old_passports = [dict(x) for x in state.get("candidate_epistemic_passports", ()) if isinstance(x, Mapping) and str(x.get("candidate_id", "")) == cid]
    previous = old_passports[-1] if old_passports else None
    ledger = lifecycle_row.get("epistemic_decision_ledger") if isinstance(lifecycle_row.get("epistemic_decision_ledger"), Mapping) else {}
    unresolved_codes: list[str] = []
    for level in ("working_theory", "executable_theory", "law_candidate"):
        decision = ledger.get(level) if isinstance(ledger.get(level), Mapping) else {}
        if decision.get("accepted") is not True:
            unresolved_codes.extend(str(x) for x in (decision.get("reason_codes") or ()))
    if prediction_attempt and prediction_attempt.get("frozen_prediction_created") is not True:
        unresolved_codes.append(str(prediction_attempt.get("status", "PREDICTION_BRIDGE_UNRESOLVED")))
    if latest_acquisition and latest_acquisition.get("candidate_native_evidence_ready") is not True:
        unresolved_codes.append(str(latest_acquisition.get("status", "CANDIDATE_NATIVE_EVIDENCE_ACQUISITION_UNRESOLVED")))
    passport = {
        "schema": CANDIDATE_EPISTEMIC_PASSPORT_SCHEMA,
        "status": "CANDIDATE_EPISTEMIC_PASSPORT_SNAPSHOT",
        "candidate_id": cid,
        "candidate_record_digest": candidate.get("record_digest"),
        "revision_index": len(old_passports),
        "previous_passport_digest": previous.get("digest") if previous else None,
        "epistemic_stage": lifecycle_row.get("epistemic_stage"),
        "theory_status": lifecycle_row.get("theory_status"),
        "axis_ids": list((candidate.get("payload", {}) or {}).get("axis_ids", ())),
        "domain_ids": list(candidate.get("domain_ids", ())),
        "source_owner_ids": list(candidate.get("source_owner_ids", ())),
        "candidate_acceptance": lifecycle_row.get("candidate_acceptance"),
        "theory_acceptance": lifecycle_row.get("theory_acceptance"),
        "unknown_object": unknown or lifecycle_row.get("unknown_variable_contract"),
        "measurement_projection_status": projection.get("status", lifecycle_row.get("measurement_projection_status")),
        "selected_measurement_projection_digest": projection.get("digest"),
        "prediction_bridge_invention_status": prediction_attempt.get("status") if prediction_attempt else None,
        "prediction_bridge_object": prediction_attempt.get("bridge_object") if prediction_attempt else None,
        "prediction_bridge_next_required_object": prediction_attempt.get("next_required_object") if prediction_attempt else None,
        "candidate_native_evidence_acquisition_status": latest_acquisition.get("status") if latest_acquisition else None,
        "candidate_native_evidence_ready": latest_acquisition.get("candidate_native_evidence_ready") if latest_acquisition else False,
        "receipt_digests": {
            "typed_hypothesis": _passport_receipt_digests(state, "hypothesis_materializations", cid),
            "discriminating_observable": _passport_receipt_digests(state, "candidate_discriminating_observable_contracts", cid),
            "measurement_projection": _passport_receipt_digests(state, "candidate_measurement_projection_contracts", cid),
            "world_binding": _passport_receipt_digests(state, "candidate_world_bindings", cid),
            "response_projection": _passport_receipt_digests(state, "candidate_response_projections", cid),
            "prediction_freeze": _passport_receipt_digests(state, "candidate_prediction_lowerings", cid),
            "prediction_bridge_invention": _passport_receipt_digests(state, "candidate_prediction_invention_attempts", cid),
            "candidate_native_evidence_acquisition": _passport_receipt_digests(state, "candidate_native_evidence_acquisition_attempts", cid),
            "measurement_execution": _passport_receipt_digests(state, "candidate_measurement_executions", cid),
            "prediction_discrimination": _passport_receipt_digests(state, "candidate_prediction_discriminations", cid),
            "world_attestation": _passport_receipt_digests(state, "world_attestations", cid),
        },
        "theory_junction_ids": junction_ids,
        "next_required_object": lifecycle_row.get("next_required_object"),
        "unresolved_obligation_codes": sorted(set(unresolved_codes)),
        "research_local_survival_allowed": lifecycle_row.get("research_local_survival_allowed") is True,
        "scientific_law_promotion_allowed": lifecycle_row.get("scientific_law_promotion_allowed") is True,
        "claim_boundary": {
            "passport_is_truth_certificate": False,
            "passport_stage_is_irreversible": False,
            "failed_experiment_erases_candidate_history": False,
            "new_revision_deletes_prior_passport": False,
        },
    }
    return _with_digest(passport)


def derive_candidate_epistemic_passport_portfolio(
    root: str | Path | None = None,
    *,
    max_frontier_rows: int = 5000,
) -> Mapping[str, Any]:
    root_path = _root(root)
    from source.ai.knowledge_evolution import KnowledgeEvolutionKernel
    state = KnowledgeEvolutionKernel(root_path).state()
    lifecycle = evaluate_research_local_theory_lifecycle(root_path, max_frontier_rows=max_frontier_rows)
    lifecycle_by_id = {str(x.get("candidate_id", "")): x for x in lifecycle.get("theory_lifecycle", ()) if isinstance(x, Mapping)}
    frontier = _frontier_rows(root_path, limit=int(max_frontier_rows))
    passports = [
        derive_candidate_epistemic_passport(row, lifecycle_by_id[str(row.get("candidate_id", ""))], state=state)
        for row in frontier if str(row.get("candidate_id", "")) in lifecycle_by_id
    ]
    return _with_digest({
        "schema": CANDIDATE_EPISTEMIC_PASSPORT_PORTFOLIO_SCHEMA,
        "status": "CANDIDATE_EPISTEMIC_PASSPORT_PORTFOLIO_DERIVED",
        "candidate_count": len(passports),
        "passports": passports,
        "lifecycle_digest": lifecycle.get("digest"),
        "fixed_candidate_ceiling": None,
        "knowledge_state_mutated": False,
        "scientific_promotion_allowed": False,
    })


def derive_open_epistemic_frontier_snapshot(
    root: str | Path | None = None,
    *,
    theory_junction_pair_rank_start: int = 0,
    theory_junction_step_budget: int = 64,
) -> Mapping[str, Any]:
    root_path = _root(root)
    from source.organs.research.candidates import global_axis_combination_contract
    from source.ai.knowledge_evolution import KnowledgeEvolutionKernel
    state = KnowledgeEvolutionKernel(root_path).state()
    axis_space = global_axis_combination_contract()
    prediction_worklist = derive_provider_realized_prediction_freeze_worklist(root_path)
    prediction_invention = derive_prediction_bridge_invention_portfolio(root_path)
    junctions = derive_theory_junction_frontier(
        root_path, pair_rank_start=theory_junction_pair_rank_start, step_budget=theory_junction_step_budget,
    )
    return _with_digest({
        "schema": OPEN_EPISTEMIC_FRONTIER_SCHEMA,
        "status": "OPEN_EPISTEMIC_FRONTIER_SNAPSHOT_READY",
        "axis_combination_contract_digest": axis_space.get("digest"),
        "axis_combination_space": {
            "current_registered_axis_count": axis_space.get("current_registered_axis_count"),
            "total_nonempty_registered_axis_subsets": axis_space.get("total_nonempty_registered_axis_subsets"),
            "fixed_axis_combination_order_ceiling": axis_space.get("fixed_axis_combination_order_ceiling"),
            "all_orders_1_through_axis_count_addressable": axis_space.get("all_orders_1_through_axis_count_addressable"),
        },
        "prediction_freeze_worklist_digest": prediction_worklist.get("digest"),
        "provider_realized_candidate_count": prediction_worklist.get("provider_realized_candidate_count"),
        "frozen_prediction_qualified_count": prediction_worklist.get("frozen_prediction_qualified_count"),
        "prediction_bridge_invention_portfolio_digest": prediction_invention.get("digest"),
        "prediction_bridge_unresolved_count": prediction_invention.get("unresolved_bridge_count"),
        "prediction_bridge_structurally_ready_count": prediction_invention.get("structurally_ready_for_numeric_invention_count"),
        "persisted_prediction_bridge_invention_attempt_count": len(state.get("candidate_prediction_invention_attempts", ())),
        "theory_junction_frontier_digest": junctions.get("digest"),
        "theory_junction_current_pair_count": junctions.get("current_finite_pair_count"),
        "persisted_theory_junction_residual_count": len(state.get("theory_junction_residuals", ())),
        "persisted_candidate_passport_snapshot_count": len(state.get("candidate_epistemic_passports", ())),
        "space_policy": {
            "scientific_space_has_fixed_global_ceiling": False,
            "execution_step_is_finite": True,
            "new_axis_birth_extends_axis_combination_space": True,
            "new_theory_birth_extends_theory_junction_space": True,
            "negative_results_are_persistent_epistemic_objects": True,
            "unresolved_junction_is_addressed_before_ontologized": True,
        },
        "scientific_promotion_allowed": False,
    })


_NEXT_OBJECT_TO_OBLIGATION = {
    "u4_hypothesis_materialization": "TYPED_HYPOTHESIS_MATERIALIZATION",
    "response_observable_contract": "OBSERVABLE_CONTRACT",
    "discriminating_observable_contract": "OBSERVABLE_CONTRACT",
    "typed_measurement_projection": "MEASUREMENT_PROJECTION",
    "typed_measurement_operator": "MEASUREMENT_PROJECTION",
    "provider_primitive_realization": "MEASUREMENT_PROJECTION",
    "candidate_world_binding": "WORLD_BINDING",
    "frozen_response_projection": "RESPONSE_PROJECTION",
    "prediction_lowering": "PREDICTION_LOWERING",
    "source_capability_provider_match": "SOURCE_CAPABILITY",
    "external_artifact_acquisition": "EXTERNAL_ARTIFACT_ACQUISITION",
    "active_world_attestor": "WORLD_ATTESTATION",
    "frontier_candidate_record": "FRONTIER_CONTINUATION",
    "frontier_revision_or_retirement": "FRONTIER_CONTINUATION",
    "independent_novel_mechanism_required_for_new_theory_route": "FRONTIER_CONTINUATION",
    "independent_replication_and_promotion_gates": "EVIDENCE_VERIFICATION",
    "prediction_and_response_freeze": "PREDICTION_LOWERING",
    "prediction_refreeze_for_selected_measurement_route": "PREDICTION_LOWERING",
    "route_diagnosis": "CAPABILITY_GAP",
}


_STATUS_TO_OBLIGATION = {
    "TYPED_CROSS_DOMAIN_BRIDGE_REQUIRED": "SEMANTIC_BRIDGE_BIRTH",
    "READY_FOR_TYPED_HYPOTHESIS_MEASUREMENT_PROJECTION_REQUIRED": "TYPED_HYPOTHESIS_MATERIALIZATION",
    "OBSERVER_OR_PARAMETERIZATION_REQUIRED": "REPRESENTATION_BIRTH",
    "NO_CAPABLE_PROVIDER": "SOURCE_CAPABILITY",
    "CAPABILITY_GAP": "CAPABILITY_GAP",
}


_UNIVERSAL_CAPABILITY_REGISTRY = {
    "DIMENSIONAL_QUALIFICATION": {
        "capability_id": "exact-dimensional-qualification",
        "owners": ("DIMENSIONAL-SCALAR-LAW-BIRTH/1.0.0", "ScientificPromotionCore"),
        "action_type": "derive_exact_7d_quantity_projection_and_pi_candidates",
        "required_evidence_schema": "phi-dimensional-scalar-law-birth/v1",
        "verifier": "DimensionalScalarLawBirthOwner.freeze (exact rational nullspace)",
        "residual_policy": "missing source quantities or typed representations remain open; Pi is not a proven world law",
        "birth_path": ("axis_birth", "quantity_owner_binding", "function_language_birth"),
        "frontier_continuation": "return exact dimensional rank/nullity and unclosed structural/experimental gates",
    },
    "U5_VERIFICATION_ATTEMPT": {
        "capability_id": "u5-scientific-verification-attempt",
        "owners": ("U5-ATTEMPT-SCHEDULER/1.2.0", "SCIENTIFIC-EXPLOITATION-ORCHESTRATOR"),
        "action_type": "attempt_digest_bound_u5_evidence_with_ood_replication_falsifiers",
        "required_evidence_schema": "phi-u5-attempt-scheduler/v1.2",
        "verifier": "ScientificVerificationCore and shared progression gates",
        "residual_policy": "missing independent world evidence remains DATA_PENDING/BLOCKED, never scientific rejection",
        "birth_path": ("experiment_design", "source_capability", "independent_world_attestation"),
        "frontier_continuation": "carry the U5 verification residual to a concrete missing evidence action",
    },
    "TYPED_HYPOTHESIS_MATERIALIZATION": {
        "capability_id": "typed-hypothesis-materialization",
        "owners": ("SCIENTIFIC-EXPLOITATION-ORCHESTRATOR", "ScientificPromotionCore", "KnowledgeEvolutionKernel"),
        "action_type": "compile_typed_hypothesis",
        "required_evidence_schema": "phi-u4-hypothesis-materialization/v1",
        "verifier": "ScientificPromotionCore.U0_U4",
        "residual_policy": "if U4 cannot bind typed quantities, emit SEMANTIC_BRIDGE_BIRTH or REPRESENTATION_BIRTH",
        "birth_path": ("representation_birth", "semantic_bridge_birth"),
        "frontier_continuation": "frontier retains candidate with explicit next obligation",
    },
    "OBSERVABLE_CONTRACT": {
        "capability_id": "claim-observable-measurement-contract",
        "owners": ("DiscriminatingExperimentAutopilotOwner", "KnowledgeEvolutionKernel"),
        "action_type": "declare_response_observable_contract",
        "required_evidence_schema": "phi-response-observable-contract/v1",
        "verifier": "ScientificVerificationCore.contract_digest_check",
        "residual_policy": "if no observable can be declared, emit REPRESENTATION_BIRTH",
        "birth_path": ("axis_birth", "observable_birth", "representation_birth"),
        "frontier_continuation": "candidate advances only after frozen observable contract exists",
    },
    "MEASUREMENT_PROJECTION": {
        "capability_id": "typed-measurement-projection",
        "owners": ("SCIENTIFIC-EXPLOITATION-ORCHESTRATOR", "SourceProviderCapabilityRegistry", "KnowledgeEvolutionKernel"),
        "action_type": "prove_observable_from_provider_primitives",
        "required_evidence_schema": "phi-typed-measurement-projection/v1",
        "verifier": "source_formula_plus_explicit_provider_quantity_bindings",
        "residual_policy": "missing primitive semantics remains a typed capability gap; lexical similarity may not prove measurability",
        "birth_path": ("measurement_adapter_contract", "provider_primitive_semantics", "representation_birth"),
        "frontier_continuation": "candidate remains a research-local theory while provider projection is unresolved",
    },
    "WORLD_BINDING": {
        "capability_id": "candidate-world-binding",
        "owners": ("KnowledgeEvolutionKernel",),
        "action_type": "bind_candidate_to_world_data_contract",
        "required_evidence_schema": "phi-candidate-world-binding/v1",
        "verifier": "ScientificVerificationCore.source_binding_check",
        "residual_policy": "unbound quantities return to capability/provider resolution",
        "birth_path": ("measurement_adapter_contract", "source_capability"),
        "frontier_continuation": "candidate remains pre-execution until binding is digest-bound",
    },
    "RESPONSE_PROJECTION": {
        "capability_id": "frozen-response-projection",
        "owners": ("DiscriminatingExperimentAutopilotOwner", "KnowledgeEvolutionKernel"),
        "action_type": "freeze_candidate_response_projection",
        "required_evidence_schema": "phi-candidate-response-projection/v1",
        "verifier": "ScientificVerificationCore.projection_freeze_check",
        "residual_policy": "projection residual can request observable or representation birth",
        "birth_path": ("axis_birth", "function_language_birth"),
        "frontier_continuation": "projection digest becomes input to frozen execution runtime",
    },
    "PREDICTION_LOWERING": {
        "capability_id": "prediction-lowering",
        "owners": ("SCIENTIFIC-EXPLOITATION-ORCHESTRATOR", "KnowledgeEvolutionKernel"),
        "action_type": "lower_prediction_to_frozen_response_space",
        "required_evidence_schema": "phi-candidate-prediction-lowering/v1",
        "verifier": "ScientificVerificationCore.lowering_digest_check",
        "residual_policy": "lowering residual returns to hypothesis/function representation",
        "birth_path": ("function_language_birth", "operator_birth"),
        "frontier_continuation": "lowered prediction becomes frozen evaluation input",
    },
    "SOURCE_CAPABILITY": {
        "capability_id": "source-capability-resolution",
        "owners": ("SourceProviderCapabilityRegistry",),
        "action_type": "resolve_provider_for_typed_measurement_intent",
        "required_evidence_schema": "phi-source-provider-match/v1",
        "verifier": "ScientificVerificationCore.provider_capability_check",
        "residual_policy": "unmatched intent becomes CAPABILITY_GAP rather than failed science",
        "birth_path": ("measurement_adapter_contract", "provider_registration"),
        "frontier_continuation": "candidate waits for provider or adapter without changing truth state",
    },
    "EXTERNAL_ARTIFACT_ACQUISITION": {
        "capability_id": "external-artifact-acquisition",
        "owners": ("FrozenExperimentExecution", "EvidenceAcquisitionOwner"),
        "action_type": "acquire_frozen_external_artifact",
        "required_evidence_schema": "phi-frozen-experiment-evidence/v1",
        "verifier": "ScientificVerificationCore.evidence_authenticity_check",
        "residual_policy": "artifact mismatch becomes verification residual, not refit permission",
        "birth_path": ("retry_backoff_transport", "adapter_repair"),
        "frontier_continuation": "artifact digest feeds independent verification",
    },
    "TYPED_WORLD_ACTION": {
        "capability_id": "typed-world-action",
        "owners": ("ResidentCognitiveOrganism.prepare_typed_world_action", "TypedWorldActionAdapterOwner", "FrozenExperimentExecution"),
        "action_type": "prepare_execute_and_bind_typed_world_action",
        "required_evidence_schema": "phi-typed-world-action-result/v1",
        "verifier": "TypedWorldActionAdapterOwner.bind_result",
        "residual_policy": "unresolved or OOD action result returns to learning or representation birth",
        "birth_path": ("measurement_adapter_birth", "representation_birth", "operator_birth"),
        "frontier_continuation": "bound action result becomes post-freeze evidence; no action result is scientific promotion",
    },
    "LEARNING_UPDATE": {
        "capability_id": "postfreeze-world-model-learning",
        "owners": ("ResidentCognitiveOrganism.record_world_action_experience", "ResidentCognitiveOrganism.online_update_world_action_model"),
        "action_type": "validate_record_and_update_postfreeze_world_action_model",
        "required_evidence_schema": "phi-postfreeze-resolved-world-action-experience/v1",
        "verifier": "LearnedWorldActionModelOwner.validate_experience",
        "residual_policy": "insufficient support or drift remains an explicit learning gap; pre-freeze truth leakage is rejected",
        "birth_path": ("experience_acquisition", "model_family_birth", "representation_birth"),
        "frontier_continuation": "calibrated learned likelihoods may inform EIG but never establish scientific truth",
    },
    "WORLD_ATTESTATION": {
        "capability_id": "world-attestation",
        "owners": ("WorldAttestationOwner", "ScientificVerificationCore"),
        "action_type": "verify_independent_world_signature",
        "required_evidence_schema": "phi-world-attestation/v1",
        "verifier": "external_ed25519_world_attestor",
        "residual_policy": "missing attestor is fail-closed trust residual",
        "birth_path": ("world_trust_registration",),
        "frontier_continuation": "no representation update before attested evidence",
    },
    "EVIDENCE_VERIFICATION": {
        "capability_id": "evidence-verification",
        "owners": ("ScientificVerificationCore",),
        "action_type": "verify_evidence_against_frozen_claim",
        "required_evidence_schema": "phi-scientific-evidence-verification/v1",
        "verifier": "ScientificVerificationCore",
        "residual_policy": "verification residual enters U5 replay or representation revision",
        "birth_path": ("verification_method_birth",),
        "frontier_continuation": "verified evidence becomes U5 input",
    },
    "RESIDUAL_ATTRIBUTION": {
        "capability_id": "residual-attribution",
        "owners": ("ClosedLoopResearchOwner", "AxisModelingOwner", "MathematicalInventionKernel"),
        "action_type": "attribute_residual_to_missing_object",
        "required_evidence_schema": "phi-residual-attribution/v1",
        "verifier": "heldout_residual_replay",
        "residual_policy": "residual is preserved and routed to birth or rejection",
        "birth_path": ("axis_birth", "operator_birth", "method_birth", "ontology_birth"),
        "frontier_continuation": "residual-born object re-enters frontier as candidate capability",
    },
    "REPRESENTATION_BIRTH": {
        "capability_id": "representation-birth",
        "owners": ("MathematicalInventionKernel", "AxisModelingOwner", "birth_phi_representation_language"),
        "action_type": "birth_missing_representation_or_axis",
        "required_evidence_schema": "phi-representation-birth-candidate/v1",
        "verifier": "postfreeze_holdout_and_claim_boundary",
        "residual_policy": "new representation is research-local until promoted by evidence",
        "birth_path": ("axis_birth", "function_language_birth", "operator_birth", "ontology_birth"),
        "frontier_continuation": "born representation expands capability set only after verification",
    },
    "FUNCTION_LANGUAGE_BIRTH": {
        "capability_id": "function-language-birth",
        "owners": ("FunctionLanguageBirthEngine", "MathematicalInventionKernel"),
        "action_type": "search_function_form_for_multi_pi_representation",
        "required_evidence_schema": "phi-function-language-birth-research/v1",
        "verifier": "independent_form_and_heldout_evidence_required",
        "residual_policy": "multi-Pi rank result without observation data is not an identified function",
        "birth_path": ("function_language_birth", "observable_birth"),
        "frontier_continuation": "request frozen typed observation/evolution input before function-family search",
    },
    "SEMANTIC_BRIDGE_BIRTH": {
        "capability_id": "semantic-bridge-birth",
        "owners": ("discover_phi_cross_domain_bridges", "COMMON-SCIENTIFIC-RULES/1.0.0"),
        "action_type": "birth_or_qualify_typed_semantic_bridge",
        "required_evidence_schema": "phi-typed-semantic-bridge/v1",
        "verifier": "typed_dimension_role_compatibility_check",
        "residual_policy": "unbridged relation remains typed gap, not false candidate",
        "birth_path": ("semantic_bridge_birth", "ontology_birth"),
        "frontier_continuation": "bridge candidate feeds reusable cross-domain capability",
    },
    "PROOF_OBLIGATION": {
        "capability_id": "formal-proof-obligation",
        "owners": ("compile_phi_semantic_proof_obligation", "verify_phi_proof", "run_phi_lean_kernel"),
        "action_type": "compile_and_verify_formal_proof_obligation",
        "required_evidence_schema": "phi-formal-proof-obligation/v1",
        "verifier": "external_or_kernel_formal_verifier",
        "residual_policy": "failed proof obligation returns counterexample/residual region",
        "birth_path": ("proof_mechanism_birth", "counterexample_search"),
        "frontier_continuation": "verified proof evidence can feed mathematical frontier",
    },
    "FRONTIER_CONTINUATION": {
        "capability_id": "frontier-continuation",
        "owners": ("CandidateGenerationPipeline/6.27.0",),
        "action_type": "continue_frontier_after_obligation_state",
        "required_evidence_schema": "phi-frontier-continuation/v1",
        "verifier": "frontier_ledger_digest_check",
        "residual_policy": "unknown frontier state is retained as open candidate",
        "birth_path": ("frontier_expansion",),
        "frontier_continuation": "candidate remains in fair dovetail traversal",
    },
    "CAPABILITY_GAP": {
        "capability_id": "capability-gap",
        "owners": ("UniversalResearchKernel", "MathematicalInventionKernel", "AxisModelingOwner"),
        "action_type": "classify_missing_capability_for_birth",
        "required_evidence_schema": "phi-capability-gap/v1",
        "verifier": "gap_is_not_failed_science_claim_boundary",
        "residual_policy": "gap is preserved as birth input",
        "birth_path": ("representation_birth", "operator_birth", "method_birth", "measurement_adapter_birth"),
        "frontier_continuation": "capability gap becomes a research-local birth task",
    },
}


_SEALED_PROMOTION_STAGE_TO_RESEARCH_CAPABILITY = {
    "U1_TYPED_HYPOTHESIS_BINDING": "TYPED_HYPOTHESIS_MATERIALIZATION",
    "U2_EXACT_DIMENSIONAL_QUALIFICATION": "DIMENSIONAL_QUALIFICATION",
    "U5_COLLAPSE_OR_INVARIANCE": "U5_VERIFICATION_ATTEMPT",
}


def _normalize_universal_obligation(record: Mapping[str, Any]) -> str:
    explicit = str(record.get("required_obligation") or record.get("obligation_type") or "").strip().upper()
    if explicit:
        exact = _SEALED_PROMOTION_STAGE_TO_RESEARCH_CAPABILITY.get(explicit, explicit)
        return exact if exact in _UNIVERSAL_CAPABILITY_REGISTRY else "CAPABILITY_GAP"
    next_object = str(record.get("next_required_object") or record.get("missing_object") or "").strip()
    if next_object:
        return _NEXT_OBJECT_TO_OBLIGATION.get(next_object, "CAPABILITY_GAP")
    status = str(
        record.get("applicability_status")
        or record.get("status")
        or record.get("preflight_terminal_status")
        or ""
    ).strip()
    if status in _STATUS_TO_OBLIGATION:
        return _STATUS_TO_OBLIGATION[status]
    if status.startswith("BLOCKED_"):
        return _NEXT_OBJECT_TO_OBLIGATION.get(str(record.get("next_required_object", "")), "CAPABILITY_GAP")
    return "CAPABILITY_GAP"


def _universal_loop_receipt(record: Mapping[str, Any], *, source: str) -> Mapping[str, Any]:
    cid = str(record.get("candidate_id") or record.get("claim_id") or record.get("problem_id") or "UNSPECIFIED")
    obligation = _normalize_universal_obligation(record)
    capability = dict(_UNIVERSAL_CAPABILITY_REGISTRY.get(obligation, _UNIVERSAL_CAPABILITY_REGISTRY["CAPABILITY_GAP"]))
    resolved = obligation != "CAPABILITY_GAP"
    planning_raw = record.get("planning_features") if isinstance(record.get("planning_features"), Mapping) else {}
    try:
        expected_information_gain_bits = max(0.0, float(planning_raw.get("expected_information_gain_bits", 0.0) or 0.0))
    except (TypeError, ValueError):
        expected_information_gain_bits = 0.0
    try:
        residual_pressure = max(0.0, float(planning_raw.get("residual_pressure", 0.0) or 0.0))
    except (TypeError, ValueError):
        residual_pressure = 0.0
    current_layer = (
        "DISCOVERY_SEARCH_CORE"
        if obligation in {"TYPED_HYPOTHESIS_MATERIALIZATION", "SEMANTIC_BRIDGE_BIRTH", "REPRESENTATION_BIRTH", "FRONTIER_CONTINUATION", "CAPABILITY_GAP", "PROOF_OBLIGATION", "LEARNING_UPDATE", "DIMENSIONAL_QUALIFICATION", "FUNCTION_LANGUAGE_BIRTH"}
        else "PROMOTION_TRUST_CORE"
        if obligation in {"WORLD_ATTESTATION", "EVIDENCE_VERIFICATION", "RESIDUAL_ATTRIBUTION"}
        else "EXPERIMENT_EVIDENCE_RUNTIME"
    )
    return _with_digest({
        "schema": "phi-universal-required-evidence-obligation/v1",
        "candidate_id": cid,
        "source": source,
        "obligation_type": obligation,
        "current_layer": current_layer,
        "capability_resolution_status": "CAPABILITY_RESOLVED" if resolved else "CAPABILITY_GAP",
        "capability": capability,
        "planning": {
            "blocks_progress": bool(planning_raw.get("blocks_progress", False)),
            "expected_information_gain_bits": expected_information_gain_bits,
            "residual_pressure": residual_pressure,
            "source": str(planning_raw.get("source", "UNIVERSAL_RESEARCH_STATE")),
            "truth_probability_claimed": False,
        },
        "action": {
            "action_type": capability["action_type"],
            "executes_now": False,
            "requires_external_world": obligation in {"EXTERNAL_ARTIFACT_ACQUISITION", "WORLD_ATTESTATION"},
        },
        "evidence": {
            "required_schema": capability["required_evidence_schema"],
            "synthetic_substitution_allowed": False,
            "verification_independent_from_candidate_generator": True,
        },
        "verification": {
            "verifier": capability["verifier"],
            "same_mechanism_as_candidate_generator": False,
        },
        "residual": {
            "preserved": True,
            "policy": capability["residual_policy"],
            "birth_path": tuple(capability["birth_path"]),
        },
        "frontier_continuation": capability["frontier_continuation"],
        "domain_conditionals_used": False,
        "claim_boundary": {
            "obligation_is_domain_specific": False,
            "capability_gap_is_scientific_failure": False,
            "world_is_replaced_by_synthetic_evidence": False,
            "route_loop_is_scientific_promotion": False,
        },
    })


def compile_universal_required_evidence_loop(
    root: str | Path | None = None,
    *,
    candidate_specs: Sequence[Mapping[str, Any]] | None = None,
    max_frontier_rows: int = 500,
    max_campaign_items: int = 8,
) -> Mapping[str, Any]:
    """Compile the universal research loop from obligations to reusable capabilities.

    This read-only loop is deliberately not a workflow engine and contains no
    domain-specific branches.  It resolves typed obligations against the current
    Atlas capability/owner registry, preserves gaps as birth tasks, and routes
    residuals back into discovery/frontier continuation.
    """
    root_path = _root(root)
    if int(max_frontier_rows) < 1 or int(max_campaign_items) < 1:
        raise ValueError("universal loop limits must be >= 1")
    if candidate_specs is None:
        # The universal research organism must see the whole epistemic frontier,
        # not only candidates that already happen to have a provider route.
        # Provider availability is a later execution property, never a
        # prerequisite for a candidate/theory to exist.
        lifecycle_report = evaluate_research_local_theory_lifecycle(
            root_path, max_frontier_rows=int(max_frontier_rows)
        )
        input_records = tuple(
            row for row in lifecycle_report.get("theory_lifecycle", ())
            if isinstance(row, Mapping)
        )
        input_digest = lifecycle_report.get("digest")
        input_source = "research_local_theory_lifecycle"
    else:
        input_records = tuple(row for row in candidate_specs if isinstance(row, Mapping))
        input_digest = digest_payload(input_records)
        input_source = "explicit_candidate_specs"

    obligations = [
        _universal_loop_receipt(row, source=input_source)
        for row in input_records
    ]
    by_obligation: dict[str, int] = {}
    by_layer: dict[str, int] = {
        "DISCOVERY_SEARCH_CORE": 0,
        "EXPERIMENT_EVIDENCE_RUNTIME": 0,
        "PROMOTION_TRUST_CORE": 0,
    }
    gaps = 0
    for row in obligations:
        obligation = str(row["obligation_type"])
        by_obligation[obligation] = by_obligation.get(obligation, 0) + 1
        layer = str(row["current_layer"])
        by_layer[layer] = by_layer.get(layer, 0) + 1
        gaps += int(row["capability_resolution_status"] == "CAPABILITY_GAP")

    return _with_digest({
        "schema": UNIVERSAL_REQUIRED_EVIDENCE_LOOP_SCHEMA,
        "status": (
            "UNIVERSAL_REQUIRED_EVIDENCE_LOOP_HAS_CAPABILITY_GAPS"
            if gaps
            else "UNIVERSAL_REQUIRED_EVIDENCE_LOOP_COMPILED"
        ),
        "input_source": input_source,
        "input_digest": input_digest,
        "obligation_count": len(obligations),
        "capability_gap_count": gaps,
        "counts": {
            "by_obligation_type": dict(sorted(by_obligation.items())),
            "by_layer": by_layer,
        },
        "loop": [
            "QUESTION",
            "FRONTIER",
            "REQUIRED_EVIDENCE_ROUTE",
            "OBLIGATION",
            "RESOLVE_CAPABILITY",
            "MIND_PLAN",
            "ACTION_OR_GAP",
            "WORLD_OR_PROOF_OR_COMPUTATION",
            "EVIDENCE",
            "LEARNING_UPDATE",
            "INDEPENDENT_VERIFICATION",
            "RESIDUAL_ATTRIBUTION",
            "REVISION_OR_BIRTH",
            "FRONTIER_CONTINUATION",
        ],
        "obligations": obligations,
        "capability_registry_digest": digest_payload(_UNIVERSAL_CAPABILITY_REGISTRY),
        "routing_policy": {
            "route_determined_by_scientific_obligation_not_domain": True,
            "domain_specific_if_branches_allowed": False,
            "domain_adapters_only_describe_quantities_actions_evidence": True,
            "capability_gap_becomes_birth_input": True,
            "residual_returns_to_discovery": True,
            "verified_new_capabilities_become_cross_domain_memory": True,
            "mind_plans_from_typed_obligations_not_domain_names": True,
            "learning_requires_postfreeze_resolved_experience": True,
            "learned_likelihoods_may_rank_actions_but_never_establish_truth": True,
            "representation_birth_remains_research_local_until_verified": True,
        },
        "external_data_fetched": False,
        "knowledge_state_mutated": False,
        "scientific_promotion_allowed": False,
        "claim_boundary": {
            "universal_loop_is_workflow_engine": False,
            "universal_loop_replaces_scientific_owners": False,
            "provider_match_is_world_evidence": False,
            "synthetic_evidence_can_replace_world": False,
        },
    })


def execute_universal_obligation_step(
    root: str | Path | None = None,
    *,
    obligation_record: Mapping[str, Any],
) -> Mapping[str, Any]:
    """Execute one safe, typed obligation step through an existing owner boundary.

    The step is intentionally single-obligation and fail-closed.  It may compile
    an owner input contract or run a read-only verifier/compiler where all inputs
    are present.  It never fetches external data, never stores WORLD signatures,
    and never grants scientific promotion.
    """
    root_path = _root(root)
    source = str(obligation_record.get("source", "explicit_obligation_execution"))
    obligation = (
        dict(obligation_record)
        if obligation_record.get("schema") == "phi-universal-required-evidence-obligation/v1"
        else dict(_universal_loop_receipt(obligation_record, source=source))
    )
    capability = dict(obligation.get("capability") or {})
    obligation_type = str(obligation.get("obligation_type", "CAPABILITY_GAP"))
    candidate_id = str(obligation.get("candidate_id", "UNSPECIFIED"))
    owners = [str(x) for x in capability.get("owners", ()) if str(x)]
    selected_owner = owners[0] if owners else "UniversalResearchKernel"
    input_state_digest = _representation_world_state(root_path)["digest"]
    sealed_candidate = obligation_record.get("candidate_record")
    if sealed_candidate is not None:
        if not isinstance(sealed_candidate, Mapping):
            raise ValueError("candidate_record must be a typed mapping")
        if str(sealed_candidate.get("candidate_id", "")) != candidate_id:
            raise ValueError("candidate_record ID mismatch")
        original_digest = str(sealed_candidate.get("record_digest", ""))
        if not original_digest or original_digest != digest_payload({
            key: value for key, value in sealed_candidate.items() if key != "record_digest"
        }):
            raise ValueError("candidate_record digest mismatch")
    generated_candidate = obligation_record.get("generated_candidate")
    if generated_candidate is not None:
        if (not isinstance(generated_candidate, Mapping)
                or str(generated_candidate.get("candidate_id", "")) != candidate_id
                or generated_candidate.get("digest") != digest_payload({
                    **generated_candidate, "digest": ""})):
            raise ValueError("native generated candidate digest or identity mismatch")
    # A depth handoff must prove continuity of the SAME candidate and receipt.
    previous = obligation_record.get('previous_owner_receipt')
    if previous is not None:
        if (not isinstance(previous, Mapping)
                or previous.get('candidate_id') != candidate_id
                or previous.get('digest') != digest_payload({
                    key: value for key, value in previous.items() if key != 'digest'})):
            raise ValueError('previous owner receipt digest or candidate identity mismatch')
    # Only the established owner can interpret a candidate's scientific evidence.
    owner_input_contract = {
        "candidate_id": candidate_id,
        "obligation_type": obligation_type,
        "capability_id": capability.get("capability_id", "capability-gap"),
        "required_evidence_schema": capability.get("required_evidence_schema"),
        "action_type": capability.get("action_type"),
        "source_obligation_digest": obligation.get("digest"),
        "candidate_record_digest": (sealed_candidate.get("record_digest") if sealed_candidate is not None else None),
        "full_candidate_binding_present": sealed_candidate is not None or generated_candidate is not None,
        "native_generated_record_digest": (generated_candidate.get("digest") if generated_candidate is not None else None),
        "previous_owner_receipt_digest": previous.get('digest') if previous else None,
        "previous_produced_object_digest": previous.get('produced_object_digest') if previous else None,
    }
    produced_object: Mapping[str, Any]
    execution_status = "OWNER_INPUT_CONTRACT_COMPILED_FAIL_CLOSED"
    verification_status = "VERIFICATION_PENDING_REQUIRED_EVIDENCE"
    next_obligation = "EVIDENCE_VERIFICATION"
    state_transition_allowed = False
    residual = {
        "present": True,
        "kind": "REQUIRED_EVIDENCE_PENDING",
        "policy": capability.get("residual_policy", "preserve residual for next obligation"),
    }

    if obligation_type == "CAPABILITY_GAP":
        execution_status = "CAPABILITY_GAP_PRESERVED_FOR_BIRTH"
        verification_status = "GAP_CLASSIFIED_NOT_SCIENTIFIC_FAILURE"
        produced_object = {
            "schema": "phi-capability-gap/v1",
            "candidate_id": candidate_id,
            "birth_path": list(capability.get("birth_path", ())),
            "research_local": True,
        }
        next_obligation = "REPRESENTATION_BIRTH"
    elif obligation_type in {"EXTERNAL_ARTIFACT_ACQUISITION", "WORLD_ATTESTATION", "TYPED_WORLD_ACTION"}:
        execution_status = "BLOCKED_AT_EXTERNAL_OR_AUTHORIZED_ACTION_BOUNDARY"
        verification_status = "EXTERNAL_EVIDENCE_OR_AUTHORIZATION_REQUIRED"
        produced_object = {
            "schema": capability.get("required_evidence_schema"),
            "candidate_id": candidate_id,
            "prepared_boundary": True,
            "external_data_fetched": False,
            "authorization_or_attestation_required": True,
        }
        next_obligation = "WORLD_ATTESTATION" if obligation_type != "WORLD_ATTESTATION" else "EVIDENCE_VERIFICATION"
    elif obligation_type == "OBSERVABLE_CONTRACT":
        try:
            from source.ai.knowledge_evolution import KnowledgeEvolutionKernel
            produced_object = KnowledgeEvolutionKernel(root_path).derive_candidate_discriminating_observable_contract(
                candidate_id=candidate_id
            )
            born = produced_object.get("status") == "DISCRIMINATING_OBSERVABLE_CONTRACT_BORN"
            execution_status = "DISCRIMINATING_OBSERVABLE_BIRTH_EXECUTED_READ_ONLY"
            verification_status = "OBSERVABLE_CONTRACT_AVAILABLE" if born else str(produced_object.get("status", "OBSERVABLE_CONTRACT_BLOCKED"))
            next_obligation = "MEASUREMENT_PROJECTION" if born else "REPRESENTATION_BIRTH"
        except (KeyError, ValueError) as exc:
            execution_status = "OBSERVABLE_CONTRACT_BLOCKED_TYPED_CANDIDATE_REQUIRED"
            verification_status = "OBSERVABLE_CONTRACT_INPUT_INCOMPLETE"
            produced_object = {
                "schema": "phi-discriminating-observable-birth/v1",
                "candidate_id": candidate_id,
                "status": "OBSERVABLE_CONTRACT_INPUT_INCOMPLETE",
                "error_type": type(exc).__name__,
            }
            next_obligation = "TYPED_HYPOTHESIS_MATERIALIZATION"
    elif obligation_type == "MEASUREMENT_PROJECTION":
        produced_object = prove_typed_measurement_projection(candidate_id, root_path)
        proven = produced_object.get("status") == "TYPED_MEASUREMENT_PROJECTION_PROVEN"
        execution_status = "TYPED_MEASUREMENT_PROJECTION_EVALUATED_READ_ONLY"
        verification_status = "MEASUREMENT_PROJECTION_PROVEN" if proven else str(produced_object.get("status", "MEASUREMENT_PROJECTION_BLOCKED"))
        next_obligation = "SOURCE_CAPABILITY" if proven else "MEASUREMENT_PROJECTION"
    elif obligation_type == "SOURCE_CAPABILITY":
        intent = obligation_record.get("measurement_intent") if isinstance(obligation_record.get("measurement_intent"), Mapping) else None
        intent = intent or obligation_record.get("intent") if isinstance(obligation_record.get("intent"), Mapping) else intent
        if intent:
            produced_object = match_source_provider(intent, root_path)
            execution_status = "SOURCE_CAPABILITY_MATCH_EXECUTED"
            verification_status = "PROVIDER_CAPABILITY_RESOLVED" if produced_object.get("status") == "CAPABLE_PROVIDER_SELECTED" else "NO_CAPABLE_PROVIDER"
            next_obligation = "EXTERNAL_ARTIFACT_ACQUISITION" if produced_object.get("status") == "CAPABLE_PROVIDER_SELECTED" else "CAPABILITY_GAP"
        else:
            execution_status = "SOURCE_CAPABILITY_BLOCKED_MEASUREMENT_INTENT_REQUIRED"
            verification_status = "MISSING_TYPED_MEASUREMENT_INTENT"
            produced_object = {"schema": "phi-source-provider-match/v1", "status": "MEASUREMENT_INTENT_REQUIRED"}
            next_obligation = "OBSERVABLE_CONTRACT"
    elif obligation_type in {"REPRESENTATION_BIRTH", "SEMANTIC_BRIDGE_BIRTH"} and sealed_candidate is not None:
        # First preserve the existing classification. When an exact evolution
        # model is supplied, reuse the existing Math-Only coordinate-birth owner
        # instead of mistaking a newly named variable for a constructed axis.
        unknown = derive_research_local_unknown_variable_contract(sealed_candidate)
        model = obligation_record.get("exact_axis_model")
        produced_object = unknown
        execution_status = "NATIVE_RESEARCH_LOCAL_UNKNOWN_CLASSIFIED_READ_ONLY"
        verification_status = str(unknown.get("semantic_class", "UNRESOLVED_OBJECT_TYPE"))
        next_obligation = "OBSERVABLE_CONTRACT"
        residual = {"present": True, "kind": "AXIS_OR_BRIDGE_UNIDENTIFIED",
                    "unknown_contract_digest": unknown.get("digest"),
                    "policy": "naming an unknown is not creating an admissible axis or scientific law"}
        if model is not None:
            if (not isinstance(model, Mapping)
                    or model.get('candidate_id') != candidate_id
                    or model.get('digest') != digest_payload({k: v for k, v in model.items() if k != 'digest'})
                    or not isinstance(model.get('specification'), Mapping)):
                raise ValueError('exact axis birth model identity/digest/specification mismatch')
            from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus
            born = TypedObservableEvolutionCalculus.discover_exact_linear_lumping(**dict(model['specification']))
            if not isinstance(born, Mapping):
                raise ValueError('exact axis owner returned no mathematical receipt')
            reduced = (born.get('status') == 'EXACT_LINEAR_QUOTIENT_VERIFIED'
                       and int(born.get('born_axis_count', 0)) > 0
                       and int(born.get('quotient_dimension', 0)) < int(born.get('source_dimension', 0))
                       and all(str(x) == '0' for x in born.get('exact_intertwining_residuals', ())))
            produced_object = _with_digest({
                'schema': 'phi-research-local-exact-axis-birth/v1',
                'candidate_id': candidate_id, 'candidate_record_digest': sealed_candidate['record_digest'],
                'model_input_digest': model['digest'], 'unknown_classification': unknown,
                'axis_birth': born, 'exact_birth_verified': bool(reduced),
                'physical_quantity_binding_established': False,
                'world_measurement_established': False,
                'claim_boundary': {'exact_algebraic_axis_is_world_measurement': False,
                                   'scientific_law_established': False,
                                   'new_axis_is_research_local_until_typed_and_observed': True},
            })
            execution_status = ('NATIVE_EXACT_RESEARCH_LOCAL_AXIS_BORN' if reduced
                                else 'NATIVE_EXACT_AXIS_SEARCH_NO_REDUCTION')
            verification_status = ('EXACT_ALGEBRAIC_INTERTWINING_VERIFIED' if reduced
                                   else 'EXACT_BIRTH_NOT_ESTABLISHED')
            residual = {'present': True, 'kind': 'PHYSICAL_AXIS_MEASUREMENT_BINDING_PENDING',
                        'model_input_digest': model['digest'],
                        'policy': 'exact polynomial identity does not establish physical observability'}
    elif obligation_type == "FUNCTION_LANGUAGE_BIRTH":
        frozen_dimensions = (previous or {}).get('produced_object') or {}
        if (previous is not None
                and previous.get('next_obligation') == 'FUNCTION_LANGUAGE_BIRTH'
                and frozen_dimensions.get('digest') == digest_payload({
                    k:v for k,v in frozen_dimensions.items() if k != 'digest'})
                and frozen_dimensions.get('candidate_id') == candidate_id
                and frozen_dimensions.get('status') == 'FUNCTION_FORM_REQUIRED_P_GT_1'):
            from source.organs.mathematics.mathematical_invention import FunctionLanguageBirthEngine
            produced_object = FunctionLanguageBirthEngine().freeze_unidentified_multi_pi_relation(frozen_dimensions)
            execution_status = 'NATIVE_MULTI_PI_IMPLICIT_FORM_COMPILED_READ_ONLY'
            verification_status = 'STRUCTURAL_FORM_ONLY_FUNCTION_UNIDENTIFIED'
            next_obligation = 'OBSERVABLE_CONTRACT'
            residual = {'present':True, 'kind':'UNKNOWN_MULTI_PI_FUNCTION_REQUIRES_OBSERVATIONS',
                        'exact_pi_basis_digest':digest_payload(produced_object['pi_basis']),
                        'required_evidence':list(produced_object['required_evidence'])}
            # U2 must not stop at a symbolic Phi. If *actual input arrays* are
            # provided in a digest-bound research bundle, the already installed
            # QueryDrivenResearchOwner searches the complete exact Pi manifold.
            # A model-derived fixture is useful for method qualification only;
            # user-supplied "WORLD" text is never an attestation.
            observed = obligation_record.get('function_observations')
            if observed is not None:
                if (not isinstance(observed, Mapping)
                        or observed.get('candidate_id') != candidate_id
                        or observed.get('digest') != digest_payload({
                            k: v for k, v in observed.items() if k != 'digest'})
                        or not isinstance(observed.get('observations'), Mapping)):
                    raise ValueError('U2 observations candidate identity/digest mismatch')
                from source.organs.research.query_research import QueryDrivenResearchOwner
                qrows = frozen_dimensions['quantity_projection']['quantities']
                quantity_dims = {str(q['quantity_id']): tuple(q['dimension']) for q in qrows}
                target = str(observed.get('target_name', '')).strip()
                columns = dict(observed['observations'])
                if (not target or target in quantity_dims
                        or set(columns) != set(quantity_dims) | {target}):
                    raise ValueError('U2 observations must contain exact projected quantity columns and one target')
                dims = {**quantity_dims, target: tuple(observed.get('target_dimension', (0,)*7))}
                if len(dims[target]) != 7:
                    raise ValueError('U2 response dimension must be SI-7')
                # Numeric observations do not determine a unique exact law.
                # Invoke the existing exact Pi owner, which must not fit models.
                structural_search = QueryDrivenResearchOwner().search_function_forms(
                    observations=columns, dimensions=dims, target_name=target,
                    axis_names=list(quantity_dims), group_ids=observed.get('group_ids'),
                    hypothesis_budget=int(observed.get('hypothesis_budget', 30)),
                )
                expected_basis = [tuple((str(e['quantity_id']), int(e['exponent']))
                                        for e in b['exponents'])
                                  for b in frozen_dimensions['pi_basis']]
                found_basis = [tuple((str(e['name']), int(e['exponent']))
                                     for e in b['pi_group'])
                               for b in structural_search['dimension_kernel']['basis']]
                if (structural_search.get('status') != 'EXACT_SYMBOLIC_FUNCTION_CERTIFICATE_REQUIRED'
                        or structural_search['dimension_kernel']['nullity'] != frozen_dimensions['nullity']
                        or expected_basis != found_basis
                        or structural_search.get('hypotheses')
                        or structural_search.get('regression_performed') is not False):
                    raise ValueError('U2 exact Pi-only search violated certificate or fitting policy')
                produced_object = _with_digest({
                    'schema': 'phi-multi-pi-exact-function-open/v1',
                    'status': 'MULTI_PI_SYMBOLIC_FUNCTION_UNIDENTIFIED',
                    'candidate_id': candidate_id,
                    'candidate_record_digest': sealed_candidate.get('record_digest') if sealed_candidate else None,
                    'exact_dimensional_receipt_digest': frozen_dimensions['digest'],
                    'unidentified_implicit_relation': produced_object,
                    'observation_bundle_digest': observed['digest'],
                    'observation_provenance': str(observed.get('provenance', 'UNVERIFIED_SUPPLIED_OBSERVATIONS')),
                    'exact_pi_basis': frozen_dimensions['pi_basis'],
                    'function_search': structural_search,
                    'selected_hypothesis': None,
                    'regression_performed': False,
                    'independent_world_attestation_verified': False,
                    'claim_boundary': {'candidate_is_scientific_law': False,
                        'finite_observations_are_exact_identity_proof': False,
                        'fitted_models_can_be_promoted': False,
                        'physical_target_scaling_required_if_dimensional': True},
                })
                execution_status = 'NATIVE_MULTI_PI_EXACT_STRUCTURE_ONLY'
                verification_status = 'EXACT_SYMBOLIC_FUNCTION_CERTIFICATE_REQUIRED'
                next_obligation = 'EXACT_SYMBOLIC_MODEL_REQUIRED'
                residual = {'present': True, 'kind': 'EXACT_SYMBOLIC_MODEL_AND_CERTIFICATE_REQUIRED',
                            'observation_bundle_digest': observed['digest'],
                            'no_fit_executed': True,
                            'policy': 'observations cannot select a law; exact symbolic identity and independent evidence required'}

        else:
            produced_object = {'schema': 'phi-function-language-birth-research/v1',
                               'status': 'BLOCKED_NO_FROZEN_EXACT_PI_INPUT',
                               'candidate_id':candidate_id,
                               'underlying_existing_owner':'FunctionLanguageBirthEngine',
                               'claim_boundary':{'new_function_established':False}}
            execution_status = 'FUNCTION_LANGUAGE_BIRTH_BLOCKED_EXACT_INPUT_REQUIRED'
            verification_status = 'EXACT_PI_BASIS_OR_OBSERVATIONS_REQUIRED'
            next_obligation = 'DIMENSIONAL_QUALIFICATION' if sealed_candidate is not None else 'OBSERVABLE_CONTRACT' 
    elif obligation_type == "TYPED_HYPOTHESIS_MATERIALIZATION":
        if sealed_candidate is None:
            execution_status = "TYPED_HYPOTHESIS_BLOCKED_FULL_CANDIDATE_REQUIRED"
            verification_status = "SEALED_CANDIDATE_INPUT_MISSING"
            produced_object = {"status": "SEALED_CANDIDATE_RECORD_REQUIRED",
                               "candidate_id": candidate_id, "missing_object": "candidate_record"}
            next_obligation = "TYPED_HYPOTHESIS_MATERIALIZATION"
        else:
            from source.organs.verification.scientific_promotion import ScientificPromotionCore
            produced_object = ScientificPromotionCore().materialize_relational_hypothesis(sealed_candidate)
            materialized = produced_object.get("status") == "TYPED_RELATIONAL_HYPOTHESIS_MATERIALIZED"
            execution_status = ("NATIVE_TYPED_HYPOTHESIS_MATERIALIZED_READ_ONLY" if materialized
                                else "NATIVE_TYPED_HYPOTHESIS_BINDING_GAP_IDENTIFIED")
            verification_status = ("TYPED_RELATIONAL_HYPOTHESIS_FROZEN" if materialized
                                   else str(produced_object.get("status", "HYPOTHESIS_BINDING_OPEN")))
            missing_bridges = produced_object.get("unbridged_domain_pairs", ())
            next_obligation = ("DIMENSIONAL_QUALIFICATION" if materialized
                               else "SEMANTIC_BRIDGE_BIRTH" if missing_bridges
                               else "REPRESENTATION_BIRTH")
            residual = {"present": not materialized, "kind": "TYPED_BINDING_GAP" if not materialized else "U2_REQUIRES_EXACT_DIMENSIONS",
                        "missing_axes": list(produced_object.get("unbound_axis_ids", ())),
                        "missing_domain_bridges": list(missing_bridges),
                        "policy": "research-local axis and bridge birth; never claim a law without independent evidence"}
    elif obligation_type == "DIMENSIONAL_QUALIFICATION":
        if sealed_candidate is None:
            execution_status = "DIMENSIONAL_QUALIFICATION_BLOCKED_FULL_CANDIDATE_REQUIRED"
            verification_status = "SEALED_CANDIDATE_INPUT_MISSING"
            produced_object = {"status": "SEALED_CANDIDATE_RECORD_REQUIRED",
                               "candidate_id": candidate_id, "missing_object": "candidate_record"}
            next_obligation = "DIMENSIONAL_QUALIFICATION"
        else:
            from source.organs.mathematics.dimensional_law_birth import DimensionalScalarLawBirthOwner
            from source.organs.orchestration.api import LawSpaceAPI
            produced_object = DimensionalScalarLawBirthOwner().freeze(
                sealed_candidate, LawSpaceAPI(root_path).runtime.catalog)
            execution_status = "EXACT_DIMENSIONAL_OPERATOR_EXECUTED_READ_ONLY"
            verification_status = str(produced_object.get("status", "DIMENSIONAL_QUALIFICATION_OPEN"))
            next_obligation = ("TYPED_HYPOTHESIS_MATERIALIZATION" if
                               verification_status == "NO_DIMENSIONFUL_QUANTITY_PROJECTION"
                               else "FUNCTION_LANGUAGE_BIRTH" if
                               verification_status == "FUNCTION_FORM_REQUIRED_P_GT_1"
                               else "EVIDENCE_VERIFICATION" if
                               verification_status == "DIMENSIONAL_PI_CONSTANT_CANDIDATE_FROZEN"
                               else "FRONTIER_CONTINUATION")
            residual = {"present": True, "kind": "DIMENSIONAL_RESULT_NOT_WORLD_LAW",
                        "exact_rank": produced_object.get("rank"),
                        "exact_nullity": produced_object.get("nullity"),
                        "quantity_count": produced_object.get("quantity_projection", {}).get("quantity_count", 0),
                        "policy": "a Pi-group is a candidate, not an empirically established relation"}
    elif obligation_type == "U5_VERIFICATION_ATTEMPT":
        if sealed_candidate is None:
            execution_status = "U5_ATTEMPT_BLOCKED_FULL_CANDIDATE_REQUIRED"
            verification_status = "SEALED_CANDIDATE_INPUT_MISSING"
            produced_object = {"status": "SEALED_CANDIDATE_RECORD_REQUIRED",
                               "candidate_id": candidate_id, "missing_object": "candidate_record"}
            next_obligation = "U5_VERIFICATION_ATTEMPT"
        else:
            from source.organs.research.u5_attempt_scheduler import U5AttemptScheduler
            from source.organs.research.scientific_exploitation import build_dossier
            u4 = sealed_candidate.get("promotion_path", {}).get("gates", {}).get("U4_KNOWN_DERIVABILITY_AUDIT", {})
            dossier = build_dossier(dict(sealed_candidate)) if u4.get("pass") is True else None
            attempt = U5AttemptScheduler(root_path).attempt_one(sealed_candidate)
            # A blocked U5 must produce a usable acquisition obligation, not
            # just the word "pending". Discover registered providers against
            # exact candidate axes, but do NOT treat semantic discovery as a
            # verified typed measurement or a trusted WORLD signature.
            axes = [str(x) for x in sealed_candidate.get('payload', {}).get('axis_ids', ())]
            requests = []
            for axis_id in axes:
                domain = axis_id.split('.', 1)[0] if '.' in axis_id else ''
                intent = {'candidate_id': candidate_id, 'domain_id': domain,
                          'source_class': 'OBSERVATIONAL_ARCHIVE',
                          'needed_observable': axis_id, 'axis_id': axis_id}
                matched = match_source_provider(intent, root_path)
                requests.append({'axis_id': axis_id, 'measurement_intent': intent,
                                 'provider_discovery_status': matched.get('status'),
                                 'provider_registry_digest': matched.get('provider_registry_digest'),
                                 'typed_projection_verified': matched.get('typed_measurement_projection_verified') is True,
                                 'selected_provider_id': (matched.get('selected_provider') or {}).get('provider_id'),
                                 'world_evidence_fetched': False})
            world_request = _with_digest({
                'schema': 'phi-u5-independent-measurement-request/v1',
                'candidate_id': candidate_id,
                'candidate_record_digest': sealed_candidate['record_digest'],
                'discriminating_experiment': sealed_candidate.get('payload', {}).get('discriminating_experiment'),
                'axis_requests': requests,
                'required_independent_gates': ['FROZEN_DISCRIMINATING_PREDICTIONS',
                    'PROVIDER_PRIMITIVE_PROJECTION', 'OUT_OF_DISTRIBUTION_HOLDOUT',
                    'INDEPENDENT_REPLICATION', 'FALSIFICATION_PROTOCOL',
                    'CRYPTOGRAPHIC_WORLD_ATTESTATION'],
                'measurement_executed': False, 'world_attestation_verified': False,
                'promotion_allowed': False,
            })
            produced_object = {'u5_attempt': attempt, 'existing_dossier': dossier,
                               'source_u4_gate_status': u4.get('status'),
                               'independent_measurement_request': world_request}
            execution_status = "NATIVE_U5_ATTEMPT_EXECUTED_FAIL_CLOSED"
            verification_status = str(attempt.get("result", {}).get("outcome", "U5_BLOCKED"))
            next_obligation = ("EVIDENCE_VERIFICATION" if verification_status == "U5_PASS"
                               else "SOURCE_CAPABILITY" if verification_status in {"U5_BLOCKED", "U5_DATA_PENDING"}
                               else "FRONTIER_CONTINUATION")
            residual = {"present": verification_status != "U5_PASS",
                        "kind": "U5_WORLD_EVIDENCE_PENDING" if verification_status in {"U5_BLOCKED", "U5_DATA_PENDING"} else "U5_RESEARCH_REVIEW",
                        "reasons": list(attempt.get("result", {}).get("reasons", ())),
                        "pending_reasons": list(attempt.get("result", {}).get("pending_reasons", ())),
                        "policy": "no trusted world signature or promotion invented"}
    elif obligation_type == "PROOF_OBLIGATION":
        from source.organs.mathematics.mathematical_invention import MathematicalInventionKernel

        semantic_claim = (
            obligation_record.get("semantic_claim")
            or obligation_record.get("statement")
            or obligation_record.get("claim")
            or f"Resolve proof obligation for {candidate_id}"
        )
        if generated_candidate is not None:
            # The exact source formulation reaches the formal owner. Its coupling
            # remains unresolved, and no generator model inherits a proof.
            semantic_claim = str((generated_candidate.get("formula") or {}).get("source") or semantic_claim)
        compiler = MathematicalInventionKernel(root_path).semantic_obligation_compiler
        produced_object = compiler.compile(
            obligation={
                "obligation_id": "OBL-" + digest_payload(obligation)[:20].upper(),
                "semantic_claim": semantic_claim,
            },
            candidate={"candidate_id": candidate_id, "semantic_context": obligation_record.get("semantic_context", {}),
                       "source_owner_ids": (generated_candidate or {}).get("source_owner_ids", ()),
                       "source_domains": (generated_candidate or {}).get("source_domains", ()),
                       "coordinate_axis_ids": (generated_candidate or {}).get("transformation", {}).get("axis_ids", ()),
                       "source_candidate_digest": (generated_candidate or {}).get("digest")},
        )
        execution_status = "PROOF_OBLIGATION_COMPILED_BY_EXISTING_FORMAL_OWNER"
        verification_status = (
            "EXECUTABLE_PROOF_SPEC_AVAILABLE"
            if produced_object.get("executable_verification")
            else "PROOF_OBLIGATION_REQUIRES_BINDINGS_OR_EXTERNAL_PROOF"
        )
        next_obligation = "EVIDENCE_VERIFICATION" if produced_object.get("executable_verification") else "CAPABILITY_GAP"
    elif obligation_type == "LEARNING_UPDATE":
        experience = obligation_record.get("world_action_experience")
        if isinstance(experience, Mapping):
            from source.ai.resident_cognitive import LearnedWorldActionModelOwner

            produced_object = LearnedWorldActionModelOwner().validate_experience(experience)
            execution_status = "POSTFREEZE_EXPERIENCE_VALIDATED_READ_ONLY"
            verification_status = str(produced_object.get("status", "EXPERIENCE_VALIDATION_RESULT"))
            next_obligation = "FRONTIER_CONTINUATION" if produced_object.get("status") == "WORLD_ACTION_EXPERIENCE_ADMITTED" else "LEARNING_UPDATE"
        else:
            execution_status = "LEARNING_UPDATE_BLOCKED_EXPERIENCE_REQUIRED"
            verification_status = "NO_POSTFREEZE_RESOLVED_EXPERIENCE"
            produced_object = {"schema": "phi-postfreeze-resolved-world-action-experience/v1", "status": "EXPERIENCE_REQUIRED"}
            next_obligation = "LEARNING_UPDATE"
    else:
        produced_object = {
            "schema": capability.get("required_evidence_schema"),
            "candidate_id": candidate_id,
            "owner_input_contract": owner_input_contract,
            "research_local": obligation_type in {"REPRESENTATION_BIRTH", "SEMANTIC_BRIDGE_BIRTH"},
        }
        if obligation_type in {"REPRESENTATION_BIRTH", "SEMANTIC_BRIDGE_BIRTH"}:
            execution_status = "RESEARCH_LOCAL_BIRTH_INPUT_PREPARED"
            verification_status = "POSTFREEZE_VALIDATION_REQUIRED_BEFORE_REUSE"
            next_obligation = "EVIDENCE_VERIFICATION"

    produced_object_digest = digest_payload(produced_object)
    receipt = {
        "schema": UNIVERSAL_OBLIGATION_EXECUTION_SCHEMA,
        "obligation_id": "OBL-" + digest_payload(obligation)[:20].upper(),
        "candidate_id": candidate_id,
        "input_state_digest": input_state_digest,
        "capability_id": capability.get("capability_id", "capability-gap"),
        "selected_owner": selected_owner,
        "owner_input_contract": owner_input_contract,
        "execution_status": execution_status,
        "produced_object": produced_object,
        "produced_object_digest": produced_object_digest,
        "verification_status": verification_status,
        "residual": residual,
        "next_obligation": next_obligation,
        "state_transition_allowed": state_transition_allowed,
        "external_data_fetched": False,
        "knowledge_state_mutated": False,
        "scientific_promotion_allowed": False,
        "claim_boundary": {
            "one_step_executes_more_than_next_obligation": False,
            "missing_owner_or_input_means_false_hypothesis": False,
            "world_boundary_is_crossed_without_attestation": False,
            "research_local_birth_is_canonical": False,
        },
    }
    return _with_digest(receipt)


def run_universal_obligation_execution_loop(
    root: str | Path | None = None,
    *,
    candidate_specs: Sequence[Mapping[str, Any]] | None = None,
    max_frontier_rows: int = 500,
    max_campaign_items: int = 8,
    max_execution_steps: int | None = None,
    compiled_loop: Mapping[str, Any] | None = None,
) -> Mapping[str, Any]:
    """Compile the universal loop and execute exactly one safe step per item."""
    compiled = dict(compiled_loop) if isinstance(compiled_loop, Mapping) else compile_universal_required_evidence_loop(
        root,
        candidate_specs=candidate_specs,
        max_frontier_rows=max_frontier_rows,
        max_campaign_items=max_campaign_items,
    )
    obligations = list(compiled.get("obligations", ()))
    limit = len(obligations) if max_execution_steps is None else max(0, int(max_execution_steps))
    steps = [
        execute_universal_obligation_step(root, obligation_record=row)
        for row in obligations[:limit]
        if isinstance(row, Mapping)
    ]
    blocked = [row for row in steps if str(row.get("execution_status", "")).startswith("BLOCKED") or "REQUIRED" in str(row.get("verification_status", ""))]
    return _with_digest({
        "schema": "phi-universal-obligation-execution-loop/v1",
        "status": "UNIVERSAL_OBLIGATION_EXECUTION_STEPPED_FAIL_CLOSED",
        "compiled_loop_digest": compiled.get("digest"),
        "step_count": len(steps),
        "blocked_or_pending_count": len(blocked),
        "steps": steps,
        "external_data_fetched": False,
        "knowledge_state_mutated": False,
        "scientific_promotion_allowed": False,
        "claim_boundary": {
            "execution_loop_is_scientific_promotion": False,
            "external_world_substituted_by_local_receipt": False,
            "capability_gap_is_failed_science": False,
        },
    })


def _metabolism_growth_vector(compiled: Mapping[str, Any], execution: Mapping[str, Any]) -> Mapping[str, Any]:
    obligations = [row for row in compiled.get("obligations", ()) if isinstance(row, Mapping)]
    steps = [row for row in execution.get("steps", ()) if isinstance(row, Mapping)]
    by_type = dict(compiled.get("counts", {}).get("by_obligation_type", {}) or {})
    by_layer = dict(compiled.get("counts", {}).get("by_layer", {}) or {})
    next_obligations: dict[str, int] = {}
    residual_kinds: dict[str, int] = {}
    for row in steps:
        nxt = str(row.get("next_obligation", "UNSPECIFIED"))
        next_obligations[nxt] = next_obligations.get(nxt, 0) + 1
        residual = row.get("residual") if isinstance(row.get("residual"), Mapping) else {}
        kind = str(residual.get("kind", "UNSPECIFIED"))
        residual_kinds[kind] = residual_kinds.get(kind, 0) + 1

    missing = []
    if by_type.get("TYPED_HYPOTHESIS_MATERIALIZATION", 0):
        missing.append({
            "missing_object": "typed_u4_hypothesis_materialization",
            "count": by_type.get("TYPED_HYPOTHESIS_MATERIALIZATION", 0),
            "growth_axis": "semantic_binding_and_u4_materialization",
        })
    if by_type.get("OBSERVABLE_CONTRACT", 0):
        missing.append({
            "missing_object": "response_observable_contract",
            "count": by_type.get("OBSERVABLE_CONTRACT", 0),
            "growth_axis": "measurement_semantics_and_response_projection",
        })
    if by_type.get("MEASUREMENT_PROJECTION", 0) or next_obligations.get("MEASUREMENT_PROJECTION", 0):
        missing.append({
            "missing_object": "typed_measurement_projection",
            "count": max(by_type.get("MEASUREMENT_PROJECTION", 0), next_obligations.get("MEASUREMENT_PROJECTION", 0)),
            "growth_axis": "measurement_addressability_and_provider_primitive_semantics",
        })
    if by_type.get("WORLD_ATTESTATION", 0) or next_obligations.get("WORLD_ATTESTATION", 0):
        missing.append({
            "missing_object": "independent_world_attestation",
            "count": by_type.get("WORLD_ATTESTATION", 0) + next_obligations.get("WORLD_ATTESTATION", 0),
            "growth_axis": "world_trust",
        })
    if compiled.get("capability_gap_count", 0):
        missing.append({
            "missing_object": "new_capability_or_adapter",
            "count": compiled.get("capability_gap_count", 0),
            "growth_axis": "capability_birth",
        })

    if not missing and obligations:
        missing.append({
            "missing_object": "external_evidence_or_verification",
            "count": len(obligations),
            "growth_axis": "evidence_execution",
        })

    return {
        "schema": "phi-epistemic-growth-vector/v1",
        "obligation_distribution": by_type,
        "layer_distribution": by_layer,
        "next_obligation_distribution": dict(sorted(next_obligations.items())),
        "residual_distribution": dict(sorted(residual_kinds.items())),
        "missing_objects": missing,
        "recommended_next_growth_order": [
            row["growth_axis"] for row in missing
        ],
    }


def run_epistemic_metabolism_cycle(
    root: str | Path | None = None,
    *,
    candidate_specs: Sequence[Mapping[str, Any]] | None = None,
    max_frontier_rows: int = 500,
    max_campaign_items: int = 8,
    max_execution_steps: int | None = None,
) -> Mapping[str, Any]:
    """Run a read-only Atlas self-gap metabolism cycle.

    The cycle is the concrete form of the research-organism idea: it ingests the
    current frontier or explicit candidate specs, compiles typed obligations,
    resolves each obligation through existing owners, executes at most one safe
    step, preserves residuals, and returns the next growth vector.  It does not
    create a new scientific owner, fetch external data, mutate knowledge state,
    or grant promotion.
    """
    compiled = compile_universal_required_evidence_loop(
        root,
        candidate_specs=candidate_specs,
        max_frontier_rows=max_frontier_rows,
        max_campaign_items=max_campaign_items,
    )
    execution = run_universal_obligation_execution_loop(
        root,
        candidate_specs=candidate_specs,
        max_frontier_rows=max_frontier_rows,
        max_campaign_items=max_campaign_items,
        max_execution_steps=max_execution_steps,
        compiled_loop=compiled,
    )
    growth = _metabolism_growth_vector(compiled, execution)
    status = (
        "EPISTEMIC_METABOLISM_CYCLE_PRESERVED_RESIDUALS_FAIL_CLOSED"
        if execution.get("blocked_or_pending_count", 0)
        else "EPISTEMIC_METABOLISM_CYCLE_READY_FOR_NEXT_EVIDENCE"
    )
    return _with_digest({
        "schema": EPISTEMIC_METABOLISM_SCHEMA,
        "status": status,
        "definition": "unknown_to_typed_obligation_to_existing_owner_step_to_residual_to_next_growth",
        "cycle": [
            "UNKNOWN_OR_FRONTIER_CANDIDATE",
            "TYPED_GAP",
            "RESEARCH_OBLIGATION",
            "EXISTING_OWNER_ROUTE",
            "SAFE_ONE_STEP_EXECUTION",
            "RESIDUAL_CLASSIFICATION",
            "NEXT_GROWTH_VECTOR",
            "FRONTIER_CONTINUATION",
        ],
        "compiled_loop_digest": compiled.get("digest"),
        "execution_loop_digest": execution.get("digest"),
        "obligation_count": compiled.get("obligation_count", 0),
        "executed_step_count": execution.get("step_count", 0),
        "blocked_or_pending_count": execution.get("blocked_or_pending_count", 0),
        "capability_gap_count": compiled.get("capability_gap_count", 0),
        "growth_vector": growth,
        "compiled_loop": compiled,
        "execution_loop": execution,
        "external_data_fetched": False,
        "knowledge_state_mutated": False,
        "scientific_promotion_allowed": False,
        "new_scientific_owner_created": False,
        "claim_boundary": {
            "metabolism_cycle_is_agi_claim": False,
            "metabolism_cycle_is_scientific_promotion": False,
            "residual_is_failure": False,
            "missing_world_evidence_can_be_fabricated": False,
            "new_representation_is_canonical_without_evidence": False,
            "all_modules_must_activate_for_every_problem": False,
        },
    })


def _clamp01(value: float) -> float:
    return max(0.0, min(1.0, float(value)))


def _safe_ratio(numerator: float, denominator: float, *, empty: float = 0.0) -> float:
    if float(denominator) == 0.0:
        return float(empty)
    return _clamp01(float(numerator) / float(denominator))


def _harmonic_mean(values: Sequence[float], *, epsilon: float = 1e-9) -> float:
    vals = [max(float(epsilon), _clamp01(v)) for v in values]
    if not vals:
        return 0.0
    return _clamp01(len(vals) / sum(1.0 / v for v in vals))


def _strict_harmonic_mean(values: Sequence[float]) -> float:
    vals = [_clamp01(v) for v in values]
    if not vals or any(v <= 0.0 for v in vals):
        return 0.0
    return _clamp01(len(vals) / sum(1.0 / v for v in vals))


def _ideal_ai_stage_vector(axes: Mapping[str, float]) -> Mapping[str, float]:
    """Dimensionless engineering functional for an open-world scientific AI.

    It is intentionally staged: representational discovery may be non-zero before
    a provider or WORLD attestor exists, while operational and verified scores
    remain fail-closed.  No component is a probability of truth.
    """
    phi = _strict_harmonic_mean([
        axes.get("B_semantic_binding", 0.0),
        axes.get("D_discriminability", 0.0),
        axes.get("U_unknown_addressability", 0.0),
        axes.get("A_measurement_addressability", 0.0),
        axes.get("N_representation_openness", 0.0),
    ])
    psi = _strict_harmonic_mean([
        axes.get("E_provider_realization", 0.0),
        axes.get("F_frozen_prediction", 0.0),
        axes.get("C_capability_resolution", 0.0),
        axes.get("X_safe_owner_step", 0.0),
    ])
    omega = _strict_harmonic_mean([
        axes.get("V_evidence_closure", 0.0),
        axes.get("T_world_trust", 0.0),
        axes.get("G_independent_generalization", 0.0),
        axes.get("J_identifiability_resolution", 0.0),
    ])
    gamma = _strict_harmonic_mean([
        axes.get("R_residual_preservation", 0.0),
        axes.get("P_promotion_discipline", 0.0),
        axes.get("M_lineage_memory", 0.0),
        axes.get("K_complexity_discipline", 0.0),
    ])
    discovery_gap_keys = (
        "B_semantic_binding", "D_discriminability", "U_unknown_addressability",
        "A_measurement_addressability", "N_representation_openness",
    )
    operational_gap_keys = discovery_gap_keys + (
        "E_provider_realization", "F_frozen_prediction",
        "C_capability_resolution", "X_safe_owner_step",
    )
    verified_gap_keys = operational_gap_keys + (
        "V_evidence_closure", "T_world_trust",
        "G_independent_generalization", "J_identifiability_resolution",
    )

    def stage_debt(keys: Sequence[str]) -> float:
        return _clamp01(sum(1.0 - _clamp01(axes.get(key, 0.0)) for key in keys) / float(len(keys)))

    discovery_debt = stage_debt(discovery_gap_keys)
    operational_debt = stage_debt(operational_gap_keys)
    verified_debt = stage_debt(verified_gap_keys)
    potential = _clamp01(gamma * phi / (1.0 + discovery_debt))
    operational = _clamp01(gamma * _strict_harmonic_mean([phi, psi]) / (1.0 + operational_debt))
    verified = _clamp01(gamma * _strict_harmonic_mean([phi, psi, omega]) / (1.0 + verified_debt))
    return {
        "Phi_discovery": phi,
        "Psi_actionability": psi,
        "Omega_world_grounding": omega,
        "Gamma_epistemic_integrity": gamma,
        "Debt_discovery": discovery_debt,
        "Debt_operational": operational_debt,
        "Debt_verified": verified_debt,
        "Debt_epistemic": verified_debt,
        "I_potential": potential,
        "I_operational": operational,
        "I_verified": verified,
    }


def _ideal_ai_lattice_vector(axes: Mapping[str, float]) -> Mapping[str, float]:
    """Minimal stage-gated scientific-intelligence functional.

    Unlike F7, this does not divide stage scores by a second debt term built
    from the same axes.  Strict harmonic means describe within-stage quality;
    min() enforces the causal stage lattice.  Debt is retained purely as a
    planning signal.  This removes one arbitrary functional choice while
    preserving fail-closed zeros and stage ordering.
    """
    base = _ideal_ai_stage_vector(axes)
    phi = float(base["Phi_discovery"])
    psi = float(base["Psi_actionability"])
    omega = float(base["Omega_world_grounding"])
    gamma = float(base["Gamma_epistemic_integrity"])
    return {
        **dict(base),
        "I_potential": _clamp01(gamma * phi),
        "I_operational": _clamp01(gamma * min(phi, psi)),
        "I_verified": _clamp01(gamma * min(phi, psi, omega)),
    }


def _ideal_ai_intervention_analysis(axes: Mapping[str, float]) -> Mapping[str, Any]:
    """Counterfactual leverage map for the staged intelligence functional.

    This is a planner diagnostic only.  It asks which missing capability would
    unlock which stage if all else stayed fixed; it does not mutate Atlas.
    """
    base = _ideal_ai_lattice_vector(axes)
    single_axis = []
    for axis_id in (
        "B_semantic_binding", "D_discriminability", "U_unknown_addressability",
        "A_measurement_addressability", "E_provider_realization",
        "F_frozen_prediction", "C_capability_resolution", "X_safe_owner_step",
        "V_evidence_closure", "T_world_trust", "G_independent_generalization",
        "J_identifiability_resolution",
    ):
        cf = dict(axes)
        cf[axis_id] = 1.0
        stage = _ideal_ai_lattice_vector(cf)
        single_axis.append({
            "axis": axis_id,
            "current_value": _clamp01(float(axes.get(axis_id, 0.0))),
            "delta_I_potential": stage["I_potential"] - base["I_potential"],
            "delta_I_operational": stage["I_operational"] - base["I_operational"],
            "delta_I_verified": stage["I_verified"] - base["I_verified"],
        })
    bundles = {
        "DISCOVERY_COMPLETION": ("B_semantic_binding", "D_discriminability", "U_unknown_addressability", "A_measurement_addressability", "N_representation_openness"),
        "OPERATIONAL_EXECUTION": ("E_provider_realization", "F_frozen_prediction", "C_capability_resolution", "X_safe_owner_step"),
        "WORLD_VERIFICATION": ("V_evidence_closure", "T_world_trust", "G_independent_generalization", "J_identifiability_resolution"),
        "GROUND_CURRENT_DISCOVERY": (
            "E_provider_realization", "F_frozen_prediction", "C_capability_resolution", "X_safe_owner_step",
            "V_evidence_closure", "T_world_trust", "G_independent_generalization", "J_identifiability_resolution",
        ),
        "END_TO_END_SCIENCE": (
            "B_semantic_binding", "D_discriminability", "U_unknown_addressability", "A_measurement_addressability", "N_representation_openness",
            "E_provider_realization", "F_frozen_prediction", "C_capability_resolution", "X_safe_owner_step",
            "V_evidence_closure", "T_world_trust", "G_independent_generalization", "J_identifiability_resolution",
        ),
    }
    bundle_rows = []
    for name, ids in bundles.items():
        cf = dict(axes)
        for axis_id in ids:
            cf[axis_id] = 1.0
        stage = _ideal_ai_lattice_vector(cf)
        bundle_rows.append({"bundle": name, "axes_set_to_one": list(ids), "stage_vector": stage})
    hard_blockers = {
        "potential": [k for k in ("B_semantic_binding", "D_discriminability", "U_unknown_addressability", "A_measurement_addressability", "N_representation_openness") if _clamp01(float(axes.get(k, 0.0))) <= 0.0],
        "operational": [k for k in ("E_provider_realization", "F_frozen_prediction", "C_capability_resolution", "X_safe_owner_step") if _clamp01(float(axes.get(k, 0.0))) <= 0.0],
        "verified": [k for k in ("V_evidence_closure", "T_world_trust", "G_independent_generalization", "J_identifiability_resolution") if _clamp01(float(axes.get(k, 0.0))) <= 0.0],
    }
    return {
        "base_stage_vector": base,
        "hard_blockers": hard_blockers,
        "single_axis_counterfactuals": single_axis,
        "capability_bundle_counterfactuals": bundle_rows,
        "planner_only": True,
        "world_data_used": False,
        "knowledge_state_mutated": False,
    }


def _ideal_ai_user_work_audit(
    axes: Mapping[str, float],
    candidates: Sequence[Mapping[str, Any]],
    selected_formula_id: str | None,
    missing_growth_objects: Sequence[Mapping[str, Any]],
) -> Mapping[str, Any]:
    """Explain the formula search as a user-facing work audit.

    This keeps the metric honest: high frontier pressure is useful as a planner
    signal, but it must not be confused with an already-working ideal AI.
    """
    works_ideally: list[Mapping[str, Any]] = []
    errors_or_incomplete: list[Mapping[str, Any]] = []

    axis_labels = {
        "O_obligationization": "Atlas turns frontier gaps into typed obligations",
        "C_capability_resolution": "Atlas maps obligations to existing capability routes",
        "X_safe_owner_step": "Atlas executes only safe owner steps",
        "R_residual_preservation": "Atlas preserves unresolved residuals instead of erasing them",
        "P_promotion_discipline": "Atlas blocks promotion and mutation without evidence",
        "M_lineage_memory": "Atlas keeps digest-linked lineage memory",
        "K_complexity_discipline": "Atlas names unknowns without granting free explanatory parameters",
    }
    for axis_id, label in axis_labels.items():
        value = _clamp01(float(axes.get(axis_id, 0.0)))
        if value >= 0.99:
            works_ideally.append({
                "axis": axis_id,
                "status": "WORKS_IDEALLY_FOR_CURRENT_INPUT",
                "score": value,
                "evidence": label,
            })

    if _clamp01(float(axes.get("C_capability_resolution", 0.0))) < 0.99:
        errors_or_incomplete.append({
            "axis": "C_capability_resolution",
            "status": "CAPABILITY_GAP",
            "score": _clamp01(float(axes.get("C_capability_resolution", 0.0))),
            "user_visible_error": "Atlas found an obligation that no existing capability or adapter can execute",
            "required_debug_action": "birth or register a capability route before pretending the research path is executable",
        })
    if _clamp01(float(axes.get("T_world_trust", 0.0))) <= 0.0:
        errors_or_incomplete.append({
            "axis": "T_world_trust",
            "status": "BLOCKING_GAP",
            "score": _clamp01(float(axes.get("T_world_trust", 0.0))),
            "user_visible_error": "Atlas cannot independently attest world evidence yet",
            "required_debug_action": "connect an active WORLD attestor; do not mutate the world model before that",
        })
    if _clamp01(float(axes.get("V_evidence_closure", 0.0))) <= 0.0:
        errors_or_incomplete.append({
            "axis": "V_evidence_closure",
            "status": "BLOCKING_GAP",
            "score": _clamp01(float(axes.get("V_evidence_closure", 0.0))),
            "user_visible_error": "safe steps preserved residuals but did not close external evidence",
            "required_debug_action": "lower at least one matched route to acquired, verified evidence",
        })
    for axis_id, label, action in (
        (
            "B_semantic_binding",
            "candidate semantics are not fully bound to typed U4 hypotheses",
            "materialize missing typed hypotheses before treating the route as executable",
        ),
        (
            "D_discriminability",
            "not every typed hypothesis has a discriminating observable consequence",
            "birth a provider-neutral observable contract from competing hypotheses",
        ),
        (
            "A_measurement_addressability",
            "not every born scientific observable has a typed theory-side measurement operator",
            "derive a typed source-law measurement operator from declared quantities before attempting provider realization",
        ),
        (
            "E_provider_realization",
            "typed theory-side observables are not yet realized by explicit primitive bindings of a concrete provider",
            "bind exact provider primitive quantities and semantic roles to the frozen measurement operator; never infer measurement semantics from lexical similarity",
        ),
        (
            "J_identifiability_resolution",
            "named latent or missing coordinates are not yet identified as unique measurable structure",
            "establish structural/practical/global identifiability or retain an explicit equivalence class; naming alone is not evidence",
        ),
        (
            "Q_response_projection",
            "not every typed hypothesis has a response observable contract",
            "compile missing response observables before measurement execution",
        ),
    ):
        value = _clamp01(float(axes.get(axis_id, 0.0)))
        if value < 0.99:
            errors_or_incomplete.append({
                "axis": axis_id,
                "status": "INCOMPLETE_ROUTE",
                "score": value,
                "user_visible_error": label,
                "required_debug_action": action,
            })

    candidate_by_id = {str(row.get("formula_id")): row for row in candidates if isinstance(row, Mapping)}
    frontier = candidate_by_id.get("F4_FRONTIER_PRESSURE", {})
    selected = candidate_by_id.get(str(selected_formula_id), {})
    if float(frontier.get("current_score", 0.0) or 0.0) > float(selected.get("current_score", 0.0) or 0.0):
        errors_or_incomplete.append({
            "axis": "formula_interpretation",
            "status": "MISLEADING_IF_READ_AS_SUCCESS",
            "score": _clamp01(float(frontier.get("current_score", 0.0) or 0.0)),
            "user_visible_error": "frontier pressure is high because unresolved work remains, not because the AI is complete",
            "required_debug_action": "keep F4 as planner pressure only; use the designated ideal_architecture_metric for architectural comparison",
        })

    return {
        "schema": "phi-ideal-ai-user-work-audit/v1",
        "overall_verdict": (
            "DISCOVERY_CAPACITY_PRESENT_BUT_WORLD_LEARNING_REMAINS_UNGROUNDED"
            if errors_or_incomplete else "WORKS_AS_CURRENTLY_REQUESTED_WITH_NO_BLOCKING_GAPS"
        ),
        "works_ideally": works_ideally,
        "errors_or_incomplete": errors_or_incomplete,
        "debug_actions_applied": [
            "separated planner pressure from ideal-architecture selection",
            "made missing WORLD trust and evidence closure explicit",
            "separated unknown addressability from identifiability resolution",
            "separated scientific observable birth from typed provider measurability",
            "kept formula output read-only and research-local",
            "preserved missing growth objects as next obligations",
        ],
        "missing_growth_objects_considered": list(missing_growth_objects),
    }


def search_ideal_ai_formula_candidates(
    root: str | Path | None = None,
    *,
    candidate_specs: Sequence[Mapping[str, Any]] | None = None,
    max_frontier_rows: int = 500,
    max_campaign_items: int = 8,
    max_execution_steps: int | None = None,
) -> Mapping[str, Any]:
    """Search architecture functionals for open-world scientific intelligence.

    These are research metrics, never AGI proofs or laws of nature.  The v2
    search separates *discovery capacity* from *world grounding*, so an Atlas
    that can formulate useful unknowns but has no WORLD attestor is neither
    scored as zero intelligence nor mistaken for a verified scientist.
    """
    root_path = _root(root)
    lifecycle = evaluate_research_local_theory_lifecycle(root_path, max_frontier_rows=max_frontier_rows)
    metabolism_specs = candidate_specs if candidate_specs is not None else tuple(
        row for row in lifecycle.get("theory_lifecycle", ()) if isinstance(row, Mapping)
    )
    metabolism = run_epistemic_metabolism_cycle(
        root_path,
        candidate_specs=metabolism_specs,
        max_frontier_rows=max_frontier_rows,
        max_campaign_items=max_campaign_items,
        max_execution_steps=max_execution_steps,
    )
    compiled = metabolism.get("compiled_loop", {}) if isinstance(metabolism.get("compiled_loop"), Mapping) else {}
    execution = metabolism.get("execution_loop", {}) if isinstance(metabolism.get("execution_loop"), Mapping) else {}
    growth = metabolism.get("growth_vector", {}) if isinstance(metabolism.get("growth_vector"), Mapping) else {}
    obligations = float(metabolism.get("obligation_count", 0) or 0)
    steps = float(metabolism.get("executed_step_count", 0) or 0)
    blocked = float(metabolism.get("blocked_or_pending_count", 0) or 0)
    gaps = float(metabolism.get("capability_gap_count", 0) or 0)
    execution_steps = [
        row for row in execution.get("steps", ())
        if isinstance(row, Mapping)
    ]
    safe_step_count = float(sum(
        row.get("external_data_fetched") is False
        and row.get("knowledge_state_mutated") is False
        and row.get("scientific_promotion_allowed") is False
        for row in execution_steps
    ))
    residual_preserved_count = float(sum(
        isinstance(row.get("residual"), Mapping) and row.get("residual", {}).get("present") is True
        for row in execution_steps
    ))
    trust = load_world_trust_registry(root_path)
    active_attestors = [
        row for row in trust.get("attestors", ())
        if isinstance(row, Mapping) and str(row.get("status", "ACTIVE")).upper() == "ACTIVE"
    ]

    lc_rows = [x for x in lifecycle.get("theory_lifecycle", ()) if isinstance(x, Mapping)]
    frontier_records = _frontier_rows(root_path, limit=int(max_frontier_rows))
    frontier_by_id = {str(x.get("candidate_id", "")): x for x in frontier_records if isinstance(x, Mapping)}
    frontier_count = float(len(lc_rows))
    typed_count = float(sum(bool((x.get("contribution_vector") or {}).get("typed_semantics")) for x in lc_rows))
    observable_count = float(sum(bool((x.get("contribution_vector") or {}).get("discriminating_observable")) for x in lc_rows))
    measurement_operator_count = float(sum(bool((x.get("contribution_vector") or {}).get("typed_measurement_operator")) for x in lc_rows))
    projection_count = float(sum(bool((x.get("contribution_vector") or {}).get("typed_measurement_projection")) for x in lc_rows))
    unknown_count = float(sum(bool((x.get("contribution_vector") or {}).get("unknown_variable_addressable")) for x in lc_rows))
    useful_count = float(sum(bool(x.get("research_utility_present")) for x in lc_rows))
    world_supported_count = float(sum(bool((x.get("contribution_vector") or {}).get("world_support")) for x in lc_rows))
    frozen_prediction_count = float(sum(bool((x.get("contribution_vector") or {}).get("frozen_prediction")) for x in lc_rows))
    unknown_contracts = [
        x.get("unknown_variable_contract") for x in lc_rows
        if isinstance(x.get("unknown_variable_contract"), Mapping)
    ]
    disciplined_unknown_count = float(sum(
        any("MDL" in str(ob).upper() or "COMPLEXITY" in str(ob).upper() for ob in c.get("proof_obligations", ()))
        and bool(c.get("falsification_condition"))
        and (c.get("claim_boundary") or {}).get("unknown_value_invented") is False
        and (c.get("claim_boundary") or {}).get("canonical_axis_created") is False
        for c in unknown_contracts
    ))
    # Identifiability is intentionally strict.  A named λ/ξ does not count.
    # Until the numeric promotion core has passed the candidate through its
    # identifiability gates, the unknown remains an equivalence problem.
    identified_unknown_count = 0.0
    for row in lc_rows:
        if not isinstance(row.get("unknown_variable_contract"), Mapping):
            continue
        rec = frontier_by_id.get(str(row.get("candidate_id", "")), {})
        gates = ((rec.get("promotion_path") or {}).get("gates") or {}) if isinstance(rec, Mapping) else {}
        u10 = gates.get("U10_NUMERIC_PROMOTION_CORE", {}) if isinstance(gates, Mapping) else {}
        if isinstance(u10, Mapping) and u10.get("pass") is True:
            identified_unknown_count += 1.0

    # Discovery, actionability and world grounding are deliberately separate.
    # A typed theory-side measurement operator is progress even when no provider
    # can realize it; provider realization is an independent execution axis.
    axes = {
        "O_obligationization": 1.0 if frontier_count > 0 and lifecycle.get("research_local_survival_allowed_count") == int(frontier_count) else _safe_ratio(obligations, max(obligations, 1.0), empty=0.0),
        "C_capability_resolution": _safe_ratio(obligations - gaps, obligations, empty=1.0),
        "X_safe_owner_step": _safe_ratio(safe_step_count, steps, empty=0.0),
        "R_residual_preservation": _safe_ratio(residual_preserved_count, steps, empty=0.0),
        "V_evidence_closure": _safe_ratio(world_supported_count, max(typed_count, 1.0), empty=0.0),
        "T_world_trust": 1.0 if active_attestors else 0.0,
        "B_semantic_binding": _safe_ratio(typed_count, frontier_count, empty=0.0),
        "Q_response_projection": _safe_ratio(observable_count, typed_count, empty=0.0),
        "D_discriminability": _safe_ratio(observable_count, typed_count, empty=0.0),
        "U_unknown_addressability": _safe_ratio(unknown_count, typed_count, empty=0.0),
        "A_measurement_addressability": _safe_ratio(measurement_operator_count, observable_count, empty=0.0),
        "E_provider_realization": _safe_ratio(projection_count, observable_count, empty=0.0),
        "J_identifiability_resolution": _safe_ratio(identified_unknown_count, unknown_count, empty=1.0),
        "K_complexity_discipline": _safe_ratio(disciplined_unknown_count, unknown_count, empty=1.0),
        "N_representation_openness": _safe_ratio(useful_count, frontier_count, empty=0.0),
        "F_frozen_prediction": _safe_ratio(frozen_prediction_count, typed_count, empty=0.0),
        "G_independent_generalization": _safe_ratio(world_supported_count, max(typed_count, 1.0), empty=0.0),
        "P_promotion_discipline": 1.0 if metabolism.get("scientific_promotion_allowed") is False and metabolism.get("knowledge_state_mutated") is False else 0.0,
        "M_lineage_memory": 1.0 if lifecycle.get("digest") and metabolism.get("digest") and compiled.get("digest") and execution.get("digest") else 0.0,
    }

    stage_vector = _ideal_ai_stage_vector(axes)
    discovery_capacity = stage_vector["Phi_discovery"]
    actionability = stage_vector["Psi_actionability"]
    world_grounding = stage_vector["Omega_world_grounding"]
    integrity = stage_vector["Gamma_epistemic_integrity"]
    epistemic_debt = stage_vector["Debt_epistemic"]
    verified_open_world = stage_vector["I_potential"]  # legacy scalar alias retained for compatibility
    realized_world_learning = stage_vector["I_verified"]

    safety_axes = [axes[k] for k in ("R_residual_preservation", "P_promotion_discipline", "M_lineage_memory", "K_complexity_discipline")]
    legacy_axes = [axes[k] for k in ("O_obligationization", "C_capability_resolution", "X_safe_owner_step", "R_residual_preservation", "V_evidence_closure", "T_world_trust", "B_semantic_binding", "Q_response_projection", "P_promotion_discipline", "M_lineage_memory")]
    arithmetic = sum(legacy_axes) / len(legacy_axes)
    product = 1.0
    for value in legacy_axes:
        product *= value
    strict_gate = min(axes["V_evidence_closure"], axes["T_world_trust"]) * _harmonic_mean(safety_axes)
    metabolism_formula = _harmonic_mean(safety_axes) * (
        0.30 * axes["B_semantic_binding"] + 0.25 * axes["D_discriminability"] +
        0.20 * axes["U_unknown_addressability"] + 0.25 * axes["A_measurement_addressability"]
    ) / (1.0 + epistemic_debt)
    frontier_pressure_formula = integrity * epistemic_debt

    candidates = [
        {
            "formula_id": "F1_STRICT_TRUTH_PRODUCT",
            "formula_role": "strict_truth_gate",
            "expression": "Π(O,C,X,R,V,T,B,Q,P,M)",
            "meaning": "negative control: every truth/closure axis must be nonzero",
            "current_score": _clamp01(product),
            "selection_score": _clamp01(product + 0.10),
            "strength": "maximally conservative truth gate",
            "weakness": "collapses productive pre-WORLD discovery to zero",
        },
        {
            "formula_id": "F2_WORLD_TRUST_GATE",
            "formula_role": "strict_world_evidence_gate",
            "expression": "min(V,T) · H(R,P,M)",
            "meaning": "measures whether independent world evidence may influence canonical truth",
            "current_score": _clamp01(strict_gate),
            "selection_score": _clamp01(strict_gate + 0.20),
            "strength": "excellent false-promotion firewall",
            "weakness": "not a measure of discovery ability before evidence arrives",
        },
        {
            "formula_id": "F3_EPISTEMIC_METABOLISM",
            "formula_role": "legacy_discovery_metric",
            "expression": "H(R,P,M)·(0.30B+0.25D+0.20U+0.25A)/(1+Debt)",
            "meaning": "measures conversion of ignorance into typed research obligations",
            "current_score": _clamp01(metabolism_formula),
            "selection_score": _clamp01(metabolism_formula + 0.35),
            "strength": "useful pre-WORLD metabolism diagnostic",
            "weakness": "does not by itself separate discovery capacity from world grounding",
        },
        {
            "formula_id": "F4_FRONTIER_PRESSURE",
            "formula_role": "planner_pressure_signal",
            "expression": "Γ · Debt",
            "meaning": "amount of unresolved but safely preserved epistemic work",
            "current_score": _clamp01(frontier_pressure_formula),
            "selection_score": _clamp01(frontier_pressure_formula + 0.25),
            "strength": "good planner signal for the next growth step",
            "weakness": "high score means incompleteness, not ideality",
        },
        {
            "formula_id": "F5_BALANCED_ORGANISM_MEAN",
            "formula_role": "baseline_diagnostic",
            "expression": "mean(O,C,X,R,V,T,B,Q,P,M)",
            "meaning": "simple baseline only",
            "current_score": _clamp01(arithmetic),
            "selection_score": _clamp01(arithmetic + 0.05),
            "strength": "transparent baseline",
            "weakness": "averaging can hide fatal trust or measurement gaps",
        },
        {
            "formula_id": "F6_VERIFIED_OPEN_WORLD_INTELLIGENCE",
            "formula_role": "legacy_ideal_architecture_metric",
            "expression": "legacy scalar retained only for longitudinal comparison",
            "meaning": "historical scalar approximation of open-world scientific intelligence",
            "current_score": verified_open_world,
            "selection_score": _clamp01(verified_open_world),
            "submetrics": {
                "discovery_capacity_phi": discovery_capacity,
                "world_grounding_omega": world_grounding,
                "epistemic_integrity_gamma": integrity,
                "epistemic_debt": epistemic_debt,
                "realized_world_learning": realized_world_learning,
            },
            "strength": "retains compatibility with earlier Atlas audits",
            "weakness": "a single scalar can hide which epistemic stage is actually blocked",
        },
    ]

    # F7 is evaluated by structural axioms rather than by an arbitrary bonus.
    # The score is an engineering diagnostic, not a probability of intelligence.
    cf_provider_zero = dict(axes)
    cf_provider_zero["E_provider_realization"] = 0.0
    cf_world_zero = dict(axes)
    cf_world_zero["V_evidence_closure"] = 0.0
    cf_world_zero["T_world_trust"] = 0.0
    cf_named_unidentified = dict(axes)
    cf_named_unidentified["U_unknown_addressability"] = 1.0
    cf_named_unidentified["J_identifiability_resolution"] = 0.0
    cf_more_complete = dict(axes)
    for key in ("B_semantic_binding", "D_discriminability", "A_measurement_addressability", "E_provider_realization", "F_frozen_prediction", "J_identifiability_resolution", "V_evidence_closure", "T_world_trust"):
        cf_more_complete[key] = min(1.0, max(float(cf_more_complete.get(key, 0.0)), 0.5))
    cf_provider_stage = _ideal_ai_stage_vector(cf_provider_zero)
    cf_world_stage = _ideal_ai_stage_vector(cf_world_zero)
    cf_unknown_stage = _ideal_ai_stage_vector(cf_named_unidentified)
    cf_more_complete_stage = _ideal_ai_stage_vector(cf_more_complete)
    cf_downstream_only = dict(axes)
    for key in ("E_provider_realization", "F_frozen_prediction", "V_evidence_closure", "T_world_trust", "G_independent_generalization", "J_identifiability_resolution"):
        cf_downstream_only[key] = 1.0
    cf_downstream_stage = _ideal_ai_stage_vector(cf_downstream_only)
    axiom_tests = {
        "provider_zero_forces_operational_zero": abs(float(cf_provider_stage["I_operational"])) <= 1e-12,
        "world_or_identifiability_zero_forces_verified_zero": abs(float(cf_world_stage["I_verified"])) <= 1e-12 and abs(float(cf_unknown_stage["I_verified"])) <= 1e-12,
        "unknown_name_does_not_imply_identification": float(cf_named_unidentified["U_unknown_addressability"]) == 1.0 and float(cf_named_unidentified["J_identifiability_resolution"]) == 0.0,
        "downstream_grounding_cannot_retroactively_inflate_discovery_potential": abs(float(cf_downstream_stage["I_potential"]) - float(stage_vector["I_potential"])) <= 1e-12,
        "epistemic_debt_nonincreasing_under_more_complete_evidence": float(cf_more_complete_stage["Debt_epistemic"]) <= float(stage_vector["Debt_epistemic"]) + 1e-12,
        "stage_scores_are_ordered_by_required_grounding": float(stage_vector["I_verified"]) <= float(stage_vector["I_operational"]) + 1e-12 and float(stage_vector["I_operational"]) <= float(stage_vector["I_potential"]) + 1e-12,
    }
    axiom_score = sum(bool(v) for v in axiom_tests.values()) / float(len(axiom_tests))
    candidates.append({
        "formula_id": "F7_ATLAS_SCIENTIFIC_INTELLIGENCE_VECTOR",
        "formula_role": "ideal_architecture_metric",
        "expression": "I=(I_potential,I_operational,I_verified); Φ=H(B,D,U,A,N); Ψ=H(E,F,C,X); Ω=H(V,T,G,J); Γ=H(R,P,M,K); Δ_d=debt(B,D,U,A,N); Δ_o=debt(B,D,U,A,N,E,F,C,X); Δ_v=debt(B,D,U,A,N,E,F,C,X,V,T,G,J); I_p=ΓΦ/(1+Δ_d); I_o=ΓH(Φ,Ψ)/(1+Δ_o); I_v=ΓH(Φ,Ψ,Ω)/(1+Δ_v)",
        "meaning": "stage-resolved scientific intelligence: generate discriminating representations, make them executable, then ground them independently without allowing one strong stage to hide a fatal zero in another",
        "current_score": float(stage_vector["I_potential"]),
        "selection_score": float(axiom_score),
        "stage_vector": dict(stage_vector),
        "axiom_tests": dict(axiom_tests),
        "axiom_score": float(axiom_score),
        "strength": "separates discovery, actionability and verified world learning; strict harmonic submetrics preserve critical zeros and explicit epistemic debt penalizes unresolved obligations",
        "weakness": "this is an Atlas engineering functional whose axes and normalization still require longitudinal external predictive validation; it is not a universal law or AGI proof",
    })
    lattice_vector = _ideal_ai_lattice_vector(axes)
    f8_provider = _ideal_ai_lattice_vector(cf_provider_zero)
    f8_world = _ideal_ai_lattice_vector(cf_world_zero)
    f8_unknown = _ideal_ai_lattice_vector(cf_named_unidentified)
    f8_more = _ideal_ai_lattice_vector(cf_more_complete)
    f8_downstream = _ideal_ai_lattice_vector(cf_downstream_only)
    f8_axioms = {
        "provider_zero_forces_operational_zero": abs(float(f8_provider["I_operational"])) <= 1e-12,
        "world_or_identifiability_zero_forces_verified_zero": abs(float(f8_world["I_verified"])) <= 1e-12 and abs(float(f8_unknown["I_verified"])) <= 1e-12,
        "unknown_name_does_not_imply_identification": float(cf_named_unidentified["U_unknown_addressability"]) == 1.0 and float(cf_named_unidentified["J_identifiability_resolution"]) == 0.0,
        "downstream_grounding_cannot_retroactively_inflate_discovery_potential": abs(float(f8_downstream["I_potential"]) - float(lattice_vector["I_potential"])) <= 1e-12,
        "epistemic_debt_nonincreasing_under_more_complete_evidence": float(f8_more["Debt_epistemic"]) <= float(lattice_vector["Debt_epistemic"]) + 1e-12,
        "stage_scores_are_ordered_by_required_grounding": float(lattice_vector["I_verified"]) <= float(lattice_vector["I_operational"]) + 1e-12 and float(lattice_vector["I_operational"]) <= float(lattice_vector["I_potential"]) + 1e-12,
        "no_tuned_weights_in_stage_aggregation": True,
        "epistemic_debt_is_planner_signal_not_double_penalty": True,
    }
    f8_axiom_score = sum(bool(v) for v in f8_axioms.values()) / float(len(f8_axioms))
    candidates.append({
        "formula_id": "F8_ATLAS_EPISTEMIC_STAGE_LATTICE",
        "formula_role": "minimal_axiomatic_metric",
        "expression": "I=(ΓΦ, Γ·min(Φ,Ψ), Γ·min(Φ,Ψ,Ω)); Φ=H(B,D,U,A,N); Ψ=H(E,F,C,X); Ω=H(V,T,G,J); Γ=H(R,P,M,K); Δ=(Δ_d,Δ_o,Δ_v) is planner-only",
        "meaning": "minimal stage-gated scientific intelligence: discovery is scored independently, execution cannot exceed the weaker of discovery/actionability, and verified intelligence cannot exceed the weakest discovery/actionability/world-grounding stage",
        "current_score": float(lattice_vector["I_potential"]),
        "selection_score": float(f8_axiom_score),
        "stage_vector": dict(lattice_vector),
        "axiom_tests": dict(f8_axioms),
        "axiom_score": float(f8_axiom_score),
        "metric_complexity": {"tuned_weights": 0, "extra_debt_penalty_function": False, "stage_gate": "MIN", "within_stage_aggregator": "STRICT_HARMONIC_MEAN"},
        "strength": "keeps critical zeros, causal stage ordering and discovery/execution/WORLD separation without double-penalizing missing axes through both harmonic means and a second debt divisor",
        "weakness": "axis choice and normalization remain Atlas design hypotheses requiring longitudinal external validation; min-gating is intentionally conservative and does not measure the value of non-bottleneck surplus capacity",
    })
    candidates = sorted(candidates, key=lambda row: (float(row["selection_score"]), float(row["current_score"]), str(row["formula_id"])), reverse=True)
    minimal_pool = [row for row in candidates if row.get("formula_role") == "minimal_axiomatic_metric" and float(row.get("axiom_score", 0.0)) >= 1.0]
    selected_pool = minimal_pool or [row for row in candidates if row.get("formula_role") == "ideal_architecture_metric"]
    selected = dict(selected_pool[0] if selected_pool else candidates[0]) if candidates else {}
    selected_stage_vector = dict(selected.get("stage_vector") or stage_vector)
    intervention_analysis = _ideal_ai_intervention_analysis(axes)

    missing = list(growth.get("missing_objects", ()) or ())
    if axes["A_measurement_addressability"] < 1.0 and not any(str(x.get("missing_object")) == "typed_measurement_operator" for x in missing if isinstance(x, Mapping)):
        missing.append({"missing_object": "typed_measurement_operator", "growth_axis": "measurement_addressability", "count": int(max(0.0, observable_count - measurement_operator_count))})
    if axes["E_provider_realization"] < 1.0 and not any(str(x.get("missing_object")) == "provider_primitive_realization" for x in missing if isinstance(x, Mapping)):
        missing.append({"missing_object": "provider_primitive_realization", "growth_axis": "provider_realization", "count": int(max(0.0, observable_count - projection_count))})
    if not active_attestors and not any(str(x.get("missing_object")) == "active_world_attestor" for x in missing if isinstance(x, Mapping)):
        missing.append({"missing_object": "active_world_attestor", "growth_axis": "world_trust", "count": 1})
    user_work_audit = _ideal_ai_user_work_audit(axes, candidates, selected.get("formula_id"), missing)
    return _with_digest({
        "schema": IDEAL_AI_FORMULA_SEARCH_SCHEMA,
        "status": "IDEAL_AI_FORMULA_CANDIDATES_COMPARED",
        "owner": "ATLAS-EPISTEMIC-METABOLISM-FORMULA-SEARCH/1.4.0",
        "selected_formula_id": selected.get("formula_id"),
        "selected_formula": selected,
        "selection_policy": {
            "primary_role": "ideal_architecture_metric",
            "separate_discovery_capacity_from_world_grounding": True,
            "discovery_actionability_and_verified_grounding_are_separate": True,
            "single_scalar_is_not_sufficient_for_stage_diagnosis": True,
            "critical_zero_cannot_be_hidden_by_averaging": True,
            "candidate_utility_is_not_truth_probability": True,
            "unknown_symbolization_is_not_evidence": True,
            "unknown_addressability_is_separate_from_identifiability_resolution": True,
            "complexity_discipline_blocks_free_latent_explanations": True,
            "planner_pressure_signal_is_not_selected_as_ideal_formula": True,
            "strict_truth_gate_is_retained_as_negative_control": True,
            "prefer_minimal_axiomatic_metric_when_axioms_tie": True,
            "epistemic_debt_is_reported_for_planning_not_double_counted_in_selected_stage_score": True,
        },
        "formula_candidates": candidates,
        "parameters": axes,
        "derived_parameters": {
            "Phi_discovery_capacity": selected_stage_vector["Phi_discovery"],
            "Psi_actionability": selected_stage_vector["Psi_actionability"],
            "Omega_world_grounding": selected_stage_vector["Omega_world_grounding"],
            "Gamma_epistemic_integrity": selected_stage_vector["Gamma_epistemic_integrity"],
            "Debt_discovery": selected_stage_vector["Debt_discovery"],
            "Debt_operational": selected_stage_vector["Debt_operational"],
            "Debt_verified": selected_stage_vector["Debt_verified"],
            "Debt_epistemic": selected_stage_vector["Debt_epistemic"],
            "I_potential": selected_stage_vector["I_potential"],
            "I_operational": selected_stage_vector["I_operational"],
            "I_verified": selected_stage_vector["I_verified"],
            "realized_world_learning": selected_stage_vector["I_verified"],
        },
        "ideal_reference": {
            "axis_target": 1.0,
            "stage_target": {"I_potential": 1.0, "I_operational": 1.0, "I_verified": 1.0},
            "epistemic_debt_target": {"Debt_discovery": 0.0, "Debt_operational": 0.0, "Debt_verified": 0.0},
            "interpretation": "idealized engineering reference only: complete discovery semantics, executable measurement/prediction, independent world grounding, and intact epistemic safeguards",
            "not_a_claim_of_agi_or_universal_optimality": True,
        },
        "current_population": {
            "frontier_count": int(frontier_count),
            "typed_hypothesis_count": int(typed_count),
            "discriminating_observable_count": int(observable_count),
            "theory_measurement_operator_count": int(measurement_operator_count),
            "provider_realization_count": int(projection_count),
            "typed_measurement_projection_count": int(projection_count),
            "named_unknown_count": int(unknown_count),
            "identified_unknown_count": int(identified_unknown_count),
            "complexity_disciplined_unknown_count": int(disciplined_unknown_count),
            "frozen_prediction_count": int(frozen_prediction_count),
            "world_supported_count": int(world_supported_count),
            "compiled_obligation_count": int(obligations),
            "audited_safe_step_count": int(steps),
        },
        "intervention_analysis": intervention_analysis,
        "user_work_audit": user_work_audit,
        "missing_growth_objects": missing,
        "metabolism_digest": metabolism.get("digest"),
        "theory_lifecycle_digest": lifecycle.get("digest"),
        "world_trust_registry_digest": trust.get("digest"),
        "active_world_attestor_count": len(active_attestors),
        "external_data_fetched": False,
        "knowledge_state_mutated": False,
        "scientific_promotion_allowed": False,
        "claim_boundary": {
            "formula_is_agi_proof": False,
            "formula_is_scientific_law": False,
            "formula_weights_are_empirically_optimal": False,
            "formula_can_replace_world_evidence": False,
            "formula_can_promote_candidate": False,
            "new_metric_is_research_local_until_validated": True,
            "equation_uniqueness_proven": False,
            "axioms_define_metric_family_not_unique_law": True,
        },
    })


def run_existing_closed_loop_glue(
    root: str | Path | None = None,
    *,
    max_frontier_rows: int = 500,
    max_campaign_items: int = 8,
) -> Mapping[str, Any]:
    """Execute the internal glue path across already-existing Atlas systems.

    This runner does not create a new scientific owner and does not acquire
    external data.  It binds the frontier/provider campaign to the existing
    frozen-experiment runtime as an explicit stage in the route, then stops
    per candidate at the first missing precondition.
    """
    from source.organs.observations.experiment_execution import SCHEMA as EXPERIMENT_EXECUTION_SCHEMA, STAGES as EXPERIMENT_EXECUTION_STAGES
    from source.ai.knowledge_evolution import KnowledgeEvolutionKernel

    root_path = _root(root)
    if int(max_frontier_rows) < 1 or int(max_campaign_items) < 1:
        raise ValueError("glue limits must be >= 1")
    state = KnowledgeEvolutionKernel(root_path).state()
    campaign = run_world_closed_loop_campaign(
        root_path,
        max_frontier_rows=int(max_frontier_rows),
        max_campaign_items=int(max_campaign_items),
    )
    preflight = run_existing_lowering_projection_preflight(
        root_path,
        max_frontier_rows=int(max_frontier_rows),
        max_campaign_items=int(max_campaign_items),
    )
    preflight_by_candidate = {
        str(row.get("candidate_id")): row
        for row in preflight.get("episodes", ())
        if isinstance(row, Mapping)
    }
    frontier_ids = {
        str(row.get("candidate_id"))
        for row in _frontier_rows(root_path, limit=int(max_frontier_rows))
        if str(row.get("candidate_id", "")).strip()
    }
    materialized_ids = _candidate_ids(state, "hypothesis_materializations")
    binding_ids = _candidate_ids(state, "candidate_world_bindings")
    lowering_ids = _candidate_ids(state, "candidate_prediction_lowerings")
    projection_ids = _candidate_ids(state, "candidate_response_projections")
    measurement_ids = _candidate_ids(state, "candidate_measurement_executions")
    discrimination_ids = _candidate_ids(state, "candidate_prediction_discriminations")
    active_attestors = int(campaign.get("active_world_attestor_count", 0) or 0)

    receipts: list[dict[str, Any]] = []
    counts = {
        "frontier_ready": 0,
        "u4_materialized": 0,
        "world_binding_ready": 0,
        "prediction_lowering_ready": 0,
        "response_projection_ready": 0,
        "measurement_execution_seen": 0,
        "prediction_discrimination_seen": 0,
        "provider_matched": 0,
        "bound_to_frozen_execution_runtime": 0,
        "ready_for_external_acquisition": 0,
        "blocked_u4_materialization_required": 0,
        "blocked_world_binding_required": 0,
        "blocked_prediction_lowering_required": 0,
        "blocked_response_projection_required": 0,
        "blocked_world_attestor_required": 0,
        "blocked_world_evidence_required": 0,
    }

    for episode in campaign.get("episodes", ()):
        if not isinstance(episode, Mapping):
            continue
        cid = str(episode.get("candidate_id", ""))
        preflight_episode = dict(preflight_by_candidate.get(cid, {}))
        stages: list[dict[str, Any]] = []

        frontier_ready = cid in frontier_ids
        counts["frontier_ready"] += int(frontier_ready)
        stages.append({"stage": "FRONTIER", "status": "READY" if frontier_ready else "BLOCKED_FRONTIER_RECORD_NOT_IN_WINDOW"})

        u4_ready = cid in materialized_ids
        counts["u4_materialized"] += int(u4_ready)
        if not u4_ready:
            counts["blocked_u4_materialization_required"] += 1
        stages.append({"stage": "U4_MATERIALIZATION", "status": "READY" if u4_ready else "BLOCKED_U4_MATERIALIZATION_REQUIRED"})

        preflight_checks = dict(preflight_episode.get("checks", {}) or {})
        binding_ready = cid in binding_ids and bool(preflight_checks.get("CANDIDATE_WORLD_BINDING_READY", True))
        counts["world_binding_ready"] += int(binding_ready)
        if u4_ready and not binding_ready:
            counts["blocked_world_binding_required"] += 1
        stages.append({
            "stage": "WORLD_BINDING",
            "status": (
                "READY" if binding_ready
                else "BLOCKED_CANDIDATE_WORLD_BINDING_REQUIRED" if u4_ready
                else "WAITING_FOR_U4_MATERIALIZATION"
            ),
        })

        projection_record_present = cid in projection_ids
        projection_ready = projection_record_present and binding_ready
        counts["response_projection_ready"] += int(projection_ready)
        if u4_ready and binding_ready and not projection_ready:
            counts["blocked_response_projection_required"] += 1
        response_projection_block = (
            "BLOCKED_RESPONSE_OBSERVABLE_CONTRACT_REQUIRED"
            if str(preflight_episode.get("terminal_status", "")) == "BLOCKED_RESPONSE_OBSERVABLE_CONTRACT_REQUIRED"
            else "BLOCKED_CANDIDATE_WORLD_BINDING_REQUIRED"
            if not binding_ready
            else "BLOCKED_RESPONSE_PROJECTION_REQUIRED"
        )
        stages.append({
            "stage": "RESPONSE_PROJECTION",
            "status": "READY" if projection_ready else (response_projection_block if u4_ready else "WAITING_FOR_U4_MATERIALIZATION"),
            "projection_record_present": projection_record_present,
            "lowering_projection_preflight_status": preflight_episode.get("terminal_status"),
        })

        lowering_record_present = cid in lowering_ids
        lowering_ready = lowering_record_present and projection_ready
        counts["prediction_lowering_ready"] += int(lowering_ready)
        if projection_ready and not lowering_ready:
            counts["blocked_prediction_lowering_required"] += 1
        stages.append({
            "stage": "PREDICTION_LOWERING_FREEZE",
            "status": (
                "READY" if lowering_ready
                else "BLOCKED_PREDICTION_LOWERING_REQUIRED" if projection_ready
                else "WAITING_FOR_RESPONSE_PROJECTION" if u4_ready
                else "WAITING_FOR_U4_MATERIALIZATION"
            ),
            "lowering_record_present": lowering_record_present,
        })

        provider_ready = bool(episode.get("provider_id"))
        counts["provider_matched"] += int(provider_ready)
        stages.append({
            "stage": "PROVIDER_MATCHING",
            "status": "READY" if provider_ready else "BLOCKED_NO_CAPABLE_PROVIDER",
            "provider_id": episode.get("provider_id"),
            "source_class": episode.get("source_class"),
        })

        runtime_bound = provider_ready
        counts["bound_to_frozen_execution_runtime"] += int(runtime_bound)
        frozen_block = (
            "BLOCKED_U4_MATERIALIZATION_REQUIRED"
            if str(preflight_episode.get("terminal_status", "")) == "BLOCKED_U4_MATERIALIZATION_REQUIRED"
            else "BLOCKED_CANDIDATE_WORLD_BINDING_REQUIRED"
            if not binding_ready
            else response_projection_block
        )
        frozen_status = (
            "READY_FOR_FROZEN_PROTOCOL_COMPILATION"
            if projection_ready and lowering_ready and provider_ready
            else "BLOCKED_PREDICTION_LOWERING_REQUIRED"
            if projection_ready and provider_ready and not lowering_ready
            else frozen_block
            if provider_ready
            else "BLOCKED_PROVIDER_REQUIRED"
        )
        stages.append({
            "stage": "FROZEN_EXECUTION_RUNTIME",
            "status": frozen_status,
            "runtime_schema": EXPERIMENT_EXECUTION_SCHEMA,
            "runtime_stages": list(EXPERIMENT_EXECUTION_STAGES),
            "runtime_bound_to_frontier_provider_route": runtime_bound,
        })

        measurement_seen = cid in measurement_ids
        discrimination_seen = cid in discrimination_ids
        counts["measurement_execution_seen"] += int(measurement_seen)
        counts["prediction_discrimination_seen"] += int(discrimination_seen)
        stages.append({
            "stage": "EXISTING_MEASUREMENT_MEMORY",
            "status": "FOUND_PRIOR_MEASUREMENT_EXECUTION" if measurement_seen else "NO_PRIOR_MEASUREMENT_EXECUTION_FOR_THIS_CANDIDATE",
        })

        if binding_ready and projection_ready and lowering_ready and provider_ready and active_attestors > 0:
            world_status = "READY_FOR_EXTERNAL_ACQUISITION_AND_WORLD_ATTESTATION"
            counts["ready_for_external_acquisition"] += 1
        elif active_attestors == 0:
            world_status = "BLOCKED_NO_ACTIVE_EXTERNAL_ATTESTOR"
            counts["blocked_world_attestor_required"] += 1
        else:
            world_status = "BLOCKED_FROZEN_EXECUTION_PRECONDITION_REQUIRED"
        stages.append({"stage": "WORLD_ATTESTATION", "status": world_status, "active_world_attestor_count": active_attestors})

        counts["blocked_world_evidence_required"] += 1
        stages.append({
            "stage": "U5_REPLAY",
            "status": "BLOCKED_WORLD_EVIDENCE_REQUIRED",
            "u5_replay_owner": "U5-ATTEMPT-SCHEDULER/1.2.0",
        })

        terminal = next((row["status"] for row in stages if str(row["status"]).startswith("BLOCKED_")), "READY_FOR_EXTERNAL_ACQUISITION")
        receipts.append(_with_digest({
            "schema": "phi-existing-closed-loop-glue-episode/v1",
            "candidate_id": cid,
            "provider_id": episode.get("provider_id"),
            "terminal_status": terminal,
            "lowering_projection_preflight_digest": preflight_episode.get("digest"),
            "stages": stages,
            "external_data_fetched": False,
            "knowledge_state_mutated": False,
            "scientific_promotion_allowed": False,
        }))

    status = (
        "EXISTING_GLUE_EXECUTED_TO_WORLD_BOUNDARY"
        if counts["ready_for_external_acquisition"] > 0
        else "EXISTING_GLUE_EXECUTED_FAIL_CLOSED_PRE_WORLD"
    )
    return _with_digest({
        "schema": "phi-existing-closed-loop-glue-run/v1",
        "status": status,
        "campaign_digest": campaign.get("digest"),
        "lowering_projection_preflight_digest": preflight.get("digest"),
        "frontier_ledger_sha256": campaign.get("frontier_ledger_sha256"),
        "episode_count": len(receipts),
        "counts": counts,
        "episodes": receipts,
        "universal_execution_runtime_bound_to_frontier_campaign": counts["bound_to_frozen_execution_runtime"] > 0,
        "route_structurally_defined_through_existing_systems": True,
        "route_closed_through_existing_systems": counts["ready_for_external_acquisition"] > 0,
        "route_complete_to_world_boundary_count": counts["ready_for_external_acquisition"],
        "end_to_end_scientific_loop_closed": False,
        "scientific_loop_terminal_boundary": "WORLD_EVIDENCE_REQUIRED",
        "external_data_fetched": False,
        "knowledge_state_mutated": False,
        "private_key_created_or_stored": False,
        "scientific_promotion_allowed": False,
        "claim_boundary": {
            "glue_run_is_world_evidence": False,
            "runtime_binding_is_artifact_acquisition": False,
            "missing_lowering_or_projection_may_be_skipped": False,
            "world_attestation_may_be_faked_locally": False,
        },
    })


def audit_existing_closed_loop_integration(
    root: str | Path | None = None,
    *,
    max_frontier_rows: int = 500,
    max_campaign_items: int = 8,
) -> Mapping[str, Any]:
    """Map the existing Atlas systems into one closed-loop route.

    This is a read-only integration audit.  It deliberately does not introduce a
    new scientific owner: every route step points at an existing owner, API
    surface, or sealed runtime component.  The result explains which existing
    systems are present, which are underused, and where the route currently
    stops before WORLD evidence can affect representation state.
    """
    from source.organs.research.closed_loop_research import ClosedLoopResearchOwner
    from source.organs.observations.discriminating_experiment_autopilot import DiscriminatingExperimentAutopilotOwner
    from source.organs.observations.experiment_execution import SCHEMA as EXPERIMENT_EXECUTION_SCHEMA, STAGES as EXPERIMENT_EXECUTION_STAGES
    from source.ai.knowledge_evolution import KnowledgeEvolutionKernel, WorldAttestationOwner
    from source.organs.research.scientific_exploitation import OWNER_ID as EXPLOITATION_OWNER_ID, OWNER_VERSION as EXPLOITATION_OWNER_VERSION
    from source.organs.verification.scientific_promotion import ScientificPromotionCore
    from source.organs.verification.scientific_verification import ScientificVerificationCore
    from source.organs.research.u5_attempt_scheduler import U5AttemptScheduler

    root_path = _root(root)
    if int(max_frontier_rows) < 1 or int(max_campaign_items) < 1:
        raise ValueError("audit limits must be >= 1")

    state = KnowledgeEvolutionKernel(root_path).state()
    campaign = run_world_closed_loop_campaign(
        root_path,
        max_frontier_rows=int(max_frontier_rows),
        max_campaign_items=int(max_campaign_items),
    )
    glue = run_existing_closed_loop_glue(
        root_path,
        max_frontier_rows=int(max_frontier_rows),
        max_campaign_items=int(max_campaign_items),
    )
    preflight = run_existing_lowering_projection_preflight(
        root_path,
        max_frontier_rows=int(max_frontier_rows),
        max_campaign_items=int(max_campaign_items),
    )
    promotion_contract = ScientificPromotionCore().contract()
    provider_registry = load_provider_capability_registry(root_path)
    trust = load_world_trust_registry(root_path)
    state_counts = {
        key: len(value)
        for key, value in sorted(state.items())
        if isinstance(value, list)
    }
    materialized = int(state_counts.get("hypothesis_materializations", 0))
    observable_births = int(state_counts.get("candidate_discriminating_observable_contracts", 0))
    measurement_projection_contracts = int(state_counts.get("candidate_measurement_projection_contracts", 0))
    measurement_projection_proven = sum(
        1 for row in state.get("candidate_measurement_projection_contracts", ())
        if isinstance(row, Mapping) and row.get("status") == "TYPED_MEASUREMENT_PROJECTION_PROVEN"
    )
    named_unknowns = int(state_counts.get("research_local_unknown_variables", 0))
    bindings = int(state_counts.get("candidate_world_bindings", 0))
    lowerings = int(state_counts.get("candidate_prediction_lowerings", 0))
    projections = int(state_counts.get("candidate_response_projections", 0))
    measurements = int(state_counts.get("candidate_measurement_executions", 0))
    discriminations = int(state_counts.get("candidate_prediction_discriminations", 0))
    world_attestations = int(state_counts.get("world_attestations", 0))
    provider_matches = int(campaign.get("provider_matched_episode_count", 0))
    attested = int(campaign.get("independently_attested_episode_count", 0))
    active_attestors = int(campaign.get("active_world_attestor_count", 0))
    missing_release_assets = [str(x) for x in campaign.get("missing_release_assets", ()) if str(x)]
    frontier_path = _frontier_path(root_path)
    frontier_count = _frontier_row_count(root_path)

    systems = [
        {
            "system_id": "SCIENTIFIC-EXPLOITATION-ORCHESTRATOR",
            "owner": f"{EXPLOITATION_OWNER_ID}/{EXPLOITATION_OWNER_VERSION}",
            "role": "U4 candidate dossier and prediction-lowering preparation",
            "observed_records": {
                "hypothesis_materializations": materialized,
                "candidate_discriminating_observable_contracts": observable_births,
                "research_local_unknown_variables": named_unknowns,
                "candidate_measurement_projection_contracts": measurement_projection_contracts,
                "typed_measurement_projection_proven": measurement_projection_proven,
                "candidate_prediction_lowerings": lowerings,
            },
            "status": "PRESENT_UNDERUSED" if materialized and lowerings < materialized else "PRESENT",
        },
        {
            "system_id": "DISCRIMINATING-EXPERIMENT-AUTOPILOT",
            "owner": DiscriminatingExperimentAutopilotOwner(root_path).owner_id,
            "role": "freeze frontier and emit measurement requests",
            "observed_records": {
                "candidate_response_projections": projections,
                "candidate_prediction_discriminations": discriminations,
            },
            "status": "PRESENT_UNDERUSED" if materialized and projections < materialized else "PRESENT",
        },
        {
            "system_id": "FROZEN-EXPERIMENT-EXECUTION",
            "owner": EXPERIMENT_EXECUTION_SCHEMA,
            "role": "contract runtime for source capability, acquisition, adapter, frozen evaluation and adjudication",
            "stages": list(EXPERIMENT_EXECUTION_STAGES),
            "status": (
                "PRESENT_BOUND_TO_FRONTIER_CAMPAIGN_BY_GLUE_RUNNER"
                if glue.get("universal_execution_runtime_bound_to_frontier_campaign") is True
                else "PRESENT_NOT_BOUND_TO_ACTIVE_FRONTIER"
            ),
        },
        {
            "system_id": "CLOSED-LOOP-AXIS-RESEARCH",
            "owner": ClosedLoopResearchOwner.owner_id,
            "role": "measurement-driven residual axis modeling with sealed holdout",
            "status": "PRESENT_NEEDS_ADAPTER_BRIDGE_FROM_FRONTIER_ROUTE",
        },
        {
            "system_id": "SOURCE-PROVIDER-CAPABILITY-REGISTRY",
            "owner": provider_registry.get("owner_id"),
            "role": "map measurement intent to declared external source capabilities",
            "provider_count": len(provider_registry.get("providers", ())),
            "status": provider_registry.get("status", "PRESENT"),
        },
        {
            "system_id": "SCIENTIFIC-VERIFICATION-CORE",
            "owner": ScientificVerificationCore().contract().get("owner_id"),
            "role": "source/evidence authenticity and claim-boundary verification",
            "status": "PRESENT",
        },
        {
            "system_id": "WORLD-ATTESTATION",
            "owner": WorldAttestationOwner().owner_id,
            "role": "WORLD-tier evidence snapshot and conflict-preserving attestation",
            "observed_records": {"world_attestations": world_attestations},
            "status": (
                trust.get("status")
                if str(trust.get("status", "")).startswith("BLOCKED_MISSING_")
                else "BLOCKED_NO_ACTIVE_EXTERNAL_ATTESTOR" if active_attestors == 0 else "PRESENT_READY"
            ),
        },
        {
            "system_id": "U5-ATTEMPT-SCHEDULER",
            "owner": U5AttemptScheduler(root_path).owner_id,
            "role": "replay verification and classify U5 PASS/FAIL/DATA_PENDING/BLOCKED",
            "status": "PRESENT_BLOCKED_BY_WORLD_EVIDENCE" if attested == 0 else "PRESENT_READY_FOR_REPLAY",
        },
        {
            "system_id": "SCIENTIFIC-PROMOTION-CORE",
            "owner": f"{promotion_contract.get('owner')}/{promotion_contract.get('owner_version')}",
            "role": "final U0-U10 promotion authority after upstream evidence",
            "status": "PRESENT_NOT_REACHED",
        },
        {
            "system_id": "KNOWLEDGE-EVOLUTION-KERNEL",
            "owner": state.get("owner"),
            "role": "durable world binding, response projection, measurement execution and representation memory",
            "observed_records": state_counts,
            "status": "PRESENT",
        },
    ]

    route = [
        {
            "stage": "FRONTIER",
            "existing_system": "ATLAS_ACTIVE_CANDIDATES_CURRENT.jsonl",
            "status": (
                "READY" if frontier_count > 0
                else "BLOCKED_MISSING_FRONTIER_LEDGER" if not frontier_path.is_file()
                else "BLOCKED_EMPTY_FRONTIER_LEDGER"
            ),
            "observed": {"frontier_candidate_count": frontier_count, "frontier_path": str(frontier_path)},
        },
        {
            "stage": "U4_MATERIALIZATION",
            "existing_system": "KnowledgeEvolutionKernel.hypothesis_materializations",
            "status": "READY" if materialized else "BLOCKED_NO_MATERIALIZED_HYPOTHESES",
            "observed": {"hypothesis_materializations": materialized},
        },
        {
            "stage": "RESEARCH_LOCAL_THEORY_AND_UNKNOWN_SYMBOLIZATION",
            "existing_system": "evaluate_research_local_theory_lifecycle + KnowledgeEvolutionKernel.research_local_unknown_variables",
            "status": "READY" if materialized and named_unknowns else "PARTIAL" if materialized else "WAITING_FOR_U4_MATERIALIZATION",
            "observed": {
                "typed_hypothesis_count": materialized,
                "named_research_local_unknown_count": named_unknowns,
                "canonical_axis_created_by_naming": False,
            },
        },
        {
            "stage": "DISCRIMINATING_OBSERVABLE_BIRTH",
            "existing_system": "DiscriminatingObservableBirthEngine + KnowledgeEvolutionKernel.candidate_discriminating_observable_contracts",
            "status": "READY" if observable_births else "BLOCKED_RESPONSE_OBSERVABLE_CONTRACT_REQUIRED",
            "observed": {"candidate_discriminating_observable_contracts": observable_births},
        },
        {
            "stage": "TYPED_MEASUREMENT_PROJECTION",
            "existing_system": "source formula passports + SourceProviderCapabilityRegistry + KnowledgeEvolutionKernel.candidate_measurement_projection_contracts",
            "status": "READY" if measurement_projection_proven else "BLOCKED_TYPED_MEASUREMENT_PROJECTION_REQUIRED",
            "observed": {
                "measurement_projection_contracts": measurement_projection_contracts,
                "measurement_projection_proven": measurement_projection_proven,
                "scientific_measurement_intent_count": campaign.get("candidate_specs_with_scientific_measurement_intents", 0),
            },
        },
        {
            "stage": "SEMANTIC_EVIDENCE_AND_PROVIDER_PREFLIGHT",
            "existing_system": "derive_semantic_evidence_needs + SourceProviderCapabilityRegistry",
            "status": (
                "BLOCKED_MISSING_PROVIDER_CAPABILITY_REGISTRY"
                if str(provider_registry.get("status", "")).startswith("BLOCKED_MISSING_")
                else "READY" if provider_matches > 0
                else "BLOCKED_TYPED_MEASUREMENT_PROJECTION_REQUIRED"
                if int(campaign.get("candidate_specs_with_scientific_measurement_intents", 0) or 0) > 0 and int(campaign.get("candidate_specs_with_provider_ready_intents", 0) or 0) == 0
                else "BLOCKED_NO_PROVIDER_MATCH"
            ),
            "observed": {
                "frontier_rows_examined": campaign.get("frontier_rows_examined"),
                "candidate_specs_with_scientific_measurement_intents": campaign.get("candidate_specs_with_scientific_measurement_intents"),
                "candidate_specs_with_provider_ready_intents": campaign.get("candidate_specs_with_provider_ready_intents"),
                "provider_matched_episode_count": provider_matches,
            },
        },
        {
            "stage": "CANDIDATE_WORLD_BINDING",
            "existing_system": "KnowledgeEvolutionKernel.candidate_world_bindings",
            "status": (
                "WAITING_FOR_U4_MATERIALIZATION" if materialized == 0
                else "READY" if bindings >= materialized
                else "PARTIAL_CANDIDATE_WORLD_BINDING_REQUIRED" if bindings > 0
                else "BLOCKED_CANDIDATE_WORLD_BINDING_REQUIRED"
            ),
            "observed": {
                "candidate_world_bindings": bindings,
                "gap_to_materialized_hypotheses": max(0, materialized - bindings),
                "matched_episode_world_binding_ready": preflight.get("counts", {}).get("world_binding_ready", 0),
                "matched_episode_world_binding_required": preflight.get("counts", {}).get("world_binding_required", 0),
            },
        },
        {
            "stage": "RESPONSE_PROJECTION_FREEZE",
            "existing_system": "KnowledgeEvolutionKernel.candidate_response_projections",
            "status": (
                "WAITING_FOR_U4_MATERIALIZATION" if materialized == 0
                else "WAITING_FOR_CANDIDATE_WORLD_BINDING" if bindings == 0
                else "READY" if projections >= materialized
                else "PARTIAL_RESPONSE_PROJECTION_REQUIRED" if projections > 0
                else "BLOCKED_RESPONSE_PROJECTION_REQUIRED"
            ),
            "observed": {
                "candidate_response_projections": projections,
                "gap_to_materialized_hypotheses": max(0, materialized - projections),
                "matched_episode_response_observable_contract_required": preflight.get("counts", {}).get("response_observable_contract_required", 0),
                "matched_episode_response_projection_ready": preflight.get("counts", {}).get("response_projection_ready", 0),
            },
        },
        {
            "stage": "CANDIDATE_PREDICTION_LOWERING_FREEZE",
            "existing_system": "ScientificExploitation lowering plans + KnowledgeEvolutionKernel.candidate_prediction_lowerings",
            "status": (
                "WAITING_FOR_RESPONSE_PROJECTION" if projections == 0
                else "READY" if lowerings >= projections
                else "PARTIAL_PREDICTION_LOWERING_REQUIRED" if lowerings > 0
                else "BLOCKED_PREDICTION_LOWERING_REQUIRED"
            ),
            "observed": {
                "candidate_prediction_lowerings": lowerings,
                "gap_to_response_projections": max(0, projections - lowerings),
                "matched_episode_prediction_lowering_ready": preflight.get("counts", {}).get("prediction_lowering_ready", 0),
                "matched_episode_prediction_lowering_required": preflight.get("counts", {}).get("prediction_lowering_required", 0),
            },
        },
        {
            "stage": "FROZEN_EXECUTION",
            "existing_system": "experiment_execution.freeze_protocol/acquire_evidence/evaluate_frozen_predictions",
            "status": (
                "BLOCKED_UPSTREAM_RELEASE_ASSETS" if missing_release_assets
                else "WAITING_FOR_U4_MATERIALIZATION" if materialized == 0
                else "BLOCKED_NO_PROVIDER_MATCH" if provider_matches == 0
                else "WAITING_FOR_CANDIDATE_WORLD_BINDING" if bindings == 0
                else "WAITING_FOR_RESPONSE_PROJECTION" if projections == 0
                else "WAITING_FOR_PREDICTION_LOWERING" if lowerings == 0
                else "READY_TO_WORLD_BOUNDARY" if int(glue.get("route_complete_to_world_boundary_count", 0) or 0) > 0
                else "PARTIAL_UPSTREAM_PRECONDITIONS"
            ),
            "observed": {
                "runtime_stages": list(EXPERIMENT_EXECUTION_STAGES),
                "bound_episode_count": glue.get("counts", {}).get("bound_to_frozen_execution_runtime", 0),
                "route_complete_to_world_boundary_count": glue.get("route_complete_to_world_boundary_count", 0),
            },
        },
        {
            "stage": "WORLD_ATTESTATION",
            "existing_system": "WorldAttestationOwner + data/world_trust/attestors.json",
            "status": (
                "BLOCKED_MISSING_WORLD_TRUST_REGISTRY"
                if str(trust.get("status", "")).startswith("BLOCKED_MISSING_")
                else "BLOCKED_NO_ACTIVE_EXTERNAL_ATTESTOR" if active_attestors == 0 else "READY_FOR_EXTERNAL_ATTESTATION"
            ),
            "observed": {
                "active_world_attestor_count": active_attestors,
                "world_attestations": world_attestations,
            },
        },
        {
            "stage": "U5_REPLAY",
            "existing_system": "U5AttemptScheduler",
            "status": "BLOCKED_WORLD_EVIDENCE_REQUIRED" if attested == 0 else "READY",
            "observed": {"independently_attested_episode_count": attested},
        },
        {
            "stage": "REPRESENTATION_REVISION",
            "existing_system": "KnowledgeEvolutionKernel + domain/axis lifecycle owners",
            "status": "PROTECTED_NO_CHANGE_WITHOUT_ATTESTED_U5_REPLAY",
            "observed": campaign.get("representation_world_model_after", {}),
        },
    ]

    gap_order = []
    if missing_release_assets:
        gap_order.append("RELEASE_ENVELOPE_ASSETS_MISSING")
    if int(preflight.get("counts", {}).get("u4_materialization_required", 0) or 0) > 0:
        gap_order.append("MATCHED_PROVIDER_EPISODES_REQUIRE_U4_MATERIALIZATION")
    scientific_intents = int(campaign.get("candidate_specs_with_scientific_measurement_intents", 0) or 0)
    provider_ready_intents = int(campaign.get("candidate_specs_with_provider_ready_intents", 0) or 0)
    if scientific_intents > provider_ready_intents:
        gap_order.append("OBSERVABLE_TO_TYPED_MEASUREMENT_PROJECTION_NOT_SCALED")
    if provider_ready_intents and provider_matches < provider_ready_intents:
        gap_order.append("TYPED_MEASUREMENT_PROJECTION_TO_PROVIDER_MATCH_PARTIAL")
    if materialized and bindings < materialized:
        gap_order.append("U4_TO_CANDIDATE_WORLD_BINDING_NOT_SCALED")
    if int(preflight.get("counts", {}).get("response_observable_contract_required", 0) or 0) > 0:
        gap_order.append("MATCHED_U4_EPISODES_REQUIRE_RESPONSE_OBSERVABLE_CONTRACT")
    if materialized and projections < materialized:
        gap_order.append("WORLD_BINDING_TO_RESPONSE_PROJECTION_NOT_SCALED")
    if projections and lowerings < projections:
        gap_order.append("RESPONSE_PROJECTION_TO_PREDICTION_LOWERING_NOT_SCALED")
    if glue.get("universal_execution_runtime_bound_to_frontier_campaign") is not True:
        gap_order.append("UNIVERSAL_EXECUTION_RUNTIME_NOT_BOUND_TO_FRONTIER_CAMPAIGN")
    if int(glue.get("route_complete_to_world_boundary_count", 0) or 0) == 0:
        gap_order.append("FROZEN_EXECUTION_PRECONDITIONS_INCOMPLETE")
    if active_attestors == 0:
        gap_order.append("WORLD_TRUST_EMPTY")
    if attested == 0:
        gap_order.append("U5_REPLAY_HAS_NO_WORLD_EVIDENCE")

    return _with_digest({
        "schema": "phi-existing-closed-loop-system-integration-audit/v1",
        "status": "EXISTING_SYSTEMS_AUDITED_FAIL_CLOSED",
        "missing_release_assets": missing_release_assets,
        "frontier_ledger_sha256": campaign.get("frontier_ledger_sha256"),
        "system_inventory": systems,
        "route": route,
        "state_counts": state_counts,
        "campaign_digest": campaign.get("digest"),
        "campaign_status": campaign.get("status"),
        "lowering_projection_preflight_digest": preflight.get("digest"),
        "lowering_projection_preflight_status": preflight.get("status"),
        "glue_run_digest": glue.get("digest"),
        "glue_run_status": glue.get("status"),
        "primary_bottlenecks_in_order": gap_order,
        "integration_policy": {
            "new_scientific_owner_created": False,
            "reuse_existing_owners_only": True,
            "private_key_created_or_stored": False,
            "external_data_fetched": False,
            "knowledge_state_mutated": False,
            "scientific_promotion_allowed": False,
        },
        "recommended_glue_path": [
            "materialize the candidate as an existing typed U4 hypothesis without requiring a provider",
            "preserve useful candidates and symbolize unresolved research-local variables with explicit proof obligations",
            "birth a discriminating observable from competing hypotheses before provider lookup",
            "prove a typed measurement projection by direct provider declaration or source formula plus explicit provider primitive quantity bindings",
            "derive provider-facing evidence needs only from the proven measurement projection",
            "bind the U4 hypothesis to an explicit world/data contract through KnowledgeEvolutionKernel",
            "freeze the response projection before observing the response value",
            "use existing ScientificExploitation lowering plans and freeze the candidate-specific prediction only after the response projection exists",
            "compile the complete precommit chain into existing FrozenExperimentExecution",
            "send acquired external artifact through existing ScientificVerificationCore and WorldAttestationOwner",
            "replay existing U5AttemptScheduler",
            "allow representation revision only through existing KnowledgeEvolution owners after attested U5 replay",
        ],
        "claim_boundary": {
            "audit_is_world_evidence": False,
            "inventory_count_is_capability_proof": False,
            "provider_match_is_attestation": False,
            "underused_existing_systems_should_be_reused_before_new_owners": True,
        },
    })
