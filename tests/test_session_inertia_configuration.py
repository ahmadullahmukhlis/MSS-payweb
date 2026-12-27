import pytest
from pyweb.inertia_extras import SessionInertia


@pytest.mark.parametrize("method,value,attribute,expected", [
    ("with_version", "v2", "version", "v2"),
    ("with_asset", "/new.js", "asset_url", "/new.js"),
    ("with_history_encryption", True, "encrypt_history", True),
])
def test_config_preserves_session_adapter(method, value, attribute, expected):
    flash = object()
    original = SessionInertia(flash, bags=("login",))
    result = getattr(original, method)(value)
    assert isinstance(result, SessionInertia)
    assert result.flash is flash
    assert result.bags == original.bags
    assert getattr(result, attribute) == expected
    assert getattr(original, attribute) != expected


def test_renderer_preserves_session_adapter():
    original = SessionInertia(object(), bags=("login",))
    renderer = lambda page: None
    result = original.with_renderer(renderer)
    assert isinstance(result, SessionInertia)
    assert result.ssr is renderer
    assert result.flash is original.flash
    assert original.ssr is None


def test_shared_callbacks_preserve_session_adapter():
    original = SessionInertia(object(), shared=lambda req: {"a": 1})
    result = original.with_shared(lambda req: {"b": 2})
    assert isinstance(result, SessionInertia)
    assert result.flash is original.flash
    assert result.shared(None) == {"a": 1, "b": 2}
    assert original.shared(None) == {"a": 1}
