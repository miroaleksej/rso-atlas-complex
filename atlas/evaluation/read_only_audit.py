"""Read-only qualification of the authoritative Atlas Math-Only distribution.

The audit reads the sealed tree and executes only existing Atlas math owners.
State and bytecode are redirected outside the distribution, and the exact
on-disk content is compared before and after. No legacy neural qualification
is invoked and no proof or independent WORLD attestation is manufactured.
"""
from __future__ import annotations

import hashlib
import os
import sys
import tempfile
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True

from source.lawspace.schema import digest_payload
from evaluation.release_files import is_local_artifact

RELEASE = "0.15.29.0"
OWNER_ID = "ATLAS-READ-ONLY-AUDIT/MATH-ONLY"


def _snapshot(root: Path) -> dict[str, Any]:
    files: dict[str, dict[str, Any]] = {}
    dirs: list[str] = []
    for path in sorted(root.rglob("*")):
        if is_local_artifact(path, root):
            continue
        rel = path.relative_to(root).as_posix()
        if path.is_symlink():
            files[rel] = {"kind": "symlink", "target": os.readlink(path)}
        elif path.is_file():
            raw = path.read_bytes()
            files[rel] = {"kind": "file", "size": len(raw),
                          "sha256": hashlib.sha256(raw).hexdigest()}
        elif path.is_dir():
            dirs.append(rel)
    return {"files": files, "dirs": dirs}


def run(root: str | Path = ROOT) -> dict[str, Any]:
    root = Path(root).resolve()
    before = _snapshot(root)
    old_state = os.environ.get("PHI_STATE_DIR")
    old_bytecode = os.environ.get("PYTHONDONTWRITEBYTECODE")
    checks: dict[str, bool] = {}
    diagnostics: dict[str, Any] = {}
    error: str | None = None
    try:
        with tempfile.TemporaryDirectory(prefix="atlas-math-only-readonly-") as work:
            os.environ["PHI_STATE_DIR"] = str(Path(work) / "external_scientific_state")
            os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
            from evaluation.seal_audit import run as run_seal
            from interfaces.atlas_mcp_gateway import AtlasMCPBridge
            seal = run_seal(root)
            checks["math_only_seal_pass"] = seal.get("status") == "PASS_MATH_ONLY_SEAL"
            diagnostics["seal_digest"] = seal.get("digest")
            diagnostics["seal_failed_checks"] = seal.get("failed_checks", [])
            bridge = AtlasMCPBridge(root)
            status = bridge.system_status()
            checks["runtime_math_only_startup"] = (
                status.get("startup_health", {}).get("status") == "PASS_STARTUP_HEALTH"
            )
            checks["external_scientific_state_is_empty"] = (
                status.get("scientific_state", {}).get("candidate_count") == 0
                and status.get("scientific_state", {}).get("event_count") == 0
            )
            diagnostics["startup_digest"] = status.get("startup_health", {}).get("digest")
            knowledge = bridge.search_knowledge("energy", limit=2)
            checks["mcp_bridge_knowledge_api_executes"] = (
                knowledge.get("schema") == "atlas-mcp-knowledge-search/v1"
                and isinstance(knowledge.get("results"), list)
            )
            # Query the authoritative mathematical dynamical executor, not a
            # shadow research engine or a simulated MCP wire transport.
            research = bridge.research(
                "Find the first integral of x'=v and v'=-x.",
                dynamics_specification={
                    "kind": "polynomial_flow", "coordinates": ["x", "v"],
                    "evolution": {"x": "v", "v": "-x"}
                },
                research_budget=8, commit_resident_state=False,
                detail_level="full",
            )
            study = research.get("executed_research") or {}
            born = study.get("semantic_first_integral_birth") or ()
            candidate = study.get("generated_candidate") or {}
            checks["math_only_research_executes_without_commit"] = (
                research.get("status") == "SELECTED_EXISTING_METHOD_EXECUTED"
                and research.get("executed_method") == "run_universal_dynamics_research"
                and study.get("status") == "EXACT_FINITE_DYNAMIC_RELATIONS_WITH_OPEN_FRONTIER"
                and bool(candidate.get("candidate_id"))
                and bool(born)
                and bool(research.get("digest"))
            )
            diagnostics["research_status"] = research.get("status")
            diagnostics["research_digest"] = research.get("digest")
            diagnostics["candidate_id"] = candidate.get("candidate_id")
            diagnostics["exact_first_integral_birth_count"] = len(born)
            final_state = bridge.scientific_state(verify_replay=False)
            checks["research_did_not_commit_external_state"] = (
                final_state.get("candidate_count") == 0
                and final_state.get("event_count") == 0
            )
    except Exception as exc:
        error = f"{type(exc).__name__}: {exc}"
    finally:
        if old_state is None:
            os.environ.pop("PHI_STATE_DIR", None)
        else:
            os.environ["PHI_STATE_DIR"] = old_state
        if old_bytecode is None:
            os.environ.pop("PYTHONDONTWRITEBYTECODE", None)
        else:
            os.environ["PYTHONDONTWRITEBYTECODE"] = old_bytecode
    after = _snapshot(root)
    before_files, after_files = before["files"], after["files"]
    created = sorted(set(after_files) - set(before_files))
    removed = sorted(set(before_files) - set(after_files))
    modified = sorted(k for k in before_files.keys() & after_files.keys()
                      if before_files[k] != after_files[k])
    dirs_created = sorted(set(after["dirs"]) - set(before["dirs"]))
    dirs_removed = sorted(set(before["dirs"]) - set(after["dirs"]))
    checks.update({
        "no_files_created": not created,
        "no_files_removed": not removed,
        "no_files_modified": not modified,
        "no_directories_created": not dirs_created,
        "no_directories_removed": not dirs_removed,
    })
    payload = {
        "schema": "atlas-read-only-math-only-audit/v2",
        "release": RELEASE, "owner": OWNER_ID,
        "status": "PASS_READ_ONLY_MATH_ONLY_AUDIT" if not error and all(checks.values())
                  else "FAIL_READ_ONLY_MATH_ONLY_AUDIT",
        "checks": checks,
        "failed_checks": [key for key, passed in checks.items() if not passed],
        "diagnostics": diagnostics,
        "error": error,
        "created_files": created,
        "removed_files": removed,
        "modified_files": modified,
        "created_directories": dirs_created,
        "removed_directories": dirs_removed,
        "claim_boundary": {
            "legacy_full_neural_qualification_executed": False,
            "official_mcp_wire_client_qualified": False,
            "independent_world_attestation_executed": False,
            "audit_mutates_sealed_tree": False,
            "external_mutable_state_is_scientific_truth": False,
        },
    }
    payload["digest"] = digest_payload(payload)
    return payload


if __name__ == "__main__":
    import json
    print(json.dumps(run(), ensure_ascii=False, indent=2, sort_keys=True))
