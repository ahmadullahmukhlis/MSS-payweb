from pyweb import ai_vector_record_pagination as m
import pytest
p={'items':[{'id':'a','characters':3},{'id':'b','characters':5}],'next_cursor':'b'}
q={'items':[{'id':'c','characters':2}],'next_cursor':None}

def test_page_first_id():
    assert m.page_first_id(p)=='a'

def test_page_last_id():
    assert m.page_last_id(p)=='b'

def test_page_is_complete():
    assert m.page_is_complete(q)

def test_page_character_bounds():
    assert m.page_character_bounds(p)==(3,5)

def test_page_character_average():
    assert m.page_character_average(p)==4

def test_page_select_ids():
    assert m.page_select_ids(p,['b'])==({'id':'b','characters':5},)

def test_page_require_character_budget():
    assert m.page_require_character_budget(p,8)==p

def test_page_merge_metadata():
    assert m.page_merge_metadata([p,q])['next_cursor'] is None

def test_page_inventory_report():
    assert m.page_inventory_report([p,q])=={'count':3,'characters':10,'complete':True}

def test_page_require_complete_inventory():
    assert len(m.page_require_complete_inventory([p,q]))==3
