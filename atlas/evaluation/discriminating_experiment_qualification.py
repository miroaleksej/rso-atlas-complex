"""Qualification for Φ-Automatic Discriminating Experiment 1.0.0."""
from __future__ import annotations
import json
from pathlib import Path
from typing import Any, Mapping

from source.lawspace.discriminating_experiment import AutomaticDiscriminatingExperimentKernel
from source.lawspace.mathematical_invention import MathematicalInventionKernel
from source.lawspace.theory_compiler import TheoryCompilerKernel
from source.lawspace.schema import digest_payload
from source.lawspace.domains import canonical_axis_count

SCHEMA="phi-discriminating-experiment-qualification/v1"; RELEASE="10.6.0"


def _rows(kind: str):
    obs={"h0":"A","h1":"B","h2":"C"}
    maps={
      "candidate":{"a":{"h0":"h1","h1":"h2","h2":"h0"},"b":{"h0":"h1","h1":"h0","h2":"h2"}},
      "baseline1":{"a":{"h0":"h1","h1":"h2","h2":"h0"},"b":{"h0":"h0","h1":"h1","h2":"h2"}},
      "baseline2":{"a":{"h0":"h2","h1":"h0","h2":"h1"},"b":{"h0":"h1","h1":"h0","h2":"h2"}},
      "identical":{"a":{"h0":"h1","h1":"h2","h2":"h0"},"b":{"h0":"h1","h1":"h0","h2":"h2"}},
    }
    trans=maps[kind]
    rows=[]
    for s in sorted(obs):
        for a in sorted(trans):
            rows.append({"history_id":s,"action":a,"next_history_id":trans[a][s],"observation":obs[s]})
    return rows


def _compiled(root: Path, kind: str) -> Mapping[str, Any]:
    inv=MathematicalInventionKernel(root)
    primitive=inv.primitive.synthesize(transition_rows=_rows(kind),freeze_digest=digest_payload({"blind_theory":kind,"outcomes_seen":False}))
    if primitive.get("status")!="GENERATED_MINIMAL_ALGEBRAIC_PRIMITIVE":
        raise RuntimeError(primitive)
    return TheoryCompilerKernel(root).compiler.compile(theory_artifact=primitive,theory_freeze_digest=digest_payload({"primitive":primitive["digest"],"postfreeze":True}))


