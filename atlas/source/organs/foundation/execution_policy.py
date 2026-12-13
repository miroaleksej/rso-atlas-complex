"""Conservative runtime execution policy for external measurement and autonomous research.

This module is intentionally authorization-only.  It never turns an external
provider response into scientific evidence and never grants canonical promotion.
"""
from __future__ import annotations
import json
from pathlib import Path
from typing import Any, Mapping
from source.organs.foundation.schema import digest_payload

POLICY_SCHEMA = "phi-runtime-execution-policy/v6"
DEFAULT_POLICY = {
    "schema": POLICY_SCHEMA,
    "automatic_scientific_law_promotion": False,
    "external_mathematical_derivation_allowed": False,
    "external_solution_admission_allowed": False,
    "external_verification_is_discovery": False,
    "native_discovery_requires_reproduction": True,
    "native_claim_requires_executed_owner": True,
    "deep_mathematical_search_required": True,
    "fair_original_obligation_revisit_required": True,
    "scientific_search_ceiling": None,
    "automatic_research_triage": True,
    "automatic_u5_attempts": True,
    "automatic_discriminating_experiment_design": True,
    "u5_attempt_writes_canonical_registry": False,
    "discriminating_experiment_may_auto_promote": False,
    "human_confirmation_is_scientific_evidence": False,
    "engineering_acceptance_is_scientific_law": False,
    "canonical_law_transaction": True,
    "human_gated_promotion": True,
    "canonical_law_transaction_requires_current_gate_replay": True,
    "engineering_model_acceptance": True,
    "engineering_model_ledger": True,
    "measurement_adapter_execution": True,
    "external_provider_fetch": True,
    "external_provider_fetch_is_world_attestation": False,
    "external_world_attestation_request": True,
    "external_world_attestation_requires_https": True,
    "external_world_attestation_loopback_http_qualification_only": True,
    "measurement_adapter_response_is_world_evidence": False,
    "domain_plugin_may_override_generic_verification": False,
    "world_private_key_storage_inside_release": False,
    "automatic_measurement_protocol_synthesis": True,
    "automatic_provider_selection": True,
    "autonomous_representation_revision": True,
    "autonomous_representation_revision_may_canonicalize": False,
    "sandbox_profiles_allowed": ["STRICT", "RESEARCH", "WIDE"],
}

def _seal(doc: Mapping[str, Any]) -> dict[str, Any]:
    row=dict(doc); row.pop("digest",None); row["digest"]=digest_payload(row); return row

def load_execution_policy(root: str | Path) -> Mapping[str, Any]:
    root=Path(root)
    path=root/"data/runtime/EXECUTION_POLICY_CURRENT.json"
    if not path.is_file():
        return _seal(DEFAULT_POLICY)
    raw=json.loads(path.read_text(encoding="utf-8"))
    core={k:v for k,v in raw.items() if k!="digest"}
    if raw.get("digest") and raw.get("digest") != digest_payload(core):
        raise ValueError("execution policy digest mismatch")
    effective=dict(DEFAULT_POLICY); effective.update(core); effective["schema"]=POLICY_SCHEMA
    report=validate_execution_policy(effective)
    if not report["valid"]: raise ValueError("invalid execution policy")
    return _seal(effective)

