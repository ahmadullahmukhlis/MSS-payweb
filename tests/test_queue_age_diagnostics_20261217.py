import pytest
from pyweb import queue_pending_handler_age as m
from unittest.mock import patch
def rows():return [{"name":"mail","age_seconds":120,"ready_count":3},{"name":"sync","age_seconds":5,"ready_count":1}]

def test_validate_age_threshold():
    with pytest.raises(ValueError):
        m.validate_age_threshold(True)

def test_overdue_handlers():
    assert m.overdue_handlers(rows(),60)[0]["name"]=="mail"

def test_ready_jobs():
    assert m.ready_jobs(rows())==4

def test_oldest_handler():
    assert m.oldest_handler(rows())["name"]=="mail"

def test_handler_age_map():
    assert m.handler_age_map(rows())=={"mail":120,"sync":5}

def test_age_buckets():
    assert m.age_buckets(rows(),(60,300))==(1,1,0)

def test_age_summary():
    assert m.age_summary(rows(),60)["overdue_handlers"]==1

def test_pending_age_report():
    with patch.object(m,"pending_age",return_value=rows()):assert m.pending_age_report(None,limit=2)["possibly_truncated"]

def test_has_overdue_jobs():
    with patch.object(m,"pending_age",return_value=rows()[:1]):assert m.has_overdue_jobs(None,60)

def test_assert_queue_age():
    with patch.object(m,"pending_age",return_value=[]):assert m.assert_queue_age(None,60)
