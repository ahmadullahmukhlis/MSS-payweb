import subprocess
from unittest.mock import Mock
import pytest
from pyweb.quality import run_quality
from pyweb.cli import main

@pytest.fixture
def project(tmp_path,monkeypatch):
    (tmp_path/"pyproject.toml").touch()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("pyweb.quality.find_spec",lambda name:True)
    run=Mock(return_value=subprocess.CompletedProcess([],0))
    monkeypatch.setattr("pyweb.quality.subprocess.run",run)
    return tmp_path,run

@pytest.mark.parametrize("mode",["check","lint","format"])
def test_default_omits_timeout(project,mode):
    root,run=project
    assert run_quality(mode,root=root)==0
    assert all(c.kwargs=={"cwd":root,"check":False} for c in run.call_args_list)

@pytest.mark.parametrize("mode",["check","lint","format"])
def test_explicit_timeout(project,mode):
    root,run=project
    assert run_quality(mode,root=root,timeout=15)==0
    assert all(c.kwargs["timeout"]==15 for c in run.call_args_list)

@pytest.mark.parametrize("command",["quality:check","lint","format"])
def test_cli_timeout_propagation(project,command):
    root,run=project
    assert main([command,"--timeout","5"])==0
    assert all(c.kwargs["timeout"]==5 for c in run.call_args_list)

def test_timeout_exit_is_sanitized(project,capsys):
    root,run=project
    run.side_effect=subprocess.TimeoutExpired(["private-argument"],5)
    assert main(["quality:check","--timeout","5"])==124
    error=capsys.readouterr().err
    assert "timed out" in error and "private-argument" not in error
    run.assert_called_once()
