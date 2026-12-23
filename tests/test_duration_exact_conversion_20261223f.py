import pytest
from decimal import Decimal,localcontext
from datetime import timedelta
from pyweb import validation_duration_iso_subset as m

def test_duration_exact():
    assert m.duration_exact('P1DT1.25S')==Decimal('86401.25')

def test_duration_microseconds():
    assert m.duration_microseconds('PT0.000001S')==1

def test_duration_timedelta():
    assert m.duration_timedelta('PT1.5S')==timedelta(seconds=1.5)

def test_duration_from_timedelta():
    assert m.duration_from_timedelta(timedelta(seconds=1,microseconds=5))=='PT1.000005S'

def test_duration_from_microseconds():
    assert m.duration_from_microseconds(1200000)=='PT1.2S'

def test_duration_canonical_components():
    assert m.duration_canonical_components('PT25H1.5S')['hours']==1

def test_duration_canonical():
    assert m.duration_canonical('PT25H')=='P1DT1H'

def test_duration_scale():
    assert m.duration_scale('PT2S','1.5')=='PT3S'

def test_duration_divmod():
    assert m.duration_divmod('PT10S','PT3S')==(3,'PT1S')

def test_duration_deadline():
    from datetime import datetime,timezone
    assert m.duration_deadline(datetime(2026,1,1,tzinfo=timezone.utc),'PT1H').hour==1
