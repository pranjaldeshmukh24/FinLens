"""Offline structural unit tests using a deterministic stand-in tokenizer, not BGE."""
import sys, re, json, unittest, tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import chunk_verified_facts as c

class FakeTokenizer:
    is_fast=True
    def num_special_tokens_to_add(self,pair=False): return 2
    def __call__(self,text,add_special_tokens=True,return_offsets_mapping=False,**kwargs):
        offsets=[m.span() for m in re.finditer(r'\w+|[^\w\s]',text)]
        return {'input_ids':list(range(len(offsets)+(2 if add_special_tokens else 0))), 'offset_mapping':offsets}

def sample(i):
    return {'slot_id':'SAMPLE-QR','ticker':'SAMPLE','metric':f'Metric {i//5}', 'period':f'year {i}', 'value':str(i), 'currency':'INR','unit':'crore','reporting_basis':'consolidated','source_url':'https://example.invalid/report.pdf','pdf_page':1,'sha256':'synthetic','source_locator':{'pdf_page':1},'benchmark_case_id':str(i//5),'quality_status':'sample_verified_local','rights_status':'pending_review','cloud_ingestion_allowed':False}

class ChunkTests(unittest.TestCase):
    def test_pipeline(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'facts.json'; p.write_text(json.dumps([sample(i) for i in range(89)]))
            facts=c.load_facts(p); s=c.run(FakeTokenizer(),facts,Path(td)/'out')
            self.assertEqual(s['input_facts'],89)
            self.assertEqual(s['strategies']['financial_row_aware']['facts_complete_in_at_least_one_chunk'],89)
            for v in s['strategies'].values():
                self.assertEqual(v['facts_touched'],89); self.assertLessEqual(v['max_tokens_including_special'],512)
    def test_rejects_unverified(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'facts.json'; p.write_text(json.dumps([{**sample(0),'quality_status':'pending_review'}]))
            with self.assertRaises(ValueError): c.load_facts(p)

if __name__=='__main__': unittest.main()
