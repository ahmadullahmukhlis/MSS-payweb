import pytest
from pyweb.http_conditional_response_cache import conditional_json as reply

def test_canonical():
    assert reply({'a':1,'b':2}).headers['etag']==reply({'b':2,'a':1}).headers['etag']

def test_weak():
    assert reply(1,reply(1).headers['etag']).status_code==304

def test_strong():
    assert reply(1,reply(1).headers['etag'][2:]).status_code==304

def test_comma_tag():
    assert reply(1,'"a,b", '+reply(1).headers['etag']).status_code==304

def test_wildcard():
    assert reply(1,'*').status_code==304

def test_head():
    r=reply('é');h=reply('é',head=True);assert h.body==b'' and h.headers['content-length']==str(len(r.body))

def test_invalid_header():
    with pytest.raises(ValueError):reply(1,'bad')

def test_trailing_comma():
    with pytest.raises(ValueError):reply(1,'"x",')

def test_limit():
    with pytest.raises(ValueError):reply('long',max_bytes=2)

def test_head_type():
    with pytest.raises(ValueError):reply(1,head=1)
