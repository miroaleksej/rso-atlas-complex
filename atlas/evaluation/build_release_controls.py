"""Deterministic, single-pass integrity envelope for the unified Atlas organism.

Current code, mathematical evidence and books are sealed together. Research
history is retained in scientific evidence records, not version-chained into
runtime metadata or used as a different release engine.
"""
from __future__ import annotations
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from source.lawspace.schema import digest_payload
from evaluation.release_files import is_local_artifact
from evaluation.change_authority import (POLICY_FILENAME, SIGNATURE_FILENAME,
                                         authenticate, sign_release, _file_hash)

EXCLUDE = frozenset({'RELEASE_MANIFEST.json', 'DISTRIBUTION_MANIFEST.json',
                     'HASHES.txt', 'FILE_TREE.md', SIGNATURE_FILENAME})


def _sha(path: Path) -> str:
    return _file_hash(path)


def _write_json(path: Path, record: dict) -> None:
    path.write_text(json.dumps(record, ensure_ascii=False, sort_keys=True, indent=2) + '\n',
                    encoding='utf-8')


def run(root: str | Path | None = None, *, allow_blocked: bool = False,
        password: str | None = None) -> dict:
    """Rebuild the SAME manifest/release seals; never generate science or WORLD data."""
    root = Path(root or ROOT).resolve()
    if not (root / POLICY_FILENAME).is_file():
        raise PermissionError('a release change authority must be configured before sealing')
    if password is None:
        raise PermissionError('release change requires password authorization')
    signing_key = authenticate(root, password)
    profile = json.loads((root / 'capabilities.json').read_text(encoding='utf-8')).get(
        'mathematics_only_execution_profile_2026_10_30', {})
    if (profile.get('neural_extension_installed') is not False
            or profile.get('neural_mode_default_enabled') is not False):
        raise RuntimeError('Math-Only execution profile is required for release controls')
    files = sorted((p for p in root.rglob('*')
                    if p.is_file() and p.relative_to(root).as_posix() not in EXCLUDE
                    and not is_local_artifact(p, root)),
                   key=lambda p: p.relative_to(root).as_posix())
    records = [{'path': p.relative_to(root).as_posix(),
                'sha256': _sha(p), 'size': p.stat().st_size} for p in files]
    frontier = root / 'data/frontiers/ATLAS_ACTIVE_CANDIDATES_CURRENT.jsonl'
    ledger_sha = _sha(frontier)
    if (ledger_sha != profile.get('original_candidate_ledger_sha256')
            or sum(1 for _ in frontier.open(encoding='utf-8')) != 4106):
        raise RuntimeError('original sealed scientific candidate population changed')
    # The provenance itself is in controlled scientific reports and books.
    # There is no reference to a parent distribution or replaying old releases.
    release = {
        'schema': 'atlas-unified-math-only-release/v1',
        'release': 'ATLAS_UNIFIED_MATHEMATICAL_SCIENCE',
        'execution_profile': 'MATH_ONLY_EXTERNAL_CHATGPT',
        'active_runtime_profile': 'MATH_ONLY_EXTERNAL_CHATGPT',
        'active_candidate_count': 4106,
        'active_candidate_ledger_sha256': ledger_sha,
        'mathematical_book_sha256': _sha(root / 'MATHEMATICAL_BOOK.md'),
        'scientific_claim_boundary': {
            'new_world_law_proved_by_release_build': False,
            'independent_world_attestation_issued': False,
            'math_only_organism_is_single_authoritative_engine': True,
            'full_mathematical_problem_space_exhaustively_verified': False,
        },
        'controlled_files': records,
    }
    release['digest'] = digest_payload(release)
    _write_json(root / 'RELEASE_MANIFEST.json', release)
    tree = ['# FILE TREE — ATLAS MATH-ONLY', '',
            f'Controlled files: {len(records)}', '']
    tree.extend(f'- `{row["path"]}`' for row in records)
    (root / 'FILE_TREE.md').write_text('\n'.join(tree) + '\n', encoding='utf-8')

    payload = sorted([{
        'path': p.relative_to(root).as_posix(),
        'sha256': _sha(p), 'size_bytes': p.stat().st_size,
    } for p in root.rglob('*') if p.is_file()
        and p.name not in ('HASHES.txt', 'DISTRIBUTION_MANIFEST.json', SIGNATURE_FILENAME)
        and not is_local_artifact(p, root)], key=lambda r: r['path'])
    distribution = {
        'schema': 'atlas-unified-math-only-distribution/v1',
        'distribution_id': 'ATLAS_UNIFIED_MATHEMATICAL_SCIENCE',
        'math_only_release_profile': 'MATH_ONLY_EXTERNAL_CHATGPT',
        'payload_files': payload,
        'payload_tree_sha256': digest_payload(payload),
        'scientific_promotion_allowed_by_distribution': False,
        'original_scientific_evidence_preserved_in_controlled_files': True,
    }
    digest = digest_payload(distribution)
    distribution['digest'] = distribution['manifest_digest'] = digest
    _write_json(root / 'DISTRIBUTION_MANIFEST.json', distribution)
    # Sign after both manifest hashes are finalized; the signature is detached
    # to avoid a circular manifest/signature hash dependency.
    auth_report = sign_release(root, signing_key)
    hashes = [(row['sha256'], row['path']) for row in payload]
    hashes.append((_file_hash(root / SIGNATURE_FILENAME), SIGNATURE_FILENAME))
    hashes.append((_sha(root / 'DISTRIBUTION_MANIFEST.json'), 'DISTRIBUTION_MANIFEST.json'))
    (root / 'HASHES.txt').write_text('\n'.join(f'{hash_value}  {name}' for hash_value, name in hashes) + '\n',
                                     encoding='utf-8')
    return {'status': 'UNIFIED_MATH_ONLY_RELEASE_SEALED',
            'controlled_file_count': len(records),
            'distribution_file_count': len(payload),
            'distribution_digest': digest,
            'independent_world_attestation': False,
            'authorization': auth_report['status']}


if __name__ == '__main__':
    import argparse
    from evaluation.change_authority import prompt_secret
    parser = argparse.ArgumentParser(description='Authorized Atlas release reseal')
    parser.add_argument('--password-stdin', action='store_true')
    args = parser.parse_args()
    secret = sys.stdin.readline().rstrip('\n') if args.password_stdin else prompt_secret()
    print(json.dumps(run(password=secret), ensure_ascii=False, indent=2, sort_keys=True))
