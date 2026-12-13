"""Offline checks: content bindings, not independent world attestation."""
from copy import deepcopy
from pathlib import Path

import pytest

from evaluation.run_fresh_jhtdb_sgs_observational_experiment import (
    build_requests, canonical_digest, load_json, sha256_file,
    validate_freezes, _fetch_with_retry,
)
from evaluation.freeze_jhtdb_sgs_child_forms import verify_content_digest

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / 'reports/turbulence'


def docs():
    return (load_json(REPORTS/'JHTDB_SGS_OBSERVATIONAL_PROTOCOL_FROZEN.json'),
            load_json(REPORTS/'ATLAS_RANDOM20_SGS_CHILD_FORMS_FREEZE.json'))


@pytest.mark.parametrize('target', ['protocol', 'source', 'child'])
def test_modified_freeze_content_cannot_keep_old_digest(target):
    protocol, child = docs()
    obj = protocol['protocol'] if target == 'protocol' else protocol['source_capability'] if target == 'source' else child
    obj['tampered'] = True
    with pytest.raises(ValueError, match='content mismatch'):
        validate_freezes(protocol, child)


def test_sample_paths_cannot_escape_output_directory():
    protocol, _ = docs()
    protocol['protocol']['sample_contracts'][0]['sample_id'] = '../escape'
    with pytest.raises(ValueError, match='safe directory name'):
        build_requests(protocol['protocol'])


@pytest.mark.parametrize('retries', [0, 2])
def test_retry_budget_is_exact(retries):
    calls = []
    def fail(*args, **kwargs):
        calls.append(1)
        raise RuntimeError('HTTP Error 503')
    with pytest.raises(RuntimeError, match='503'):
        _fetch_with_retry(fail, None, None, None, max_retries=retries, retry_base_seconds=0)
    assert len(calls) == retries + 1


def test_supplied_raw_acquisition_is_bound_without_computing_targets():
    protocol, child = docs()
    proto = validate_freezes(protocol, child)
    receipt = load_json(REPORTS/'JHTDB_SGS_FRESH_ACQUISITION_RECEIPT.json')
    verify_content_digest(receipt)
    assert receipt['protocol_digest'] == proto['digest']
    assert receipt['child_forms_freeze_digest'] == child['digest']
    assert receipt['sample_ids'] == proto['sample_ids']
    assert receipt['fresh_targets_computed'] is False
    assert receipt['scientific_law_established'] is False
    for sample, contract in zip(receipt['samples'], proto['sample_contracts']):
        verify_content_digest(sample)
        assert sample['start_xyz_1based'] == contract['start_xyz_1based']
        assert sample['snapshot_index_frozen'] == contract['snapshot']
        assert sha256_file(ROOT/sample['npz_path']) == sample['npz_sha256']
        for slab in sample['slabs']:
            verify_content_digest(slab)
            assert slab['protocol_digest'] == proto['digest']
            assert sha256_file(ROOT/slab['array_path']) == slab['array_sha256']


def test_author_sgs_selection_replays_in_common_p3_owner():
    from source.lawspace.theory_compiler import HierarchicalObservationalTheoryOwner
    from source.lawspace.long_horizon_scientific_cycle import HierarchicalObservationalExperimentOwner

    family = load_json(REPORTS/'ATLAS_RANDOM20_SGS_HYPOTHESIS_FAMILY_FREEZE.json')
    verify_content_digest(family, 'freeze_digest')
    verify_content_digest(family['hypothesis_family_lineage'])
    assert sha256_file(REPORTS/family['source_reaudit_receipt']) == family['source_reaudit_receipt_sha256']
    models = deepcopy(family['experimental_models'])
    for model in models:
        model['predictions'] = {k: {'kind': 'categorical', 'value': v} for k,v in model['predictions'].items()}
    theory = HierarchicalObservationalTheoryOwner().compile(
        theory_id='LOCAL-REPLAY-AUTHOR-SGS', universal_layer={'family': family['hypothesis_family_lineage']['family_id']},
        host_layer={'scope': 'DNS'}, regime_layer={'scope': 'filter scale'}, feasible_domain_layer={'scope': 'local closure'},
        competing_explanations=family['competing_hypotheses'],
        predictions=[{'prediction': 'declared categories', 'falsification': 'incompatible outcome',
                      'defense': 'freeze first', 'heldout_refit_allowed': False}],
        evidence_digest=family['freeze_digest'], experimental_models=models,
    )
    selected = HierarchicalObservationalExperimentOwner().freeze(theory=theory, cost_budget=4)['selected_experiment']
    assert selected['experiment_id'] == family['selected_experiment_id']
    assert selected['utility'] == family['selected_experiment_utility'] == 0.625
    # Replaying supplied predictions does not establish their scientific adequacy
    # or authenticate the author's claim of a premeasurement freeze.