def run_release_qualification(root: str|Path|None=None)->dict[str,Any]:
    root=Path(root or Path(__file__).resolve().parents[1]); kernel=AutomaticDiscriminatingExperimentKernel(root)
    candidate=_compiled(root,"candidate"); b1=_compiled(root,"baseline1"); b2=_compiled(root,"baseline2")
    result=kernel.design(question="find an executable identifiable budget-feasible experiment that maximally separates a frozen generated theory from frozen baselines",candidate_theory=candidate,baseline_theories=(b1,b2),cost_budget=4.0)
    selection=result["selection"]; selected=selection.get("selected_experiment") or {}; freeze=result["frontier"]
    identical=_compiled(root,"identical")
    nondistinct=kernel.design(question="test observational equivalence",candidate_theory=candidate,baseline_theories=(identical,),cost_budget=4.0)
    low_budget=kernel.design(question="test under insufficient experimental budget",candidate_theory=candidate,baseline_theories=(b1,b2),cost_budget=2.0)
    tampered=dict(candidate); tampered["executable_id"]="E-TAMPERED"
    tamper=kernel.design(question="tampered compiled theory must fail",candidate_theory=tampered,baseline_theories=(b1,b2),cost_budget=4.0)
    frontier_rows=list(freeze.get("frozen",{}).get("frontier",()))
    admissible=[r for r in frontier_rows if r.get("executable") and r.get("cost_within_budget") and r.get("identifiable_against_all_baselines")]
    expected_best=sorted(admissible,key=lambda r:(-float(r["mean_predictive_divergence_bits"]),float(r["protocol_cost"]),str(r["experiment_id"])))[0] if admissible else None
    checks={
      "kernel_owner":kernel.contract()["owner_id"]=="PHI-AUTOMATIC-DISCRIMINATING-EXPERIMENT/1.0.0",
      "frontier_owner":kernel.frontier.contract()["owner_id"]=="DISCRIMINATING-EXPERIMENT-FRONTIER/1.0.0",
      "selection_owner":kernel.selection.contract()["owner_id"]=="DISCRIMINATING-EXPERIMENT-SELECTION/1.0.0",
      "attestation_bridge_owner":kernel.attestation_bridge.contract()["owner_id"]=="DISCRIMINATING-EXPERIMENT-ATTESTATION-BRIDGE/1.0.0",
      "candidate_compiled":candidate.get("status")=="THEORY_EXECUTABLE_COMPILED",
      "baselines_compiled":all(x.get("status")=="THEORY_EXECUTABLE_COMPILED" for x in (b1,b2)),
      "internal_phi_scan_all_current":freeze.get("phi_scan",{}).get("registered_axis_count")==canonical_axis_count() and freeze.get("phi_scan",{}).get("all_registered_axes_visited") is True,
      "no_fixed_owner_budget":freeze.get("phi_scan",{}).get("fixed_owner_visit_budget") is None,
      "no_fixed_axis_ceiling":freeze.get("phi_scan",{}).get("fixed_candidate_axis_order_ceiling") is None,
      "blind_firewall":freeze.get("phi_scan",{}).get("knowledge_firewall",{}).get("passport_names_used_for_source_scoring") is False,
      "frontier_frozen":freeze.get("status")=="DISCRIMINATING_EXPERIMENT_FRONTIER_FROZEN" and bool(freeze.get("freeze_digest")),
      "no_arbitrary_depth_ceiling":freeze.get("frozen",{}).get("frontier_generation")=="FINITE_JOINT_STATE_PRODUCT_CLOSURE_NO_ARBITRARY_DEPTH_CEILING",
      "frontier_nonempty":len(frontier_rows)>0,
      "selection_pass":selection.get("status")=="DISCRIMINATING_EXPERIMENT_SELECTED",
      "selected_content_addressed":str(selected.get("experiment_id","")).startswith("Q-") and len(selected.get("experiment_id",""))==18,
      "selected_executable":selected.get("executable") is True,
      "selected_identifiable":selected.get("identifiable_against_all_baselines") is True,
      "selected_within_budget":selected.get("cost_within_budget") is True and float(selected.get("protocol_cost",999))<=4.0,
      "selected_positive_divergence":float(selected.get("mean_predictive_divergence_bits",0))>0,
      "selection_is_actual_argmax":expected_best is not None and selected.get("experiment_id")==expected_best.get("experiment_id"),
      "predictions_runtime_derived":kernel.frontier.contract()["prediction_source"]=="EXECUTABLE_THEORY_RUNTIME_ONLY",
      "caller_prediction_table_forbidden":kernel.frontier.contract()["caller_prediction_tables_allowed"] is False,
      "internet_prefreeze_false":freeze.get("claim_boundary",{}).get("internet_used_prefreeze") is False,
      "world_result_not_seen":freeze.get("claim_boundary",{}).get("world_observation_inspected_before_selection") is False,
      "attestation_protocol_pending":result.get("attestation_bridge",{}).get("status")=="WORLD_ATTESTATION_PENDING_EXTERNAL_MEASUREMENT",
      "attestation_not_world_evidence":result.get("attestation_bridge",{}).get("claim_boundary",{}).get("protocol_is_world_evidence") is False,
      "nondistinct_control":nondistinct.get("status")=="OBSERVATIONALLY_NON_DISTINCT" and nondistinct.get("selection",{}).get("selected_experiment") is None,
      "nondistinct_no_promotion":nondistinct.get("selection",{}).get("theory_promotion_allowed") is False,
      "low_budget_fail_closed":low_budget.get("status")=="NO_FULLY_IDENTIFIABLE_EXPERIMENT_WITHIN_BUDGET",
      "tamper_blocked":tamper.get("frontier",{}).get("status")=="EXPERIMENT_FRONTIER_BLOCKED_UNQUALIFIED_EXECUTABLE",
      "world_falsification_not_claimed":result.get("claim_boundary",{}).get("world_theory_falsified") is False,
      "world_confirmation_not_claimed":result.get("claim_boundary",{}).get("world_theory_confirmed") is False,
      "world_novelty_not_claimed":result.get("claim_boundary",{}).get("world_novelty_established") is False,
      "next_roadmap_long_blind_cycle":kernel.contract()["roadmap_dependency"]["next"]=="LONG-HORIZON-BLIND-SCIENTIFIC-CYCLE",
    }
    passed=sum(bool(v) for v in checks.values()); payload={
      "schema":SCHEMA,"release":RELEASE,
      "status":"PASS_PHI_DISCRIMINATING_EXPERIMENT_QUALIFICATION" if passed==len(checks) else "BLOCKED_PHI_DISCRIMINATING_EXPERIMENT_QUALIFICATION",
      "passed":passed,"total":len(checks),"checks":[{"check":k,"status":"PASS" if v else "FAIL"} for k,v in checks.items()],
      "demonstration":{"result":result,"nondistinct_control":nondistinct,"low_budget_control":low_budget,"tamper_control":tamper},
      "claim_boundary":{"synthetic_qualification_is_world_falsification":False,"world_novelty_established":False,"internet_used_prefreeze":False},
    }
    payload["digest"]=digest_payload(payload); return payload