def validate_execution_policy(policy: Mapping[str, Any]) -> Mapping[str, Any]:
    effective=dict(DEFAULT_POLICY); effective.update(dict(policy))
    errors=[]
    for key in ('external_mathematical_derivation_allowed', 'external_solution_admission_allowed', 'external_verification_is_discovery', 'native_discovery_requires_reproduction', 'native_claim_requires_executed_owner', 'deep_mathematical_search_required', 'fair_original_obligation_revisit_required', 'scientific_search_ceiling'):
        if effective.get(key) is not DEFAULT_POLICY[key]:
            errors.append("mandatory native provenance policy cannot be overridden: " + key)
    if bool(effective.get("automatic_scientific_law_promotion")): errors.append("automatic scientific law promotion must remain CLOSED")
    if bool(effective.get("u5_attempt_writes_canonical_registry")): errors.append("U5 attempts may not mutate canonical registry")
    if bool(effective.get("discriminating_experiment_may_auto_promote")): errors.append("discriminating experiment may not auto-promote")
    if bool(effective.get("human_confirmation_is_scientific_evidence")): errors.append("human confirmation is authorization, not scientific evidence")
    if bool(effective.get("engineering_acceptance_is_scientific_law")): errors.append("engineering acceptance must not be a scientific law")
    if bool(effective.get("measurement_adapter_response_is_world_evidence")): errors.append("measurement adapter response is integrity data, not WORLD evidence")
    if bool(effective.get("external_provider_fetch_is_world_attestation")): errors.append("external provider fetch is not WORLD attestation")
    if bool(effective.get("external_world_attestation_request")) and not bool(effective.get("external_world_attestation_requires_https")): errors.append("external WORLD attestation requires HTTPS outside loopback qualification")
    if not bool(effective.get("external_world_attestation_loopback_http_qualification_only")): errors.append("loopback HTTP exception must remain qualification-only")
    if bool(effective.get("domain_plugin_may_override_generic_verification")): errors.append("domain plugins may not override generic verification")
    if bool(effective.get("world_private_key_storage_inside_release")): errors.append("WORLD private keys must remain outside release")
    if bool(effective.get("autonomous_representation_revision_may_canonicalize")): errors.append("autonomous representation revision must remain research-local")
    if bool(effective.get("automatic_provider_selection")) and not bool(effective.get("automatic_measurement_protocol_synthesis")): errors.append("provider selection requires typed protocol synthesis")
    if bool(effective.get("canonical_law_transaction")) and not bool(effective.get("human_gated_promotion")): errors.append("canonical law transaction requires human gate")
    if bool(effective.get("canonical_law_transaction")) and not bool(effective.get("canonical_law_transaction_requires_current_gate_replay")): errors.append("canonical transaction requires gate replay")
    allowed=tuple(str(x).upper() for x in effective.get("sandbox_profiles_allowed",()))
    if not allowed or any(x not in {"STRICT","RESEARCH","WIDE"} for x in allowed): errors.append("sandbox_profiles_allowed invalid")
    payload={"schema":"phi-runtime-authorization-policy-validation/v1","valid":not errors,"errors":errors,"effective_policy":effective}
    payload["digest"]=digest_payload(payload)
    if errors:
        raise PermissionError("; ".join(errors))
    return payload

def require_action(policy: Mapping[str, Any], action: str) -> None:
    flag={
        "RESEARCH_TRIAGE":"automatic_research_triage",
        "U5_ATTEMPT":"automatic_u5_attempts",
        "HUMAN_GATED_PROMOTION":"human_gated_promotion",
        "ENGINEERING_MODEL_ACCEPTANCE":"engineering_model_acceptance",
        "DISCRIMINATING_EXPERIMENT_AUTOPILOT":"automatic_discriminating_experiment_design",
        "SCIENTIFIC_LAW_CANONICAL_MUTATION":"canonical_law_transaction",
        "ENGINEERING_MODEL_LEDGER":"engineering_model_ledger",
        "MEASUREMENT_ADAPTER_EXECUTION":"measurement_adapter_execution",
        "EXTERNAL_PROVIDER_FETCH":"external_provider_fetch",
        "EXTERNAL_WORLD_ATTESTATION_REQUEST":"external_world_attestation_request",
        "AUTONOMOUS_MEASUREMENT_PROTOCOL_SYNTHESIS":"automatic_measurement_protocol_synthesis",
        "AUTONOMOUS_PROVIDER_SELECTION":"automatic_provider_selection",
        "AUTONOMOUS_REPRESENTATION_REVISION":"autonomous_representation_revision",
    }.get(str(action))
    if flag is None: raise ValueError(f"unsupported execution-policy action: {action}")
    report=validate_execution_policy(policy)
    if not report["valid"]: raise PermissionError("execution policy invalid")
    if not bool(report["effective_policy"].get(flag)): raise PermissionError(f"execution-policy action disabled: {action}")