def test_c126_published_dns_spatial_comparison_is_reproducible():
    """Only R1 is used for coefficient fits; C126 holdouts are never refit."""
    import math
    from evaluation.run_fresh_jhtdb_sgs_observational_experiment import (
        run_c126_jhtdb_spatial_comparative_benchmark,
    )
    root = ROOT
    fn = root / 'reports/turbulence/ATLAS_C126_JHTDB_SPATIAL_BENCHMARK_FREEZE.json'
    manifest = root / 'examples/JHTDB_C126_SGS_COMPARISON_MANIFEST.json'
    native = root / 'reports/turbulence/ATLAS_C126_NATIVE_SPATIAL_RESULT.json'
    got = run_c126_jhtdb_spatial_comparative_benchmark(
        root=root, freeze_path=fn, manifest_path=manifest, native_result_path=native)
    expected = load_json(root/'reports/turbulence/ATLAS_C126_JHTDB_COMPARATIVE_AUDIT_CURRENT.json')
    assert got['status'] == 'NO_TRANSFERABLE_LAW_VALIDATED'
    assert got['digest'] == canonical_digest({k:v for k,v in got.items() if k!='digest'})
    assert got['preregistered_freeze_sha256'] == expected['preregistered_freeze_sha256']
    assert got['best_classical_pooled'] == 'CLARK_GRADIENT_FORCE_ONE_COEFF'
    assert got['native_atlas']['status'] == 'REPRESENTATION_GAP_OR_TRANSFER_FAILURE'
    assert got['claim_boundary']['global_regular_nse_proved'] is False
    assert got['native_rmse_vs_best_baseline_ratio'] > 1
    for m, r in zip(got['models_discovery_fitted_sealed_only_evaluated'],
                    expected['models_discovery_fitted_sealed_only_evaluated']):
        assert m['model'] == r['model']
        assert math.isclose(m['pooled_sealed_rmse'],r['pooled_sealed_rmse'],rel_tol=1e-12)
    assert all(q['cutout_wrap_jump_to_adjacent_gradient_ratio'] > 5
               for q in got['sample_quality'])


def test_c126_freeze_rejects_tampering(tmp_path: Path):
    from evaluation.run_fresh_jhtdb_sgs_observational_experiment import (
        run_c126_jhtdb_spatial_comparative_benchmark,
    )
    doc = load_json(ROOT/'reports/turbulence/ATLAS_C126_JHTDB_SPATIAL_BENCHMARK_FREEZE.json')
    doc['filter_ratio'] = 4
    dest = tmp_path/'tampered.json'
    dest.write_text(__import__('json').dumps(doc),encoding='utf-8')
    with pytest.raises(ValueError, match='digest mismatch'):
        run_c126_jhtdb_spatial_comparative_benchmark(
            root=ROOT,freeze_path=dest,
            manifest_path=ROOT/'examples/JHTDB_C126_SGS_COMPARISON_MANIFEST.json',
            native_result_path=ROOT/'reports/turbulence/ATLAS_C126_NATIVE_SPATIAL_RESULT.json')


# C127 extends the existing DNS adapter: C126 spectral chart is intentionally
# unchanged and retained as an explicitly invalid periodicized-cutout control.
def test_c127_local_halo_manufactured_shear_and_real_boundary_independence():
    import numpy as np
    from evaluation.turbulence_dns_closure_experiment import (
        _local_halo_sgs_residual, _local_halo_reference_forces,
        _local_halo_divergence_ratio,
    )
    grid = np.indices((32, 32, 32), dtype=float)
    vel = (0.3*grid[1], 0.5*grid[2], 0.7*grid[0])
    resolved, force, _ = _local_halo_sgs_residual(vel, (1.,1.,1.), 2)
    clark, smag, _ = _local_halo_reference_forces(vel, (1.,1.,1.), 2)
    assert all(f.shape == (24,24,24) for f in (*resolved,*force,clark,smag))
    assert max(float(np.max(np.abs(v))) for v in force) < 1e-11
    assert float(np.max(np.abs(clark))) < 1e-11
    assert float(np.max(np.abs(smag))) < 1e-11
    assert _local_halo_divergence_ratio(vel, (1.,1.,1.)) < 1e-12
    changed = [f.copy() for f in vel]
    for f in changed:
        f[0,:,:] += 10**5
        f[-1,:,:] -= 10**5
        f[:,0,:] += 10**5
        f[:,-1,:] -= 10**5
        f[:,:,0] += 10**5
        f[:,:,-1] -= 10**5
    v2, target2, _ = _local_halo_sgs_residual(tuple(changed), (1.,1.,1.), 2)
    c2, s2, _ = _local_halo_reference_forces(tuple(changed), (1.,1.,1.), 2)
    for lhs,rhs in zip((*resolved,*force,clark,smag), (*v2,*target2,c2,s2)):
        assert np.array_equal(lhs,rhs)  # outer faces cannot contaminate core


