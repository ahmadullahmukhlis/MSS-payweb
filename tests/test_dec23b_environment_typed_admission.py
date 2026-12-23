from pyweb.config_environment_overlay import *

def test_env_decimal():
    assert str(env_decimal("1.25"))=="1.25"

def test_env_choice():
    assert env_choice("prod",["prod","dev"])=="prod"

def test_env_json():
    assert env_json('{"a":1}')=={"a":1}

def test_env_integer_range():
    assert env_integer_range("42",1,100)==42

def test_env_nonblank():
    assert env_nonblank(" abc ")==" abc "

def test_env_key_map():
    assert env_key_map(["db.host"],"APP_")=={"db.host":"APP_DB__HOST"}

def test_env_unknown():
    assert env_unknown({"APP_A":"1","APP_B":"2"},["a"],"APP_")==("APP_B",)

def test_env_typed_defaults():
    assert env_typed_defaults({"PORT":"5"},{"port":2},{"port":env_integer})=={"port":5}

def test_env_source_report():
    assert env_source_report({"A":"secret"},["a","b"])=={"a":"environment","b":"default"}

def test_env_require_known():
    assert env_require_known({"APP_A":"1"},["a"],"APP_")=={"a":"environment"}
