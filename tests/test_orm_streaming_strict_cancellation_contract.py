from types import SimpleNamespace
import pytest
from pyweb.orm_query_streaming import stream

def test_cancel_contract():
    async def cancel():return False
    for callback in (cancel,lambda:1):
        with pytest.raises(TypeError):list(stream(None,cancelled=callback))
    assert list(stream(None,cancelled=lambda:True))==[]

def test_close_on_invalid_cancellation():
    closed=[]
    class Result:
        def __iter__(self):return iter([1,2])
        def close(self):closed.append(True)
    query=SimpleNamespace(_select=lambda:SimpleNamespace(execution_options=lambda **kw:None),session=SimpleNamespace(scalars=lambda stmt:Result()))
    decisions=iter([False,False,1])
    with pytest.raises(TypeError):list(stream(query,cancelled=lambda:next(decisions)))
    assert closed==[True]
