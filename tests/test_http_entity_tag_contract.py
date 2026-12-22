from pyweb.http_entity_tag_contract import *

def test_etag_parse():
    assert etag_parse('W/"abc"') == (True,'abc')


def test_etag_format():
    assert etag_format('abc',True) == 'W/"abc"'


def test_etag_weak_equal():
    assert etag_weak_equal('W/"a"','"a"') == True


def test_etag_strong_equal():
    assert etag_strong_equal('W/"a"','"a"') == False


def test_etag_list():
    assert etag_list('"a,b", W/"c"') == ['"a,b"','W/"c"']


def test_etag_if_match():
    assert etag_if_match('"a"','"a"') == True


def test_etag_if_none_match():
    assert etag_if_none_match('W/"a"','"a"') == False


def test_etag_is_weak():
    assert etag_is_weak('W/"a"') == True


def test_etag_weaken():
    assert etag_weaken('"a"') == 'W/"a"'


def test_etag_precondition_status():
    assert etag_precondition_status('GET','"a"',None,'W/"a"') == 304
