import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from discover_annual_pages import classify, discover, index, recovery_pages
import pytest

def test_income():
    h=classify('Consolidated Statement of Profit and Loss\nRevenue from operations 100 90\nTotal income 110 99\nProfit for the year 20 18')
    assert h[0]['category']=='income_statement' and h[0]['basis_hint']=='consolidated_candidate' and h[0]['score']>=8

def test_toc():
    q,_,_=discover([{'pdf_page':1,'kind':'pdf_page','text':'Table of contents\nConsolidated Balance Sheet ..... 200'}],{})
    assert not q['balance_sheet']

def test_unknown_basis():
    assert classify('Balance Sheet\nTotal assets 20 19')[0]['basis_hint']=='unknown_or_mixed'

def test_mixed_basis():
    assert classify('Standalone and consolidated balance sheet')[0]['basis_hint']=='unknown_or_mixed'

def test_recovery():
    q,h,f=discover([{'pdf_page':1,'kind':'pdf_page','text':'','flags':['possible_encoding_problem']}],{1:{'native':{'screen_pass':True,'text':'Consolidated Cash Flow Statement\nOperating activities 100 90'}}})
    assert q['cash_flow'][0]['text_method']=='pdfium' and f[0]['recovery_available']

def test_ocr_candidate():
    q,_,_=discover([{'pdf_page':1,'kind':'pdf_page','text':''}],{1:{'ocr':{'text':'Management discussion and analysis'}}})
    assert q['management_discussion'][0]['text_method']=='ocr'

def test_duplicates():
    with pytest.raises(ValueError):index([{'slot_id':'a'},{'slot_id':'a'}])

def test_bad_recovery(tmp_path):
    with pytest.raises(ValueError):recovery_pages(tmp_path,{'version':'wrong'},{'sha256':'a'},tmp_path,{'output_sha256':'b'},1)

def test_bound_manifest_integration(tmp_path):
    import csv,json
    from audit_corpus_inventory import TICKERS,YEARS,PERIODS,expected_path
    from extract_corpus_raw import digest
    from discover_annual_pages import run
    rows=[];raw=[];geo=[]
    base=tmp_path/'data/processed/extraction'
    rdir=base/'corpus_raw_v1';gdir=base/'pdf_rows_v1';recdir=base/'pdf_recovery_corpus_v1/with_ocr'
    for d in (rdir,gdir,recdir):d.mkdir(parents=True)
    def write(p,x):p.write_text(json.dumps(x));return p
    for ticker in TICKERS:
        for fy in YEARS:
            for period in PERIODS:
                slot=f'{ticker}-{fy}-{period}-'+('AR' if period=='FY' else 'QR')
                row={'Slot ID':slot,'Ticker':ticker,'FY':fy,'Period':period,'Document type':'Annual report' if period=='FY' else 'Quarterly results','Priority':'P0'};rows.append(row)
                if period!='FY':continue
                pdf=expected_path(tmp_path,row);pdf.parent.mkdir(parents=True);pdf.write_bytes(b'synthetic checksum fixture, not a PDF');sha=digest(pdf)
                rp=rdir/(slot+'.jsonl');rp.write_text('\n'.join(json.dumps(x) for x in [{'kind':'source','slot_id':slot,'sha256':sha,'version':'raw-corpus-v1'},{'kind':'pdf_page','pdf_page':1,'text':'Consolidated Balance Sheet\nTotal assets 20 19','flags':[]}]))
                raw.append({'slot_id':slot,'format':'pdf','status':'extracted_pending_review','path':str(pdf.relative_to(tmp_path)),'sha256':sha,'output':str(rp.relative_to(tmp_path)),'output_sha256':digest(rp),'counts':{'pages':1}})
                gp=write(gdir/(slot+'.jsonl'),{'synthetic':True});geo.append({'slot_id':slot,'status':'processed_pending_review','source_sha256':sha,'raw_sha256':digest(rp),'counts':{'pages':1},'output':str(gp.relative_to(tmp_path)),'output_sha256':digest(gp)})
    with (tmp_path/'data/corpus_manifest_p0_v1.csv').open('w') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
    write(rdir/'manifest_all.json',raw);write(gdir/'manifest_annual.json',geo);write(recdir/'manifest.json',[])
    s=run(tmp_path);assert s['screened_documents']==15 and s['pages_screened']==15 and not s['errors'];assert s['documents_with_candidate_by_category']['balance_sheet']==15 and s['verified_facts']==0
    # Changing a source must quarantine the affected document.
    expected_path(tmp_path,rows[0]).write_bytes(b'changed')
    s=run(tmp_path);assert s['screened_documents']==14 and len(s['errors'])==1
