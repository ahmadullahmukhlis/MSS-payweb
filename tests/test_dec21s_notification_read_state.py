import pytest
from datetime import datetime,timezone,timedelta
from pyweb import notification_read_state as n
T=datetime(2026,1,1,tzinfo=timezone.utc);N=T+timedelta(seconds=5)
A=n.ReadState(T);B=A.mark_read(N)
def test_inventory(): assert n.read_inventory({"a":A})=={"a":A}
def test_counts(): assert n.read_state_counts({"a":A,"b":B},N)=={"unread":1,"read":1}
def test_unread(): assert n.read_unread_ids({"a":A,"b":B},N)==("a",)
def test_mark():
    source={"a":A};assert n.read_mark_many(source,["a"],N)=={"a":B} and source["a"]==A
def test_clear(): assert n.read_clear_many({"a":B},["a"])=={"a":A}
def test_overdue(): assert n.read_overdue_ids({"a":A},N,timedelta(seconds=5))==("a",)
def test_latency(): assert n.read_latency_report({"a":B},N)=={"count":1,"mean_seconds":5,"maximum_seconds":5}
def test_documents(): assert n.read_documents({"a":A})=={"a":A.as_dict()}
def test_from(): assert n.read_from_documents(n.read_documents({"a":A}))=={"a":A}
def test_merge(): assert n.read_merge_inventory({"a":A},{"a":B})=={"a":B}
