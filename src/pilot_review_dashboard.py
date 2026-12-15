"""Local-only pilot review dashboard. Decisions are self-review, not approval."""
import argparse
import fcntl
import json
import os
import tempfile
from pathlib import Path

try:
    from . import review_pilot_evidence as pilot
except ImportError:
    import review_pilot_evidence as pilot

prep = pilot.prep
OUTPUT = prep.OUTPUT / 'dashboard_review_v1'
VERSION = 'mvp-dashboard-review-v1'


def atomic_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(dir=path.parent, prefix='.review-')
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            json.dump(obj, f, ensure_ascii=False, indent=2, allow_nan=False)
            f.write('\n')
            f.flush()
            os.fsync(f.fileno())
        os.replace(temp, path)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)


def read_state(root, packet):
    path = root / OUTPUT / 'review_state.json'
    expected = prep.canonical_hash(packet)
    if not path.exists():
        return {'version': VERSION, 'packet_sha256': expected, 'decisions': []}
    state = prep.read_json(path)
    prep.require(state['version'] == VERSION and state['packet_sha256'] == expected,
                 'Saved review does not match this pilot packet.')
    rows = {r['metadata']['evidence_id']: r for r in packet}
    seen = set()
    for d in state['decisions']:
        key = d['evidence_id']
        prep.require(key in rows and key not in seen, 'Unknown or duplicate saved decision.')
        seen.add(key)
        row = rows[key]
        prep.require(d['candidate_sha256'] == row['candidate_sha256'] and
                     all(d[k] == row['metadata'][k] for k in ('source_sha256','ticker','evidence_type')),
                     'Saved decision does not match evidence.')
        prep.require(d['decision'] in ('source_match_reported','held_by_reviewer','skipped') and
                     all(d.get(k) is False for k in prep.FLAGS), 'Invalid saved decision or permission.')
        prep.require(d.get('reviewer_type') == 'project_owner_self_review' and
                     d.get('review_method') == VERSION, 'Unexpected reviewer or method.')
        prep.require(d['decision'] != 'source_match_reported' or d.get('source_checked_confirmation') is True,
                     'Pass missing explicit confirmation.')
        prep.require(d['decision'] != 'held_by_reviewer' or bool(d['reviewer_note'].strip()), 'Hold missing reason.')
    return state


def summary(state, total):
    result = pilot.summarize(state['decisions'])
    result.update(version='mvp-dashboard-review-summary-v1', pilot_records=total,
                  decisions_recorded=len(state['decisions']), pending=total-len(state['decisions']),
                  review_complete=len(state['decisions']) == total,
                  packet_sha256=state['packet_sha256'], review_method=VERSION,
                  independent_human_review=False, legacy_cli_run_excluded=True)
    return result


def source_file(root, row):
    m = row['metadata']
    path = (root / m['source_path']).resolve()
    prep.require(not Path(m['source_path']).is_absolute() and path.is_relative_to((root/'data/raw').resolve()), 'Invalid source path.')
    prep.require(path.is_file() and prep.file_hash(path) == m['source_sha256'], 'Source is missing or changed.')
    return path


