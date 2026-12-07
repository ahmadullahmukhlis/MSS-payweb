import pytest
from pyweb.http_negotiation import *

def test_parse_preferences():
    assert parse_preferences('text/html;q=0.5')[0][1]==Decimal('0.5')

def test_media_specificity():
    assert media_specificity('text/*','text/html')==1

def test_language_specificity():
    assert language_specificity('en','en-us')==2

def test_token_specificity():
    assert token_specificity('*','gzip')==0

def test_media_quality():
    assert media_quality('text/*,text/html;q=0','text/html')==0

def test_language_quality():
    assert language_quality('en;q=0.5','en-us')==Decimal('0.5')

def test_encoding_quality():
    assert encoding_quality('gzip','identity')==1

def test_negotiate_media():
    assert negotiate_media('application/json',['text/html','application/json'])=='application/json'

def test_negotiate_language():
    assert negotiate_language('fr,en;q=0.5',['en','fr'])=='fr'

def test_negotiate_encoding():
    assert negotiate_encoding('gzip,identity;q=0',['identity','gzip'])=='gzip'

def test_accepts_media():
    assert accepts_media('*/*','text/plain')

def test_accepts_language():
    assert not accepts_language('en','fr')
