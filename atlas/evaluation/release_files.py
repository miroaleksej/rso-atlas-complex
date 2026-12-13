"""Shared closed-world exclusions for release controls and audits."""
from __future__ import annotations

from pathlib import Path


LOCAL_DIRECTORY_NAMES = frozenset({
    ".git",
    ".venv",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    ".tox",
    ".nox",
    "__pycache__",
    "node_modules",
    "dns_snapshots",
})
LOCAL_FILE_NAMES = frozenset({
    ".DS_Store",
    "NAVIER_STOKES_BLIND_EXPERIMENT_CURRENT.json",
    "NAVIER_STOKES_PRIMITIVE_FIELD_CURRENT.json",
    "NAVIER_STOKES_OPERATOR_LANGUAGE_INVENTION_CURRENT.json",
    "HIDDEN_TERM_RESIDUAL_DISCOVERY_CURRENT.json",
    "HIDDEN_TERM_RESIDUAL_DISCOVERY_PROVENANCE_SEAL_REFERENCE_PASS.json",
    "TURBULENCE_DNS_CLOSURE_CURRENT.json",
    "TURBULENCE_DNS_SCALE_INVARIANT_CURRENT.json",
    "TURBULENCE_DNS_SCALE_INVARIANT_PATCH_QUALIFICATION.json",
    "turbulence_dns_closure_manifest.real.json",
})
LOCAL_SUFFIXES = frozenset({".pyc", ".pyo"})


def is_local_artifact(path: Path, root: Path) -> bool:
    """Return true for environment/build artifacts outside the release seal."""
    relative = path.relative_to(root)
    return bool(
        any(part in LOCAL_DIRECTORY_NAMES or part.endswith(".egg-info") for part in relative.parts)
        or relative.name in LOCAL_FILE_NAMES
        or relative.suffix in LOCAL_SUFFIXES
    )


# Explicit, regenerable outputs of the existing evaluation commands only.
# No wildcard over scientific JSON files and no deletion of datasets/state.
REGENERABLE_REPORTS = frozenset({
    "FIRST_POST_CLEAN_ATLAS_EXPERIMENT_CURRENT.json",
    "NAVIER_STOKES_BLIND_EXPERIMENT_CURRENT.json",
    "NAVIER_STOKES_PRIMITIVE_FIELD_CURRENT.json",
    "NAVIER_STOKES_OPERATOR_LANGUAGE_INVENTION_CURRENT.json",
    "HIDDEN_TERM_RESIDUAL_DISCOVERY_CURRENT.json",
    "TURBULENCE_DNS_CLOSURE_CURRENT.json",
    "TURBULENCE_DNS_SCALE_INVARIANT_CURRENT.json",
    "THEORY_COMPILER_QUALIFICATION_CURRENT.json",
    "ATOMIC_OPERATOR_PROBE_CYCLE_CURRENT.json",
    "ATOMIC_VARIABLE_PARTICLE_SELF_CONSISTENT_CYCLE_CURRENT.json",
    "FULL_HEAVY_REPLAY_CURRENT.json",
    "RUNTIME_SELF_REPAIR_CURRENT.json",
    "PDE_OPERATOR_NOISY_OBSERVATIONS_CURRENT.json",
})


def clean_runtime_artifacts(root: Path) -> dict:
    """Clean only named ephemeral outputs; signed bytes always win over the list."""
    import json
    import re
    from evaluation.change_authority import verify_release
    root = root.resolve()
    if verify_release(root).get("status") != "PASS_SIGNED_RELEASE":
        raise RuntimeError("refusing cleanup of an unverified release")
    manifest = json.loads((root / "DISTRIBUTION_MANIFEST.json").read_text(encoding="utf-8"))
    protected = {row["path"] for row in manifest["payload_files"]}
    removed = []
    # Only Python-generated caches in the source/test trees and explicitly
    # named top-level/report outputs. Never traverse environment directories.
    candidates = set()
    for base in (root / "source", root / "evaluation", root / "interfaces", root / "tests", root / "examples", root / ".pytest_cache", root / "reports/runtime"):
        if not base.is_dir() or base.is_symlink():
            continue
        for path in base.rglob("*"):
            if not (path.is_file() or path.is_symlink()):
                continue
            parts = path.relative_to(root).parts
            if path.suffix in {".pyc", ".pyo"} or "__pycache__" in parts or ".pytest_cache" in parts:
                candidates.add(path)
            elif parts[:2] == ("reports", "runtime") and (path.name == "FULL_REPLAY_PLAN_CURRENT.json" or (len(parts) == 4 and parts[2] == "full_replay_batches" and re.fullmatch(r"batch_\d+\.json", path.name)) or path.suffix in {".log", ".tmp", ".exit"}):
                candidates.add(path)
    reports = root / "reports"
    if reports.is_dir() and not reports.is_symlink():
        candidates.update(p for p in reports.iterdir() if (p.is_file() or p.is_symlink()) and (p.name in REGENERABLE_REPORTS or p.suffix in {".log", ".tmp", ".exit"}))
    candidates.update(p for p in root.iterdir() if (p.is_file() or p.is_symlink()) and p.suffix in {".log", ".tmp", ".exit", ".pyc", ".pyo"})
    parents = set()
    for path in sorted(candidates):
        rel = path.relative_to(root).as_posix()
        if rel in protected or any(p.is_symlink() for p in path.parents if p != root and root in p.parents):
            continue
        path.unlink()
        removed.append(rel)
        parents.update(p for p in path.parents if p != root and root in p.parents and (p.name in {"__pycache__", ".pytest_cache", "full_replay_batches"} or ".pytest_cache" in p.parts or p == root / "reports/runtime"))
    for path in sorted(parents, key=lambda x: len(x.parts), reverse=True):
        if path.is_dir() and not path.is_symlink() and not any(path.iterdir()):
            path.rmdir()
    if verify_release(root).get("status") != "PASS_SIGNED_RELEASE":
        raise RuntimeError("cleanup changed signed release bytes")
    return {"status": "PASS_CLEAN_RUNTIME_ARTIFACTS", "removed_count": len(removed), "removed": removed}


if __name__ == "__main__":
    import json
    print(json.dumps(clean_runtime_artifacts(Path(__file__).resolve().parents[1]), ensure_ascii=False, indent=2))
