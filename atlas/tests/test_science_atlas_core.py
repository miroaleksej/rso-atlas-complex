from pathlib import Path
from source.lawspace.science_atlas_core import ScienceAtlasCoreKernel

ROOT = Path(__file__).resolve().parents[1]


def test_science_atlas_core_owner_is_preserved_but_prior_materialization_is_absent():
    """Clean baseline keeps the regression owner/code, not old computed ledgers."""
    owner = ScienceAtlasCoreKernel(ROOT)
    assert owner is not None
    assert (ROOT / 'source/organs/foundation/science_atlas_core.py').exists()
    data_dir = ROOT / 'data/science_atlas'
    # A clean sealed baseline may omit an empty directory entirely; if present,
    # it must contain no prior materialized research state.
    assert (not data_dir.exists()) or list(data_dir.iterdir()) == []


def test_atomic_frontier_prior_receipt_is_not_shipped_in_clean_baseline():
    """The owner remains in source; old frontier receipts must not seed a new run."""
    assert (ROOT / 'source/organs/adapters/atomic_frontier.py').exists()
    assert not (ROOT / 'reports/SEQUENTIAL_PHI_ATOMIC_FRONTIER_CURRENT.json').exists()


def test_atlas_startup_self_diagnostic_read_only_and_complete():
    from source.lawspace.api import LawSpaceAPI
    health = LawSpaceAPI(ROOT).get_phi_runtime_startup_diagnostic()
    assert health["status"] == "PASS_STARTUP_HEALTH"
    assert all(health["checks"].values())
    assert health["read_only"] is True
    assert health["full_regression_completed_by_this_check"] is False
    assert health["scientific_world_validation_performed"] is False
    assert health["self_repair_performed"] is False


def test_atlas_startup_detects_damaged_policy_without_mutation(tmp_path):
    from source.lawspace.reflexive_architecture import RuntimeExecutionSelfRepairOwner
    from shutil import copyfile
    for file in ("MATHEMATICAL_BOOK.md", "RELEASE_MANIFEST.json", "capabilities.json", "invariants.json"):
        copyfile(ROOT / file, tmp_path / file)
    policy = tmp_path / "data/runtime/EXECUTION_POLICY_CURRENT.json"
    policy.parent.mkdir(parents=True)
    policy.write_text('{"schema":"invalid","digest":"tampered"}', encoding="utf-8")
    old_bytes = policy.read_bytes()
    result = RuntimeExecutionSelfRepairOwner(tmp_path).startup_diagnostic()
    assert result["status"] == "FAIL_STARTUP_HEALTH"
    assert result["checks"]["runtime_execution_policy_valid"] is False
    assert policy.read_bytes() == old_bytes


def test_atlas_startup_invalid_json_policy_fails_closed(tmp_path):
    from source.lawspace.reflexive_architecture import RuntimeExecutionSelfRepairOwner
    from shutil import copyfile
    for file in ("MATHEMATICAL_BOOK.md", "RELEASE_MANIFEST.json", "capabilities.json", "invariants.json"):
        copyfile(ROOT / file, tmp_path / file)
    policy = tmp_path / "data/runtime/EXECUTION_POLICY_CURRENT.json"
    policy.parent.mkdir(parents=True)
    policy.write_text('{ incomplete', encoding="utf-8")
    assert RuntimeExecutionSelfRepairOwner(tmp_path).startup_diagnostic()["status"] == "FAIL_STARTUP_HEALTH"
    assert policy.read_text(encoding="utf-8") == '{ incomplete'


def test_neural_attention_fresh_memory_without_scientific_feedback_runs_read_only():
    """First startup has no feedback events; attention cannot index an empty log."""
    from source.lawspace.api import LawSpaceAPI
    api = LawSpaceAPI(ROOT)
    before = api.get_phi_neural_emulator_health()["state_digest"]
    result = api.run_phi_autonomous_neural_attention_loop({
        "episode_budget": 2, "attention_window": 12,
        "plastic": False, "commit": False,
        "lower_to_mathematical_invention": False,
        "use_scientific_feedback": True,
    })
    assert result["status"] == "RESEARCH_LOCAL_ATTENTION_LOOP_EXECUTED"
    assert result["episode_count"] == 2
    assert all(row["science_cues_applied"] == 0 for row in result["episodes"])
    assert result["committed"] is False
    assert api.get_phi_neural_emulator_health()["state_digest"] == before


def test_legacy_modules_resolve_to_the_same_canonical_organ_without_algorithm_copies():
    """Every historical Atlas implementation has exactly one relocated owner."""
    import importlib
    from source import _LEGACY_TO_ORGAN, canonical_source_file
    assert len(_LEGACY_TO_ORGAN) == 80
    for old_name, new_name in _LEGACY_TO_ORGAN.items():
        old = importlib.import_module(old_name)
        new = importlib.import_module(new_name)
        assert old is new, old_name
        assert canonical_source_file(old_name).resolve() == Path(new.__file__).resolve()
        assert Path(new.__file__).is_file()

