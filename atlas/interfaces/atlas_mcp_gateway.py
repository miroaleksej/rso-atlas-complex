#!/usr/bin/env python3
"""Thin MCP gateway for the existing Atlas / Phi-Compiler organism.

The gateway owns transport and response shaping only. Scientific algorithms,
owner routing, representation birth, axis birth, hypothesis handling and
resident learning remain owned by the existing Atlas core.

The official MCP Python SDK is intentionally NOT vendored into this clean
distribution. Install it in the runtime environment with
`python -m pip install "mcp>=2.2,<3"` or `python -m pip install -e ".[mcp]"`.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Mapping, Sequence

# A clean/sealed distribution must not be mutated merely by importing Atlas.
# Set this before importing any Atlas modules so Python cannot create __pycache__
# entries inside the distribution tree.
sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from source.lawspace.api import LawSpaceAPI
from source.organs.foundation.schema import digest_payload
from source.organs.research.research_cycle import PersistentResearchPortfolioOwner

GATEWAY_VERSION = "2.2.0"
DISTRIBUTION_ID = "DISTRIBUTION_MANIFEST_REQUIRED"


def _read_json(path: Path) -> Mapping[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    if not isinstance(data, dict):
        raise ValueError(f"expected JSON object: {path}")
    return data


def _compact_research_receipt(receipt: Mapping[str, Any]) -> dict[str, Any]:
    """Return a bounded, model-readable view without changing the core receipt."""
    cycle = dict(receipt.get("research_cycle") or {})
    typed = dict(receipt.get("semantic_typed_ir") or {})
    competitive = dict(cycle.get("competitive_set") or {})
    info_gain = dict(cycle.get("information_gain") or {})
    experiment = dict(cycle.get("experiment") or {})
    representation = dict(receipt.get("representation_invention") or {})
    primitive = dict(receipt.get("primitive_synthesis") or {})
    open_world = dict(receipt.get("open_world") or {})
    learned_action = dict(receipt.get("learned_world_action") or {})
    heartbeat = dict(receipt.get("resident_heartbeat") or {})
    formal = dict(receipt.get("formal_mathematical_verification") or {})
    handoff = dict(receipt.get("formal_kernel_handoff") or {})
    external_attestation = dict(receipt.get("external_formal_kernel_attestation") or {})
    counterexamples = [dict(x) for x in (receipt.get("counterexample_search_receipts") or ()) if isinstance(x, Mapping)]
    proof_memory = dict(receipt.get("universal_proof_mechanism_memory") or {})
    portfolio = dict(receipt.get("persistent_portfolio") or cycle.get("persistent_portfolio") or {})

    candidates = []
    for row in competitive.get("candidates") or ():
        if isinstance(row, Mapping):
            candidates.append({
                "candidate_id": row.get("candidate_id"),
                "owner_id": row.get("owner_id") or row.get("source_owner_id"),
                "domain_id": row.get("domain_id"),
                "status": row.get("status"),
            })

    return {
        "schema": "atlas-mcp-research-view/v1",
        "gateway_version": GATEWAY_VERSION,
        "core_receipt_digest": receipt.get("digest"),
        "status": receipt.get("status"),
        "question": receipt.get("question"),
        "next_required_external_input": receipt.get("next_required_external_input"),
        "semantic_typed_ir": {
            "status": typed.get("status"),
            "required_domains": typed.get("required_domains"),
            "target_axis_ids": typed.get("target_axis_ids"),
            "required_observables": typed.get("required_observables"),
            "capability_gap_detected": typed.get("capability_gap_detected"),
            "digest": typed.get("digest"),
        },
        "research_cycle": {
            "status": cycle.get("status"),
            "digest": cycle.get("digest"),
            "gates": cycle.get("gates"),
            "competitive_set_status": competitive.get("status"),
            "candidate_count": len(candidates),
            "candidates": candidates[:20],
            "information_gain_status": info_gain.get("status"),
            "selected_experiment_id": experiment.get("selected_experiment_id"),
        },
        "representation_invention": {
            "status": representation.get("status"),
            "digest": representation.get("digest"),
            "claim_boundary": representation.get("claim_boundary"),
            "representation_signature": representation.get("representation_signature")
                or representation.get("generated_representation_signature"),
        },
        "primitive_synthesis": {
            "status": primitive.get("status"),
            "digest": primitive.get("digest"),
            "claim_boundary": primitive.get("claim_boundary"),
        },
        "open_world": {
            "status": open_world.get("status"),
            "digest": open_world.get("digest"),
        },
        "learned_world_action": {
            "status": learned_action.get("status"),
            "selected_action": learned_action.get("selected_action"),
            "digest": learned_action.get("digest"),
        },
        "resident_heartbeat": {
            "status": heartbeat.get("status"),
            "digest": heartbeat.get("digest"),
        },
        "formal_mathematical_verification": {
            "status": formal.get("status"),
            "verified": formal.get("verified"),
            "proof_obligation_count": len(formal.get("proof_obligations") or ()),
            "digest": formal.get("digest"),
        },
        "formal_kernel_handoff": {
            "status": handoff.get("status"),
            "target_kernel": handoff.get("target_kernel"),
            "digest": handoff.get("digest"),
        },
        "external_formal_kernel_attestation": {
            "status": external_attestation.get("status"),
            "external_attestation_accepted": external_attestation.get("external_attestation_accepted"),
            "locally_kernel_verified": external_attestation.get("locally_kernel_verified"),
            "kernel_replay_evidence_count": external_attestation.get("kernel_replay_evidence_count"),
            "digest": external_attestation.get("digest"),
        },
        "counterexample_search": {
            "search_count": len(counterexamples),
            "counterexample_count": sum(1 for x in counterexamples if x.get("counterexample_found") is True),
        },
        "universal_proof_mechanism_memory": {
            "owner_id": proof_memory.get("owner_id"),
            "mechanism_count": proof_memory.get("mechanism_count"),
            "mechanism_ids": proof_memory.get("mechanism_ids"),
            "digest": proof_memory.get("digest"),
        },
        "scientific_discovery_frontier": {
            "sealed_discovery_count": portfolio.get("sealed_discovery_count", 0),
            "discovery_lane_candidate_id": portfolio.get("discovery_lane_candidate_id"),
            "active_discovery_obligations": list(portfolio.get("active_discovery_obligations") or ())[:4],
            "discovery_is_independent_world_evidence": False,
            "universe_exhaustively_searched": False,
        },
        "claim_boundary": receipt.get("claim_boundary"),
    }


def _compact_campaign_receipt(receipt: Mapping[str, Any]) -> dict[str, Any]:
    last = receipt.get("last_research_receipt")
    return {
        "schema": "atlas-mcp-open-ended-campaign-view/v1",
        "gateway_version": GATEWAY_VERSION,
        "campaign_digest": receipt.get("digest"),
        "status": receipt.get("status"),
        "question": receipt.get("question"),
        "terminal": receipt.get("terminal"),
        "terminal_reason": receipt.get("terminal_reason"),
        "slice_budget": receipt.get("slice_budget"),
        "slices_executed": receipt.get("slices_executed"),
        "unique_candidate_count_observed": receipt.get("unique_candidate_count_observed"),
        "unique_research_local_axis_count_observed": receipt.get("unique_research_local_axis_count_observed"),
        "operation_alphabet_count_observed": receipt.get("operation_alphabet_count_observed"),
        "slice_receipts": list(receipt.get("slice_receipts") or ()),
        "continuation": dict(receipt.get("continuation") or {}),
        "last_research": _compact_research_receipt(last) if isinstance(last, Mapping) else None,
        "claim_boundary": receipt.get("claim_boundary"),
    }


def _compact_dynamics_receipt(receipt: Mapping[str, Any]) -> dict[str, Any]:
    """Lossless identity/boundary summary of the existing dynamics owner.

    Exact equations and proofs remain obtainable with detail_level='full'.
    """
    study = dict(receipt.get('executed_research') or {})
    candidate = dict(study.get('generated_candidate') or {})
    space = dict(study.get('grounded_relation_space') or {})
    memory = dict(study.get('persistent_external_memory') or {})
    routing = dict(receipt.get('method_choice') or {})
    return {
        'schema': 'atlas-mcp-dynamics-research-view/v1',
        'gateway_version': GATEWAY_VERSION,
        'status': receipt.get('status'),
        'core_receipt_digest': receipt.get('digest'),
        'research_digest': receipt.get('research_digest'),
        'executed_method': receipt.get('executed_method'),
        'method_choice': {'status':routing.get('primary_route_status'),
                          'selected_primary_method':routing.get('selected_primary_method'),
                          'decision_authority':routing.get('decision_authority')},
        'dynamics_status': study.get('status'),
        'generated_candidate_id': candidate.get('candidate_id'),
        'generated_candidate_digest': candidate.get('digest'),
        'born_integrals': list(study.get('semantic_first_integral_birth') or ())[:10],
        'born_axes': list(study.get('new_derived_axes') or ())[:20],
        'open_proof_obligations': list(candidate.get('proof_obligations') or ())[:20],
        'open_frontier': list(space.get('open_frontier') or ())[:20],
        'mathematical_next_action': study.get('selected_next_action'),
        'external_action_selection_pending': bool(
            (study.get('external_research_navigation') or {}).get('external_decision_executed') is False),
        'preaction_mathematical_navigation': study.get('preaction_mathematical_navigation'),
        'persistent_external_memory': memory,
        'scientific_computation': study.get('scientific_computation'),
        'sealed_archives_modified': study.get('sealed_archives_modified'),
        'scientific_law_established': receipt.get('scientific_law_established'),
        'claim_boundary': study.get('claim_boundary'),
    }


class AtlasMCPBridge:
    """Protocol-neutral bridge used by MCP tools and local smoke tests."""

    def __init__(self, root: str | Path = ROOT) -> None:
        self.root = Path(root).resolve()
        self.api = LawSpaceAPI(self.root)

    @staticmethod
    def _bounded_limit(limit: int) -> int:
        return max(1, min(int(limit), 50))

    def scientific_state(self, *, verify_replay: bool = False) -> dict[str, Any]:
        """Read the authoritative external portfolio, not a MCP shadow state."""
        portfolio = PersistentResearchPortfolioOwner(self.api.runtime)
        state, replay = portfolio.gateway_snapshot(verify_replay=verify_replay)
        journal = state.get("scientific_event_journal") or {}
        # The producer outbox is not a second scientific truth registry.
        # Expose unapplied reports so an interrupted research cycle can resume.
        from source.organs.research.long_horizon_scientific_cycle import LongHorizonSessionLedgerOwner
        source = LongHorizonSessionLedgerOwner(
            self.api.runtime.external_state_path("phi_long_horizon_session")
        ).load()
        committed_report_digests = {str(row.get("digest")) for row in state.get("world_receipts", ())}
        pending_reports = [row for row in source.get("candidate_world_receipts", ())
                           if str(row.get("digest")) not in committed_report_digests]
        sealed_findings = portfolio.verified_discovery_frontier()
        archived_ids = {str(cid) for cid in state.get("entries", {})}
        result = {
            "schema": "atlas-scientific-state-cursor/v1",
            "sealed_discovery_count": len(sealed_findings),
            "sealed_discovery_uncommitted_count": sum(
                row["candidate_id"] not in archived_ids for row in sealed_findings),
            "status": ("JOURNALED_SCIENTIFIC_STATE" if journal else
                       "LEGACY_STATE_WITHOUT_EVENT_PROVENANCE" if state.get("digest")
                       else "FRESH_SCIENTIFIC_STATE"),
            "state_digest": state.get("digest"),
            "revision_token": state.get("digest") or "ATLAS_EMPTY_PORTFOLIO",
            "event_head": journal.get("head"),
            "event_count": len(journal.get("events", ())),
            "research_epoch": state.get("epoch", 0),
            "candidate_count": len(state.get("entries", {})),
            "world_receipt_count": len(state.get("world_receipts", ())),
            "experimental_outbox_count": len(source.get("candidate_world_receipts", ())),
            "experimental_outbox_pending_count": len(pending_reports),
            "experimental_outbox_is_world_attestation": False,
            "scientific_computation_count": len(state.get("scientific_computations", ())),
            "canonical_law_promotion_executed": False,
        }
        if verify_replay:
            result["replay"] = replay
        return result

    def system_status(self, *, include_contracts: bool = False) -> dict[str, Any]:
        release = dict(_read_json(self.root / "RELEASE_MANIFEST.json"))
        capabilities = dict(_read_json(self.root / "capabilities.json"))
        distribution = dict(_read_json(self.root / "DISTRIBUTION_MANIFEST.json"))
        result: dict[str, Any] = {
            "schema": "atlas-mcp-system-status/v1",
            "gateway_version": GATEWAY_VERSION,
            "distribution_id": distribution.get("distribution_id", DISTRIBUTION_ID),
            "core_release": release.get("release") or capabilities.get("release"),
            "core_declared_status": release.get("current_state_qualification_status") or release.get("status"),
            "distribution_integrity_status": distribution.get("integrity_status"),
            "authoritative_research_kernel": capabilities.get("authoritative_research_kernel"),
            "formal_mathematical_verification": capabilities.get("formal_mathematical_verification", {}).get("owner"),
            "universal_proof_mechanism_memory": capabilities.get("universal_proof_mechanism_memory", {}).get("owner"),
            "active_candidate_count": release.get("active_candidate_count"),
            "claim_boundary": {
                "gateway_is_scientific_solver": False,
                "gateway_can_stamp_atlas_native": False,
                "gateway_mutates_sealed_core": False,
            },
        }
        startup = self.api.get_phi_runtime_startup_diagnostic()
        result["startup_health"] = {"status": startup["status"], "checks": startup["checks"], "digest": startup["digest"]}
        result["scientific_state"] = self.scientific_state(verify_replay=False)
        if include_contracts:
            result["research_contract"] = self.api.get_scientific_research_cycle_contract()
            result["adaptive_kernel_contract"] = self.api.get_adaptive_research_kernel_contract()
            result["formal_verification_contract"] = self.api.get_phi_formal_mathematical_verification_contract()
            result["universal_proof_mechanism_memory"] = self.api.get_phi_universal_proof_mechanisms()
        return result

    def diagnose_multiaxis_operator_genesis(self, **kwargs: Any) -> dict[str, Any]:
        """Single native math owner; exact-rational family fit, no self-promotion."""
        return dict(self.api.diagnose_multiaxis_operator_genesis(**kwargs))

    def analyze_nse_signed_interband(self, *, cutoff_squared: int = 8,
            field: str = "C48_PHASE_SIGNED", viscosity: str = "1/1000",
            high_frequency_radius: str = "1", low_mediator_radius: str = "3/2",
            time_horizon: str = "1/4", time_samples: int = 33,
            emit_fourier_coordinate_observations: bool = False) -> dict[str, Any]:
        """Read-only native Galerkin calculation with C101 full-source certificate.

        Exposes the existing analytic owner through LawSpaceAPI; no surrogate
        fluid solver, learned physical model or resident-state mutation.
        """
        if not isinstance(cutoff_squared, int) or not 1 <= cutoff_squared <= 24:
            raise ValueError("MCP_NSE_RESOURCE_BUDGET: cutoff_squared must be 1..24")
        if not isinstance(time_samples, int) or not 3 <= time_samples <= 129:
            raise ValueError("MCP_NSE_RESOURCE_BUDGET: time_samples must be 3..129")
        from fractions import Fraction
        horizon = Fraction(time_horizon)
        viscosity_fraction = Fraction(viscosity)
        high = Fraction(high_frequency_radius)
        low = Fraction(low_mediator_radius)
        if not (Fraction(0) < horizon <= Fraction(1)
                and Fraction(0) < viscosity_fraction <= Fraction(10)
                and Fraction(0) < high < low
                and low * low < cutoff_squared):
            raise ValueError("MCP_NSE_RESOURCE_BUDGET: invalid horizon/viscosity/bands")
        if field not in {"C48_PHASE_SIGNED", "C48_PHASE_REVERSED"}:
            raise ValueError("MCP_NSE_RESOURCE_BUDGET: unknown frozen reference field")
        if emit_fourier_coordinate_observations and cutoff_squared > 12:
            raise ValueError("MCP_NSE_RESOURCE_BUDGET: full coordinate payload requires cutoff_squared<=12")
        spec={'kind':'REAL_GALERKIN_SIGNED_SOURCE_TRAJECTORY',
              'cutoff_squared':int(cutoff_squared),'field':field,
              'viscosity':viscosity,'high_frequency_radius':high_frequency_radius,
              'low_mediator_radius':low_mediator_radius,'time_horizon':time_horizon,
              'time_samples':int(time_samples),
              'mediator_scan_radii':[low_mediator_radius],
              'emit_fourier_coordinate_observations':bool(emit_fourier_coordinate_observations)}
        return dict(self.api.analyze_phi_functional_estimate(spec))

    def autonomous_open_frontier(self, *, action_budget: int = 1,
                                 persist: bool = True, axis_space_budget: int = 0,
                                 axis_expression_budget: int = 16, axis_traversal_budget: int = 0,
                                 axis_multi_pi_coverage: bool = False) -> dict[str, Any]:
        """One registered cross-domain Atlas route, not a new MCP connector."""
        native = self.api.run_autonomous_open_frontier_cycle(
            action_budget=action_budget, persist=persist, axis_space_budget=axis_space_budget,
            axis_expression_budget=axis_expression_budget, axis_traversal_budget=axis_traversal_budget,
            axis_multi_pi_coverage=axis_multi_pi_coverage)
        result = {'schema': 'atlas-mcp-autonomous-open-frontier/v1',
                'status': native['status'], 'core_receipt_digest': native['digest'],
                'active_candidate_count': native['active_candidate_count'],
                'immutable_release': native['frozen_system_post']['status'],
                'actions': [{'candidate_id': row['candidate_id'],
                             'research_domains': row['research_domains'],
                             'frozen_action_digest': row['frozen_action']['digest'],
                             'owner_execution_status': row['native_owner_receipt']['execution_status'],
                             'native_receipt_digest': row['native_owner_receipt']['digest'],
                             'memory_commit_status': row['persistence']['status']}
                            for row in native['actions']],
                'external_world_attested': False,
                'new_law_promoted': False}
        if 'global_physical_axis_research' in native:
            physical=native['global_physical_axis_research']
            result['global_physical_axis_research']={k:physical[k] for k in ('status','research_steps','registered_subspace_count','unique_researched_subspace_count','multi_pi_coverage','scientific_laws_promoted','digest')}
        return result

    def search_knowledge(self, query: str, domain_id: str | None = None, limit: int = 20) -> dict[str, Any]:
        q = str(query or "").strip()
        if not q:
            raise ValueError("query is required")
        rows = self.api.search_entities(q, domain_id=domain_id, limit=self._bounded_limit(limit))
        return {
            "schema": "atlas-mcp-knowledge-search/v1",
            "query": q,
            "domain_id": domain_id,
            "results": rows,
        }

    def research(
        self,
        question: str,
        *,
        required_domains: Sequence[str] | None = None,
        target_axis_ids: Sequence[str] | None = None,
        required_observables: Sequence[str] | None = None,
        include_all_connected_owners: bool = False,
        detail_level: str = "summary",
        commit_resident_state: bool = False,
        proof_artifact: Mapping[str, Any] | None = None,
        formal_kernel_target: str = "LEAN",
        formal_kernel_attestation: Mapping[str, Any] | None = None,
        counterexample_search_specs: Sequence[Mapping[str, Any]] | None = None,
        campaign_slice_budget: int = 1,
        dynamics_specification: Mapping[str, Any] | None = None,
        research_budget: int = 64,
        expected_portfolio_digest: str | None = None,
        idempotency_key: str | None = None,
    ) -> Mapping[str, Any]:
        q = str(question or "").strip()
        if not q:
            raise ValueError("question is required")
        if detail_level not in {"summary", "full"}:
            raise ValueError("detail_level must be 'summary' or 'full'")
        if idempotency_key is not None and not commit_resident_state:
            raise ValueError("idempotency key applies only to a permitted state-changing research action")
        request: dict[str, Any] = {
            "question": q,
            "commit_resident_state": bool(commit_resident_state),
            "include_all_connected_owners": bool(include_all_connected_owners),
        }
        if dynamics_specification is not None:
            request["dynamics_specification"] = dict(dynamics_specification)
            request["research_budget"] = max(1, int(research_budget))
        if required_domains is not None:
            request["required_domains"] = [str(x) for x in required_domains]
        if target_axis_ids is not None:
            request["target_axis_ids"] = [str(x) for x in target_axis_ids]
        if required_observables is not None:
            request["required_observables"] = [str(x) for x in required_observables]
        if proof_artifact is not None:
            request["proof_artifact"] = dict(proof_artifact)
            request["formal_kernel_target"] = str(formal_kernel_target or "LEAN").upper()
        if formal_kernel_attestation is not None:
            request["formal_kernel_attestation"] = dict(formal_kernel_attestation)
        if counterexample_search_specs:
            request["counterexample_search_specs"] = [dict(x) for x in counterexample_search_specs]
        campaign_slice_budget = max(1, int(campaign_slice_budget or 1))
        if campaign_slice_budget > 1:
            request["campaign_slice_budget"] = campaign_slice_budget
        # One frozen request binding independent of transport display settings.
        request_digest = digest_payload(request)
        before = self.scientific_state()
        if idempotency_key is not None:
            if not isinstance(idempotency_key, str) or not 1 <= len(idempotency_key) <= 160:
                raise ValueError("invalid scientific research idempotency key")
            # Duplicate retries never execute mathematical or external effects.
            ledger, _ = PersistentResearchPortfolioOwner(self.api.runtime).gateway_snapshot()
            journal = ledger.get("scientific_event_journal") or {}
            for prior in journal.get("events", ()):
                if prior.get("idempotency_key") == idempotency_key:
                    if prior.get("request_digest") != request_digest:
                        raise ValueError("idempotency key reused for different scientific request")
                    return {
                        "schema": "atlas-mcp-idempotent-research-replay/v1",
                        "status": "RESEARCH_PORTFOLIO_ALREADY_COMMITTED",
                        "original_event_digest": prior["digest"],
                        "original_request_digest": request_digest,
                        "scientific_state": before,
                        "new_research_executed": False,
                        "scientific_law_established": False,
                        "other_external_state_transaction_guaranteed": False,
                    }
        if expected_portfolio_digest is not None and expected_portfolio_digest != before["revision_token"]:
            raise ValueError("STALE_SCIENTIFIC_STATE_EXPECTED_DIGEST")
        if expected_portfolio_digest is not None:
            request["expected_portfolio_digest"] = expected_portfolio_digest
        if idempotency_key is not None:
            request["idempotency_key"] = idempotency_key
            request["request_digest"] = request_digest
        receipt = self.api.run_autonomous_research(request)
        after = self.scientific_state(verify_replay=commit_resident_state)
        if not commit_resident_state and after["state_digest"] != before["state_digest"]:
            raise RuntimeError("read-only scientific research mutated the persistent portfolio")
        if idempotency_key is not None:
            ledger, _ = PersistentResearchPortfolioOwner(self.api.runtime).gateway_snapshot()
            journal = ledger.get("scientific_event_journal") or {}
            if not any(row.get("idempotency_key") == idempotency_key
                       and row.get("request_digest") == request_digest
                       for row in journal.get("events", ())):
                raise RuntimeError("committed research did not produce a bound scientific journal event")
        if receipt.get("schema") == "atlas-autonomous-internal-method-routing/v1":
            view = _compact_dynamics_receipt(receipt)
        elif receipt.get("schema") == "phi-open-ended-autonomous-research-campaign/v1":
            view = _compact_campaign_receipt(receipt)
        else:
            view = _compact_research_receipt(receipt)
        if detail_level == "full":
            return receipt  # Native receipt/digest unchanged; no MCP shadow evidence.
        view["scientific_state_transition"] = {
            "schema": "atlas-mcp-state-transition/v1",
            "request_digest": request_digest,
            "before": before,
            "after": after,
            "effect_class": ("RESIDENT_PORTFOLIO_ONLY" if commit_resident_state
                             else "READ_ONLY"),
            "canonical_law_promotion_executed": False,
        }
        return view


def build_server(root: str | Path = ROOT):
    """Build the MCP server lazily so importing/testing Atlas needs no MCP package."""
    try:
        from mcp.server.mcpserver import MCPServer
        from mcp.types import ToolAnnotations
    except ImportError as exc:
        raise RuntimeError(
            "Official MCP Python SDK v2 is not installed. "
            "Install it in the runtime environment: python -m pip install 'mcp>=2.2,<3'"
        ) from exc

    bridge = AtlasMCPBridge(root)
    mcp = MCPServer(
        name="atlas-scientific-discovery",
        title="Atlas Scientific Discovery",
        description="Thin MCP gateway to the existing Atlas scientific research organism.",
        instructions=(
            "Use atlas_research as the default research action. "
            "Use atlas_research_and_learn only when the user explicitly asks Atlas "
            "to retain the research experience. The MCP layer never promotes a scientific "
            "claim or replaces Atlas owners."
        ),
        version=GATEWAY_VERSION,
    )

    read_only = ToolAnnotations(
        read_only_hint=True,
        destructive_hint=False,
        idempotent_hint=True,
        open_world_hint=False,
    )
    resident_write = ToolAnnotations(
        read_only_hint=False,
        destructive_hint=False,
        idempotent_hint=False,
        open_world_hint=False,
    )

    @mcp.tool(annotations=resident_write)
    def atlas_autonomous_open_frontier_research(action_budget: int = 1, axis_space_budget: int = 0,
                                               axis_expression_budget: int = 16, axis_traversal_budget: int = 0,
                                               axis_multi_pi_coverage: bool = False) -> dict[str, Any]:
        """Advance open obligations across the complete sealed Atlas science frontier.

        Read-only source tree, shared external scientific journal, no automatic
        WORLD promotion, no bypass of source-provider authorization.
        """
        return bridge.autonomous_open_frontier(action_budget=action_budget, persist=True,
            axis_space_budget=axis_space_budget, axis_expression_budget=axis_expression_budget,
            axis_traversal_budget=axis_traversal_budget, axis_multi_pi_coverage=axis_multi_pi_coverage)

    @mcp.tool(annotations=resident_write)
    def atlas_autonomous_exact_law_research(
        action_budget: int = 1,
        coordinates: list[str] | None = None,
        evolution: dict[str, str] | None = None,
        question: str | None = None,
        monomial_budget: int = 40,
        minor_budget: int = 0,
    ) -> dict[str, Any]:
        """Advance the resident Atlas exact-law frontier; persist in its one portfolio.

        Omitted coordinates/evolution select the already sealed open C128 jerk
        research problem. Per-call budgets bound transport work, not science.
        No external connector, provider, or neural emulator is required.
        """
        result = bridge.api.run_autonomous_exact_law_cycle(
            action_budget=action_budget, coordinates=coordinates,
            evolution=evolution, question=question,
            monomial_budget=monomial_budget, minor_budget=minor_budget,
            persist=True)
        return {'schema':'atlas-mcp-autonomous-exact-law/v1',
                'status':result['status'], 'core_receipt_digest':result['digest'],
                'case_source':result['case_source'], 'question':result['question'],
                'start_step':result['start_step'], 'next_step':result['next_step'],
                'actions':[{'action':row['action']['action_id'],
                    'candidate_id':row['candidate_id'],
                    'candidate_digest':row['candidate_digest'],
                    'mathematical_certificate_digest':row['mathematical_certificate_digest'],
                    'search_status':row['search_status'],
                    'local_formal_verified':row['local_formal_verified'],
                    'memory_status':row['memory']['state_commit']['status']}
                    for row in result['actions_executed']],
                'canonical_law_promotion_executed':False,
                'independent_external_attestation':False}

    @mcp.tool(annotations=read_only)
    def atlas_open_frontier_research_progress() -> dict[str, Any]:
        """Inspect cross-domain Atlas progress without changing any files."""
        return dict(bridge.api.get_autonomous_open_frontier_progress())

    @mcp.tool(annotations=read_only)
    def atlas_exact_law_research_progress(question: str) -> dict[str, Any]:
        """Inspect the persistent cursor of the existing scientific portfolio."""
        return dict(bridge.api.get_autonomous_exact_law_progress(question=question))

    @mcp.tool(annotations=read_only)
    def atlas_system_status(include_contracts: bool = False) -> dict[str, Any]:
        """Inspect Atlas release, gateway and research-kernel status. Read-only."""
        return bridge.system_status(include_contracts=include_contracts)

    @mcp.tool(annotations=read_only)
    def atlas_search_knowledge(query: str, domain_id: str | None = None, limit: int = 20) -> dict[str, Any]:
        """Search Atlas' existing scientific entities without running a new research cycle."""
        return bridge.search_knowledge(query, domain_id=domain_id, limit=limit)

    @mcp.tool(annotations=read_only)
    def atlas_diagnose_multiaxis_operator_genesis(
        input_axes: list[str],
        rows_propose: list[dict[str, Any]],
        rows_fit: list[dict[str, Any]],
        rows_seal: list[dict[str, Any]],
        max_degree: int = 2,
        max_terms: int = 3,
        max_families_examined: int = 500,
        allow_negative_exponents: bool = False,
        permutation_count: int = 0,
        null_random_seed: int = 0,
        alpha_bp: int = 500,
        min_sealed_gain_bp: int = 500,
        quarantine_epochs: int = 3,
        exchangeability_assumption: str | None = None,
    ) -> dict[str, Any]:
        """Diagnose typed multi-axis operator candidates; never register/promote laws."""
        return bridge.diagnose_multiaxis_operator_genesis(
            input_axes=input_axes, rows_propose=rows_propose,
            rows_fit=rows_fit, rows_seal=rows_seal,
            max_degree=max_degree, max_terms=max_terms,
            max_families_examined=max_families_examined,
            allow_negative_exponents=allow_negative_exponents,
            permutation_count=permutation_count, null_random_seed=null_random_seed,
            alpha_bp=alpha_bp, min_sealed_gain_bp=min_sealed_gain_bp,
            quarantine_epochs=quarantine_epochs,
            exchangeability_assumption=exchangeability_assumption,
        )

    @mcp.tool(annotations=read_only)
    def atlas_nse_signed_interband(
        cutoff_squared: int = 8,
        field: str = "C48_PHASE_SIGNED",
        viscosity: str = "1/1000",
        high_frequency_radius: str = "1",
        low_mediator_radius: str = "3/2",
        time_horizon: str = "1/4",
        time_samples: int = 33,
        emit_fourier_coordinate_observations: bool = False,
    ) -> dict[str, Any]:
        """Read native NSE signed flux and optional actual 3D Fourier axes.

        A finite numerical trajectory is not a global PDE theorem. Any model
        selected later by ChatGPT/Atlas must pass a separate frozen audit.
        """
        return bridge.analyze_nse_signed_interband(
            cutoff_squared=cutoff_squared,field=field,viscosity=viscosity,
            high_frequency_radius=high_frequency_radius,
            low_mediator_radius=low_mediator_radius,
            time_horizon=time_horizon,time_samples=time_samples,
            emit_fourier_coordinate_observations=emit_fourier_coordinate_observations)

    @mcp.tool(annotations=read_only)
    def atlas_research(
        question: str,
        required_domains: list[str] | None = None,
        target_axis_ids: list[str] | None = None,
        required_observables: list[str] | None = None,
        include_all_connected_owners: bool = False,
        detail_level: str = "summary",
        proof_artifact: dict[str, Any] | None = None,
        formal_kernel_target: str = "LEAN",
        formal_kernel_attestation: dict[str, Any] | None = None,
        counterexample_search_specs: list[dict[str, Any]] | None = None,
        campaign_slice_budget: int = 1,
        dynamics_specification: dict[str, Any] | None = None,
        research_budget: int = 64,
        expected_portfolio_digest: str | None = None,
    ) -> dict[str, Any]:
        """Run Atlas' authoritative autonomous research owner without committing Resident state."""
        return dict(bridge.research(
            question,
            required_domains=required_domains,
            target_axis_ids=target_axis_ids,
            required_observables=required_observables,
            include_all_connected_owners=include_all_connected_owners,
            detail_level=detail_level,
            commit_resident_state=False,
            proof_artifact=proof_artifact,
            formal_kernel_target=formal_kernel_target,
            formal_kernel_attestation=formal_kernel_attestation,
            counterexample_search_specs=counterexample_search_specs,
            campaign_slice_budget=campaign_slice_budget,
            dynamics_specification=dynamics_specification,
            research_budget=research_budget,
            expected_portfolio_digest=expected_portfolio_digest,
        ))

    @mcp.tool(annotations=resident_write)
    def atlas_research_and_learn(
        question: str,
        required_domains: list[str] | None = None,
        target_axis_ids: list[str] | None = None,
        required_observables: list[str] | None = None,
        include_all_connected_owners: bool = False,
        detail_level: str = "summary",
        proof_artifact: dict[str, Any] | None = None,
        formal_kernel_target: str = "LEAN",
        formal_kernel_attestation: dict[str, Any] | None = None,
        counterexample_search_specs: list[dict[str, Any]] | None = None,
        campaign_slice_budget: int = 1,
        dynamics_specification: dict[str, Any] | None = None,
        research_budget: int = 64,
        expected_portfolio_digest: str | None = None,
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        """Run the same Atlas research cycle and explicitly commit only external Resident state.

        The Atlas core enforces that mutable Resident state is outside the sealed system tree.
        Use this tool only when the user wants the research experience retained by Atlas.
        """
        return dict(bridge.research(
            question,
            required_domains=required_domains,
            target_axis_ids=target_axis_ids,
            required_observables=required_observables,
            include_all_connected_owners=include_all_connected_owners,
            detail_level=detail_level,
            commit_resident_state=True,
            proof_artifact=proof_artifact,
            formal_kernel_target=formal_kernel_target,
            formal_kernel_attestation=formal_kernel_attestation,
            counterexample_search_specs=counterexample_search_specs,
            campaign_slice_budget=campaign_slice_budget,
            dynamics_specification=dynamics_specification,
            research_budget=research_budget,
            expected_portfolio_digest=expected_portfolio_digest,
            idempotency_key=idempotency_key,
        ))

    return mcp


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Atlas MCP Gateway for ChatGPT/Codex")
    parser.add_argument("--transport", choices=("stdio", "streamable-http"), default="stdio")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--path", default="/mcp")
    parser.add_argument(
        "--allow-nonloopback-http",
        action="store_true",
        help=(
            "Allow an unauthenticated Streamable HTTP listener on a non-loopback host. "
            "Use only behind a trusted authenticated reverse proxy/tunnel."
        ),
    )
    args = parser.parse_args(argv)

    if (
        args.transport == "streamable-http"
        and args.host not in {"127.0.0.1", "localhost", "::1"}
        and not args.allow_nonloopback_http
    ):
        parser.error(
            "refusing unauthenticated non-loopback MCP bind; use a Secure MCP Tunnel/"
            "authenticated reverse proxy or pass --allow-nonloopback-http explicitly"
        )

    health = LawSpaceAPI(ROOT).get_phi_runtime_startup_diagnostic()
    if health["status"] != "PASS_STARTUP_HEALTH":
        raise RuntimeError("Atlas MCP startup diagnostic failed: " + json.dumps(health["checks"], sort_keys=True))

    server = build_server(ROOT)
    if args.transport == "stdio":
        server.run()
    else:
        server.run(
            transport="streamable-http",
            host=args.host,
            port=args.port,
            streamable_http_path=args.path,
            stateless_http=True,
            json_response=True,
        )


if __name__ == "__main__":
    main()
