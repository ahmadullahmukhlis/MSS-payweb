from pyweb import inertia_pagination_prop_contract as m
import pytest
items=[{'id':1},{'id':2},{'id':3}]
pages=[m.page_from_sequence(items,page=1,per_page=2),m.page_from_sequence(items,page=2,per_page=2)]

def test_page_sequence_report():
    assert m.page_sequence_report(pages,key='id')['complete']

def test_page_sequence_require_complete():
    assert m.page_sequence_require_complete(pages,key='id')==items

def test_page_sequence_checkpoint():
    assert m.page_sequence_checkpoint(pages,key='id')['identities']==(1,2,3)

def test_page_sequence_verify():
    assert m.page_sequence_verify(pages,m.page_sequence_checkpoint(pages,key='id'),key='id')['total']==3

def test_page_sequence_continue():
    assert m.page_sequence_continue(pages[:1],pages[1],key='id')['complete']

def test_page_sequence_changes():
    assert m.page_sequence_changes(pages,pages,key='id')['changed']==()

def test_page_authorized_projection():
    assert m.page_authorized_projection(pages[0],['id'],actor=1,authorize=lambda *v:True)['data']==items[:2]

def test_page_sequence_project():
    assert m.page_sequence_project(pages,['id'],key='id')==tuple(pages)

def test_page_sequence_fetch():
    assert m.page_sequence_fetch(lambda i:pages[i-1],key='id')['complete']

def test_page_sequence_require_total():
    assert m.page_sequence_require_total(pages,3,key='id')['total']==3

