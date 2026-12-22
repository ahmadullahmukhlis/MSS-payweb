import json
import pytest
from pyweb.cli_project_summary import (starter_path_requirements,starter_path_state,starter_readiness,starter_missing_paths,starter_invalid_paths,starter_readiness_summary,require_starter_readiness,starter_readiness_changes,starter_readiness_exit_code,starter_readiness_json)

def test_requirements():
    with pytest.raises(ValueError):
        starter_path_requirements(["../secret"])

def test_state(tmp_path):
    (tmp_path/"app").mkdir()
    assert starter_path_state(tmp_path,"app","directory")=="ready"

def test_readiness(tmp_path):
    (tmp_path/"app.py").touch()
    assert starter_readiness(tmp_path,files=["app.py","other.py"])=={"app.py":"ready","other.py":"missing"}

def test_missing():
    assert starter_missing_paths({"x":"missing"})==("x",)

def test_invalid():
    assert starter_invalid_paths({"x":"outside"})==("x",)

def test_summary():
    assert starter_readiness_summary({"x":"ready"})["ready"]==1

def test_require():
    with pytest.raises(ValueError):
        require_starter_readiness({"x":"missing"})

def test_changes():
    assert starter_readiness_changes({"x":"missing"},{"x":"ready"})=={"x":("missing","ready")}

def test_exit():
    assert starter_readiness_exit_code({"x":"ready"})==0

def test_json():
    assert json.loads(starter_readiness_json({"x":"ready"}))["summary"]["total"]==1
