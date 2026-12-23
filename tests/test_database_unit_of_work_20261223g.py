from unittest.mock import Mock
import pytest
from pyweb.database_unit_of_work import UnitOfWork,current_unit_of_work,run_unit_of_work
def test_commit():
    db=Mock()
    assert run_unit_of_work(db,lambda u:current_unit_of_work() is u)
    db.Session.return_value.commit.assert_called_once()
    db.Session.return_value.close.assert_called_once()
def test_rollback():
    db=Mock()
    with UnitOfWork(db).scope() as u:u.rollback_only()
    db.Session.return_value.rollback.assert_called_once()
    db.Session.return_value.commit.assert_not_called()
    with pytest.raises(RuntimeError):current_unit_of_work()
