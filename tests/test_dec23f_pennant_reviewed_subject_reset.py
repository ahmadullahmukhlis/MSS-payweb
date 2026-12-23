import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from contextlib import contextmanager
from pyweb.pennant_subject_reset import *
from pyweb.pennant import Feature
@pytest.fixture
def features():
    e=create_engine("sqlite://");FeatureAssignment.__table__.create(e)
    class DB:
        @contextmanager
        def transaction(self):
            with Session(e) as s,s.begin(): yield s
    f=Features(DB(),{k:Feature() for k in ("a","b","c")})
    Assignments(f.db).set_many("u",{"a":True,"b":False})
    yield f
    e.dispose()
def allow(*args): return True
def test_selection(features):
    assert reset_name_selection(features,"u",["b","a"])==("a","b")
def test_authorized(features):
    with pytest.raises(PermissionError): reset_authorized_names(features,"admin","u",["a"],lambda *a:False)
def test_preview(features):
    assert reset_preview(features,"admin","u",["a","b","c"],allow)=={"a":True,"b":False,"c":None}
def test_validate(features):
    with pytest.raises(ValueError): reset_validate_expected(features,"u",{"a":1})
def test_conditional(features):
    with pytest.raises(RuntimeError): reset_conditional(features,"admin","u",{"a":True,"b":True},allow)
    assert Assignments(features.db).get_many("u",["a","b"])=={"a":True,"b":False}
    assert reset_conditional(features,"admin","u",{"a":True,"b":False},allow)=={"removed":2}
def test_summary():
    assert reset_preview_summary({"a":True,"b":None})["absent"]==1
def test_enabled(features):
    assert reset_enabled_only(features,"admin","u",["a","b"],allow)=={"removed":1}
    assert Assignments(features.db).get_many("u",["a","b"])=={"b":False}
def test_disabled(features):
    assert reset_disabled_only(features,"admin","u",["a","b"],allow)=={"removed":1}
def test_digest(features):
    assert len(reset_review_digest(features,"u",{"a":True}))==64
def test_reviewed(features):
    with pytest.raises(ValueError): reset_reviewed_subject(features,"admin","u",{"a":True},allow,digest="wrong")
    assert reset_reviewed_subject(features,"admin","u",{"a":True},allow,digest=reset_review_digest(features,"u",{"a":True}))=={"removed":1}
