"""Step 28A: reusable, local-only query -> retrieval -> evidence -> answer/calculation."""
import argparse
import json
import time
from datetime import datetime, timezone
from importlib.metadata import version
from uuid import uuid4
from pathlib import Path
from answer_local import parse, answer, evidence
from calculate_local import calculate, previous_period, period_parts
from chunk_verified_facts import ROOT, INPUT, load_facts, digest, count
from retrieve_local import IN, CHUNKS, MODEL, LIMIT, DIM, STRATEGIES, PREFIX, load_index, rank

OUT = ROOT / 'data/processed/pipeline/v1'
OPS = ('lookup', 'yoy', 'qoq', 'difference', 'ratio')

class LocalPipeline:
    def __init__(self, model, indexes, facts, fingerprint):
        if set(indexes) != set(STRATEGIES):
            raise ValueError('Both strategy indexes required')
        self.model, self.indexes, self.facts = model, indexes, facts
        self.fingerprint = fingerprint

    @classmethod
    def load(cls):
        summary = json.loads((IN/'embedding_summary.json').read_text())
        if (summary['model'] != MODEL or summary['dimensions'] != DIM or summary['normalized'] is not True
                or summary['rights_status'] != 'pending_review' or summary['cloud_ingestion_allowed'] is not False):
            raise ValueError('Unexpected embedding summary or rights status')
        for package,key in [('sentence-transformers','sentence_transformers_version'),('transformers','transformers_version')]:
            if version(package) != summary[key]:
                raise ValueError(f'{package} version changed; regenerate embeddings first')
        indexes = {s:load_index(IN,CHUNKS,s,summary) for s in STRATEGIES}
        facts = load_facts(INPUT)
        fact_ids = {f['fact_id'] for f in facts}
        for records,_ in indexes.values():
            if {r['fact_id'] for c in records for r in c['source_refs']} != fact_ids:
                raise ValueError('Index/source dataset mismatch')
            if {f['fact_id'] for f in evidence(records,facts)} != fact_ids:
                raise ValueError('Complete index evidence does not cover verified facts')
        from sentence_transformers import SentenceTransformer
        model = SentenceTransformer(MODEL, device='cpu', local_files_only=True)
        if model.max_seq_length != LIMIT:
            raise ValueError('Model token limit changed')
        return cls(model,indexes,facts,digest({'summary':summary,'facts':facts}))

    def search(self, query, ticker, k):
        text = PREFIX + query
        if count(self.model.tokenizer,text) > LIMIT:
            raise ValueError('Query would be truncated; shorten it')
        start = time.perf_counter()
        q = self.model.encode(text,normalize_embeddings=True,convert_to_numpy=True,show_progress_bar=False)
        encoding = time.perf_counter()-start
        results = {}
        for s,(records,vectors) in self.indexes.items():
            start = time.perf_counter()
            hits = rank(records,vectors,q,k,ticker)
            results[s] = {'results':hits,'search_seconds':time.perf_counter()-start}
        return {'query':query,'ticker_filter':ticker,'query_encoding_seconds':encoding,'strategies':results}

    def run(self, query, operation='lookup', top_k=5, unfiltered=False, previous=None, denominator_metric=None):
        start = time.perf_counter()
        if operation not in OPS or top_k < 1 or not query.strip():
            raise ValueError('Invalid operation, top-k or query')
        if operation in ('lookup','yoy','qoq') and (previous is not None or denominator_metric is not None):
            raise ValueError('Unexpected calculation parameters')
        if operation == 'ratio' and (not denominator_metric or previous is not None):
            raise ValueError('Ratio requires a denominator metric')
        if operation == 'difference' and (not previous or denominator_metric is not None):
            raise ValueError('Difference requires an earlier period')
        request = parse(query)
        ticker = request['ticker'] if request and not unfiltered else None
        trace = {'pipeline_version':'local-v1','run_id':uuid4().hex,'created_at':datetime.now(timezone.utc).isoformat(),
                 'request':{'query':query,'operation':operation,'top_k':top_k,'unfiltered':unfiltered,'previous':previous,'denominator_metric':denominator_metric},
                 'parsed_request':request,'ticker_filter':ticker,'dataset_fingerprint':self.fingerprint,
                 'embedding_model':MODEL,'query_prefix':PREFIX,'rights_status':'pending_review','cloud_ingestion_allowed':False,
                 'answer_mode':'local_template_or_decimal','api_attempts':0,'retrievals':[],'strategies':{}}
        # Unsupported or underspecified requests do not reach the retrieval layer.
        if not request or not request['period']:
            status = 'unsupported' if not request else 'clarification_required'
            reason = 'unsupported_question_format' if not request else 'missing_or_unsupported_period'
            for s in STRATEGIES:
                trace['strategies'][s] = {'outcome':{'status':status,'reason':reason,'answer':'I cannot answer this question from the available verified evidence.'},'decision_seconds':0.0,'candidate_fact_ids':[]}
        else:
            searches = [query.strip()]
            # Keep per-operand rankings separate; union evidence for calculations only.
            if operation != 'lookup':
                period = request['period']; kind,d = period_parts(period)
                if operation in ('yoy','qoq'):
                    p = previous_period(period,operation)
                elif operation == 'difference':
                    pk,pd=period_parts(previous)
                    if pk!=kind or pd>=d: raise ValueError('Difference requires an earlier comparable period')
                    p = previous
                else:
                    p = period
                metric = denominator_metric if operation == 'ratio' else request['metric']
                searches.append(f"{request['ticker']} {metric} {p} consolidated")
            trace['retrievals'] = [self.search(q,ticker,top_k) for q in searches]
            for s in STRATEGIES:
                start_decision=time.perf_counter()
                hits=list({h['chunk_id']:h for r in trace['retrievals'] for h in r['strategies'][s]['results']}.values())
                available=evidence(hits,self.facts)
                if operation=='lookup':
                    outcome=answer(query,hits,self.facts,ticker)
                else:
                    outcome=calculate(hits,self.facts,request['ticker'],request['metric'],request['period'],operation,previous,denominator_metric)
                trace['strategies'][s]={'outcome':outcome,'candidate_fact_ids':sorted(f['fact_id'] for f in available),'decision_seconds':time.perf_counter()-start_decision}
        trace['elapsed_seconds']=time.perf_counter()-start
        return trace


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--query',required=True); p.add_argument('--operation',choices=OPS,default='lookup')
    p.add_argument('--top-k',type=int,default=5); p.add_argument('--unfiltered',action='store_true')
    p.add_argument('--previous'); p.add_argument('--denominator-metric')
    a=p.parse_args(); pipeline=LocalPipeline.load(); trace=pipeline.run(**vars(a))
    for s,r in trace['strategies'].items():
        o=r['outcome']; print(f"{s}: {o['status']} | {o['reason']}\n  {o['answer']}")
    OUT.mkdir(parents=True,exist_ok=True)
    path=OUT/f"run_{trace['run_id']}.json"; path.write_text(json.dumps(trace,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
    print('Output:',path); print('Local only. No LLM, API calls or database writes. Not an accuracy benchmark.')

if __name__=='__main__':
    try: main()
    except (ValueError,OSError,ImportError,KeyError,TypeError,ArithmeticError) as e: raise SystemExit(f'Pipeline stopped: {e}') from e
