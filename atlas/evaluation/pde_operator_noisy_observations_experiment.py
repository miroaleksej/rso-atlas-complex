"""Blind PDE/operator recovery under noisy primitive observations.

This evaluation extends the existing Atlas primitive-field route.  The discovery
owner never receives a PDE name, canonical formula, precomputed derivatives, or
sealed-holdout values.  It receives sampled primitive fields, coordinate/quantity
dimensions, and an operator-estimation policy.

Two lanes are evaluated:
1) a controlled advection-diffusion world with a hidden analytic generator used
   only to produce observations and post-freeze equivalence checks;
2) real JHTDB DNS snapshots already present in Atlas, with deterministic synthetic
   measurement noise added to resolved primitive velocity fields.  The DNS target
   remains the attested coarse-graining residual.  Therefore this lane is labelled
   REAL_DNS_WITH_SYNTHETIC_MEASUREMENT_NOISE, not laboratory-noise evidence.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np

from source.lawspace.api import LawSpaceAPI
from source.lawspace.schema import digest_payload

SCHEMA = "atlas-pde-operator-noisy-observations/v2"
OWNER = "PDE-OPERATOR-NOISY-OBSERVATIONS-EVALUATION/2.0.0"
DIMENSIONLESS = [0,0,0,0,0,0,0]
DIM_L = [1,0,0,0,0,0,0]
DIM_T = [0,0,1,0,0,0,0]
DIM_V = [1,0,-1,0,0,0,0]
DIM_D = [2,0,-1,0,0,0,0]


def _load_dns_module(root: Path):
    path = root / "evaluation" / "turbulence_dns_closure_experiment.py"
    spec = importlib.util.spec_from_file_location("atlas_dns_closure_eval", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("cannot load existing turbulence DNS evaluation")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _controlled_clean_studies() -> list[dict[str, Any]]:
    # Hidden generator is evaluator-only; the Atlas request contains no formula.
    qs=(-1.40,-0.80,0.50,1.10,1.80)
    av=(0.30,0.80,1.50); dv=(0.03,0.09)
    params=[(av[i%3],dv[(i//3)%2],qs[(2*i+i//5)%5]) for i in range(14)]
    studies=[]
    for i,(a,diff,q) in enumerate(params):
        role="DISCOVERY" if i < 10 else "SEALED_HOLDOUT"
        amp=0.80+0.03*i
        t=np.linspace(0.0,0.35,17); x=np.linspace(-0.8,0.8,35)
        lam=-a*q+diff*q*q
        u=amp*np.exp(q*x[None,:]+lam*t[:,None])
        studies.append({
            "study_id":f"ADVDIFF-{i:02d}","role":role,"coordinate_order":["t","x"],
            "coordinates":{"t":t.tolist(),"x":x.tolist()},
            "fields":{"u":u.tolist(),"a":np.full_like(u,a).tolist(),"D":np.full_like(u,diff).tolist()},
        })
    return studies

def _noise_studies(studies: Sequence[Mapping[str,Any]], relative_rms: float, seed: int) -> list[dict[str,Any]]:
    out=copy.deepcopy(list(studies))
    for idx,row in enumerate(out):
        arr=np.asarray(row["fields"]["u"],dtype=float)
        rng=np.random.default_rng(int(seed)+idx*7919)
        scale=float(np.sqrt(np.mean(arr*arr)))
        row["fields"]["u"]=(arr+rng.normal(0.0,float(relative_rms)*scale,size=arr.shape)).tolist()
        row["measurement_noise"]={"field":"u","kind":"GAUSSIAN_SYNTHETIC","relative_rms":float(relative_rms),"seed":int(seed)+idx*7919}
    return out


def _controlled_request(studies: Sequence[Mapping[str,Any]], estimator: str, noise: float) -> dict[str,Any]:
    est={"mode":estimator}
    if estimator == "LOCAL_POLYNOMIAL_ROBUST":
        est.update({"max_window":13,"polyorder":3,"declared_relative_measurement_noise":float(noise)})
    return {
        "entry_mode":"PRIMITIVE_FIELD_LANGUAGE_DISCOVERY",
        "problem_id":f"BLIND-ADVECTION-DIFFUSION-NOISE-{noise:g}-{estimator}",
        "domain_id":"mechanics",
        "question":"Recover a typed local evolution relation from primitive sampled fields only. No named PDE, formula, derivative columns, or law catalogue is supplied.",
        "operator_language_invention":True,
        "operator_language_search_budget":6,
        "operator_language_carrier_factor_budget":1,
        "axis_birth_trial_budget":256,
        "axis_birth_sparse_search_allowed":True,
        "fit_tolerance_nrmse":0.02,
        "complexity_level":1,
        "primitive_field_request":{
            "studies":list(studies),
            "coordinate_dimensions":{"t":DIM_T,"x":DIM_L},
            "field_dimensions":{"u":DIMENSIONLESS,"a":DIM_V,"D":DIM_D},
            "target_field":"u",
            "operator_estimation":est,
        },
    }


def _axis_signature_map(receipt: Mapping[str,Any]) -> dict[str,dict[str,Any]]:
    birth=dict(receipt.get("primitive_field_operator_birth",{}))
    if not birth:
        final=dict(receipt.get("final_language_receipt",{}))
        birth=dict(final.get("primitive_field_operator_birth",{}))
    return {str(k):dict(v) for k,v in dict(birth.get("candidate_axes",{})).items()}


def _compact_controlled(receipt: Mapping[str,Any], noise: float, estimator: str) -> dict[str,Any]:
    result=dict(receipt.get("result",{})); best=dict(result.get("best_hypothesis") or {})
    sealed=dict(result.get("sealed_holdout_evaluation") or {})
    axes=_axis_signature_map(receipt)
    selected=[str(x) for x in result.get("effective_predictor_variables",())]
    selected_specs=[axes.get(a,{}) for a in selected]
    keys={(str(s.get("carrier_field")),str(s.get("coordinate")),int(s.get("moment_rank",-1))) for s in selected_specs}
    expected={("a","x",1),("D","x",2)}
    basis=list(best.get("basis",()))
    coefficients={}
    params=list(best.get("parameters",()))
    # parameter 0 is intercept; subsequent coefficients align with basis rows.
    for i,b in enumerate(basis, start=1):
        term=str(dict(b).get("term",""))
        if i < len(params): coefficients[term]=float(params[i])
    postfreeze_equivalence = bool(keys == expected and len(expected)==2)
    row={
        "noise_relative_rms":float(noise),"operator_estimation":estimator,
        "status":result.get("status"),"discovery_holdout_nrmse":best.get("holdout_nrmse"),
        "sealed_nrmse":sealed.get("nrmse"),"selected_axis_count":len(selected),
        "selected_axes":[{"axis_id":a,"signature":axes.get(a),"coefficient":coefficients.get(a)} for a in selected],
        "postfreeze_expected_operator_structure_recovered":postfreeze_equivalence,
        "scientific_law_established":result.get("scientific_law_established"),
        "receipt_digest":receipt.get("digest"),
    }
    row["digest"]=digest_payload(row)
    return row


def _run_controlled(api: LawSpaceAPI) -> dict[str,Any]:
    clean=_controlled_clean_studies(); rows=[]
    plan=((0.0,"LOCAL_POLYNOMIAL_ROBUST"),(0.001,"FINITE_DIFFERENCE_7PT"),(0.001,"LOCAL_POLYNOMIAL_ROBUST"),(0.01,"LOCAL_POLYNOMIAL_ROBUST"))
    for noise,estimator in plan:
        noisy=_noise_studies(clean,noise,20261006)
        receipt=api.advance_adaptive_research(_controlled_request(noisy,estimator,noise))
        rows.append(_compact_controlled(receipt,noise,estimator))
    by={(r["noise_relative_rms"],r["operator_estimation"]):r for r in rows}
    robust_01=by[(0.001,"LOCAL_POLYNOMIAL_ROBUST")]
    raw_01=by[(0.001,"FINITE_DIFFERENCE_7PT")]
    return {
        "lane":"CONTROLLED_FORMULA_BLIND_PDE",
        "hidden_formula_revealed_only_after_freeze":"u_t = -a*u_x + D*u_xx",
        "hidden_formula_supplied_to_atlas":False,
        "named_pde_supplied_to_atlas":False,
        "precomputed_derivatives_supplied_to_atlas":False,
        "fit_tolerance_nrmse":0.02,
        "runs":rows,
        "key_checks":{
            "clean_robust_structure_recovered":by[(0.0,"LOCAL_POLYNOMIAL_ROBUST")]["postfreeze_expected_operator_structure_recovered"],
            "0p1_percent_noise_robust_structure_recovered":robust_01["postfreeze_expected_operator_structure_recovered"],
            "0p1_percent_noise_robust_better_than_raw":float(robust_01["sealed_nrmse"]) < float(raw_01["sealed_nrmse"]),
            "no_run_auto_promoted_to_law":all(r.get("scientific_law_established") is not True for r in rows),
        },
    }


def _compact_autonomous_integral(receipt: Mapping[str,Any], noise: float) -> dict[str,Any]:
    final=dict(receipt.get("final_integral_receipt") or {})
    result=dict(final.get("result") or {})
    best=dict(result.get("best_hypothesis") or {})
    sealed=dict(result.get("sealed_holdout_evaluation") or {})
    birth=dict(final.get("primitive_field_operator_birth") or {})
    axes={str(k):dict(v) for k,v in dict(birth.get("candidate_axes",{})).items()}
    effective=[str(x) for x in result.get("effective_predictor_variables",())]
    structure={(str(axes.get(a,{}).get("response_field")),str(axes.get(a,{}).get("coordinate")),int(axes.get(a,{}).get("moment_rank",-1)),str(axes.get(a,{}).get("carrier_field")),int(axes.get(a,{}).get("carrier_power",0) or 0)) for a in effective}
    expected={("u","x",1,"a",1),("u","x",2,"D",1)}
    params=list(best.get("parameters",())); coefficients={}
    for i,b in enumerate(best.get("basis",()),start=1):
        term=str(dict(b).get("term",""))
        if i<len(params): coefficients[term]=float(params[i])
    return {
        "noise_relative_rms":float(noise),
        "status":receipt.get("status"),
        "representation_failure_status":dict(receipt.get("representation_failure") or {}).get("status"),
        "representation_failure_warranted":dict(receipt.get("representation_failure") or {}).get("warranted"),
        "selected_constructor":receipt.get("selected_integral_constructor"),
        "underlying_fit_status":result.get("underlying_fit_status"),
        "discovery_holdout_nrmse":best.get("holdout_nrmse"),
        "sealed_nrmse":sealed.get("nrmse"),
        "effective_axes":[{"axis_id":a,"signature":axes.get(a),"coefficient":coefficients.get(a)} for a in effective],
        "postfreeze_expected_operator_structure_recovered":structure==expected,
        "pointwise_revision_count":len(receipt.get("pointwise_revision_history",())),
        "pointwise_all_failed_before_birth":bool(receipt.get("pointwise_revision_history")) and all(x.get("goal_closed") is False for x in receipt.get("pointwise_revision_history",())),
        "constructor_selected_without_original_sealed":receipt.get("claim_boundary",{}).get("original_sealed_holdout_used_for_constructor_selection") is False,
        "scientific_law_established":result.get("scientific_law_established"),
        "receipt_digest":receipt.get("digest"),
    }


def _run_autonomous_integral_birth(api: LawSpaceAPI) -> dict[str,Any]:
    clean=_controlled_clean_studies(); rows=[]
    for noise in (0.01,0.02):
        studies=_noise_studies(clean,noise,20261006)
        req=_controlled_request(studies,"LOCAL_POLYNOMIAL_ROBUST",noise)
        req["entry_mode"]="PRIMITIVE_FIELD_AUTONOMOUS_REPRESENTATION_DISCOVERY"
        req["autonomous_operator_representation_birth"]=True
        req["integral_representation_trial_budget"]=9
        # Representation type is deliberately not supplied by the caller.
        req["primitive_field_request"].pop("operator_estimation",None)
        receipt=api.advance_adaptive_research(req)
        rows.append(_compact_autonomous_integral(receipt,noise))
    by={r["noise_relative_rms"]:r for r in rows}
    one=by[0.01]; two=by[0.02]
    return {
        "lane":"AUTONOMOUS_REPRESENTATION_BIRTH_AFTER_POINTWISE_NOISE_FAILURE",
        "named_weak_form_supplied_to_atlas":False,
        "named_pde_supplied_to_atlas":False,
        "caller_selected_integral_representation":False,
        "selection_uses_original_sealed_holdout":False,
        "runs":rows,
        "key_checks":{
            "1_percent_pointwise_failed_before_birth":one["pointwise_all_failed_before_birth"] is True,
            "1_percent_failure_detector_warranted_representation_change":one["representation_failure_warranted"] is True,
            "1_percent_integral_representation_retained":one["status"]=="INTEGRAL_OPERATOR_REPRESENTATION_RETAINED_RESEARCH_LOCAL_NOT_LAW",
            "1_percent_expected_operator_structure_recovered":one["postfreeze_expected_operator_structure_recovered"] is True,
            "1_percent_untouched_sealed_nrmse_below_gate":isinstance(one.get("sealed_nrmse"),(int,float)) and float(one["sealed_nrmse"])<=0.02,
            "2_percent_representation_rejected_when_holdout_not_closed":two["status"]=="INTEGRAL_OPERATOR_REPRESENTATION_REJECTED_POINTWISE_GAP_PRESERVED",
            "constructor_selection_never_used_original_sealed":all(r["constructor_selected_without_original_sealed"] for r in rows),
            "no_auto_promotion":all(r.get("scientific_law_established") is not True for r in rows),
        },
    }


def _add_dns_noise(studies: Sequence[Mapping[str,Any]], dns, relative_rms: float, seed: int) -> list[dict[str,Any]]:
    out=copy.deepcopy(list(studies))
    for i,row in enumerate(out):
        for j,name in enumerate((dns.FIELD["u"],dns.FIELD["v"],dns.FIELD["w"])):
            arr=np.asarray(row["fields"][name],dtype=float)
            rng=np.random.default_rng(seed+i*1009+j*131)
            scale=float(np.sqrt(np.mean(arr*arr)))
            row["fields"][name]=(arr+rng.normal(0.0,relative_rms*scale,size=arr.shape)).tolist()
        row["measurement_noise"]={"fields":[dns.FIELD["u"],dns.FIELD["v"],dns.FIELD["w"]],"kind":"GAUSSIAN_SYNTHETIC","relative_rms":relative_rms,"seed_base":seed+i*1009}
    return out


def _run_real_dns(api: LawSpaceAPI, root: Path) -> dict[str,Any]:
    dns=_load_dns_module(root)
    manifest_path=(root/"examples"/"turbulence_dns_closure_manifest.real.json").resolve()
    manifest=dns._load_json(manifest_path); entries=dns._manifest_entries(manifest)
    studies, prep=dns._prepare_component_studies(manifest_path,manifest,entries,"x")
    noise=0.005
    noisy=_add_dns_noise(studies,dns,noise,20261006)
    req=dns._request(component="x",studies=noisy,fit_tolerance=0.25,rank_shell_budget=2,factor_depth_budget=1,axis_birth_trial_budget=512,null_control=False)
    req["primitive_field_request"]["operator_estimation"]={"mode":"LOCAL_POLYNOMIAL_ROBUST","max_window":13,"polyorder":3,"declared_relative_measurement_noise":noise}
    receipt=api.advance_adaptive_research(req)
    summary=dns._component_summary("x",receipt)
    null_req=dns._request(component="x",studies=dns._null_studies(noisy,"x"),fit_tolerance=0.25,rank_shell_budget=2,factor_depth_budget=1,axis_birth_trial_budget=512,null_control=True)
    null_req["primitive_field_request"]["operator_estimation"]={"mode":"LOCAL_POLYNOMIAL_ROBUST","max_window":13,"polyorder":3,"declared_relative_measurement_noise":noise}
    null_receipt=api.advance_adaptive_research(null_req)
    null_summary=dns._component_summary("x",null_receipt)
    return {
        "lane":"REAL_JHTDB_DNS_WITH_SYNTHETIC_MEASUREMENT_NOISE",
        "measurement_noise_is_real_lab_noise":False,
        "underlying_world_data":"JHTDB DNS snapshots from existing Atlas manifest",
        "synthetic_noise_relative_rms":noise,
        "synthetic_noise_seed":20261006,
        "noise_applied_to":"resolved primitive velocity fields only",
        "attested_sgs_target_recomputed_or_noised":False,
        "dataset_receipts":prep,
        "real_summary":summary,
        "null_summary":null_summary,
        "checks":{
            "atlas_native_noisy_route_executed":summary.get("atlas_native") is True and bool(summary.get("receipt_digest")),
            "representation_gap_preserved_instead_of_forced_fit":str(summary.get("status","")).startswith("REPRESENTATION_GAP"),
            "operator_estimation_recorded":receipt.get("primitive_field_operator_birth",{}).get("operator_estimation",{}).get("mode")=="LOCAL_POLYNOMIAL_ROBUST" or receipt.get("final_language_receipt",{}).get("primitive_field_operator_birth",{}).get("operator_estimation",{}).get("mode")=="LOCAL_POLYNOMIAL_ROBUST",
            "no_scientific_auto_promotion":summary.get("scientific_law_established") is not True,
            "null_control_executed":bool(null_summary.get("receipt_digest")),
        },
        "receipt_digest":receipt.get("digest"),"null_receipt_digest":null_receipt.get("digest"),
    }


def run(root: str|Path) -> dict[str,Any]:
    root=Path(root).resolve(); api=LawSpaceAPI(root)
    controlled=_run_controlled(api)
    autonomous_integral=_run_autonomous_integral_birth(api)
    real_dns=_run_real_dns(api,root)
    checks={
        "CONTROLLED_BLIND_PDE_OPERATOR_STRUCTURE_RECOVERED":controlled["key_checks"]["clean_robust_structure_recovered"] is True,
        "ROBUST_0P1_PERCENT_NOISE_STRUCTURE_RECOVERED":controlled["key_checks"]["0p1_percent_noise_robust_structure_recovered"] is True,
        "ROBUST_ESTIMATOR_IMPROVES_0P1_PERCENT_SEALED_ERROR":controlled["key_checks"]["0p1_percent_noise_robust_better_than_raw"] is True,
        "AUTONOMOUS_INTEGRAL_BIRTH_1_PERCENT_RETAINS_ON_UNTOUCHED_HOLDOUT":all(autonomous_integral["key_checks"][k] for k in (
            "1_percent_pointwise_failed_before_birth","1_percent_failure_detector_warranted_representation_change","1_percent_integral_representation_retained","1_percent_expected_operator_structure_recovered","1_percent_untouched_sealed_nrmse_below_gate")),
        "AUTONOMOUS_INTEGRAL_BIRTH_2_PERCENT_FAILS_CLOSED":autonomous_integral["key_checks"]["2_percent_representation_rejected_when_holdout_not_closed"] is True,
        "INTEGRAL_CONSTRUCTOR_SELECTION_SEALED_FIREWALL":autonomous_integral["key_checks"]["constructor_selection_never_used_original_sealed"] is True,
        "REAL_DNS_NOISY_ROUTE_EXECUTED":real_dns["checks"]["atlas_native_noisy_route_executed"] is True,
        "REAL_DNS_GAP_NOT_FORCED_INTO_FALSE_LAW":real_dns["checks"]["representation_gap_preserved_instead_of_forced_fit"] is True,
        "REAL_DNS_NULL_CONTROL_EXECUTED":real_dns["checks"]["null_control_executed"] is True,
        "NO_SCIENTIFIC_AUTO_PROMOTION":controlled["key_checks"]["no_run_auto_promoted_to_law"] and autonomous_integral["key_checks"]["no_auto_promotion"] and real_dns["checks"]["no_scientific_auto_promotion"],
    }
    payload={
        "schema":SCHEMA,"owner":OWNER,"system_root":str(root),
        "controlled":controlled,"autonomous_integral_representation_birth":autonomous_integral,"real_dns":real_dns,"checks":checks,
        "status":"PASS_PDE_OPERATOR_NOISY_AND_AUTONOMOUS_INTEGRAL_BIRTH_LAYER" if all(checks.values()) else "PARTIAL_PDE_OPERATOR_NOISY_AND_AUTONOMOUS_INTEGRAL_BIRTH_LAYER",
        "claim_boundary":{
            "new_law_of_nature_discovered":False,
            "real_laboratory_noise_used":False,
            "real_dns_world_data_used":True,
            "synthetic_measurement_noise_used_on_real_dns":True,
            "named_pde_supplied_to_recovery_owner":False,
            "precomputed_derivatives_supplied_to_recovery_owner":False,
            "robust_estimator_is_measurement_model_not_law_template":True,
            "integral_representation_is_born_only_after_pointwise_failure":True,
            "integral_representation_low_level_primitives_are_human_defined":True,
            "integral_constructor_selected_on_discovery_only":True,
        },
    }
    payload["digest"]=digest_payload(payload); return payload


def main() -> int:
    ap=argparse.ArgumentParser(); ap.add_argument("--root",default=str(Path(__file__).resolve().parents[1])); ap.add_argument("--output",default="reports/PDE_OPERATOR_NOISY_OBSERVATIONS_CURRENT.json")
    args=ap.parse_args(); root=Path(args.root).resolve(); report=run(root)
    out=Path(args.output); out=out if out.is_absolute() else root/out; out.parent.mkdir(parents=True,exist_ok=True); out.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({"status":report["status"],"checks":report["checks"],"digest":report["digest"],"output":str(out)},ensure_ascii=False,indent=2))
    return 0 if report["status"].startswith("PASS") else 1

if __name__=="__main__": raise SystemExit(main())
