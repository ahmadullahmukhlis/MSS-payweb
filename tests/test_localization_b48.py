import pytest
import json
from pyweb.localization import Translator
@pytest.fixture
def translator(tmp_path):
    for locale,data in {'en':{'hi':'Hello :name','bye':'Bye'},'ps':{'hi':'Hi :user','extra':'x'},'fr':{'hi':'Bonjour :name','bye':'Au revoir','extra':'x'},'de':{'hi':'Hallo :name','bye':'Tschüss'}}.items():
        (tmp_path/(locale+'.json')).write_text(json.dumps(data),encoding='utf-8')
    return Translator(tmp_path)

def test_missing(translator):
    assert translator.audit(['ps'])['ps']['missing']==['bye']

def test_extra(translator):
    assert translator.audit(['ps'])['ps']['extra']==['extra']

def test_placeholder(translator):
    assert translator.audit(['ps'])['ps']['parameter_mismatches']=={'hi':{'missing':['name'],'extra':['user']}}

def test_incomplete(translator):
    assert not translator.audit(['ps'])['ps']['complete']

def test_complete(translator):
    assert translator.audit(['de'])['de']['complete']

def test_extra_allowed(translator):
    assert translator.audit(['fr'])['fr']['complete']

def test_extra_disallowed(translator):
    assert not translator.audit(['fr'],require_no_extra=True)['fr']['complete']

def test_custom_reference(translator):
    assert translator.audit(['en'],reference='de')['en']['complete']

def test_normalized(translator):
    assert list(translator.audit(['DE','PS']))==['de','ps']

def test_duplicate(translator):
    with pytest.raises(ValueError):translator.audit(['de','DE'])
