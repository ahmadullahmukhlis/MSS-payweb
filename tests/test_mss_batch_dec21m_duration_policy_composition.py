from pyweb import config_duration_values as m
import pytest
from datetime import datetime,timezone

def test_duration_floor():
    assert m.duration_floor('7m','5m')==300

def test_duration_subtract():
    assert m.duration_subtract('5m','1m')==240

def test_duration_multiply():
    assert m.duration_multiply('5m',3)==900

def test_duration_divide():
    assert m.duration_divide('6m',3)==120

def test_duration_minimum():
    assert m.duration_minimum('1m',30)==30

def test_duration_maximum():
    assert m.duration_maximum('1m',30)==60

def test_duration_clamp():
    assert m.duration_clamp('1h',maximum='5m')==300

def test_duration_ratio():
    assert m.duration_ratio('90s','1m')==1.5

def test_duration_slots():
    assert m.duration_slots('130s','1m')==(2,10)

def test_duration_is_elapsed():
    assert m.duration_is_elapsed(datetime(2026,1,1,tzinfo=timezone.utc),datetime(2026,1,1,0,1,tzinfo=timezone.utc),'1m')

def test_invalid_duration_arithmetic():
    with pytest.raises(ValueError): m.duration_subtract(1,2)
    with pytest.raises(ValueError): m.duration_divide(3,2)
    with pytest.raises(ValueError): m.duration_floor(1,0)
