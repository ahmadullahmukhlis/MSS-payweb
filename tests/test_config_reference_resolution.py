import os
import pytest
from pyweb.config_reference_resolution import resolve_config


def ref(key):
    return "$" + "{" + key + "}"


def test_resolution_and_override():
    result = resolve_config({"APP_NAME": ref("NAME") + " $$", "NAME": "old"},
                            {"NAME": "MSS"})
    assert result.values["APP_NAME"] == "MSS $"
    assert result.settings().name == "MSS $"


def test_taint_transitive_and_no_value_repr():
    r = resolve_config({"SECRET": "private", "B": "x" + ref("SECRET"), "C": ref("B"),
                        "PUBLIC": "$" + ref("SECRET")}, secret_keys=["SECRET"])
    assert r.public_snapshot() == {"SECRET": "[redacted]", "B": "[redacted]",
                                   "C": "[redacted]", "PUBLIC": ref("SECRET")}
    assert "private" not in repr(r)


@pytest.mark.parametrize("data", [
    {"A": ref("UNKNOWN")}, {"A": ref("A")}, {"A": ref("B"), "B": ref("A")},
    {"A": "$NAME"}, {"A": ref("bad")}, {"A": 5},
])
def test_invalid(data):
    with pytest.raises(ValueError):
        resolve_config(data)


def test_depth_cache_does_not_bypass_budget():
    with pytest.raises(ValueError, match="depth"):
        resolve_config({"C": "x", "B": ref("C"), "A": ref("B")}, max_depth=2)


def test_expansion_utf8_and_total():
    with pytest.raises(ValueError, match="value"):
        resolve_config({"A": "éé"}, max_value_bytes=3)
    with pytest.raises(ValueError, match="inventory"):
        resolve_config({"A": "abc", "B": ref("A")}, max_total_bytes=5)


def test_immutable_and_no_environment_changes(monkeypatch):
    monkeypatch.setenv("APP_NAME", "outer")
    r = resolve_config({"APP_NAME": "inner"})
    assert os.environ["APP_NAME"] == "outer"
    with pytest.raises(TypeError):
        r.values["APP_NAME"] = "changed"
