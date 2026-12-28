import pytest
from pyweb.database import Database
from pyweb.pennant import Features,Feature,FeatureAssignment
@pytest.fixture
def f():
    db=Database("sqlite://")
    FeatureAssignment.__table__.create(db.engine)
    obj=Features(db,{"beta":Feature(10000),"off":Feature(0)})
    try: yield obj
    finally: db.dispose()

def test_definition(f):
    assert f.definition('beta').basis_points==10000

def test_with_definition(f):
    assert f.with_definition('new',Feature(0)).defined('new')

def test_without_definition(f):
    assert not f.without_definition('off').defined('off')

def test_with_rollout(f):
    assert f.with_rollout('beta',0).rollout_basis_points('beta')==0

def test_with_eligibility(f):
    restricted=f.with_eligibility('beta',lambda p:False)
    assert not restricted.active('beta','one',{})
    assert restricted.decisions('one',{},names=['beta'])=={
        'beta':{'enabled':False,'reason':'ineligible'}}
    assert f.active('beta','one',{}) is True
    assert restricted.active('off','one',{}) is False

def test_select_definitions(f):
    assert f.select_definitions(['beta']).names()==('beta',)

def test_with_namespace(f):
    assert f.with_namespace('test').rollout.namespace=='test'

def test_catalog_changes(f):
    assert f.catalog_changes(f.with_rollout('beta',0))['changed']==('beta',)

def test_rollouts_between(f):
    assert f.rollouts_between(1,10000)==('beta',)

def test_evaluate_subjects(f):
    assert f.evaluate_subjects({'one':{},'two':{}},names=['beta'])=={'one':{'beta':True},'two':{'beta':True}}
