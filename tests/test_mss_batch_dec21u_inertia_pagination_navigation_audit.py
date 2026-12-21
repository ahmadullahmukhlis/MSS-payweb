from pyweb import inertia_pagination_prop_contract as m
import pytest
rows=[{'id':1},{'id':2},{'id':3}]
p=m.page_from_sequence(rows,page=1,per_page=2)
q=m.page_from_sequence(rows,page=2,per_page=2)

def test_page_item_count():
    assert m.page_item_count(p)==2

def test_page_expected_count():
    assert m.page_expected_count(q)==1

def test_page_missing_count():
    assert m.page_missing_count(p)==0

def test_page_remaining_items():
    assert m.page_remaining_items(p)==1

def test_page_is_last():
    assert m.page_is_last(q)

def test_page_is_empty():
    assert not m.page_is_empty(p)

def test_page_first_item():
    assert m.page_first_item(p)=={'id':1}

def test_page_last_item():
    assert m.page_last_item(p)=={'id':2}

def test_page_identity_report():
    assert m.page_identity_report(p,'id')=={'count':2,'first':1,'last':2}

def test_page_merge_sequence():
    assert m.page_merge_sequence([p,q],key='id')==rows
