from pyweb import notification_locale_selection as m
import pytest
p={'en':{'text':'Hi'},'fr':{'text':'Salut'}}

def test_locale_resolution_trace():
    assert m.locale_resolution_trace(['fr-CA'],p,default='en')['reason']=='parent'

def test_locale_require_translation():
    assert m.locale_require_translation(['fr-CA'],p,default='en')=='fr'

def test_locale_payload_fields():
    assert m.locale_payload_fields(p,['text'])==p

def test_locale_payload_project():
    assert m.locale_payload_project(p,['text'])==p

def test_locale_payload_merge():
    assert m.locale_payload_merge(p,{'fr':{'title':'Bonjour'}})['fr']['text']=='Salut'

def test_locale_payload_differences():
    assert m.locale_payload_differences(p,{'en':p['en']})['removed']==('fr',)

def test_localized_delivery_counts():
    assert m.localized_delivery_counts(p,[('a','fr'),('b',None)],default='en')=={'fr':1,'en':1}

def test_localized_delivery_batches():
    assert len(m.localized_delivery_batches(p,[('a','fr'),('b','fr')],default='en',batch_size=1))==2

def test_localized_delivery_authorized():
    assert list(m.localized_delivery_authorized(p,[('a','fr'),('b','en')],lambda k,l:k=='a',default='en'))==['a']

def test_localized_render_delivery():
    assert m.localized_render_delivery(p,[('a','fr')],lambda k,l,v:v['text'],default='en')['a']['payload']=='Salut'
