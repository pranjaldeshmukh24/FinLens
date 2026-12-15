import sys
import hashlib
from pathlib import Path
from copy import deepcopy
from collections import Counter
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
import prepare_narrative_review as m

def fixture():
    queue=[]; full=[]; reports=[]
    for t in m.TICKERS:
        for y in m.YEARS:
            slot=f"{t}-{y}-FY-AR"
            h="a"*64; text="Sample narrative text. "*50
            th=hashlib.sha256(text.encode()).hexdigest()
            for page in (1,2):
                method="pdfplumber"
                key=f"annual-narrative-v1|{slot}|{h}|{page}|{method}|{th}"
                r={"version":"annual-narrative-v1","candidate_id":hashlib.sha256(key.encode()).hexdigest(),
                   "slot_id":slot,"source_path":m.expected_source(slot).as_posix(),"source_sha256":h,
                   "pdf_page":page,"text_method":method,"text_sha256":th,
                   "category_hints":["risk_management"],"selection_reasons":[{"reason":"heading_signal"}],
                   "review_flags":[] if page==1 else ["mixed_or_table_heavy_page"],
                   "status":m.CLEAN if page==1 else m.QUARANTINE,"characters":len(text),
                   "approved_for_ingestion":False,"verified_facts":0}
                queue.append(r);full.append(dict(r,text=text))
            reports.append({"slot_id":slot,"source_sha256":h,"pages":3,"selected_pages":2,
                            "statuses":{m.CLEAN:1,m.QUARANTINE:1}})
    summary={"version":"annual-narrative-v1","errors":[],"reports":reports,
             "reports_processed":15,"selected_unique_pages":30,"statuses":{m.CLEAN:15,m.QUARANTINE:15}}
    return queue,full,summary

def test_full_inputs():
    q,c,s=fixture()
    assert len(m.verify_inputs(q,c,s)[0])==15

def test_changed_text():
    q,c,s=fixture(); c[0]["text"]="wrong"
    with pytest.raises(ValueError,match="text checksum"): m.verify_inputs(q,c,s)

def test_duplicate():
    q,c,s=fixture(); q[1]=q[0]
    with pytest.raises(ValueError,match="Duplicate"):m.verify_inputs(q,c,s)

def test_approval_rejected():
    q,c,s=fixture();q[0]["approved_for_ingestion"]=True;c[0]["approved_for_ingestion"]=True
    with pytest.raises(ValueError,match="approval"):m.verify_inputs(q,c,s)

def test_sample_limits_and_diversity():
    q,_,_=fixture()
    rows=[]
    for i,k in enumerate(["risk_management","risk_management","business_overview","management_discussion","financial_notes"]):
        rows.append(dict(q[0],pdf_page=i+1,category_hints=[k]))
    rows.append(dict(q[1],pdf_page=6))
    result=m.select(rows)
    assert len(result)==4
    assert len({k for r,_ in result if r["status"]==m.CLEAN for k in r["category_hints"]})==3
    assert sum(r["status"]==m.QUARANTINE for r,_ in result)==1

def test_recovery_priority():
    q,_,_=fixture()
    r=dict(q[1],pdf_page=3,review_flags=["recovered_native_requires_review"])
    assert [x["pdf_page"] for x,_ in m.select([q[0],q[1],r])]==[1,3]

def test_export_and_hash_failure(tmp_path):
    q,c,s=fixture(); report=s["reports"][0]
    path=tmp_path/m.expected_source(report["slot_id"]);path.parent.mkdir(parents=True)
    d=m.pdfium.PdfDocument.new()
    for _ in range(3): d.new_page(100,100).close()
    d.save(path);d.close()
    report["source_sha256"]=m.sha256(path)
    selected=m.select(q[:2])
    result=m.export_report(tmp_path,report,selected,tmp_path/"subset.pdf")
    assert result["render_checks_passed"]==2
    assert [x["original_pdf_page"] for x in result["page_map"]]==[1,2]
    report["source_sha256"]="wrong"
    with pytest.raises(ValueError,match="checksum"):m.export_report(tmp_path,report,selected,tmp_path/"bad.pdf")
