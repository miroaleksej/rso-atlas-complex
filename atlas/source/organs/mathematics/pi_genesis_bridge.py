"""Canonical bounded Pi-coordinate representation diagnostics for Atlas Math-Only.

This is a fully specified native *representation diagnostic*, not a scientific
promotion engine or a recreation of the absent external OperatorGenesisOwner.
Selection depends exclusively on FIT.  SEAL cannot influence model, degree,
family, coefficients, complexity or stopping decisions.  The frozen candidate
is tested on SEAL once, after selection; no WORLD evidence is implied.

The polynomial/Laurent language consists of subsets E of exponents
{-d,...,-1,0,1,...,d} (or {0,...,d}), with 0 in E and |E| <= max_terms.
Each model is sum_{e in E} c_e PI^e.  Exhaustive deterministic enumeration is
bounded by max_families_examined.  Coefficients are numeric least squares,
not exact rational or formal identities.  Finite data cannot prove a law.
"""
from __future__ import annotations

from itertools import combinations, combinations_with_replacement
from fractions import Fraction
import random
from math import isfinite, log
from typing import Any, Mapping, Sequence
import hashlib
import json
import math

import numpy as np

from source.organs.foundation.schema import digest_payload

OWNER_ID = "PI-GENESIS-BRIDGE/2.0.0"


def _dataset(pi: Sequence[float], y: Sequence[float], name: str) -> tuple[np.ndarray, np.ndarray]:
    x = np.asarray(pi, dtype=np.float64)
    v = np.asarray(y, dtype=np.float64)
    if x.ndim != 1 or v.ndim != 1 or len(x) != len(v) or len(x) < 2:
        raise ValueError(f"{name}: equal nonempty one-dimensional PI and target arrays required")
    if not np.isfinite(x).all() or not np.isfinite(v).all():
        raise ValueError(f"{name}: non-finite inputs forbidden")
    return x, v


def _features(x: np.ndarray, exponents: tuple[int, ...]) -> np.ndarray | None:
    with np.errstate(over="ignore", divide="ignore", invalid="ignore", under="ignore"):
        a = np.column_stack([np.power(x, e) for e in exponents])
    return a if np.isfinite(a).all() else None


def _metrics(y: np.ndarray, p: np.ndarray) -> dict[str, Any]:
    if p.shape != y.shape or not np.isfinite(p).all():
        return {"nrmse": None, "median_relative_error": None, "p90_relative_error": None,
                "max_relative_error": None, "sse": None}
    with np.errstate(over="ignore", invalid="ignore", divide="ignore"):
        diff = p-y
        sse = float(np.dot(diff, diff))
        spread = float(np.std(y))
        nrmse = float(np.sqrt(sse/len(y))/spread) if spread > 0 else None
        rel = np.abs(diff)/np.maximum(np.abs(y), 1e-300)
    return {"nrmse": nrmse if nrmse is not None and isfinite(nrmse) else None,
            "median_relative_error": float(np.median(rel)) if np.isfinite(rel).all() else None,
            "p90_relative_error": float(np.quantile(rel, .9)) if np.isfinite(rel).all() else None,
            "max_relative_error": float(np.max(rel)) if np.isfinite(rel).all() else None,
            "sse": sse if isfinite(sse) else None}


def _gain_bp(baseline_sse: float, winner_sse: float | None) -> int | None:
    if winner_sse is None or not isfinite(baseline_sse):
        return None
    if baseline_sse <= 0:
        return 0 if winner_sse <= 0 else None
    return int(round(10_000*(1-winner_sse/baseline_sse)))


def _exact_linear_solve(matrix: list[list[Fraction]], vector: list[Fraction]) -> tuple[Fraction, ...] | None:
    """Gauss–Jordan over Q; singular normal equations mean inadmissible model."""
    n = len(vector)
    augmented = [[*matrix[i], vector[i]] for i in range(n)]
    for col in range(n):
        pivot = next((row for row in range(col, n) if augmented[row][col]), None)
        if pivot is None:
            return None
        augmented[pivot], augmented[col] = augmented[col], augmented[pivot]
        divisor = augmented[col][col]
        augmented[col] = [x / divisor for x in augmented[col]]
        for row in range(n):
            if row != col and augmented[row][col]:
                factor = augmented[row][col]
                augmented[row] = [x - factor*y for x, y in zip(augmented[row], augmented[col], strict=True)]
    return tuple(augmented[i][-1] for i in range(n))


