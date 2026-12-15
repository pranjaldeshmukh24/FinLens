from src.reconcile_provenance import reconcile

def row(): return {'Slot ID':'TCS-2025-26-Q1-QR','local_status':'readable_pdf','sha256':'abc','Direct evidence URL':'https://example.com/candidate.pdf'}
def entry(status='downloaded_readable_pdf',sha='abc',url='https://example.com/actual.pdf'): return ('log.json',{'status':status,'sha256':sha,'url':url})
def test_match():
    r=reconcile(row(),[entry()]); assert r['provenance_status']=='download_log_hash_match'; assert r['logged_download_url'].endswith('actual.pdf'); assert r['identity_review']=='pending'
def test_existing():
    r=reconcile(row(),[entry('already_present')]); assert r['provenance_status']=='existing_file_hash_match_source_unverified'; assert not r['logged_download_url']
def test_wrong_hash(): assert reconcile(row(),[entry(sha='def')])['provenance_status']=='no_matching_log_hash'
def test_multiple_urls(): assert reconcile(row(),[entry(),entry(url='https://example.com/other.pdf')])['provenance_status']=='multiple_logged_urls_review'
def test_missing(): assert reconcile(dict(row(),local_status='missing'),[entry()])['provenance_status']=='missing'
