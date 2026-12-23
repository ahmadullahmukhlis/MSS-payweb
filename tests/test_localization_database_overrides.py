import pytest
from contextlib import contextmanager
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from pyweb.localization import Translator
from pyweb.localization_database_overrides import DatabaseTranslations, TranslationOverride


class DB:
    def __init__(self):
        self.engine=create_engine("sqlite://")
        TranslationOverride.__table__.create(self.engine)
    @contextmanager
    def transaction(self):
        with Session(self.engine) as s,s.begin():
            yield s


def setup(tmp_path):
    (tmp_path/"en.json").write_text('{"hello":"Hello :name","bye":"Bye"}')
    t=Translator(tmp_path)
    return t,DatabaseTranslations(DB(),t)


def policy():
    return {"actor":"admin","authorize":lambda *a:True}


def test_fallback_and_snapshot_isolation(tmp_path):
    t,service=setup(tmp_path)
    before=service.snapshot("ps-af")
    service.set_many("ps",{"hello":"Salam :name"},**policy())
    after=service.snapshot("ps-af")
    assert before.get("hello",locale="ps-af",name="A")=="Hello A"
    assert after.get_strict("hello",locale="ps-af",name="A")=="Salam A"
    assert after.get("bye",locale="ps-af")=="Bye"
    assert t.get("hello",locale="ps",name="A")=="Hello A"
    assert service.remove("ps","hello",**policy())
    assert service.snapshot("ps-af").get("hello",locale="ps-af",name="A")=="Hello A"
    assert after.get("hello",locale="ps-af",name="A")=="Salam A"


def test_batch_validation_and_denial(tmp_path):
    _,service=setup(tmp_path)
    with pytest.raises(ValueError):
        service.set_many("ps",{"bye":"Later","hello":"No placeholder"},**policy())
    assert service.snapshot("ps").get("bye",locale="ps")=="Bye"
    with pytest.raises(PermissionError):
        service.set_many("ps",{"bye":"Later"},actor="admin",authorize=lambda *a:False)
    with pytest.raises(ValueError):
        service.set_many("ps",{"unknown":"Value"},**policy())


def test_stale_override(tmp_path):
    t,service=setup(tmp_path)
    service.set_many("ps",{"hello":"Salam :name"},**policy())
    (tmp_path/"en.json").write_text('{"hello":"Hello :user"}')
    t.reload("en")
    with pytest.raises(ValueError,match="Stale"):
        service.snapshot("ps")