def _exact_fit(features: list[tuple[Fraction, ...]], values: list[Fraction]) -> tuple[tuple[Fraction, ...], Fraction] | None:
    if not features or not values or len(features) != len(values):
        return None
    n = len(features[0])
    if not n or len(features) < n:
        return None
    normal = [[sum((r[i]*r[j] for r in features), Fraction(0))
               for j in range(n)] for i in range(n)]
    rhs = [sum((r[i]*y for r,y in zip(features, values, strict=True)), Fraction(0)) for i in range(n)]
    params = _exact_linear_solve(normal, rhs)
    if params is None:
        return None
    sse = sum(( (y-sum((v*a for v,a in zip(row,params,strict=True)),Fraction(0)))**2
                for row,y in zip(features,values,strict=True)), Fraction(0))
    return params,sse


def _exact_feature(row: Mapping[str, Fraction], terms: tuple[tuple[tuple[str, int], ...], ...]) -> tuple[Fraction, ...] | None:
    result=[]
    for term in terms:
        v=Fraction(1)
        for axis,power in term:
            x=row[axis]
            if x==0 and power<0:
                return None
            v*=x**power
        result.append(v)
    return tuple(result)


def _exact_input_rows(rows: Sequence[Mapping[str, Any]], axes: tuple[str, ...], part: str):
    out=[]; ids=set()
    for item in rows:
        sample=str(item['sample_id'])
        if sample in ids:
            raise ValueError(f'duplicate {part} sample ID')
        ids.add(sample)
        raw=item['values']
        if any(axis not in raw for axis in axes):
            raise ValueError(f'missing {part} input coordinate')
        xs={axis:Fraction(str(raw[axis])) for axis in axes}
        y=Fraction(str(item['target']))
        out.append((sample,xs,y))
    return tuple(out)


def _multiaxis_terms(axes: tuple[str,...], degree: int, allow_negative: bool,
                     limit: int):
    """Preregistered finite prefix; never enumerate a 500-axis combinatorial set."""
    atoms=[()]; truncated=False
    for width in range(1, degree+1):
        for multiset in combinations_with_replacement(axes,width):
            counts={}
            for a in multiset:
                counts[a]=counts.get(a,0)+1
            signed=(1,-1) if allow_negative else (1,)
            for sign in signed:
                term=tuple((a,sign*c) for a,c in sorted(counts.items()))
                if len(atoms)>=limit:
                    truncated=True
                    return tuple(atoms),truncated
                atoms.append(term)
    return tuple(atoms),truncated


