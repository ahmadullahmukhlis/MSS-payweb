from pyweb import http_content_disposition as m
import pytest

def test_parse_disposition():
    assert m.parse_disposition(m.attachment_header('سلام.pdf'))['filename']=='سلام.pdf'

def test_disposition_filename():
    assert m.disposition_filename(m.inline_header('a.txt'))=='a.txt'

def test_disposition_kind():
    assert m.disposition_kind(m.inline_header('a.txt'))=='inline'

def test_require_attachment():
    assert m.require_attachment(m.attachment_header('a.txt'))=='a.txt'

def test_filename_extension():
    assert m.filename_extension('report.PDF')=='pdf'

def test_filename_require_extension():
    assert m.filename_require_extension('a.PDF',['pdf'])=='a.PDF'

def test_filename_normalized():
    assert m.filename_normalized('e\u0301.txt')=='é.txt'

def test_disposition_from_headers():
    assert m.disposition_from_headers([m.attachment_header('a.txt')])['filename']=='a.txt'

def test_disposition_require_filename():
    assert m.disposition_require_filename(m.attachment_header('a.txt'),'a.txt')['kind']=='attachment'

def test_safe_attachment_response():
    assert m.safe_attachment_response(b'a','a.txt',extensions=['txt']).headers['cache-control']=='no-store'

def test_path_rejected():
    with pytest.raises(ValueError): m.parse_disposition('attachment; filename="a"; filename*=UTF-8\x27\x27..%2Fa')
