from pyweb.http_accept_encoding_quality import *

def test_encoding_parse():
    assert encoding_parse('gzip;q=0.5, br') == {'gzip':Decimal('0.5'),'br':Decimal(1)}


def test_encoding_quality():
    assert encoding_quality('gzip;q=0.5','identity') == Decimal(1)


def test_encoding_allowed():
    assert encoding_allowed('gzip;q=0','gzip') == False


def test_encoding_rank():
    assert encoding_rank('gzip;q=0.5,br',['gzip','br']) == ['br','gzip']


def test_encoding_select():
    assert encoding_select('gzip;q=0.5,br',['gzip','br']) == 'br'


def test_encoding_identity_allowed():
    assert encoding_identity_allowed('*;q=0') == False


def test_encoding_explicit():
    assert encoding_explicit('gzip,*') == ['gzip']


def test_encoding_rejected():
    assert encoding_rejected('gzip',['br','gzip']) == ['br']


def test_encoding_require():
    assert encoding_require('gzip',['gzip']) == 'gzip'


def test_encoding_vary():
    assert encoding_vary('Origin') == 'Origin, Accept-Encoding'
