import sys
from pathlib import Path
from collections import Counter
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'src'))
import audit_corpus_inventory as a


def rows():
    return a.load_manifest(Path(__file__).resolve().parents[1]/'data/corpus_manifest_p0_v1.csv')


def test_manifest():
    r = rows()
    assert len(r) == 75
    assert Counter(x['Document type'] for x in r) == {'Annual report': 15, 'Quarterly results': 60}
    assert sum(x['Initial sample']=='yes' for x in r) == 10
    assert all(x['Rights review']=='Pending' for x in r)


def test_missing(tmp_path):
    _, s = a.audit(tmp_path, rows())
    assert s['local_status'] == {'missing': 75}
    assert not s['cloud_ingestion_allowed']


def test_duplicate_and_invalid(tmp_path, monkeypatch):
    r = rows()
    for row in r[:3]:
        p = a.expected_path(tmp_path, row); p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(b'fake')
    def inspect(p):
        if p.stem == r[2]['Slot ID']: raise ValueError('bad pdf')
        return 'same_hash', 1, 4
    monkeypatch.setattr(a, 'inspect_pdf', inspect)
    _, s = a.audit(tmp_path, r)
    assert s['local_status'] == {'readable_pdf': 2, 'invalid_or_unreadable': 1, 'missing': 72}
    assert s['duplicate_hash_slots'] == [x['Slot ID'] for x in r[:2]]
