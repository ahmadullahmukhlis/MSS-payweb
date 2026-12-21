from types import SimpleNamespace
from contextlib import contextmanager
from pyweb.scheduler_execution_history import ScheduleHistory
@contextmanager
def transaction():
    yield SimpleNamespace(scalars=lambda stmt:[SimpleNamespace(id='a',state='completed',started=10,finished=15)])

from pyweb.scheduler_execution_history import history_window, history_window_counts, history_window_durations, history_window_success_ratio, history_window_report, history_window_slow_runs, history_window_failure_ids, history_window_running_ids, history_window_last, history_window_require_success

def test_history_window():
    history=ScheduleHistory(SimpleNamespace(transaction=transaction))
    assert len(history_window(history,'task',start=0,end=100))==1


def test_history_window_counts():
    history=ScheduleHistory(SimpleNamespace(transaction=transaction))
    assert history_window_counts(history,'task',start=0,end=100)=={'completed':1}


def test_history_window_durations():
    history=ScheduleHistory(SimpleNamespace(transaction=transaction))
    assert history_window_durations(history,'task',start=0,end=100)==(5,)


def test_history_window_success_ratio():
    history=ScheduleHistory(SimpleNamespace(transaction=transaction))
    assert history_window_success_ratio(history,'task',start=0,end=100)==1


def test_history_window_report():
    history=ScheduleHistory(SimpleNamespace(transaction=transaction))
    assert history_window_report(history,'task',start=0,end=100)['mean_duration']==5


def test_history_window_slow_runs():
    history=ScheduleHistory(SimpleNamespace(transaction=transaction))
    assert len(history_window_slow_runs(history,'task',minimum_seconds=5,start=0,end=100))==1


def test_history_window_failure_ids():
    history=ScheduleHistory(SimpleNamespace(transaction=transaction))
    assert history_window_failure_ids(history,'task',start=0,end=100)==()


def test_history_window_running_ids():
    history=ScheduleHistory(SimpleNamespace(transaction=transaction))
    assert history_window_running_ids(history,'task',start=0,end=100)==()


def test_history_window_last():
    history=ScheduleHistory(SimpleNamespace(transaction=transaction))
    assert history_window_last(history,'task',start=0,end=100)['id']=='a'


def test_history_window_require_success():
    history=ScheduleHistory(SimpleNamespace(transaction=transaction))
    assert history_window_require_success(history,'task',start=0,end=100)==1
