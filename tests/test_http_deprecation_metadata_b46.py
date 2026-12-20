import pytest
from datetime import datetime,timezone,timedelta
from pyweb.http_deprecation_metadata import deprecation_headers
START=datetime(2026,1,1,tzinfo=timezone.utc)

def test_epoch():
    assert deprecation_headers(deprecated_at=START)['Deprecation']=='@1767225600'

def test_sunset():
    assert deprecation_headers(deprecated_at=START,sunset_at=START)['Sunset']=='Thu, 01 Jan 2026 00:00:00 GMT'

def test_naive():
    with pytest.raises(ValueError):deprecation_headers(deprecated_at=datetime(2026,1,1))

def test_earlier():
    with pytest.raises(ValueError):deprecation_headers(deprecated_at=START,sunset_at=START-timedelta(seconds=1))

def test_timezone():
    assert deprecation_headers(deprecated_at=START.astimezone(timezone(timedelta(hours=5))))==deprecation_headers(deprecated_at=START)

def test_negative_fraction():
    assert deprecation_headers(deprecated_at=datetime(1969,12,31,23,59,59,500000,tzinfo=timezone.utc))['Deprecation']=='@-1'

def test_documentation():
    assert deprecation_headers(deprecated_at=START,documentation_url='https://example.test/upgrade')['Link']=='<https://example.test/upgrade>; rel="deprecation"'

def test_insecure_url():
    with pytest.raises(ValueError):deprecation_headers(deprecated_at=START,documentation_url='http://example.test')

def test_credentials():
    with pytest.raises(ValueError):deprecation_headers(deprecated_at=START,documentation_url='https://u:p@example.test')

def test_header_injection():
    with pytest.raises(ValueError):deprecation_headers(deprecated_at=START,documentation_url='https://example.test/a\r\nX: y')
