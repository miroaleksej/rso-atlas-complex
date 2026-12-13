"""Φ-Knowledge Evolution Kernel.

This module is the single transaction layer for ontology evolution and evidence binding:
WORLD-ATTESTATION, AXIS-LIFECYCLE, DOMAIN-ONTOGENESIS, CROSS-DOMAIN-BRIDGE,
OWNER-AXIS-BINDING and CANDIDATE-WORLD-BINDING.
It does not duplicate scientific verification, dynamic-axis promotion or the
owner-hypergraph search.  It consumes their frozen receipts and adds durable,
fail-closed ontology evolution on top.

External/network material is never a pre-freeze candidate selector here.
Production canonical transactions require WORLD-tier scientific verification;
qualification fixtures may exercise the transaction machinery only inside an
explicit QUALIFICATION_ONLY sandbox.
"""
from __future__ import annotations

import json
import math
import os
import tempfile
import functools
import inspect
import threading
from contextlib import contextmanager
import fcntl
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

from source.organs.foundation.schema import digest_payload, canonical_json, stream_digest_payload, normalize_canonical_wire, load_json_bounded, state_document_exists, is_indexed_state, publish_indexed_state, canonical_json_chunks
from source.organs.foundation.domains import DOMAIN_REGISTRIES, load_domain_plugin_manifests
from source.organs.foundation.scientific_rules import OWNER_ID as COMMON_RULES_OWNER
from source.organs.verification.scientific_verification import ScientificVerificationCore

# Process-local capability issued only at internal signed execution sites.
# Not a cryptographic sandbox for arbitrary Python code; not serializable via API/MCP.
_NATIVE_EXPERIENCE_ADMISSION = object()

KERNEL_OWNER_ID = "PHI-KNOWLEDGE-EVOLUTION-KERNEL/1.5.0"
WORLD_ATTESTATION_OWNER_ID = "WORLD-ATTESTATION/1.0.0"
AXIS_LIFECYCLE_OWNER_ID = "AXIS-LIFECYCLE/1.0.0"
DOMAIN_ONTOGENESIS_OWNER_ID = "DOMAIN-ONTOGENESIS/1.0.0"
CROSS_DOMAIN_BRIDGE_OWNER_ID = "CROSS-DOMAIN-BRIDGE/1.0.0"
OWNER_AXIS_BINDING_OWNER_ID = "OWNER-AXIS-BINDING/1.0.0"
CANDIDATE_WORLD_BINDING_OWNER_ID = "CANDIDATE-WORLD-BINDING/1.3.0"
SCHEMA = "phi-knowledge-evolution-kernel/v1"
STATE_SCHEMA = "phi-knowledge-evolution-state/v1"

_ALLOWED_AXIS_STATES = {"RESEARCH", "PROVISIONAL", "CANONICAL", "DEPRECATED", "REPLACED", "RETIRED"}
_ALLOWED_AXIS_TRANSITIONS = {
    "RESEARCH": {"PROVISIONAL", "RETIRED"},
    "PROVISIONAL": {"CANONICAL", "RETIRED"},
    "CANONICAL": {"DEPRECATED", "REPLACED"},
    "DEPRECATED": {"REPLACED", "RETIRED"},
    "REPLACED": set(),
    "RETIRED": set(),
}


def _sha256_hex(value: Any) -> bool:
    s = str(value or "")
    return len(s) == 64 and all(c in "0123456789abcdefABCDEF" for c in s)


def _default_state_path(root: str | Path | None = None) -> Path:
    if root is None:
        root = Path(__file__).resolve().parents[2]
    return Path(root) / "data" / "knowledge" / "knowledge_evolution_state.json"


def _empty_state() -> dict[str, Any]:
    payload: dict[str, Any] = {
        "schema": STATE_SCHEMA,
        "owner": KERNEL_OWNER_ID,
        "world_attestations": [],
        "axis_lifecycle": [],
        "research_axis_proposals": [],
        "domain_transactions": [],
        "cross_domain_bridges": [],
        "owner_axis_bindings": [],
        "candidate_world_bindings": [],
        "candidate_response_projections": [],
        "candidate_measurement_executions": [],
        "candidate_discriminating_observable_contracts": [],
        "candidate_measurement_projection_contracts": [],
        "research_local_unknown_variables": [],
        "candidate_prediction_freeze_obligations": [],
        "candidate_prediction_invention_attempts": [],
        "candidate_native_evidence_acquisition_attempts": [],
        "candidate_epistemic_passports": [],
        "theory_junction_residuals": [],
        "theory_junction_scheduler": {
            "theory_birth_order": [],
            "pair_cursor": {"max_index_shell": 1, "left_index": 0, "visits": 0, "completed_shells": 0},
            "steps_executed": 0,
            "fixed_global_step_ceiling": None,
        },
        "candidate_prediction_lowerings": [],
        "candidate_prediction_discriminations": [],
        "hypothesis_materializations": [],
        "universal_proof_mechanisms": [],
        "observational_research_episodes": [],
        "research_organ_experiences": [],
    }
    payload["digest"] = digest_payload({k: v for k, v in payload.items() if k != "digest"})
    return payload


def _load_state(path: str | Path) -> dict[str, Any]:
    p = Path(path)
    if not state_document_exists(p):
        return _empty_state()
    doc = load_json_bounded(p)
    if doc.get("schema") != STATE_SCHEMA:
        raise ValueError(f"unsupported knowledge evolution state schema: {doc.get('schema')!r}")
    expected = stream_digest_payload({k: v for k, v in doc.items() if k != "digest"})
    if doc.get("digest") != expected:
        raise ValueError("knowledge evolution state digest mismatch")
    return dict(doc)


# All mutations share the same stable lock inode; never unlink lock files.
_LOCK_CONTEXT = threading.local()

@contextmanager
def _state_lock(path):
    p = Path(path).resolve()
    p.parent.mkdir(parents=True, exist_ok=True)
    held = getattr(_LOCK_CONTEXT, "held", None)
    if held is None:
        held = _LOCK_CONTEXT.held = set()
    if p in held:
        yield
        return
    with open(str(p) + ".lock", "a+b") as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        held.add(p)
        try:
            yield
        finally:
            held.remove(p)
            fcntl.flock(lock.fileno(), fcntl.LOCK_UN)


def _serialized(path_parameter):
    def decorate(fn):
        sig = inspect.signature(fn)
        @functools.wraps(fn)
        def wrapped(*args, **kwargs):
            bound = sig.bind(*args, **kwargs)
            bound.apply_defaults()
            path = (bound.arguments["self"].state_path if path_parameter == "self"
                    else bound.arguments[path_parameter])
            if path is None:
                return fn(*args, **kwargs)
            with _state_lock(path):
                return fn(*args, **kwargs)
        return wrapped
    return decorate


def _atomic_write_state(path: str | Path, state: Mapping[str, Any]) -> Mapping[str, Any]:
    p = Path(path).resolve()
    with _state_lock(p):
        previous = _load_state(p)
        if state.get("digest") != previous["digest"]:
            raise ValueError("stale knowledge state: retry complete transaction")
        doc = dict(state)
        doc["schema"] = STATE_SCHEMA
        doc["owner"] = KERNEL_OWNER_ID
        # Preserve superseded objects without changing current-view semantics.
        history = dict(previous.get("superseded_records", {}))
        for section, old_rows in previous.items():
            if not isinstance(old_rows, list):
                continue
            new_rows = doc.get(section, [])
            if not isinstance(new_rows, list):
                raise ValueError(f"invalid ledger section: {section}")
            active = {digest_payload(row) for row in new_rows}
            archived = dict(history.get(section, {}))
            for row in old_rows:
                key = digest_payload(row)
                if key not in active:
                    archived[key] = row
            if archived:
                history[section] = archived
        doc["superseded_records"] = history
        # Normalize exact rational and other schema-supported objects before persistence.
        # The canonical digest of the wire object equals the digest of the typed object.
        doc = normalize_canonical_wire(doc)
        doc["digest"] = stream_digest_payload({k: v for k, v in doc.items() if k != "digest"})
        if doc == previous and p.exists():
            return previous
        del previous
        return _publish_state_document(p, doc)


