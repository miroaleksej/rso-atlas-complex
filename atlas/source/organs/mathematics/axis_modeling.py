"""Domain-neutral AXIS-MODELING owner for Phi-LawSpace v8.0.

The owner starts from data and typed axes, not from a declared physical law.
It samples research regions, fits only a low-capacity baseline, searches for
stable residual structure, explores owner/domain-neutral combinations and void/frontier
regions, proposes generated/latent research axes, and tests those coordinates on a
regime-level OOD partition. Exploration is deliberately wider than promotion: an
unverified candidate is retained as a potential mechanism and is never called false
merely because it is unknown or not promoted. It never promotes a scientific law.

Pipeline:
region -> sample axes -> model baseline -> measure residuals -> detect structure
-> propose missing/generated axis -> local multiscale exploration -> OOD test
-> semantic axis admission -> promotion boundary.
"""
from __future__ import annotations

import dataclasses
import itertools
import math
from dataclasses import dataclass
from typing import Any, Mapping, Sequence

import numpy as np

from source.organs.foundation.schema import digest_payload
from source.organs.research.research_cycle import DynamicAxisAdmissionOwner, DynamicAxisProposal

SCHEMA = "phi-axis-modeling/v8.0"
OWNER_ID = "AXIS-MODELING/8.0.0"
MODES = (
    "RANDOM", "HYPERVOID", "VOID_FRONTIER", "BOUNDARY", "EXTREME",
    "CROSSDOMAIN", "UNCERTAINTY", "AXIS_BIRTH", "COMBINATION_BIRTH",
)


@dataclass(frozen=True)
class ModelingAxis:
    axis_id: str
    domain: str
    units: str
    role: str = "observed"
    values: tuple[float, ...] = ()
    provenance: str = ""
    owner_id: str = ""

    @classmethod
    def from_mapping(cls, row: Mapping[str, Any]) -> "ModelingAxis":
        return cls(
            axis_id=str(row.get("axis_id", "")),
            domain=str(row.get("domain", "")),
            units=str(row.get("units", "")),
            role=str(row.get("role", "observed")),
            values=tuple(float(v) for v in row.get("values", ())),
            provenance=str(row.get("provenance", "")),
            owner_id=str(row.get("owner_id", "")),
        )

    def validate(self, n: int) -> None:
        if not self.axis_id or not self.domain or not self.units or not self.provenance:
            raise ValueError("axis modeling requires typed axis_id/domain/units/provenance")
        if self.role not in {"observed", "generated", "latent", "nuisance"}:
            raise ValueError(f"unsupported axis role {self.role}")
        if len(self.values) != n or not np.all(np.isfinite(np.asarray(self.values, dtype=float))):
            raise ValueError(f"axis {self.axis_id}: finite values length must match observable")


@dataclass(frozen=True)
class AxisModelingDataset:
    dataset_id: str
    observable_id: str
    observable_units: str
    y: tuple[float, ...]
    sigma: tuple[float, ...] | None
    regime_ids: tuple[str, ...]
    axes: tuple[ModelingAxis, ...]
    provenance: str

    @classmethod
    def from_mapping(cls, row: Mapping[str, Any]) -> "AxisModelingDataset":
        sigma = row.get("sigma")
        return cls(
            dataset_id=str(row.get("dataset_id", "")),
            observable_id=str(row.get("observable_id", "")),
            observable_units=str(row.get("observable_units", "")),
            y=tuple(float(v) for v in row.get("y", ())),
            sigma=None if sigma is None else tuple(float(v) for v in sigma),
            regime_ids=tuple(str(v) for v in row.get("regime_ids", ())),
            axes=tuple(ModelingAxis.from_mapping(a) for a in row.get("axes", ())),
            provenance=str(row.get("provenance", "")),
        )

    def validate(self) -> None:
        n = len(self.y)
        if not self.dataset_id or not self.observable_id or not self.observable_units or not self.provenance:
            raise ValueError("dataset id/observable/units/provenance are required")
        if n < 8 or not np.all(np.isfinite(np.asarray(self.y, dtype=float))):
            raise ValueError("axis modeling requires at least 8 finite observations")
        if len(self.regime_ids) != n or not all(self.regime_ids):
            raise ValueError("regime_ids must be declared for every observation")
        if self.sigma is not None:
            s = np.asarray(self.sigma, dtype=float)
            if s.size != n or not np.all(np.isfinite(s)) or not np.all(s > 0):
                raise ValueError("sigma must be finite, positive and observation-aligned")
        if not self.axes:
            raise ValueError("at least one axis required")
        ids = [a.axis_id for a in self.axes]
        if len(ids) != len(set(ids)):
            raise ValueError("axis ids must be unique")
        for axis in self.axes:
            axis.validate(n)


