import pytest
from pyweb import ai_streaming as m
def chunks():
    return [b'data: {"choices":[{"delta":{"content":"Hi"}}]}\n',b'data: [DONE]\n']

def test_bounded_text():
    with pytest.raises(ValueError):list(m.bounded_text(['abc'],maximum=2))

def test_collect_text():
    assert m.collect_text(['a','b'])=='ab'

def test_collect_stream():
    assert m.collect_stream(chunks())=='Hi'

def test_stream_report():
    assert m.stream_report(['é'])=={'events':1,'characters':1,'bytes':2}

def test_coalesce_text():
    assert list(m.coalesce_text(['a','b','c'],minimum=2))==['ab','c']

def test_consume_text():
    seen=[];assert m.consume_text(['a'],seen.append)==1 and seen==['a']

def test_stream_to_writer():
    import io
    out=io.StringIO();assert m.stream_to_writer(['a','b'],out)==2 and out.getvalue()=='ab'

def test_stream_text_digest():
    assert m.stream_text_digest(['a','b'])==m.stream_text_digest(['ab'])

def test_provider_collect():
    with pytest.raises(TypeError):m.provider_collect(None,[])

def test_provider_consume():
    with pytest.raises(TypeError):m.provider_consume(None,[],print)
