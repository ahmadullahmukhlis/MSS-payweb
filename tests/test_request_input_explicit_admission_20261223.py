import pytest
from uuid import UUID
from pyweb.request_input import RequestInput


def test_required_array_and_object_are_detached():
    data = RequestInput({"array": [{"x": 1}], "object": {"y": [2]}})
    array = data.required_array("array")
    array[0]["x"] = 7
    obj = data.required_object("object")
    obj["y"].append(3)
    assert data.required_array("array") == [{"x": 1}]
    assert data.required_object("object") == {"y": [2]}
    with pytest.raises(KeyError):
        data.required_array("missing")
    with pytest.raises(ValueError):
        data.required_array("array", maximum=0)
    with pytest.raises(ValueError):
        data.required_object("array")


def test_numeric_accessors():
    data = RequestInput({"n": 0, "f": 1.25, "array": [1, 2.5], "flag": True, "bad": [False], "nan": float("nan"), "neg": -1})
    assert data.nonnegative_integer("n") == 0
    assert data.finite_number("f") == 1.25
    assert data.number_array("array") == [1, 2.5]
    for key in ("flag", "nan"):
        with pytest.raises(ValueError):
            data.finite_number(key)
    with pytest.raises(ValueError):
        data.number_array("bad")
    with pytest.raises(ValueError):
        data.nonnegative_integer("neg")


def test_uuid_and_nullable_string():
    key = "12345678-1234-4234-8234-123456789abc"
    data = RequestInput({"ids": [key], "text": None, "bad": 1, "invalid": ["abc"]})
    assert data.uuid_array("ids") == [UUID(key)]
    assert data.nullable_string("text") is None
    with pytest.raises(ValueError):
        data.nullable_string("bad")
    with pytest.raises(ValueError):
        data.uuid_array("invalid")


def test_field_group_admission_uses_presence_not_truthiness():
    data = RequestInput({"a": None, "b": False})
    assert data.require_all_or_none("a", "b") == {"a": None, "b": False}
    assert data.require_all_or_none("c", "d") == {}
    assert data.at_least_one_of("a", "c") == {"a": None}
    assert data.forbid_fields("c") is data
    for action in (lambda: data.require_all_or_none("a", "c"),
                   lambda: data.at_least_one_of("c"),
                   lambda: data.forbid_fields("b"),
                   lambda: data.at_least_one_of()):
        with pytest.raises(ValueError):
            action()
