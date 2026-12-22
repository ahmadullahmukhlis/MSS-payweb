from pyweb import http_cache_age as m
from datetime import datetime,timezone,timedelta
import pytest
now=datetime(2026,1,1,tzinfo=timezone.utc)
row={'date':now,'request_time':now,'response_time':now+timedelta(seconds=1),'age':2,'max_age':10}

def test_corrected_age_entry():
    assert m.corrected_age_entry(row)==row

def test_corrected_age_at():
    assert m.corrected_age_at(row,now+timedelta(seconds=2))==4

def test_corrected_age_decision():
    assert m.corrected_age_decision(row,now+timedelta(seconds=2))['fresh']

def test_corrected_age_deadline():
    assert m.corrected_age_deadline(row)==now+timedelta(seconds=8)

def test_corrected_age_inventory():
    assert m.corrected_age_inventory({'a':row},now+timedelta(seconds=2))['a']['fresh']

def test_corrected_age_revalidate_keys():
    assert m.corrected_age_revalidate_keys({'a':row},now+timedelta(seconds=10))==('a',)

def test_corrected_age_require_fresh():
    assert m.corrected_age_require_fresh(row,now+timedelta(seconds=2))['fresh']

def test_corrected_age_header():
    assert m.corrected_age_header(row,now+timedelta(seconds=2))=='4'

def test_corrected_age_apply():
    assert m.corrected_age_apply(__import__('starlette.responses',fromlist=['Response']).Response(),row,now+timedelta(seconds=2)).headers['age']=='4'

def test_corrected_age_summary():
    assert m.corrected_age_summary({'a':row},now+timedelta(seconds=2))['states']=={'fresh':1}
