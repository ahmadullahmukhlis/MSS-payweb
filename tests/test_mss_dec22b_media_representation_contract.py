from pyweb import http_media_type_validation as m
import pytest
p={'application/json':{'required':{},'allowed':['charset']},'text/plain':{'required':{'charset':'utf-8'},'allowed':['charset']}}

def test_media_representation_policy():
    assert m.media_representation_policy(p)['text/plain']['allowed']==('charset',)

def test_media_representation_validate():
    assert m.media_representation_validate('text/plain;charset=utf-8',p)=='text/plain; charset="utf-8"'

def test_media_representation_accepts():
    assert not m.media_representation_accepts('text/plain',p)

def test_media_representation_inventory():
    assert m.media_representation_inventory(p)==('application/json','text/plain')

def test_media_representation_digest():
    assert len(m.media_representation_digest(p))==64

def test_media_representation_verify():
    assert m.media_representation_verify(p,m.media_representation_digest(p))['text/plain']['required']=={'charset':'utf-8'}

def test_media_representation_batch():
    assert m.media_representation_batch(['application/json'],p)==('application/json',)

def test_media_representation_changes():
    assert m.media_representation_changes(p,{'application/json':p['application/json']})['removed']==('text/plain',)

def test_media_representation_dependency():
    assert callable(m.media_representation_dependency(p))

def test_media_representation_decode_text():
    assert m.media_representation_decode_text('text/plain;charset=utf-8',b'hello',p)=='hello'

