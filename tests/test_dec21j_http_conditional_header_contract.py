from pyweb.http_conditional_write_policy import etag_for_bytes

from pyweb.http_conditional_write_policy import parse_bounded_etags, strong_tag_candidates, weak_tag_candidates, conditional_create_status, require_conditional_create, conditional_update_status, require_conditional_update, conditional_delete_status, etag_response_headers, conditional_operation_report

def test_parse_bounded_etags():
    assert parse_bounded_etags('"a", W/"b"')==('"a"','W/"b"')


def test_strong_tag_candidates():
    assert strong_tag_candidates('W/"a", "b"')==('"b"',)


def test_weak_tag_candidates():
    assert weak_tag_candidates('W/"a"')==('"a"',)


def test_conditional_create_status():
    assert conditional_create_status('*','"a"')==412


def test_require_conditional_create():
    assert require_conditional_create('*',None)


def test_conditional_update_status():
    assert conditional_update_status('"a"','"a"') is None


def test_require_conditional_update():
    assert require_conditional_update('"a"','"a"')=='"a"'


def test_conditional_delete_status():
    assert conditional_delete_status('*','"a"')==412


def test_etag_response_headers():
    assert etag_response_headers(b'a')['ETag']==etag_for_bytes(b'a')


def test_conditional_operation_report():
    assert conditional_operation_report('create','*',None)['allowed']
