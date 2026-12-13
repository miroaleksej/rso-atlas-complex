"""Declarative science-domain plugin registry.

A plugin manifest declares axes and an optional domain-specific owner. Generic
scientific rules remain exclusively owned by CommonScientificRulesCore. FINAL-005
adds an explicit owner protocol without invalidating older domain owners: new
``phi-domain-owner-contract/v1`` owners are validated strictly, while legacy
owners remain compatibility surfaces and are reported as such.
"""
from __future__ import annotations

import importlib
from pathlib import Path
from typing import Any, Mapping

from source.organs.foundation.domains import load_domain_plugin_manifests, DOMAIN_REGISTRIES
from source.organs.foundation.scientific_rules import CommonScientificRulesCore, OWNER_ID as COMMON_RULES_OWNER
from source.organs.foundation.schema import digest_payload

OWNER_ID = "SCIENCE-DOMAIN-PLUGIN-REGISTRY/1.1.0"
SCHEMA = "phi-science-domain-plugin-registry/v1.1"
DOMAIN_OWNER_CONTRACT_SCHEMA = "phi-domain-owner-contract/v1"

PROVIDES_KEYS = (
    "axes", "entity_profiles", "domain_constraints", "likelihood_or_forward_model",
    "measurement_adapter", "engineering_regime_models",
)
FORBIDDEN_KEYS = (
    "override_verification_failure", "local_scientific_promotion",
    "stamp_atlas_native", "stamp_established_law", "world_private_key_handling",
)
CLAIM_BOUNDARY_FALSE_KEYS = (
    "domain_model_is_natural_law", "axis_is_physical_dimension_claim", "engineering_accept_is_law",
)
CAPABILITY_HOOKS = {
    "entity_profiles": ("validate_entity",),
    "domain_constraints": ("domain_constraints",),
    "likelihood_or_forward_model": ("forward_model", "log_likelihood"),
    "measurement_adapter": ("propose_measurement", "bind_measurement_response"),
    "engineering_regime_models": ("assess_engineering_regime",),
}


def _digest_valid(row: Mapping[str, Any]) -> bool:
    embedded = str(row.get("digest", "")).strip()
    core = {k: v for k, v in dict(row).items() if k != "digest"}
    return bool(embedded) and embedded == digest_payload(core)


