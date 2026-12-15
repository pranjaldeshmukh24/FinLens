import json
from contextlib import closing
import pytest
from src import build_eval_dashboard as m


def fixture():
    with closing(m.shadow.connect(':memory:',True)) as db:
        o=m.shadow.report(db)
    rows=[dict(group='reserved_automatic_proxy',label=label,model_verdict='pass',combined_verdict='pass',structural_error=None,judge_latency_ms=10) for label in ('pass','fail')]
    return dict(generated_at='2026-12-14T00:00:00+00:00',approved_records=15,online=o,judge=m.judge.summarize(rows),online_snapshot_changed_since_judge=False,reserved=dict(cases=2,passed=1,answerable_cases=1,answerable_passed=1,nonanswer_cases=1,nonanswer_passed=0,unexpected_answers=1,near_miss_cases=1,near_miss_rejected=0,by_category={'<script>':dict(cases=2,passed=1)}))


def test_render():
    h=m.render(fixture())
    assert 'Release blocked' in h and '1/1 (100.0%)' in h and 'N/A (0 cases)' in h
    assert '&lt;script&gt;' in h and '<script>' not in h and 'https://' not in h
    assert 'Content-Security-Policy' in h and 'Current event/review snapshot matches' in h


def test_stale_snapshot():
    d=fixture(); d['online_snapshot_changed_since_judge']=True
    assert 'Judge metrics are historical, not refreshed' in m.render(d)


def test_report_saved_without_overwriting(tmp_path,monkeypatch):
    monkeypatch.setattr(m,'collect',lambda root:fixture())
    a=m.run(tmp_path); b=m.run(tmp_path)
    assert a['dashboard']!=b['dashboard'] and a['model_calls']==0
    from pathlib import Path
    assert Path(a['dashboard']).is_file() and Path(b['dashboard']).is_file()
    assert json.loads(Path(a['summary']).read_text())['approved_records']==15


def test_tampered_snapshot_stops(tmp_path):
    p=tmp_path/m.judge.OUT; p.mkdir(parents=True)
    for name in m.FROZEN: (p/name).write_text('[]')
    with pytest.raises(ValueError,match='Judge snapshot changed'): m.verify_judge(tmp_path)
