from pyweb.support_versioned_record_transitions import *

def test_record_create():
    assert record_create({'x':1}) == {'version':0,'data':{'x':1}}


def test_record_version():
    assert record_version({'version':2,'data':{}}) == 2


def test_record_snapshot():
    assert record_snapshot({'version':2,'data':{}}) == {'version':2,'data':{}}


def test_record_matches():
    assert record_matches({'version':2,'data':{}},2) == True


def test_record_require():
    assert record_require({'version':2,'data':{}},2) == {'version':2,'data':{}}


def test_record_replace():
    assert record_replace({'version':2,'data':{}},2,{'x':1}) == {'version':3,'data':{'x':1}}


def test_record_transform():
    assert record_transform({'version':2,'data':1},2,lambda x:x+1) == {'version':3,'data':2}


def test_record_patch():
    assert record_patch({'version':2,'data':{'x':1}},2,{'y':2}) == {'version':3,'data':{'x':1,'y':2}}


def test_record_compare():
    assert record_compare({'version':2,'data':{}},{'version':3,'data':{}}) == -1


def test_record_is_successor():
    assert record_is_successor({'version':2,'data':{}},{'version':3,'data':{}}) == True
