import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from recover_pdf_corpus import strict_integer, merge_readings, select_pages, KNOWN_MISS, cache_valid, summarize_page
from collections import Counter
from extract_corpus_raw import digest


def test_integer_parser_does_not_repair():
    assert strict_integer(['1,234','|']) == 1234
    for tokens in (['1.234'],['1,234]'],['1','234'],['-123'],['(123)'],[]):
        assert strict_integer(tokens) is None


def test_merge_fallback_both_directions():
    assert merge_readings(['1,234'],[]) == {'value':1234,'decision':'whole_page_only'}
    assert merge_readings(['1234]'],['1,234']) == {'value':1234,'decision':'cropped_only'}


def test_merge_conflicting_values_abstain():
    assert merge_readings(['1234'],['1235'])['value'] is None
    assert merge_readings(['1234'],['1,234'])['decision']=='both_agree'
    assert merge_readings(['1.234'],[])['value'] is None


def test_select_only_flagged_plus_known_miss():
    slot,num=KNOWN_MISS
    selection=select_pages({'A':{1:'encoding_review',2:'low_text_review',3:'extract_geometry',4:'not_selected_by_screening'},slot:{num:'not_selected_by_screening'}})
    assert selection=={'A':{1:'encoding_review',2:'low_text_review'},slot:{num:'known_screening_miss_review'}}
    assert select_pages({slot:{num:'extract_geometry'}})=={}


def test_cache_requires_matching_hash_and_success(tmp_path):
    target=tmp_path/'a.jsonl';target.write_text('a')
    keys={'version':'v','source_sha256':'abc'}
    meta={**keys,'status':'processed_pending_review','output_sha256':digest(target)}
    assert cache_valid(meta,keys,target)
    assert not cache_valid(dict(meta,status='partial_pending_review'),keys,target)
    target.write_text('b');assert not cache_valid(meta,keys,target)


def test_counts_include_missing_ocr_and_errors():
    c=Counter()
    summarize_page({'route':'low_text_review','native':{'screen_pass':False},'ocr_needed':True,'ocr':None},c)
    summarize_page({'route':'encoding_review','page_error':'bad'},c)
    assert c['pages']==2 and c['ocr_not_run']==1 and c['page_errors']==1