def _publish_state_document(p: Path, doc: Mapping[str, Any], *, compact: bool = False) -> Mapping[str, Any]:
    """Publish an authenticated document under the existing state lock."""
    if is_indexed_state(p):
        from itertools import chain
        publish_indexed_state(p, chain(canonical_json_chunks(dict(doc)), (b"\n",)))
        return doc
    fd, name = tempfile.mkstemp(prefix=p.name + ".", suffix=".tmp", dir=p.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(doc, stream, ensure_ascii=False, sort_keys=True, indent=None if compact else 2,
                      separators=(",", ":") if compact else None, allow_nan=False)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(name, p)
        directory_fd = os.open(p.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(directory_fd)
        finally:
            os.close(directory_fd)
    finally:
        if os.path.exists(name):
            os.unlink(name)
    return doc


def _append_state(path: str | Path, section: str, row: Mapping[str, Any]) -> Mapping[str, Any]:
    with _state_lock(path):
        state = _load_state(path)
        values = list(state.get(section, ()))
        if dict(row) in values:
            return state
        values.append(dict(row))
        state[section] = values
        return _atomic_write_state(path, state)


def _immutable_freeze(values, key, row, fields):
    matches = [old for old in values if tuple(str(old.get(field)) for field in fields) == key]
    if matches:
        if len(matches) != 1 or matches[0] != row:
            raise ValueError("conflicting frozen record; create a new explicit identity")
        return values
    return [*values, row]


def project_organ_experience_frontier(state: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Stable addresses for all retained experiences. Only a native, frozen
    executable continuation can be scheduled; historical prose is not proof."""
    projected=[]; latest={}
    for row in state.get('research_organ_experiences',()):
        source=row.get('source_receipt',{}); origin=row.get('origin_class','HISTORICAL_ORIGIN_REQUIRES_AUDIT')
        item={'research_address':'ATLAS-ORGAN-EXPERIENCE:'+row['digest'],
              'source_method':row['source_method'],'organ_scope':row['organ_scope'],
              'source_status':row['source_status'],'source_receipt_digest':row['source_receipt_digest'],
              'next_action':row['next_action'],'digest':row['digest'],'origin_class':origin,'native_discovery':False,
              'continuation_status':'OPEN_EXECUTABLE_CONTRACT_REQUIRED' if origin in ('NATIVE_EXECUTION_ONLY_NOT_DISCOVERY','NATIVE_VERIFIED_ONLY') else 'OPEN_PROVENANCE_AUDIT_REQUIRED'}
        d=source.get('exact_derivation',{}); result=d.get('native_result',{})
        trace=d.get('native_derivation_trace',{}); search=result.get('composition_search')
        if (origin=='NATIVE_EXECUTION_ONLY_NOT_DISCOVERY' and row['source_method']=='run_universal_dynamics_research'
                and row.get('source_schema')=='atlas-unified-exact-nonnegative-research/v1' and isinstance(search,Mapping)):
            # Every binding is retained and independently checked against the
            # authenticated original receipt. No new mathematical assumption.
            for obj in (row,source,d,trace,result):
                if obj.get('digest')!=stream_digest_payload({k:v for k,v in obj.items() if k!='digest'}):
                    raise ValueError('stored continuation provenance integrity mismatch')
            spec=trace.get('premises',{}); first=search.get('first_address'); end=search.get('next_address')
            if (row['source_receipt_digest']!=source['digest'] or trace.get('native_receipt_digest')!=result['digest']
                or trace.get('premises_digest')!=digest_payload(spec) or result.get('premises')!=spec
                or source.get('model_digest')!=digest_payload(spec) or not d.get('verification',{}).get('verified')
                or spec.get('kind')!='finite_block_kernel_power' or type(first) is not int or type(end) is not int
                or first!=spec.get('composition_start') or end!=first+spec.get('composition_budget',0)
                or [x.get('address') for x in search.get('rows',())]!=list(range(first,end))
                or search.get('continuation_premises')!={**spec,'composition_start':end}):
                raise ValueError('invalid native ordered-composition continuation')
            key=digest_payload({k:v for k,v in spec.items() if k not in ('composition_start','composition_budget')})
            item.update(continuation_status='READY_NATIVE_ORDERED_COMPOSITION', continuation_question=source['question'],
                continuation_specification={'kind':'exact_nonnegative_optimization','optimization_model':dict(search['continuation_premises'])},
                continuation_model_key=key,next_address=end)
            if key not in latest or end>latest[key]['next_address']:
                latest[key]=item
        projected.append(item)
    for item in projected:
        key=item.get('continuation_model_key')
        if key and item is not latest[key]:
            item['continuation_status']='HISTORICAL_PREFIX_RETAINED'
            item['successor_address']=latest[key]['research_address']
    return projected


def _distinct(values: Iterable[Any]) -> list[str]:
    return sorted({str(x) for x in values if str(x)})


class WorldAttestationOwner:
    owner_id = WORLD_ATTESTATION_OWNER_ID

    def contract(self) -> Mapping[str, Any]:
        payload = {
            "schema": "phi-world-attestation/v1",
            "owner_id": self.owner_id,
            "delegation": {
                "scientific_verification": "SCIENTIFIC-VERIFICATION-CORE/8.0.0",
                "data_ingestion": "SCIENTIFIC-DATA-INGESTION/5.9.0",
            },
            "pipeline": ["sources", "provenance", "claims", "conflicts", "measurements", "domain_axes", "qualification"],
            "rules": {
                "serialized_identifiers_are_not_world_evidence": True,
                "qualification_tier_may_not_be_relabelled_world": True,
                "conflicts_are_preserved_not_silently_resolved": True,
                "internet_used_for_prefreeze_candidate_selection": False,
                "world_ready_requires_existing_world_tier_verification": True,
            },
        }
        return {**payload, "digest": digest_payload(payload)}

    @_serialized('persist_path')
    def attest(
        self,
        *,
        verification_bundles: Sequence[Mapping[str, Any]],
        measurements: Sequence[Mapping[str, Any]] = (),
        qualification_mode: bool = False,
        persist_path: str | Path | None = None,
    ) -> Mapping[str, Any]:
        receipts: list[dict[str, Any]] = []
        claims: list[dict[str, Any]] = []
        all_sources: set[str] = set()
        world_receipt_count = 0
        engine_receipt_count = 0
        rejected_receipt_count = 0
        for i, bundle0 in enumerate(verification_bundles):
            bundle = dict(bundle0)
            receipt = dict(ScientificVerificationCore().verify_bundle(bundle))
            if receipt.get("scientific_candidate_allowed") is True:
                tier = "WORLD"
                world_receipt_count += 1
            elif receipt.get("evidence_ready_for_domain") is True:
                tier = "ENGINE_OR_QUALIFICATION"
                engine_receipt_count += 1
            else:
                tier = "REJECTED"
                rejected_receipt_count += 1
            valid_sources = [sid for sid, row in receipt.get("source_results", {}).items() if row.get("valid") is True]
            all_sources.update(valid_sources)
            environment_id = str(bundle.get("environment_id") or f"VERIFICATION-{i}")
            for key, value in sorted(dict(receipt.get("sanitized_claim_values", {})).items()):
                if value == "INSUFFICIENT":
                    continue
                claims.append({
                    "claim_key": str(key),
                    "claim_value": value,
                    "claim_value_digest": digest_payload(value),
                    "environment_id": environment_id,
                    "source_receipt_ids": valid_sources,
                    "verification_digest": receipt.get("verification_digest"),
                    "attestation_tier": tier,
                })
            receipts.append({
                "environment_id": environment_id,
                "verification_digest": receipt.get("verification_digest"),
                "overall_status": receipt.get("overall_status"),
                "evidence_ready_for_domain": receipt.get("evidence_ready_for_domain"),
                "scientific_candidate_allowed": receipt.get("scientific_candidate_allowed"),
                "world_attestation_ready": receipt.get("world_attestation_ready"),
                "attestation_tier": tier,
                "source_receipt_ids": valid_sources,
            })

        measurement_rows: list[dict[str, Any]] = []
        for m0 in measurements:
            m = dict(m0)
            checks = {
                "MEASUREMENT_ID": bool(str(m.get("measurement_id", "")).strip()),
                "OBSERVABLE_ID": bool(str(m.get("observable_id", "")).strip()),
                "ENVIRONMENT_ID": bool(str(m.get("environment_id", "")).strip()),
                "MEASUREMENT_OWNER": bool(str(m.get("measurement_owner", "")).strip()),
                "PROTOCOL_DIGEST": _sha256_hex(m.get("protocol_digest")),
                "DATA_DIGEST": _sha256_hex(m.get("data_digest")),
                "VALUE_OR_VALUE_DIGEST": m.get("value") is not None or _sha256_hex(m.get("value_digest")),
                "UNCERTAINTY_DECLARED": m.get("uncertainty") is not None,
            }
            measurement_rows.append({**m, "checks": checks, "structurally_valid": all(checks.values())})

        conflicts: list[dict[str, Any]] = []
        by_key: dict[str, list[dict[str, Any]]] = {}
        for row in claims:
            by_key.setdefault(row["claim_key"], []).append(row)
        for key, rows in sorted(by_key.items()):
            values = {}
            for row in rows:
                values.setdefault(row["claim_value_digest"], row["claim_value"])
            if len(values) > 1:
                conflicts.append({
                    "claim_key": key,
                    "status": "UNRESOLVED_ATTESTED_CONFLICT",
                    "claim_value_digests": sorted(values),
                    "environments": _distinct(r["environment_id"] for r in rows),
                    "source_receipt_ids": _distinct(s for r in rows for s in r["source_receipt_ids"]),
                })

        valid_measurement_owners = _distinct(
            r.get("measurement_owner") for r in measurement_rows if r.get("structurally_valid")
        )
        valid_measurement_envs = _distinct(
            r.get("environment_id") for r in measurement_rows if r.get("structurally_valid")
        )
        world_ready = world_receipt_count > 0 and len(all_sources) >= 2
        qualification_ready = bool(
            qualification_mode
            and not world_ready
            and engine_receipt_count >= 2
            and len(all_sources) >= 2
        )
        status = (
            "WORLD_ATTESTATION_READY"
            if world_ready else
            "QUALIFICATION_ATTESTATION_READY_NOT_WORLD"
            if qualification_ready else
            "ENGINE_ATTESTED_WORLD_CLAIM_BLOCKED"
            if engine_receipt_count else
            "WORLD_ATTESTATION_BLOCKED"
        )
        payload = {
            "schema": "phi-world-attestation-snapshot/v1",
            "owner_id": self.owner_id,
            "status": status,
            "world_ready": world_ready,
            "qualification_ready": qualification_ready,
            "qualification_mode": bool(qualification_mode),
            "verification_receipts": receipts,
            "claims": claims,
            "conflicts": conflicts,
            "measurements": measurement_rows,
            "distinct_verified_source_count": len(all_sources),
            "distinct_measurement_owner_count": len(valid_measurement_owners),
            "distinct_measurement_environment_count": len(valid_measurement_envs),
            "world_receipt_count": world_receipt_count,
            "engine_or_qualification_receipt_count": engine_receipt_count,
            "rejected_receipt_count": rejected_receipt_count,
            "claim_boundary": {
                "qualification_fixture_is_world_attestation": False,
                "attestation_is_scientific_promotion": False,
                "conflict_presence_is_resolution": False,
                "internet_used_for_prefreeze_candidate_selection": False,
            },
        }
        payload["digest"] = digest_payload(payload)
        if persist_path is not None:
            _append_state(persist_path, "world_attestations", payload)
        return payload


class AxisLifecycleOwner:
    owner_id = AXIS_LIFECYCLE_OWNER_ID

    def contract(self) -> Mapping[str, Any]:
        payload = {
            "schema": "phi-axis-lifecycle/v1",
            "owner_id": self.owner_id,
            "states": sorted(_ALLOWED_AXIS_STATES),
            "transitions": {k: sorted(v) for k, v in _ALLOWED_AXIS_TRANSITIONS.items()},
            "addressability_rule": "DEPRECATED_REPLACED_AXES_REMAIN_ADDRESSABLE_THROUGH_LEDGER",
            "canonical_rule": "CANONICAL_IS_BEST_QUALIFIED_CURRENT_REPRESENTATION_NOT_ETERNAL_TRUTH",
        }
        return {**payload, "digest": digest_payload(payload)}

    @staticmethod
    def _fq(domain_id: str, axis_id: str) -> str:
        return f"{domain_id}.{axis_id}"

    @_serialized('state_path')
    def commit_research_proposal(
        self,
        proposal: Mapping[str, Any],
        *,
        state_path: str | Path,
        source_owner_id: str,
        evidence_digest: str,
        domain_scope_candidates: Sequence[str] = (),
    ) -> Mapping[str, Any]:
        """Persist a research-local axis proposal without canonical promotion.

        A proposal may be worth preserving before a unique canonical domain,
        measurement protocol, OOD gain or WORLD attestation is available.  This
        ledger closes the historical gap where valid research-local axis births
        could live only inside one regression payload and therefore remain
        invisible to the central knowledge state.
        """
        axis_id = str(proposal.get("axis_id", "")).strip()
        semantic_class = str(proposal.get("semantic_class", "")).strip()
        original_status = str(proposal.get("status", "")).strip()
        if not axis_id or not semantic_class or not original_status:
            raise ValueError("research axis proposal requires axis_id, semantic_class and status")
        if not _sha256_hex(evidence_digest):
            raise ValueError("research axis proposal requires a SHA-256 evidence digest")
        domains = _distinct(str(x) for x in domain_scope_candidates if str(x).strip())
        unknown_domains = [d for d in domains if d not in DOMAIN_REGISTRIES]
        if unknown_domains:
            raise ValueError(f"unknown research axis proposal domain scopes: {unknown_domains}")
        core = {
            "schema": "phi-research-axis-proposal/v1",
            "owner_id": self.owner_id,
            "proposal_id": "AXPROP-" + digest_payload({
                "axis_id": axis_id,
                "semantic_class": semantic_class,
                "source_owner_id": str(source_owner_id),
                "evidence_digest": str(evidence_digest),
            })[:24].upper(),
            "axis_id": axis_id,
            "semantic_class": semantic_class,
            "definition": proposal.get("definition"),
            "reason": str(proposal.get("reason", "")),
            "source_status": original_status,
            "source_owner_id": str(source_owner_id),
            "domain_scope_candidates": domains,
            "canonical_domain_id": None,
            "lifecycle_status": "RESEARCH",
            "evidence_digest": str(evidence_digest),
            "canonical_registry_mutated": False,
            "canonical_promotion_attempted": False,
            "canonical_promotion_block_reason": "REQUIRES_DYNAMIC_AXIS_PROMOTION_GATES_AND_WORLD_ATTESTATION",
            "claim_boundary": {
                "research_proposal_is_canonical_axis": False,
                "research_proposal_is_established_measurand": False,
                "source_local_qualification_is_world_attestation": False,
                "future_promotion_requires_existing_dynamic_axis_owner": True,
            },
        }
        row = {**core, "digest": digest_payload(core)}
        state = _load_state(state_path)
        existing = [r for r in state.get("research_axis_proposals", ()) if str(r.get("proposal_id")) == row["proposal_id"]]
        if existing:
            if existing[-1].get("digest") != row["digest"]:
                raise ValueError("research axis proposal id collision")
            return dict(existing[-1])
        _append_state(state_path, "research_axis_proposals", row)
        return row

    def state_of(self, domain_id: str, axis_id: str, *, state_path: str | Path) -> Mapping[str, Any]:
        fq = self._fq(domain_id, axis_id)
        state = _load_state(state_path)
        rows = [r for r in state.get("axis_lifecycle", ()) if r.get("qualified_axis_id") == fq and r.get("committed") is True]
        if rows:
            row = dict(rows[-1])
            return {"qualified_axis_id": fq, "status": row.get("to_status"), "replacement_axis_id": row.get("replacement_axis_id"), "source": "LIFECYCLE_LEDGER", "transition_digest": row.get("digest")}
        if domain_id in DOMAIN_REGISTRIES and axis_id in DOMAIN_REGISTRIES[domain_id].axes:
            return {"qualified_axis_id": fq, "status": "CANONICAL", "replacement_axis_id": None, "source": "CANONICAL_REGISTRY"}
        return {"qualified_axis_id": fq, "status": "RESEARCH", "replacement_axis_id": None, "source": "UNREGISTERED_RESEARCH_COORDINATE"}

    def propose_transition(
        self,
        *,
        domain_id: str,
        axis_id: str,
        to_status: str,
        evidence: Mapping[str, Any],
        state_path: str | Path,
        replacement_axis_id: str | None = None,
        qualification_mode: bool = False,
    ) -> Mapping[str, Any]:
        to_status = str(to_status).upper()
        if to_status not in _ALLOWED_AXIS_STATES:
            raise ValueError(f"unsupported axis lifecycle state {to_status!r}")
        current = self.state_of(domain_id, axis_id, state_path=state_path)
        from_status = str(current["status"])
        envs = _distinct(evidence.get("environment_ids", ()))
        owners = _distinct(evidence.get("owner_ids", ()))
        digests = _distinct(evidence.get("evidence_digests", ()))
        replacement_exists = True
        if replacement_axis_id:
            if "." not in replacement_axis_id:
                replacement_axis_id = f"{domain_id}.{replacement_axis_id}"
            rd, ra = replacement_axis_id.split(".", 1)
            replacement_exists = rd in DOMAIN_REGISTRIES and ra in DOMAIN_REGISTRIES[rd].axes
        checks = {
            "TRANSITION_ALLOWED": to_status in _ALLOWED_AXIS_TRANSITIONS.get(from_status, set()),
            "EVIDENCE_DIGEST_PRESENT": len(digests) >= 1 and all(_sha256_hex(d) for d in digests),
            "INDEPENDENT_ENVIRONMENTS_FOR_POSTCANONICAL_CHANGE": from_status not in {"CANONICAL", "DEPRECATED"} or len(envs) >= 2,
            "INDEPENDENT_OWNERS_FOR_POSTCANONICAL_CHANGE": from_status not in {"CANONICAL", "DEPRECATED"} or len(owners) >= 2,
            "REPLACEMENT_DECLARED_WHEN_REPLACED": to_status != "REPLACED" or bool(replacement_axis_id),
            "REPLACEMENT_AXIS_EXISTS": to_status != "REPLACED" or replacement_exists,
            "REPLACEMENT_EQUIVALENCE_QUALIFIED": to_status != "REPLACED" or float(evidence.get("equivalence_score", 0.0)) >= 0.95,
            "PROMOTION_RECEIPT_REQUIRED_FOR_CANONICAL": to_status != "CANONICAL" or bool(evidence.get("canonical_promotion_receipt_digest")) or qualification_mode,
        }
        allowed = all(checks.values())
        payload = {
            "schema": "phi-axis-lifecycle-transition/v1",
            "owner_id": self.owner_id,
            "qualified_axis_id": self._fq(domain_id, axis_id),
            "from_status": from_status,
            "to_status": to_status,
            "replacement_axis_id": replacement_axis_id,
            "checks": checks,
            "transition_allowed": allowed,
            "status": "AXIS_LIFECYCLE_TRANSITION_QUALIFIED" if allowed else "AXIS_LIFECYCLE_TRANSITION_BLOCKED",
            "evidence": {
                "environment_ids": envs,
                "owner_ids": owners,
                "evidence_digests": digests,
                "equivalence_score": evidence.get("equivalence_score"),
                "canonical_promotion_receipt_digest": evidence.get("canonical_promotion_receipt_digest"),
            },
            "qualification_mode": bool(qualification_mode),
            "committed": False,
            "claim_boundary": {
                "axis_definition_deleted": False,
                "old_axis_addressability_preserved": True,
                "canonical_status_is_immutable": False,
            },
        }
        payload["digest"] = digest_payload(payload)
        return payload

    @_serialized('state_path')
    def commit_transition(self, receipt: Mapping[str, Any], *, state_path: str | Path) -> Mapping[str, Any]:
        row = dict(receipt)
        expected = digest_payload({k: v for k, v in row.items() if k != "digest"})
        if row.get("digest") != expected:
            raise ValueError("axis lifecycle receipt digest mismatch")
        if row.get("transition_allowed") is not True:
            raise ValueError("blocked axis lifecycle transition cannot be committed")
        if row.get("schema") != "phi-axis-lifecycle-transition/v1" or row.get("owner_id") != self.owner_id:
            raise ValueError("invalid axis lifecycle identity")
        domain_id, axis_id = str(row["qualified_axis_id"]).split(".", 1)
        # Canonical promotion must be executed by the actual promotion owner;
        # this source-only module cannot authenticate a caller-supplied digest.
        if row.get("to_status") == "CANONICAL" or row.get("from_status") in {"CANONICAL", "DEPRECATED"}:
            raise ValueError("canonical lifecycle change requires authoritative promotion-owner execution")
        recomputed = self.propose_transition(domain_id=domain_id, axis_id=axis_id,
            to_status=row["to_status"], evidence=row["evidence"], state_path=state_path,
            replacement_axis_id=row.get("replacement_axis_id"),
            qualification_mode=row.get("qualification_mode") is True)
        if recomputed != row or recomputed.get("transition_allowed") is not True:
            raise ValueError("stale or non-authoritative axis transition")
        committed = dict(row)
        committed["committed"] = True
        committed["status"] = "AXIS_LIFECYCLE_TRANSITION_COMMITTED"
        committed["digest"] = digest_payload({k: v for k, v in committed.items() if k != "digest"})
        _append_state(state_path, "axis_lifecycle", committed)
        return committed

    def resolve_axis(self, qualified_axis_id: str, *, state_path: str | Path) -> Mapping[str, Any]:
        if "." not in qualified_axis_id:
            raise ValueError("qualified axis id must be domain.axis")
        seen: list[str] = []
        current = qualified_axis_id
        while True:
            if current in seen:
                return {"status": "AXIS_REPLACEMENT_CYCLE_BLOCKED", "path": [*seen, current]}
            seen.append(current)
            domain_id, axis_id = current.split(".", 1)
            state = self.state_of(domain_id, axis_id, state_path=state_path)
            replacement = state.get("replacement_axis_id")
            if state.get("status") != "REPLACED" or not replacement:
                return {"status": "AXIS_RESOLUTION_COMPLETE", "input_axis_id": qualified_axis_id, "resolved_axis_id": current, "resolved_status": state.get("status"), "path": seen}
            current = str(replacement)

    def active_view(self, *, state_path: str | Path) -> Mapping[str, Any]:
        rows = []
        for domain_id, registry in sorted(DOMAIN_REGISTRIES.items()):
            for axis_id in sorted(registry.axes):
                state = self.state_of(domain_id, axis_id, state_path=state_path)
                rows.append(state)
        active = [r for r in rows if r.get("status") not in {"DEPRECATED", "REPLACED", "RETIRED"}]
        payload = {
            "schema": "phi-axis-lifecycle-active-view/v1",
            "owner_id": self.owner_id,
            "addressable_axis_count": len(rows),
            "active_axis_count": len(active),
            "inactive_addressable_axis_count": len(rows) - len(active),
            "rows": rows,
            "canonical_registry_mutated": False,
        }
        return {**payload, "digest": digest_payload(payload)}


class CrossDomainBridgeOwner:
    owner_id = CROSS_DOMAIN_BRIDGE_OWNER_ID
    _FIELDS = ("dimension", "measurement_kind", "observable_role", "causal_role", "normalization")
    _WEIGHTS = {"dimension": 0.25, "measurement_kind": 0.20, "observable_role": 0.20, "causal_role": 0.20, "normalization": 0.15}

    def contract(self) -> Mapping[str, Any]:
        payload = {
            "schema": "phi-cross-domain-bridge/v1",
            "owner_id": self.owner_id,
            "bridge_object": ["source_axis", "target_axis", "Preserve", "Lose", "Conditions", "Evidence"],
            "canonical_merge_policy": "BRIDGE_NEVER_MERGES_CANONICAL_AXES",
            "minimum_score": 0.92,
        }
        return {**payload, "digest": digest_payload(payload)}

    @_serialized('persist_path')
    def discover(
        self,
        signatures: Sequence[Mapping[str, Any]],
        *,
        minimum_score: float = 0.92,
        persist_path: str | Path | None = None,
    ) -> Mapping[str, Any]:
        rows = [dict(r) for r in signatures]
        edges: list[dict[str, Any]] = []
        for i, a in enumerate(rows):
            for b in rows[i + 1 :]:
                if a.get("domain_id") == b.get("domain_id"):
                    continue
                preserve = [f for f in self._FIELDS if canonical_json(a.get(f)) == canonical_json(b.get(f)) and a.get(f) is not None]
                lose = [f for f in self._FIELDS if f not in preserve]
                score = sum(self._WEIGHTS[f] for f in preserve)
                evidence = _distinct([*a.get("evidence_digests", ()), *b.get("evidence_digests", ())])
                environments = _distinct([*a.get("environment_ids", ()), *b.get("environment_ids", ())])
                owners = _distinct([*a.get("owner_ids", ()), *b.get("owner_ids", ())])
                if score + 1e-12 < minimum_score or len(evidence) < 2 or len(environments) < 2 or len(owners) < 2:
                    continue
                edge_seed = {
                    "a": f"{a.get('domain_id')}.{a.get('axis_id')}",
                    "b": f"{b.get('domain_id')}.{b.get('axis_id')}",
                    "preserve": preserve,
                    "lose": lose,
                    "score": round(score, 12),
                    "evidence": evidence,
                }
                edge = {
                    "bridge_id": "XDB-" + digest_payload(edge_seed)[:20].upper(),
                    "source_axis_id": edge_seed["a"],
                    "target_axis_id": edge_seed["b"],
                    "score": round(score, 12),
                    "Preserve": preserve,
                    "Lose": lose,
                    "Conditions": {"minimum_score": minimum_score, "independent_environments": environments, "independent_owners": owners},
                    "Evidence": evidence,
                    "status": "BRIDGE_QUALIFIED_NONMERGING",
                    "canonical_axes_merged": False,
                }
                edge["digest"] = digest_payload(edge)
                edges.append(edge)
        edges.sort(key=lambda x: (-float(x["score"]), x["source_axis_id"], x["target_axis_id"]))
        payload = {
            "schema": "phi-cross-domain-bridge-graph/v1",
            "owner_id": self.owner_id,
            "status": "CROSS_DOMAIN_BRIDGE_GRAPH_BUILT",
            "edge_count": len(edges),
            "edges": edges,
            "claim_boundary": {
                "bridge_implies_domain_merge": False,
                "bridge_implies_identity_of_world_entities": False,
                "canonical_axes_mutated": False,
            },
        }
        payload["digest"] = digest_payload(payload)
        if persist_path is not None and edges:
            state = _load_state(persist_path)
            values = list(state.get("cross_domain_bridges", ()))
            known = {digest_payload(edge) for edge in values}
            for edge in edges:
                key = digest_payload(edge)
                if key not in known:
                    values.append(edge)
                    known.add(key)
            state["cross_domain_bridges"] = values
            _atomic_write_state(persist_path, state)
        return payload

    def certify_typed_law_bridge(self, *, source: Mapping[str, Any], target: Mapping[str, Any], mapping: Mapping[str, str], consequence_transfer: bool, independent_oos_validation: bool = False) -> Mapping[str, Any]:
        """Certify a law/chart bridge by the ScienceAtlas evidence ladder.

        Formula/AST similarity is never sufficient.  Role mapping, dimensional or
        explicit functor compatibility, validity overlap and consequence transfer
        are required before a bridge is scientifically typed.
        """
        roles_ok = bool(mapping) and all(str(k) and str(v) for k, v in mapping.items())
        dims_ok = source.get("dimension_signature") == target.get("dimension_signature") or bool(source.get("typed_dimension_functor") and target.get("typed_dimension_functor"))
        validity_ok = bool(set(source.get("validity_tags", ())) & set(target.get("validity_tags", ())))
        operator_ok = source.get("operator_family") == target.get("operator_family") and source.get("operator_family") is not None
        gates = {
            "role_typed_mapping": roles_ok, "dimension_or_typed_functor": dims_ok,
            "validity_overlap": validity_ok, "operator_commutation_proxy": operator_ok,
            "consequence_transfer": bool(consequence_transfer),
        }
        # Caller assertions and family labels are evidence requests, not proofs.
        # Preserve their provenance, but do not award levels 5/6 without execution.
        level = 2 if roles_ok else 1
        status = "MATHEMATICAL_ANALOGY_ONLY"
        payload = {
            "schema": "phi-cross-domain-typed-law-bridge/v2", "owner_id": self.owner_id,
            "status": status, "evidence_level": level, "gates": gates, "mapping": dict(mapping),
            "independent_oos_validation_claimed": bool(independent_oos_validation),
            "proof_obligations": ["EXACT_TYPED_OPERATOR_COMMUTATION", "EXECUTED_CONSEQUENCE_TRANSFER", "INDEPENDENT_VALIDATION"],
            "scientific_promotion_allowed": False,
            "canonical_axes_merged": False,
            "claim_boundary": {"formula_match_is_bridge": False, "ast_match_is_bridge": False, "world_entity_identity_claimed": False},
        }
        return {**payload, "digest": digest_payload(payload)}

    def domain_pair_coverage(self, graph: Mapping[str, Any], *, domain_a: str, domain_b: str, axis_counts: Mapping[str, int]) -> Mapping[str, Any]:
        edges = [e for e in graph.get("edges", ()) if {str(e.get("source_axis_id", "")).split(".", 1)[0], str(e.get("target_axis_id", "")).split(".", 1)[0]} == {domain_a, domain_b}]
        denominator = max(min(int(axis_counts.get(domain_a, 0)), int(axis_counts.get(domain_b, 0))), 1)
        coverage = min(len(edges) / denominator, 1.0)
        return {"domain_a": domain_a, "domain_b": domain_b, "qualified_bridge_count": len(edges), "coverage": coverage, "status": "BRIDGE_COVERAGE_COMPUTED"}


class DomainOntogenesisOwner:
    owner_id = DOMAIN_ONTOGENESIS_OWNER_ID

    def contract(self) -> Mapping[str, Any]:
        payload = {
            "schema": "phi-domain-ontogenesis/v1",
            "owner_id": self.owner_id,
            "transaction": ["proposal", "qualification", "canonical_domain_manifest"],
            "birth_gates": ["internal_phi_scan_frozen", "world_attestation", "nonredundancy", "closure", "owner_coherence", "predictive_gain", "axis_minimum"],
            "restructure": ["split", "merge_as_nondestructive_superdomain"],
            "generic_rules_owner": COMMON_RULES_OWNER,
        }
        return {**payload, "digest": digest_payload(payload)}

    @staticmethod
    def _manifest(domain_id: str, description_ru: str, axes: Sequence[Mapping[str, Any]], domain_role: str, provenance: str) -> Mapping[str, Any]:
        normalized_axes = []
        seen = set()
        for row0 in axes:
            row = dict(row0)
            axis_id = str(row.get("axis_id", "")).strip()
            if not axis_id or axis_id in seen:
                raise ValueError("domain ontogenesis axes require unique nonempty axis_id")
            seen.add(axis_id)
            normalized_axes.append({
                "axis_id": axis_id,
                "description_ru": str(row.get("description_ru") or f"Исследовательская ось {axis_id}"),
                "value_kind": str(row.get("value_kind", "TEXT")),
                "allowed_values": list(row.get("allowed_values", ())),
                "required_for": list(row.get("required_for", ())),
                "forbidden_for": list(row.get("forbidden_for", ())),
                "provenance": str(row.get("provenance") or provenance),
            })
        return {
            "schema": "phi-domain-plugin-manifest/v1",
            "domain_id": domain_id,
            "domain_role": domain_role,
            "description_ru": description_ru,
            "axis_schema_version": "1",
            "common_rules_owner": COMMON_RULES_OWNER,
            "axes": normalized_axes,
            "entity_profiles": [],
            "constraints": [],
            "owner": {},
        }

    @staticmethod
    def _cosine(a: Sequence[float], b: Sequence[float]) -> float:
        if len(a) != len(b) or not a:
            return 0.0
        dot=sum(float(x)*float(y) for x,y in zip(a,b))
        na=math.sqrt(sum(float(x)*float(x) for x in a)); nb=math.sqrt(sum(float(y)*float(y) for y in b))
        return dot/(na*nb) if na>0 and nb>0 else 0.0

    def derive_birth_metrics(self, evidence_rows: Sequence[Mapping[str, Any]]) -> Mapping[str, Any]:
        rows=[dict(r) for r in evidence_rows]
        if len(rows)<2:
            return {"status":"INSUFFICIENT_DOMAIN_EVIDENCE","row_count":len(rows),"metrics_valid":False}
        vectors=[]; existing: dict[str,list[float]]={}; clusters=[]; gains=[]; envs=[]
        for row in rows:
            vec=tuple(float(x) for x in row.get("feature_vector",()))
            if not vec:
                return {"status":"INVALID_DOMAIN_EVIDENCE_FEATURE_VECTOR","metrics_valid":False}
            vectors.append(vec)
            for domain,score in dict(row.get("existing_domain_scores",{})).items(): existing.setdefault(str(domain),[]).append(float(score))
            clusters.append(str(row.get("owner_cluster_id","")))
            gains.append(float(row.get("prospective_predictive_gain",0.0)))
            envs.append(str(row.get("environment_id","")))
        sims=[]
        for i,a in enumerate(vectors):
            for b in vectors[i+1:]: sims.append((self._cosine(a,b)+1.0)/2.0)
        closure=sum(sims)/len(sims) if sims else 0.0
        domain_means={d:sum(v)/len(v) for d,v in existing.items() if v}
        existing_fit=max(domain_means.values(),default=0.0)
        nonempty=[c for c in clusters if c]
        owner_coherence=max((nonempty.count(c) for c in set(nonempty)),default=0)/len(rows)
        predictive_gain=sum(gains)/len(gains)
        payload={
            "status":"DOMAIN_BIRTH_METRICS_DERIVED","metrics_valid":True,"row_count":len(rows),
            "existing_domain_fit_max":existing_fit,"existing_domain_mean_scores":domain_means,
            "closure_score":closure,"owner_coherence_score":owner_coherence,"predictive_gain":predictive_gain,
            "independent_environment_count":len(set(e for e in envs if e)),
            "evidence_digest":digest_payload(rows),
        }
        return {**payload,"digest":digest_payload(payload)}

    def assess_birth(
        self,
        *,
        scan_receipt: Mapping[str, Any],
        attestation: Mapping[str, Any],
        domain_id: str,
        description_ru: str,
        axes: Sequence[Mapping[str, Any]],
        evidence_rows: Sequence[Mapping[str, Any]],
        domain_role: str = "natural_science",
        qualification_mode: bool = False,
    ) -> Mapping[str, Any]:
        domain_id = str(domain_id).strip()
        attestation_ok = attestation.get("world_ready") is True or (qualification_mode and attestation.get("qualification_ready") is True)
        metrics=dict(self.derive_birth_metrics(evidence_rows))
        existing_domain_fit_max=float(metrics.get("existing_domain_fit_max",1.0))
        closure_score=float(metrics.get("closure_score",0.0))
        owner_coherence_score=float(metrics.get("owner_coherence_score",0.0))
        predictive_gain=float(metrics.get("predictive_gain",0.0))
        checks = {
            "DOMAIN_ID_NEW": bool(domain_id) and domain_id not in DOMAIN_REGISTRIES,
            "INTERNAL_PHI_SCAN_FROZEN": bool(scan_receipt.get("digest")) and scan_receipt.get("all_registered_axes_visited") is True,
            "INTERNET_NOT_PREFREEZE_SELECTOR": scan_receipt.get("knowledge_firewall", {}).get("literature_novelty_used_for_source_scoring") in {False, None},
            "ATTESTATION_READY_FOR_MODE": attestation_ok,
            "METRICS_DERIVED_FROM_FROZEN_EVIDENCE": metrics.get("metrics_valid") is True and int(metrics.get("independent_environment_count",0)) >= 2,
            "NONREDUNDANT_WITH_EXISTING_DOMAIN": existing_domain_fit_max < 0.75,
            "INTERNAL_CLOSURE": closure_score >= 0.80,
            "OWNER_COHERENCE": owner_coherence_score >= 0.80,
            "PREDICTIVE_GAIN": predictive_gain > 0.0,
            "MULTIPLE_AXES": len(axes) >= 2,
        }
        warranted = all(checks.values())
        manifest = self._manifest(domain_id, description_ru, axes, domain_role, f"DOMAIN_ONTOGENESIS:{scan_receipt.get('digest')}") if warranted else None
        payload = {
            "schema": "phi-domain-birth-qualification/v1",
            "owner_id": self.owner_id,
            "domain_id": domain_id,
            "status": "NEW_DOMAIN_WARRANTED" if warranted else "NEW_DOMAIN_NOT_WARRANTED",
            "checks": checks,
            "canonical_transaction_allowed": warranted,
            "attestation_tier": "WORLD" if attestation.get("world_ready") else "QUALIFICATION_ONLY" if qualification_mode and attestation.get("qualification_ready") else "NONE",
            "scan_digest": scan_receipt.get("digest"),
            "attestation_digest": attestation.get("digest"),
            "metrics": metrics,
            "manifest": manifest,
            "qualification_mode": bool(qualification_mode),
            "claim_boundary": {
                "one_new_axis_is_new_domain": False,
                "canonical_domain_created_before_qualification": False,
                "qualification_mode_is_world_domain_promotion": False,
            },
        }
        payload["digest"] = digest_payload(payload)
        return payload

    @_serialized('state_path')
    def commit_birth(
        self,
        receipt: Mapping[str, Any],
        *,
        manifest_dir: str | Path,
        state_path: str | Path,
    ) -> Mapping[str, Any]:
        row = dict(receipt)
        expected = digest_payload({k: v for k, v in row.items() if k != "digest"})
        if row.get("digest") != expected:
            raise ValueError("domain birth qualification digest mismatch")
        if row.get("canonical_transaction_allowed") is not True:
            raise ValueError("unqualified domain birth cannot be committed")
        if row.get("attestation_tier") not in {"WORLD", "QUALIFICATION_ONLY"}:
            raise ValueError("domain birth lacks attestation tier")
        if row.get("attestation_tier") == "QUALIFICATION_ONLY" and row.get("qualification_mode") is not True:
            raise ValueError("qualification attestation cannot commit a production domain")
        root = Path(manifest_dir)
        root.mkdir(parents=True, exist_ok=True)
        domain_id = str(row["domain_id"])
        if not domain_id or Path(domain_id).name != domain_id or domain_id in {".", ".."}:
            raise ValueError("invalid domain manifest identity")
        path = root / f"{domain_id}.json"
        if path.exists():
            raise FileExistsError(f"domain manifest already exists: {path.name}")
        manifest = dict(row["manifest"])
        tmp = path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(manifest, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
        os.replace(tmp, path)
        loaded = load_domain_plugin_manifests(root)
        if domain_id not in loaded:
            path.unlink(missing_ok=True)
            raise RuntimeError("domain manifest transaction failed reload validation")
        transaction = {
            "schema": "phi-domain-transaction/v1",
            "owner_id": self.owner_id,
            "transaction_type": "BIRTH",
            "domain_id": domain_id,
            "status": "CANONICAL_DOMAIN_MANIFEST_COMMITTED" if row.get("attestation_tier") == "WORLD" else "QUALIFICATION_SANDBOX_DOMAIN_MANIFEST_COMMITTED",
            "manifest_path": str(path),
            "manifest_digest": digest_payload(manifest),
            "qualification_digest": row.get("digest"),
            "attestation_tier": row.get("attestation_tier"),
            "restart_required_for_global_registry_activation": True,
            "existing_canonical_domains_deleted": False,
        }
        transaction["digest"] = digest_payload(transaction)
        _append_state(state_path, "domain_transactions", transaction)
        return transaction

    def derive_split_metrics(
        self,
        *,
        partition_a: Sequence[str],
        partition_b: Sequence[str],
        affinity_rows: Sequence[Mapping[str, Any]],
    ) -> Mapping[str, Any]:
        a=set(partition_a); b=set(partition_b); rows=[dict(r) for r in affinity_rows]
        within_a=[]; within_b=[]; cross=[]; seen=set()
        for row in rows:
            x=str(row.get("axis_a","")); y=str(row.get("axis_b","")); score=float(row.get("affinity",-1.0))
            if not x or not y or x==y or not (0.0<=score<=1.0): continue
            key=tuple(sorted((x,y))); seen.add(key)
            if x in a and y in a: within_a.append(score)
            elif x in b and y in b: within_b.append(score)
            elif (x in a and y in b) or (x in b and y in a): cross.append(score)
        def mean(v): return sum(v)/len(v) if v else 0.0
        expected_pairs=(len(a)*(len(a)-1)//2)+(len(b)*(len(b)-1)//2)+(len(a)*len(b))
        payload={
            "status":"DOMAIN_SPLIT_METRICS_DERIVED","within_a":mean(within_a),"within_b":mean(within_b),"cross":mean(cross),
            "pair_count":len(seen),"expected_pair_count":expected_pairs,"complete_pair_evidence":len(seen)==expected_pairs,
            "evidence_digest":digest_payload(rows),
        }
        return {**payload,"digest":digest_payload(payload)}

    def assess_split(
        self,
        *,
        parent_domain_id: str,
        partition_a: Sequence[str],
        partition_b: Sequence[str],
        affinity_rows: Sequence[Mapping[str, Any]],
        attestation: Mapping[str, Any],
        qualification_mode: bool = False,
    ) -> Mapping[str, Any]:
        if parent_domain_id not in DOMAIN_REGISTRIES:
            raise KeyError(parent_domain_id)
        current_axes = set(DOMAIN_REGISTRIES[parent_domain_id].axes)
        a, b = set(partition_a), set(partition_b)
        metrics=dict(self.derive_split_metrics(partition_a=partition_a, partition_b=partition_b, affinity_rows=affinity_rows))
        attestation_ok = attestation.get("world_ready") is True or (qualification_mode and attestation.get("qualification_ready") is True)
        checks = {
            "PARTITIONS_DISJOINT": not (a & b),
            "PARTITIONS_COVER_PARENT": a | b == current_axes,
            "NONEMPTY_CHILDREN": bool(a) and bool(b),
            "AFFINITY_METRICS_DERIVED_FROM_COMPLETE_EVIDENCE": metrics.get("complete_pair_evidence") is True,
            "WITHIN_COHERENCE_HIGH": min(float(metrics.get("within_a",0.0)), float(metrics.get("within_b",0.0))) >= 0.80,
            "CROSS_COHERENCE_LOW": float(metrics.get("cross",1.0)) <= 0.50,
            "ATTESTATION_READY": attestation_ok,
        }
        allowed = all(checks.values())
        payload = {
            "schema": "phi-domain-split-qualification/v1",
            "owner_id": self.owner_id,
            "parent_domain_id": parent_domain_id,
            "status": "DOMAIN_SPLIT_WARRANTED" if allowed else "DOMAIN_SPLIT_NOT_WARRANTED",
            "checks": checks,
            "split_allowed": allowed,
            "child_partitions": {"A": sorted(a), "B": sorted(b)},
            "metrics": metrics,
            "attestation_tier": "WORLD" if attestation.get("world_ready") else "QUALIFICATION_ONLY" if qualification_mode and attestation.get("qualification_ready") else "NONE",
            "qualification_mode": bool(qualification_mode),
            "canonical_parent_deleted": False,
        }
        payload["digest"] = digest_payload(payload)
        return payload

    @_serialized('state_path')
    def commit_split(
        self,
        receipt: Mapping[str, Any],
        *,
        manifest_dir: str | Path,
        state_path: str | Path,
        child_domain_ids: Sequence[str] | None = None,
    ) -> Mapping[str, Any]:
        row = dict(receipt)
        expected = digest_payload({k: v for k, v in row.items() if k != "digest"})
        if row.get("digest") != expected or row.get("split_allowed") is not True:
            raise ValueError("unqualified domain split cannot be committed")
        if row.get("attestation_tier") not in {"WORLD", "QUALIFICATION_ONLY"}:
            raise ValueError("domain split lacks attestation tier")
        if row.get("attestation_tier") == "QUALIFICATION_ONLY" and row.get("qualification_mode") is not True:
            raise ValueError("qualification split cannot commit production manifests")
        parent = str(row["parent_domain_id"])
        registry = DOMAIN_REGISTRIES[parent]
        ids = tuple(child_domain_ids or (f"{parent}__part_a", f"{parent}__part_b"))
        if any(not isinstance(x, str) or not x or Path(x).name != x or x in {".", ".."} for x in ids):
            raise ValueError("invalid child domain manifest identity")
        if len(ids) != 2 or ids[0] == ids[1]:
            raise ValueError("split requires two distinct child domain ids")
        root = Path(manifest_dir); root.mkdir(parents=True, exist_ok=True)
        paths=[]
        try:
            for key, child_id in zip(("A", "B"), ids):
                axes=[]
                for axis_id in row["child_partitions"][key]:
                    axis=registry.axes[axis_id]
                    axes.append({
                        "axis_id": axis.axis_id, "description_ru": axis.description_ru,
                        "value_kind": axis.value_kind.value, "allowed_values": list(axis.allowed_values),
                        "required_for": list(axis.required_for), "forbidden_for": list(axis.forbidden_for),
                        "provenance": f"DOMAIN_SPLIT:{parent}:{axis.provenance}",
                    })
                manifest=self._manifest(str(child_id), f"Child domain of {parent} produced by qualified split", axes, registry.domain_role, f"DOMAIN_SPLIT:{row.get('digest')}")
                path=root/f"{child_id}.json"
                if path.exists(): raise FileExistsError(path)
                tmp=path.with_suffix('.json.tmp'); tmp.write_text(json.dumps(manifest, ensure_ascii=False, sort_keys=True, indent=2)+'\n',encoding='utf-8'); os.replace(tmp,path)
                paths.append(path)
            loaded=load_domain_plugin_manifests(root)
            if not all(str(x) in loaded for x in ids): raise RuntimeError("split manifest reload validation failed")
        except Exception:
            for path in paths: path.unlink(missing_ok=True)
            raise
        tx={
            "schema":"phi-domain-transaction/v1","owner_id":self.owner_id,"transaction_type":"SPLIT",
            "parent_domain_id":parent,"child_domain_ids":list(ids),
            "status":"CANONICAL_CHILD_DOMAIN_MANIFESTS_COMMITTED" if row.get("attestation_tier")=="WORLD" else "QUALIFICATION_SANDBOX_CHILD_DOMAINS_COMMITTED",
            "parent_domain_deleted":False,"qualification_digest":row.get("digest"),"attestation_tier":row.get("attestation_tier"),
            "restart_required_for_global_registry_activation":True,
        }
        tx["digest"]=digest_payload(tx); _append_state(state_path,"domain_transactions",tx); return tx

    def derive_merge_predictive_equivalence(self, prediction_rows: Sequence[Mapping[str, Any]]) -> Mapping[str, Any]:
        rows=[dict(r) for r in prediction_rows]; errors=[]; envs=[]
        for row in rows:
            a=[float(x) for x in row.get("domain_a_predictions",())]; b=[float(x) for x in row.get("domain_b_predictions",())]
            if not a or len(a)!=len(b): continue
            rmse=math.sqrt(sum((x-y)**2 for x,y in zip(a,b))/len(a))
            scale=max(math.sqrt(sum(x*x for x in a)/len(a)), math.sqrt(sum(y*y for y in b)/len(b)), 1e-12)
            errors.append(min(rmse/scale,1.0)); envs.append(str(row.get("environment_id","")))
        equivalence=1.0-(sum(errors)/len(errors) if errors else 1.0)
        payload={"status":"DOMAIN_MERGE_PREDICTIVE_EQUIVALENCE_DERIVED","predictive_equivalence":equivalence,"valid_environment_count":len(set(e for e in envs if e)),"evidence_digest":digest_payload(rows)}
        return {**payload,"digest":digest_payload(payload)}

    def assess_merge(
        self,
        *,
        domain_a: str,
        domain_b: str,
        bridge_coverage: float,
        prediction_rows: Sequence[Mapping[str, Any]],
        attestation: Mapping[str, Any],
        qualification_mode: bool = False,
    ) -> Mapping[str, Any]:
        predictive=dict(self.derive_merge_predictive_equivalence(prediction_rows))
        predictive_equivalence=float(predictive.get("predictive_equivalence",0.0))
        attestation_ok = attestation.get("world_ready") is True or (qualification_mode and attestation.get("qualification_ready") is True)
        checks = {
            "DOMAINS_EXIST": domain_a in DOMAIN_REGISTRIES and domain_b in DOMAIN_REGISTRIES and domain_a != domain_b,
            "BRIDGE_COVERAGE_HIGH": float(bridge_coverage) >= 0.90,
            "PREDICTIVE_EQUIVALENCE_DERIVED_IN_MULTIPLE_ENVIRONMENTS": int(predictive.get("valid_environment_count",0)) >= 2,
            "PREDICTIVE_EQUIVALENCE_HIGH": predictive_equivalence >= 0.95,
            "ATTESTATION_READY": attestation_ok,
        }
        allowed = all(checks.values())
        payload = {
            "schema": "phi-domain-merge-qualification/v1",
            "owner_id": self.owner_id,
            "domains": sorted([domain_a, domain_b]),
            "status": "NONDESTRUCTIVE_SUPERDOMAIN_MERGE_WARRANTED" if allowed else "DOMAIN_MERGE_NOT_WARRANTED",
            "checks": checks,
            "merge_allowed": allowed,
            "merge_policy": "CREATE_SUPERDOMAIN_PRESERVE_SOURCE_CANONICALS",
            "predictive_equivalence": predictive,
            "source_domains_deleted": False,
            "attestation_tier": "WORLD" if attestation.get("world_ready") else "QUALIFICATION_ONLY" if qualification_mode and attestation.get("qualification_ready") else "NONE",
            "qualification_mode": bool(qualification_mode),
        }
        payload["digest"] = digest_payload(payload)
        return payload

    @_serialized('state_path')
    def commit_merge(
        self,
        receipt: Mapping[str, Any],
        *,
        merged_domain_id: str,
        manifest_dir: str | Path,
        state_path: str | Path,
    ) -> Mapping[str, Any]:
        row=dict(receipt)
        expected=digest_payload({k:v for k,v in row.items() if k!="digest"})
        if row.get("digest")!=expected or row.get("merge_allowed") is not True:
            raise ValueError("unqualified domain merge cannot be committed")
        if row.get("attestation_tier") not in {"WORLD","QUALIFICATION_ONLY"}:
            raise ValueError("domain merge lacks attestation tier")
        if row.get("attestation_tier")=="QUALIFICATION_ONLY" and row.get("qualification_mode") is not True:
            raise ValueError("qualification merge cannot commit production manifest")
        source_domains=tuple(row["domains"]); merged_domain_id=str(merged_domain_id).strip()
        if Path(merged_domain_id).name != merged_domain_id or merged_domain_id in {".", ".."}:
            raise ValueError("invalid merged domain manifest identity")
        if not merged_domain_id or merged_domain_id in DOMAIN_REGISTRIES: raise ValueError("merged domain id must be new")
        counts={}
        for d in source_domains:
            for axis_id in DOMAIN_REGISTRIES[d].axes: counts[axis_id]=counts.get(axis_id,0)+1
        axes=[]
        for d in source_domains:
            for axis_id,axis in sorted(DOMAIN_REGISTRIES[d].axes.items()):
                out_id=f"{d}__{axis_id}" if counts[axis_id]>1 else axis_id
                axes.append({
                    "axis_id":out_id,"description_ru":axis.description_ru,"value_kind":axis.value_kind.value,
                    "allowed_values":list(axis.allowed_values),"required_for":list(axis.required_for),"forbidden_for":list(axis.forbidden_for),
                    "provenance":f"NONDESTRUCTIVE_DOMAIN_MERGE:{d}.{axis_id}:{axis.provenance}",
                })
        manifest=self._manifest(merged_domain_id, f"Non-destructive superdomain over {', '.join(source_domains)}", axes, "cross_domain_superdomain", f"DOMAIN_MERGE:{row.get('digest')}")
        root=Path(manifest_dir); root.mkdir(parents=True,exist_ok=True); path=root/f"{merged_domain_id}.json"
        if path.exists(): raise FileExistsError(path)
        tmp=path.with_suffix('.json.tmp'); tmp.write_text(json.dumps(manifest,ensure_ascii=False,sort_keys=True,indent=2)+'\n',encoding='utf-8'); os.replace(tmp,path)
        loaded=load_domain_plugin_manifests(root)
        if merged_domain_id not in loaded:
            path.unlink(missing_ok=True); raise RuntimeError("merge manifest reload validation failed")
        tx={
            "schema":"phi-domain-transaction/v1","owner_id":self.owner_id,"transaction_type":"MERGE_SUPERDOMAIN",
            "source_domains":list(source_domains),"merged_domain_id":merged_domain_id,
            "status":"CANONICAL_SUPERDOMAIN_MANIFEST_COMMITTED" if row.get("attestation_tier")=="WORLD" else "QUALIFICATION_SANDBOX_SUPERDOMAIN_COMMITTED",
            "source_domains_deleted":False,"qualification_digest":row.get("digest"),"attestation_tier":row.get("attestation_tier"),
            "restart_required_for_global_registry_activation":True,
        }
        tx["digest"]=digest_payload(tx); _append_state(state_path,"domain_transactions",tx); return tx


class OwnerAxisBindingOwner:
    """Qualify forgotten owner→axis semantics without inventing a new law."""
    owner_id = OWNER_AXIS_BINDING_OWNER_ID
    _INTERNAL_SUPPORT_KINDS = {"SCIENTIFIC_COORDINATE", "FORMULA", "ASSUMPTION", "OBSERVABLE"}

    def contract(self) -> Mapping[str, Any]:
        payload = {
            "schema": "phi-owner-axis-binding/v1", "owner_id": self.owner_id,
            "rules": {
                "same_domain_required": True, "canonical_axis_required": True,
                "current_owner_digest_required": True, "internal_semantic_support_required": True,
                "binding_is_new_law_evidence": False, "binding_is_world_evidence": False,
                "binding_can_create_cross_domain_bridge": False, "unqualified_gap_remains_pending": True,
            },
        }
        return {**payload, "digest": digest_payload(payload)}

    def assess(self, *, owner_id: str, owner_domain_id: str, owner_digest: str, axis_id: str,
               support_rows: Sequence[Mapping[str, Any]]) -> Mapping[str, Any]:
        owner_id=str(owner_id).strip(); owner_domain_id=str(owner_domain_id).strip(); axis_id=str(axis_id).strip()
        fq = axis_id if "." in axis_id else (f"{owner_domain_id}.{axis_id}" if owner_domain_id and axis_id else axis_id)
        axis_domain, local_axis = fq.split(".",1) if "." in fq else ("","")
        registry=DOMAIN_REGISTRIES.get(owner_domain_id)
        rows=[dict(r) for r in support_rows if isinstance(r, Mapping)]
        internal=[r for r in rows if str(r.get("support_kind","")) in self._INTERNAL_SUPPORT_KINDS and bool(str(r.get("evidence","")).strip())]
        checks={
            "OWNER_ID":bool(owner_id), "OWNER_DOMAIN":owner_domain_id in DOMAIN_REGISTRIES,
            "OWNER_DIGEST":_sha256_hex(owner_digest), "SAME_DOMAIN":bool(axis_domain and axis_domain==owner_domain_id),
            "CANONICAL_AXIS":bool(registry and local_axis in registry.axes), "INTERNAL_SEMANTIC_SUPPORT":bool(internal),
        }
        qualified=all(checks.values())
        payload={
            "schema":"phi-owner-axis-binding-receipt/v1", "owner":self.owner_id, "owner_id":owner_id,
            "owner_domain_id":owner_domain_id, "owner_digest":str(owner_digest), "axis_id":fq,
            "support_rows":rows, "checks":checks,
            "status":"OWNER_AXIS_BINDING_QUALIFIED" if qualified else "OWNER_AXIS_BINDING_PENDING",
            "claim_boundary":{"new_law_established":False,"world_measurement_established":False,"novelty_established":False,"cross_domain_bridge_created":False},
        }
        return {**payload,"digest":digest_payload(payload)}

    @_serialized('persist_path')
    def commit(self, receipt: Mapping[str, Any], *, persist_path: str | Path) -> Mapping[str, Any]:
        row=dict(receipt)
        if row.get("status") != "OWNER_AXIS_BINDING_QUALIFIED": raise ValueError("only qualified owner-axis bindings may be committed")
        if row.get("digest") != digest_payload({k:v for k,v in row.items() if k!="digest"}): raise ValueError("owner-axis binding receipt digest mismatch")
        state=_load_state(persist_path); values=list(state.get("owner_axis_bindings",()))
        key=(str(row.get("owner_id")),str(row.get("axis_id"))); replaced=False
        for i,old in enumerate(values):
            if (str(old.get("owner_id")),str(old.get("axis_id")))==key: values[i]=row; replaced=True; break
        if not replaced: values.append(row)
        state["owner_axis_bindings"]=sorted(values,key=lambda r:(str(r.get("owner_id")),str(r.get("axis_id"))))
        return _atomic_write_state(persist_path,state)


class CandidateWorldBindingOwner:
    """Bind a frozen candidate/hypothesis to a real ExperimentDataIR without promoting it.

    Binding is exact and fail-closed.  Canonical axes are instantiated only by
    source owners whose frozen scientific_coordinate contains that axis; dataset
    compatibility comes from exact provenance source-family identifiers; measurable
    overlap comes from exact canonical quantity_id values.  No fuzzy label matching
    is used and a successful data binding is not U5/world scientific evidence.
    """
    owner_id = CANDIDATE_WORLD_BINDING_OWNER_ID
    _NONDISCRIMINATING_QUANTITIES = {"QTY-DIMENSIONLESS"}

    def contract(self) -> Mapping[str, Any]:
        payload = {
            "schema": "phi-candidate-world-binding/v2",
            "owner_id": self.owner_id,
            "rules": {
                "candidate_and_hypothesis_digest_required": True,
                "experiment_data_ir_digest_required": True,
                "exact_axis_owner_coordinate_required": True,
                "exact_source_family_overlap_required": True,
                "exact_quantity_id_overlap_required": True,
                "fuzzy_text_matching_allowed": False,
                "response_projection_must_be_declared_by_experiment_data_ir": True,
                "response_projection_must_be_frozen_before_execution": True,
                "derived_response_execution_remains_in_domain_owner": True,
                "candidate_prediction_required_before_scientific_discrimination": True,
                "manual_prediction_lowering_must_be_digest_frozen_before_heldout_reveal": True,
                "manual_one_off_lowering_is_not_automatic_class_lowering": True,
                "heldout_refit_for_manual_prediction_example_allowed": False,
                "distinct_retry_lowering_for_same_candidate_requires_multiplicity_alpha_ledger": True,
                "retry_until_lucky_without_alpha_spending_allowed": False,
                "data_binding_is_world_measurement": False,
                "data_binding_is_u5_pass": False,
                "data_binding_is_new_law_evidence": False,
            },
        }
        return {**payload, "digest": digest_payload(payload)}

    @staticmethod
    def _valid_candidate(row: Mapping[str, Any]) -> bool:
        embedded = str(row.get("record_digest", ""))
        return _sha256_hex(embedded) and embedded == digest_payload({k: v for k, v in row.items() if k != "record_digest"})

    @staticmethod
    def _valid_hypothesis(row: Mapping[str, Any]) -> bool:
        embedded = str(row.get("digest", ""))
        return _sha256_hex(embedded) and embedded == digest_payload({k: v for k, v in row.items() if k != "digest"})

    @staticmethod
    def _valid_ir(row: Mapping[str, Any]) -> bool:
        embedded = str(row.get("digest", ""))
        return _sha256_hex(embedded) and embedded == digest_payload({k: v for k, v in row.items() if k != "digest"})

    def assess(
        self, *, root: str | Path, candidate: Mapping[str, Any], hypothesis: Mapping[str, Any],
        experiment_data_ir: Mapping[str, Any], runtime: Any | None = None,
    ) -> Mapping[str, Any]:
        from source.organs.foundation.runtime import LawSpaceRuntime

        c = dict(candidate); h = dict(hypothesis); ir = dict(experiment_data_ir)
        candidate_id = str(c.get("candidate_id", "")); dataset_id = str(ir.get("dataset_id", ""))
        checks = {
            "CANDIDATE_DIGEST": self._valid_candidate(c),
            "HYPOTHESIS_DIGEST": self._valid_hypothesis(h),
            "CANDIDATE_HYPOTHESIS_ID_MATCH": candidate_id != "" and candidate_id == str(h.get("candidate_id", "")),
            "EXPERIMENT_DATA_IR_DIGEST": self._valid_ir(ir),
            "EXPERIMENT_DATA_IR_READY": str(ir.get("status", "")) == "PASS_EXPERIMENT_DATA_IR",
            "FIELD_LEVEL_OBSERVABLE_CATALOG": str(ir.get("measurement_projection_status", "")) == "PASS_FIELD_LEVEL_OBSERVABLE_CATALOG",
        }
        axis_ids = tuple(str(x) for x in (c.get("payload", {}) or {}).get("axis_ids", ()))
        source_owner_ids = tuple(str(x) for x in c.get("source_owner_ids", ()))
        dataset_source_families = set(str(x) for x in ir.get("source_family_ids", ()))
        dataset_observables = [dict(x) for x in ir.get("observable_catalog", ()) if isinstance(x, Mapping) and x.get("available") is True]
        dataset_quantity_ids = {str(x.get("quantity_id")) for x in dataset_observables if str(x.get("quantity_id", ""))}

        runtime = runtime if runtime is not None else LawSpaceRuntime(root)
        owner_rows: dict[str, Mapping[str, Any]] = {}
        for owner_id in source_owner_ids:
            passport = runtime.catalog.passports.get(owner_id)
            if passport is None:
                continue
            provenance = dict(passport.provenance or {})
            families = {str(x) for x in provenance.get("primary_source_ids", ())}
            quantity_ids = {str(sym.quantity_id) for sym in passport.symbols if getattr(sym, "quantity_id", None)}
            owner_rows[owner_id] = {
                "domain_id": passport.domain_id,
                "passport_digest": passport.digest,
                "scientific_coordinate": dict(passport.scientific_coordinate),
                "primary_source_ids": tuple(sorted(families)),
                "dataset_source_family_overlap": tuple(sorted(families & dataset_source_families)),
                "quantity_ids": tuple(sorted(quantity_ids)),
                "dataset_quantity_overlap": tuple(sorted((quantity_ids & dataset_quantity_ids) - self._NONDISCRIMINATING_QUANTITIES)),
            }

        axis_bindings: list[Mapping[str, Any]] = []
        uncovered_axes: list[str] = []
        for axis_id in axis_ids:
            if "." not in axis_id:
                uncovered_axes.append(axis_id); continue
            domain_id, local_axis = axis_id.split(".", 1)
            providers = []
            for owner_id, row in owner_rows.items():
                coord = dict(row.get("scientific_coordinate", {}))
                if row.get("domain_id") != domain_id or local_axis not in coord or coord.get(local_axis) in (None, "", (), [], {}):
                    continue
                providers.append({
                    "owner_id": owner_id,
                    "axis_id": axis_id,
                    "axis_value": coord.get(local_axis),
                    "passport_digest": row.get("passport_digest"),
                    "primary_source_ids": row.get("primary_source_ids"),
                    "dataset_source_family_overlap": row.get("dataset_source_family_overlap"),
                    "dataset_quantity_overlap": row.get("dataset_quantity_overlap"),
                    "dataset_compatible": bool(row.get("dataset_source_family_overlap")),
                })
            compatible = [row for row in providers if row.get("dataset_compatible") is True]
            if compatible:
                chosen = sorted(compatible, key=lambda row: (str(row.get("owner_id")), str(row.get("axis_value"))))[0]
                axis_bindings.append(chosen)
            else:
                uncovered_axes.append(axis_id)

        compatible_owners = [
            (owner_id, row) for owner_id, row in owner_rows.items()
            if row.get("dataset_source_family_overlap")
        ]
        shared_quantity_ids = sorted({
            q for _, row in compatible_owners for q in row.get("dataset_quantity_overlap", ())
        })
        quantity_bindings = []
        for quantity_id in shared_quantity_ids:
            owner_ids = sorted(owner_id for owner_id, row in compatible_owners if quantity_id in row.get("dataset_quantity_overlap", ()))
            observable_ids = sorted(str(row.get("observable_id")) for row in dataset_observables if row.get("quantity_id") == quantity_id)
            quantity_bindings.append({"quantity_id": quantity_id, "source_owner_ids": owner_ids, "observable_ids": observable_ids})

        checks.update({
            "ALL_CANDIDATE_AXES_INSTANTIATED_BY_DATASET_COMPATIBLE_OWNERS": bool(axis_ids) and not uncovered_axes,
            "SOURCE_FAMILY_OVERLAP": bool(compatible_owners),
            "MEASURABLE_QUANTITY_OVERLAP": bool(shared_quantity_ids),
            "MEASUREMENT_PROTOCOL_FROZEN": bool(str((h.get("measurement_contract", {}) or {}).get("protocol", "")).strip()),
        })
        response_projection_options = []
        compatible_owner_ids = {owner_id for owner_id, _ in compatible_owners}
        for projection0 in ir.get("response_projection_catalog", ()):
            if not isinstance(projection0, Mapping):
                continue
            projection = dict(projection0)
            required_inputs = {str(x) for x in projection.get("required_input_quantity_ids", ())}
            source_owner_id = str(projection.get("source_owner_id", ""))
            if source_owner_id not in compatible_owner_ids:
                continue
            if not required_inputs.issubset(dataset_quantity_ids):
                continue
            if projection.get("input_quantities_available") is not True:
                continue
            response_projection_options.append(projection)
        response_projection_options.sort(key=lambda row: str(row.get("response_projection_id", "")))
        checks["RESPONSE_PROJECTION_OPTION_AVAILABLE"] = bool(response_projection_options)
        # Binding alone never makes the experiment executable.  A separate
        # digest-bound precommit must select one declared response projection
        # before the derived response is evaluated by the domain owner.
        experiment_executable = False
        checks["FROZEN_RESPONSE_OBSERVABLE_PROJECTED"] = False

        structural = all(checks[k] for k in (
            "CANDIDATE_DIGEST", "HYPOTHESIS_DIGEST", "CANDIDATE_HYPOTHESIS_ID_MATCH",
            "EXPERIMENT_DATA_IR_DIGEST", "EXPERIMENT_DATA_IR_READY", "FIELD_LEVEL_OBSERVABLE_CATALOG",
        ))
        data_compatible = structural and checks["ALL_CANDIDATE_AXES_INSTANTIATED_BY_DATASET_COMPATIBLE_OWNERS"] and checks["SOURCE_FAMILY_OVERLAP"] and checks["MEASURABLE_QUANTITY_OVERLAP"] and checks["MEASUREMENT_PROTOCOL_FROZEN"]
        if not structural:
            status = "CANDIDATE_WORLD_BINDING_BLOCKED_INTEGRITY_OR_IR"
        elif not checks["SOURCE_FAMILY_OVERLAP"]:
            status = "CANDIDATE_WORLD_BINDING_BLOCKED_DATASET_SOURCE_FAMILY_MISMATCH"
        elif not checks["ALL_CANDIDATE_AXES_INSTANTIATED_BY_DATASET_COMPATIBLE_OWNERS"]:
            status = "CANDIDATE_WORLD_BINDING_BLOCKED_AXIS_CONTEXT_COVERAGE_GAP"
        elif not checks["MEASURABLE_QUANTITY_OVERLAP"]:
            status = "CANDIDATE_WORLD_BINDING_BLOCKED_MEASURABLE_QUANTITY_GAP"
        elif not checks["MEASUREMENT_PROTOCOL_FROZEN"]:
            status = "CANDIDATE_WORLD_BINDING_BLOCKED_MEASUREMENT_PROTOCOL_GAP"
        elif response_projection_options:
            status = "DATASET_BINDING_QUALIFIED_RESPONSE_PROJECTION_AVAILABLE"
        else:
            status = "DATASET_BINDING_QUALIFIED_EXPERIMENT_RESPONSE_PROJECTION_PENDING"

        payload = {
            "schema": "phi-candidate-world-binding-receipt/v2",
            "owner": self.owner_id,
            "candidate_id": candidate_id,
            "candidate_record_digest": c.get("record_digest"),
            "hypothesis_digest": h.get("digest"),
            "dataset_id": dataset_id,
            "experiment_data_ir_digest": ir.get("digest"),
            "dataset_domain": ir.get("domain"),
            "dataset_source_family_ids": tuple(sorted(dataset_source_families)),
            "axis_bindings": axis_bindings,
            "uncovered_axis_ids": tuple(sorted(uncovered_axes)),
            "quantity_bindings": quantity_bindings,
            "response_projection_options": response_projection_options,
            "checks": checks,
            "data_binding_qualified": bool(data_compatible),
            "experiment_executable": bool(experiment_executable),
            "status": status,
            "claim_boundary": {
                "world_measurement_established": False,
                "u5_passed": False,
                "new_law_established": False,
                "dataset_compatibility_is_hypothesis_confirmation": False,
                "published_dataset_parameter_is_new_measurement_result": False,
            },
        }
        return {**payload, "digest": digest_payload(payload)}

    @staticmethod
    def _valid_receipt(row: Mapping[str, Any]) -> bool:
        embedded = str(row.get("digest", ""))
        return _sha256_hex(embedded) and embedded == digest_payload({k: v for k, v in row.items() if k != "digest"})

    def freeze_response_projection(
        self, *, candidate: Mapping[str, Any], hypothesis: Mapping[str, Any],
        experiment_data_ir: Mapping[str, Any], binding_receipt: Mapping[str, Any],
        response_projection_id: str,
    ) -> Mapping[str, Any]:
        """Pre-freeze one exact derived response before executing the domain owner."""
        c = dict(candidate); h = dict(hypothesis); ir = dict(experiment_data_ir); binding = dict(binding_receipt)
        projection_id = str(response_projection_id).strip()
        options = [dict(row) for row in ir.get("response_projection_catalog", ()) if isinstance(row, Mapping)]
        projection = next((row for row in options if str(row.get("response_projection_id", "")) == projection_id), None)
        axis_owner_ids = {str(row.get("owner_id", "")) for row in binding.get("axis_bindings", ()) if isinstance(row, Mapping)}
        available_observables = [dict(row) for row in ir.get("observable_catalog", ()) if isinstance(row, Mapping) and row.get("available") is True]
        required_inputs = {str(x) for x in (projection or {}).get("required_input_quantity_ids", ())}
        input_rows = [row for row in available_observables if str(row.get("quantity_id", "")) in required_inputs]
        input_quantities = {str(row.get("quantity_id", "")) for row in input_rows}
        checks = {
            "CANDIDATE_DIGEST": self._valid_candidate(c),
            "HYPOTHESIS_DIGEST": self._valid_hypothesis(h),
            "EXPERIMENT_DATA_IR_DIGEST": self._valid_ir(ir),
            "BINDING_RECEIPT_DIGEST": self._valid_receipt(binding),
            "BINDING_QUALIFIED": binding.get("data_binding_qualified") is True,
            "CANDIDATE_CHAIN_MATCH": str(c.get("candidate_id", "")) == str(h.get("candidate_id", "")) == str(binding.get("candidate_id", "")),
            "HYPOTHESIS_CHAIN_MATCH": str(binding.get("hypothesis_digest", "")) == str(h.get("digest", "")),
            "IR_CHAIN_MATCH": str(binding.get("experiment_data_ir_digest", "")) == str(ir.get("digest", "")),
            "RESPONSE_PROJECTION_DECLARED": projection is not None,
            "PROJECTION_SOURCE_OWNER_BINDS_CANDIDATE_AXES": bool(projection) and str(projection.get("source_owner_id", "")) in axis_owner_ids,
            "REQUIRED_INPUT_QUANTITIES_AVAILABLE": bool(projection) and required_inputs == input_quantities,
            "PROJECTION_DESCRIPTOR_DIGEST_VALID": bool(projection) and str(projection.get("descriptor_digest", "")) == digest_payload({k: v for k, v in projection.items() if k not in {"descriptor_digest", "input_quantities_available"}}),
            "MEASUREMENT_PROTOCOL_FROZEN": bool(str((h.get("measurement_contract", {}) or {}).get("protocol", "")).strip()),
            "NO_RESPONSE_VALUE_OBSERVED_AT_FREEZE": bool(projection) and "response_value" not in projection,
        }
        qualified = all(checks.values())
        input_observable_ids = tuple(sorted(str(row.get("observable_id")) for row in input_rows))
        input_value_digests = {str(row.get("observable_id")): str(row.get("value_digest")) for row in input_rows}
        contract = {
            "schema": "phi-executable-measurement-contract/v1",
            "candidate_id": str(c.get("candidate_id", "")),
            "candidate_record_digest": c.get("record_digest"),
            "hypothesis_digest": h.get("digest"),
            "binding_receipt_digest": binding.get("digest"),
            "dataset_id": ir.get("dataset_id"),
            "experiment_data_ir_digest": ir.get("digest"),
            "response_projection_id": projection_id,
            "response_projection_descriptor_digest": (projection or {}).get("descriptor_digest"),
            "source_owner_id": (projection or {}).get("source_owner_id"),
            "execution_owner_id": (projection or {}).get("execution_owner_id"),
            "execution_operation": (projection or {}).get("execution_operation"),
            "response_quantity_id": (projection or {}).get("response_quantity_id"),
            "response_key": (projection or {}).get("response_key"),
            "input_observable_ids": input_observable_ids,
            "input_observable_value_digests": input_value_digests,
            "protocol": (h.get("measurement_contract", {}) or {}).get("protocol"),
            "required_controls": list((h.get("measurement_contract", {}) or {}).get("required_controls", ())),
            "freeze_before_execution": True,
        }
        contract["digest"] = digest_payload(contract)
        payload = {
            "schema": "phi-candidate-response-projection-receipt/v1",
            "owner": self.owner_id,
            "candidate_id": str(c.get("candidate_id", "")),
            "dataset_id": str(ir.get("dataset_id", "")),
            "response_projection_id": projection_id,
            "candidate_record_digest": c.get("record_digest"),
            "hypothesis_digest": h.get("digest"),
            "binding_receipt_digest": binding.get("digest"),
            "experiment_data_ir_digest": ir.get("digest"),
            "projection_descriptor": projection or {},
            "measurement_contract": contract,
            "checks": checks,
            "measurement_executable": bool(qualified),
            "scientific_discrimination_executable": False,
            "candidate_prediction_status": "PENDING_MECHANISM_TO_FORWARD_MODEL_LOWERING",
            "observed_response_value": None,
            "status": "FROZEN_EXECUTABLE_MEASUREMENT_CONTRACT_CANDIDATE_PREDICTION_PENDING" if qualified else "CANDIDATE_RESPONSE_PROJECTION_BLOCKED",
            "claim_boundary": {
                "response_selected_before_execution": bool(qualified),
                "derived_response_already_observed": False,
                "candidate_specific_prediction_established": False,
                "world_attestation_established": False,
                "u5_passed": False,
                "new_law_established": False,
            },
        }
        return {**payload, "digest": digest_payload(payload)}

    def execute_frozen_measurement(self, *, root: str | Path, projection_receipt: Mapping[str, Any]) -> Mapping[str, Any]:
        """Execute only a previously frozen measurement contract in its domain owner."""
        frozen = dict(projection_receipt)
        checks = {
            "COMMITTED_FREEZE": frozen in _load_state(_default_state_path(root)).get("candidate_response_projections", ()),
            "PROJECTION_RECEIPT_DIGEST": self._valid_receipt(frozen),
            "PROJECTION_FROZEN": frozen.get("status") == "FROZEN_EXECUTABLE_MEASUREMENT_CONTRACT_CANDIDATE_PREDICTION_PENDING",
            "MEASUREMENT_EXECUTABLE": frozen.get("measurement_executable") is True,
            "NO_RESPONSE_VALUE_IN_PRECOMMIT": frozen.get("observed_response_value") is None,
        }
        contract = dict(frozen.get("measurement_contract", {}) or {})
        embedded_contract_digest = str(contract.get("digest", ""))
        checks["MEASUREMENT_CONTRACT_DIGEST"] = _sha256_hex(embedded_contract_digest) and embedded_contract_digest == digest_payload({k: v for k, v in contract.items() if k != "digest"})
        from source.organs.observations.scientific_data_ingestion import ScientificDataIngestionOwner
        ir = ScientificDataIngestionOwner(root).to_experiment_data_ir(str(contract.get("dataset_id", "")))
        checks["CURRENT_IR_MATCHES_FREEZE"] = str(ir.get("digest", "")) == str(contract.get("experiment_data_ir_digest", ""))
        if not all(checks.values()):
            payload = {
                "schema": "phi-candidate-measurement-execution-receipt/v1", "owner": self.owner_id,
                "candidate_id": frozen.get("candidate_id"), "dataset_id": frozen.get("dataset_id"),
                "response_projection_id": frozen.get("response_projection_id"), "projection_receipt_digest": frozen.get("digest"),
                "checks": checks, "measurement_executed": False, "status": "CANDIDATE_MEASUREMENT_EXECUTION_BLOCKED_PRECOMMIT_OR_IR_MISMATCH",
                "claim_boundary": {"world_attestation_established": False, "u5_passed": False, "new_law_established": False},
            }
            return {**payload, "digest": digest_payload(payload)}

        executor = (str(contract.get("execution_owner_id", "")), str(contract.get("execution_operation", "")))
        if executor == ("DAYA-BAY-FULL-LIKELIHOOD", "FIT_PUBLIC_DATA_PROFILE"):
            from source.organs.adapters.dayabay_full_likelihood import DayaBayFullLikelihoodOwner
            execution = dict(DayaBayFullLikelihoodOwner(root).fit_public_data_profile())
        else:
            payload = {
                "schema": "phi-candidate-measurement-execution-receipt/v1", "owner": self.owner_id,
                "candidate_id": frozen.get("candidate_id"), "dataset_id": frozen.get("dataset_id"),
                "response_projection_id": frozen.get("response_projection_id"), "projection_receipt_digest": frozen.get("digest"),
                "checks": {**checks, "EXECUTION_ADAPTER_SUPPORTED": False}, "measurement_executed": False,
                "status": "CANDIDATE_MEASUREMENT_EXECUTION_BLOCKED_UNSUPPORTED_DOMAIN_EXECUTOR",
                "claim_boundary": {"world_attestation_established": False, "u5_passed": False, "new_law_established": False},
            }
            return {**payload, "digest": digest_payload(payload)}

        response_key = str(contract.get("response_key", ""))
        value = execution.get(response_key)
        executable_status = str(execution.get("status", "")).startswith("PASS_") and isinstance(value, (int, float)) and math.isfinite(float(value))
        response = {
            "response_quantity_id": contract.get("response_quantity_id"),
            "response_key": response_key,
            "value": float(value) if executable_status else None,
            "unit": "1" if str(contract.get("response_quantity_id", "")) == "QTY-CHI-SQUARED" else "OWNER_DECLARED",
            "execution_owner_id": contract.get("execution_owner_id"),
            "execution_owner_result_digest": execution.get("digest"),
            "auxiliary": {k: execution.get(k) for k in ("ndf", "reduced_chi2") if k in execution},
        }
        response["value_digest"] = digest_payload(response)
        payload = {
            "schema": "phi-candidate-measurement-execution-receipt/v1",
            "owner": self.owner_id,
            "candidate_id": frozen.get("candidate_id"),
            "dataset_id": frozen.get("dataset_id"),
            "response_projection_id": frozen.get("response_projection_id"),
            "projection_receipt_digest": frozen.get("digest"),
            "measurement_contract_digest": contract.get("digest"),
            "experiment_data_ir_digest": ir.get("digest"),
            "checks": {**checks, "DOMAIN_OWNER_EXECUTION_PASS": executable_status},
            "response": response,
            "measurement_executed": bool(executable_status),
            "candidate_specific_prediction_used": False,
            "scientific_discrimination_executed": False,
            "status": "PASS_EXECUTABLE_MEASUREMENT_RESPONSE_ACQUIRED_CANDIDATE_DISCRIMINATION_PENDING" if executable_status else "CANDIDATE_MEASUREMENT_EXECUTION_BLOCKED_DOMAIN_OWNER",
            "claim_boundary": {
                "public_world_data_consumed": bool(executable_status),
                "retrospective_public_data_reanalysis": True,
                "candidate_specific_prediction_established": False,
                "world_attestation_established": False,
                "u5_passed": False,
                "new_law_established": False,
            },
        }
        return {**payload, "digest": digest_payload(payload)}

    def freeze_manual_prediction_lowering(
        self, *, root: str | Path, candidate: Mapping[str, Any], hypothesis: Mapping[str, Any],
        binding_receipt: Mapping[str, Any], response_projection_receipt: Mapping[str, Any],
        lowering_contract: Mapping[str, Any],
    ) -> Mapping[str, Any]:
        """Freeze one explicit candidate→ŷ mapping; do not generalize it to the class."""
        c = dict(candidate); h = dict(hypothesis); binding = dict(binding_receipt)
        projection = dict(response_projection_receipt); contract = dict(lowering_contract)
        existing_state = _load_state(_default_state_path(root))
        existing_lowerings = [
            dict(row) for row in existing_state.get("candidate_prediction_lowerings", ())
            if str(row.get("candidate_id", "")) == str(c.get("candidate_id", ""))
        ]
        same_contract_replay = any(str(row.get("lowering_contract_digest", "")) == str(contract.get("digest", "")) for row in existing_lowerings)
        distinct_retry = bool(existing_lowerings) and not same_contract_replay
        multiplicity = dict(contract.get("multiplicity_control", {}) or {})
        prior_debits = [float(x) for x in multiplicity.get("prior_attempt_alpha_debits", ()) if isinstance(x, (int, float))]
        family_alpha = float(multiplicity.get("family_alpha_budget", 0.0) or 0.0)
        allocated_alpha = float(multiplicity.get("allocated_alpha_this_attempt", 0.0) or 0.0)
        expected_attempt_index = len(existing_lowerings) + 1
        retry_alpha_ok = (
            not distinct_retry
            or (
                str(multiplicity.get("family_id", "")).strip() != ""
                and int(multiplicity.get("attempt_index", 0) or 0) == expected_attempt_index
                and len(prior_debits) == len(existing_lowerings)
                and all(x > 0.0 for x in prior_debits)
                and 0.0 < family_alpha <= 1.0
                and 0.0 < allocated_alpha <= family_alpha
                and sum(prior_debits) + allocated_alpha <= family_alpha + 1e-15
                and str(multiplicity.get("allocation_rule", "")).strip() != ""
            )
        )
        checks = {
            "CANDIDATE_DIGEST": self._valid_candidate(c),
            "HYPOTHESIS_DIGEST": self._valid_hypothesis(h),
            "BINDING_RECEIPT_DIGEST": self._valid_receipt(binding),
            "RESPONSE_PROJECTION_RECEIPT_DIGEST": self._valid_receipt(projection),
            "LOWERING_CONTRACT_DIGEST": self._valid_receipt(contract),
            "CHAIN_CANDIDATE_MATCH": str(c.get("candidate_id", "")) == str(h.get("candidate_id", "")) == str(binding.get("candidate_id", "")) == str(projection.get("candidate_id", "")) == str(contract.get("candidate_id", "")),
            "CHAIN_HYPOTHESIS_MATCH": str(h.get("digest", "")) == str(binding.get("hypothesis_digest", "")) == str(projection.get("hypothesis_digest", "")) == str(contract.get("hypothesis_digest", "")),
            "CHAIN_BINDING_MATCH": str(binding.get("digest", "")) == str(projection.get("binding_receipt_digest", "")) == str(contract.get("binding_receipt_digest", "")),
            "CHAIN_PROJECTION_MATCH": str(projection.get("digest", "")) == str(contract.get("response_projection_receipt_digest", "")),
            "DATA_BINDING_QUALIFIED": binding.get("data_binding_qualified") is True,
            "RESPONSE_PROJECTION_FROZEN": projection.get("status") == "FROZEN_EXECUTABLE_MEASUREMENT_CONTRACT_CANDIDATE_PREDICTION_PENDING",
            "ONE_OFF_MANUAL_MODE": contract.get("scope") == "ONE_CANDIDATE_ONE_MANUAL_LOWERING_NOT_GENERALIZED",
            "NO_HELDOUT_REFIT": contract.get("heldout_refit_allowed") is False,
            "NO_OBSERVED_HELDOUT_RESULT_IN_CONTRACT": all(k not in contract for k in ("heldout_chi2", "heldout_reduced_chi2", "collapse_result", "observed_counts")),
            "DISTINCT_RETRY_ALPHA_LEDGER": retry_alpha_ok,
        }
        if not all(checks.values()):
            payload = {
                "schema": "phi-candidate-manual-prediction-lowering/v1", "owner": self.owner_id,
                "candidate_id": c.get("candidate_id"), "checks": checks,
                "status": "CANDIDATE_MANUAL_PREDICTION_LOWERING_BLOCKED_PRECOMMIT",
                "claim_boundary": {"u5_passed": False, "new_law_established": False},
            }
            return {**payload, "digest": digest_payload(payload)}
        operation = str(contract.get("lowering_operation", ""))
        if operation != "DAYABAY_CNP_DISCOVERY_TO_HELDOUT_COUNT_VECTOR":
            payload = {
                "schema": "phi-candidate-manual-prediction-lowering/v1", "owner": self.owner_id,
                "candidate_id": c.get("candidate_id"), "checks": {**checks, "SUPPORTED_MANUAL_ADAPTER": False},
                "status": "CANDIDATE_MANUAL_PREDICTION_LOWERING_BLOCKED_UNSUPPORTED_ADAPTER",
                "claim_boundary": {"u5_passed": False, "new_law_established": False},
            }
            return {**payload, "digest": digest_payload(payload)}
        from source.organs.adapters.dayabay_full_likelihood import DayaBayFullLikelihoodOwner
        domain_receipt = dict(DayaBayFullLikelihoodOwner(root).freeze_manual_metrology_prediction(contract))
        qualified = domain_receipt.get("status") == "FROZEN_MANUAL_CANDIDATE_SPECIFIC_PREDICTION_HELDOUT_UNREVEALED"
        payload = {
            "schema": "phi-candidate-manual-prediction-lowering/v1",
            "owner": self.owner_id,
            "candidate_id": c.get("candidate_id"),
            "candidate_record_digest": c.get("record_digest"),
            "hypothesis_digest": h.get("digest"),
            "binding_receipt_digest": binding.get("digest"),
            "response_projection_receipt_digest": projection.get("digest"),
            "lowering_contract": contract,
            "lowering_contract_digest": contract.get("digest"),
            "retry_multiplicity_audit": {
                "existing_attempt_count_before_freeze": len(existing_lowerings),
                "same_contract_replay": same_contract_replay,
                "distinct_retry": distinct_retry,
                "alpha_ledger_required": distinct_retry,
                "alpha_ledger_pass": retry_alpha_ok,
                "multiplicity_control": multiplicity if distinct_retry else {},
            },
            "checks": {**checks, "DOMAIN_PREDICTION_FREEZE_PASS": qualified},
            "domain_prediction_freeze": domain_receipt,
            "candidate_specific_prediction_frozen": bool(qualified),
            "heldout_revealed": False,
            "status": "FROZEN_MANUAL_CANDIDATE_SPECIFIC_PREDICTION_HELDOUT_UNREVEALED" if qualified else "CANDIDATE_MANUAL_PREDICTION_LOWERING_BLOCKED_DOMAIN_OWNER",
            "claim_boundary": {
                "manual_one_off_lowering": True,
                "automatic_class_lowering_established": False,
                "retry_until_lucky_without_alpha_spending_allowed": False,
                "candidate_specific_prediction_established": bool(qualified),
                "independent_world_attestation_established": False,
                "u5_passed": False,
                "new_law_established": False,
            },
        }
        return {**payload, "digest": digest_payload(payload)}

    def execute_manual_prediction_discrimination(self, *, root: str | Path, lowering_receipt: Mapping[str, Any]) -> Mapping[str, Any]:
        """Reveal held-out target data only after a committed manual prediction freeze."""
        frozen = dict(lowering_receipt)
        checks = {
            "COMMITTED_FREEZE": frozen in _load_state(_default_state_path(root)).get("candidate_prediction_lowerings", ()),
            "LOWERING_RECEIPT_DIGEST": self._valid_receipt(frozen),
            "LOWERING_FROZEN": frozen.get("status") == "FROZEN_MANUAL_CANDIDATE_SPECIFIC_PREDICTION_HELDOUT_UNREVEALED",
            "CANDIDATE_SPECIFIC_PREDICTION_FROZEN": frozen.get("candidate_specific_prediction_frozen") is True,
            "HELDOUT_NOT_REVEALED_AT_FREEZE": frozen.get("heldout_revealed") is False,
        }
        if not all(checks.values()):
            payload = {
                "schema": "phi-candidate-manual-prediction-discrimination/v1", "owner": self.owner_id,
                "candidate_id": frozen.get("candidate_id"), "lowering_receipt_digest": frozen.get("digest"),
                "checks": checks, "status": "CANDIDATE_MANUAL_PREDICTION_DISCRIMINATION_BLOCKED_PRECOMMIT",
                "claim_boundary": {"u5_passed": False, "new_law_established": False},
            }
            return {**payload, "digest": digest_payload(payload)}
        from source.organs.adapters.dayabay_full_likelihood import DayaBayFullLikelihoodOwner
        domain = dict(DayaBayFullLikelihoodOwner(root).score_frozen_manual_metrology_prediction(frozen.get("domain_prediction_freeze", {})))
        executed = str(domain.get("status", "")).endswith("MANUAL_CANDIDATE_PREDICTION_COLLAPSE_DIAGNOSTIC")
        payload = {
            "schema": "phi-candidate-manual-prediction-discrimination/v1",
            "owner": self.owner_id,
            "candidate_id": frozen.get("candidate_id"),
            "lowering_receipt_digest": frozen.get("digest"),
            "lowering_contract_digest": frozen.get("lowering_contract_digest"),
            "checks": {**checks, "DOMAIN_HELDOUT_EXECUTION_COMPLETED": bool(executed)},
            "domain_discrimination_receipt": domain,
            "candidate_specific_prediction_used": bool(executed),
            "heldout_prediction_check_executed": bool(executed),
            "scientific_discrimination_executed": False,
            "status": "PASS_MANUAL_CANDIDATE_PREDICTION_HELDOUT_CHECK_EXECUTED" if executed else "CANDIDATE_MANUAL_PREDICTION_HELDOUT_CHECK_BLOCKED",
            "claim_boundary": {
                "candidate_specific_prediction_exists_for_one_manual_example": bool(executed),
                "collapse_diagnostic_result_is_world_attestation": False,
                "retrospective_public_data_is_prospective_replication": False,
                "automatic_lowering_generalized": False,
                "u5_passed": False,
                "new_law_established": False,
            },
        }
        return {**payload, "digest": digest_payload(payload)}

    @_serialized('persist_path')
    def commit_prediction_lowering(self, receipt: Mapping[str, Any], *, persist_path: str | Path) -> Mapping[str, Any]:
        row = dict(receipt)
        if row.get("status") != "FROZEN_MANUAL_CANDIDATE_SPECIFIC_PREDICTION_HELDOUT_UNREVEALED" or row.get("candidate_specific_prediction_frozen") is not True:
            raise ValueError("only frozen manual candidate predictions may be committed")
        if not self._valid_receipt(row):
            raise ValueError("manual candidate prediction lowering receipt digest mismatch")
        state = _load_state(persist_path)
        values = list(state.get("candidate_prediction_lowerings", ()))
        key = (str(row.get("candidate_id")), str(row.get("lowering_contract_digest")))
        values = _immutable_freeze(values, key, row, ("candidate_id", "lowering_contract_digest"))
        state["candidate_prediction_lowerings"] = sorted(values, key=lambda r: (str(r.get("candidate_id")), str(r.get("lowering_contract_digest"))))
        return _atomic_write_state(persist_path, state)

    @_serialized('persist_path')
    def commit_prediction_discrimination(self, receipt: Mapping[str, Any], *, persist_path: str | Path) -> Mapping[str, Any]:
        row = dict(receipt)
        if row.get("status") != "PASS_MANUAL_CANDIDATE_PREDICTION_HELDOUT_CHECK_EXECUTED" or row.get("heldout_prediction_check_executed") is not True:
            raise ValueError("only executed manual held-out prediction checks may be committed")
        if not self._valid_receipt(row):
            raise ValueError("manual prediction discrimination receipt digest mismatch")
        state = _load_state(persist_path)
        lowerings = list(state.get("candidate_prediction_lowerings", ()))
        if not any(str(old.get("digest")) == str(row.get("lowering_receipt_digest"))
                   and all(str(old.get(k)) == str(row.get(k)) for k in ("candidate_id", "lowering_contract_digest"))
                   for old in lowerings):
            raise ValueError("manual held-out discrimination must reference a committed prediction lowering")
        values = list(state.get("candidate_prediction_discriminations", ()))
        key = (str(row.get("candidate_id")), str(row.get("lowering_contract_digest")))
        values = [old for old in values if (str(old.get("candidate_id")), str(old.get("lowering_contract_digest"))) != key]
        values.append(row)
        state["candidate_prediction_discriminations"] = sorted(values, key=lambda r: (str(r.get("candidate_id")), str(r.get("lowering_contract_digest"))))
        return _atomic_write_state(persist_path, state)

    @_serialized('persist_path')
    def commit_response_projection(self, receipt: Mapping[str, Any], *, persist_path: str | Path) -> Mapping[str, Any]:
        row = dict(receipt)
        if row.get("status") != "FROZEN_EXECUTABLE_MEASUREMENT_CONTRACT_CANDIDATE_PREDICTION_PENDING" or row.get("measurement_executable") is not True:
            raise ValueError("only qualified frozen response projections may be committed")
        if not self._valid_receipt(row):
            raise ValueError("candidate response projection receipt digest mismatch")
        state = _load_state(persist_path)
        values = list(state.get("candidate_response_projections", ()))
        key = (str(row.get("candidate_id")), str(row.get("dataset_id")), str(row.get("response_projection_id")))
        values = _immutable_freeze(values, key, row, ("candidate_id", "dataset_id", "response_projection_id"))
        state["candidate_response_projections"] = sorted(values, key=lambda r: (str(r.get("candidate_id")), str(r.get("dataset_id")), str(r.get("response_projection_id"))))
        return _atomic_write_state(persist_path, state)

    @_serialized('persist_path')
    def commit_measurement_execution(self, receipt: Mapping[str, Any], *, persist_path: str | Path) -> Mapping[str, Any]:
        row = dict(receipt)
        if row.get("status") != "PASS_EXECUTABLE_MEASUREMENT_RESPONSE_ACQUIRED_CANDIDATE_DISCRIMINATION_PENDING" or row.get("measurement_executed") is not True:
            raise ValueError("only successful executable measurement receipts may be committed")
        if not self._valid_receipt(row):
            raise ValueError("candidate measurement execution receipt digest mismatch")
        state = _load_state(persist_path)
        projections = list(state.get("candidate_response_projections", ()))
        if not any(str(p.get("digest")) == str(row.get("projection_receipt_digest"))
                   and all(str(p.get(k)) == str(row.get(k)) for k in ("candidate_id", "dataset_id", "response_projection_id"))
                   for p in projections):
            raise ValueError("measurement execution must reference a committed frozen response projection")
        values = list(state.get("candidate_measurement_executions", ()))
        key = (str(row.get("candidate_id")), str(row.get("dataset_id")), str(row.get("response_projection_id")))
        values = [old for old in values if (str(old.get("candidate_id")), str(old.get("dataset_id")), str(old.get("response_projection_id"))) != key]
        values.append(row)
        state["candidate_measurement_executions"] = sorted(values, key=lambda r: (str(r.get("candidate_id")), str(r.get("dataset_id")), str(r.get("response_projection_id"))))
        return _atomic_write_state(persist_path, state)

    @_serialized('persist_path')
    def commit(self, receipt: Mapping[str, Any], *, persist_path: str | Path) -> Mapping[str, Any]:
        row = dict(receipt)
        embedded = str(row.get("digest", ""))
        if not _sha256_hex(embedded) or embedded != digest_payload({k: v for k, v in row.items() if k != "digest"}):
            raise ValueError("candidate-world binding receipt digest mismatch")
        if str(row.get("owner")) != self.owner_id or not str(row.get("candidate_id", "")) or not str(row.get("dataset_id", "")):
            raise ValueError("candidate-world binding receipt identity incomplete")
        state = _load_state(persist_path)
        values = list(state.get("candidate_world_bindings", ()))
        key = (str(row.get("candidate_id")), str(row.get("dataset_id")))
        values = [old for old in values if (str(old.get("candidate_id")), str(old.get("dataset_id"))) != key]
        values.append(row)
        state["candidate_world_bindings"] = sorted(values, key=lambda r: (str(r.get("candidate_id")), str(r.get("dataset_id"))))
        return _atomic_write_state(persist_path, state)


class UniversalProofMechanismMemoryOwner:
    """Common, domain-neutral memory for reusable proof/verification mechanisms.

    This memory stores *methods*, not theorem truth.  A mechanism learned in one
    domain may be reused elsewhere only as a candidate verification procedure;
    every new theorem still has to satisfy its own proof/evidence gates.
    """

    owner_id = "UNIVERSAL-PROOF-MECHANISM-MEMORY/1.0.0"
    section = "universal_proof_mechanisms"

    def contract(self) -> Mapping[str, Any]:
        payload = {
            "schema": "phi-universal-proof-mechanism-memory/v1",
            "owner_id": self.owner_id,
            "state_section": self.section,
            "scope": "ANY_DOMAIN_WITH_FORMALIZABLE_CLAIMS",
            "stores": "REUSABLE_VERIFICATION_MECHANISMS_NOT_THEOREM_TRUTH",
            "rules": {
                "domain_specific_hardcode_required": False,
                "mechanism_reuse_implies_theorem_truth": False,
                "proof_receipt_required_for_theorem_status": True,
                "external_kernel_attestation_is_never_local_kernel_verification": True,
                "axiom_surface_must_be_audited_for_external_formal_evidence": True,
                "statement_alignment_is_separate_from_kernel_acceptance": True,
                "counterexample_witness_is_preserved": True,
                "unresolved_obligation_is_preserved": True,
                "registered_axis_space_is_not_search_ceiling": True,
                "budget_exhaustion_is_not_epistemic_termination": True,
                "unresolved_obligations_may_birth_research_local_axes_and_operations": True,
                "born_obligations_must_compile_to_typed_formal_schema_before_discharge": True,
                "missing_semantic_bindings_may_birth_research_local_axes": True,
                "typed_formal_schema_is_not_theorem_proof": True,
                "open_ended_search_continuation_is_digest_bound": True,
                "authoritative_frontier_may_not_be_truncated_by_display_or_compute_budget": True,
                "multi_slice_campaign_must_carry_exact_frozen_continuation": True,
                "typed_binding_gaps_may_generate_research_local_binding_objects": True,
                "generated_binding_objects_require_independent_validation": True,
                "representation_class_failure_requires_stalled_goal_closure": True,
                "born_representation_class_requires_non_renaming_ablation": True,
                "born_representation_class_requires_positive_goal_closure_gain": True,
                "meta_language_constructor_birth_requires_prior_language_stall": True,
                "born_constructor_programs_require_untouched_holdout_gain": True,
                "validated_meta_language_ontology_remains_research_local": True,
            },
        }
        return {**payload, "digest": digest_payload(payload)}

    def canonical_seed(self) -> list[Mapping[str, Any]]:
        rows = [
            ("PM-DEPENDENCY-DAG", "DEPENDENCY_GRAPH_DECOMPOSITION", "Decompose a frozen claim into assumptions, lemmas, dependencies and a conclusion; cycles and missing dependencies block verification."),
            ("PM-ASSUMPTION-CLOSURE", "ASSUMPTION_AND_DEPENDENCY_CLOSURE", "Trace exactly which declared assumptions and lemmas support the final conclusion."),
            ("PM-LEMMA-GATE", "LEMMA_VERIFICATION_GATE", "Every lemma in the theorem dependency closure requires an executed verifier or remains an explicit proof obligation."),
            ("PM-COUNTEREXAMPLE", "COUNTEREXAMPLE_REGION_SEARCH", "Search admissible finite regions for witnesses that violate a claim; a valid witness refutes that scoped universal claim."),
            ("PM-NO-WITNESS-BOUNDARY", "FINITE_SEARCH_CLAIM_BOUNDARY", "Failure to find a counterexample in a finite non-exhaustive region is never promoted to proof of an unbounded claim."),
            ("PM-FORMAL-HANDOFF", "FORMAL_KERNEL_HANDOFF", "Freeze theorem identity, dependency graph and source digest before execution by Lean or another proof kernel."),
            ("PM-PROOF-RECEIPT", "DIGEST_BOUND_PROOF_RECEIPT", "Bind proof-kernel execution, exact source, theorem handoff and result into a content-addressed receipt."),
            ("PM-EXTERNAL-KERNEL-ATTESTATION", "EXTERNAL_FORMAL_KERNEL_ATTESTATION", "Accept provenance-bound third-party kernel replay only as external evidence; never promote it to a local kernel execution."),
            ("PM-AXIOM-SURFACE-AUDIT", "FORMAL_AXIOM_SURFACE_AUDIT", "Compare actual theorem axioms against an explicitly permitted set and preserve every unexpected dependency as a blocking issue."),
            ("PM-STATEMENT-ALIGNMENT-SEPARATION", "STATEMENT_ALIGNMENT_SEPARATION", "Keep formal-kernel acceptance separate from independent evidence that the encoded theorem matches the intended mathematical statement."),
            ("PM-REUSE-WITHOUT-TRUTH-TRANSFER", "MECHANISM_REUSE_WITHOUT_TRUTH_TRANSFER", "A proof mechanism may transfer across domains; theorem truth and assumptions do not transfer with it."),
            ("PM-OPEN-ENDED-DOVETAIL", "OPEN_ENDED_DOVETAIL_SEARCH", "Search successive finite complexity shells with a digest-bound continuation; no finite shell is the global search space."),
            ("PM-GAP-DRIVEN-AXIS-BIRTH", "GAP_DRIVEN_RESEARCH_LOCAL_AXIS_BIRTH", "Turn unresolved proof or evidence gaps into research-local coordinates and higher-order interactions without silently canonicalizing them."),
            ("PM-OBLIGATION-OPERATION-BIRTH", "PROOF_OBLIGATION_TO_OPERATION_BIRTH", "Permit unresolved obligations to create new generated operations and representation signatures instead of selecting only from a fixed method catalogue."),
            ("PM-BUDGET-NOT-EPISTEMIC-STOP", "COMPUTE_BUDGET_SEPARATION", "Exhausting the current compute budget preserves the frontier and requests continuation; it never means the problem is solved or impossible."),
            ("PM-FRONTIER-NO-TRUNCATION", "AUTHORITATIVE_FRONTIER_RETENTION", "Display limits and active compute budgets may shape a view or schedule, but the authoritative research-local axis and operation continuation must not silently forget older coordinates."),
            ("PM-CAMPAIGN-CONTINUATION", "MULTI_SLICE_DIGEST_BOUND_CONTINUATION", "Repeated autonomous research slices must consume the exact frozen continuation from the preceding slice; a slice boundary is scheduling, not epistemic reset."),
            ("PM-SEMANTIC-OBLIGATION-COMPILATION", "SEMANTIC_PROOF_OBLIGATION_COMPILATION", "Compile a born proof obligation from its frozen mathematical claim into explicit quantifiers, symbols, relations, predicates, operator structure and a digest-bound formal-obligation artifact before attempting discharge."),
            ("PM-TYPED-BINDING-GAP", "TYPED_FORMAL_BINDING_GAP", "When a substantive lemma cannot yet execute, preserve the exact missing function-space, operator, domain, norm, witness or equivalence bindings and feed those gaps into later research-local axis/representation birth."),
            ("PM-EXECUTABILITY-SEPARATION", "SEMANTIC_EXECUTABILITY_SEPARATION", "A typed formal schema or formal-kernel handoff object is not a proof; only an executed verifier/kernel receipt may discharge the corresponding mathematical obligation."),
            ("PM-BINDING-INVENTION", "SEMANTIC_BINDING_OBJECT_INVENTION", "Turn typed semantic binding gaps into concrete research-local mathematical objects such as generated seminorm/energy families, invariant candidates, witness/obstruction families, comparison functionals and breakdown criteria; these remain hypotheses until validated."),
            ("PM-BINDING-VALIDATION", "BINDING_OBJECT_VALIDATION_GATE", "Require provenance alignment, well-typedness and discrimination/closure evidence before a generated binding object can resolve its typed gap."),
            ("PM-STATEMENT-GROUNDED-BINDING", "FROZEN_STATEMENT_BINDING_GROUNDING", "Permit operator, function-signature or domain bindings to be grounded only when their content is explicitly recoverable from the frozen typed statement; grounding is not theorem proof."),
            ("PM-REPRESENTATION-CLASS-FAILURE", "REPRESENTATION_CLASS_INADEQUACY_DETECTION", "Escalate beyond axis/binding/operator refinement only after persistent residuals and multiple revisions fail to reduce the frozen goal gap materially."),
            ("PM-REPRESENTATION-LANGUAGE-BIRTH", "AUTONOMOUS_REPRESENTATION_DEFINITION_LANGUAGE", "Construct a research-local representation class from carrier, relations, operations, equivalence, observation map, invariants and composition rules without selecting a named representation from a catalogue."),
            ("PM-NON-RENAMING-GOAL-CLOSURE", "REPRESENTATION_NON_RENAMING_AND_GOAL_CLOSURE_GATE", "Accept a born representation class only when ablation/holdout shows capability or goal-closure gain unavailable to the prior representation; renaming or reparameterization alone is insufficient."),
            ("PM-META-CONSTRUCTOR-BIRTH", "AUTONOMOUS_META_LANGUAGE_CONSTRUCTOR_PROGRAM_BIRTH", "When a validated representation language stalls, synthesize executable research-local constructor programs from low-level field/product/canonicalize/fold/observe primitives so constructor arity and composition are outputs rather than named templates."),
            ("PM-ONTOLOGY-HOLDOUT-GATE", "META_LANGUAGE_ONTOLOGY_HOLDOUT_VALIDATION", "Accept a born ontology object only when constructor selection is made without untouched groups and the selected constructor improves frozen holdout goal closure over the prior language."),
            ("PM-ONTOLOGY-NONCANONICAL", "RESEARCH_LOCAL_ONTOLOGY_WITHOUT_TRUTH_TRANSFER", "A validated constructor/ontology remains research-local and non-canonical; holdout gain does not establish world novelty, theorem truth, or general intelligence."),
        ]
        out = []
        for mechanism_id, mechanism_type, description in rows:
            row = {
                "schema": "phi-universal-proof-mechanism/v1",
                "owner_id": self.owner_id,
                "mechanism_id": mechanism_id,
                "mechanism_type": mechanism_type,
                "description": description,
                "applicability": "ANY_DOMAIN_WITH_FORMALIZABLE_CLAIMS",
                "domain_specific": False,
                "theorem_truth_carried": False,
                "status": "QUALIFIED_UNIVERSAL_PROOF_MECHANISM",
            }
            row["digest"] = digest_payload(row)
            out.append(row)
        return out

    @staticmethod
    def _valid_row(row: Mapping[str, Any]) -> bool:
        doc = dict(row)
        embedded = str(doc.pop("digest", ""))
        return (
            bool(embedded) and embedded == digest_payload(doc)
            and doc.get("status") == "QUALIFIED_UNIVERSAL_PROOF_MECHANISM"
            and doc.get("domain_specific") is False
            and doc.get("theorem_truth_carried") is False
        )

    @_serialized('state_path')
    def seed_canonical(self, *, state_path: str | Path) -> Mapping[str, Any]:
        state = _load_state(state_path)
        existing = {str(row.get("mechanism_id", "")): dict(row) for row in state.get(self.section, ()) if isinstance(row, Mapping)}
        for row in self.canonical_seed():
            if not self._valid_row(row):
                raise ValueError("invalid canonical proof mechanism")
            existing[str(row["mechanism_id"])] = dict(row)
        state[self.section] = [existing[key] for key in sorted(existing)]
        return _atomic_write_state(state_path, state)

    @_serialized('state_path')
    def commit(self, receipt: Mapping[str, Any], *, state_path: str | Path) -> Mapping[str, Any]:
        row = dict(receipt)
        if not self._valid_row(row):
            raise ValueError("proof mechanism receipt is not qualified or digest-bound")
        state = _load_state(state_path)
        rows = {str(old.get("mechanism_id", "")): dict(old) for old in state.get(self.section, ()) if isinstance(old, Mapping)}
        rows[str(row["mechanism_id"])] = row
        state[self.section] = [rows[key] for key in sorted(rows)]
        return _atomic_write_state(state_path, state)

    def view(self, *, state_path: str | Path) -> Mapping[str, Any]:
        state = _load_state(state_path)
        rows = [dict(row) for row in state.get(self.section, ()) if isinstance(row, Mapping)]
        payload = {
            "schema": "phi-universal-proof-mechanism-memory-view/v1",
            "owner_id": self.owner_id,
            "mechanism_count": len(rows),
            "mechanisms": rows,
            "claim_boundary": {"mechanism_memory_is_theorem_truth": False},
        }
        return {**payload, "digest": digest_payload(payload)}


class KnowledgeEvolutionKernel:
    owner_id = KERNEL_OWNER_ID

    def __init__(self, root: str | Path | None = None) -> None:
        self.root = Path(root or Path(__file__).resolve().parents[2])
        self.state_path = _default_state_path(self.root)
        self.world = WorldAttestationOwner()
        self.axis_lifecycle = AxisLifecycleOwner()
        self.domain_ontogenesis = DomainOntogenesisOwner()
        self.bridge = CrossDomainBridgeOwner()
        self.owner_axis_binding = OwnerAxisBindingOwner()
        self.candidate_world_binding = CandidateWorldBindingOwner()
        self.proof_mechanism_memory = UniversalProofMechanismMemoryOwner()

    @_serialized('external_state_path')
    def commit_research_organ_experience(self, receipt: Mapping[str, Any], *,
            external_state_path: str | Path, _execution_capability=None) -> Mapping[str, Any]:
        """Persist immutable organ output in the SAME external research state.

        Domain-specific mathematics stays in its original organ. This shared
        evidence transaction cannot attest the world or promote a law. Failed
        experiments are retained; a repeated identical receipt is idempotent.
        """
        row = dict(receipt)
        if row.get("schema") != "atlas-research-organ-experience/v1":
            raise ValueError("unknown research organ experience schema")
        if row.get("digest") != digest_payload({k:v for k,v in row.items() if k != "digest"}):
            raise ValueError("research organ experience integrity mismatch")
        origin = row.get("source_receipt")
        if not isinstance(origin, Mapping) or origin.get("digest") != digest_payload(
                {k:v for k,v in origin.items() if k != "digest"}):
            raise ValueError("source research organ receipt is missing or tampered")
        if (row.get("source_receipt_digest") != origin["digest"] or
            row.get("source_schema") != origin.get("schema") or
            row.get("source_status") != origin.get("status") or
            not str(row.get("source_method", "")).strip()):
            raise ValueError("research organ provenance binding mismatch")
        if row.get("scientific_promotion") is not False or row.get("world_attested") is not False:
            raise ValueError("research organ experience cannot assert scientific promotion")
        path = Path(external_state_path).resolve(strict=False)
        if path.is_relative_to(self.root.resolve(strict=False)):
            raise ValueError("mutable shared research knowledge must be external")
        state = _load_state(path)
        history = state.get("research_organ_experiences", [])
        same = [old for old in history if old.get("source_method") == row["source_method"]
                and old.get("source_receipt_digest") == origin["digest"]]
        if same:
            if len(same) != 1 or same[0].get("digest") != digest_payload({k:v for k,v in same[0].items() if k != "digest"}):
                raise ValueError("conflicting record for existing research organ evidence")
            historical_core = {k:v for k,v in same[0].items() if k not in {"digest", "origin_class", "native_discovery"}}
            incoming_core = {k:v for k,v in row.items() if k not in {"digest", "origin_class", "native_discovery"}}
            if digest_payload(historical_core) != digest_payload(incoming_core):
                raise ValueError("conflicting record for existing research organ evidence")
            return {"status":"RESEARCH_ORGAN_EXPERIENCE_ALREADY_RECORDED",
                    "digest":same[0]["digest"], "knowledge_state_digest":state["digest"]}
        if _execution_capability is not _NATIVE_EXPERIENCE_ADMISSION:
            # External definitions are inputs, not discoveries. The existing
            # semantic definition projection independently verifies their sources.
            if not (origin.get("schema") == "atlas-semantic-definition-context/v1"
                    and origin.get("definition_objects")
                    and all(isinstance(d, Mapping) and d.get("epistemic_status") ==
                            "EXTERNAL_INPUT_DEFINITION_NOT_PROOF" for d in origin["definition_objects"])):
                raise PermissionError("EXTERNAL_DERIVATION_ADMISSION_FORBIDDEN")
            origin_class = "EXTERNAL_INPUT_DEFINITION_NOT_PROOF"
        else:
            origin_class = "NATIVE_EXECUTION_ONLY_NOT_DISCOVERY"
            if str(row.get("source_method", "")).startswith("verify_"):
                origin_class = "NATIVE_VERIFIED_ONLY"
        # Classification is written by the owner, not trusted from the caller.
        row["origin_class"] = origin_class
        row["native_discovery"] = False
        row["digest"] = digest_payload({k:v for k,v in row.items() if k != "digest"})
        # The serialized decorator owns the stable lock from the authenticated
        # load above through publication. This is strictly append-only: no old
        # row or superseded history is removed, so a second load and general
        # supersession scan are unnecessary. Only the new row needs normalization.
        doc = dict(state)
        doc["research_organ_experiences"] = [*history, normalize_canonical_wire(row)]
        doc["superseded_records"] = dict(state.get("superseded_records", {}))
        doc["schema"] = STATE_SCHEMA
        doc["owner"] = KERNEL_OWNER_ID
        doc["digest"] = stream_digest_payload({k:v for k,v in doc.items() if k != "digest"})
        updated = _publish_state_document(path, doc, compact=True)
        return {"status":"RESEARCH_ORGAN_EXPERIENCE_COMMITTED", "digest":row["digest"],
                "knowledge_state_digest":updated["digest"]}

    @_serialized('external_state_path')
    def commit_observational_research_episode(self, receipt: Mapping[str, Any], *,
            external_state_path: str | Path) -> Mapping[str, Any]:
        """Record pre-frozen research and revisions, never promote a law.

        Keeps all episode versions. Duplicate identical receipts are idempotent;
        conflicting re-freezes are rejected. The knowledge state is external
        to the sealed distribution, using the original atomic writer.
        """
        row = dict(receipt)
        if row.get("schema") != "atlas-universal-observational-cycle/v1":
            raise ValueError("unknown universal observational episode schema")
        if row.get("digest") != digest_payload({k: v for k, v in row.items() if k != "digest"}):
            raise ValueError("tampered observational episode receipt")
        if row.get("scientific_promotion") is not False or row.get("world_attested") is not False:
            raise ValueError("research-local episode cannot promote a scientific claim")
        episode_id = str(row.get("episode_id", ""))
        phase = str(row.get("phase", ""))
        if not episode_id or phase not in ("FROZEN", "REVISED", "CONTINUED"):
            raise ValueError("observational episode requires identity and phase")
        path = Path(external_state_path).resolve(strict=False)
        if path.is_relative_to(self.root.resolve(strict=False)):
            raise ValueError("mutable research knowledge must be outside the sealed distribution")
        state = _load_state(path)
        historical = state.get("observational_research_episodes", [])
        rows = [item for item in historical if item.get("episode_id") == episode_id and item.get("phase") == phase]
        if phase == "CONTINUED":
            idx = row.get("continuation_round")
            if type(idx) is not int or idx < 0:
                raise ValueError("continuation requires a nonnegative integer epoch index")
            same = [item for item in rows if item.get("continuation_round") == idx]
            if same:
                if len(same) != 1 or same[0]["digest"] != row["digest"]:
                    raise ValueError("conflicting immutable continuation epoch")
                return {"status": "RESEARCH_EPISODE_ALREADY_RECORDED", "digest": row["digest"],
                        "knowledge_state_digest": state["digest"]}
            revised = [item for item in historical if item.get("episode_id") == episode_id
                       and item.get("phase") == "REVISED"]
            freezes = [item for item in historical if item.get("episode_id") == episode_id
                       and item.get("phase") == "FROZEN"]
            if (len(revised) != 1 or len(freezes) != 1
                    or row.get("revision_digest") != revised[0]["digest"]
                    or row.get("frozen_digest") != freezes[0]["digest"]
                    or idx != len(rows)):
                raise ValueError("continuation cannot bypass revised evidence or skip research epochs")
            previous = rows[-1]["digest"] if rows else revised[0]["representation_continuation"]["digest"]
            if row.get("previous_continuation_digest") != previous:
                raise ValueError("continuation frontier chain does not match prior research")
        elif rows:
            if len(rows) != 1 or rows[0].get("digest") != row["digest"]:
                raise ValueError("conflicting research episode version is immutable")
            return {"status": "RESEARCH_EPISODE_ALREADY_RECORDED", "digest": row["digest"],
                    "knowledge_state_digest": state["digest"]}
        if phase == "REVISED":
            freezes = [item for item in historical if item.get("episode_id") == episode_id and item.get("phase") == "FROZEN"]
            if len(freezes) != 1 or row.get("frozen_digest") != freezes[0]["digest"]:
                raise ValueError("revision must bind exactly one unaltered frozen episode")
        elif phase == "FROZEN" and any(item.get("episode_id") == episode_id for item in historical):
            raise ValueError("cannot refreeze already used research episode ID")
        updated = _append_state(path, "observational_research_episodes", row)
        return {"status": "RESEARCH_EPISODE_EVIDENCE_COMMITTED", "digest": row["digest"],
                "knowledge_state_digest": updated["digest"], "phase": phase}

    def contract(self) -> Mapping[str, Any]:
        payload = {
            "schema": SCHEMA,
            "owner_id": self.owner_id,
            "owners": {
                "world_attestation": self.world.contract(),
                "axis_lifecycle": self.axis_lifecycle.contract(),
                "domain_ontogenesis": self.domain_ontogenesis.contract(),
                "cross_domain_bridge": self.bridge.contract(),
                "owner_axis_binding": self.owner_axis_binding.contract(),
                "candidate_world_binding": self.candidate_world_binding.contract(),
                "universal_proof_mechanism_memory": self.proof_mechanism_memory.contract(),
            },
            "dependency_chain": [
                "SCIENTIFIC-VERIFICATION-CORE/8.0.0",
                "owner-connected Φ-space scan",
                WORLD_ATTESTATION_OWNER_ID,
                AXIS_LIFECYCLE_OWNER_ID,
                DOMAIN_ONTOGENESIS_OWNER_ID,
                CROSS_DOMAIN_BRIDGE_OWNER_ID,
                OWNER_AXIS_BINDING_OWNER_ID,
                CANDIDATE_WORLD_BINDING_OWNER_ID,
                self.proof_mechanism_memory.owner_id,
            ],
            "claim_boundary": {
                "internet_is_prefreeze_solution_selector": False,
                "qualification_fixture_is_world_attestation": False,
                "domain_birth_without_world_attestation_allowed_in_production": False,
                "bridge_merges_canonical_axes": False,
                "owner_axis_binding_is_new_law_evidence": False,
                "candidate_world_binding_is_u5_or_new_law_evidence": False,
                "executable_measurement_response_without_candidate_prediction_is_u5": False,
                "prediction_freeze_obligation_is_not_a_frozen_prediction": True,
                "prediction_bridge_invention_attempt_is_not_a_numeric_prediction": True,
                "quantity_id_match_without_source_role_semantics_fails_closed": True,
                "theory_junction_symbol_is_not_a_hidden_entity_claim": True,
                "candidate_passport_history_is_append_only": True,
                "finite_junction_step_budget_is_not_scientific_space_ceiling": True,
                "proof_mechanism_reuse_transfers_theorem_truth": False,
            },
        }
        return {**payload, "digest": digest_payload(payload)}

    def assess_candidate_world_binding(self, *, candidate_id: str, dataset_id: str) -> Mapping[str, Any]:
        """Assess one persisted candidate against one typed ExperimentDataIR.

        This is deliberately a read-only diagnostic.  It never creates candidates,
        never selects a response post hoc, and never promotes U5.
        """
        candidate_id = str(candidate_id).strip(); dataset_id = str(dataset_id).strip()
        if not candidate_id or not dataset_id:
            raise ValueError("candidate_id and dataset_id are required")
        ledger_path = self.root / "data" / "frontiers" / "ATLAS_ACTIVE_CANDIDATES_CURRENT.jsonl"
        candidate = None
        with ledger_path.open("r", encoding="utf-8") as handle:
            for line in handle:
                if not line.strip():
                    continue
                row = json.loads(line)
                if str(row.get("candidate_id", "")) == candidate_id:
                    candidate = row; break
        if candidate is None:
            raise KeyError(f"candidate not found in authoritative frontier ledger: {candidate_id}")
        state = _load_state(self.state_path)
        hypothesis = next((dict(row) for row in state.get("hypothesis_materializations", ()) if str(row.get("candidate_id", "")) == candidate_id), None)
        if hypothesis is None:
            raise KeyError(f"typed hypothesis not materialized for candidate: {candidate_id}")
        from source.organs.observations.scientific_data_ingestion import ScientificDataIngestionOwner
        experiment_ir = ScientificDataIngestionOwner(self.root).to_experiment_data_ir(dataset_id)
        return self.candidate_world_binding.assess(root=self.root, candidate=candidate, hypothesis=hypothesis, experiment_data_ir=experiment_ir)

    def commit_candidate_world_binding(self, receipt: Mapping[str, Any]) -> Mapping[str, Any]:
        """Persist an integrity-checked binding receipt without changing promotion status."""
        return self.candidate_world_binding.commit(receipt, persist_path=self.state_path)

    def assess_candidate_response_projection(self, *, candidate_id: str, dataset_id: str, response_projection_id: str) -> Mapping[str, Any]:
        """Build a response precommit only from a current persisted data-binding receipt."""
        candidate_id = str(candidate_id).strip(); dataset_id = str(dataset_id).strip(); response_projection_id = str(response_projection_id).strip()
        ledger_path = self.root / "data" / "frontiers" / "ATLAS_ACTIVE_CANDIDATES_CURRENT.jsonl"
        candidate = None
        with ledger_path.open("r", encoding="utf-8") as handle:
            for line in handle:
                if line.strip():
                    row = json.loads(line)
                    if str(row.get("candidate_id", "")) == candidate_id:
                        candidate = row; break
        if candidate is None:
            raise KeyError(f"candidate not found in authoritative frontier ledger: {candidate_id}")
        state = _load_state(self.state_path)
        hypothesis = next((dict(row) for row in state.get("hypothesis_materializations", ()) if str(row.get("candidate_id", "")) == candidate_id), None)
        binding = next((dict(row) for row in state.get("candidate_world_bindings", ()) if str(row.get("candidate_id", "")) == candidate_id and str(row.get("dataset_id", "")) == dataset_id), None)
        if hypothesis is None:
            raise KeyError(f"typed hypothesis not materialized for candidate: {candidate_id}")
        if binding is None:
            raise KeyError(f"candidate-world binding must be committed before response freeze: {candidate_id} / {dataset_id}")
        from source.organs.observations.scientific_data_ingestion import ScientificDataIngestionOwner
        ir = ScientificDataIngestionOwner(self.root).to_experiment_data_ir(dataset_id)
        current_binding = self.candidate_world_binding.assess(root=self.root, candidate=candidate, hypothesis=hypothesis, experiment_data_ir=ir)
        if str(current_binding.get("digest", "")) != str(binding.get("digest", "")):
            raise ValueError("persisted candidate-world binding is stale relative to current candidate/hypothesis/ExperimentDataIR")
        return self.candidate_world_binding.freeze_response_projection(
            candidate=candidate, hypothesis=hypothesis, experiment_data_ir=ir,
            binding_receipt=binding, response_projection_id=response_projection_id,
        )

    def commit_candidate_response_projection(self, receipt: Mapping[str, Any]) -> Mapping[str, Any]:
        return self.candidate_world_binding.commit_response_projection(receipt, persist_path=self.state_path)

    def execute_candidate_measurement(self, *, candidate_id: str, dataset_id: str, response_projection_id: str) -> Mapping[str, Any]:
        """Execute and persist exactly one already-committed response projection."""
        state = _load_state(self.state_path)
        projection = next((dict(row) for row in state.get("candidate_response_projections", ()) if str(row.get("candidate_id", "")) == str(candidate_id) and str(row.get("dataset_id", "")) == str(dataset_id) and str(row.get("response_projection_id", "")) == str(response_projection_id)), None)
        if projection is None:
            raise KeyError("frozen candidate response projection not found")
        receipt = self.candidate_world_binding.execute_frozen_measurement(root=self.root, projection_receipt=projection)
        if receipt.get("measurement_executed") is True:
            self.candidate_world_binding.commit_measurement_execution(receipt, persist_path=self.state_path)
        return receipt

    def assess_manual_candidate_prediction_lowering(self, *, candidate_id: str, lowering_contract: Mapping[str, Any]) -> Mapping[str, Any]:
        """Freeze one manually supplied lowering contract for the already-bound candidate."""
        candidate_id = str(candidate_id).strip(); contract = dict(lowering_contract)
        ledger_path = self.root / "data" / "frontiers" / "ATLAS_ACTIVE_CANDIDATES_CURRENT.jsonl"
        candidate = None
        with ledger_path.open("r", encoding="utf-8") as handle:
            for line in handle:
                if line.strip():
                    row = json.loads(line)
                    if str(row.get("candidate_id", "")) == candidate_id:
                        candidate = row; break
        if candidate is None:
            raise KeyError(f"candidate not found in authoritative frontier ledger: {candidate_id}")
        state = _load_state(self.state_path)
        hypothesis = next((dict(row) for row in state.get("hypothesis_materializations", ()) if str(row.get("candidate_id", "")) == candidate_id), None)
        binding = next((dict(row) for row in state.get("candidate_world_bindings", ()) if str(row.get("candidate_id", "")) == candidate_id and row.get("data_binding_qualified") is True), None)
        projection = next((dict(row) for row in state.get("candidate_response_projections", ()) if str(row.get("candidate_id", "")) == candidate_id and row.get("measurement_executable") is True), None)
        if hypothesis is None or binding is None or projection is None:
            raise KeyError("manual lowering requires existing typed hypothesis, qualified data binding and frozen response projection")
        return self.candidate_world_binding.freeze_manual_prediction_lowering(
            root=self.root, candidate=candidate, hypothesis=hypothesis, binding_receipt=binding,
            response_projection_receipt=projection, lowering_contract=contract,
        )

    def commit_manual_candidate_prediction_lowering(self, receipt: Mapping[str, Any]) -> Mapping[str, Any]:
        return self.candidate_world_binding.commit_prediction_lowering(receipt, persist_path=self.state_path)

    def execute_manual_candidate_prediction_discrimination(self, *, candidate_id: str, lowering_contract_digest: str) -> Mapping[str, Any]:
        state = _load_state(self.state_path)
        frozen = next((dict(row) for row in state.get("candidate_prediction_lowerings", ()) if str(row.get("candidate_id", "")) == str(candidate_id) and str(row.get("lowering_contract_digest", "")) == str(lowering_contract_digest)), None)
        if frozen is None:
            raise KeyError("committed manual candidate prediction lowering not found")
        receipt = self.candidate_world_binding.execute_manual_prediction_discrimination(root=self.root, lowering_receipt=frozen)
        if receipt.get("heldout_prediction_check_executed") is True:
            self.candidate_world_binding.commit_prediction_discrimination(receipt, persist_path=self.state_path)
        return receipt


    def derive_candidate_discriminating_observable_contract(self, *, candidate_id: str) -> Mapping[str, Any]:
        """Birth a provider-neutral observable/prediction contract for one U4 candidate."""
        candidate_id = str(candidate_id).strip()
        ledger_path = self.root / "data" / "frontiers" / "ATLAS_ACTIVE_CANDIDATES_CURRENT.jsonl"
        candidate = None
        with ledger_path.open("r", encoding="utf-8") as handle:
            for line in handle:
                if not line.strip():
                    continue
                row = json.loads(line)
                if str(row.get("candidate_id", "")) == candidate_id:
                    candidate = row
                    break
        if candidate is None:
            raise KeyError(f"candidate not found in authoritative frontier ledger: {candidate_id}")
        from source.organs.research.scientific_exploitation import build_dossier, _structural_lowerability_audit, DiscriminatingObservableBirthEngine
        if not bool((((candidate.get("promotion_path") or {}).get("gates") or {}).get("U4_KNOWN_DERIVABILITY_AUDIT") or {}).get("pass")):
            return DiscriminatingObservableBirthEngine(self.root).birth(record=candidate, structural_row={})
        audit = _structural_lowerability_audit(self.root, [build_dossier(candidate)])
        structural = dict((audit.get("rows") or [{}])[0])
        return DiscriminatingObservableBirthEngine(self.root).birth(record=candidate, structural_row=structural)

    @_serialized('self')
    def commit_candidate_discriminating_observable_contract(self, receipt: Mapping[str, Any]) -> Mapping[str, Any]:
        """Persist one research-local observable birth without altering U4 or promotion state."""
        row = dict(receipt)
        if row.get("schema") != "phi-discriminating-observable-birth/v1":
            raise ValueError("unsupported discriminating observable contract schema")
        if row.get("status") != "DISCRIMINATING_OBSERVABLE_CONTRACT_BORN":
            raise ValueError("only born discriminating observable contracts may be persisted")
        embedded = str(row.get("digest", ""))
        if not _sha256_hex(embedded) or embedded != digest_payload({k: v for k, v in row.items() if k != "digest"}):
            raise ValueError("discriminating observable contract digest mismatch")
        if row.get("world_result_observed") is not False or row.get("world_data_used") is not False or row.get("provider_selected") is not False:
            raise ValueError("observable birth must precede provider/world result")
        cid = str(row.get("candidate_id", "")).strip()
        if not cid:
            raise ValueError("candidate_id required")
        current = self.derive_candidate_discriminating_observable_contract(candidate_id=cid)
        if str(current.get("digest", "")) != embedded:
            raise ValueError("discriminating observable contract is stale relative to current candidate/source owners")
        state = _load_state(self.state_path)
        rows = [dict(x) for x in state.get("candidate_discriminating_observable_contracts", ()) if str(x.get("candidate_id", "")) != cid]
        rows.append(row)
        state["candidate_discriminating_observable_contracts"] = sorted(rows, key=lambda r: str(r.get("candidate_id", "")))
        return _atomic_write_state(self.state_path, state)


    @_serialized('self')
    def commit_candidate_discriminating_observable_contracts(self, receipts: Sequence[Mapping[str, Any]]) -> Mapping[str, Any]:
        """Atomically validate and persist a portfolio of research-local observable births."""
        rows = [dict(x) for x in receipts]
        if not rows:
            state = _load_state(self.state_path)
            return {"status": "NO_DISCRIMINATING_OBSERVABLE_CONTRACTS_TO_COMMIT", "committed_count": 0, "state_digest": state.get("digest")}
        from source.organs.research.scientific_exploitation import build_current_state
        current = build_current_state(self.root, ai_extension_verified=True)
        authoritative = {
            str(x.get("candidate_id", "")): dict(x)
            for x in (current.get("discriminating_observable_birth", {}) or {}).get("contracts", ())
            if isinstance(x, Mapping) and x.get("status") == "DISCRIMINATING_OBSERVABLE_CONTRACT_BORN"
        }
        seen: set[str] = set()
        for row in rows:
            cid = str(row.get("candidate_id", "")).strip()
            embedded = str(row.get("digest", ""))
            if not cid or cid in seen:
                raise ValueError("bulk observable commit requires unique non-empty candidate_id")
            seen.add(cid)
            if row.get("schema") != "phi-discriminating-observable-birth/v1" or row.get("status") != "DISCRIMINATING_OBSERVABLE_CONTRACT_BORN":
                raise ValueError(f"invalid discriminating observable contract for {cid}")
            if not _sha256_hex(embedded) or embedded != digest_payload({k: v for k, v in row.items() if k != "digest"}):
                raise ValueError(f"discriminating observable contract digest mismatch for {cid}")
            if row.get("world_result_observed") is not False or row.get("world_data_used") is not False or row.get("provider_selected") is not False:
                raise ValueError(f"observable birth must precede provider/world result for {cid}")
            if cid not in authoritative or str(authoritative[cid].get("digest", "")) != embedded:
                raise ValueError(f"stale or non-authoritative discriminating observable contract for {cid}")
        state = _load_state(self.state_path)
        existing = {
            str(x.get("candidate_id", "")): dict(x)
            for x in state.get("candidate_discriminating_observable_contracts", ())
            if isinstance(x, Mapping) and str(x.get("candidate_id", "")).strip()
        }
        full_authoritative_sync = set(seen) == set(authoritative)
        if full_authoritative_sync:
            existing = {str(row["candidate_id"]): row for row in rows}
        else:
            for row in rows:
                existing[str(row["candidate_id"])] = row
        state["candidate_discriminating_observable_contracts"] = [existing[cid] for cid in sorted(existing)]
        committed = _atomic_write_state(self.state_path, state)
        return {
            "status": "DISCRIMINATING_OBSERVABLE_CONTRACT_PORTFOLIO_COMMITTED",
            "committed_count": len(rows),
            "portfolio_count": len(committed.get("candidate_discriminating_observable_contracts", ())),
            "state_digest": committed.get("digest"),
            "scientific_promotion_allowed": False,
            "world_evidence_added": False,
        }


    @_serialized('self')
    def commit_candidate_measurement_projection_contracts(self, receipts: Sequence[Mapping[str, Any]]) -> Mapping[str, Any]:
        """Persist typed measurement-projection proofs or explicit blocked gaps atomically."""
        rows = [dict(x) for x in receipts]
        if not rows:
            state = _load_state(self.state_path)
            return {"status": "NO_MEASUREMENT_PROJECTION_CONTRACTS_TO_COMMIT", "committed_count": 0, "state_digest": state.get("digest")}
        from source.organs.observations.source_capabilities import prove_typed_measurement_projection_portfolio
        authoritative_portfolio = prove_typed_measurement_projection_portfolio(self.root)
        authoritative = {
            str(x.get("candidate_id", "")): dict(x)
            for x in authoritative_portfolio.get("contracts", ())
            if isinstance(x, Mapping) and str(x.get("candidate_id", "")).strip()
        }
        seen: set[str] = set()
        for row in rows:
            cid = str(row.get("candidate_id", "")).strip()
            embedded = str(row.get("digest", ""))
            if not cid or cid in seen:
                raise ValueError("bulk measurement projection commit requires unique non-empty candidate_id")
            seen.add(cid)
            if row.get("schema") != "phi-typed-measurement-projection/v1":
                raise ValueError(f"invalid measurement projection schema for {cid}")
            if row.get("status") not in {"TYPED_MEASUREMENT_PROJECTION_PROVEN", "TYPED_MEASUREMENT_PROJECTION_BLOCKED"}:
                raise ValueError(f"invalid measurement projection status for {cid}")
            if not _sha256_hex(embedded) or embedded != digest_payload({k: v for k, v in row.items() if k != "digest"}):
                raise ValueError(f"measurement projection digest mismatch for {cid}")
            if cid not in authoritative or str(authoritative[cid].get("digest", "")) != embedded:
                raise ValueError(f"stale or non-authoritative measurement projection contract for {cid}")
            if row.get("world_data_used") is not False or row.get("scientific_promotion_allowed") is not False:
                raise ValueError(f"measurement projection must remain pre-world and non-promotional for {cid}")
        state = _load_state(self.state_path)
        existing = {
            str(x.get("candidate_id", "")): dict(x)
            for x in state.get("candidate_measurement_projection_contracts", ())
            if isinstance(x, Mapping) and str(x.get("candidate_id", "")).strip()
        }
        full_authoritative_sync = set(seen) == set(authoritative)
        if full_authoritative_sync:
            existing = {str(row["candidate_id"]): row for row in rows}
        else:
            for row in rows:
                existing[str(row["candidate_id"])] = row
        state["candidate_measurement_projection_contracts"] = [existing[cid] for cid in sorted(existing)]
        committed = _atomic_write_state(self.state_path, state)
        return {
            "status": "MEASUREMENT_PROJECTION_CONTRACT_PORTFOLIO_COMMITTED",
            "committed_count": len(rows),
            "portfolio_count": len(committed.get("candidate_measurement_projection_contracts", ())),
            "proven_count": sum(1 for x in committed.get("candidate_measurement_projection_contracts", ()) if x.get("status") == "TYPED_MEASUREMENT_PROJECTION_PROVEN"),
            "state_digest": committed.get("digest"),
            "scientific_promotion_allowed": False,
            "world_evidence_added": False,
        }

    @_serialized('self')
    def commit_research_local_unknown_variables(self, receipts: Sequence[Mapping[str, Any]]) -> Mapping[str, Any]:
        """Persist stable names for unresolved variables without promoting them to axes."""
        rows = [dict(x) for x in receipts]
        if not rows:
            state = _load_state(self.state_path)
            return {"status": "NO_RESEARCH_LOCAL_UNKNOWNS_TO_COMMIT", "committed_count": 0, "state_digest": state.get("digest")}
        from source.organs.observations.source_capabilities import _frontier_rows, _frontier_row_count, derive_research_local_unknown_variable_contract
        frontier = {
            str(x.get("candidate_id", "")): x
            for x in _frontier_rows(self.root, limit=max(1, _frontier_row_count(self.root)))
            if str(x.get("candidate_id", "")).strip()
        }
        state = _load_state(self.state_path)
        typed = {
            str(x.get("candidate_id", ""))
            for x in state.get("hypothesis_materializations", ())
            if isinstance(x, Mapping) and str(x.get("candidate_id", "")).strip()
        }
        existing = {
            str(x.get("candidate_id", "")): dict(x)
            for x in state.get("research_local_unknown_variables", ())
            if isinstance(x, Mapping) and str(x.get("candidate_id", "")).strip()
        }
        seen: set[str] = set()
        for row in rows:
            cid = str(row.get("candidate_id", "")).strip()
            if not cid or cid in seen:
                raise ValueError("bulk unknown-variable commit requires unique non-empty candidate_id")
            seen.add(cid)
            if cid not in typed:
                raise ValueError(f"unknown variable may be persisted only after typed hypothesis materialization: {cid}")
            if row.get("schema") != "phi-research-local-unknown-variable/v1" or row.get("status") != "SYMBOLIZED_RESEARCH_LOCAL_UNKNOWN":
                raise ValueError(f"invalid research-local unknown-variable contract for {cid}")
            embedded = str(row.get("digest", ""))
            if not _sha256_hex(embedded) or embedded != digest_payload({k: v for k, v in row.items() if k != "digest"}):
                raise ValueError(f"unknown-variable digest mismatch for {cid}")
            source = frontier.get(cid)
            if source is None:
                raise ValueError(f"candidate not found in active frontier: {cid}")
            authoritative = derive_research_local_unknown_variable_contract(source)
            if str(authoritative.get("digest", "")) != embedded:
                raise ValueError(f"stale or non-authoritative unknown-variable contract for {cid}")
            if (row.get("claim_boundary") or {}).get("canonical_axis_created") is not False:
                raise ValueError(f"research-local unknown may not create a canonical axis: {cid}")
            existing[cid] = row
        state["research_local_unknown_variables"] = [existing[cid] for cid in sorted(existing)]
        committed = _atomic_write_state(self.state_path, state)
        return {
            "status": "RESEARCH_LOCAL_UNKNOWN_VARIABLE_PORTFOLIO_COMMITTED",
            "committed_count": len(rows),
            "portfolio_count": len(committed.get("research_local_unknown_variables", ())),
            "state_digest": committed.get("digest"),
            "canonical_axis_created": False,
            "scientific_promotion_allowed": False,
        }


    @_serialized('self')
    def commit_candidate_prediction_freeze_obligations(self, receipts: Sequence[Mapping[str, Any]]) -> Mapping[str, Any]:
        """Persist the exact prediction-freeze debt for provider-realized theories.

        This never manufactures a prediction. A work item is admissible only when
        it references the currently committed provider-realization contract for the
        same candidate and remains explicitly non-promotional.
        """
        rows = [dict(x) for x in receipts]
        state = _load_state(self.state_path)
        projections = {
            str(x.get("candidate_id", "")): dict(x)
            for x in state.get("candidate_measurement_projection_contracts", ())
            if isinstance(x, Mapping) and x.get("status") == "TYPED_MEASUREMENT_PROJECTION_PROVEN"
        }
        existing = {
            str(x.get("candidate_id", "")): dict(x)
            for x in state.get("candidate_prediction_freeze_obligations", ())
            if isinstance(x, Mapping) and str(x.get("candidate_id", "")).strip()
        }
        for row in rows:
            cid = str(row.get("candidate_id", "")).strip()
            embedded = str(row.get("digest", ""))
            if row.get("schema") != "phi-provider-realized-prediction-freeze-work-item/v1" or not cid:
                raise ValueError("invalid prediction-freeze work item")
            if not _sha256_hex(embedded) or embedded != digest_payload({k: v for k, v in row.items() if k != "digest"}):
                raise ValueError(f"prediction-freeze work item digest mismatch for {cid}")
            projection = projections.get(cid)
            if projection is None:
                raise ValueError(f"prediction-freeze obligation requires a proven provider realization: {cid}")
            if str(row.get("provider_realization_contract_digest", "")) != str(projection.get("digest", "")):
                raise ValueError(f"stale prediction-freeze provider realization for {cid}")
            if row.get("world_data_used_to_create_worklist") is not False or row.get("scientific_promotion_allowed") is not False:
                raise ValueError(f"prediction-freeze obligation must remain pre-world/non-promotional: {cid}")
            existing[cid] = row
        state["candidate_prediction_freeze_obligations"] = [existing[cid] for cid in sorted(existing)]
        committed = _atomic_write_state(self.state_path, state)
        return {
            "status": "CANDIDATE_PREDICTION_FREEZE_OBLIGATIONS_COMMITTED",
            "committed_count": len(rows),
            "portfolio_count": len(committed.get("candidate_prediction_freeze_obligations", ())),
            "frozen_prediction_qualified_count": sum(
                x.get("frozen_prediction_qualified") is True
                for x in committed.get("candidate_prediction_freeze_obligations", ())
                if isinstance(x, Mapping)
            ),
            "state_digest": committed.get("digest"),
            "scientific_promotion_allowed": False,
        }


    @_serialized('self')
    def commit_candidate_prediction_invention_attempts(self, receipts: Sequence[Mapping[str, Any]]) -> Mapping[str, Any]:
        """Persist research-local prediction-bridge invention attempts append-only by candidate.

        These receipts may expose a typed bridge debt or a structurally ready route,
        but cannot themselves create a numeric prediction, WORLD evidence or promotion.
        """
        rows = [dict(x) for x in receipts]
        state = _load_state(self.state_path)
        work = {
            str(x.get("candidate_id", "")): dict(x)
            for x in state.get("candidate_prediction_freeze_obligations", ())
            if isinstance(x, Mapping) and str(x.get("candidate_id", "")).strip()
        }
        existing = {
            str(x.get("candidate_id", "")): dict(x)
            for x in state.get("candidate_prediction_invention_attempts", ())
            if isinstance(x, Mapping) and str(x.get("candidate_id", "")).strip()
        }
        for row in rows:
            cid = str(row.get("candidate_id", "")).strip(); embedded = str(row.get("digest", ""))
            if row.get("schema") != "phi-prediction-bridge-invention-attempt/v1" or not cid:
                raise ValueError("invalid prediction bridge invention attempt")
            if not _sha256_hex(embedded) or embedded != digest_payload({k: v for k, v in row.items() if k != "digest"}):
                raise ValueError(f"prediction bridge invention digest mismatch for {cid}")
            current = work.get(cid)
            if current is None or str(row.get("prediction_freeze_work_item_digest", "")) != str(current.get("digest", "")):
                raise ValueError(f"prediction bridge invention must bind current prediction-freeze work item: {cid}")
            if row.get("world_target_values_used") is not False or row.get("scientific_promotion_allowed") is not False:
                raise ValueError(f"prediction bridge invention must remain pre-world/non-promotional: {cid}")
            if (row.get("claim_boundary") or {}).get("unvalidated_bridge_is_numeric_prediction") is not False:
                raise ValueError(f"unvalidated prediction bridge cannot be numeric prediction: {cid}")
            existing[cid] = row
        state["candidate_prediction_invention_attempts"] = [existing[cid] for cid in sorted(existing)]
        committed = _atomic_write_state(self.state_path, state)
        return {
            "status": "CANDIDATE_PREDICTION_BRIDGE_INVENTION_ATTEMPTS_COMMITTED",
            "committed_count": len(rows),
            "portfolio_count": len(committed.get("candidate_prediction_invention_attempts", ())),
            "unresolved_bridge_count": sum(
                x.get("frozen_prediction_created") is not True
                for x in committed.get("candidate_prediction_invention_attempts", ()) if isinstance(x, Mapping)
            ),
            "state_digest": committed.get("digest"),
            "numeric_prediction_fabricated": False,
            "scientific_promotion_allowed": False,
        }

    @_serialized('self')
    def commit_candidate_native_evidence_acquisition_attempts(self, receipts: Sequence[Mapping[str, Any]]) -> Mapping[str, Any]:
        """Persist candidate-native acquisition receipts without converting transport into evidence.

        Successful materialization only makes the declared dataset available for
        rebinding.  Failed transport is retained as negative operational knowledge.
        Neither outcome creates a frozen prediction, WORLD attestation or promotion.
        """
        rows = [dict(x) for x in receipts]
        state = _load_state(self.state_path)
        history = [dict(x) for x in state.get("candidate_native_evidence_acquisition_attempts", ()) if isinstance(x, Mapping)]
        seen = {str(x.get("digest", "")) for x in history}
        added = 0
        for row in rows:
            cid = str(row.get("candidate_id", "")).strip(); embedded = str(row.get("digest", ""))
            if row.get("schema") != "phi-candidate-native-evidence-acquisition/v1" or not cid:
                raise ValueError("invalid candidate-native evidence acquisition receipt")
            if not _sha256_hex(embedded) or embedded != digest_payload({k: v for k, v in row.items() if k != "digest"}):
                raise ValueError(f"candidate-native evidence acquisition digest mismatch for {cid}")
            if row.get("frozen_prediction_created") is not False or row.get("world_attestation_created") is not False:
                raise ValueError(f"acquisition may not create prediction/WORLD evidence: {cid}")
            if row.get("scientific_promotion_allowed") is not False:
                raise ValueError(f"acquisition may not promote science: {cid}")
            if embedded in seen:
                continue
            history.append(row); seen.add(embedded); added += 1
        state["candidate_native_evidence_acquisition_attempts"] = history
        committed = _atomic_write_state(self.state_path, state)
        return {
            "status": "CANDIDATE_NATIVE_EVIDENCE_ACQUISITION_ATTEMPTS_COMMITTED",
            "submitted_count": len(rows),
            "new_receipt_count": added,
            "receipt_count": len(committed.get("candidate_native_evidence_acquisition_attempts", ())),
            "ready_for_rebinding_count": sum(
                x.get("candidate_native_evidence_ready") is True
                for x in committed.get("candidate_native_evidence_acquisition_attempts", ()) if isinstance(x, Mapping)
            ),
            "state_digest": committed.get("digest"),
            "world_attestation_created": False,
            "scientific_promotion_allowed": False,
        }

    @_serialized('self')
    def commit_candidate_epistemic_passports(self, receipts: Sequence[Mapping[str, Any]]) -> Mapping[str, Any]:
        """Append digest-linked passport revisions; prior scientific state is never deleted."""
        rows = [dict(x) for x in receipts]
        state = _load_state(self.state_path)
        history = [dict(x) for x in state.get("candidate_epistemic_passports", ()) if isinstance(x, Mapping)]
        existing_digests = {str(x.get("digest", "")) for x in history}
        by_candidate: dict[str, list[Mapping[str, Any]]] = {}
        for row in history:
            by_candidate.setdefault(str(row.get("candidate_id", "")), []).append(row)
        added = 0
        for row in rows:
            cid = str(row.get("candidate_id", "")).strip()
            embedded = str(row.get("digest", ""))
            if row.get("schema") != "phi-candidate-epistemic-passport/v1" or not cid:
                raise ValueError("invalid candidate epistemic passport")
            if not _sha256_hex(embedded) or embedded != digest_payload({k: v for k, v in row.items() if k != "digest"}):
                raise ValueError(f"candidate passport digest mismatch for {cid}")
            if embedded in existing_digests:
                continue
            prior = sorted(by_candidate.get(cid, ()), key=lambda x: int(x.get("revision_index", 0)))
            expected_revision = len(prior)
            expected_previous = str(prior[-1].get("digest", "")) if prior else None
            if type(row.get("revision_index")) is not int or row["revision_index"] != expected_revision:
                raise ValueError(f"candidate passport revision mismatch for {cid}")
            if (row.get("previous_passport_digest") or None) != (expected_previous or None):
                raise ValueError(f"candidate passport lineage mismatch for {cid}")
            if (row.get("claim_boundary") or {}).get("failed_experiment_erases_candidate_history") is not False:
                raise ValueError(f"candidate passport may not erase negative history: {cid}")
            history.append(row); by_candidate.setdefault(cid, []).append(row); existing_digests.add(embedded); added += 1
        state["candidate_epistemic_passports"] = sorted(history, key=lambda r: (str(r.get("candidate_id", "")), int(r.get("revision_index", 0))))
        committed = _atomic_write_state(self.state_path, state)
        return {
            "status": "CANDIDATE_EPISTEMIC_PASSPORT_HISTORY_COMMITTED",
            "submitted_count": len(rows),
            "new_revision_count": added,
            "passport_snapshot_count": len(committed.get("candidate_epistemic_passports", ())),
            "candidate_count_with_passport": len({str(x.get("candidate_id", "")) for x in committed.get("candidate_epistemic_passports", ()) if isinstance(x, Mapping)}),
            "state_digest": committed.get("digest"),
            "prior_revisions_deleted": False,
        }

    @_serialized('self')
    def commit_theory_junction_residuals(self, receipts: Sequence[Mapping[str, Any]]) -> Mapping[str, Any]:
        """Persist unresolved theory interfaces as research-local ζ_j objects."""
        rows = [dict(x) for x in receipts]
        state = _load_state(self.state_path)
        existing = {
            str(x.get("junction_id", "")): dict(x)
            for x in state.get("theory_junction_residuals", ())
            if isinstance(x, Mapping) and str(x.get("junction_id", "")).strip()
        }
        for row in rows:
            jid = str(row.get("junction_id", "")).strip(); embedded = str(row.get("digest", ""))
            if row.get("schema") != "phi-theory-junction-residual/v1" or not jid:
                raise ValueError("invalid theory junction residual")
            if not _sha256_hex(embedded) or embedded != digest_payload({k: v for k, v in row.items() if k != "digest"}):
                raise ValueError(f"theory junction digest mismatch for {jid}")
            if row.get("world_data_used") is not False or row.get("canonical_axis_created") is not False:
                raise ValueError(f"theory junction must remain pre-world and research-local: {jid}")
            existing[jid] = row
        state["theory_junction_residuals"] = [existing[jid] for jid in sorted(existing)]
        committed = _atomic_write_state(self.state_path, state)
        return {
            "status": "THEORY_JUNCTION_RESIDUALS_COMMITTED",
            "committed_count": len(rows),
            "junction_count": len(committed.get("theory_junction_residuals", ())),
            "state_digest": committed.get("digest"),
            "canonical_axis_created": False,
            "scientific_promotion_allowed": False,
        }

    @_serialized('self')
    def advance_theory_junction_frontier(self, *, step_budget: int = 64) -> Mapping[str, Any]:
        """Advance the append-only theory-pair dovetail by a finite execution budget."""
        if type(step_budget) is not int:
            raise ValueError("step_budget must be an integer")
        steps = step_budget
        if steps < 0:
            raise ValueError("step_budget must be non-negative")
        from source.organs.observations.source_capabilities import _frontier_rows, _frontier_row_count, derive_theory_junction_residual_contract
        state = _load_state(self.state_path)
        current_ids = sorted({
            str(x.get("candidate_id", ""))
            for x in state.get("candidate_discriminating_observable_contracts", ())
            if isinstance(x, Mapping) and str(x.get("candidate_id", "")).strip()
        })
        scheduler = dict(state.get("theory_junction_scheduler") or {})
        birth_order = [str(x) for x in scheduler.get("theory_birth_order", ()) if str(x)]
        for cid in current_ids:
            if cid not in birth_order:
                birth_order.append(cid)
        cursor = dict(scheduler.get("pair_cursor") or {"max_index_shell": 1, "left_index": 0, "visits": 0, "completed_shells": 0})
        frontier = {
            str(row.get("candidate_id", "")): row
            for row in _frontier_rows(self.root, limit=max(1, _frontier_row_count(self.root)))
            if str(row.get("candidate_id", "")) in set(birth_order)
        }
        observable = {
            str(row.get("candidate_id", "")): row
            for row in state.get("candidate_discriminating_observable_contracts", ())
            if isinstance(row, Mapping)
        }
        junctions = {
            str(x.get("junction_id", "")): dict(x)
            for x in state.get("theory_junction_residuals", ())
            if isinstance(x, Mapping) and str(x.get("junction_id", "")).strip()
        }
        before = int(scheduler.get("steps_executed", 0)); visits_before = int(cursor.get("visits", 0)); new_ids: list[str] = []
        for _ in range(steps):
            n = len(birth_order); shell = max(1, int(cursor.get("max_index_shell", 1))); left = max(0, int(cursor.get("left_index", 0)))
            if shell >= n:
                break
            if left >= shell:
                left = 0
            a, b = birth_order[left], birth_order[shell]
            if a not in frontier or b not in frontier:
                break  # preserve cursor until both source objects are available
            if a in frontier and b in frontier:
                receipt = derive_theory_junction_residual_contract(
                    frontier[a], frontier[b],
                    left_observable_contract=observable.get(a), right_observable_contract=observable.get(b),
                )
                jid = str(receipt.get("junction_id", "")).strip()
                if (not jid or receipt.get("schema") != "phi-theory-junction-residual/v1"
                    or receipt.get("digest") != digest_payload({k:v for k,v in receipt.items() if k != "digest"})
                    or receipt.get("world_data_used") is not False or receipt.get("canonical_axis_created") is not False):
                    raise ValueError("invalid theory junction receipt; cursor unchanged")
                if jid not in junctions:
                    junctions[jid] = receipt; new_ids.append(jid)
            cursor["visits"] = int(cursor.get("visits", 0)) + 1
            left += 1
            if left >= shell:
                cursor["completed_shells"] = int(cursor.get("completed_shells", 0)) + 1; shell += 1; left = 0
            cursor["max_index_shell"], cursor["left_index"] = shell, left
            scheduler["steps_executed"] = int(scheduler.get("steps_executed", 0)) + 1
        scheduler["theory_birth_order"] = birth_order
        scheduler["pair_cursor"] = cursor
        scheduler["fixed_global_step_ceiling"] = None
        scheduler["new_theory_birth_extends_space"] = True
        scheduler["unmaterialized_pair_is_false"] = False
        state["theory_junction_scheduler"] = scheduler
        state["theory_junction_residuals"] = [junctions[jid] for jid in sorted(junctions)]
        committed = _atomic_write_state(self.state_path, state)
        return {
            "status": "THEORY_JUNCTION_DOVETAIL_ADVANCED",
            "requested_step_budget": steps,
            "steps_before": before,
            "steps_after": int(scheduler.get("steps_executed", 0)),
            "pair_visits_added": int(cursor.get("visits", 0)) - visits_before,
            "new_junction_count": len(new_ids),
            "new_junction_ids": new_ids,
            "working_theory_birth_order_count": len(birth_order),
            "current_finite_pair_count": len(birth_order) * (len(birth_order) - 1) // 2,
            "fixed_global_step_ceiling": None,
            "state_digest": committed.get("digest"),
            "scientific_promotion_allowed": False,
        }

    @_serialized('self')
    def commit_hypothesis_materialization(self, hypothesis: Mapping[str, Any]) -> Mapping[str, Any]:
        row=dict(hypothesis)
        if row.get("scientific_promotion") is True or row.get("scientific_promotion_allowed") is True or row.get("new_law_established") is True:
            raise ValueError("hypothesis materialization cannot establish law truth")
        if row.get("status") != "TYPED_RELATIONAL_HYPOTHESIS_MATERIALIZED": raise ValueError("only materialized typed relational hypotheses may be persisted")
        embedded=str(row.get("digest",""))
        if not _sha256_hex(embedded) or embedded != digest_payload({k:v for k,v in row.items() if k!="digest"}): raise ValueError("hypothesis materialization digest mismatch")
        state=_load_state(self.state_path); rows=list(state.get("hypothesis_materializations",()))
        cid=str(row.get("candidate_id",""));
        if not cid.strip(): raise ValueError("candidate_id required")
        rows=[old for old in rows if str(old.get("candidate_id",""))!=cid]; rows.append(row)
        state["hypothesis_materializations"]=sorted(rows,key=lambda r:str(r.get("candidate_id","")))
        return _atomic_write_state(self.state_path,state)

    def seed_universal_proof_mechanisms(self) -> Mapping[str, Any]:
        """Persist the canonical domain-neutral proof mechanisms in common knowledge memory."""
        return self.proof_mechanism_memory.seed_canonical(state_path=self.state_path)

    def get_universal_proof_mechanisms(self) -> Mapping[str, Any]:
        return self.proof_mechanism_memory.view(state_path=self.state_path)

    def commit_universal_proof_mechanism(self, receipt: Mapping[str, Any]) -> Mapping[str, Any]:
        return self.proof_mechanism_memory.commit(receipt, state_path=self.state_path)

    def state(self) -> Mapping[str, Any]:
        return _load_state(self.state_path)


__all__ = [
    "KERNEL_OWNER_ID", "WORLD_ATTESTATION_OWNER_ID", "AXIS_LIFECYCLE_OWNER_ID",
    "DOMAIN_ONTOGENESIS_OWNER_ID", "CROSS_DOMAIN_BRIDGE_OWNER_ID", "OWNER_AXIS_BINDING_OWNER_ID", "CANDIDATE_WORLD_BINDING_OWNER_ID",
    "WorldAttestationOwner", "AxisLifecycleOwner", "DomainOntogenesisOwner",
    "CrossDomainBridgeOwner", "OwnerAxisBindingOwner", "CandidateWorldBindingOwner", "UniversalProofMechanismMemoryOwner", "KnowledgeEvolutionKernel",
]