def run_empirical_identifiability_qualification(root: str | Path | None = None) -> dict[str, Any]:
    """Existing selector + Genesis: blind synthetic probes and authentic-source negative control.

    Synthetic future response is read only AFTER the query is selected and frozen.
    Physical source is the published 400-pulse trace, which cannot be relabelled
    as a prospective independent laboratory experiment.
    """
    import numpy as np
    from source.lawspace.cognitive_genesis import AtlasGenesisBrain
    from source.lawspace.scientific_data_ingestion import ScientificDataIngestionOwner, FERROELECTRIC_PHOTOCURRENT_FIG4_2026
    from evaluation.genesis_neurostructural_birth_experiment import prepare_ferroelectric_pulse_observations
    root = Path(root or Path(__file__).resolve().parents[1]); kernel = AutomaticDiscriminatingExperimentKernel(root)
    synthetic = []
    for seed in (22801, 22804, 22807):
        rng = np.random.default_rng(seed)
        X = rng.uniform(-1, 1, (180, 3)); X[:, 1] = X[:, 0]
        # Same train observables support two physically different future worlds.
        y = 1.2*X[:,0]**2 + .02*X[:,2]
        born = AtlasGenesisBrain(root/'data'/'runtime'/'not_persisted_f228.json', memory_enabled=False).invent_observational_operator(
            X, y, search_budget=2, min_validation_gain=.001,
            episode_id=f'F228-BLIND-{seed}')
        pool = rng.uniform(-.8,.8,(20,3))
        selected = kernel.design_identifiability_discrimination(
            question='which of two historically co-varying axes is predictive',
            frozen_operator=born, historical_inputs=X,
            unlabeled_measurement_points=pool,
            source_capability={'class':'OBSERVATIONAL_ARCHIVE','source_id':f'SYNTHETIC-FORECAST-{seed}'})
        row = {'seed':seed,'born_status':born['status'],
               'selected_axes':born['axis_tuple'],'axis_identifiability':born['axis_support_identifiability']['status'],
               'freeze_status':selected['status'],'freeze_digest':selected.get('digest')}
        if selected.get('selected_axis_values') is not None:
            point=selected['selected_axis_values']
            # The responder is withheld until after selector digest exists.
            truth=1.2*point[0]**2+.02*point[2]
            score=kernel.assess_observational_discrimination(
                freeze=selected,observed_value=truth,
                evidence={'source_id':f'SYNTHETIC-FORECAST-{seed}', 'measurement_id':f'SIM-{seed}'},
                selected_axis_values=point)
            row.update({'selected_point':point,'frozen_predictions':selected['frozen_predictions'],
                'postfreeze_observed':truth,'errors':score['absolute_errors'],
                'best_predicting_operator_index':score['best_predicting_frozen_operator_index'],
                'candidate_beats_all_baselines':score['candidate_beats_all_baselines'],
                'scientific_law_promoted':score['scientific_law_promoted']})
        synthetic.append(row)

    owner=ScientificDataIngestionOwner(root)
    inspection=FERROELECTRIC_PHOTOCURRENT_FIG4_2026.inspect(owner)
    photon={'source_id':'ErMnO3-Chong-2026','inspection_status':inspection['status'],
            'artifact_sha256':inspection.get('actual_sha256'),'world_attestation':False}
    if inspection['status']=='PASS_INGESTION_READY_ARTIFACT':
        measured=prepare_ferroelectric_pulse_observations(owner,columns={
            'pulse_level_column':'pulse_label','time_column':'time_s',
            'current_column':'measured_current_A','pulse_origin_s':50.,
            'baseline_correction':'TRAIN_ONLY_SQRT'})
        u=np.asarray(measured['input'],float)
        y=np.asarray(measured['response'],float)*1e9
        X=np.column_stack([u,np.r_[u[0],u[:-1]]])
        photon.update({'historical_pulses':280,'withheld_pulses':120,
                       'photocurrent_unit':'nA', 'source_kind':'RETROSPECTIVE_PUBLISHED_MEASUREMENT',
                       'current_recording_digest':measured['measurement_sha256'],
                       'pulse_input_digest':measured['pulse_sha256']})
        attempts=[]
        for budget in (2,8,18):
            born=AtlasGenesisBrain(root/'data'/'runtime'/'not_persisted_f228.json',memory_enabled=False).invent_observational_operator(
                X[:280],y[:280],search_budget=budget,
                min_validation_gain=.02,validation_style='CHRONOLOGICAL',
                episode_id=f'F228-PHOTON-{budget}')
            attempts.append({'budget':budget,'born_status':born['status'],
                'historical_audit_relative_gain':born['historical_audit_relative_gain'],
                'axis_support_status':born['axis_support_identifiability']['status']})
        photon['attempts']=attempts
        photon['discriminating_experiment_started']=any(x['born_status']=='FROZEN_RESEARCH_LOCAL_OPERATOR' for x in attempts)
    passed=all(row['freeze_status']=='DISCRIMINATING_MEASUREMENT_REQUEST_FROZEN' for row in synthetic)
    if photon.get('attempts'):
        passed &= all(x['born_status']=='REJECTED_INSUFFICIENT_VALIDATION_GAIN' for x in photon['attempts'])
    report={'schema':'atlas-f228-identifiability-discrimination-qualification/v1',
        'status':'TARGETED_PASS_NOT_INDEPENDENT_WORLD_ATTESTATION' if passed else 'TARGETED_QUALIFICATION_INCOMPLETE',
        'synthetic_controls':synthetic,'authentic_photonic_negative_control':photon,
        'claim_boundary':{
            'synthetic_trials_are_new_physical_laws':False,
            'archived_photon_result_is_new_physical_world_attestation':False,
            'new_prospective_physical_measurement_performed':False,
            'independent_facility_cross_transfer_confirmed':False}}
    report['digest']=digest_payload(report)
    return report

