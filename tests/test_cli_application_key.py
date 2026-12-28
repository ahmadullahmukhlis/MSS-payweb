import os
import stat
import pytest
from dotenv import dotenv_values
from pyweb.cli_application_key import generate_application_key


def test_private_key_generation(tmp_path):
    path=tmp_path/".env"
    path.write_text("APP_NAME=demo\nAPP_KEY=\nDB_HOST=localhost\n")
    path.chmod(0o644)
    generate_application_key(path,lambda:"example_key=")
    assert dotenv_values(path)=={"APP_NAME":"demo","APP_KEY":"example_key=","DB_HOST":"localhost"}
    if os.name=="posix":
        assert stat.S_IMODE(path.stat().st_mode)==0o600
    assert not list(tmp_path.glob(".env-key-*"))


@pytest.mark.parametrize("text",[
    "APP_KEY=existing\n",
    "export APP_KEY=existing\n",
    "APP_KEY=\nAPP_KEY=existing\n",
    "APP_KEY=existing\nAPP_KEY=\n",
    "APP_KEY\n",
    "APP_KEY='unterminated\n",
])
def test_reject_existing_or_ambiguous_key(tmp_path,text):
    path=tmp_path/".env"
    path.write_text(text)
    with pytest.raises(ValueError):
        generate_application_key(path,lambda:"new_key=")
    assert path.read_text()==text


def test_missing_key_with_comment(tmp_path):
    path=tmp_path/".env"
    path.write_text("# APP_KEY=not-a-setting\nAPP_NAME=demo\n")
    generate_application_key(path,lambda:"new_key=")
    assert dotenv_values(path)["APP_KEY"]=="new_key="


def test_reject_unsafe_key_target(tmp_path):
    target=tmp_path/"target"
    target.write_text("APP_KEY=\n")
    path=tmp_path/".env"
    try:
        path.symlink_to(target)
    except (OSError,NotImplementedError):
        pytest.skip("Symlinks not available")
    with pytest.raises(ValueError):
        generate_application_key(path,lambda:"new_key=")
    assert target.read_text()=="APP_KEY=\n"
    path.unlink()
    os.link(target,path)
    with pytest.raises(ValueError):
        generate_application_key(path,lambda:"new_key=")
    assert target.read_text()=="APP_KEY=\n"


def test_invalid_generated_key_does_not_modify_env(tmp_path):
    path=tmp_path/".env"
    path.write_text("APP_KEY=\n")
    with pytest.raises(ValueError):
        generate_application_key(path,lambda:"invalid\nsetting")
    assert path.read_text()=="APP_KEY=\n"