class PiGenesisBridgeOwner:
    owner_id = OWNER_ID

    def contract(self) -> Mapping[str, Any]:
        core = {
            "schema": "atlas-pi-native-grammar-contract/v2", "owner": OWNER_ID,
            "role": "BOUNDED_FIT_ONLY_PI_REPRESENTATION_ADEQUACY_DIAGNOSTIC",
            "delegation": {
                "monomial_laurent_grammar_owner": "ATLAS_MATHEMATICS_NATIVE_RESTRICTED_PI_GRAMMAR",
                "rational_phi_diagnostic": "BOUNDED_FIT_ONLY_DIAGNOSTIC",
                "multiaxis_exact_rational_genesis": "BOUNDED_FIT_ONLY_WITH_WHOLE_PIPELINE_NULL",
                "original_external_operator_genesis_equivalence_claimed": False,
            },
            "claim_boundary": {
                "diagnostic_is_law_promotion": False,
                "pipeline_null_run": False,
                "external_operator_genesis_original_algorithm_fully_recovered": False,
                "heldout_target_used_to_select_model": False,
                "coefficients_are_exact_rationals": False,
            },
        }
        return {**core, "digest": digest_payload(core)}

    def diagnose_monomial_grammar(
        self, *, pi_fit: Sequence[float], y_fit: Sequence[float],
        pi_seal: Sequence[float], y_seal: Sequence[float],
        max_terms: int = 6, max_degree: int = 8,
        allow_negative_exponents: bool = False,
        max_families_examined: int = 20_000,
        null_permutation_count: int = 0,
        null_random_seed: int = 0,
        null_alpha_bp: int = 500,
        exchangeability_assumption: str | None = None,
    ) -> Mapping[str, Any]:
        xf, yf = _dataset(pi_fit, y_fit, "FIT")
        # Validate SEAL type and domain now, but never use its target for selection.
        xs, ys = _dataset(pi_seal, y_seal, "SEAL")
        mt, md, budget = int(max_terms), int(max_degree), int(max_families_examined)
        if not (1 <= mt <= 16 and 0 <= md <= 32 and 1 <= budget <= 200_000):
            raise ValueError("grammar limits outside declared finite range")
        if null_permutation_count:
            if not (1 <= null_permutation_count <= 10000):
                raise ValueError("null_permutation_count must be between 1 and 10000")
            if not (1 <= null_alpha_bp < 10000):
                raise ValueError("null_alpha_bp must lie in [1,10000)")
            if exchangeability_assumption != "IID_ROWS":
                raise ValueError("pipeline permutation null requires explicit IID_ROWS exchangeability")
            if not (0 <= null_random_seed < 2**63):
                raise ValueError("null_random_seed outside reproducible nonnegative range")
        if allow_negative_exponents and (np.any(xf == 0) or np.any(xs == 0)):
            raise ValueError("Laurent grammar cannot evaluate PI=0")
        available = tuple(range(-md, md+1)) if allow_negative_exponents else tuple(range(0, md+1))
        nonconstant = tuple(e for e in available if e != 0)
        # Controlled grammar enumerates all exponent subsets with mandatory constant.
        examined, valid = 0, 0
        best = None
        # Model choice is strictly train-only BIC; one unique comparator after ties.
        for extra in range(min(mt-1, len(nonconstant))+1):
            for chosen in combinations(nonconstant, extra):
                if examined >= budget:
                    break
                examined += 1
                exponents = tuple(sorted((0, *chosen)))
                k = len(exponents)
                if len(xf) <= k:
                    continue
                a = _features(xf, exponents)
                if a is None:
                    continue
                try:
                    coeff, _residuals, rank, sing = np.linalg.lstsq(a, yf, rcond=None)
                except np.linalg.LinAlgError:
                    continue
                if rank != k or sing[-1] <= 0 or sing[0]/sing[-1] > 1e12 or not np.isfinite(coeff).all():
                    continue
                pred = a @ coeff
                sse = _metrics(yf, pred)["sse"]
                if sse is None:
                    continue
                valid += 1
                # BIC is a declared selection rule; zero residual uses a finite floor.
                noise_floor = 16*np.finfo(np.float64).eps*max(1.0, float(np.max(np.abs(yf))))
                score = len(yf)*log(max(sse/len(yf), noise_floor**2)) + k*log(len(yf))
                key = (score, k, exponents)
                if best is None or key < best[0]:
                    best = (key, exponents, coeff, pred, sse)
            if examined >= budget:
                break
        base = {
            "schema": "atlas-pi-native-grammar-diagnostic/v2", "owner": OWNER_ID,
            "grammar": {"max_terms": mt, "max_degree": md,
                        "allow_negative_exponents": bool(allow_negative_exponents),
                        "require_constant_term": True},
            "families_examined": examined, "admissible_families": valid,
            "max_families_examined": budget,
            "enumeration_truncated": examined >= budget,
            "selection_dataset": "FIT_ONLY", "selection_criterion": "TRAIN_BIC_WITH_NUMERIC_LS",
            "promotion_attempted": False, "pipeline_null_run": False,
            "claim_boundary": {"representation_diagnostic_is_law_promotion": False,
                               "target_used_to_redefine_pi": False,
                               "seal_target_used_for_selection": False,
                               "external_operator_genesis_equivalence_established": False,
                               "formal_exact_polynomial_identity_proved": False},
        }
        if best is None:
            core = {**base, "status": "NO_ADMISSIBLE_FINITE_PI_FAMILY"}
            return {**core, "digest": digest_payload(core)}
        key, exps, coeff, pf, train_sse = best
        # Whole-pipeline null replays the entire declared grammar (including BIC
        # selection and all numerical admissibility gates) on every permuted FIT
        # target.  It never permutes, fits, scores, or selects using heldout SEAL.
        # This is a conditional IID-row permutation test, NOT a proof of law.
        pipeline_null = None
        if null_permutation_count:
            original_sse = float(train_sse)
            fit_constant_sse = float(np.sum((yf - np.mean(yf)) ** 2))
            observed = original_sse / fit_constant_sse if fit_constant_sse > 0 else 1.0
            rng = np.random.default_rng(null_random_seed)
            null_stats = []
            for _ in range(null_permutation_count):
                permuted = yf[rng.permutation(len(yf))]
                # Only the frozen x coordinates are passed to the selection
                # routine; all null SEAL answers are synthetic constants.
                replay = self.diagnose_monomial_grammar(
                    pi_fit=xf.tolist(), y_fit=permuted.tolist(),
                    pi_seal=xs.tolist(), y_seal=[0.0] * len(xs),
                    max_terms=mt, max_degree=md,
                    allow_negative_exponents=allow_negative_exponents,
                    max_families_examined=budget,
                    null_permutation_count=0,
                )
                replay_sse = (replay.get("fit_metrics") or {}).get("sse")
                if replay_sse is None or fit_constant_sse <= 0:
                    null_stats.append(1.0)
                else:
                    null_stats.append(float(replay_sse) / fit_constant_sse)
            extreme = sum(v <= observed + 1e-14 for v in null_stats)
            numerator = 1 + extreme
            denominator = 1 + null_permutation_count
            p_value = numerator / denominator
            sufficient = denominator * null_alpha_bp >= 10000
            decision = ("PASS_PIPELINE_NULL_DIAGNOSTIC" if sufficient and
                        p_value <= null_alpha_bp / 10000 else
                        "INSUFFICIENT_NULL_RESOLUTION" if not sufficient else
                        "FAIL_PIPELINE_NULL_DIAGNOSTIC")
            null_core = {
                "schema": "atlas-pi-whole-selection-pipeline-null/v1",
                "status": decision,
                "calibration_scope": "FIT_ONLY_COMPLETE_FAMILY_ENUMERATION_AND_BIC_SELECTION",
                "conditional_assumption": "IID_ROWS_PERMUTATION_EXCHANGEABILITY",
                "observed_fit_sse_ratio": observed,
                "null_best_fit_sse_ratios": null_stats,
                "extreme_null_count": extreme,
                "empirical_p_numerator": numerator,
                "empirical_p_denominator": denominator,
                "empirical_p": p_value,
                "permutation_count": null_permutation_count,
                "random_seed": null_random_seed,
                "alpha_bp": null_alpha_bp,
                "resolution_sufficient": sufficient,
                "frozen_family_selection_independent_of_seal": True,
                "null_calibrates_seal_generalization": False,
                "automatic_law_promotion": False,
            }
            pipeline_null = {**null_core, "digest": digest_payload(null_core)}
        # SEAL is accessed only after family and its FIT coefficients are frozen.
        a_seal = _features(xs, exps)
        ps = a_seal @ coeff if a_seal is not None else np.full_like(ys, np.nan)
        frozen = {"exponents": list(exps), "coefficients": [float(c) for c in coeff],
                  "fit_selection_bic": float(key[0]), "fit_sse": float(train_sse),
                  "fit_count": len(xf)}
        base_const = float(np.mean(yf))
        baseline_seal_sse = _metrics(ys, np.full_like(ys, base_const))["sse"]
        sealed = _metrics(ys, ps)
        core = {**base,
                "status": "PI_COORDINATE_NATIVE_REPRESENTATION_DIAGNOSED",
                "winner_family_id": "PI-FAMILY-"+digest_payload({"exponents": list(exps)})[:20].upper(),
                "winner_family": {"kind": "UNIVARIATE_MONOMIAL_LAURENT", "input_axis": "PI",
                                  "exponents": list(exps), "complexity": len(exps)},
                "parameters": [float(c) for c in coeff],
                "frozen_fit_candidate": {**frozen, "digest": digest_payload(frozen)},
                "fit_metrics": _metrics(yf, pf), "seal_metrics": sealed,
                "fit_nrmse": _metrics(yf, pf)["nrmse"], "seal_nrmse": sealed["nrmse"],
                "sealed_gain_bp_vs_fit_constant": _gain_bp(baseline_seal_sse, sealed["sse"])}
        if pipeline_null is not None:
            core["whole_pipeline_null"] = pipeline_null
        return {**core, "digest": digest_payload(core)}

    def diagnose_multiaxis_operator_genesis(
        self, *, input_axes: Sequence[str], rows_propose: Sequence[Mapping[str, Any]],
        rows_fit: Sequence[Mapping[str, Any]], rows_seal: Sequence[Mapping[str, Any]],
        max_degree: int = 2, max_terms: int = 3, max_families_examined: int = 500,
        allow_negative_exponents: bool = False,
        permutation_count: int = 0, null_random_seed: int = 0,
        alpha_bp: int = 500, min_sealed_gain_bp: int = 500,
        quarantine_epochs: int = 3, exchangeability_assumption: str | None = None,
    ) -> Mapping[str, Any]:
        """Exact Q-valued candidate genesis over multiple scientific axes.

        Proposal/FIT/SEAL sample IDs must be pairwise disjoint. A deterministic
        grammar prefix is enumerated, ranked using FIT only (penalized SSE), and
        frozen before *any* held-out outcome is evaluated. If null is requested,
        *every* permutation reruns selection over the same full prefix on FIT.
        No candidate is registered or credited from this diagnostic.
        """
        axes=tuple(str(a) for a in input_axes)
        if not axes or len(set(axes))!=len(axes):
            raise ValueError('nonempty distinct input axes required')
        if int(max_degree)<1 or int(max_terms)<1:
            raise ValueError('positive finite grammar tranche degree and term count required')
        if not 1<=int(max_families_examined)<=10000:
            raise ValueError('bounded grammar requires 1..10000 examined families')
        if not 0<=int(permutation_count)<=999:
            raise ValueError('permutation budget outside 0..999')
        if not 1<=int(alpha_bp)<10000 or not 0<=int(min_sealed_gain_bp)<=10000:
            raise ValueError('invalid preregistered promotion thresholds')
        if int(quarantine_epochs)<0:
            raise ValueError('negative quarantine forbidden')
        if int(permutation_count)*int(max_families_examined)>250_000:
            raise ValueError('pre-registered permutation x grammar budget exceeds 250000 exact fits')
        if permutation_count and exchangeability_assumption!='IID_ROWS':
            raise ValueError('permutation null requires explicit IID_ROWS assumption')
        if not 0<=int(null_random_seed)<2**63:
            raise ValueError('invalid deterministic null seed')
        proposal=_exact_input_rows(rows_propose,axes,'PROPOSE')
        fit=_exact_input_rows(rows_fit,axes,'FIT')
        seal=_exact_input_rows(rows_seal,axes,'SEAL')
        if not proposal or len(fit)<3 or len(seal)<2:
            raise ValueError('nonempty proposal, at least 3 FIT and 2 SEAL samples required')
        pids={r[0] for r in proposal}; fids={r[0] for r in fit}; sids={r[0] for r in seal}
        if pids&fids or pids&sids or fids&sids:
            raise ValueError('PROPOSE/FIT/SEAL sample IDs must be disjoint')
        prefix_limit=min(10000, max_families_examined+1)
        atoms, atom_truncated=_multiaxis_terms(axes,int(max_degree),bool(allow_negative_exponents),prefix_limit)
        families=[]; truncated=atom_truncated
        # The constant term is mandatory to preserve a common base model.
        constant=()
        nonconstant=atoms[1:]
        for extra in range(0,min(max_terms-1,len(nonconstant))+1):
            for chosen in combinations(nonconstant,extra):
                if len(families)>=max_families_examined:
                    truncated=True
                    break
                families.append((constant,*chosen))
            if len(families)>=max_families_examined:
                break

        xf=[r[1] for r in fit];yf=[r[2] for r in fit]
        xs=[r[1] for r in seal];ys=[r[2] for r in seal]
        null_const=sum(yf,Fraction(0))/len(yf)
        base_fit=sum(((y-null_const)**2 for y in yf),Fraction(0))
        if base_fit==0:
            raise ValueError('FIT target is constant; new operator not identifiable')

        def rank_fit(target: list[Fraction]):
            records=[]
            for terms in families:
                if len(terms)>len(xf):
                    continue
                features=[_exact_feature(row,terms) for row in xf]
                if any(r is None for r in features):
                    continue
                result=_exact_fit(features,target)
                if result is None:
                    continue
                params,sse=result
                # FIT-only model selection: log SSE with fixed finite floor;
                # underdetermined models are excluded by exact rational rank.
                log_mse=(math.log(sse.numerator)-math.log(sse.denominator)-math.log(len(target))) if sse else float('-inf')
                score=len(target)*max(log_mse,math.log(1e-24))+len(terms)*math.log(len(target))
                complexity=len(terms)+sum(sum(abs(p) for _,p in term) for term in terms)
                records.append(((score,complexity,str(terms)),terms,params,sse))
            if not records:
                return None,0
            return min(records,key=lambda rec:rec[0]),len(records)

        winner,admissible=rank_fit(yf)
        grammar={'axes':axes,'max_degree':int(max_degree),'max_terms':int(max_terms),
                 'negative_exponents':bool(allow_negative_exponents),
                 'max_families_examined':int(max_families_examined),
                 'require_constant_term':True,'enumeration_truncated':truncated}
        if winner is None:
            core={'schema':'atlas-multiaxis-exact-genesis/v1','status':'NO_ADMISSIBLE_FIT_FAMILY',
                  'grammar':grammar,'families_examined':len(families),'admissible_families':0,
                  'scientific_law_established':False}
            return {**core,'digest':digest_payload(core)}
        _,terms,params,fit_sse=winner
        terms_json=[[[axis,power] for axis,power in term] for term in terms]
        frozen={'family_terms':terms_json,'parameters_exact':[str(x) for x in params],
                'fit_sse_exact':str(fit_sse),'selection':'FIT_ONLY_EXACT_RATIONAL_LS_PENALIZED_SSE',
                'fit_sample_ids':[r[0] for r in fit],
                'propose_sample_ids':[r[0] for r in proposal],
                'seal_sample_ids':[r[0] for r in seal],
                'grammar':grammar}
        frozen['digest']=digest_payload(frozen)
        # Whole-pipeline null uses only the FIT target. It reruns grammar choice.
        pipeline_null=None
        if permutation_count:
            rng=random.Random(int(null_random_seed))
            observed=fit_sse/base_fit
            ratios=[]
            for _ in range(int(permutation_count)):
                shuffled=yf[:];rng.shuffle(shuffled)
                chosen,_=rank_fit(shuffled)
                b=sum(shuffled,Fraction(0))/len(shuffled)
                constant_sse=sum(((y-b)**2 for y in shuffled),Fraction(0))
                ratios.append((chosen[3]/constant_sse) if chosen is not None and constant_sse else Fraction(1))
            extreme=sum(x<=observed for x in ratios)
            pnum=extreme+1;pden=int(permutation_count)+1
            resolution=(pden*int(alpha_bp)>=10000)
            status=('INSUFFICIENT_NULL_RESOLUTION' if not resolution else
                    'PASS_PIPELINE_NULL' if 10000*pnum<=int(alpha_bp)*pden else
                    'FAIL_PIPELINE_NULL')
            nr={'status':status,'null_permutation_count':int(permutation_count),
                'null_seed':int(null_random_seed),
                'exchangeability_assumption':'IID_ROWS',
                'calibration_scope':'FULL_FIT_GRAMMAR_SELECTION_REPLAY',
                'p_numerator':pnum,'p_denominator':pden,'empirical_p':pnum/pden,
                'observed_fit_sse_ratio_exact':str(observed),
                'permuted_fit_sse_ratios_exact':[str(v) for v in ratios]}
            pipeline_null={**nr,'digest':digest_payload(nr)}

        features_seal=[_exact_feature(row,terms) for row in xs]
        if any(r is None for r in features_seal):
            seal_sse=None;gain=None
            seal_status='DOMAIN_GUARD_FAILURE'
        else:
            seal_sse=sum(((y-sum((a*v for a,v in zip(row,params,strict=True)),Fraction(0)))**2
                          for row,y in zip(features_seal,ys,strict=True)), Fraction(0))
            incumbent=sum(((y-null_const)**2 for y in ys),Fraction(0))
            gain=int(10000*(1-seal_sse/incumbent)) if incumbent>0 else 0
            seal_status='EVALUATED_ONCE_AFTER_FREEZE'
        eligible=(not truncated and gain is not None and gain>=min_sealed_gain_bp
                  and pipeline_null is not None and pipeline_null['status']=='PASS_PIPELINE_NULL')
        # A promotable certificate is not a theorem, and is not automatically
        # added to a registry: credit and quarantine require a separate commit.
        core={'schema':'atlas-multiaxis-exact-genesis/v1',
              'status':('ELIGIBLE_QUARANTINED_OPERATOR_CANDIDATE' if eligible else 'RESEARCH_CANDIDATE_NOT_PROMOTED'),
              'fit_frozen':frozen,'fit_frozen_digest':frozen['digest'],
              'grammar':grammar,'families_examined':len(families),
              'admissible_families':admissible,'seal_status':seal_status,
              'seal_sse_exact':str(seal_sse) if seal_sse is not None else None,
              'sealed_gain_bp':gain,'whole_pipeline_null':pipeline_null,
              'eligible_for_separate_quarantine_commit':eligible,
              'suggested_quarantine_epochs':int(quarantine_epochs),
              'candidate_registered':False,'automatic_strategy_credit_given':False,
              'claim_boundary':{
                  'single_domain_exact_rational_family':True,
                  'FIT_selection_independent_of_SEAL_target':True,
                  'whole_pipeline_null_only_under_exchangeability':True,
                  'complete_infinite_operator_space_enumerated':False,
                  'same_as_original_legacy_seal_based_selection':False,
                  'scientific_law_established':False,
                  'independent_WORLD_attestation':False}}
        return {**core,'digest':digest_payload(core)}

    def diagnose_frozen_episode_latent_axis(self, *, frozen_fit_receipts: Sequence[Mapping[str, Any]],
                                            minimum_support: int = 4,
                                            stable_median_deviation: float = .08,
                                            latent_coefficient_span: float = .20) -> Mapping[str, Any]:
        """Find a missing *episode-level parameter* in existing FIT-frozen laws.

        This is an identification diagnostic, not a second model fitter.
        Every included polynomial must carry the native frozen FIT digest.
        It reveals which coefficients are shared and which vary between
        experiments; observational variation is not proof of a physical state
        or a conserved quantity. No SEAL targets or candidate truths are read.
        """
        if not 2 <= len(frozen_fit_receipts) <= 128 or not 2 <= minimum_support <= len(frozen_fit_receipts):
            raise ValueError('invalid frozen-episode support budget')
        if stable_median_deviation < 0 or latent_coefficient_span <= 0:
            raise ValueError('invalid stability/variation thresholds')
        coefficients: dict[tuple[tuple[str,int],...], list[float]] = {}
        digests=[]
        for receipt in frozen_fit_receipts:
            frozen=receipt.get('fit_frozen')
            if not isinstance(frozen,Mapping) or frozen.get('digest') != digest_payload({
                    k:v for k,v in frozen.items() if k != 'digest'}):
                raise ValueError('invalid or modified FIT freeze')
            if receipt.get('fit_frozen_digest') != frozen['digest']:
                raise ValueError('altered frozen receipt digest')
            terms=frozen.get('family_terms',[])
            values=frozen.get('parameters_exact',[])
            if len(terms)!=len(values):
                raise ValueError('frozen family/coefficients mismatch')
            entries={}
            for term,value in zip(terms,values):
                key=tuple((str(axis),int(power)) for axis,power in term)
                val=float(Fraction(str(value)))
                if not math.isfinite(val) or key in entries:
                    raise ValueError('nonfinite or duplicate episode feature')
                entries[key]=val
            for key,value in entries.items():
                coefficients.setdefault(key,[]).append(value)
            digests.append(frozen['digest'])
        summary=[]
        for term,observations in sorted(coefficients.items(),key=lambda item:(len(item[0]),item[0])):
            median=float(np.median(observations))
            mad=float(np.median(np.abs(np.asarray(observations)-median)))
            span=float(max(observations)-min(observations))
            support=len(observations)
            status=('NOT_ENOUGH_EPISODES' if support<minimum_support else
                    'EPISODE_SPECIFIC_LATENT_CANDIDATE' if span>=latent_coefficient_span else
                    'SHARED_COEFFICIENT_CANDIDATE' if mad<=stable_median_deviation else
                    'AMBIGUOUS_EPISODE_VARIATION')
            summary.append({'term':[[axis,power] for axis,power in term],
                            'episode_support':support,'median':median,
                            'median_absolute_deviation':mad,'range':span,'status':status})
        born=[{'axis_id':'zeta_coefficient_'+digest_payload(row['term'])[:12],
               'identifiability':'EPISODE_SPECIFIC_NOT_INSTANTANEOUS_STATE',
               'term':row['term'],'observed_coefficient_range':row['range'],
               'evidence':'FROZEN_SOURCE_FITS_ONLY',
               'status':'UNPROMOTED_RESEARCH_AXIS'}
              for row in summary if row['status']=='EPISODE_SPECIFIC_LATENT_CANDIDATE']
        result={'schema':'atlas-frozen-episode-latent-axis-diagnostic/v1',
                'owner_id':OWNER_ID,'status':('EPISODE_PARAMETER_VARIATION_DETECTED'
                       if born else 'NO_IDENTIFIABLE_EPISODE_LATENT'),
                'input_fit_digests':digests,'coefficient_statistics':summary,
                'born_uninterpreted_axes':born,
                'selection_from_fit_only':True,
                'all_previous_candidate_statuses_preserved':True,
                'claim_boundary':{'latent_coordinate_mathematically_conserved':False,
                    'physical_state_or_mechanism_identified':False,
                    'repeated_trajectory_samples_independent':False,
                    'world_law_promoted':False,'sealed_outcomes_seen':False}}
        return {**result,'digest':digest_payload(result)}

    def diagnose_pade_phi(self, *, pi_fit: Sequence[float], y_fit: Sequence[float],
                          pi_seal: Sequence[float], y_seal: Sequence[float],
                          numerator_degree: int = 4) -> Mapping[str, Any]:
        xf, yf = _dataset(pi_fit, y_fit, "FIT")
        xs, ys = _dataset(pi_seal, y_seal, "SEAL")
        m = int(numerator_degree)
        if not (1 <= m <= 12):
            raise ValueError("numerator degree must be 1..12")
        if np.any(xf < 0) or np.any(xs < 0):
            raise ValueError("sqrt(PI) requires nonnegative PI")
        n = m+1
        if len(xf) <= m+n:
            raise ValueError("insufficient FIT observations for rational model")
        phi = np.sqrt(xf)
        cols = [yf*phi**j for j in range(1,n+1)] + [-phi**i for i in range(1,m+1)]
        a = np.column_stack(cols)
        if not np.isfinite(a).all():
            raise ValueError("rational feature matrix non-finite")
        coeff, _, rank, sing = np.linalg.lstsq(a, 1-yf, rcond=None)
        if rank != m+n or sing[-1] <= 0 or sing[0]/sing[-1] > 1e12:
            raise ValueError("rational fit rank-deficient or ill-conditioned")
        def predict(pi: np.ndarray) -> np.ndarray | None:
            ph = np.sqrt(pi)
            num = np.ones(len(ph)); den = np.ones(len(ph))
            for i,c in enumerate(coeff[n:],1): num += c*ph**i
            for j,c in enumerate(coeff[:n],1): den += c*ph**j
            if not (np.isfinite(num).all() and np.isfinite(den).all()) or np.any(np.abs(den) < 1e-10):
                return None
            pred = num/den
            return pred if np.isfinite(pred).all() else None
        pf = predict(xf)
        ps = predict(xs)
        # No silent acceptance of a pole on either dataset.
        status = "PADE_PHI_DIAGNOSTIC_ONLY" if pf is not None and ps is not None else "PADE_PHI_SINGULAR_OR_NONFINITE"
        fitted = {"numerator_degree": m, "denominator_degree": n,
                  "coefficients": [float(x) for x in coeff]}
        core = {"schema": "atlas-pi-rational-adequacy/v2", "owner": OWNER_ID,
                "status": status, "phi_transform": "sqrt(PI)",
                **fitted, "frozen_fit_digest": digest_payload(fitted),
                "fit_metrics": _metrics(yf, pf) if pf is not None else None,
                "seal_metrics": _metrics(ys, ps) if ps is not None else None,
                "fit_nrmse": _metrics(yf, pf)["nrmse"] if pf is not None else None,
                "seal_nrmse": _metrics(ys, ps)["nrmse"] if ps is not None else None,
                "claim_boundary": {"part_of_live_genesis_grammar": False,
                                   "transcendental_grammar_proven_necessary": False,
                                   "rational_grammar_proven_sufficient": False,
                                   "law_promotion": False,
                                   "seal_target_used_to_select_parameters": False}}
        return {**core, "digest": digest_payload(core)}
