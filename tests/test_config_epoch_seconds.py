import pytest
from datetime import datetime,timezone
from pyweb.config_epoch_seconds import *
def test_value():
    assert epoch_value("-1")==-1
    with pytest.raises(ValueError): epoch_value(True)
def test_datetime(): assert epoch_datetime(0)==datetime(1970,1,1,tzinfo=timezone.utc)
def test_from(): assert epoch_from_datetime(datetime(1969,12,31,23,59,59,tzinfo=timezone.utc))==-1
def test_format(): assert epoch_format(0)=="1970-01-01T00:00:00+00:00"
def test_shift(): assert epoch_shift(-1,2)==1
def test_distance(): assert epoch_distance(-1,2)==3
def test_bounds(): assert epoch_bounds(1,0,2)==1
def test_floor(): assert epoch_floor(-1,60)==-60
def test_expired(): assert epoch_expired(10,10)
def test_fields(): assert epoch_fields({"a":"1"})=={"a":1}
