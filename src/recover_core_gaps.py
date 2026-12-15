"""Recover ten frozen core-review gaps as a separate, local candidate overlay."""
import argparse
import json
from collections import Counter
from decimal import Decimal
from pathlib import Path
import pdfplumber
from build_candidate_register import ROOT, file_hash, load, require, fiscal, source_path, obj_hash
from prepare_financial_validation import check_register, build_queue
from compare_core_source_review_v2 import compare, key, VERSION as REF_VERSION
from map_reliance_income import parse_header as reliance_header, strict_value, norm
from map_tcs_income_v2 import parse_header as tcs_header

VERSION='core-gap-recovery-v1'
LITERAL='profit_after_tax_including_associate_jv_share'


def numbers(tokens, count):
    require(len(tokens)==count,'Unexpected numeric column count')
    vals=[strict_value(t) for t in tokens]
    require(all(v is not None for v in vals),'Malformed numeric token')
    return [Decimal(v) for v in vals]


def labelled(lines,label,count,partial=False):
    hits=[l for l in lines if norm(l).startswith(label+' ')]
    require(len(hits)==1,'Missing or ambiguous row: '+label)
    line=hits[0]; tokens=norm(line)[len(label):].strip().split()
    require(len(tokens)==count,'Unexpected numeric column count')
    if partial:
        v=strict_value(tokens[0]);require(v is not None,'Malformed current-quarter token')
        return Decimal(v),line
    return numbers(tokens,count)[0],line


def wrapped(block,label,count):
    # Known layouts: label fragments on one/two lines; one contiguous numeric run.
    tokens=' '.join(block).split(); positions=[i for i,t in enumerate(tokens) if strict_value(t) is not None]
    require(len(positions)==count and positions==list(range(positions[0],positions[0]+count)),'Unexpected wrapped numeric layout')
    a,b=positions[0],positions[-1]+1
    require(norm(' '.join(tokens[:a]+tokens[b:])).replace('profit/','profit /')==label,'Unexpected wrapped label')
    return numbers(tokens[a:b],count)[0]


def recover_tcs(lines,count,metric):
    label={'total_income':'total income','profit_for_period':'profit for the period'}[metric]
    return labelled(lines,label,count,partial=True)


def recover_reliance(lines,count):
    pat=[i for i,l in enumerate(lines) if norm(l).startswith('profit after tax ') and not norm(l).startswith('profit after tax and ') ]
    combined=[i for i,l in enumerate(lines) if norm(l).startswith('profit after tax and share of profit')]
    owner=[i for i,l in enumerate(lines) if norm(l)=='net profit attributable to:']
    require(len(pat)==len(combined)==len(owner)==1,'Unexpected profit layout')
    a,b,c=pat[0],combined[0],owner[0]
    require(a+1<b<c and c+2<len(lines),'Unexpected profit section order')
    equity_block=lines[a+1:b]; combined_block=lines[b:b+3]
    pat_value=numbers(norm(lines[a])[len('profit after tax'):].strip().split(),count)[0]
    equity=wrapped(equity_block,'share of profit / (loss) of associates and joint ventures',count)
    total=wrapped(combined_block,'profit after tax and share of profit / (loss) of associates and joint ventures',count)
    owners,ol=labelled(lines[c+1:c+2],'a) owners of the company',count)
    nci,nl=labelled(lines[c+2:c+3],'b) non-controlling interest',count)
    require(pat_value+equity==total and owners+nci==total,'Combined profit arithmetic mismatch')
    return total,{'profit_after_tax':str(pat_value),'associate_jv_share':str(equity),'owners_profit':str(owners),'non_controlling_interest':str(nci),'checks_passed':2,'raw_lines':[lines[a],*equity_block,*combined_block,ol,nl]}


