import pytest
from decimal import Decimal
from pyweb import http_accept_encoding_quality as m

def test_encoding_header_checked():
    assert m.encoding_header_checked('gzip;q=0.5')=={'gzip':Decimal('.5')}

def test_encoding_available():
    with pytest.raises(ValueError):m.encoding_available(['gzip','GZIP'])

def test_encoding_negotiated_quality():
    assert m.encoding_negotiated_quality(None,'gzip')==1 and m.encoding_negotiated_quality('','gzip')==0

def test_encoding_preferences():
    assert m.encoding_preferences('gzip;q=0.8',['gzip','identity'])[0][0]=='identity'

def test_encoding_negotiate():
    assert m.encoding_negotiate('identity;q=0,gzip;q=1',['identity','gzip'])=='gzip'

def test_encoding_negotiation_report():
    assert m.encoding_negotiation_report('*;q=0',['gzip','identity'])['selected'] is None

def test_encoding_response_headers():
    assert m.encoding_response_headers('gzip',['gzip'])=={'Vary':'Accept-Encoding','Content-Encoding':'gzip'}

def test_encoding_representation():
    assert m.encoding_representation('gzip',{'gzip':b'compressed'})['body']==b'compressed'

def test_encoding_admit_response():
    assert m.encoding_admit_response('*;q=0',{'gzip':b'x'}).status_code==406

def test_encoding_cache_key():
    assert m.encoding_cache_key('GZIP',['gzip'])=='gzip'
