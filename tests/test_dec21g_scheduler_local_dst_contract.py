from datetime import datetime,date,timezone

from pyweb.scheduler_local_time_resolution import local_candidates, local_time_status, is_ambiguous, is_nonexistent, local_time_report, shift_nonexistent, localize_with_policy, resolve_local_batch, local_day_bounds, local_day_seconds

def test_local_candidates():
    assert len(local_candidates(datetime(2026,11,1,1,30),'America/New_York'))==2


def test_local_time_status():
    assert local_time_status(datetime(2026,3,8,2,30),'America/New_York')=='nonexistent'


def test_is_ambiguous():
    assert is_ambiguous(datetime(2026,11,1,1,30),'America/New_York')


def test_is_nonexistent():
    assert not is_nonexistent(datetime(2026,1,1),'UTC')


def test_local_time_report():
    assert local_time_report(datetime(2026,1,1),'UTC')['status']=='unique'


def test_shift_nonexistent():
    assert shift_nonexistent(datetime(2026,3,8,2,30),'America/New_York')==datetime(2026,3,8,7,tzinfo=timezone.utc)


def test_localize_with_policy():
    assert localize_with_policy(datetime(2026,1,1),'UTC')==datetime(2026,1,1,tzinfo=timezone.utc)


def test_resolve_local_batch():
    assert len(resolve_local_batch([datetime(2026,1,1)],'UTC'))==1


def test_local_day_bounds():
    assert (local_day_bounds(date(2026,3,8),'America/New_York')[1]-local_day_bounds(date(2026,3,8),'America/New_York')[0]).total_seconds()==82800


def test_local_day_seconds():
    assert local_day_seconds(date(2026,11,1),'America/New_York')==90000
