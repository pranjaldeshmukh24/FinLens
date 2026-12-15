import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from import_hul_browser import import_one, jobs
from openpyxl import Workbook

def test_workbook_dry_and_import(tmp_path):
    stage=tmp_path/'stage'; stage.mkdir()
    dest=tmp_path/'raw'/'file.xlsx'
    wb=Workbook(); wb.save(stage/dest.name)
    assert import_one(stage,dest,'xlsx')['status']=='ready_to_import'
    assert not dest.exists()
    assert import_one(stage,dest,'xlsx',True)['status']=='imported_readable'
    assert dest.read_bytes()==(stage/dest.name).read_bytes()
    assert import_one(stage,dest,'xlsx',True)['status']=='existing_not_overwritten'

def test_missing(tmp_path):
    assert import_one(tmp_path,tmp_path/'missing.pdf','pdf',True)['status']=='missing_staged_file'

def test_invalid(tmp_path):
    import pytest
    stage=tmp_path/'stage'; stage.mkdir()
    (stage/'bad.pdf').write_text('not pdf')
    dest=tmp_path/'raw'/'bad.pdf'
    with pytest.raises(ValueError):
        import_one(stage,dest,'pdf',True)
    assert not dest.exists()
