import pytest
from pyweb import cli_safe_subprocess_execution as m
from unittest.mock import patch
from types import SimpleNamespace
from pathlib import Path

def test_validate_argv():
    with pytest.raises(ValueError):m.validate_argv(["a","\x00"])

def test_validate_timeout():
    with pytest.raises(ValueError):m.validate_timeout(float("nan"))

def test_resolve_executable():
    with pytest.raises(PermissionError):m.resolve_executable(["python"],["/usr/bin/python"])

def test_resolve_workdir(tmp_path):
    assert m.resolve_workdir(tmp_path,tmp_path)==tmp_path.resolve()

def test_command_plan(tmp_path):
    assert m.command_plan(["/usr/bin/echo","hello"],cwd=tmp_path,root=tmp_path,allowed=["/usr/bin/echo"])["timeout"]==30

def test_run_checked(tmp_path):
    with patch.object(m,"run_command",return_value=0):assert m.run_checked(["/usr/bin/echo"],cwd=tmp_path,root=tmp_path,allowed=["/usr/bin/echo"])==0

def test_require_success():
    with pytest.raises(RuntimeError):m.require_success(1)

def test_run_required():
    with patch.object(m,"run_checked",return_value=0):assert m.run_required(["a"])==0

def test_exit_report():
    assert m.exit_report(-9)["signal"]==9

def test_run_report():
    with patch.object(m,"run_checked",side_effect=m.subprocess.TimeoutExpired("a",1)):assert m.run_report(["a"])["timed_out"]
