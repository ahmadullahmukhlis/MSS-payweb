from pyweb import http_content_length_policy as m
import pytest

def test_framing_mode():
    assert m.framing_mode(['0'],[])=='fixed'

def test_framing_from_headers():
    assert m.framing_from_headers([(b'Content-Length',b'2')])=={'length':2,'chunked':False}

def test_require_fixed_framing():
    assert m.require_fixed_framing([(b'content-length',b'2')])==2

def test_length_progress():
    assert m.length_progress(5,2)=={'received':2,'remaining':3,'complete':False}

def test_length_fraction():
    assert m.length_fraction(4,1)==0.25

def test_body_framing_report():
    assert m.body_framing_report([(b'content-length',b'2')],b'a')['matches'] is False

def test_require_empty_body():
    assert m.require_empty_body([],b'')==b''

def test_verified_chunk_manifest():
    assert m.verified_chunk_manifest([b'a',b'b'],declared=2)['chunks']==2

def test_verify_body_headers():
    assert list(m.verify_body_headers([(b'content-length',b'1')],[b'a']))==[b'a']

def test_collect_body_headers():
    assert m.collect_body_headers([(b'content-length',b'2')],[b'ab'])==b'ab'
