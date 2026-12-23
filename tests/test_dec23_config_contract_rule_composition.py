import pytest
from pyweb import config_cache as c


def test_composable_config_rules():
    integer = c.config_type_rule(int)
    positive = c.config_range_rule(1, 10)
    assert c.config_nullable_rule(integer)(None)
    assert not c.config_nullable_rule(integer)(True)
    assert c.config_all_rules(integer, positive)(5)
    assert not c.config_all_rules(integer, positive)(0)
    assert c.config_any_rule(integer, c.config_type_rule(str))("test")
    assert c.config_not_rule(integer)(True)
    assert not c.config_not_rule(lambda x: 1)(0)
    assert c.config_text_length_rule(1, 2)("اب")
    assert not c.config_text_bytes_rule(2)("اب")
    assert c.config_array_rule(positive, minimum=1)([1, 2])
    assert not c.config_array_rule(positive)([1, True])
    assert c.config_object_rule({"a": integer})({"a": 1})
    assert not c.config_object_rule({"a": integer})({"a": 1, "b": 2})
    assert c.config_object_rule({"a": integer}, allow_extra=True)({"a": 1, "b": 2})
    assert c.config_unique_array_rule()([True, 1])
    assert not c.config_unique_array_rule()([{"a": 1}, {"a": 1}])
    assert c.config_finite_number_rule(0, 5)(2.5)
    assert not c.config_finite_number_rule(0, 5)(float("nan"))
    config = c.Config({"service": {"ports": [1, 2]}})
    assert c.config_require_contract(config, {"service": c.config_object_rule({"ports": c.config_array_rule(positive)})}) is config
    with pytest.raises(ValueError):
        c.config_array_rule(integer, maximum=-1)
    with pytest.raises(ValueError):
        c.config_all_rules()
