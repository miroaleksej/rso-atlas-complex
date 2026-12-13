from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import time
from pathlib import Path
from typing import Any, Mapping
from evaluation.freeze_jhtdb_sgs_child_forms import verify_content_digest

EXPECTED_PROTOCOL_DIGEST = "c41038ac515826c3d6acf722488e788b13ad337e5beb40f9d903d7a401fda4bf"
PUBLIC_TEST_TOKEN = "edu.jhu.pha.turbulence.testing-201406"
MAX_TEST_POINTS = 4096


def canonical_digest(obj: Any) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def jhtdb_timepoint_from_snapshot_index(dataset: str, snapshot_index: int) -> int:
    """Map Atlas/JHTDB documented zero-based snapshot index to givernylocal timepoint.

    The isotropic8192 dataset is documented as snapshots 0..5, while current
    givernylocal validates getCutout timepoints in the inclusive range 1..6.
    Keep the frozen scientific snapshot index unchanged and adapt only at the
    API boundary.
    """
    if dataset == "isotropic8192":
        if snapshot_index < 0 or snapshot_index > 5:
            raise ValueError("isotropic8192 snapshot index must be in 0..5")
        return snapshot_index + 1
    return snapshot_index


def validate_freezes(protocol_doc: Mapping[str, Any], child_doc: Mapping[str, Any]) -> Mapping[str, Any]:
    proto = protocol_doc.get("protocol", {}) if isinstance(protocol_doc.get("protocol"), Mapping) else {}
    source = protocol_doc.get("source_capability", {}) if isinstance(protocol_doc.get("source_capability"), Mapping) else {}
    verify_content_digest(proto)
    verify_content_digest(source)
    verify_content_digest(child_doc)
    if proto.get("source_capability_digest") != source.get("digest"):
        raise ValueError("source capability binding mismatch")
    for form in child_doc.get("forms", ()):
        verify_content_digest(form)
    if proto.get("digest") != EXPECTED_PROTOCOL_DIGEST:
        raise ValueError("frozen observational protocol digest mismatch")
    if proto.get("status") != "OBSERVATIONAL_ARCHIVE_PROTOCOL_FROZEN_AWAITING_FRESH_MEASUREMENTS":
        raise ValueError("observational protocol has unexpected status")
    if proto.get("fresh_measurement_status") != "NOT_ACQUIRED":
        raise ValueError("fresh measurement already marked acquired")
    if proto.get("outcomes_inspected_prefreeze") is not False:
        raise ValueError("fresh outcomes were inspected prefreeze")
    if source.get("class") != "OBSERVATIONAL_ARCHIVE" or source.get("supports_arbitrary_state_intervention") is not False:
        raise ValueError("source capability is not a pure observational archive")
    if child_doc.get("status") != "CHILD_FORMS_FROZEN_BEFORE_FRESH_OBSERVATIONAL_EVIDENCE":
        raise ValueError("child forms are not frozen")
    if child_doc.get("observational_protocol_digest") != proto.get("digest"):
        raise ValueError("child freeze is not bound to this observational protocol")
    if child_doc.get("fresh_data_accessed_for_this_freeze") is not False:
        raise ValueError("child freeze is not premeasurement")
    return proto


