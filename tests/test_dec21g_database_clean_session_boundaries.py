from contextlib import contextmanager
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
import pytest

@pytest.fixture
def s():
    engine=create_engine('sqlite://')
    with Session(engine) as session: yield session
    engine.dispose()

class FakeDB:
    def __init__(self,s): self.s=s
    @contextmanager
    def transaction(self): yield self.s

def _savepoint_test(s):
    with clean_savepoint(s) as nested: return nested is s

from pyweb.database_session_cleanliness_contract import is_clean, require_clean, flush_clean, pending_total, change_budget, pending_types, clean_savepoint, clean_transaction, flush_transaction, cleanliness_report

def test_is_clean(s):
    assert is_clean(s)


def test_require_clean(s):
    assert require_clean(s) is s


def test_flush_clean(s):
    assert flush_clean(s) is s


def test_pending_total(s):
    assert pending_total(s)==0


def test_change_budget(s):
    assert change_budget(s,maximum=0)=={'new':0,'dirty':0,'deleted':0}


def test_pending_types(s):
    assert pending_types(s)=={'new':{},'dirty':{},'deleted':{}}


def test_clean_savepoint(s):
    assert _savepoint_test(s)


def test_clean_transaction(s):
    assert clean_transaction(FakeDB(s),lambda x:x) is s


def test_flush_transaction(s):
    assert flush_transaction(FakeDB(s),lambda x:1)==1


def test_cleanliness_report(s):
    assert cleanliness_report(s)['clean']
