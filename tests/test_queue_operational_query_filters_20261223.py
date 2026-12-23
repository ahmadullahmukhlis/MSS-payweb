import pytest
from pyweb.database import Database
from pyweb.queue import Queue, Job

@pytest.fixture
def queue():
    db = Database("sqlite://")
    Job.__table__.create(db.engine)
    q = Queue(db)
    q.register("a", lambda payload: None)
    q.register("b", lambda payload: None)
    try:
        yield q
    finally:
        db.dispose()


def test_handler_count(queue):
    assert queue.handler_count() == 2

def test_handlers_under(queue):
    assert queue.handlers_under("a") == ("a",)

def test_require_handlers(queue):
    assert queue.require_handlers(["a", "b"]) is queue

def test_terminal_count(queue):
    assert queue.terminal_count() == 0

def test_nonterminal_count(queue):
    assert queue.nonterminal_count() == 0

def test_ready_handlers(queue):
    assert queue.ready_handlers(now=0) == ()

def test_oldest_pending_available(queue):
    assert queue.oldest_pending_available() is None

def test_pending_age(queue):
    assert queue.pending_age(now=0) is None

def test_attempt_range(queue):
    assert queue.attempt_range() == (None, None)

def test_status_page_before(queue):
    assert queue.status_page_before(before=100) == {"items": [], "next_cursor": None}

def test_queue_metadata_with_jobs(queue):
    queue.dispatch("a", {"secret": 1})
    queue.dispatch("b", {})
    assert queue.nonterminal_count() == 2
    assert queue.attempt_range() == (0, 0)
    page = queue.status_page_before(before=100, limit=1)
    assert page["items"][0]["name"] == "b"
    assert "payload" not in page["items"][0]
    assert page["next_cursor"] is not None
