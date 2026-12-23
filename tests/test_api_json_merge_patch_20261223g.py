import pytest
from pyweb import api_json_merge_patch as m
def test_rfc_merge():
    a={"a":{"b":1,"c":2},"d":[1,2]}
    p={"a":{"b":None,"x":3},"d":[4]}
    assert m.merge_patch(a,p)=={"a":{"c":2,"x":3},"d":[4]}
    assert a["a"]["b"]==1
    assert m.merge_patch(a,0)==0
def test_policy():
    with pytest.raises(PermissionError):m.authorized_merge({"admin":True},{"admin":None},"user",lambda actor,path:path!=("admin",))
    assert m.merge_patch_preview({"x":1},{"x":2})["paths"]==(("x",),)
