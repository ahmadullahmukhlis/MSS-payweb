from contextlib import contextmanager
from unittest.mock import Mock
from pyweb.pulse_watcher_metrics import WatcherMetrics
from pyweb.watcher_hooks import ACTIONS

def test_filtered_series_scope():
    kind,action=next((k,a) for k,items in ACTIONS.items() for a in items if any(a not in v for v in ACTIONS.values()))
    session=Mock()
    session.execute.return_value.all.return_value=[]
    class DB:
        @contextmanager
        def transaction(self):yield session
    report=WatcherMetrics(DB()).report(actions=[action],now=10000)
    assert report["series"]
    assert all(action in ACTIONS[r["kind"]] for r in report["series"])
