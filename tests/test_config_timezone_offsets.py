from datetime import datetime,timedelta,timezone
import pytest
from pyweb.config_timezone_offsets import *
def test_minutes():
    assert offset_minutes("+04:30")==270
    with pytest.raises(ValueError): offset_minutes("+14:01")
def test_format(): assert offset_format(-90)=="-01:30"
def test_zone(): assert offset_zone(0)==timezone.utc
def test_delta(): assert offset_delta(30)==timedelta(minutes=30)
def test_difference(): assert offset_difference(60,-60)==120
def test_utc(): assert offset_is_utc("Z")
def test_convert(): assert offset_convert(datetime(2026,1,1,tzinfo=timezone.utc),270).hour==4
def test_attach(): assert offset_attach(datetime(2026,1,1),270).utcoffset()==timedelta(minutes=270)
def test_from():
    assert offset_from_datetime(datetime(2026,1,1,tzinfo=timezone.utc))==0
    with pytest.raises(ValueError): offset_from_datetime(datetime(2026,1,1))
def test_fields(): assert offset_fields({"a":"Z","b":"+04:30"})=={"a":0,"b":270}
