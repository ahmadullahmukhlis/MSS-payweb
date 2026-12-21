from pyweb import ai_embedding_inventory_digest as m
import pytest
rows=[{'id':'a','text':'A','vector':[1,2]},{'id':'b','text':'B','vector':[2,3]}]
p={'dimension':2}

def test_embedding_ids():
    assert m.embedding_ids(rows,**p)==('a','b')

def test_embedding_count():
    assert m.embedding_count(rows,**p)==2

def test_embedding_text_sizes():
    assert m.embedding_text_sizes(rows,**p)=={'a':1,'b':1}

def test_embedding_require_ids():
    assert m.embedding_require_ids(rows,['a'],**p)==('a','b')

def test_embedding_manifest_counts():
    assert m.embedding_manifest_counts(rows,rows[:1],**p)['removed']==1

def test_embedding_require_unchanged():
    assert m.embedding_require_unchanged(rows,rows[::-1],**p)==('a','b')

def test_embedding_validate_manifest():
    assert m.embedding_validate_manifest(m.embedding_inventory_manifest(rows,**p))==m.embedding_inventory_manifest(rows,**p)

def test_embedding_manifest_parse():
    assert m.embedding_manifest_parse(m.embedding_manifest_json(rows,**p))==m.embedding_inventory_manifest(rows,**p)

def test_embedding_manifest_diff():
    assert m.embedding_manifest_diff(m.embedding_inventory_manifest(rows,**p),m.embedding_inventory_manifest(rows[:1],**p))['removed']==('b',)

def test_embedding_manifest_gate():
    assert m.embedding_manifest_gate(rows,m.embedding_manifest_json(rows,**p),**p)['count']==2
