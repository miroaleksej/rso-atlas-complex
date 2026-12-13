"""Closed-world integrity audit for the Math-Only Atlas distribution."""
from __future__ import annotations
import hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0,str(ROOT))
from source.lawspace.schema import digest_payload
from evaluation.release_files import is_local_artifact
from evaluation.change_authority import SIGNATURE_FILENAME, verify_release, _file_hash
RELEASE='0.15.29.0'; OWNER_ID='SEAL-AUDIT/0.15.29.0'
REQUIRED=('README.md','MATHEMATICAL_BOOK.md','MATHEMATICAL_CONTRACT.md','CLAIM_BOUNDARY.md','RELEASE_MANIFEST.json','HASHES.txt','FILE_TREE.md','pyproject.toml','Makefile','capabilities.json','invariants.json','reports/BLIND_REAL_PHYSICS_EXPERIMENT_CURRENT.json','reports/ATLAS_FRONTIER_SCAN_CURRENT.json','data/frontiers/ATLAS_ACTIVE_CANDIDATES_CURRENT.jsonl')
def sha(p): return _file_hash(p)
def _run_math_only(root: Path):
 """Audit the intentionally reduced Atlas mathematical runtime, not legacy AI tests.

 This covers precisely the Math-Only profile and its declared execution scope.
 """
 from source.organs.orchestration.api import LawSpaceAPI
 caps=json.loads((root/'capabilities.json').read_text(encoding='utf-8'))
 profile=caps.get('mathematics_only_execution_profile_2026_10_30',{})
 manifest=json.loads((root/'RELEASE_MANIFEST.json').read_text(encoding='utf-8'))
 distribution=json.loads((root/'DISTRIBUTION_MANIFEST.json').read_text(encoding='utf-8'))
 rows=distribution.get('payload_files',[])
 dist_body={k:v for k,v in distribution.items() if k not in {'digest','manifest_digest'}}
 expected={r['path']:r['sha256'] for r in rows}
 known=set(expected)|{'DISTRIBUTION_MANIFEST.json','HASHES.txt', SIGNATURE_FILENAME}
 actual={str(p.relative_to(root)) for p in root.rglob('*') if p.is_file() and not is_local_artifact(p,root)}
 given={}
 for line in (root/'HASHES.txt').read_text(encoding='utf-8').splitlines():
  if '  ' in line:
   h,n=line.split('  ',1);given[n]=h
 report=json.loads((root/'reports/ATLAS_C21_CPU_CAUSAL_EXECUTION_CURRENT.json').read_text(encoding='utf-8'))
 frozen=report.get('c24_native_math_cpu_freeze',{})
 pred={k:v for k,v in frozen.items() if k!='pre_reveal_sha256'}
 import hashlib
 frozen_sha=hashlib.sha256(json.dumps(pred,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
 try:
  api=LawSpaceAPI(root)
  contract=api.get_atlas_law_space_search_contract()
  cpu=api.execute_phi_incremental_integer_program(
   source='def kernel(data):\n    v = 0\n    for i in range(4):\n        v += data[i] * (i+1)\n    return v\n',
   inputs={'data':[1,2,3,4]},events=[{'data[2]':9},{'data[1]':-3}],verify_reference=True)
  graph=api.synthesize_phi_sparse_causal_query_increments(
   dimension=4, edges=[[0,1,2],[1,2,3],[2,3,1]],events=[[[1,2,1]]],
   power=3,query_pairs=[[0,3]],verify_full=True)
  api_ok=bool(contract.get('owner_id') and all(e['independent_recomputation_passed'] for e in cpu['events']) and graph.get('full_recomputation_oracle_checked') is True)
 except Exception as e:
  api_ok=False
 checks={
  'profile_declared':profile.get('neural_extension_installed') is False and profile.get('neural_mode_default_enabled') is False,
  'neural_executables_absent':not (root/'extensions/ATLAS_AI_RESEARCH_EXTENSION_v0_10_0').exists() and not (root/'source/ai/cognitive_neural_emulator.py').exists(),
  'controlled_file_hashes':all((root/r['path']).is_file() and sha(root/r['path'])==r['sha256'] and (root/r['path']).stat().st_size==r['size'] for r in manifest.get('controlled_files',[])),
  'distribution_hashes':all((root/r['path']).is_file() and sha(root/r['path'])==r['sha256'] and (root/r['path']).stat().st_size==r['size_bytes'] for r in rows),
  'distribution_manifest_digest':distribution.get('digest')==distribution.get('manifest_digest')==digest_payload(dist_body) and distribution.get('payload_tree_sha256')==digest_payload(rows),
  'distribution_exact_file_set':actual==known,
  'hashes_txt_exact':given=={**expected,'DISTRIBUTION_MANIFEST.json':sha(root/'DISTRIBUTION_MANIFEST.json'), SIGNATURE_FILENAME:sha(root/SIGNATURE_FILENAME)},
  'release_secp256k1_signature':verify_release(root, verify_contents=False).get('signature_valid') is True,
  'all_formal_candidates_preserved':sha(root/'data/frontiers/ATLAS_ACTIVE_CANDIDATES_CURRENT.jsonl')==profile.get('original_candidate_ledger_sha256') and sum(1 for _ in (root/'data/frontiers/ATLAS_ACTIVE_CANDIDATES_CURRENT.jsonl').open())==4106,
  'shared_memory_preserved':sha(root/'data/knowledge/knowledge_evolution_state.json')==profile.get('original_shared_memory_sha256'),
  'frozen_predictions_immutable':bool(frozen_sha) and frozen_sha==frozen.get('pre_reveal_sha256')==report.get('c24_native_math_cpu_results',{}).get('frozen_digest'),
  'existing_mathematical_api_executes':api_ok,
 }
 out={'schema':'atlas-math-only-seal/v1','release':RELEASE,'status':'PASS_MATH_ONLY_SEAL' if all(checks.values()) else 'FAIL_MATH_ONLY_SEAL',
 'scope':'MATHEMATICAL_AXES_AND_RESTRICTED_C20_C23_PROGRAM_EXECUTION','disabled_extension_qualification':'NOT_APPLICABLE_AI_EXTENSION_REMOVED',
 'checks':checks,'failed_checks':[k for k,v in checks.items() if not v],
 'report_digest':report.get('digest'),'manifest_digest':manifest.get('digest')}
 out['digest']=digest_payload(out);return out

def run(root=None):
    root=Path(root or ROOT).resolve()
    caps=json.loads((root/'capabilities.json').read_text(encoding='utf-8'))
    profile=caps.get('mathematics_only_execution_profile_2026_10_30',{})
    if not (profile.get('neural_extension_installed') is False and
            profile.get('neural_mode_default_enabled') is False):
        raise RuntimeError('Math-Only execution profile is required for seal audit')
    return _run_math_only(root)

if __name__=='__main__':
    print(json.dumps(run(),ensure_ascii=False,indent=2,sort_keys=True))