def resolve_operator_research_mode(*, route: str, empirical_diagnostic_mode: bool = False,
                                   exact_specification: Mapping[str, Any] | None = None,
                                   research_context: Any = None) -> Mapping[str, Any] | None:
    """None authorizes only an explicitly requested diagnostic computation.

    Exact polynomial premises are passed to the existing theorem owner, never
    inferred from observations. Missing premises remain an open obligation.
    Neither result confers physical truth or canonical promotion authority.
    """
    if type(empirical_diagnostic_mode) is not bool:
        raise ValueError('empirical_diagnostic_mode must be boolean')
    if empirical_diagnostic_mode:
        if exact_specification is not None:
            raise ValueError('exact premises and diagnostic fitting are separate requests')
        return None
    body = {'schema': 'atlas-exact-operator-research-boundary/v1', 'route': route,
            'status': 'OPEN_EXACT_OPERATOR_PREMISES_REQUIRED',
            'research_context_digest': digest_payload(research_context),
            'result_kind': 'OPEN_MATHEMATICAL_OBLIGATION',
            'fit_performed': False, 'qualified_for_compilation': False,
            'scientific_promotion_allowed': False, 'candidate_removed': False,
            'open_proof_obligations': ['PROVIDE_EXACT_TYPED_OPERATOR_PREMISES',
                'PROVE_OPERATOR_IDENTITY_AND_APPLICABILITY', 'INDEPENDENTLY_ATTEST_PHYSICAL_PREMISES'],
            'claim_boundary': {'numerical_fitting_performed': False,
                'operator_executable_established': False, 'new_world_law_established': False}}
    if exact_specification is not None:
        from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus as T
        certificate = T.derive_exact_algebraic_laws(**dict(exact_specification))
        replay = T.verify_exact_algebraic_laws(certificate)
        if replay.get('verified') is not True:
            raise ArithmeticError('exact operator premise certificate did not replay')
        body.update(status=certificate['status'], exact_certificate=certificate,
                    exact_replay=replay, result_kind='CONDITIONAL_SYMBOLIC_CONSEQUENCES',
                    open_proof_obligations=['PROVE_EXECUTABLE_OPERATOR_REALIZATION_AND_DOMAIN',
                                           'INDEPENDENTLY_ATTEST_PHYSICAL_PREMISES'])
        if certificate['status'] != 'EXACT_CONDITIONAL_LAWS_DERIVED':
            body['result_kind'] = 'OPEN_MATHEMATICAL_OBLIGATION'
            if certificate['status']=='NO_OBSERVABLE_LAW_FOLLOWS_FROM_PREMISES':
                birth=T.derive_implicit_coefficient_axes(**dict(exact_specification))
                if not T.verify_implicit_coefficient_axes(birth):
                    raise ArithmeticError('implicit axis birth did not replay')
                body['constructive_axis_research']=birth
                if birth['born_axes']:
                    body['open_proof_obligations'].append('RESEARCH_BORN_AXIS_CONNECTORS_AND_IDENTIFIABILITY')
    body['digest'] = digest_payload(body)
    return body


def mark_operator_diagnostic(body: dict[str, Any]) -> dict[str, Any]:
    """Tag an existing engineering result before sealing, without claiming proof."""
    body.update(result_kind='EMPIRICAL_DIAGNOSTIC', fit_performed=True,
                scientific_promotion_allowed=False)
    body.setdefault('claim_boundary', {}).update(numerical_fitting_performed=True,
        new_world_law_established=False, symbolic_identity_proved=False)
    return body


def reject_external_solution_fields(request: Mapping[str, Any]) -> None:
    """Reject explicit answer/proof payloads in the discovery contract.

    Premises, typed observations and definitions are inputs, not attestations.
    No parser can decide whether arbitrary prose disguises a solved problem;
    native output therefore still requires reproduction and provenance review.
    """
    forbidden = frozenset(("external_solution", "external_derivation", "external_proof",
        "external_result", "external_results", "target_law", "expected_law",
        "expected_solution", "target_formula", "answer_formula", "solved_formula",
        "external_sources", "internet_results", "domain_candidate_records",
        "proof_obligation_evidence_rows"))
    def walk(value):
        if isinstance(value, Mapping):
            for key, child in value.items():
                if key in forbidden and child is not None and child != [] and child != {} and child != "":
                    raise PermissionError("EXTERNAL_SOLUTION_FORBIDDEN: " + str(key))
                walk(child)
        elif isinstance(value, (tuple, list)):
            for child in value:
                walk(child)
    walk(request)
