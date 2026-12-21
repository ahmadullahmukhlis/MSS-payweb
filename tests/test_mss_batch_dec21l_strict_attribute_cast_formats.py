from pyweb import attribute_casts as m
import pytest

def test_casefolded_string():
    assert m.casefolded_string('Straße') == 'strasse'
    with pytest.raises(ValueError):
        m.casefolded_string(1)

def test_trimmed_string():
    assert m.trimmed_string(' a ') == 'a'
    with pytest.raises(ValueError):
        m.trimmed_string(None)

def test_normalized_string():
    assert m.normalized_string('e\u0301') == 'é'
    with pytest.raises(ValueError):
        m.normalized_string(123)

def test_hex_bytes():
    assert m.hex_bytes('ff00') == bytes([255,0])
    with pytest.raises(ValueError):
        m.hex_bytes('xyz')

def test_base64_bytes():
    assert m.base64_bytes('YQ==') == b'a'
    with pytest.raises(ValueError):
        m.base64_bytes('YQ=')

def test_strict_uuid4():
    assert str(m.strict_uuid4('550e8400-e29b-41d4-a716-446655440000')) == '550e8400-e29b-41d4-a716-446655440000'
    with pytest.raises(ValueError):
        m.strict_uuid4('550e8400-e29b-11d4-a716-446655440000')

def test_currency_code():
    assert m.currency_code('AFN') == 'AFN'
    with pytest.raises(ValueError):
        m.currency_code('afn')

def test_country_code():
    assert m.country_code('AF') == 'AF'
    with pytest.raises(ValueError):
        m.country_code('AFG')

def test_http_status():
    assert m.http_status(201) == 201
    with pytest.raises(ValueError):
        m.http_status(True)

def test_port_number():
    assert m.port_number(443) == 443
    with pytest.raises(ValueError):
        m.port_number(0)