def recover_one(root,r):
    require(r['status'] in ('source_reading_only_missing_candidate','metric_definition_review') and r['approved_for_ingestion'] is False,'Invalid gap state')
    ticker=r['ticker']; slot=r['slot_id']; fy,q=fiscal(r['period_end'],3,'duration')
    require(slot==f'{ticker}-{fy}-{q}-QR' and r['basis']=='consolidated' and r['duration_months']==3 and r['unit']=='INR crore' and r['column_number']==1,'Unexpected reference metadata')
    path=source_path(ticker,slot);require(str(path)==r['source_path'],'Source path mismatch')
    require(file_hash(root/path)==r['source_sha256'],'Source checksum mismatch')
    with pdfplumber.open(root/path) as pdf:
        page=pdf.pages[r['pdf_page']-1]; lines=page.extract_text_lines(return_chars=False)
        header=(tcs_header if ticker=='TCS' else reliance_header)(lines,fy,int(q[1:]))
        require(header is not None,'Statement header not recognized')
        j,cols,evidence=header;require(cols[0]['period_end']==r['period_end'] and cols[0]['duration_months']==3,'Current quarter header mismatch')
        body=[l['text'] for l in lines[j+1:]]
        if ticker=='TCS':
            require(r['semantic_status']=='exact_target','Unexpected TCS semantic status')
            # Stop before attribution and comprehensive income to avoid duplicate labels.
            end=next((i for i,l in enumerate(body) if norm(l).startswith('other comprehensive income')),len(body))
            v,line=recover_tcs(body[:end],len(cols),r['metric']);detail={'raw_line':line,'comparison_columns_not_repaired':True,'checks_passed':0}
            metric=r['metric']; status='exact_target_recovered_pending_approval'
        else:
            require(ticker=='RELIANCE' and r['semantic_status']=='proposed_equivalence_pending' and r['metric']=='profit_for_period','Unexpected Reliance target')
            v,detail=recover_reliance(body,len(cols));metric=LITERAL;status='literal_metric_recovered_equivalence_pending'
    require(v==Decimal(r['source_value']),'Native recovered value disagrees with frozen visual reference')
    require(file_hash(root/path)==r['source_sha256'],'Source changed during recovery')
    record={'ticker':ticker,'slot_id':slot,'requested_metric':r['metric'],'metric':metric,'source_label':r['source_label'],'source_path':str(path),'source_sha256':r['source_sha256'],'pdf_page':r['pdf_page'],'column_number':1,'period_end':r['period_end'],'duration_months':3,'basis':'consolidated','value':str(v),'unit':'INR crore','unit_evidence':'frozen_visual_source_review_and_native_crore_header','operations_scope':'as_reported_unspecified','header_evidence':evidence,'recovery_evidence':detail,'source_reading_match':True,'status':status,'approved_for_ingestion':False,'independent_human_review':False,'review_flags':['independent_financial_validation_pending','source_identity_review_pending','operations_scope_review']+(['metric_equivalence_pending'] if ticker=='RELIANCE' else [])}
    record['recovery_id']=obj_hash(record);return record


def recover(root,refs,gaps):
    targets={key(g) for g in gaps};selected=[r for r in refs if r['candidate_value'] is None]
    require(len(targets)==len(gaps)==len(selected)==10 and {key(r) for r in selected}==targets,'Gap set differs from frozen review')
    require(all(g['status']=='missing_candidate' for g in gaps),'Unexpected ambiguous gap')
    records=[]; failures=[]
    for r in selected:
        try:records.append(recover_one(root,r))
        except Exception as exc: failures.append({'ticker':r['ticker'],'slot_id':r['slot_id'],'metric':r['metric'],'reason':str(exc)})
    return records,failures


def run(root):
    base=root/'data/processed/extraction';old=base/'core_validation_v1'
    obs,groups,_=check_register(root,base/'unified_candidates_v1');q,e,g=build_queue(obs,groups)
    require(q==load(old/'review_queue.json') and e==load(old/'private_candidate_comparison.json') and g==load(old/'coverage_gaps.json'),'Saved review queue differs from recomputed register')
    refpath=old/'tcs_reliance_visual_reference_v2.json';ref=load(refpath)
    require(ref['version']==REF_VERSION and ref['queue_sha256']==file_hash(old/'review_queue.json') and ref['gaps_sha256']==file_hash(old/'coverage_gaps.json'),'Frozen reference identity mismatch')
    refs=compare(q,e,g,ref['readings'])
    prior=base/'core_source_review_tcs_reliance_v2'/'comparison_results.json'
    require(refs==load(prior),'Prior comparison differs from recomputed result')
    records,failures=recover(root,refs,g);counts=Counter(r['status'] for r in records)
    summary={'version':VERSION,'gap_targets':len(g),'recovered_source_values':len(records),'status':dict(counts),'unresolved_extraction':len(failures),'reliance_arithmetic_checks_passed':sum(r['recovery_evidence']['checks_passed'] for r in records),'reference_sha256':file_hash(refpath),'prior_comparison_sha256':file_hash(prior),'verified_facts':0,'cloud_ingestion_allowed':False,'network_calls':0}
    out=base/'core_gap_recovery_v1';out.mkdir(parents=True,exist_ok=True)
    for name,obj in [('recovered_candidates',records),('unresolved',failures),('summary',summary)]:
        p=out/(name+'.tmp');p.write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n');p.replace(out/(name+'.json'))
    return summary


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,default=ROOT);p.add_argument('--local-use-confirmed',action='store_true');a=p.parse_args()
    if not a.local_use_confirmed:p.error('Confirm applicable source terms permit local processing')
    print(json.dumps(run(a.root.resolve()),indent=2));print('Output: data/processed/extraction/core_gap_recovery_v1')
if __name__=='__main__':main()
