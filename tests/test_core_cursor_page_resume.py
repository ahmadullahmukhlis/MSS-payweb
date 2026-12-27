import pytest
from pyweb.http_cursor_paginator import *
from pyweb.http_cursor_paginator import _query
def test_controls():
    with pytest.raises(ValueError):_query([("a","b\n")],CursorPolicy())
def test_query_budget():
    with pytest.raises(ValueError):_query([("a","x"*2048)]*5,CursorPolicy())
def test_checkpoint():
    assert cursor_checkpoint(CursorPage((1,),1,"next",30))=={"next_cursor":"next","page":1,"wire_bytes":30}
def test_terminal_resume():
    assert list(cursor_resume(None,"/x",CursorPage((),1)))==[]
def test_conflicting_resume():
    with pytest.raises(ValueError):list(cursor_resume(None,"/x",CursorPage((),1,"x"),initial_cursor="y"))
