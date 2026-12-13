import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


def test_runner_frozen_request_count():
    m = load("runfresh", ROOT / "evaluation" / "run_fresh_jhtdb_sgs_observational_experiment.py")
    proto = {
        "sample_contracts": [
            {"sample_id": "A", "dataset": "isotropic8192", "snapshot": 0, "start_xyz_1based": [1,2,3], "cube_edge": 32, "filter_ratios": [2,4,8]},
            {"sample_id": "B", "dataset": "isotropic8192", "snapshot": 0, "start_xyz_1based": [4,5,6], "cube_edge": 32, "filter_ratios": [2,4,8]},
            {"sample_id": "C", "dataset": "isotropic8192", "snapshot": 0, "start_xyz_1based": [7,8,9], "cube_edge": 32, "filter_ratios": [2,4,8]},
        ]
    }
    reqs = m.build_requests(proto)
    assert len(reqs) == 24
    assert max(r["points"] for r in reqs) == 4096
    assert all(r["dataset"] == "isotropic8192" for r in reqs)


def test_freezer_rejects_missing_selected_axis():
    m = load("freezer", ROOT / "evaluation" / "freeze_jhtdb_sgs_child_forms.py")
    try:
        m.component_form({"summary": {"component": "x", "selected_axes": [], "parameters": [0,1]}})
    except ValueError:
        pass
    else:
        raise AssertionError("expected fail closed")


# Former v5.2 control cases; retained without removal of test assertions.
from pathlib import Path
import importlib.util
import numpy as np

def _load_v52():
    p=Path(__file__).parents[1]/"evaluation/run_fresh_jhtdb_sgs_observational_experiment.py"
    spec=importlib.util.spec_from_file_location("fresh_runner_v52", p)
    m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m

def test_transient_errors_and_time_mapping():
    m=_load_v52()
    assert m.jhtdb_timepoint_from_snapshot_index("isotropic8192",0)==1
    assert m._transient_network_error(Exception("HTTP Error 503."))
    assert m._transient_network_error(Exception("Expecting value: line 1 column 1"))
    assert not m._transient_network_error(Exception("frozen observational protocol digest mismatch"))

def test_checkpoint_roundtrip(tmp_path):
    m=_load_v52(); ranges=np.array([[1,32],[1,32],[1,4],[1,1]], dtype=int)
    arr=np.arange(4*32*32*3,dtype=np.float32).reshape(4,32,32,3)
    meta=m._save_checkpoint(sample_dir=tmp_path, protocol_digest="p", sample_id="s", dataset="isotropic8192", snapshot_index=0, api_timepoint=1, ranges=ranges, dz=0, depth=4, edge=32, arr=arr, attempt_count=2)
    arr2, meta2=m._load_checkpoint(sample_dir=tmp_path, protocol_digest="p", sample_id="s", dataset="isotropic8192", snapshot_index=0, api_timepoint=1, ranges=ranges, dz=0, depth=4, edge=32)
    assert np.array_equal(arr,arr2)
    assert meta2["array_sha256"]==meta["array_sha256"]
