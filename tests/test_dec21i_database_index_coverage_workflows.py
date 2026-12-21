from sqlalchemy import create_engine,text
from types import SimpleNamespace
def make_db():
    engine=create_engine('sqlite://')
    with engine.begin() as c:
        c.execute(text('CREATE TABLE items (a INTEGER,b INTEGER)'));c.execute(text('CREATE INDEX ix_ab ON items (a,b)'))
    return SimpleNamespace(engine=engine)
from pyweb.database_index_prefix_coverage import index_prefixes, index_prefix_map, index_prefix_matches, index_prefix_missing, index_prefix_redundancy_candidates, index_coverage_ratio, require_index_coverage, index_coverage_batch, index_coverage_gate, index_coverage_changes

def test_index_prefixes():
    db=make_db();rows=[{'name':'ix_ab','columns':['a','b'],'unique':False}]
    assert index_prefixes(['a','b'])==(('a',),('a','b'))


def test_index_prefix_map():
    db=make_db();rows=[{'name':'ix_ab','columns':['a','b'],'unique':False}]
    assert index_prefix_map(rows)[('a',)]==('ix_ab',)


def test_index_prefix_matches():
    db=make_db();rows=[{'name':'ix_ab','columns':['a','b'],'unique':False}]
    assert index_prefix_matches(rows,['a','b'])==('ix_ab',)


def test_index_prefix_missing():
    db=make_db();rows=[{'name':'ix_ab','columns':['a','b'],'unique':False}]
    assert index_prefix_missing(rows,{'b':['b']})==('b',)


def test_index_prefix_redundancy_candidates():
    db=make_db();rows=[{'name':'ix_ab','columns':['a','b'],'unique':False}]
    assert index_prefix_redundancy_candidates([*rows,{'name':'ix_a','columns':['a'],'unique':False}])==(('ix_a','ix_ab'),)


def test_index_coverage_ratio():
    db=make_db();rows=[{'name':'ix_ab','columns':['a','b'],'unique':False}]
    assert index_coverage_ratio({'covered':{'a':('ix',)},'missing':('b',)})==.5


def test_require_index_coverage():
    db=make_db();rows=[{'name':'ix_ab','columns':['a','b'],'unique':False}]
    assert require_index_coverage(db,'items',{'a':['a']})['covered']['a']==('ix_ab',)


def test_index_coverage_batch():
    db=make_db();rows=[{'name':'ix_ab','columns':['a','b'],'unique':False}]
    assert not index_coverage_batch(db,{'items':{'a':['a']}})['items']['missing']


def test_index_coverage_gate():
    db=make_db();rows=[{'name':'ix_ab','columns':['a','b'],'unique':False}]
    assert index_coverage_gate(db,{'items':{'a':['a']}})()


def test_index_coverage_changes():
    db=make_db();rows=[{'name':'ix_ab','columns':['a','b'],'unique':False}]
    assert index_coverage_changes({'covered':{}},{'covered':{'a':()}})['gained']==('a',)
