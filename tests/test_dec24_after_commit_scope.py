from contextlib import contextmanager
import pytest
from pyweb.database_transaction_after_commit_hooks import AfterCommit


class DB:
    def __init__(self, fail=False):
        self.events=[]
        self.fail=fail
        self.on_exit=None

    @contextmanager
    def transaction(self):
        self.events.append("begin")
        try:
            yield self
            if self.on_exit:
                self.on_exit()
            if self.fail:
                raise RuntimeError("commit failed")
        except BaseException:
            self.events.append("rollback")
            raise
        else:
            self.events.append("commit")


def test_order_and_registration_close():
    db=DB()
    with AfterCommit(db).transaction() as (session,defer):
        assert session is db
        defer(lambda:db.events.append("first"))
        defer(lambda:db.events.append("second"))
    assert db.events==["begin","commit","first","second"]
    with pytest.raises(RuntimeError):
        defer(lambda:None)


@pytest.mark.parametrize("fail_commit",[True,False])
def test_rollback_discards_callbacks(fail_commit):
    db=DB(fail_commit)
    with pytest.raises(RuntimeError):
        with AfterCommit(db).transaction() as (_,defer):
            defer(lambda:db.events.append("callback"))
            if not fail_commit:
                raise RuntimeError("body failed")
    assert db.events==["begin","rollback"]


def test_commit_phase_cannot_register():
    db=DB()
    with pytest.raises(RuntimeError,match="closed"):
        with AfterCommit(db).transaction() as (_,defer):
            db.on_exit=lambda:defer(lambda:None)


def test_async_callback_rejected_before_commit():
    db=DB()
    async def callback():
        pass
    with pytest.raises(ValueError):
        with AfterCommit(db).transaction() as (_,defer):
            defer(callback)
    assert db.events==["begin","rollback"]


def test_callback_limit_and_invalid_callable():
    db=DB()
    with AfterCommit(db,max_callbacks=1).transaction() as (_,defer):
        with pytest.raises(ValueError):
            defer(None)
        defer(lambda:None)
        with pytest.raises(ValueError):
            defer(lambda:None)


def test_callback_failure_does_not_undo_commit_or_skip_next_callback():
    db=DB()
    def fail():
        raise ValueError("callback failed")
    with pytest.raises(ExceptionGroup) as failure:
        with AfterCommit(db).transaction() as (_,defer):
            defer(fail)
            defer(lambda:db.events.append("next"))
    assert isinstance(failure.value.exceptions[0],ValueError)
    assert db.events==["begin","commit","next"]


def test_callback_returning_coroutine_is_reported():
    db=DB()
    async def work():
        pass
    with pytest.raises(ExceptionGroup):
        with AfterCommit(db).transaction() as (_,defer):
            defer(lambda:work())
    assert db.events==["begin","commit"]