class ScienceDomainPluginRegistry:
    owner_id = OWNER_ID

    def manifests(self, path: str | Path | None = None) -> Mapping[str, Mapping[str, Any]]:
        return load_domain_plugin_manifests(path)

    def list_plugins(self, path: str | Path | None = None) -> list[Mapping[str, Any]]:
        rows = []
        for domain_id, doc in sorted(self.manifests(path).items()):
            registry = DOMAIN_REGISTRIES.get(domain_id)
            owner = dict(doc.get("owner", {}) or {})
            rows.append({
                "domain_id": domain_id,
                "domain_role": doc.get("domain_role"),
                "axis_count": None if registry is None else registry.axis_count,
                "owner": owner,
                "owner_contract_schema": owner.get("contract_schema"),
                "common_rules_owner": doc.get("common_rules_owner"),
            })
        return rows

    def contract(self, path: str | Path | None = None) -> Mapping[str, Any]:
        manifests = self.manifests(path)
        payload = {
            "schema": SCHEMA,
            "owner_id": OWNER_ID,
            "domain_owner_contract_schema": DOMAIN_OWNER_CONTRACT_SCHEMA,
            "common_rules": CommonScientificRulesCore().contract(),
            "plugin_count": len(manifests),
            "plugins": self.list_plugins(path),
            "installation_contract": {
                "manifest_schema": "phi-domain-plugin-manifest/v1",
                "manifest_location": "data/domains/*.json",
                "generic_rules_owner": COMMON_RULES_OWNER,
                "new_owner_contract_schema": DOMAIN_OWNER_CONTRACT_SCHEMA,
                "restart_required_after_manifest_change": True,
                "central_domains_py_edit_required_for_new_plugin": False,
                "domain_owner_may_override_scientific_verification": False,
                "domain_owner_may_promote_scientific_law": False,
                "domain_owner_may_handle_world_private_keys": False,
            },
        }
        return {**payload, "digest": digest_payload(payload)}

    @staticmethod
    def _strict_owner_protocol(domain_id: str, manifest: Mapping[str, Any], instance: Any, contract: Mapping[str, Any]) -> Mapping[str, Any]:
        row = dict(contract)
        provides = dict(row.get("provides", {}) or {})
        forbidden = dict(row.get("forbidden", {}) or {})
        boundary = dict(row.get("claim_boundary", {}) or {})
        owner_decl = dict(manifest.get("owner", {}) or {})
        hooks: dict[str, bool] = {}
        for capability, names in CAPABILITY_HOOKS.items():
            if provides.get(capability) is True:
                # likelihood may expose either forward_model or log_likelihood;
                # measurement adapters require both design and binding hooks.
                if capability == "likelihood_or_forward_model":
                    hooks[capability] = any(callable(getattr(instance, name, None)) for name in names)
                else:
                    hooks[capability] = all(callable(getattr(instance, name, None)) for name in names)
            else:
                hooks[capability] = True
        delegation = CommonScientificRulesCore().validate_domain_delegation(row)
        try:
            declared_module = importlib.import_module(str(owner_decl.get("module", "")))
            declared_class = getattr(declared_module, str(owner_decl.get("class", "")))
            module_identity_matches = declared_class is type(instance)
        except (ImportError, AttributeError, ValueError):
            module_identity_matches = False
        gates = {
            "SCHEMA_CURRENT": row.get("schema") == DOMAIN_OWNER_CONTRACT_SCHEMA,
            "CONTRACT_DIGEST_VALID": _digest_valid(row),
            "DOMAIN_ID_MATCHES_MANIFEST": str(row.get("domain_id", "")) == str(domain_id),
            "OWNER_ID_DECLARED": bool(str(row.get("owner_id", "")).strip()),
            "MANIFEST_OWNER_MODULE_MATCHES_INSTANCE": module_identity_matches,
            "MANIFEST_OWNER_CLASS_MATCHES_INSTANCE": instance.__class__.__name__ == str(owner_decl.get("class", "")),
            "COMMON_RULE_DELEGATION_PASS": delegation.get("qualified") is True,
            "PROVIDES_KEYS_COMPLETE_BOOLEAN": set(PROVIDES_KEYS) <= set(provides) and all(isinstance(provides.get(k), bool) for k in PROVIDES_KEYS),
            "AXES_PROVIDED_BY_PLUGIN": provides.get("axes") is True,
            "FORBIDDEN_KEYS_COMPLETE_TRUE": set(FORBIDDEN_KEYS) <= set(forbidden) and all(forbidden.get(k) is True for k in FORBIDDEN_KEYS),
            "CLAIM_BOUNDARY_EXPLICIT_FALSE": set(CLAIM_BOUNDARY_FALSE_KEYS) <= set(boundary) and all(boundary.get(k) is False for k in CLAIM_BOUNDARY_FALSE_KEYS),
            "DECLARED_CAPABILITY_HOOKS_EXIST": all(hooks.values()),
        }
        payload = {
            "schema": "phi-domain-owner-contract-validation/v1",
            "owner_id": OWNER_ID,
            "domain_id": domain_id,
            "domain_owner_id": row.get("owner_id"),
            "gates": gates,
            "capability_hooks": hooks,
            "qualified": all(gates.values()),
            "status": "PASS_DOMAIN_OWNER_CONTRACT_V1" if all(gates.values()) else "BLOCKED_DOMAIN_OWNER_CONTRACT_V1",
            "common_rule_delegation": delegation,
            "claim_boundary": {
                "plugin_contract_validation_is_scientific_verification": False,
                "plugin_can_promote_law": False,
                "plugin_can_override_generic_failure": False,
            },
        }
        return {**payload, "digest": digest_payload(payload)}

    def get_domain_contract(self, domain_id: str, path: str | Path | None = None) -> Mapping[str, Any]:
        doc = dict(self.manifests(path)[domain_id])
        owner = dict(doc.get("owner", {}) or {})
        module_name = str(owner.get("module", "")).strip()
        class_name = str(owner.get("class", "")).strip()
        if not module_name or not class_name:
            payload = {
                "domain_id": domain_id,
                "manifest": doc,
                "common_scientific_rules": CommonScientificRulesCore().contract(),
                "domain_owner_status": "NO_DOMAIN_SPECIFIC_OWNER_DECLARED",
                "owner_contract_protocol_status": "NOT_APPLICABLE",
            }
            return {**payload, "digest": digest_payload(payload)}
        cls = getattr(importlib.import_module(module_name), class_name)
        instance = cls()
        domain_contract = dict(instance.contract())
        delegation = CommonScientificRulesCore().validate_domain_delegation(domain_contract)
        strict = None
        if domain_contract.get("schema") == DOMAIN_OWNER_CONTRACT_SCHEMA or owner.get("contract_schema") == DOMAIN_OWNER_CONTRACT_SCHEMA:
            strict = self._strict_owner_protocol(domain_id, doc, instance, domain_contract)
            ready = strict.get("qualified") is True
            protocol_status = strict.get("status")
        else:
            # Backward compatibility only: legacy domain owners can continue to
            # operate if they delegate common rules, but they are not evidence of
            # the FINAL-005 owner protocol. New manifests should declare v1.
            ready = delegation.get("qualified") is True
            protocol_status = "LEGACY_COMPATIBLE_REQUIRES_DOMAIN_OWNER_V1_NORMALIZATION"
        payload = {
            "domain_id": domain_id,
            "manifest": doc,
            "domain_contract": domain_contract,
            "common_rule_delegation": delegation,
            "owner_contract_validation": strict,
            "owner_contract_protocol_status": protocol_status,
            "domain_owner_status": "READY" if ready else "BLOCKED_DOMAIN_OWNER_CONTRACT",
        }
        return {**payload, "digest": digest_payload(payload)}