if __name__=="__main__":
    print(json.dumps(run_release_qualification(),ensure_ascii=False,indent=2,sort_keys=True))


def run_real_archival_discrimination_qualification(root: str | Path | None = None) -> dict[str, Any]:
    """Qualified retrospective DLR experiment; no claims of a new lab session.

    Runs the existing Genesis -> discriminator -> immutable-archive execution.
    Dataset target values in the 200-row audit tranche are used ONLY after
    operator search, freeze and selected-row commitment. Same-facility data
    do not establish independent apparatus transfer or WORLD attestation.
    """
    import hashlib
    import numpy as np
    from source.lawspace.cognitive_genesis import AtlasGenesisBrain
    root = Path(root or Path(__file__).resolve().parents[1])
    path = root / 'data/external/aeronautics/dlr_olaf_gla_2024_digitized.json'
    original_sha256 = hashlib.sha256(path.read_bytes()).hexdigest()
    source = json.loads(path.read_bytes())
    data = source['figure22_23_continuous_9hz']
    features = ('time_s', 'flap4_command_deg', 'flap5_command_deg')
    X = np.column_stack([data[k] for k in features])
    y = np.asarray(data['wrbm_gla_nm'], float)
    train = np.arange(len(X)) % 5 != 0
    held = np.flatnonzero(~train).tolist()
    brain = AtlasGenesisBrain(root/'data/runtime/never_committed_archival_f229.json', memory_enabled=False)
    budgets = (8, 16, 24)
    operators = [brain.invent_observational_operator(
        X[train], y[train], search_budget=budget, min_validation_gain=.005,
        episode_id=f'F229-DLR-B{budget}') for budget in budgets]
    if not all(op.get('status') == 'FROZEN_RESEARCH_LOCAL_OPERATOR' for op in operators):
        raise ValueError('one of the real-data operators did not pass historical validation')
    cap = {'class': 'OBSERVATIONAL_ARCHIVE',
           'source_id': 'DLR-2024-IFASD-FIG22-23',
           'archive_sha256': original_sha256,
           'archive_relative_path': 'aeronautics/dlr_olaf_gla_2024_digitized.json',
           'archive_section': 'figure22_23_continuous_9hz',
           'archive_feature_columns': list(features),
           'archive_response_column': 'wrbm_gla_nm',
           'archive_pool_row_indices': held}
    kernel = AutomaticDiscriminatingExperimentKernel(root)
    freeze = kernel.design_observational_discrimination(
        question='Among three Atlas-born programs, which predicts a withheld DLR gust time sample?',
        candidate_operator=operators[-1], competing_operators=operators[:-1],
        unlabeled_measurement_points=X[held].tolist(), source_capability=cap)
    if freeze.get('status') != 'DISCRIMINATING_MEASUREMENT_REQUEST_FROZEN':
        raise ValueError('no admissible physical archival distinction frozen')
    after = kernel.assess_observational_discrimination_from_archive(freeze=freeze)
    metrics = []
    for budget, op in zip(budgets, operators):
        prediction = AtlasGenesisBrain.predict_invented_operator(op, X[held])
        rmse = float(np.sqrt(np.mean((prediction - y[held])**2)))
        metrics.append({'budget': budget, 'operator_digest': op['digest'],
                        'selected_axes': op['axis_tuple'],
                        'historical_inner_gain': op['relative_inner_gain'],
                        'retrospective_holdout_rmse_nm': rmse})
    summary = {
        'schema': 'atlas-f229-retrospective-physical-discrimination/v1',
        'dataset_kind': 'PUBLISHED_DIGITIZED_REAL_PHYSICAL_MEASUREMENTS',
        'dataset_raw_sha256': original_sha256,
        'train_sample_count': int(train.sum()),
        'holdout_sample_count': int((~train).sum()),
        'heldout_selected_row_index': held[int(freeze['selected_index'])],
        'freeze': freeze, 'postfreeze_archive_read': after,
        'models': metrics,
        'claim_boundary': {
            'archive_replay_verified': True,
            'source_is_independently_world_attested': False,
            'second_physical_facility_used': False,
            'new_physical_measurement_executed': False,
            'heldout_measured_targets_used_for_candidate_selection': False,
            'scientific_law_promotion': False,
            'physical_units': 'N m',
        },
    }
    summary['digest'] = digest_payload(summary)
    return summary
