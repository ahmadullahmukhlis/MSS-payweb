from pyweb.validation_duration_iso_subset import *

def test_duration_parse():
    assert duration_parse('P1DT2H3M4.5S') == Decimal('93784.5')


def test_duration_seconds():
    assert duration_seconds('PT2M') == Decimal(120)


def test_duration_minutes():
    assert duration_minutes('PT2H') == Decimal(120)


def test_duration_hours():
    assert duration_hours('P1D') == Decimal(24)


def test_duration_days():
    assert duration_days('PT12H') == Decimal('0.5')


def test_duration_compare():
    assert duration_compare('PT60S','PT1M') == 0


def test_duration_format():
    assert duration_format(Decimal('1.50')) == 'PT1.5S'


def test_duration_add():
    assert duration_add('PT1M','PT2S') == 'PT62S'


def test_duration_subtract():
    assert duration_subtract('PT1M','PT2S') == 'PT58S'


def test_duration_within():
    assert duration_within('PT2S','PT1S','PT3S') == True
