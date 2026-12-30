import pytest
from pyweb.filesystem import Storage


def test_bounded_line_queries_close_iterator(tmp_path,monkeypatch):
    disk=Storage(tmp_path)
    closed=[]
    def lines(*args,**kwargs):
        try:yield from ("first","second","third")
        finally:closed.append(True)
    monkeypatch.setattr(disk,"iter_lines",lines)
    assert disk.read_line("file",0)=="first"
    assert len(closed)==1
    assert disk.line_slice("file",0,1)==["first"]
    assert len(closed)==2
    assert disk.find_line("file",lambda line:line=="first")== (0,"first")
    assert len(closed)==3
    def fail(line):raise RuntimeError("predicate failed")
    with pytest.raises(RuntimeError,match="predicate failed"):
        disk.find_line("file",fail)
    assert len(closed)==4
