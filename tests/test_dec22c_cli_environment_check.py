import pytest
from pyweb.cli_environment_check import (feature_requirements,feature_setting_present,feature_missing_settings,feature_environment_report,feature_environment_ready,require_feature_environment,feature_environment_summary,feature_environment_changes,feature_required_setting_names,feature_environment_json)

def test_groups():
    assert feature_requirements({"mail":["KEY","KEY"]})=={"mail":("KEY",)}

def test_presence():
    assert not feature_setting_present({"KEY":" "},"KEY")

def test_missing():
    assert feature_missing_settings({},["X"])==("X",)

def test_report():
    assert feature_environment_report({"X":"secret"},{"a":["X"]})["a"]["ready"]

def test_ready():
    assert not feature_environment_ready({},{"a":["X"]})

def test_require():
    with pytest.raises(ValueError):
        require_feature_environment({},{"a":["X"]})

def test_summary():
    assert feature_environment_summary({},{"a":["X"]})["blocked"]==("a",)

def test_changes():
    assert feature_environment_changes({},{"X":"yes"},{"a":["X"]})["a"]["added"]==("X",)

def test_names():
    assert feature_required_setting_names({"a":["X"],"b":["X","Y"]})==("X","Y")

def test_json_redaction():
    assert "secret" not in feature_environment_json({"X":"secret"},{"a":["X"]})
