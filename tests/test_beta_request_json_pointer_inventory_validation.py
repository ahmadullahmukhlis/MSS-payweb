import pytest
from pyweb.request_input import RequestInput


def test_pointer_projection_validates_all_syntax_before_lookup():
    request=RequestInput({"items":[{"name":"Ada"}],"a/b":None,"tilde~key":7})
    with pytest.raises(ValueError,match="Invalid JSON Pointer"):
        request.select_pointers(["/missing","bad"])
    with pytest.raises(ValueError,match="JSON Pointer depth exceeded"):
        request.select_pointers(["/missing","/a"*129])
    with pytest.raises(KeyError):
        request.select_pointers(["/missing","/items"])
    selected=request.select_pointers(["/items/0/name","/a~1b","/tilde~0key"])
    assert selected=={"/items/0/name":"Ada","/a~1b":None,"/tilde~0key":7}
    snapshot=request.select_pointers([""])
    snapshot[""]["items"].clear()
    assert request.json_pointer("/items/0/name")=="Ada"
