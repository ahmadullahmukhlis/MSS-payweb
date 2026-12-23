import pytest
from pyweb import csv_records as c
@pytest.fixture
def rows(): return [{'id':'1','name':'Ali'},{'id':'2','name':'Sara'}]

def test_record_count_by(rows):
    assert c.record_count_by(rows,'name')=={'Ali':1,'Sara':1}

def test_require_unique(rows):
    assert c.require_unique(rows,['id'])==rows

def test_record_key_set(rows):
    assert c.record_key_set(rows,['id'])=={('1',),('2',)}

def test_record_join(rows):
    assert c.record_join(rows,[{'id':'1','amount':'9'}],['id'])[0][1]['amount']=='9'

def test_record_difference(rows):
    assert c.record_difference(rows,[rows[0]],['id'])==[rows[1]]

def test_record_partition(rows):
    assert c.record_partition(rows,lambda r:r['id']=='1')==([rows[0]],[rows[1]])

def test_record_validate(rows):
    assert c.record_validate(rows,lambda r:[] if r['id']=='1' else ['bad'])=={3:['bad']}

def test_record_merge_defaults(rows):
    assert c.record_merge_defaults(rows,{'active':True})[0]['active'] is True

def test_record_index_page(rows):
    assert c.record_index_page(rows,limit=1)['next_offset']==1

def test_record_header_report(rows):
    assert c.record_header_report(rows,['id','name'])=={}
