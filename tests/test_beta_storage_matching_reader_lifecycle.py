import pytest
from pyweb.filesystem import Storage


def test_matching_line_queries_close_owned_iterator(tmp_path,monkeypatch):
    disk=Storage(tmp_path)
    closed=[]
    def lines(*args,**kwargs):
        try:yield from ("one","two","three")
        finally:closed.append(True)
    monkeypatch.setattr(disk,"iter_lines",lines)
    assert disk.matching_lines("file",lambda line:True,limit=1)==((0,"one"),)
    assert len(closed)==1
    assert disk.line_count_matching("file",lambda line:True)==3
    assert len(closed)==2
    def fail(line):raise RuntimeError("predicate failed")
    for helper in (disk.matching_lines,disk.line_count_matching):
        with pytest.raises(RuntimeError,match="predicate failed"):
            helper("file",fail)
        with pytest.raises(ValueError,match="Line budget exceeded"):
            helper("file",lambda line:False,max_lines=1)
    assert len(closed)==6
