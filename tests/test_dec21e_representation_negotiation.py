from decimal import Decimal
from pyweb.http_negotiation import rank_media,rank_languages,rank_encodings,media_report,language_report,encoding_report,require_media,require_language,require_encoding,negotiate_variant

def test_rank_media():
    assert rank_media('text/html;q=0.3,application/json',['text/html','application/json'])==('application/json','text/html')

def test_rank_languages():
    assert rank_languages('en;q=0.4,ps',['en','ps'])==('ps','en')

def test_rank_encodings():
    assert rank_encodings('gzip,identity;q=0',['identity','gzip'])==('gzip',)

def test_media_report():
    assert media_report('application/json',['application/json','text/html'])=={'application/json':Decimal(1),'text/html':Decimal(0)}

def test_language_report():
    assert language_report('en',['en-US'])['en-US']==1

def test_encoding_report():
    assert encoding_report('gzip',['identity','gzip'])['identity']==1

def test_require_media():
    assert require_media('application/json',['application/json'])=='application/json'

def test_require_language():
    assert require_language('ps',['en','ps'])=='ps'

def test_require_encoding():
    assert require_encoding('gzip',['gzip'])=='gzip'

def test_negotiate_variant():
    assert negotiate_variant({'accept':'application/json'},[{'media':'application/json','language':'en','encoding':'identity'}])['media']=='application/json'