def save_decision(root, packet, row, choice, note, confirmed=False):
    prep.require(choice != 'p' or confirmed is True, 'Confirm the original source was checked before passing.')
    row_id = row['metadata']['evidence_id']
    prep.require(any(r == row for r in packet), 'Record not in pilot packet.')
    source_file(root, row)
    out = root / OUTPUT
    out.mkdir(parents=True, exist_ok=True)
    with (out / '.review.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        state = read_state(root, packet)
        prep.require(not any(d['evidence_id'] == row_id for d in state['decisions']), 'Decision already recorded. Reload the dashboard.')
        decision = pilot.make_decision(row, choice, note.strip())
        decision.update(review_method=VERSION, source_checked_confirmation=(choice == 'p' and confirmed is True))
        state['decisions'].append(decision)
        atomic_json(out/'review_state.json', state)
        atomic_json(out/'summary.json', summary(state, len(packet)))
    return state


def pdf_image(path, page_number):
    import fitz
    with fitz.open(str(path)) as doc:
        prep.require(isinstance(page_number, int) and 1 <= page_number <= len(doc), 'PDF page outside source document.')
        page = doc[page_number - 1]
        return page.get_pixmap(matrix=fitz.Matrix(1.7, 1.7), alpha=False).tobytes('png')


def sheet_context(path, locator):
    from openpyxl import load_workbook
    from openpyxl.utils.cell import coordinate_from_string, column_index_from_string, get_column_letter
    book = load_workbook(path, read_only=True, data_only=True)
    try:
        ws = book[locator['sheet']]
        coords = [coordinate_from_string(locator[k]) for k in ('value_cell','label_cell')]
        cols = min(ws.max_column or 20, max(12, *(column_index_from_string(c)+2 for c,_ in coords)))
        target_rows = [r for _,r in coords]
        def read_rows(first,last):
            return [dict(zip(['Row'] + [get_column_letter(i) for i in range(1,cols+1)],
                             [n] + [str(v) if v is not None else '' for v in values]))
                    for n,values in enumerate(ws.iter_rows(min_row=first,max_row=last,max_col=cols,values_only=True), first)]
        return {'header':read_rows(1,min(16,ws.max_row or 16)),
                'target':read_rows(max(1,min(target_rows)-3), max(target_rows)+3),
                'cells':{locator[k]: ws[locator[k]].value for k in ('value_cell','label_cell')}}
    finally:
        book.close()


def run_dashboard(root):
    import streamlit as st
    st.set_page_config(page_title='FinLens | Evidence review', layout='wide')
    st.title('FinLens — Pilot evidence review')
    st.caption('Step 30B.2.1 / 30B.2.2 · Local self-review · No retrieval or ingestion approval')
    st.info('The previous terminal run was a functional test. This review starts independently; only pass after comparing the actual source.')
    try:
        if 'pilot_packet' not in st.session_state:
            with st.spinner('Checking packet and original source hashes...'):
                st.session_state.pilot_packet = pilot.load_packet(root)
        packet = st.session_state.pilot_packet
        state = read_state(root, packet)
    except (ValueError, KeyError, TypeError, OSError) as exc:
        st.error(f'Stopped: {exc}')
        return
    result = summary(state, len(packet))
    done = {d['evidence_id']:d for d in state['decisions']}
    st.progress(len(done)/len(packet), text=f'{len(done)} of {len(packet)} records reviewed')
    for col, label, key in zip(st.columns(4), ['Source matches','Held','Skipped','Pending'],
                               ['source_match_reported','held_by_reviewer','skipped','pending']):
        col.metric(label, result[key])
    pending = [i for i,r in enumerate(packet) if r['metadata']['evidence_id'] not in done]
    if not pending:
        st.success('Pilot decisions complete. No evidence is approved yet.')
        atomic_json(root/OUTPUT/'summary.json', result)
        st.code(str(root/OUTPUT/'summary.json'), language=None)
        st.json(result)
        return
    def label(i):
        m = packet[i]['metadata']
        return f"{i+1}/{len(packet)} — {m['ticker']} | {m['evidence_type']} | {m.get('metric',m.get('topic',''))}"
    idx = st.selectbox('Pending record', pending, format_func=label, key='pending_'+str(len(done)))
    row = packet[idx]
    m,c = row['metadata'],row['candidate']
    src = c.get('source_record',{})
    st.subheader(label(idx))
    left,right = st.columns(2)
    rendered = False
    with left:
        st.markdown('**Original source**')
        st.text(m['source_path'])
        loc = m['locator']
        st.json(loc, expanded=True)
        try:
            path = source_file(root,row)
            if loc['format'] == 'pdf':
                st.image(pdf_image(path,loc['pdf_page']), caption=f"PDF page {loc['pdf_page']} (physical, 1-based)", use_container_width=True)
                rendered = True
            elif loc['format'] == 'xlsx':
                context = sheet_context(path,loc)
                st.caption('Original workbook cells (cached values, if formulas). Blank values are not inferred.')
                st.json({k:str(v) if v is not None else None for k,v in context['cells'].items()})
                st.write('Header rows')
                st.dataframe(context['header'],hide_index=True)
                st.write('Target rows and surrounding context')
                st.dataframe(context['target'],hide_index=True)
                rendered = all(v is not None and str(v).strip() for v in context['cells'].values())
                if not rendered: st.warning('Target cells missing or blank; pass disabled.')
            else:
                st.warning('Unsupported source format; pass disabled.')
        except Exception as exc:
            st.error(f'Source could not be displayed: {exc}')
    with right:
        st.markdown('**Extracted evidence**')
        if m['evidence_type']=='narrative':
            passage = src.get('text') or c.get('text')
            st.write({'Company':m['ticker'],'Financial year':c.get('financial_year'), 'Basis':c.get('basis'), 'Topic':c.get('topic')})
            st.text_area('Extracted passage', value=passage or '', height=300, disabled=True, key='passage_'+str(idx))
            if not isinstance(passage,str) or not passage.strip():
                rendered = False
                st.warning('Extracted passage missing; pass disabled.')
            st.caption('Compare exact passage and surrounding context, company, year and basis. This is attributed company commentary only.')
        else:
            sr = src.get('source_review') or {}
            st.metric('Normalized value', f"{c.get('value')} {c.get('unit')}")
            details = {'Source label or row':src.get('source_label',src.get('source_text_line',c.get('literal_metric'))),
                       'Original value':src.get('original_value',sr.get('original_value',src.get('value'))),
                       'Original unit':src.get('original_unit',sr.get('original_unit',src.get('unit'))),
                       'Metric':c.get('metric'),'Period end':c.get('period_end'),'Duration months':c.get('duration_months'),
                       'Basis':c.get('basis'),'Scope':c.get('operations_scope'),'Reporting version':c.get('reporting_version')}
            st.json(details)
            st.caption('Check label, value, unit, period/duration, basis, scope and reporting version. Zero duration is a balance-sheet snapshot.')
        with st.expander('Full candidate metadata (local)'):
            st.json(c)
        with st.form('decision_'+str(idx)):
            choice = st.radio('Decision', ['p','h','s'], index=None, format_func=lambda x:{'p':'Pass — source matches','h':'Hold — discrepancy','s':'Skip — unable to verify'}[x])
            confirmed = st.checkbox('I personally checked the original source and the extracted evidence matches all applicable fields.')
            note = st.text_area('Reason (required for Hold; optional otherwise)')
            submitted = st.form_submit_button('Save decision & continue')
        if submitted:
            try:
                prep.require(choice in ('p','h','s'), 'Select a decision.')
                prep.require(choice != 'p' or rendered, 'Pass requires a readable source and candidate.')
                save_decision(root,packet,row,choice,note,confirmed)
                st.rerun()
            except (ValueError,KeyError,TypeError,OSError) as exc:
                st.error(str(exc))
    st.caption('Decisions are saved after each submission. Reopen to resume. Saved decisions cannot be edited in this version; if a decision was entered accidentally, do not use it as approval.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--local-use-confirmed',action='store_true')
    args = parser.parse_args()
    if not args.local_use_confirmed:
        parser.error('Local use confirmation is required.')
    run_dashboard(Path.cwd().resolve())
