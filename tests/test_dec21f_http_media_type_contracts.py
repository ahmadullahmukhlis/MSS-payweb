from pyweb.http_media_type_validation import media_components,media_parameters,media_charset,is_text,is_multipart,structured_suffix,require_media_type,require_utf8,media_boundary,media_report

def test_media_components():
    assert media_components('Text/Plain; charset=utf-8')==('text','plain')

def test_media_parameters():
    assert media_parameters('text/plain; charset=utf-8')=={'charset':'utf-8'}

def test_media_charset():
    assert media_charset('text/plain; charset=utf-8')=='utf-8'

def test_is_text():
    assert is_text('text/html')

def test_is_multipart():
    assert is_multipart('multipart/form-data')

def test_structured_suffix():
    assert structured_suffix('application/problem+json')=='json'

def test_require_media_type():
    assert require_media_type('TEXT/PLAIN',['text/plain'])=='text/plain'

def test_require_utf8():
    assert require_utf8('application/json')=='application/json'

def test_media_boundary():
    assert media_boundary('multipart/form-data; boundary=abc')=='abc'

def test_media_report():
    assert media_report('application/problem+json')['json']
