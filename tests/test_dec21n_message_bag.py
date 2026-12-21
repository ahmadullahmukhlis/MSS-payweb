import json
import pytest
from pyweb.message_bag import MessageBag
from pyweb.validation import ValidationError


def bag():
    return MessageBag({"a.x": ["one", "two"], "b": ["one"]})


def test_fields_with_message():
    assert bag().fields_with_message("one") == ("a.x", "b")


def test_intersection():
    assert bag().intersection(MessageBag({"a.x": ["two"]})).as_dict() == {"a.x": ["two"]}


def test_subtract():
    assert bag().subtract(MessageBag({"a.x": ["one"]})).as_dict() == {"a.x": ["two"], "b": ["one"]}


def test_limit_per_field():
    assert bag().limit_per_field(1).count() == 2
    with pytest.raises(ValueError):
        bag().limit_per_field(True)


def test_limit_total():
    assert bag().limit_total(2).keys() == ("a.x",)
    assert bag().limit_total(0).is_empty()


def test_group_by_root():
    assert bag().group_by_root()["a"].keys() == ("a.x",)


def test_map_fields():
    assert bag().map_fields(lambda _: "merged").as_dict() == {"merged": ["one", "two"]}


def test_filter_fields():
    assert bag().filter_fields(lambda k, m: len(m) == 2).keys() == ("a.x",)
    with pytest.raises(TypeError):
        bag().filter_fields(lambda k, m: 1)


def test_json_budget():
    assert json.loads(bag().to_json()) == bag().as_dict()
    with pytest.raises(ValueError):
        bag().to_json(maximum=1)


def test_from_validation_error():
    assert MessageBag.from_validation_error(ValidationError({"a": ["required"]})).get("a") == ("required",)