def test_c127_sgs_tensor_positive_but_signed_transfer_changes_with_phase():
    import numpy as np
    from evaluation.turbulence_dns_closure_experiment import _valid_binomial3, _valid_central_derivative
    grid = np.indices((32,32,32),dtype=float)*0.12
    x,y,z = grid
    vel=(np.cos(z),np.cos(x),np.cos(y)+np.sin(x+y))  # div u = 0 exactly
    U=tuple(_valid_binomial3(v) for v in vel)
    tau=[[(_valid_binomial3(vel[i]*vel[j])-U[i]*U[j])[1:-1,1:-1,1:-1]
          for j in range(3)] for i in range(3)]
    grads=[[_valid_central_derivative(U[i],j,0.12) for j in range(3)] for i in range(3)]
    for idx in ((5,5,5),(12,12,12)):
        mat=np.array([[tau[i][j][idx] for j in range(3)] for i in range(3)])
        assert np.linalg.eigvalsh(mat).min() >= -1e-12
    transfer = -sum(tau[i][j]*0.5*(grads[i][j]+grads[j][i]) for i in range(3) for j in range(3))
    assert np.max(np.abs(transfer)) > 1e-5
    inverted = tuple(-v for v in vel)
    inv_u=tuple(_valid_binomial3(v) for v in inverted)
    inv_tau=[[(_valid_binomial3(inverted[i]*inverted[j])-inv_u[i]*inv_u[j])[1:-1,1:-1,1:-1]
              for j in range(3)] for i in range(3)]
    assert all(np.allclose(tau[i][j], inv_tau[i][j], atol=2e-14) for i in range(3) for j in range(3))
    inv_grad=[[_valid_central_derivative(inv_u[i],j,0.12) for j in range(3)] for i in range(3)]
    inv_transfer=-sum(inv_tau[i][j]*0.5*(inv_grad[i][j]+inv_grad[j][i]) for i in range(3) for j in range(3))
    assert np.allclose(transfer,-inv_transfer,atol=1e-12)


def test_c127_existing_data_retrospective_replay_and_claim_boundary():
    import math
    from evaluation.run_fresh_jhtdb_sgs_observational_experiment import run_c127_local_halo_benchmark
    native=ROOT/'reports/turbulence/ATLAS_C127_NATIVE_HALO_RESULT.json'
    got=run_c127_local_halo_benchmark(root=ROOT,
        manifest_path=ROOT/'examples/JHTDB_C127_LOCAL_HALO_MANIFEST.json',
        native_result_path=native)
    expected=load_json(ROOT/'reports/turbulence/ATLAS_C127_LOCAL_HALO_COMPARATIVE_AUDIT_CURRENT.json')
    assert got['digest']==expected['digest']
    assert got['best_reference_model']=='SMAG_PLUS_CLARK_TWO_COEFF'
    assert got['atlas_native']['null_control_executed'] is False
    assert got['claim_boundary']['new_temporal_samples_acquired'] is False
    assert got['claim_boundary']['genuinely_blind_holdout'] is False
    for row in got['models']:
        old=next(d for d in expected['models'] if d['model']==row['model'])
        assert math.isclose(row['pooled_rmse'],old['pooled_rmse'],rel_tol=1e-13)
    clark=next(d for d in got['models'] if d['model']=='CLARK_GRADIENT_FORCE_ONE_COEFF')
    assert all(d['nrmse_zero_rms'] < 0.15 for d in clark['heldout'])


def test_c127_signed_sgs_flux_exact_affine_solenoidal_witness():
    import numpy as np
    from evaluation.turbulence_dns_closure_experiment import _valid_binomial3,_valid_central_derivative
    x,y,z=np.indices((32,32,32),dtype=float)
    u=(y+z,z,x)  # div u = 0; valid local nonperiodic affine field
    U=tuple(_valid_binomial3(v) for v in u)
    tau=[[(_valid_binomial3(u[i]*u[j])-U[i]*U[j])[1:-1,1:-1,1:-1]
          for j in range(3)] for i in range(3)]
    S=[[0.5*(_valid_central_derivative(U[i],j,1.)+_valid_central_derivative(U[j],i,1.))
       for j in range(3)] for i in range(3)]
    Pi=-sum(tau[i][j]*S[i][j] for i in range(3) for j in range(3))
    assert np.array_equal(Pi, -0.5*np.ones_like(Pi))
    assert np.array_equal(tau[0][1],0.5*np.ones_like(Pi))
    assert np.array_equal(tau[1][0],0.5*np.ones_like(Pi))
