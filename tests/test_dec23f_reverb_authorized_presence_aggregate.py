import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from contextlib import contextmanager
from pyweb.reverb_presence_count import *

@pytest.fixture
def presence():
    e=create_engine("sqlite://");PresenceMember.__table__.create(e)
    class DB:
        @contextmanager
        def transaction(self):
            with Session(e) as s,s.begin(): yield s
    p=Presence(DB(),lambda user,c,subject:user=="u",clock=lambda:100)
    for channel,connection,subject in [("a","one","u"),("a","two","u"),("b","three","u"),("a","four","v")]:
        p.join("u",channel,connection,subject)
    yield p
    e.dispose()

def test_channels(presence):
    with pytest.raises(PermissionError): presence_channels(presence,"denied",["a"],"u")

def test_counts(presence):
    assert presence_counts(presence,"u",["a","b","c"],"u")["a"]=={"members":2,"connections":3}

def test_total(presence):
    assert presence_total(presence,"u",["a","b"],"u")["connections"]==4

def test_unique(presence):
    assert presence_unique_members(presence,"u",["a","b"],"u")==2

def test_subject_count(presence):
    assert presence_subject_connections(presence,"u","a","u")==2

def test_subject_channels(presence):
    assert presence_subject_channels(presence,"u",["a","b","c"],"u")==("a","b")

def test_capacity(presence):
    assert presence_capacity_report(presence,"u",["a"],"u",member_limit=3,connection_limit=4)["a"]["member_remaining"]==1

def test_empty(presence):
    assert presence_empty_channels(presence,"u",["a","c"],"u")==("c",)

def test_rank(presence):
    assert presence_rank_channels(presence,"u",["b","a"],"u")==("a","b")

def test_gate(presence):
    assert not presence_capacity_gate(presence,"u",["a"],"u",member_limit=2,connection_limit=4)["ready"]
