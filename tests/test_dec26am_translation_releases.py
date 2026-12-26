import pytest
from pyweb.localization_database_overrides import OverrideConflict
from test_translation_override_compare_many import setup,policy

def test_multilocale_release(tmp_path):
    s=setup(tmp_path)
    assert s.compare_locales({"ps":{"hello":(None,"Salam :name")},"fa":{"bye":(None,"Khodahafez")}},**policy())==2
    assert s.inventory_locales({"ps":["hello","bye"],"fa":["bye"]},**policy())=={"ps":{"hello":"Salam :name","bye":None},"fa":{"bye":"Khodahafez"}}

def test_cross_language_rollback(tmp_path):
    s=setup(tmp_path)
    s.compare_many("ps",{"bye":(None,"Later")},**policy())
    with pytest.raises(OverrideConflict):
        s.compare_locales({"fa":{"bye":(None,"Bye fa")},"ps":{"bye":("stale","New")}},**policy())
    assert s.inventory_locales({"fa":["bye"],"ps":["bye"]},**policy())=={"fa":{"bye":None},"ps":{"bye":"Later"}}

def test_normalized_duplicate(tmp_path):
    s=setup(tmp_path)
    with pytest.raises(ValueError):s.compare_locales({"ps-af":{"bye":(None,"One")},"PS_AF":{"bye":(None,"Two")}},**policy())

def test_full_validation_preflight(tmp_path):
    s=setup(tmp_path);calls=[]
    with pytest.raises(ValueError):
        s.compare_locales({"ps":{"bye":(None,"Later")},"fa":{"hello":(None,"Wrong")}},**policy(authorize=lambda *a:calls.append(a) or True))
    assert calls==[]

def test_full_authorization_preflight(tmp_path):
    s=setup(tmp_path)
    with pytest.raises(PermissionError):
        s.compare_locales({"ps":{"bye":(None,"Later")},"fa":{"bye":(None,"New")}},**policy(authorize=lambda a,l,k,o:l=="fa"))
    assert s.inventory_locales({"fa":["bye"],"ps":["bye"]},**policy())=={"fa":{"bye":None},"ps":{"bye":None}}

def test_preview_no_mutation(tmp_path):
    s=setup(tmp_path)
    changes={"ps":{"bye":(None,"Later")},"fa":{"hello":(None,"Hello fa :name")}}
    result=s.preview_locales(changes,**policy())
    assert result["ready"] and result["total"]==2 and result["locales"]["ps"]["insert"]==1
    assert "Later" not in str(result)
    assert s.inventory("ps",["bye"],**policy())=={"bye":None}

def test_preview_conflict(tmp_path):
    s=setup(tmp_path)
    s.compare_many("ps",{"bye":(None,"Later")},**policy())
    report=s.preview_locales({"ps":{"bye":(None,"New")}},**policy())
    assert not report["ready"] and report["locales"]["ps"]["conflicts"]==["bye"]

def test_preview_requires_read(tmp_path):
    s=setup(tmp_path)
    with pytest.raises(PermissionError):s.preview_locales({"ps":{"bye":(None,"Later")}},**policy(authorize=lambda a,l,k,o:o=="set"))

def test_snapshots_isolated(tmp_path):
    s=setup(tmp_path)
    s.compare_locales({"ps":{"hello":(None,"Salam :name")},"fa":{"bye":(None,"Bye fa")}},**policy())
    rows=s.snapshots(["ps-af","fa"])
    assert rows["ps-af"].get("hello",locale="ps-af",name="A")=="Salam A"
    assert rows["fa"].get("bye",locale="fa")=="Bye fa"
    assert rows["ps-af"].get("bye",locale="fa")=="Bye"
    s.remove("ps","hello",**policy())
    assert rows["ps-af"].get("hello",locale="ps-af",name="A")=="Salam A"

def test_snapshot_stale_override(tmp_path):
    s=setup(tmp_path)
    s.compare_many("ps",{"hello":(None,"Salam :name")},**policy())
    (tmp_path/"en.json").write_text('{"hello":"Hello :user","bye":"Bye"}')
    s.translator.reload("en")
    with pytest.raises(ValueError,match="Stale"):s.snapshots(["ps-af","fa"])
