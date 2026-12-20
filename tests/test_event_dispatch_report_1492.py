import pytest
from pyweb.event_dispatch_report import dispatch_report
def test_report():
    seen=[]
    def bad(value): raise RuntimeError("private")
    report=dispatch_report([("a",seen.append),("b",bad),("c",seen.append)],5)
    assert seen==[5,5]
    assert report[0].succeeded
    assert not report[1].succeeded
    assert report[1].error_type=="RuntimeError"
    assert "private" not in repr(report)
    with pytest.raises(ValueError): dispatch_report([("",bad)],5)
