import pytest
from pyweb.request_input import RequestInput

def test_pointer_projection():
    source=RequestInput({"a/b":[None,{"id":2}]})
    result=source.select_pointers(["/a~1b/0","/a~1b/1"])
    assert result=={"/a~1b/0":None,"/a~1b/1":{"id":2}}
    result["/a~1b/1"]["id"]=9
    assert source.json_pointer("/a~1b/1/id")==2

@pytest.mark.parametrize("paths", [["/a","/a"],[1],"a"])
def test_invalid_projection(paths):
    with pytest.raises(ValueError):
        RequestInput({"a":1}).select_pointers(paths)

def test_missing_projection():
    with pytest.raises(KeyError):
        RequestInput({}).select_pointers(["/missing"])