class AxisModelingOwner:
    owner_id = OWNER_ID

    def contract(self) -> Mapping[str, Any]:
        payload = {
            "schema": SCHEMA,
            "owner": OWNER_ID,
            "modes": list(MODES),
            "pipeline": [
                "REGION", "SAMPLE_AXES", "GLOBAL_AXIS_COMBINATIONS", "VOID_FRONTIER",
                "LOW_CAPACITY_BASELINE", "RESIDUAL_STRUCTURE", "AXIS_BIRTH",
                "COMBINATION_BIRTH", "LOCAL_MULTISCALE", "REGIME_OOD",
                "FALSIFICATION_BOUNDARY", "PROMOTION_OWNER",
            ],
            "hard_rules": {
                "literature_before_freeze": False,
                "single_random_hit_can_promote": False,
                "measurement_uncertainty_required_for_scientific_promotion": True,
                "generated_axis_requires_regime_ood_gain": True,
                "canonical_axis_registry_mutation": "ONLY_VIA_DYNAMIC_AXIS_PROMOTION_OWNER_AFTER_VALIDATION",
                "candidate_registry_is_baseline_not_solution_space": True,
                "unknown_candidate_is_not_false": True,
                "void_region_is_research_target_not_proof_of_absence": True,
                "search_and_promotion_are_separate": True,
                "owner_affiliation_cannot_block_axis_combination": True,
                "domain_affiliation_cannot_block_axis_combination": True,
                "high_dimensionality_may_lower_promotion_confidence_but_not_search_admissibility": True,
                "joint_tuple_combination_requires_no_arithmetic_unit_merge": True,
                "arithmetic_composite_coordinate_requires_typed_functor_or_normalization": True,
            },
        }
        return {**payload, "digest": digest_payload(payload)}

    def discover_matched_axis_response(self, request: Mapping[str, Any]) -> Mapping[str, Any]:
        """Discover a transferable response relation from typed *measured* axes.

        Matched baseline measurements are required in each physical configuration;
        no world law, causal mechanism, or economic value is inferred.  Entire
        configurations are left out in turn, preventing replicate leakage.
        The relation families are generic coordinate operations, not domain laws.
        """
        ds = AxisModelingDataset.from_mapping(request.get("dataset", {}))
        ds.validate()
        group_axis_id = str(request.get("group_axis_id", ""))
        condition_axis_id = str(request.get("condition_axis_id", ""))
        ids = [a.axis_id for a in ds.axes]
        if (group_axis_id not in ids or condition_axis_id not in ids
                or group_axis_id == condition_axis_id):
            raise ValueError("two distinct observed grouping and condition axes are required")
        group = np.asarray(ds.axes[ids.index(group_axis_id)].values, float)
        condition = np.asarray(ds.axes[ids.index(condition_axis_id)].values, float)
        baseline_condition = float(request["baseline_condition"])
        groups = sorted(set(group.tolist()))
        variants = sorted(set(condition.tolist()))
        if len(groups) < 4 or len(variants) < 2 or baseline_condition not in variants:
            raise ValueError("at least four observed groups, two conditions and a real reference are required")
        y = np.asarray(ds.y, float)
        cell_means = {}
        cell_counts = {}
        for g in groups:
            for v in variants:
                cell = y[(group == g) & (condition == v)]
                if len(cell) < 2:
                    raise ValueError("missing or non-replicated matched condition; no invented response")
                cell_means[(g, v)] = float(np.mean(cell))
                cell_counts[(g, v)] = int(len(cell))
        alternatives = ("ADDITIVE", "MULTIPLICATIVE", "AFFINE")
        heldout_by_family = {family: [] for family in alternatives}
        for held in groups:
            others = [g for g in groups if g != held]
            ref = float(cell_means[(held, baseline_condition)])
            for v in variants:
                if v == baseline_condition:
                    continue
                x = np.asarray([cell_means[(g, baseline_condition)] for g in others])
                z = np.asarray([cell_means[(g, v)] for g in others])
                fits = {"ADDITIVE": (1.0, float(np.mean(z-x)))}
                if np.all(np.abs(x) > 1e-12):
                    fits["MULTIPLICATIVE"] = (float(np.mean(z/x)), 0.0)
                if np.std(x) > 1e-12:
                    fitted = np.linalg.lstsq(np.column_stack([x, np.ones(len(x))]), z, rcond=None)[0]
                    fits["AFFINE"] = (float(fitted[0]), float(fitted[1]))
                for family, (slope, offset) in fits.items():
                    heldout_by_family[family].append({"group": held, "condition": v,
                        "truth": float(cell_means[(held, v)]),
                        "predicted": float(slope*ref+offset),
                        "reference_measured": ref,
                        "training_group_count": len(others)})
        scores = {}
        for family in alternatives:
            rows = heldout_by_family[family]
            if len(rows) != len(groups)*(len(variants)-1):
                continue
            loss = float(np.sqrt(np.mean([(r["truth"]-r["predicted"])**2 for r in rows])))
            scores[family] = loss
        if not scores:
            raise ValueError("not enough independently variable matched reference values")
        complexities = {"ADDITIVE": 1, "MULTIPLICATIVE": 1, "AFFINE": 2}
        selected = min(scores, key=lambda k: (scores[k], complexities[k], k))
        coefficients = {}
        for v in variants:
            if v == baseline_condition:
                continue
            x = np.asarray([cell_means[(g, baseline_condition)] for g in groups])
            z = np.asarray([cell_means[(g, v)] for g in groups])
            coefficients[str(v)] = {"reference_condition": baseline_condition,
                "additive_offset": float(np.mean(z-x)),
                "multiplicative_ratio": float(np.mean(z/x)) if np.all(np.abs(x)>1e-12) else None,
                "affine_slope_and_offset": [float(q) for q in np.linalg.lstsq(
                    np.column_stack([x, np.ones(len(x))]), z, rcond=None)[0]]}
        base_rows = []
        for g in groups:
            for v in variants:
                if v != baseline_condition:
                    base_rows.append(float(cell_means[(g,v)]-cell_means[(g,baseline_condition)]))
        payload = {"schema": "atlas-axis-first-matched-response/v1", "owner": OWNER_ID,
            "status": "EMPIRICAL_MATCHED_RESPONSE_OPERATOR_RETAIN_FOR_EXTERNAL_TEST",
            "dataset_id": ds.dataset_id, "dataset_provenance": ds.provenance,
            "input_axes": ids, "group_axis_id": group_axis_id, "condition_axis_id": condition_axis_id,
            "reference_condition": baseline_condition, "observable_id": ds.observable_id,
            "observable_units": ds.observable_units,
            "group_values": groups, "condition_values": variants,
            "observed_cell_counts": [{"group":g,"condition":v,"count":cell_counts[(g,v)]} for g in groups for v in variants],
            "relation_families_compared": list(alternatives),
            "leave_one_entire_group_out_rmse": scores,
            "selected_relation_family": selected, "selected_holdout_rows": heldout_by_family[selected],
            "coefficients_all_groups": coefficients,
            "reference_measurement_required_in_unseen_group": True,
            "transfer_validation": "LEAVE_ONE_PHYSICAL_CONFIGURATION_OUT_NOT_INDEPENDENT_LAB",
            "selection_used_validation_scores": True,
            "claim_boundary": {"new_fundamental_physical_law": False,
                "patentability_proven": False, "independent_external_replication": False,
                "causality_proven_from_matched_association": False,
                "out_of_domain_extrapolation_validated": False,
                "commercial_roi_measured": False}}
        return {**payload, "digest": digest_payload(payload)}

    @staticmethod
    def qualify_training_history_axis(*, structural_gap: Mapping[str, Any],
            repair: Mapping[str, Any]) -> Mapping[str, Any]:
        """Admit a training-witnessed delay to research, never canonical memory."""
        if (structural_gap.get('digest')!=digest_payload({
                k:v for k,v in structural_gap.items() if k!='digest'})
                or repair.get('digest')!=digest_payload({
                    k:v for k,v in repair.items() if k!='digest'})
                or repair.get('source_gap_digest')!=structural_gap['digest']
                or not structural_gap.get('finite_sample_alias_witness')
                or not structural_gap.get('selected_history_axis')
                or repair.get('proposed_axis')!=structural_gap['selected_history_axis']):
            raise ValueError('missing or unbound training history-axis witness')
        payload={'schema':'atlas-training-history-research-axis/v1',
            'owner':OWNER_ID,'axis_id':repair['proposed_axis'],
            'source_gap_digest':structural_gap['digest'],
            'source_action_digest':repair['digest'],
            'status':'RETAINED_TRAINING_WITNESSED_HISTORY_AXIS',
            'mathematical_scope':'FINITE_QUANTIZED_OBSERVATIONS_ONLY',
            'measurement_protocol':'REPLICATE_SEPARATE_FORCING_EPISODE',
            'canonical_registry_mutated':False,'physical_meaning':'OPEN',
            'holdout_sufficiency_proved':False,'scientific_promotion_allowed':False}
        return {**payload,'digest':digest_payload(payload)}

    @staticmethod
    def qualify_joint_history_axes(*, structural_gap: Mapping[str, Any],
            repair: Mapping[str, Any]) -> Mapping[str, Any]:
        """Preserve an evidence-bound multi-axis research object, not a new physical axis."""
        if (structural_gap.get('schema') not in ('atlas-multichannel-observation-refinement/v1',
                'atlas-continuous-noisy-observation-refinement/v1')
                or structural_gap.get('digest')!=digest_payload({
                    k:v for k,v in structural_gap.items() if k!='digest'})
                or repair.get('digest')!=digest_payload({
                    k:v for k,v in repair.items() if k!='digest'})
                or repair.get('source_gap_digest')!=structural_gap['digest']
                or repair.get('proposed_axes')!=structural_gap['selected_axis_ids']):
            raise ValueError('unbound or mutated joint representation proposal')
        payload={'schema':'atlas-joint-history-axis-qualification/v1',
            'owner':OWNER_ID,'axis_ids':list(structural_gap['selected_axis_ids']),
            'source_gap_digest':structural_gap['digest'],
            'source_action_digest':repair['digest'],
            'alternative_axis_sets':[c['axis_ids'] for c in structural_gap['candidate_refinements']],
            'nonlinear_relation_witnesses':structural_gap['nonlinear_relation_witnesses'],
            'status':'RETAINED_JOINT_RESEARCH_AXES_WITH_ALTERNATIVES',
            'measurement_scope':('CONTINUOUS_NOISY_MOMENT_EVIDENCE' if
                 structural_gap.get('schema')=='atlas-continuous-noisy-observation-refinement/v1'
                 else 'FINITE_QUANTIZED_CONTEXT_EVIDENCE'),
            'physical_interpretation':'OPEN','canonical_registry_mutated':False,
            'independent_intervention_confirmed':False}
        return {**payload,'digest':digest_payload(payload)}

    @staticmethod
    def qualify_uninterpreted_iid_axes(*, birth: Mapping[str, Any]) -> Mapping[str, Any]:
        """Attach exact algebraic research axes to their evidence, not the canonical registry."""
        if birth.get('digest')!=digest_payload({k:v for k,v in birth.items() if k!='digest'}):
            raise ValueError('altered IID algebraic birth receipt')
        relation=birth['relation']
        if (relation.get('digest')!=digest_payload({k:v for k,v in relation.items() if k!='digest'})
                or not relation.get('exact_zero_verified')
                or relation.get('epistemic_status')!='EXACT_MATHEMATICS_INTERPRETATION_OPEN'):
            raise ValueError('IID relation is not an exact witnessed structural identity')
        for row in birth['born_quantities']:
            if (row['digest']!=digest_payload({k:v for k,v in row.items() if k!='digest'})
                    or row['source_relation_id']!=relation['id']
                    or row['axis_kind']!='UNINTERPRETED_DERIVED_RELATIONAL_QUANTITY'
                    or row['canonical'] is not False):
                raise ValueError('IID research axis does not bind to its exact source')
        result={'schema':'atlas-iid-research-axis-qualification/v1',
                'owner':OWNER_ID,'axis_ids':[x['axis_id'] for x in birth['born_quantities']],
                'relation_id':relation['id'],'relation_digest':relation['digest'],
                'birth_digest':birth['digest'],
                'status':'RETAINED_EXACT_ALGEBRAIC_AXES_INTERPRETATION_OPEN',
                'world_validity':'UNRESOLVED','scientific_promotion_allowed':False,
                'canonical_registry_mutated':False,
                'functional_dependence_is_not_rejection':True}
        return {**result,'digest':digest_payload(result)}

    @staticmethod
    def qualify_empirical_iid_operator(*, birth: Mapping[str, Any],
            study: Mapping[str, Any]) -> Mapping[str, Any]:
        """Retain a data-born non-polynomial *research* operator, never a law."""
        if (birth.get('digest')!=digest_payload({k:v for k,v in birth.items() if k!='digest'})
                or birth.get('operation')!='OBSERVED_RESIDUAL_INTERPOLANT'
                or birth.get('physical_law_established') is not False
                or birth.get('training_csv_sha256')!=study['frozen_models']['training_csv']['csv_sha256']
                or study['frozen_models']['empirical_nonpolynomial_operator_birth']!=birth):
            raise ValueError('unbound empirical IID operator')
        expression=birth['operator_expression']
        if (expression.get('operation')!='OBSERVED_RESIDUAL_INTERPOLANT'
                or expression.get('unit')!='1'
                or expression.get('source_unit')!='1'):
            raise ValueError('invalid empirical operator semantics')
        result={'schema':'atlas-empirical-iid-operator-axis/v1',
            'owner':OWNER_ID,'axis_id':expression['axis_id'],
            'source_birth_digest':birth['digest'],
            'status':'RETAINED_NONPOLYNOMIAL_UNINTERPRETED_RESEARCH_OPERATOR',
            'algebraic_predecessors_preserved':True,
            'physical_identity':'UNKNOWN',
            'holdout_predictive_transfer_not_proof_of_causality':True,
            'canonical_registry_mutated':False,'scientific_promotion_allowed':False}
        return {**result,'digest':digest_payload(result)}

    @staticmethod
    def qualify_empirical_joint_iid_operator(*, birth: Mapping[str, Any],
            study: Mapping[str, Any]) -> Mapping[str, Any]:
        """Admit training-derived bivariate research relation, without promotion."""
        if (birth.get('digest') != digest_payload({k:v for k,v in birth.items() if k!='digest'})
                or birth.get('operation') != 'OBSERVED_JOINT_RESIDUAL_SURFACE'
                or birth.get('physical_law_established') is not False
                or birth.get('causal_interpretation_established') is not False
                or birth.get('training_csv_sha256') != study['frozen_models']['training_csv']['csv_sha256']
                or study['frozen_models'].get('empirical_joint_operator_birth') != birth):
            raise ValueError('invalid/unbound joint operator evidence')
        expr=birth['operator_expression']
        if (expr.get('operation')!='OBSERVED_JOINT_RESIDUAL_SURFACE'
                or len(expr.get('source_axes',[]))!=2
                or expr.get('source_units')!=['1','1']
                or expr.get('unit')!='1'):
            raise ValueError('invalid joint operator typed semantics')
        row={'schema':'atlas-iid-joint-research-axis-qualification/v1',
            'owner':OWNER_ID,'axis_id':expr['axis_id'],
            'source_birth_digest':birth['digest'],
            'status':'RETAINED_BIVARIATE_UNKNOWN_FUNCTION_INTERPRETATION_OPEN',
            'symmetries_unproved':True,'functional_dependence_is_not_rejection':True,
            'canonical_registry_mutated':False,'scientific_promotion_allowed':False}
        return {**row,'digest':digest_payload(row)}

    @staticmethod
    def qualify_uninterpreted_symbolic_axis(*, axis: Mapping[str, Any],
            relation: Mapping[str, Any],
            semantic_passport: Mapping[str, Any] | None = None) -> Mapping[str, Any]:
        """Research-local symbolic axis, NOT data-driven physical promotion.

        Functional dependence on source coordinates is not semantic redundancy.
        Evidence is the exact Lie certificate in MathematicalInvention; the
        physical measurand/units/independent world evidence remain unknown.
        """
        if (axis.get('axis_kind')!='UNINTERPRETED_DERIVED_RELATIONAL_QUANTITY'
                or axis.get('canonical') is not False
                or axis.get('digest')!=digest_payload({k:v for k,v in axis.items() if k!='digest'})
                or relation.get('id')!=axis.get('source_relation_id')
                or relation.get('digest')!=axis.get('source_proof_digest')
                or relation.get('operator_definition')!=axis.get('operator_definition')
                or relation.get('epistemic_status')!='EXACT_MATHEMATICS_INTERPRETATION_OPEN'):
            raise ValueError('unbound or falsely interpreted derived research axis')
        if semantic_passport is not None:
            if (semantic_passport.get('digest') != digest_payload({
                    k:v for k,v in semantic_passport.items() if k!='digest'})
                or semantic_passport.get('source_quantity_digest')!=relation['digest']
                or semantic_passport.get('source_quantity_id')!=relation['id']
                or semantic_passport.get('physical_identity_established') is not False):
                raise ValueError('unbound semantic passport for uninterpreted axis')
        result={'schema':'atlas-symbolic-research-axis-qualification/v1',
            'owner':OWNER_ID,'axis_id':axis['axis_id'],
            'source_relation_id':relation['id'],
            'proof_digest':relation['digest'],
            'status':'RETAINED_RESEARCH_LOCAL_UNINTERPRETED_AXIS',
            'functional_dependency_is_rejection':False,
            'physical_meaning':'UNKNOWN',
            'measurement_protocol':'OPEN',
            'units':'OPEN',
            'conditional_dimensions_SI':(semantic_passport.get('dimension_SI')
                if semantic_passport is not None else None),
            'conditional_semantic_passport_digest':(semantic_passport['digest']
                if semantic_passport is not None else None),
            'provisional_semantic_roles':(semantic_passport['provisional_semantic_roles']
                if semantic_passport is not None else []),
            'world_independent_confirmation':False,
            'canonical_registry_mutated':False,
            'promotion_allowed':False}
        return {**result,'digest':digest_payload(result)}

    @staticmethod
    def _standardize_train(X: np.ndarray, train: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        mu = np.mean(X[train], axis=0)
        scale = np.std(X[train], axis=0)
        scale = np.where(scale > 1e-12, scale, 1.0)
        return (X - mu) / scale, mu, scale

    @staticmethod
    def _baseline_features(Z: np.ndarray) -> np.ndarray:
        # Intentionally low capacity: intercept, linear axes, squares, pairwise interactions.
        n, p = Z.shape
        cols = [np.ones(n)]
        cols.extend(Z[:, j] for j in range(p))
        cols.extend(Z[:, j] ** 2 for j in range(p))
        if p <= 8:
            for i in range(p):
                for j in range(i + 1, p):
                    cols.append(Z[:, i] * Z[:, j])
        return np.column_stack(cols)

    @staticmethod
    def _ridge_fit(X: np.ndarray, y: np.ndarray, ridge: float = 1e-8) -> np.ndarray:
        eye = np.eye(X.shape[1])
        eye[0, 0] = 0.0
        return np.linalg.solve(X.T @ X + ridge * eye, X.T @ y)

    @staticmethod
    def _rmse(y: np.ndarray, pred: np.ndarray) -> float:
        return float(np.sqrt(np.mean((y - pred) ** 2)))

    @staticmethod
    def _log_likelihood(y: np.ndarray, pred: np.ndarray, sigma: np.ndarray) -> float:
        r = (y - pred) / sigma
        return float(np.sum(-0.5 * r * r - np.log(sigma * math.sqrt(2.0 * math.pi))))

    @staticmethod
    def _random_regions(rng: np.random.Generator, axis_ids: Sequence[str], count: int = 64) -> list[list[str]]:
        """Materialize diverse finite axis combinations without an order ceiling.

        ``count`` is an execution/materialization budget, not an admissibility
        bound.  Every order 1..p remains part of the exploration space and the
        full p-axis region is always addressable.  Owner/domain affiliation is
        intentionally absent from the combination gate.
        """
        p = len(axis_ids)
        if p < 1:
            return []
        axes = np.asarray(list(axis_ids), dtype=object)
        out: list[list[str]] = []
        # Deterministic anchors ensure low-, intermediate-, and full-order
        # regions are represented whenever the execution budget permits.
        anchor_orders = [1, 2, 3, 4, 8, 16, 32, 64, p]
        for k in anchor_orders:
            k = min(p, max(1, int(k)))
            ids = sorted(str(x) for x in rng.choice(axes, size=k, replace=False).tolist())
            if ids not in out:
                out.append(ids)
            if len(out) >= count:
                return out
        # Remaining materializations sample the entire order interval 1..p.
        attempts = 0
        while len(out) < count and attempts < max(16, count * 8):
            attempts += 1
            k = int(rng.integers(1, p + 1))
            ids = sorted(str(x) for x in rng.choice(axes, size=k, replace=False).tolist())
            if ids not in out:
                out.append(ids)
        return out

    @staticmethod
    def _combination_metadata(region: Sequence[str], axes: Sequence[ModelingAxis]) -> Mapping[str, Any]:
        lookup = {a.axis_id: a for a in axes}
        selected = [lookup[str(axis_id)] for axis_id in region]
        domains = sorted({a.domain for a in selected})
        owners = sorted({a.owner_id for a in selected if a.owner_id})
        return {
            "axes": list(region),
            "axis_order": len(region),
            "domains": domains,
            "owner_ids": owners,
            "cross_domain": len(domains) > 1,
            "cross_owner": len(owners) > 1,
            "owner_affiliation_is_combination_gate": False,
            "domain_affiliation_is_combination_gate": False,
            "coordinate_semantics": "JOINT_TYPED_TUPLE_REGION_NO_ARITHMETIC_IDENTIFICATION",
            "arithmetic_composition_requires_typed_contract": True,
            "research_status": "AXIS_COMBINATION_RESEARCH_CANDIDATE",
        }

    @staticmethod
    def _hypervoid_score(region: Sequence[str], materialized: Sequence[Sequence[str]]) -> float:
        r = set(region)
        if not materialized:
            return 1.0
        best = 0.0
        for row in materialized:
            m = set(str(x) for x in row)
            union = r | m
            j = len(r & m) / len(union) if union else 1.0
            best = max(best, j)
        return 1.0 - best

    @classmethod
    def _predict_frozen_model(cls, frozen: Mapping[str, Any], axis_matrix: np.ndarray, *, augmented: bool) -> np.ndarray:
        axis_ids = tuple(str(x) for x in frozen.get("axis_ids", ()))
        X = np.asarray(axis_matrix, dtype=float)
        if X.ndim != 2 or X.shape[1] != len(axis_ids):
            raise ValueError("frozen axis model input shape does not match axis_ids")
        mu = np.asarray(frozen.get("train_standardization_mu", ()), dtype=float)
        scale = np.asarray(frozen.get("train_standardization_scale", ()), dtype=float)
        if mu.shape != (X.shape[1],) or scale.shape != (X.shape[1],):
            raise ValueError("frozen standardization shape mismatch")
        Z = (X - mu) / scale
        B = cls._baseline_features(Z)
        if not augmented:
            beta = np.asarray(frozen.get("baseline_coefficients", ()), dtype=float)
            if beta.shape != (B.shape[1],):
                raise ValueError("frozen baseline coefficient shape mismatch")
            return B @ beta
        source_index = int(frozen.get("source_axis_index", -1))
        if source_index < 0 or source_index >= X.shape[1]:
            raise ValueError("invalid frozen source_axis_index")
        center = float(frozen["generated_center"]); width = float(frozen["generated_width"])
        if not math.isfinite(width) or width <= 0:
            raise ValueError("frozen generated_width must be positive")
        g = np.exp(-0.5 * ((X[:, source_index] - center) / width) ** 2)
        lookup = {name: i for i, name in enumerate(axis_ids)}
        extra = [g]
        for axis_id in frozen.get("interaction_axes", ()):
            if str(axis_id) not in lookup:
                raise ValueError(f"frozen interaction axis missing: {axis_id}")
            extra.append(g * X[:, lookup[str(axis_id)]])
        A = np.column_stack([B, *extra])
        coef = np.asarray(frozen.get("augmented_coefficients", ()), dtype=float)
        if coef.shape != (A.shape[1],):
            raise ValueError("frozen augmented coefficient shape mismatch")
        return A @ coef

    def predict_frozen_axis_candidate(self, modeling_result: Mapping[str, Any], point: Mapping[str, float]) -> Mapping[str, float]:
        """Predict a proposed measurement without requiring or reading its target."""
        frozen = modeling_result["best_axis_birth"]["frozen_model"]
        matrix = np.asarray([[float(point[a]) for a in frozen["axis_ids"]]])
        if not np.all(np.isfinite(matrix)):
            raise ValueError("measurement coordinates must be finite")
        return {"baseline_prediction": float(self._predict_frozen_model(frozen, matrix, augmented=False)[0]),
                "augmented_prediction": float(self._predict_frozen_model(frozen, matrix, augmented=True)[0])}

    def evaluate_frozen_axis_candidate(self, modeling_result: Mapping[str, Any], dataset: Mapping[str, Any]) -> Mapping[str, Any]:
        """Evaluate a frozen axis-born model on data unavailable during search."""
        ds = AxisModelingDataset.from_mapping(dataset); ds.validate()
        candidate = dict(modeling_result.get("best_axis_birth") or {})
        frozen = dict(candidate.get("frozen_model") or {})
        if not frozen:
            payload = {"status": "NO_FROZEN_AXIS_CANDIDATE", "count": len(ds.y)}
            return {**payload, "digest": digest_payload(payload)}
        expected = tuple(str(x) for x in frozen.get("axis_ids", ()))
        supplied = tuple(a.axis_id for a in ds.axes)
        if supplied != expected:
            raise ValueError(f"sealed dataset axis order mismatch: expected {expected}, got {supplied}")
        X = np.column_stack([np.asarray(a.values, dtype=float) for a in ds.axes])
        y = np.asarray(ds.y, dtype=float)
        baseline = self._predict_frozen_model(frozen, X, augmented=False)
        augmented = self._predict_frozen_model(frozen, X, augmented=True)
        rb = self._rmse(y, baseline); ra = self._rmse(y, augmented)
        scale_y = float(np.std(y)) or max(abs(float(np.mean(y))), 1.0)
        rows = [{
            "row_index": i,
            "axis_values": {a.axis_id: float(X[i, j]) for j, a in enumerate(ds.axes)},
            "observed": float(y[i]),
            "baseline_prediction": float(baseline[i]),
            "augmented_prediction": float(augmented[i]),
        } for i in range(len(y))]
        payload = {
            "schema": "phi-axis-modeling-sealed-evaluation/v1", "owner": OWNER_ID,
            "status": "SEALED_POSTFREEZE_EVALUATED", "dataset_id": ds.dataset_id, "count": len(y),
            "baseline_rmse": rb, "augmented_rmse": ra, "baseline_nrmse": rb / scale_y, "augmented_nrmse": ra / scale_y,
            "fractional_rmse_improvement": (rb - ra) / rb if rb > 0 else 0.0,
            "candidate_axis_id": candidate.get("axis_id"), "candidate_frozen_model_digest": digest_payload(frozen),
            "refit_performed": False, "rows": rows,
            "claim_boundary": {"sealed_values_used_for_search_or_fit": False, "postfreeze_evaluation_is_scientific_promotion": False},
        }
        return {**payload, "digest": digest_payload(payload)}

    def explain_frozen_regime_failure(self, modeling_result: Mapping[str, Any],
                                     independent_dataset: Mapping[str, Any]) -> Mapping[str, Any]:
        """Postfreeze domain/failure diagnosis using the *existing* born axis model.

        Neither the coefficients nor the localization center/width nor the choice
        of candidate are changed after receiving the independent observations.
        A residual-associated operator is a falsifiable explanatory hypothesis,
        not a causal mechanism or a new physical law.
        """
        original = dict(modeling_result)
        frozen_digest = original.pop("digest", None)
        if not frozen_digest or digest_payload(original) != frozen_digest:
            raise ValueError("modeling_result freeze digest mismatch")
        candidate = dict(modeling_result.get("best_axis_birth") or {})
        frozen = dict(candidate.get("frozen_model") or {})
        if not frozen:
            payload = {"schema": "phi-axis-regime-failure/v1", "status": "NO_EXECUTABLE_BORN_CANDIDATE",
                       "modeling_digest": frozen_digest, "physical_mechanism_established": False}
            return {**payload, "digest": digest_payload(payload)}
        ds = AxisModelingDataset.from_mapping(independent_dataset)
        ds.validate()
        previous = dict(modeling_result.get("dataset") or {})
        if ds.dataset_id == previous.get("dataset_id") or ds.provenance == previous.get("provenance"):
            raise ValueError("independent dataset identity and provenance must differ from discovery dataset")
        axis_ids = tuple(str(a) for a in frozen.get("axis_ids", ()))
        if tuple(a.axis_id for a in ds.axes) != axis_ids:
            raise ValueError("independent axis order differs from frozen theory")
        X = np.column_stack([np.asarray(a.values, dtype=float) for a in ds.axes])
        y = np.asarray(ds.y, dtype=float)
        baseline = self._predict_frozen_model(frozen, X, augmented=False)
        augmented = self._predict_frozen_model(frozen, X, augmented=True)
        center = float(frozen["generated_center"])
        width = float(frozen["generated_width"])
        source_index = int(frozen["source_axis_index"])
        near = np.abs(X[:, source_index] - center) <= width
        fit_rmse = float(candidate.get("train_rmse_baseline", 0.0))
        # Ratios are descriptive; they are not significance tests without a
        # calibrated independent noise/measurement model.
        reference = max(fit_rmse, 1e-12)
        def diagnostic(mask: np.ndarray) -> Mapping[str, Any] | None:
            if not np.any(mask):
                return None
            yy = y[mask]; b = baseline[mask]; a = augmented[mask]
            eb = yy-b; ea = yy-a
            rb = self._rmse(yy,b); ra = self._rmse(yy,a)
            sigma = np.asarray(ds.sigma,dtype=float)[mask] if ds.sigma is not None else None
            z = None if sigma is None else float(np.sqrt(np.mean((eb/sigma)**2)))
            return {"count": int(np.sum(mask)), "baseline_rmse": rb, "born_rmse": ra,
                    "baseline_mean_signed_residual": float(np.mean(eb)),
                    "born_mean_signed_residual": float(np.mean(ea)),
                    "baseline_to_training_rmse_ratio": rb/reference,
                    "born_fractional_rmse_improvement": float((rb-ra)/rb) if rb>0 else 0.0,
                    "baseline_standardized_rmse": z,
                    "baseline_predictive_degradation": bool(rb > 1.5*reference),
                    "measurement_noise_calibrated": bool(sigma is not None)}
        regimes = np.asarray(ds.regime_ids, dtype=object)
        regime_rows = {str(r): diagnostic(regimes==r) for r in sorted(set(ds.regime_ids))}
        full = diagnostic(np.ones(len(y),dtype=bool))
        localized = diagnostic(near)
        outside = diagnostic(~near)
        improves = full["born_fractional_rmse_improvement"] > 0.10
        localized_improves = localized is not None and localized["born_fractional_rmse_improvement"] > 0.10
        # Require no substantial harm away from the proposed feature's domain.
        no_offregion_harm = outside is None or outside["born_rmse"] <= 1.2*max(outside["baseline_rmse"],1e-12)
        supported = bool(improves and localized_improves and no_offregion_harm)
        extra = np.asarray(frozen["augmented_coefficients"],dtype=float)
        nbase = len(frozen["baseline_coefficients"])
        mechanism = {
            "status": "INDEPENDENT_PREDICTIVE_SUPPORT_NOT_CAUSAL_PROOF" if supported else "NOT_INDEPENDENTLY_SUPPORTED",
            "kind": "TRAIN_FROZEN_RESIDUAL_LOCALIZATION_OPERATOR",
            "source_axis": str(frozen["source_axis_id"]),
            "center_train_only": center, "width_train_only": width,
            "local_region_definition": "abs(source_axis - center) <= width",
            "expression": "exp(-0.5*((x-center)/width)^2) * (alpha0 + sum(alpha_j * observed_interaction_axis_j))",
            "interaction_axes": list(frozen.get("interaction_axes", ())),
            "coefficients_train_only": [float(v) for v in extra[nbase:]],
            "physical_interpretation": "UNRESOLVED_REQUIRES_INDEPENDENT_MEASUREMENT_OR_INTERVENTION",
            "causal_mechanism_established": False,
        }
        summaries = dict(previous.get("train_axis_summary", {}) or {})
        axis_support = {}
        for j, axis_id in enumerate(axis_ids):
            summary = dict(summaries.get(axis_id) or {})
            if not summary:
                continue
            low, high = float(summary["minimum"]), float(summary["maximum"])
            values = X[:, j]
            outside_count = int(np.count_nonzero((values < low - 1e-10) | (values > high + 1e-10)))
            axis_support[axis_id] = {
                "fit_minimum": low, "fit_maximum": high,
                "distinct_training_values": int(summary["unique_count"]),
                "not_identifiable_by_training_variation": int(summary["unique_count"]) <= 1,
                "heldout_outside_fit_support_count": outside_count,
            }
        unsupported_axes = [axis for axis, info in axis_support.items()
                            if info["not_identifiable_by_training_variation"]]
        extrapolated_axes = [axis for axis, info in axis_support.items()
                             if info["heldout_outside_fit_support_count"] > 0]

        # Regime-wide signed residuals suggest an omitted environmental/context
        # dependence rather than proof that the local operator is causal.
        # Both alternatives remain research hypotheses; there is no new fit.
        systematic = bool(abs(full["baseline_mean_signed_residual"]) >
                          0.75 * max(full["baseline_rmse"], 1e-12))
        frontier = {
            "status": "UNRESOLVED_REGIME_CONTEXT_MECHANISM" if systematic and not supported
                      else "LOCALIZED_OPERATOR_SUPPORTED_PREDICTIVELY" if supported
                      else "NO_IDENTIFIED_MECHANISM",
            "unidentifiable_training_axes": unsupported_axes,
            "heldout_axes_outside_fit_support": extrapolated_axes,
            "extrapolation_is_not_physical_falsification": bool(extrapolated_axes),
            "systematic_residual_ratio": float(abs(full["baseline_mean_signed_residual"]) /
                                               max(full["baseline_rmse"], 1e-12)),
            "proposed_alternative": "MISSING_REGIME_CONTEXT_OR_INTERACTION" if systematic and not supported else None,
            "next_discriminating_measurement": (
                "Acquire independently calibrated observations at matched axis values "
                "in at least two regimes, including the failing regime; freeze competing "
                "localized and context-interaction predictions before reading responses."
            ) if systematic and not supported else (
                "Challenge the frozen local operator on new regimes and on/off-localization "
                "measurements, without coefficient refitting."
            ),
            "numeric_unobserved_quantity_invented": False,
            "physical_causality_inferred_from_residuals": False,
        }
        payload = {
            "schema": "phi-axis-regime-failure/v1", "owner": OWNER_ID,
            "status": "POSTFREEZE_BOUNDARY_EVALUATED",
            "modeling_digest": frozen_digest,
            "frozen_operator_digest": digest_payload(frozen),
            "independent_dataset_id": ds.dataset_id,
            "independent_provenance": ds.provenance,
            "observation_count": len(y),
            "by_regime": regime_rows, "overall": full,
            "inside_predicted_local_region": localized,
            "outside_predicted_local_region": outside,
            "axis_fit_support": axis_support,
            "regimes_with_predictive_degradation": [r for r,v in regime_rows.items() if v["baseline_predictive_degradation"]],
            "mechanism_hypothesis": mechanism,
            "unresolved_research_frontier": frontier,
            "heldout_data_used_to_change_models_or_localization": False,
            "claim_boundary": {
                "mathematical_missing_structure_tested": True,
                "causal_physical_mechanism_established": False,
                "new_physical_law_established": False,
                "independent_world_attestation_established": False,
                "observational_prediction_is_causal_explanation": False,
                "calibration_required_for_significance": ds.sigma is None,
            },
        }
        return {**payload, "digest": digest_payload(payload)}

    def design_discriminating_experiment(self, modeling_result: Mapping[str, Any], *, observed_points: Sequence[Mapping[str, Any]] = (), maximum_points: int = 256) -> Mapping[str, Any]:
        """Generate unmeasured input points from train-frozen ranges and rank by competitor disagreement."""
        generated = [dict(x) for x in modeling_result.get("modes", {}).get("AXIS_BIRTH", {}).get("candidates", ()) if x.get("frozen_model")]
        generated = [x for x in generated if x.get("status") != "AXIS_BIRTH_REJECTED"] or generated
        generated = generated[:5]
        if not generated:
            payload = {"status": "DISCRIMINATING_EXPERIMENT_NOT_AVAILABLE", "selected_experiment": None, "rows": []}
            return {**payload, "digest": digest_payload(payload)}
        primary = generated[0]; frozen0 = dict(primary["frozen_model"]); axis_ids = tuple(str(x) for x in frozen0["axis_ids"])
        summaries = dict(modeling_result.get("dataset", {}).get("train_axis_summary", {}))
        if any(axis_id not in summaries for axis_id in axis_ids):
            raise ValueError("train_axis_summary incomplete for discriminator")
        value_sets=[]; best_source=str(primary.get("source_axis_id", "")); center=float(primary.get("center_from_train_only",0.0)); width=float(primary.get("width_from_train_only",0.0))
        for axis_id in axis_ids:
            row=dict(summaries[axis_id]); lo=float(row["minimum"]); hi=float(row["maximum"]); med=float(row["median"]); small=row.get("unique_values_if_small")
            if isinstance(small,list) and small:
                vals=[float(v) for v in small]
                if len(vals)==2 and set(round(v,12) for v in vals) != {0.0,1.0}: vals.append(0.5*(vals[0]+vals[1]))
            else: vals=[lo,med,hi]
            if axis_id==best_source and width>0: vals.extend([center-width,center,center+width])
            vals=[min(hi,max(lo,float(v))) for v in vals]
            value_sets.append(sorted(set(round(v,12) for v in vals)))
        observed=set()
        for point in observed_points:
            vals=dict(point.get("values",point))
            try: observed.add(tuple(round(float(vals[a]),12) for a in axis_ids))
            except (KeyError,TypeError,ValueError): pass
        rows=[]
        for combo in itertools.product(*value_sets):
            if len(rows) >= max(1,int(maximum_points)): break
            key=tuple(round(float(v),12) for v in combo)
            if key in observed: continue
            X=np.asarray([combo],dtype=float); predictions=[float(self._predict_frozen_model(frozen0,X,augmented=False).item())]; labels=["LOW_CAPACITY_BASELINE"]
            for cand in generated:
                frozen=dict(cand["frozen_model"])
                if tuple(str(x) for x in frozen.get("axis_ids",())) != axis_ids: continue
                predictions.append(float(self._predict_frozen_model(frozen,X,augmented=True).item())); labels.append(str(cand.get("axis_id","AXIS_BIRTH")))
            if len(predictions)<2: continue
            rows.append({"experiment_id":f"AUTO-DISC-{len(rows):04d}","axis_values":{a:float(v) for a,v in zip(axis_ids,combo)},"competitor_labels":labels,"candidate_predictions":predictions,"prediction_variance":float(np.var(predictions)),"prediction_span":float(max(predictions)-min(predictions)),"already_observed":False})
        rows.sort(key=lambda r:(-float(r["prediction_variance"]),-float(r["prediction_span"]),str(r["experiment_id"])))
        selected=rows[0] if rows else None
        payload={"schema":"phi-axis-modeling-discriminating-experiment/v1","owner":OWNER_ID,"status":"AUTO_DISAGREEMENT_EXPERIMENT_RANKED" if selected else "DISCRIMINATING_EXPERIMENT_NOT_AVAILABLE","design_policy":"AUTO_GRID_FROM_TRAIN_FROZEN_AXIS_RANGES_AND_BORN_COORDINATE_NO_TARGET_VALUES","selected_experiment":selected,"rows":rows,"invented_likelihoods":False,"sealed_holdout_values_used":False}
        return {**payload,"digest":digest_payload(payload)}

    def run_exact_research(self, request: Mapping[str, Any]) -> Mapping[str, Any]:
        """Scientific entry: no fitted baseline or ranking by residual error.

        Legacy diagnostics retain their historical implementation in run().
        Units as free text alone are insufficient to infer exact SI dimensions.
        """
        from source.organs.mathematics.scientific_axis_space import AtlasLawSpaceSearchOwner
        dataset=request.get('dataset', {})
        axes=dataset.get('axes', ())
        names=[a.get('axis_id') for a in axes]
        target=dataset.get('observable_id')
        specs=request.get('quantity_specs')
        if not names or not target or not isinstance(specs, Mapping) or not set(names+[target])<=set(specs):
            body={'status':'OPEN_EXACT_AXIS_DESCRIPTORS_REQUIRED','owner':OWNER_ID,
                  'required_input':'quantity_specs with exact SI dimensions for every axis and observable',
                  'model_fit_performed':False,'scientific_law_established':False,
                  'semantic_axis_admission':None,'canonical_registry_mutated':False}
        else:
            # Preserve supplied rational strings instead of converting to float.
            y=dataset.get('y', ())
            columns=[a.get('values', ()) for a in axes]
            if any(len(col)!=len(y) for col in columns):
                raise ValueError('observation columns must align')
            body={'status':'EXACT_AXIS_STRUCTURAL_RESEARCH_OPEN','owner':OWNER_ID,
                  'exact_search':AtlasLawSpaceSearchOwner().discover(variable_names=names,
                    values=list(zip(*columns)),target_values=y,target_name=target,quantity_specs=specs,
                    domain_ids=tuple(request.get('domain_ids', ('physics','metrology'))),
                    hypothesis_budget=request.get('hypothesis_budget',32),
                    hypothesis_cursor=request.get('hypothesis_cursor'),expression_cursor=request.get('expression_cursor')),
                  'dataset_provenance':dataset.get('provenance'),'model_fit_performed':False,
                  'scientific_law_established':False,'semantic_axis_admission':None,'canonical_registry_mutated':False}
        return {**body,'digest':digest_payload(body)}

    def run(self, request: Mapping[str, Any]) -> Mapping[str, Any]:
        ds = AxisModelingDataset.from_mapping(request.get("dataset", {}))
        ds.validate()
        seed = int(request.get("seed", 0))
        rng = np.random.default_rng(seed)
        modes = tuple(str(m).upper() for m in request.get("modes", MODES))
        unknown_modes = sorted(set(modes) - set(MODES))
        if unknown_modes:
            raise ValueError(f"unsupported AXIS-MODELING modes: {unknown_modes}")

        y = np.asarray(ds.y, dtype=float)
        X = np.column_stack([np.asarray(a.values, dtype=float) for a in ds.axes])
        axis_ids = [a.axis_id for a in ds.axes]
        regimes = np.asarray(ds.regime_ids, dtype=object)
        ood_regimes = set(str(x) for x in request.get("ood_regime_ids", ()))
        if not ood_regimes:
            unique = sorted(set(ds.regime_ids))
            ood_regimes = {unique[-1]}
        ood = np.asarray([str(r) in ood_regimes for r in regimes], dtype=bool)
        train = ~ood
        if np.count_nonzero(train) < 6 or np.count_nonzero(ood) < 2:
            raise ValueError("regime-level OOD split requires >=6 train and >=2 OOD observations")

        Z, mu, scale = self._standardize_train(X, train)
        B = self._baseline_features(Z)
        beta = self._ridge_fit(B[train], y[train])
        pred0 = B @ beta
        train_rmse0 = self._rmse(y[train], pred0[train])
        ood_rmse0 = self._rmse(y[ood], pred0[ood])
        sigma_measured = None if ds.sigma is None else np.asarray(ds.sigma, dtype=float)
        # Exploratory scale is explicitly not a measurement uncertainty.
        dof = max(1, int(np.count_nonzero(train) - B.shape[1]))
        exploratory_sigma = max(float(np.sqrt(np.sum((y[train] - pred0[train]) ** 2) / dof)), 1e-9)

        materialized = tuple(tuple(str(x) for x in row) for row in request.get("materialized_axis_sets", ()))
        random_regions = self._random_regions(rng, axis_ids)
        combination_regions = [self._combination_metadata(row, ds.axes) for row in random_regions]
        hypervoid_regions = sorted(
            ({
                **self._combination_metadata(row, ds.axes),
                "hypervoid_score": self._hypervoid_score(row, materialized),
                "research_status": "VOID_FRONTIER_CANDIDATE",
                "absence_interpretation": "UNRESOLVED_NOT_FALSE_NOT_PHYSICALLY_EMPTY",
                "candidate_explanations": [
                    "SAMPLING_GAP", "KNOWN_CONSTRAINT", "STABILITY_EXCLUSION",
                    "SELECTION_EFFECT", "MISSING_OBSERVER", "MISSING_AXIS",
                    "MISSING_REPRESENTATION", "UNKNOWN_MECHANISM_OR_LAW",
                ],
            } for row in random_regions),
            key=lambda z: (-z["hypervoid_score"], len(z["axes"]), z["axes"]),
        )[:12]

        boundary_rows: dict[str, list[int]] = {}
        extreme_score = np.zeros(len(y), dtype=float)
        for j, axis in enumerate(ds.axes):
            vals = X[:, j]
            lo, hi = np.quantile(vals[train], [0.1, 0.9])
            boundary_rows[axis.axis_id] = [int(i) for i in np.where((vals <= lo) | (vals >= hi))[0].tolist()]
            extreme_score += np.abs(Z[:, j])
        extreme_rows = [int(i) for i in np.argsort(-extreme_score)[: min(12, len(y))].tolist()]

        domains = {a.domain for a in ds.axes}
        crossdomain_rows = [row for row in combination_regions if row["cross_domain"]]
        crossowner_rows = [row for row in combination_regions if row["cross_owner"]]
        crossdomain = {
            "status": "AVAILABLE" if len(domains) >= 2 else "BLOCKED_SINGLE_DOMAIN_DATA",
            "domains": sorted(domains),
            "owner_affiliation_is_combination_gate": False,
            "domain_affiliation_is_combination_gate": False,
            "cross_domain_materialized_region_count": len(crossdomain_rows),
            "cross_owner_materialized_region_count": len(crossowner_rows),
            "materialized_region_count": len(combination_regions),
            "maximum_materialized_axis_order": max((r["axis_order"] for r in combination_regions), default=0),
            "full_dataset_axis_order_materialized": any(r["axis_order"] == len(ds.axes) for r in combination_regions),
            "search_order_ceiling": None,
            "note": "Materialization budget limits execution count only; it does not restrict admissible axis order or ownership/domain combinations.",
        }
        uncertainty_mode = {
            "status": "AVAILABLE" if sigma_measured is not None else "BLOCKED_NO_MEASUREMENT_UNCERTAINTY",
            "measurement_uncertainty_is_declared": sigma_measured is not None,
        }

        # AXIS_BIRTH: discover a residual-localized coordinate on each observed axis.
        residual = y - pred0
        generated: list[Mapping[str, Any]] = []
        binary_axis_indices = [j for j in range(X.shape[1]) if len(np.unique(X[train, j])) == 2]
        for j, axis in enumerate(ds.axes):
            unique = np.unique(X[train, j])
            if unique.size < 4:
                continue
            # Center is chosen only from train residuals. Aggregate repeated x-values.
            best_center = None
            best_strength = -math.inf
            for xv in unique:
                mask = train & np.isclose(X[:, j], xv)
                strength = float(np.mean(np.abs(residual[mask])))
                if strength > best_strength:
                    best_strength, best_center = strength, float(xv)
            spacing = float(np.median(np.diff(unique))) if unique.size > 1 else float(np.std(X[train, j]))
            spread = float(np.std(X[train, j]))
            width0 = max(abs(spacing) * 0.8, spread * 0.12, 1e-9)
            # Width refinement uses train only; OOD is untouched until final scoring.
            candidates = []
            for factor in (0.5, 0.75, 1.0, 1.25, 1.5, 2.0):
                width = width0 * factor
                g = np.exp(-0.5 * ((X[:, j] - best_center) / width) ** 2)
                extra = [g]
                interaction_axes = []
                for bj in binary_axis_indices:
                    if bj != j:
                        extra.append(g * X[:, bj])
                        interaction_axes.append(ds.axes[bj].axis_id)
                A = np.column_stack([B, *extra])
                coef = self._ridge_fit(A[train], y[train])
                pred = A @ coef
                candidates.append((self._rmse(y[train], pred[train]), width, pred, len(extra), interaction_axes, coef))
            _, width, pred1, extra_count, interaction_axes, augmented_coef = min(candidates, key=lambda z: z[0])
            g_selected = np.exp(-0.5 * ((X[:, j] - best_center) / width) ** 2)
            # Distinguish a useful derived feature from one already spanned by the
            # low-capacity baseline.  This is feature identifiability, not a claim
            # that the coordinate is an independent physical dimension.
            g_coef = self._ridge_fit(B[train], g_selected[train])
            g_resid = g_selected[train] - B[train] @ g_coef
            g_norm = float(np.linalg.norm(g_selected[train]))
            derived_feature_residual_fraction = float(np.linalg.norm(g_resid) / g_norm) if g_norm > 1e-12 else 0.0
            derived_feature_identifiability_pass = derived_feature_residual_fraction > 1e-3
            ood_rmse1 = self._rmse(y[ood], pred1[ood])
            train_rmse1 = self._rmse(y[train], pred1[train])
            eval_sigma = sigma_measured if sigma_measured is not None else np.full_like(y, exploratory_sigma)
            ll0 = self._log_likelihood(y[ood], pred0[ood], eval_sigma[ood])
            ll1 = self._log_likelihood(y[ood], pred1[ood], eval_sigma[ood])
            delta_ll = ll1 - ll0
            penalty = float(extra_count)
            score = float(delta_ll - penalty)
            # local neighborhood uses only fixed center/width perturbations and untouched OOD.
            local = []
            for dc in (-0.5, -0.25, 0.0, 0.25, 0.5):
                for wf in (0.75, 1.0, 1.25):
                    center2 = best_center + dc * max(abs(spacing), 1e-9)
                    width2 = width * wf
                    g = np.exp(-0.5 * ((X[:, j] - center2) / width2) ** 2)
                    extra = [g] + [g * X[:, bj] for bj in binary_axis_indices if bj != j]
                    A = np.column_stack([B, *extra])
                    coef = self._ridge_fit(A[train], y[train])
                    pp = A @ coef
                    local.append({
                        "center": float(center2), "width": float(width2),
                        "ood_rmse": self._rmse(y[ood], pp[ood]),
                        "ood_improves_baseline": self._rmse(y[ood], pp[ood]) < ood_rmse0,
                    })
            robust_fraction = float(np.mean([row["ood_improves_baseline"] for row in local]))
            axis_id = f"generated_residual_localization__{axis.axis_id}"
            status = (
                "AXIS_BIRTH_OOD_VALIDATED" if sigma_measured is not None and score > 0 and robust_fraction >= 0.6
                else "AXIS_BIRTH_PROMISING_EXPLORATORY" if ood_rmse1 < ood_rmse0 and robust_fraction >= 0.6
                else "AXIS_BIRTH_REJECTED"
            )
            residual_by_regime = {}
            for rid in sorted(set(ds.regime_ids)):
                mask = regimes == rid
                rr = y[mask] - pred1[mask]
                residual_by_regime[str(rid)] = {
                    "n": int(np.count_nonzero(mask)),
                    "mean": float(np.mean(rr)),
                    "rmse": float(np.sqrt(np.mean(rr * rr))),
                }
            generated.append({
                "axis_id": axis_id,
                "source_axis_id": axis.axis_id,
                "generated_coordinate": "exp(-0.5*((x-center)/width)^2)",
                "center_from_train_only": best_center,
                "width_from_train_only": float(width),
                "interaction_axes": interaction_axes,
                "frozen_model": {
                    "schema": "phi-axis-modeling-frozen-axis-candidate/v1",
                    "axis_ids": list(axis_ids),
                    "source_axis_id": axis.axis_id,
                    "source_axis_index": int(j),
                    "train_standardization_mu": [float(v) for v in mu],
                    "train_standardization_scale": [float(v) for v in scale],
                    "baseline_coefficients": [float(v) for v in beta],
                    "augmented_coefficients": [float(v) for v in augmented_coef],
                    "generated_center": float(best_center),
                    "generated_width": float(width),
                    "interaction_axes": list(interaction_axes),
                    "baseline_feature_class": "INTERCEPT_LINEAR_SQUARES_PAIRWISE",
                    "interaction_uses_raw_axis_values": True,
                    "fit_rows": int(np.count_nonzero(train)),
                    "validation_rows": int(np.count_nonzero(ood)),
                },
                "train_rmse_baseline": train_rmse0,
                "train_rmse_augmented": train_rmse1,
                "ood_rmse_baseline": ood_rmse0,
                "ood_rmse_augmented": ood_rmse1,
                "ood_rmse_fractional_improvement": float((ood_rmse0 - ood_rmse1) / ood_rmse0),
                "delta_log_likelihood_ood": float(delta_ll),
                "complexity_penalty": penalty,
                "axis_score": score,
                "derived_feature_residual_fraction": derived_feature_residual_fraction,
                "derived_feature_identifiability_pass": derived_feature_identifiability_pass,
                "score_uses_measurement_uncertainty": sigma_measured is not None,
                "exploratory_scale_if_no_sigma": None if sigma_measured is not None else exploratory_sigma,
                "local_multiscale_robust_fraction": robust_fraction,
                "local_multiscale": local,
                "residual_by_regime_after_axis": residual_by_regime,
                "status": status,
                "promotion_status": status,
                "research_status": "POTENTIAL_LAW_OR_MECHANISM_CANDIDATE",
                "epistemic_status": (
                    "OOD_SUPPORTED_CANDIDATE" if status == "AXIS_BIRTH_OOD_VALIDATED"
                    else "UNVERIFIED_CANDIDATE"
                ),
                "unknown_is_false": False,
            })
        # COMBINATION_BIRTH: use cross-domain/cross-owner axis tuples as actual
        # residual carriers.  The generic carrier is a train-frozen radial
        # localization in standardized joint-coordinate space.  This is a
        # research representation, not a claim that nature uses a radial law.
        combination_generated: list[Mapping[str, Any]] = []
        combo_budget = int(request.get("combination_materialization_budget", 48))
        combo_budget = max(0, combo_budget)
        combination_candidates = [row for row in combination_regions if row["axis_order"] >= 2][:combo_budget]
        axis_index = {axis.axis_id: j for j, axis in enumerate(ds.axes)}
        train_indices = np.where(train)[0]
        abs_train_residual = np.abs(residual[train])
        if abs_train_residual.size:
            cutoff = float(np.quantile(abs_train_residual, 0.80))
            high_local = abs_train_residual >= cutoff
        else:
            high_local = np.zeros(0, dtype=bool)
        for meta in combination_candidates:
            idx = [axis_index[a] for a in meta["axes"]]
            R = Z[:, idx]
            high_rows = train_indices[high_local] if np.count_nonzero(high_local) >= 2 else train_indices
            weights = np.abs(residual[high_rows]) + 1e-12
            center = np.average(R[high_rows], axis=0, weights=weights)
            d2 = np.mean((R - center) ** 2, axis=1)
            train_high_d2 = d2[high_rows]
            radius2 = max(float(np.median(train_high_d2)) if train_high_d2.size else 1.0, 1e-6)
            trials = []
            for rf in (0.5, 0.75, 1.0, 1.5, 2.0):
                rr2 = radius2 * rf * rf
                g = np.exp(-0.5 * d2 / rr2)
                A = np.column_stack([B, g])
                coef = self._ridge_fit(A[train], y[train])
                pred = A @ coef
                trials.append((self._rmse(y[train], pred[train]), rf, pred))
            _, radius_factor, predc = min(trials, key=lambda row: row[0])
            ood_rmsec = self._rmse(y[ood], predc[ood])
            train_rmsec = self._rmse(y[train], predc[train])
            robust = float(np.mean([
                self._rmse(y[ood], trial_pred[ood]) < ood_rmse0
                for _, _, trial_pred in trials
            ]))
            improvement = float((ood_rmse0 - ood_rmsec) / ood_rmse0) if ood_rmse0 > 0 else 0.0
            supported = sigma_measured is not None and improvement > 0 and robust >= 0.6
            promising = improvement > 0 and robust >= 0.6
            promotion_status = (
                "COMBINATION_BIRTH_OOD_VALIDATED" if supported
                else "COMBINATION_BIRTH_PROMISING_EXPLORATORY" if promising
                else "COMBINATION_BIRTH_NOT_PROMOTED"
            )
            combination_generated.append({
                **meta,
                "combination_id": "generated_joint_localization__" + "__".join(meta["axes"]),
                "generated_coordinate": "exp(-0.5*mean((z-center)^2)/radius2)",
                "center_standardized_train_only": [float(v) for v in np.asarray(center).ravel()],
                "radius2_train_only": float(radius2 * radius_factor * radius_factor),
                "train_rmse_baseline": train_rmse0,
                "train_rmse_augmented": train_rmsec,
                "ood_rmse_baseline": ood_rmse0,
                "ood_rmse_augmented": ood_rmsec,
                "ood_rmse_fractional_improvement": improvement,
                "local_radius_robust_fraction": robust,
                "promotion_status": promotion_status,
                "research_status": "POTENTIAL_LAW_OR_MECHANISM_CANDIDATE",
                "epistemic_status": "OOD_SUPPORTED_CANDIDATE" if supported else "UNVERIFIED_CANDIDATE",
                "unknown_is_false": False,
                "canonical_axis_registration_allowed_directly": False,
                "claim_boundary": "Joint residual carrier is a representation candidate; physical semantics require owner/bridge/ontology resolution and scientific promotion.",
            })
        combination_generated.sort(key=lambda r: (r["ood_rmse_augmented"], -r["local_radius_robust_fraction"], r["combination_id"]))
        best_combination = combination_generated[0] if combination_generated else None

        generated.sort(key=lambda r: (r["ood_rmse_augmented"], -r["local_multiscale_robust_fraction"], r["axis_id"]))
        best_axis = generated[0] if generated else None

        semantic_admission = None
        if best_axis is not None and best_axis["status"] != "AXIS_BIRTH_REJECTED":
            source = next(a for a in ds.axes if a.axis_id == best_axis["source_axis_id"])
            proposal = DynamicAxisProposal(
                proposal_id=f"AXIS-MODELING-{ds.dataset_id}-{best_axis['source_axis_id']}",
                domain_id=source.domain,
                axis_id=str(best_axis["axis_id"]),
                description_ru=f"Сгенерированная координата локализации устойчивого residual по оси {source.axis_id}",
                value_kind="CONTINUOUS_RANGE",
                physical_or_information_meaning="Data-derived proximity coordinate to a residual-localized regime; physical mechanism remains unresolved until an independent owner identifies it.",
                measurement_protocol=f"Compute from measured {source.axis_id} using center/width frozen on training regimes only.",
                units_or_normalization="dimensionless",
                expected_range={"minimum": 0.0, "maximum": 1.0},
                falsifiable_advantage="Must improve regime-level OOD prediction after complexity penalty and survive local center/width perturbations.",
                redundancy_test="Compare against canonical axes and reject if an existing axis already encodes the same residual-localized coordinate.",
                provenance_evidence=(ds.provenance,),
            )
            semantic_admission = DynamicAxisAdmissionOwner().assess(proposal)

        single_structure = bool(best_axis and best_axis["status"] != "AXIS_BIRTH_REJECTED")
        combination_structure = bool(best_combination and best_combination["promotion_status"] != "COMBINATION_BIRTH_NOT_PROMOTED")
        any_research_candidate = bool(generated or combination_generated or hypervoid_regions)
        scientific_status = (
            "STRUCTURE_FOUND_PROMOTION_BLOCKED" if (single_structure or combination_structure)
            else "CANDIDATES_RETAINED_NOT_PROMOTED" if any_research_candidate
            else "NO_RESEARCH_CANDIDATE_MATERIALIZED"
        )
        if sigma_measured is not None and (
            (best_axis and best_axis["status"] == "AXIS_BIRTH_OOD_VALIDATED")
            or (best_combination and best_combination["promotion_status"] == "COMBINATION_BIRTH_OOD_VALIDATED")
        ):
            scientific_status = "STRUCTURE_FOUND_READY_FOR_PROMOTION_CORE_NOT_PROMOTED"

        result = {
            "schema": SCHEMA,
            "owner": OWNER_ID,
            "dataset": {
                "dataset_id": ds.dataset_id,
                "observable_id": ds.observable_id,
                "observable_units": ds.observable_units,
                "n_observations": len(ds.y),
                "axis_ids": axis_ids,
                "axis_domains": {a.axis_id: a.domain for a in ds.axes},
                "axis_owner_ids": {a.axis_id: (a.owner_id or "UNSPECIFIED_OR_SHARED") for a in ds.axes},
                "regimes": sorted(set(ds.regime_ids)),
                "ood_regimes": sorted(ood_regimes),
                "measurement_uncertainty_declared": sigma_measured is not None,
                "provenance": ds.provenance,
                "train_axis_summary": {
                    axis.axis_id: {
                        "minimum": float(np.min(X[train, idx])),
                        "maximum": float(np.max(X[train, idx])),
                        "median": float(np.median(X[train, idx])),
                        "unique_count": int(len(np.unique(X[train, idx]))),
                        "unique_values_if_small": [float(v) for v in np.unique(X[train, idx])] if len(np.unique(X[train, idx])) <= 6 else None,
                    }
                    for idx, axis in enumerate(ds.axes)
                },
                "freeze_split": {
                    "fit_regimes": sorted(set(str(r) for r in regimes[train])),
                    "validation_regimes": sorted(ood_regimes),
                    "fit_count": int(np.count_nonzero(train)),
                    "validation_count": int(np.count_nonzero(ood)),
                },
            },
            "seed": seed,
            "modes": {
                "RANDOM": {"status": "EXECUTED", "regions": combination_regions[:12], "search_order_ceiling": None},
                "HYPERVOID": {"status": "EXECUTED", "regions": hypervoid_regions},
                "VOID_FRONTIER": {
                    "status": "EXECUTED",
                    "regions": hypervoid_regions,
                    "void_is_proof_of_physical_absence": False,
                    "voids_are_priority_research_targets": True,
                },
                "BOUNDARY": {"status": "EXECUTED", "rows_by_axis": boundary_rows},
                "EXTREME": {"status": "EXECUTED", "row_indices": extreme_rows},
                "CROSSDOMAIN": crossdomain,
                "UNCERTAINTY": uncertainty_mode,
                "AXIS_BIRTH": {"status": "EXECUTED", "candidates": generated},
                "COMBINATION_BIRTH": {
                    "status": "EXECUTED",
                    "materialization_budget": combo_budget,
                    "materialized_candidates": combination_generated,
                    "search_order_ceiling": None,
                    "owner_or_domain_affiliation_blocks_combination": False,
                },
            },
            "baseline": {
                "model_class": "LOW_CAPACITY_POLYNOMIAL_INTERACTION_BASELINE",
                "train_rmse": train_rmse0,
                "ood_rmse": ood_rmse0,
                "exploratory_residual_scale_not_measurement_uncertainty": None if sigma_measured is not None else exploratory_sigma,
            },
            "best_axis_birth": best_axis,
            "best_combination_birth": best_combination,
            "semantic_axis_admission": semantic_admission,
            "combination_semantic_admission": {
                "status": "RESEARCH_LOCAL_COMPOSITE_COORDINATE_REQUIRES_TYPED_OWNER_RESOLUTION" if best_combination else "NO_COMBINATION_MATERIALIZED",
                "canonical_registry_mutated": False,
                "single_domain_owner_required_for_exploration": False,
            },
            "exploration_promotion_split": {
                "exploration_space_restricted_by_candidate_registry": False,
                "exploration_space_restricted_by_owner_affiliation": False,
                "exploration_space_restricted_by_domain_affiliation": False,
                "exploration_axis_order_ceiling": None,
                "promotion_remains_strict": True,
                "high_dimensionality_changes_confidence_not_search_rights": True,
            },
            "final_status": scientific_status,
            "promotion_allowed": False,
            "claim_boundary": {
                "axis_modeling_found_structure": single_structure or combination_structure,
                "research_candidates_retained": any_research_candidate,
                "unknown_candidate_is_false": False,
                "void_region_is_physical_absence": False,
                "new_physical_axis_established": False,
                "new_law_established": False,
                "canonical_registry_mutated": False,
                "reason": "AXIS-MODELING exploration retains potential mechanisms and void/frontier candidates. ScientificPromotionCore alone may promote; failed or incomplete promotion evidence does not make an unknown real-world candidate false.",
            },
        }
        result["digest"] = digest_payload(result)
        return result
