import pytest
from pyweb.request_input import RequestInput


def test_nested_path_selection_validates_shape_and_preserves_copies():
    request=RequestInput({"user":{"items":[{"name":"Ada"}]}})
    for helper in (request.path,request.has_path,request.required_path):
        for invalid in ("", 1, {}, [], ["user", []], ["user", True]):
            with pytest.raises(ValueError,match="Invalid input path"):
                helper(invalid)
    assert request.path("user.items.0.name")=="Ada"
    assert request.required_path(["user","items",0,"name"])=="Ada"
    assert request.has_path(("user","items",0))
    assert not request.has_path("user.missing")
    assert request.path("user.missing",3)==3
    with pytest.raises(KeyError):
        request.required_path("user.missing")
    assert request.path(None)==request.all()
    copy=request.path("user.items")
    copy.clear()
    assert request.path("user.items.0.name")=="Ada"