def build_requests(proto: Mapping[str, Any]) -> list[dict[str, Any]]:
    requests_out: list[dict[str, Any]] = []
    for sample in proto.get("sample_contracts", []):
        sample_id = str(sample["sample_id"])
        if not sample_id or Path(sample_id).name != sample_id or sample_id in {".", ".."} or "\\" in sample_id:
            raise ValueError("sample_id must be a safe directory name")
        edge = int(sample["cube_edge"])
        x0, y0, z0 = map(int, sample["start_xyz_1based"])
        snapshot_index = int(sample["snapshot"])
        api_timepoint = jhtdb_timepoint_from_snapshot_index(str(sample["dataset"]), snapshot_index)
        if edge <= 0:
            raise ValueError("cube_edge must be positive")
        # testing token must never exceed 4096 points/request.
        slab_z = max(1, MAX_TEST_POINTS // (edge * edge))
        if edge * edge * slab_z > MAX_TEST_POINTS:
            raise ValueError("cannot make a testing-token-safe slab")
        for dz in range(0, edge, slab_z):
            depth = min(slab_z, edge - dz)
            requests_out.append({
                "sample_id": sample["sample_id"],
                "dataset": sample["dataset"],
                "snapshot_index": snapshot_index,
                "jhtdb_timepoint": api_timepoint,
                "xs": x0,
                "xe": x0 + edge - 1,
                "ys": y0,
                "ye": y0 + edge - 1,
                "zs": z0 + dz,
                "ze": z0 + dz + depth - 1,
                "points": edge * edge * depth,
                "slab_offset_z": dz,
            })
    return requests_out


def _import_giverny():
    try:
        import numpy as np  # noqa: F401
        from givernylocal.turbulence_dataset import turb_dataset
        from givernylocal.turbulence_toolkit import getCutout
    except ModuleNotFoundError as exc:
        raise RuntimeError(
            "givernylocal is required. Install with: python -m pip install --upgrade givernylocal"
        ) from exc
    return turb_dataset, getCutout



def _atomic_write_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(path)


def _transient_network_error(exc: BaseException) -> bool:
    msg = str(exc).lower()
    transient_tokens = (
        "http error 429", "http error 500", "http error 502", "http error 503", "http error 504",
        "service unavailable", "temporarily unavailable", "timeout", "timed out",
        "connection reset", "connection aborted", "connection refused", "remote disconnected",
        "jsondecodeerror", "expecting value: line 1 column 1",
    )
    return any(t in msg for t in transient_tokens)


def _checkpoint_paths(sample_dir: Path, dz: int, depth: int) -> tuple[Path, Path]:
    stem = f"slab_z{dz:04d}_d{depth:02d}"
    return sample_dir / f"{stem}.npy", sample_dir / f"{stem}.json"


def _load_checkpoint(
    *, sample_dir: Path, protocol_digest: str, sample_id: str,
    dataset: str, snapshot_index: int, api_timepoint: int,
    ranges: Any, dz: int, depth: int, edge: int,
):
    import numpy as np
    arr_p, meta_p = _checkpoint_paths(sample_dir, dz, depth)
    if not (arr_p.is_file() and meta_p.is_file()):
        return None, None
    try:
        meta = load_json(meta_p)
        verify_content_digest(meta)
        expected = {
            "protocol_digest": protocol_digest,
            "sample_id": sample_id,
            "dataset": dataset,
            "snapshot_index_frozen": snapshot_index,
            "jhtdb_timepoint_api": api_timepoint,
            "ranges_1based": ranges.tolist(),
            "shape_zyxc": [depth, edge, edge, 3],
        }
        for k, v in expected.items():
            if meta.get(k) != v:
                return None, None
        if meta.get("array_sha256") != sha256_file(arr_p):
            return None, None
        arr = np.load(arr_p, allow_pickle=False)
        if list(arr.shape) != expected["shape_zyxc"] or not np.isfinite(arr).all():
            return None, None
        return arr.astype(np.float32, copy=False), meta
    except Exception:
        return None, None


def _save_checkpoint(
    *, sample_dir: Path, protocol_digest: str, sample_id: str,
    dataset: str, snapshot_index: int, api_timepoint: int,
    ranges: Any, dz: int, depth: int, edge: int, arr: Any, attempt_count: int,
) -> dict[str, Any]:
    import numpy as np
    if np.asarray(arr).shape != (depth, edge, edge, 3) or not np.isfinite(arr).all():
        raise ValueError("checkpoint requires finite values and expected shape")
    arr_p, meta_p = _checkpoint_paths(sample_dir, dz, depth)
    tmp = arr_p.with_suffix(arr_p.suffix + ".tmp")
    with tmp.open("wb") as f:
        np.save(f, np.asarray(arr, dtype=np.float32), allow_pickle=False)
    tmp.replace(arr_p)
    meta = {
        "schema": "atlas-jhtdb-sgs-slab-checkpoint/v1",
        "protocol_digest": protocol_digest,
        "sample_id": sample_id,
        "dataset": dataset,
        "snapshot_index_frozen": snapshot_index,
        "jhtdb_timepoint_api": api_timepoint,
        "ranges_1based": ranges.tolist(),
        "z_offset": dz,
        "depth": depth,
        "shape_zyxc": [depth, edge, edge, 3],
        "points": int(edge * edge * depth),
        "array_path": str(arr_p),
        "array_sha256": sha256_file(arr_p),
        "network_attempt_count_for_this_slab": int(attempt_count),
    }
    meta["digest"] = canonical_digest(meta)
    _atomic_write_json(meta_p, meta)
    return meta


def _fetch_with_retry(getCutout, cube, ranges, strides, *, max_retries: int, retry_base_seconds: float):
    attempts = 0
    while True:
        attempts += 1
        try:
            return getCutout(cube, "velocity", ranges, strides, verbose=True), attempts
        except Exception as exc:
            if not _transient_network_error(exc) or attempts >= max_retries + 1:
                raise
            delay = min(60.0, retry_base_seconds * (2 ** (attempts - 1)))
            print(f"TRANSIENT JHTDB ERROR: {exc}")
            print(f"RETRY {attempts}/{max_retries + 1} IN {delay:.1f}s")
            time.sleep(delay)


def _download_sample(
    sample: Mapping[str, Any], out_dir: Path, token: str, *, protocol_digest: str,
    max_retries: int, retry_base_seconds: float, success_pause_seconds: float, resume: bool,
) -> tuple[Path, dict[str, Any]]:
    import numpy as np
    turb_dataset, getCutout = _import_giverny()

    edge = int(sample["cube_edge"])
    x0, y0, z0 = map(int, sample["start_xyz_1based"])
    snapshot_index = int(sample["snapshot"])
    dataset = str(sample["dataset"])
    api_timepoint = jhtdb_timepoint_from_snapshot_index(dataset, snapshot_index)
    sample_id = str(sample["sample_id"])
    sample_dir = out_dir / sample_id
    sample_dir.mkdir(parents=True, exist_ok=True)

    cube = turb_dataset(dataset_title=dataset, output_path=str(sample_dir), auth_token=token)
    slab_z = max(1, MAX_TEST_POINTS // (edge * edge))
    slabs = []
    slab_receipts = []

    for dz in range(0, edge, slab_z):
        depth = min(slab_z, edge - dz)
        ranges = np.array([
            [x0, x0 + edge - 1],
            [y0, y0 + edge - 1],
            [z0 + dz, z0 + dz + depth - 1],
            [api_timepoint, api_timepoint],
        ], dtype=int)
        strides = np.array([1, 1, 1, 1], dtype=int)
        arr = None
        checkpoint = None
        if resume:
            arr, checkpoint = _load_checkpoint(
                sample_dir=sample_dir, protocol_digest=protocol_digest, sample_id=sample_id,
                dataset=dataset, snapshot_index=snapshot_index, api_timepoint=api_timepoint,
                ranges=ranges, dz=dz, depth=depth, edge=edge,
            )
        if arr is not None:
            print(f"RESUME CHECKPOINT: {sample_id} z_offset={dz} depth={depth}")
            attempts = int(checkpoint.get("network_attempt_count_for_this_slab", 0))
        else:
            ds, attempts = _fetch_with_retry(
                getCutout, cube, ranges, strides,
                max_retries=max_retries, retry_base_seconds=retry_base_seconds,
            )
            names = list(ds.data_vars)
            if len(names) != 1:
                raise RuntimeError(f"unexpected getCutout data variables for {sample_id}: {names}")
            arr = np.asarray(ds[names[0]].values, dtype=np.float32)
            if arr.shape != (depth, edge, edge, 3):
                raise RuntimeError(f"unexpected slab shape {arr.shape}; expected {(depth, edge, edge, 3)}")
            checkpoint = _save_checkpoint(
                sample_dir=sample_dir, protocol_digest=protocol_digest, sample_id=sample_id,
                dataset=dataset, snapshot_index=snapshot_index, api_timepoint=api_timepoint,
                ranges=ranges, dz=dz, depth=depth, edge=edge, arr=arr, attempt_count=attempts,
            )
            if success_pause_seconds > 0:
                time.sleep(success_pause_seconds)
        slabs.append(arr)
        slab_receipts.append(dict(checkpoint))

    raw_zyxc = np.concatenate(slabs, axis=0)
    if raw_zyxc.shape != (edge, edge, edge, 3):
        raise RuntimeError(f"assembled cube shape mismatch: {raw_zyxc.shape}")

    # JHTDB getCutout returns (z,y,x,component). Atlas DNS snapshots use array axes as (x,y,z).
    raw_xyzc = np.transpose(raw_zyxc, (2, 1, 0, 3))
    dx = float(2.0 * np.pi / 8192.0) if dataset == "isotropic8192" else float(getattr(cube, "dx"))
    npz_path = out_dir / f"{sample_id}.npz"
    np.savez_compressed(npz_path, u=raw_xyzc[..., 0], v=raw_xyzc[..., 1], w=raw_xyzc[..., 2], dx=dx)

    receipt = {
        "sample_id": sample_id,
        "dataset": dataset,
        "snapshot_index_frozen": snapshot_index,
        "jhtdb_timepoint_api": api_timepoint,
        "time_index_mapping": "JHTDB_DOCUMENTED_SNAPSHOT_INDEX_ZERO_BASED_TO_GIVERNYLOCAL_TIMEPOINT_ONE_BASED",
        "start_xyz_1based": [x0, y0, z0],
        "cube_edge": edge,
        "filter_ratios_frozen": list(sample.get("filter_ratios", [])),
        "npz_path": str(npz_path),
        "npz_sha256": sha256_file(npz_path),
        "npz_size": npz_path.stat().st_size,
        "array_shape_xyz": [edge, edge, edge],
        "dx": dx,
        "slabs": slab_receipts,
    }
    receipt["protocol_digest"] = protocol_digest
    receipt["digest"] = canonical_digest(receipt)
    _atomic_write_json(sample_dir / "SAMPLE_ACQUISITION_RECEIPT.json", receipt)
    return npz_path, receipt


def run_c126_jhtdb_spatial_comparative_benchmark(*, root: Path, freeze_path: Path,
                                                    manifest_path: Path, native_result_path: Path) -> dict[str, Any]:
    """C126: offline published-DNS spatial transfer audit, not a PDE solver.

    Uses the existing blind-DNS coarse-graining adapter and native Atlas discovery
    receipt unchanged. Fits classical force-closure prefactors on R1 only;
    no held-out target enters a coefficient fit or selection decision.
    """
    from evaluation.turbulence_dns_closure_experiment import (
        _load_velocity, _sgs_residual, _spectral_gradient, _spectral_wavenumbers,
    )

    freeze = load_json(freeze_path)
    declared_digest = freeze.get('freeze_sha256')
    core = {k: v for k, v in freeze.items() if k != 'freeze_sha256'}
    if canonical_digest(core) != declared_digest:
        raise ValueError('C126 preregistration digest mismatch')
    if freeze.get('experimental_scope') != 'SINGLE_SNAPSHOT_SPATIAL_TRANSFER_ONLY_NO_TIME_SERIES':
        raise ValueError('C126 is a single-snapshot spatial test only')
    if [s.get('role') for s in freeze['samples']] != ['DISCOVERY', 'SEALED_HOLDOUT', 'SEALED_HOLDOUT']:
        raise ValueError('C126 roles changed since preregistration')
    manifest = load_json(manifest_path)
    if manifest['filter_ratio'] != freeze['filter_ratio'] or manifest['atlas_grid_points'] != freeze['atlas_grid_points']:
        raise ValueError('C126 filter and grid must equal preregistration')
    for a, b in zip(freeze['samples'], manifest['datasets']):
        if a['study_id'] != b['study_id'] or a['role'] != b['role'] or a['subcube_offset'] != b['subcube_offset']:
            raise ValueError('C126 manifest roles/offsets differ from freeze')

    import numpy as np
    datasets = []
    r = int(freeze['filter_ratio'])
    p = int(freeze['atlas_grid_points'])
    for sample in freeze['samples']:
        npz = root / str(sample['source_npz'])
        if sha256_file(npz) != sample['sha256']:
            raise ValueError(f'C126 raw DNS SHA-256 mismatch: {npz}')
        velocity, spacing = _load_velocity(npz)
        U, residual, delta = _sgs_residual(velocity, spacing, r)
        k = _spectral_wavenumbers(U[0].shape, spacing)
        gradient = [[_spectral_gradient(U[i], k)[j] for j in range(3)] for i in range(3)]
        strain = np.array([[0.5*(gradient[i][j] + gradient[j][i]) for j in range(3)]
                           for i in range(3)])
        smag_magnitude = np.sqrt(2*np.sum(strain*strain, axis=(0, 1)))
        # Local derivative tensor and eddy-viscosity stress forces; one free
        # scalar prefactor per model, estimated ONLY from discovery region R1.
        clark = -sum(_spectral_gradient(
            delta*delta*sum(gradient[0][m]*gradient[j][m] for m in range(3)), k)[j]
            for j in range(3))
        smag = -sum(_spectral_gradient(-2*delta*delta*smag_magnitude*strain[0,j], k)[j]
                    for j in range(3))
        start = [int(x)*r for x in sample['subcube_offset']]
        sl = tuple(slice(i, i+p*r, r) for i in start)
        Y = np.asarray(residual[0][sl], dtype=float).ravel()
        cs = np.asarray(clark[sl], dtype=float).ravel()
        ss = np.asarray(smag[sl], dtype=float).ravel()
        if len(Y) != p**3 or not np.isfinite(Y).all():
            raise ValueError('C126 invalid attested DNS target')
        adj = []
        wrap = []
        for v in velocity:
            for axis in range(3):
                adj.append(np.diff(v, axis=axis).ravel())
                wrap.append((np.take(v, 0, axis=axis) - np.take(v,-1,axis=axis)).ravel())
        wrap_rms = float(np.sqrt(np.mean(np.concatenate(wrap)**2)))
        adjacent_rms = float(np.sqrt(np.mean(np.concatenate(adj)**2)))
        div = gradient[0][0] + gradient[1][1] + gradient[2][2]
        grad_norm = np.sqrt(sum(np.mean(gradient[i][j][sl]**2) for i in range(3) for j in range(3)))
        div_norm = np.sqrt(np.mean(div[sl]**2))
        datasets.append({
            'id': sample['study_id'], 'role': sample['role'], 'Y': Y,
            'smag': ss, 'clark': cs,
            'rms_target': float(np.sqrt(np.mean(Y*Y))),
            'cutout_wrap_jump_to_adjacent_gradient_ratio':wrap_rms/max(adjacent_rms,1e-30),
            'periodic_spectral_divergence_to_gradient_ratio':float(div_norm/max(grad_norm,1e-30)),
            'points':len(Y),
        })

    train = datasets[0]
    sealed = datasets[1:]
    specs = {
        'ZERO': [], 'TRAIN_MEAN': ['intercept'],
        'SMAGORINSKY_FORCE_ONE_COEFF':['smag'],
        'CLARK_GRADIENT_FORCE_ONE_COEFF':['clark'],
        'SMAG_PLUS_CLARK_TWO_COEFF':['smag','clark'],
    }
    def matrix(d: dict[str,Any], fields: list[str]):
        return np.column_stack([np.ones(len(d['Y'])) if f=='intercept' else d[f] for f in fields])
    results = []
    for name, fields in specs.items():
        if not fields:
            coefficients = np.array([])
        else:
            coefficients = np.linalg.lstsq(matrix(train, fields),train['Y'],rcond=None)[0]
        rows=[]
        ys=[]; yps=[]
        for d in sealed:
            y=d['Y'];yp=matrix(d,fields)@coefficients if fields else np.zeros_like(y)
            rmse=float(np.sqrt(np.mean((y-yp)**2)))
            norm=float(np.sqrt(np.mean(y*y)))
            correlation=float(np.corrcoef(y,yp)[0,1]) if np.std(yp)>1e-12 else None
            rows.append({'sample_id':d['id'],'points':len(y),'rmse':rmse,'nrmse_zero_rms':rmse/norm,
                         'pearson_r':correlation})
            ys.append(y);yps.append(yp)
        stacked_y=np.concatenate(ys);stacked_yhat=np.concatenate(yps)
        pooled=float(np.sqrt(np.mean((stacked_y-stacked_yhat)**2)))
        pooled_norm=float(np.sqrt(np.mean(stacked_y**2)))
        results.append({'model':name,'coefficients_discovery_only':[float(x) for x in coefficients],
                        'sealed_samples':rows,'pooled_sealed_rmse':pooled,
                        'pooled_sealed_nrmse_zero_rms':pooled/pooled_norm})

    native = load_json(native_result_path)
    if native.get('protocol_status') != 'PASS_PROTOCOL_INTEGRITY':
        raise ValueError('C126 native Atlas protocol failed')
    native_freeze = native.get('freeze',{})
    if native_freeze.get('manifest_sha256') != sha256_file(manifest_path):
        raise ValueError('C126 native Atlas manifest does not match tested data')
    own_native=native['components'][0]['summary']
    own_null=native['null_controls'][0]['summary']
    native_metric={'model':'ATLAS_NATIVE_AXIS_BIRTH',
                   'sealed_rmse_native':own_native['sealed_rmse'],
                   'sealed_nrmse_native':own_native['sealed_nrmse'],
                   'null_control_sealed_nrmse_on_permuted_targets':own_null['sealed_nrmse'],
                   'selected_axes':own_native['selected_axes'],
                   'coefficients':own_native['parameters'],
                   'protocol_status':native['protocol_status'],
                   'native_receipt_sha256':sha256_file(native_result_path),
                   'status':native['component_outcomes'][0]['status']}
    best = min(results, key=lambda d: d['pooled_sealed_rmse'])
    report={
        'schema':'atlas-c126-jhtdb-published-dns-spatial-comparative-audit/v1',
        'status':'NO_TRANSFERABLE_LAW_VALIDATED',
        'source_dataset':'JHTDB:isotropic8192:snapshot0',
        'preregistered_freeze_sha256':declared_digest,
        'source_archive_provenance_digest':freeze['prior_protocol_digest'],
        'input_manifest_sha256':sha256_file(manifest_path),
        'native_executor':'LawSpaceAPI.advance_adaptive_research called by unchanged run_experiment',
        'target_adapter':'existing evaluation.turbulence_dns_closure_experiment._sgs_residual',
        'train':['JHTDB-8192-S0-R1'],'holdout':['JHTDB-8192-S0-R2','JHTDB-8192-S0-R3'],
        'models_discovery_fitted_sealed_only_evaluated':results,
        'native_atlas':native_metric,
        'best_classical_pooled':best['model'],
        'native_rmse_vs_best_baseline_ratio':own_native['sealed_rmse']/best['pooled_sealed_rmse'],
        'sample_quality':[{'sample_id':d['id'], 'rms_target':d['rms_target'],
                            'cutout_wrap_jump_to_adjacent_gradient_ratio':d['cutout_wrap_jump_to_adjacent_gradient_ratio'],
                            'periodic_spectral_divergence_to_gradient_ratio':d['periodic_spectral_divergence_to_gradient_ratio']}
                           for d in datasets],
        'predeclared_success_criterion_met':False,
        'claim_boundary':{
            'holdout_same_snapshot_and_reynolds_regime':True,
            'raw_subcubes_not_periodic':True,
            'spectral_periodization_artifacts_unquantified_as_true_DNS_error':True,
            'native_and_classical_nrmse_use_potentially_different_normalizers':True,
            'use_absolute_rmse_to_compare_same_target':True,
            'fresh_external_download_in_this_run':False,
            'frozen_before_current_target_analysis_but_archive_preexisted':True,
            'blind_world_independence_certified':False,
            'historical_C125_phase_viscous_axes_directly_tested':False,
            'new_physical_law_established':False,
            'global_regular_nse_proved':False,
            'source_forced_isotropic_not_unforced_nse':True,
            'baseline_fit_only_R1':True,
            'statistical_significance_established':False,
        },
    }
    # Deliberately do not promote science based on a failed small spatial test.
    report['digest']=canonical_digest(report)
    return report



def run_c127_local_halo_benchmark(*, root: Path, manifest_path: Path,
                                  native_result_path: Path | None = None) -> dict[str, Any]:
    """Retrospective C127 remeasurement, same original JHTDB archive, no periodic FFT.

    Fits physical one/two-coefficient force models on R1 alone; R2/R3 retain
    the previous C126 exposure and must NOT be advertised as newly blind.
    """
    import numpy as np
    from evaluation.turbulence_dns_closure_experiment import (
        _load_velocity, _local_halo_sgs_residual, _local_halo_reference_forces,
        _local_halo_divergence_ratio, LOCAL_HALO_CHART,
    )
    root, manifest_path = Path(root).resolve(), Path(manifest_path).resolve()
    manifest = load_json(manifest_path)
    if manifest.get('measurement_chart') != LOCAL_HALO_CHART:
        raise ValueError('C127 requires explicit local halo chart')
    if manifest.get('filter_ratio') != 2 or manifest.get('atlas_grid_points') != 9:
        raise ValueError('C127 frozen ratio/grid mismatch')
    if [s.get('role') for s in manifest['datasets']] != ['DISCOVERY','SEALED_HOLDOUT','SEALED_HOLDOUT']:
        raise ValueError('C127 retrospective sample roles have changed')
    prior = load_json(root / 'reports/turbulence/ATLAS_C126_JHTDB_SPATIAL_BENCHMARK_FREEZE.json')
    if [s['study_id'] for s in manifest['datasets']] != [s['study_id'] for s in prior['samples']]:
        raise ValueError('C127 sample IDs do not match original provenance')

    data = []
    ratio, points = 2, 9
    for row, frozen in zip(manifest['datasets'],prior['samples']):
        path = (manifest_path.parent / str(row['path'])).resolve()
        if sha256_file(path) != frozen['sha256']:
            raise ValueError(f'C127 frozen original input SHA mismatch: {path}')
        vel, spacing = _load_velocity(path)
        U, target, _ = _local_halo_sgs_residual(vel, spacing, ratio)
        clark, smag, _ = _local_halo_reference_forces(vel, spacing, ratio)
        offset = row.get('subcube_offset', (0,0,0))
        sl = tuple(slice(int(z)*ratio,(int(z)+points)*ratio,ratio) for z in offset)
        Y, c, sm = (np.asarray(v[sl]).ravel() for v in (target[0],clark,smag))
        if len(Y) != points**3 or len(c) != len(Y) or len(sm) != len(Y):
            raise ValueError('C127 impossible ROI or invalid halo')
        data.append({'id':row['study_id'],'role':row['role'], 'Y':Y,
                     'clark':c,'smag':sm,
                     'local_divergence_ratio':_local_halo_divergence_ratio(vel,spacing),
                     'source_sha256':sha256_file(path),
                     'rms_target':float(np.sqrt(np.mean(Y**2))),
                     'core_shape':list(U[0].shape),
                     'sampling_count':len(Y)})
    train, *heldout = data
    models = {'ZERO':[], 'TRAIN_MEAN':['const'],
              'SMAGORINSKY_FORCE_ONE_COEFF':['smag'],
              'CLARK_GRADIENT_FORCE_ONE_COEFF':['clark'],
              'SMAG_PLUS_CLARK_TWO_COEFF':['smag','clark']}
    def matrix(d, terms):
        return np.column_stack([np.ones(len(d['Y'])) if k=='const' else d[k] for k in terms])
    comparisons=[]
    for label, terms in models.items():
        coefficients = np.linalg.lstsq(matrix(train,terms), train['Y'], rcond=None)[0] if terms else np.array([])
        details=[]
        all_y=[];all_hat=[]
        for d in heldout:
            y=d['Y']; hat=matrix(d,terms) @ coefficients if terms else np.zeros_like(y)
            err = float(np.sqrt(np.mean((hat-y)**2)))
            den = float(np.sqrt(np.mean(y*y)))
            details.append({'id':d['id'],'rmse':err,'nrmse_zero_rms':err/den,'points':len(y)})
            all_y.append(y);all_hat.append(hat)
        combined=np.concatenate(all_y); combined_hat=np.concatenate(all_hat)
        pooled=float(np.sqrt(np.mean((combined-combined_hat)**2)))
        comparisons.append({'model':label,'train_only_coefficients':[float(v) for v in coefficients],
                            'heldout':details,'pooled_rmse':pooled,
                            'pooled_nrmse_zero_rms':pooled/float(np.sqrt(np.mean(combined**2)))})
    best = min(comparisons,key=lambda x:x['pooled_rmse'])
    native = None
    if native_result_path is not None:
        raw=load_json(native_result_path)
        if raw.get('freeze',{}).get('manifest_sha256') != sha256_file(manifest_path):
            raise ValueError('native measurement chart/manifest does not match C127')
        summary = raw['components'][0]['summary']
        null = (raw.get('null_controls') or [{}])[0].get('summary',{})
        native = {'model':'ATLAS_NATIVE_OPERATOR_BIRTH','status':summary['status'],
                  'sealed_rmse':summary['sealed_rmse'],'sealed_nrmse':summary['sealed_nrmse'],
                  'null_sealed_nrmse':null.get('sealed_nrmse'),
                  'null_control_executed':bool(raw.get('null_controls')),
                  'selected_axes':summary['selected_axes'],
                  'parameters':summary.get('parameters'),
                  'protocol_status':raw.get('protocol_status')}
    report={
        'schema':'atlas-c127-local-halo-retrospective-comparison/v1',
        'status':'NO_NEW_LAW_VALIDATED',
        'measurement_chart':LOCAL_HALO_CHART,
        'source':'JHTDB isotropic8192 snapshot0, C126 same three real cutouts',
        'manifest_sha256':sha256_file(manifest_path),
        'original_input_sha256':[{'id':d['id'],'sha256':d['source_sha256']} for d in data],
        'physical_target':'-D_j(F_h[u_i u_j] - F_h[u_i] F_h[u_j]), valid interior only',
        'filter':'3 point binomial per axis, coefficients 1/4,1/2,1/4',
        'derivative':'centered 2nd order, strict valid domain, 4 raw cells halo on each face',
        'observation_validation':[{'id':d['id'],'core_shape':d['core_shape'],
                                   'points':d['sampling_count'],
                                   'target_rms':d['rms_target'],
                                   'local_divergence_ratio':d['local_divergence_ratio']} for d in data],
        'models':comparisons,
        'best_reference_model':best['model'],
        'atlas_native':native,
        'claim_boundary':{
            'fresh_external_data_acquired':False,
            'new_temporal_samples_acquired':False,
            'genuinely_blind_holdout':False,
            'prior_c126_exposure_of_R2_R3':True,
            'forced_dns_not_unforced_3d_nse':True,
            'new_measurement_target_not_numerically_comparable_to_c126':True,
            'nonperiodic_patch_does_not_define_full_periodic_Fourier_NSE':True,
            'physical_law_discovered':False,
            'n_independent_positive_defect_bound_proved':False,
            'regularity_3d_nse_proved':False,
            'valid_interior_sgs_stress_divergence_is_discrete_operator_not_PDE_solution':True,
        },
    }
    report['digest']=canonical_digest(report)
    return report

def main() -> int:
    ap = argparse.ArgumentParser(description="Acquire frozen JHTDB isotropic8192 natural samples without changing the premeasurement freeze.")
    ap.add_argument("--protocol", default="reports/turbulence/JHTDB_SGS_OBSERVATIONAL_PROTOCOL_FROZEN.json")
    ap.add_argument("--child-freeze", default="reports/turbulence/ATLAS_RANDOM20_SGS_CHILD_FORMS_FREEZE.json")
    ap.add_argument("--output-dir", default="examples/jhtdb_sgs_fresh_8192")
    ap.add_argument("--receipt", default="reports/turbulence/JHTDB_SGS_FRESH_ACQUISITION_RECEIPT.json")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--benchmark-c126", action="store_true", help="Run offline C126 spatial benchmark using already acquired JHTDB samples; no network")
    ap.add_argument("--benchmark-freeze", default="reports/turbulence/ATLAS_C126_JHTDB_SPATIAL_BENCHMARK_FREEZE.json")
    ap.add_argument("--benchmark-manifest", default="examples/JHTDB_C126_SGS_COMPARISON_MANIFEST.json")
    ap.add_argument("--benchmark-native", default="reports/turbulence/ATLAS_C126_NATIVE_SPATIAL_RESULT.json")
    ap.add_argument("--benchmark-report", default="reports/turbulence/ATLAS_C126_JHTDB_COMPARATIVE_AUDIT_CURRENT.json")
    ap.add_argument("--force", action="store_true", help="Allow replacing an existing acquisition receipt; raw sample coordinates remain frozen.")
    ap.add_argument("--max-retries", type=int, default=8, help="Retries per slab for transient HTTP/network failures (default: 8).")
    ap.add_argument("--retry-base-seconds", type=float, default=2.0, help="Initial retry delay, doubled up to 60 s (default: 2).")
    ap.add_argument("--success-pause-seconds", type=float, default=1.0, help="Pause after each successful network slab to reduce service pressure (default: 1).")
    ap.add_argument("--no-resume", action="store_true", help="Ignore valid slab checkpoints and request all slabs again.")
    ap.add_argument("--reset-checkpoints", action="store_true", help="Delete V5.2 slab checkpoints before acquisition; frozen coordinates are unchanged.")
    args = ap.parse_args()
    if args.benchmark_c126:
        root = Path(__file__).resolve().parents[1]
        result = run_c126_jhtdb_spatial_comparative_benchmark(
            root=root, freeze_path=Path(args.benchmark_freeze),
            manifest_path=Path(args.benchmark_manifest),
            native_result_path=Path(args.benchmark_native),
        )
        target = Path(args.benchmark_report)
        _atomic_write_json(target, result)
        print('C126_STATUS:', result['status'])
        print('C126_BEST_BASELINE:', result['best_classical_pooled'])
        print('C126_NATIVE_TO_BEST_RMSE:', result['native_rmse_vs_best_baseline_ratio'])
        print('C126_REPORT:', target)
        return 0
    if args.max_retries < 0:
        raise SystemExit("--max-retries must be >= 0")
    if args.retry_base_seconds < 0:
        raise SystemExit("--retry-base-seconds must be >= 0")
    if args.success_pause_seconds < 0:
        raise SystemExit("--success-pause-seconds must be >= 0")

    protocol_p = Path(args.protocol)
    child_p = Path(args.child_freeze)
    if not protocol_p.is_file():
        raise SystemExit(f"protocol not found: {protocol_p}")
    if not child_p.is_file():
        raise SystemExit(
            f"child-form freeze not found: {child_p}\n"
            "Run first: python -m evaluation.freeze_jhtdb_sgs_child_forms"
        )

    protocol_doc = load_json(protocol_p)
    child_doc = load_json(child_p)
    proto = validate_freezes(protocol_doc, child_doc)
    request_plan = build_requests(proto)

    print("PROTOCOL:", proto["digest"])
    print("CHILD FREEZE:", child_doc.get("digest"))
    print("SAMPLES:", len(proto.get("sample_contracts", [])))
    print("NETWORK REQUESTS:", len(request_plan))
    print("MAX POINTS/REQUEST:", max(r["points"] for r in request_plan))
    mappings = sorted({(r["snapshot_index"], r["jhtdb_timepoint"]) for r in request_plan})
    print("SNAPSHOT INDEX -> JHTDB TIMEPOINT:", ", ".join(f"{a}->{b}" for a, b in mappings))
    if args.dry_run:
        print(json.dumps(request_plan, indent=2))
        print("DRY_RUN_PASS_NO_FRESH_DATA_ACCESSED")
        return 0

    receipt_p = Path(args.receipt)
    if receipt_p.exists() and not args.force:
        raise SystemExit(f"refusing to overwrite existing acquisition receipt: {receipt_p}")

    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    if args.reset_checkpoints:
        for sample in proto.get("sample_contracts", []):
            sd = out_dir / str(sample["sample_id"])
            if sd.exists():
                if sd.is_symlink() or sd.resolve().parent != out_dir.resolve():
                    raise ValueError("checkpoint directory escapes output directory")
                shutil.rmtree(sd)
        print("CHECKPOINTS RESET; FROZEN SAMPLE CONTRACT UNCHANGED")
    token = os.environ.get("JHTDB_TOKEN", PUBLIC_TEST_TOKEN)
    sample_receipts = []
    for sample in proto.get("sample_contracts", []):
        _, row = _download_sample(
            sample, out_dir, token, protocol_digest=str(proto["digest"]),
            max_retries=args.max_retries, retry_base_seconds=args.retry_base_seconds,
            success_pause_seconds=args.success_pause_seconds, resume=not args.no_resume,
        )
        sample_receipts.append(row)

    core = {
        "schema": "atlas-jhtdb-sgs-fresh-acquisition/v1",
        "status": "FRESH_RAW_NATURAL_SAMPLES_ACQUIRED_MEASUREMENT_ADAPTER_PENDING",
        "protocol_digest": proto["digest"],
        "child_forms_freeze_digest": child_doc.get("digest"),
        "measurement_adapter_owner_required": proto.get("measurement_adapter_owner"),
        "sample_ids": [r["sample_id"] for r in sample_receipts],
        "samples": sample_receipts,
        "raw_fields": ["u", "v", "w"],
        "fresh_data_acquired": True,
        "fresh_targets_computed": False,
        "fresh_targets_used_for_term_selection": False,
        "scientific_law_established": False,
        "next_action": "RUN_EXISTING_BLIND_DNS_MEASUREMENT_ADAPTER_BOUND_TO_PROTOCOL_DIGEST",
        "transport_resilience": {
            "resume_enabled": not args.no_resume,
            "max_retries_per_slab": args.max_retries,
            "retry_base_seconds": args.retry_base_seconds,
            "success_pause_seconds": args.success_pause_seconds,
            "checkpoint_schema": "atlas-jhtdb-sgs-slab-checkpoint/v1",
        },
        "claim_boundary": {
            "this_runner_is_not_the_scientific_reasoning_owner": True,
            "this_runner_does_not_reimplement_the_frozen_dns_target_adapter": True,
            "this_runner_does_not_fit_or_select_terms_on_fresh_data": True,
            "frozen_snapshot_index_is_not_mutated": True,
            "givernylocal_timepoint_is_api_boundary_mapping_only": True,
        },
    }
    receipt = {**core, "digest": canonical_digest(core)}
    receipt_p.parent.mkdir(parents=True, exist_ok=True)
    receipt_p.write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("STATUS:", receipt["status"])
    print("FRESH TARGETS COMPUTED:", receipt["fresh_targets_computed"])
    print("DIGEST:", receipt["digest"])
    print("RECEIPT:", receipt_p)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
