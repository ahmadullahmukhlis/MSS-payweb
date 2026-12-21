from starlette.responses import Response
from pyweb.http_content_disposition import inline_header, download_filename, filename_with_extension, filename_fallback, filename_utf8_parameter, disposition_headers, apply_disposition, filename_from_mime, filename_byte_budget, download_response

def test_inline_header():
    assert inline_header('a.pdf').startswith('inline;')


def test_download_filename():
    assert download_filename('report.pdf')=='report.pdf'


def test_filename_with_extension():
    assert filename_with_extension('report','PDF')=='report.pdf'


def test_filename_fallback():
    assert filename_fallback('a?.pdf')=='a_.pdf'


def test_filename_utf8_parameter():
    assert filename_utf8_parameter('é.pdf')=="UTF-8''%C3%A9.pdf"


def test_disposition_headers():
    assert disposition_headers('a.pdf')['X-Content-Type-Options']=='nosniff'


def test_apply_disposition():
    assert apply_disposition(Response(),'a.pdf').headers['content-disposition'].startswith('attachment;')


def test_filename_from_mime():
    assert filename_from_mime('export','text/csv')=='export.csv'


def test_filename_byte_budget():
    assert filename_byte_budget('a.pdf')=='a.pdf'


def test_download_response():
    assert download_response(b'abc','a.txt').body==b'abc'
