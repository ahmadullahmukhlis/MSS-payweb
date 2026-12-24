import pytest
from pyweb.database import Database
from pyweb.localization import Translator
from pyweb.localization_database_overrides import DatabaseTranslations,TranslationOverride,OverrideConflict

def setup(tmp_path):
    (tmp_path/"en.json").write_text('{"hello":"Hello :name","bye":"Bye"}')
    db=Database("sqlite://")
    TranslationOverride.__table__.create(db.engine)
    return DatabaseTranslations(db,Translator(tmp_path))

def policy(**kwargs):
    return {"actor":"admin","authorize":lambda *a:True,**kwargs}

def test_atomic_transitions_and_inventory(tmp_path):
    s=setup(tmp_path)
    assert s.compare_many("ps",{"hello":(None,"Salam :name"),"bye":(None,"Later")},**policy())==2
    assert s.inventory("ps",["hello","bye"],**policy())=={"hello":"Salam :name","bye":"Later"}
    with pytest.raises(OverrideConflict):
        s.compare_many("ps",{"bye":("Later","New"),"hello":("stale","Hi :name")},**policy())
    assert s.inventory("ps",["bye"],**policy())=={"bye":"Later"}
    assert s.compare_many("ps",{"hello":("Salam :name",None),"bye":("Later","New")},**policy())==2
    assert s.snapshot("ps").get("hello",locale="ps",name="A")=="Hello A"
    assert s.inventory("ps",["hello"],**policy())=={"hello":None}

def test_validation_precedes_policy(tmp_path):
    s=setup(tmp_path)
    calls=[]
    with pytest.raises(ValueError):
        s.compare_many("ps",{"bye":(None,"Later"),"hello":(None,"Wrong")},**policy(authorize=lambda *a:calls.append(a) or True))
    assert calls==[]
    with pytest.raises(PermissionError):
        s.compare_many("ps",{"bye":(None,"Later")},**policy(authorize=lambda *a:False))
    assert s.inventory("ps",["bye"],**policy())=={"bye":None}

def test_stale_expected_can_be_removed(tmp_path):
    s=setup(tmp_path)
    s.compare_many("ps",{"hello":(None,"Salam :name")},**policy())
    (tmp_path/"en.json").write_text('{"hello":"Hello :user"}')
    s.translator.reload("en")
    assert s.compare_many("ps",{"hello":("Salam :name",None)},**policy())==1
