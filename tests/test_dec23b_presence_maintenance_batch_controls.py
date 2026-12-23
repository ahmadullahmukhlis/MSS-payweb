from pyweb.reverb_presence_retention import *
from types import SimpleNamespace
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
import pytest
@pytest.fixture
def svc():
    e=create_engine("sqlite://"); PresenceMember.__table__.create(e)
    class DB:
        def transaction(self):
            from contextlib import contextmanager
            @contextmanager
            def ctx():
                with Session(e) as s,s.begin(): yield s
            return ctx()
    class Service(Presence):
        def __init__(self): self.db=DB();self.clock=lambda:10
    yield Service()
    e.dispose()

def test_presence_retention_cutoff(svc):
    assert presence_retention_cutoff(svc)==10

def test_presence_expired_count(svc):
    assert presence_expired_count(svc)==0

def test_presence_expired_channels(svc):
    assert presence_expired_channels(svc)==()

def test_presence_retention_plan(svc):
    assert presence_retention_plan(svc)=={"cutoff":10,"keys":(),"more":False}

def test_presence_retention_report(svc):
    assert presence_retention_report(svc)["selected"]==0

def test_presence_prune_channel(svc):
    assert presence_prune_channel(svc,"room",actor="u",authorize=lambda *a:True)=={"removed":0,"more":False}

def test_presence_prune_batches(svc):
    assert presence_prune_batches(svc)=={"removed":0,"batches":1,"more":False}

def test_presence_require_clean(svc):
    assert presence_require_clean(svc)

def test_presence_prune_authorized(svc):
    assert presence_prune_authorized(svc,actor="u",authorize=lambda *a:True)["removed"]==0

def test_presence_retention_health(svc):
    assert presence_retention_health(svc)=={"expired":0,"ready":True}
