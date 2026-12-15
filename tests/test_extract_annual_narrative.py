import sys
import json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from extract_annual_narrative import select_pages,choose_text,review_flags,extract_report,run
from discover_annual_pages import discover,run as discover_run
import pytest


def page(n,text='',flags=None):return {'pdf_page':n,'kind':'pdf_page','text':text,'flags':flags or []}

def hit(n,category='risk_management',toc=False):return {'pdf_page':n,'category':category,'toc_hint':toc,'score':3}


def test_select_dedup_and_context():
    assert select_pages([page(1),page(2),page(3)],[hit(1),hit(1),hit(2,'business_overview'),hit(3,'cash_flow')])=={1:{('risk_management','heading_signal')},2:{('risk_management','next_page_context'),('business_overview','heading_signal')},3:{('business_overview','next_page_context')}}


def test_toc_excluded_and_last_page():
    assert select_pages([page(1),page(2)],[hit(1,toc=True),hit(2)])=={2:{('risk_management','heading_signal')}}


def test_invalid_page():
    with pytest.raises(ValueError):select_pages([page(1)],[hit(2)])


def test_native_and_ocr_selection():
    p=page(1,'bad',['possible_encoding_problem']);r={'native':{'screen_pass':True,'text':'native'},'ocr':{'text':'ocr'}}
    assert choose_text(p,r)==('native','pdfium');r['native']['screen_pass']=False
    assert choose_text(p,r)==('ocr','ocr');assert choose_text(p,{})==('bad','pdfplumber_unrecovered')
    assert choose_text(page(1,'clean'),r)==('clean','pdfplumber')


def test_table_and_ocr_flags():
    text='Consolidated Balance Sheet\n'+'Total assets 20 19\n'*8
    f=review_flags(text,'ocr',page(1,text));assert 'mixed_or_table_heavy_page' in f and 'ocr_requires_visual_review' in f


def test_source_preservation():
    text='Risk management\n'+('The company manages operating risks and reviews its business controls regularly. '*10)
    pages=[page(1,text),page(2,'(cid:123)')];_,hits,_=discover(pages,{})
    r={'slot_id':'X','source_path':'data/raw/X.pdf','source_sha256':'abc','raw_sha256':'def'}
    a=extract_report(r,pages,{},hits);assert len(a)==2 and a[0]['text']==text and a[0]['status']=='prose_candidate_pending_review';assert a[1]['status']=='quarantined_pending_review';assert all(not x['approved_for_ingestion'] for x in a);assert a==extract_report(r,pages,{},hits)


def test_full_manifest_and_changed_source(tmp_path):
    import csv
    from audit_corpus_inventory import TICKERS,YEARS,PERIODS,expected_path
    from extract_corpus_raw import digest
    rows=[];raw=[];geo=[]
    base=tmp_path/'data/processed/extraction';rdir=base/'corpus_raw_v1';gdir=base/'pdf_rows_v1';recdir=base/'pdf_recovery_corpus_v1/with_ocr'
    for d in (rdir,gdir,recdir):d.mkdir(parents=True)
    def write(p,x):p.write_text(json.dumps(x));return p
    for ticker in TICKERS:
        for fy in YEARS:
            for period in PERIODS:
                slot=f'{ticker}-{fy}-{period}-'+('AR' if period=='FY' else 'QR')
                row={'Slot ID':slot,'Ticker':ticker,'FY':fy,'Period':period,'Document type':'Annual report' if period=='FY' else 'Quarterly results','Priority':'P0'};rows.append(row)
                if period!='FY':continue
                pdf=expected_path(tmp_path,row);pdf.parent.mkdir(parents=True);pdf.write_bytes(b'synthetic checksum fixture');sha=digest(pdf)
                rp=rdir/(slot+'.jsonl');rp.write_text('\n'.join(json.dumps(x) for x in [{'kind':'source','slot_id':slot,'sha256':sha,'version':'raw-corpus-v1'},page(1,'Risk management\n'+'Business risk review and mitigation are important. '*15)]))
                raw.append({'slot_id':slot,'format':'pdf','status':'extracted_pending_review','path':str(pdf.relative_to(tmp_path)),'sha256':sha,'output':str(rp.relative_to(tmp_path)),'output_sha256':digest(rp),'counts':{'pages':1}})
                gp=write(gdir/(slot+'.jsonl'),{'synthetic':True});geo.append({'slot_id':slot,'status':'processed_pending_review','source_sha256':sha,'raw_sha256':digest(rp),'counts':{'pages':1},'output':str(gp.relative_to(tmp_path)),'output_sha256':digest(gp)})
    with (tmp_path/'data/corpus_manifest_p0_v1.csv').open('w') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
    write(rdir/'manifest_all.json',raw);write(gdir/'manifest_annual.json',geo);write(recdir/'manifest.json',[])
    assert not discover_run(tmp_path)['errors'];s=run(tmp_path);assert s['selected_unique_pages']==15 and not s['errors'];assert s['approved_for_ingestion']==0
    out=base/'annual_narrative_v1';assert all('text' not in x for x in json.loads((out/'review_queue.json').read_text()))
    expected_path(tmp_path,rows[0]).write_bytes(b'changed');s=run(tmp_path);assert s['errors'] and s['selected_unique_pages']==0;assert json.loads((out/'narrative_candidates.json').read_text())==[]
