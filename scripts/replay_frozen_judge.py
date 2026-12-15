"""Replay the original 50 judge inputs; preserve the first run. CPU/local only."""
import argparse
from contextlib import closing
import json
import os
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def verify_frozen(j, root):
    p = j.prep
    base = root / j.OUT
    s = p.read_json(base / 'summary.json')
    items = p.read_json(base / 'local_input_snapshot.json')
    rows = p.read_json(base / 'results.json')
    meta = p.read_json(base / 'model_metadata.json')
    for key, obj in [('input_snapshot_sha256', items), ('results_sha256', rows), ('judge_metadata_sha256', meta)]:
        j.require(p.canonical_hash(obj) == s[key], f'Frozen {key} mismatch')
    j.require(p.file_hash(Path(j.__file__)) == s['judge_code_sha256'], 'Original judge code changed')
    j.require((base / 'prompt.txt').read_text(encoding='utf-8') == j.PROMPT, 'Original prompt changed')
    j.require(len(items) == len(rows) == s['model_calls'] == 50, 'Unexpected frozen count')
    j.require(all(all(i[k] == r[k] for k in ('id','group','label','expected')) and i['result']['status'] == r['actual_status'] for i,r in zip(items,rows)), 'Frozen rows misaligned')
    j.require(len({i['id'] for i in items}) == 50, 'Duplicate frozen IDs')
    j.require(all(s[k] == v for k,v in j.summarize(rows).items()), 'Original aggregate summary mismatch')
    return items, rows, meta, s


def compare(old, new):
    if len(old) != len(new):
        raise ValueError('Replay count differs')
    fields = ('id','group','label','expected','actual_status','model_verdict','structural_error','combined_verdict')
    differences = []
    raw_matches = 0
    for a,b in zip(old,new):
        if a['id'] != b['id']:
            raise ValueError('Replay row alignment differs')
        changed = [k for k in fields if a[k] != b[k]]
        raw_equal = a['raw_model_output'] == b['raw_model_output']
        raw_matches += raw_equal
        if changed or not raw_equal:
            differences.append({'id':a['id'], 'changed_fields':changed, 'raw_output_matches':raw_equal})
    verdict_matches = sum(not any(a[k]!=b[k] for k in fields) for a,b in zip(old,new))
    return {'cases':len(old),'verdict_and_structure_matches':verdict_matches,'exact_raw_output_matches':raw_matches,'differences':differences,'all_non_latency_fields_match':not differences}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--local-use-confirmed',action='store_true')
    parser.add_argument('--verify-only',action='store_true',help='Check frozen artifacts, corpus and database without inference')
    args = parser.parse_args()
    if not args.local_use_confirmed:
        parser.error('Confirm local use.')
    os.umask(0o077)
    os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',HF_HUB_DISABLE_TELEMETRY='1')
    from src import evaluate_local_judge as j
    sys.addaudithook(j.shadow.ret.emb.block_network)
    items, old, expected_meta, original = verify_frozen(j, ROOT)
    chunks,vectors,_,path = j.shadow.verify(ROOT)
    with closing(j.shadow.ret.read_db(path)) as db:
        j.shadow.ret.verify_db(db,chunks,vectors)
    j.evidence_view(chunks)
    print('Frozen inputs, results, original code, prompt, summary, corpus and retrieval lineage: PASS',flush=True)
    if args.verify_only:
        print('50 frozen cases verified; no model calls. No files written.')
        return 0
    generate, meta = j.load_model(ROOT)
    j.require(meta == expected_meta, 'Judge model files, parameters or package versions differ from frozen metadata.')
    # The original evaluator constructs the same evidence-only prompt, without labels or pipeline IDs.
    new = j.evaluate(items,chunks,generate)
    result = compare(old,new)
    current = j.summarize(new)
    result.update({'original_input_sha256':original['input_snapshot_sha256'], 'original_results_sha256':original['results_sha256'], 'replay_results_sha256':j.prep.canonical_hash(new),'replay_summary':current,'original_summary':original,'latency_excluded_from_equality':True,'independent_gold_labels':0,'judge_validated':False,'candidate_release_authorized':False,'production_validated':False})
    # Separate private temporary directory; never replace the frozen experiment or write into Git.
    out = Path(tempfile.mkdtemp(prefix='finlens-judge-replay-'))
    for name,obj in [('comparison.json',result),('results.json',new),('model_metadata.json',meta)]:
        (out/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items() if k not in ('replay_summary','original_summary')},indent=2))
    print('Replay artifacts (local):',out)
    print('Original judge experiment preserved. A matching replay does not validate the judge.')
    return 0 if result['all_non_latency_fields_match'] else 2


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (ValueError, KeyError, TypeError, OSError, RuntimeError, ImportError) as exc:
        sys.exit(f'STOP: {exc}')
