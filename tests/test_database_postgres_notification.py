import pytest
from pyweb.database import Database
from pyweb.database_postgres_notification import notify

def test_guards():
    with Database("sqlite://").transaction() as s:
        with pytest.raises(ValueError):notify(s,"bad channel",{})
        with pytest.raises(NotImplementedError):notify(s,"events",{})
