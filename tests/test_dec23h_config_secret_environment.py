import pytest
from pyweb.config_secret_environment import *

@pytest.fixture
def root(tmp_path):
    path=tmp_path/"key";path.write_text("abc\n");path.chmod(0o600)
    return tmp_path
def test_keys():
    assert environment_secret_keys(["TOKEN"])==("TOKEN",)
    with pytest.raises(ValueError): environment_secret_keys(["TOKEN_FILE"])
def test_plan():
    assert environment_secret_plan({"TOKEN_FILE":"key"},["TOKEN"])=={"TOKEN":"file"}
    with pytest.raises(ValueError): environment_secret_plan({"TOKEN":"x","TOKEN_FILE":"key"},["TOKEN"])
def test_filename():
    assert environment_secret_filename("key")=="key"
    with pytest.raises(ValueError): environment_secret_filename("../key")
def test_inline():
    assert environment_secret_inline("abc")=="abc"
    with pytest.raises(ValueError): environment_secret_inline("abc",maximum=2)
def test_resolve(root):
    assert resolve_environment_secrets({"TOKEN_FILE":"key"},root,["TOKEN"])["TOKEN"]=="abc"
def test_apply(root):
    source={"TOKEN_FILE":"key","DEBUG":"0"}
    assert apply_environment_secrets(source,root,["TOKEN"])=={"TOKEN":"abc","DEBUG":"0"}
    assert "TOKEN_FILE" in source
def test_report():
    assert environment_secret_report({"TOKEN_FILE":"key"},["TOKEN"])=={"sources":{"TOKEN":"file"},"configured":1}
def test_redaction():
    assert environment_secret_redaction({"TOKEN":"abc","TOKEN_FILE":"key"},["TOKEN"])=={"TOKEN":"[REDACTED]","TOKEN_FILE":"[REDACTED]"}
def test_required(root):
    with pytest.raises(ValueError): environment_secret_required({},root,["TOKEN"])
def test_changes():
    assert environment_secret_source_changes({},{"TOKEN_FILE":"key"},["TOKEN"])=={"TOKEN":{"before":"missing","after":"file"}}
def test_inline_denied(root):
    with pytest.raises(PermissionError): resolve_environment_secrets({"TOKEN":"abc"},root,["TOKEN"])
