import pytest
from pyweb.request_input import RequestInput

def test_pointer_states():
    data=RequestInput({"a":[None,False]})
    assert data.pointer_states(["/a/0","/a/1","/a/2",""])=={
        "/a/0":"null","/a/1":"present","/a/2":"missing","":"present"}

@pytest.mark.parametrize("pointers",[["/a","/a"],["/~2"],[1]])
def test_invalid_pointer_states(pointers):
    with pytest.raises(ValueError):
        RequestInput({}).pointer_states(pointers)
