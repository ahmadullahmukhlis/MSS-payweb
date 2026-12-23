import pytest
from pyweb import config_env_example_sync as m
def test_plan_apply(tmp_path):
    schema={"APP_ENV":"local","API_KEY":""}
    plan=m.plan_example(tmp_path,schema)
    assert plan["missing"]==("APP_ENV","API_KEY")
    digest=m.apply_example(tmp_path,schema,expected_digest=None)
    assert m.read_example(tmp_path)==(schema,digest)
    with pytest.raises(RuntimeError):m.apply_example(tmp_path,schema,expected_digest=None)
    assert not (tmp_path/".env").exists()
def test_duplicate():
    with pytest.raises(ValueError):m.parse_example("A=1\nA=2")
