"""Build a bounded private narrative quality review packet. No evidence approval."""
import argparse
import hashlib
import json
import tempfile
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

from prepare_annual_statement_packet import (
    TICKERS, YEARS, expected_source, sha256, render_signature, pdfium
)

VERSION = "annual-narrative-review-packet-v1"
CLEAN = "prose_candidate_pending_review"
QUARANTINE = "quarantined_pending_review"
CATS = {"management_discussion", "business_overview", "risk_management",
        "financial_notes", "segment_information"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def verify_inputs(queue, candidates, summary):
    expected = {f"{t}-{y}-FY-AR" for t in TICKERS for y in YEARS}
    require(summary["version"] == "annual-narrative-v1" and not summary["errors"],
            "Narrative extraction incomplete")
    reports = {r["slot_id"]: r for r in summary["reports"]}
    require(len(summary["reports"]) == len(reports) == 15 and set(reports) == expected
            and summary["reports_processed"] == 15, "Annual report coverage mismatch")
    require(len(queue) == len(candidates) == summary["selected_unique_pages"],
            "Candidate count mismatch")
    require(len({x["candidate_id"] for x in queue}) == len(queue)
            and len({(x["slot_id"], x["pdf_page"]) for x in queue}) == len(queue),
            "Duplicate metadata")
    full = {x["candidate_id"]: x for x in candidates}
    require(len(full) == len(queue) and set(full) == {x["candidate_id"] for x in queue},
            "Candidate ID coverage mismatch")
    by_slot = defaultdict(list)
    for r in queue:
        slot = r["slot_id"]
        report = reports[slot]
        require(r["version"] == "annual-narrative-v1"
                and r["source_sha256"] == report["source_sha256"]
                and Path(r["source_path"]) == expected_source(slot)
                and type(r["pdf_page"]) is int and 1 <= r["pdf_page"] <= report["pages"],
                "Source metadata mismatch")
        c = full[r["candidate_id"]]
        require({k:v for k,v in c.items() if k != "text"} == r,
                "Text candidate metadata mismatch")
        text = c["text"]
        text_hash = hashlib.sha256(text.encode("utf-8")).hexdigest()
        key = f'annual-narrative-v1|{slot}|{r["source_sha256"]}|{r["pdf_page"]}|{r["text_method"]}|{text_hash}'
        require(text_hash == r["text_sha256"] and len(text) == r["characters"]
                and hashlib.sha256(key.encode()).hexdigest() == r["candidate_id"],
                "Candidate text checksum mismatch")
        require(r["approved_for_ingestion"] is False and r["verified_facts"] == 0,
                "Unexpected approval")
        require(bool(r["category_hints"]) and set(r["category_hints"]) <= CATS,
                "Invalid category hints")
        require(r["status"] == (QUARANTINE if r["review_flags"] else CLEAN),
                "Status/flag mismatch")
        by_slot[slot].append(r)
    require(set(by_slot) == expected, "Missing narrative report")
    require(dict(Counter(r["status"] for r in queue)) == summary["statuses"],
            "Overall status count mismatch")
    for slot, rows in by_slot.items():
        require(len(rows) == reports[slot]["selected_pages"]
                and dict(Counter(r["status"] for r in rows)) == reports[slot]["statuses"],
                "Report count mismatch")
    return reports, by_slot, full


def select(rows):
    """Purposive audit, not a random accuracy sample. Max 3 clean + 1 flagged."""
    clean = [r for r in rows if r["status"] == CLEAN]
    flagged = [r for r in rows if r["status"] == QUARANTINE]
    frequencies = Counter(k for r in clean for k in r["category_hints"])
    covered, selected = set(), []
    def heading(r):
        return any(x["reason"] == "heading_signal" for x in r["selection_reasons"])
    for _ in range(min(3, len(clean))):
        def rank(r):
            new = set(r["category_hints"]) - covered
            return (-len(new), min((frequencies[k] for k in new), default=99999),
                    not heading(r), r["characters"] < 500, r["pdf_page"])
        r = min(clean, key=rank)
        clean.remove(r)
        selected.append((r, "unflagged_diversity_sample"))
        covered.update(r["category_hints"])
    if flagged:
        r = min(flagged, key=lambda x: (
            "recovered_native_requires_review" not in x["review_flags"],
            "mixed_or_table_heavy_page" not in x["review_flags"],
            not heading(x), -x["characters"], x["pdf_page"]))
        selected.append((r, "quarantine_diagnostic_sample"))
    return sorted(selected, key=lambda pair: pair[0]["pdf_page"])


def export_report(root, report, selected, target):
    slot = report["slot_id"]
    source = root / expected_source(slot)
    require(source.resolve().is_relative_to(root.resolve()), "Source outside project")
    require(sha256(source) == report["source_sha256"], f"{slot}: source checksum mismatch")
    original, subset = pdfium.PdfDocument(source), pdfium.PdfDocument.new()
    try:
        require(len(original) == report["pages"], "Original page count mismatch")
        subset.import_pages(original, pages=[r["pdf_page"]-1 for r,_ in selected])
        subset.save(target)
        checked = pdfium.PdfDocument(target)
        try:
            require(len(checked) == len(selected), "Packet page count mismatch")
            for i,(r,_) in enumerate(selected):
                a,b = original[r["pdf_page"]-1],checked[i]
                try:
                    require(render_signature(a)==render_signature(b), "Packet render mismatch")
                finally:
                    a.close(); b.close()
        finally:
            checked.close()
    finally:
        subset.close(); original.close()
    require(sha256(source) == report["source_sha256"], "Source changed during review")
    return {"slot_id":slot,"source_path":expected_source(slot).as_posix(),
            "source_sha256":report["source_sha256"],"packet_file":target.name,
            "packet_sha256":sha256(target),"render_checks_passed":len(selected),
            "page_map":[{"packet_page":i+1,"original_pdf_page":r["pdf_page"],
                         "candidate_id":r["candidate_id"],"sample_reason":reason,
                         "category_hints":r["category_hints"],"status":r["status"]}
                        for i,(r,reason) in enumerate(selected)]}


def build(root):
    base = root/"data/processed/extraction/annual_narrative_v1"
    files = [base/n for n in ("review_queue.json","narrative_candidates.json","summary.json")]
    hashes = {f.name:sha256(f) for f in files}
    queue,candidates,summary = [json.loads(f.read_text(encoding="utf-8")) for f in files]
    reports,by_slot,full = verify_inputs(queue,candidates,summary)
    out = root/"data/processed/extraction/annual_narrative_review_v1"
    out.mkdir(parents=True,exist_ok=True)
    name = "FinLens_Narrative_Review.zip"
    with tempfile.TemporaryDirectory(dir=out) as d:
        d=Path(d); entries=[]; text=[]; sample=[]
        for slot in sorted(reports):
            selected=select(by_slot[slot])
            require(bool(selected), "No sample for report")
            entries.append(export_report(root,reports[slot],selected,d/(slot+"_narrative_review.pdf")))
            for r,reason in selected:
                text.append(full[r["candidate_id"]])
                sample.append((r,reason))
            print(slot,len(selected),"pages checked",flush=True)
        require(all(sha256(f)==hashes[f.name] for f in files),"Narrative inputs changed")
        manifest={"version":VERSION,"input_hashes":hashes,"reports":entries,
                  "source_documents":len(entries),"sample_pages":len(sample),
                  "sample_by_status":dict(Counter(r["status"] for r,_ in sample)),
                  "sample_by_category":dict(Counter(k for r,_ in sample for k in r["category_hints"])),
                  "candidate_population":len(queue),"sampling":"purposive: max 3 unflagged + 1 flagged per report",
                  "verified_facts":0,"approved_for_ingestion":0,"cloud_ingestion_allowed":False,"network_calls":0}
        (d/"selected_text.json").write_text(json.dumps(text,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        manifest["selected_text_sha256"]=sha256(d/"selected_text.json")
        (d/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
        with zipfile.ZipFile(d/name,"w",compression=zipfile.ZIP_DEFLATED) as z:
            for f in sorted(d.iterdir()):
                if f.suffix in (".pdf",".json"):
                    z.write(f,f.name)
        (d/name).replace(out/name)
    print(json.dumps({k:v for k,v in manifest.items() if k!="reports"},indent=2))
    print("Output:",out/name)
    return manifest


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local-use-confirmed",action="store_true")
    args=parser.parse_args()
    if not args.local_use_confirmed:
        parser.error("Confirm applicable terms permit local review")
    build(Path.cwd())

if __name__=="__main__":
    main()
