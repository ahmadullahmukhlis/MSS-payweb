import pytest
from pyweb.ai_chat_turn_history_window import history_window_report
def m(role,content): return {"role":role,"content":content}
ROWS=[m("system","s"),m("user","old"),m("assistant","reply"),m("user","new")]
def report(rows=ROWS,**kw): return history_window_report(rows,**kw)["report"]
def test_original_count(): assert report()["input_messages"]==4
def test_dropped_count(): assert report(max_messages=2)["dropped_messages"]==2
def test_retained_count(): assert report(max_messages=2)["retained_messages"]==2
def test_utf8_bytes(): assert report([m("user","ک")])["input_bytes"]==2
def test_dropped_bytes(): assert report(max_messages=2)["dropped_bytes"]==8
def test_remaining_bytes(): assert report(max_messages=2,max_bytes=10)["remaining_bytes"]==6
def test_remaining_messages(): assert report(max_messages=5)["remaining_messages"]==1
def test_system_preserved(): assert report(max_messages=2)["system_retained"]
def test_turn_complete(): assert report([m("user","a"),m("assistant","b")])["latest_turn_complete"]
def test_privacy(): assert "old" not in repr(report()) and "reply" not in repr(report())
