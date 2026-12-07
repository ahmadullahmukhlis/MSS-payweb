import importlib.util
import subprocess
import sys
from pathlib import Path
from unittest.mock import Mock

import pytest
from pyweb.quality import run_quality
from pyweb.cli import main
from pyweb.scaffold import new_project


@pytest.fixture
def project(tmp_path):
    (tmp_path / 'pyproject.toml').write_text('[project]\nname="demo"\nversion="0.1"\n')
    (tmp_path / 'sample.py').write_text('import os\nx=1\n')
    return tmp_path


@pytest.fixture
def runner(monkeypatch):
    monkeypatch.setattr('pyweb.quality.find_spec', lambda name: object())
    call = Mock(return_value=subprocess.CompletedProcess([], 0))
    monkeypatch.setattr('pyweb.quality.subprocess.run', call)
    return call


def test_check_invokes_both_read_only_commands(project, runner):
    runner.side_effect = [subprocess.CompletedProcess([], 1), subprocess.CompletedProcess([], 0)]
    assert run_quality('check', root=project, paths=['sample.py']) == 1
    calls = [c.args[0] for c in runner.call_args_list]
    assert calls[0][:4] == [sys.executable, '-m', 'ruff', 'check']
    assert '--no-fix' in calls[0] and '--no-unsafe-fixes' in calls[0]
    assert calls[1][3:5] == ['format', '--check']
    assert all('--force-exclude' in call and call[-1] == str(project / 'sample.py') for call in calls)
    assert all(c.kwargs == {'cwd': project, 'check': False} for c in runner.call_args_list)


def test_explicit_safe_fixes_and_format(project, runner):
    assert run_quality('lint', root=project, fix=True) == 0
    args = runner.call_args.args[0]
    assert '--fix' in args and '--no-unsafe-fixes' in args
    assert run_quality('format', root=project) == 0
    assert '--check' not in runner.call_args.args[0]


def test_reject_external_and_invalid_paths(project, runner, tmp_path):
    outside = tmp_path.parent / (tmp_path.name + '-outside.py')
    outside.write_text('x=1\n')
    try:
        (project / 'linked.py').symlink_to(outside)
        for path in (str(outside), 'linked.py'):
            with pytest.raises(ValueError):run_quality('format', root=project, paths=[path])
        with pytest.raises(FileNotFoundError):run_quality('format', root=project, paths=['missing.py'])
        with pytest.raises(ValueError):run_quality('check', root=project, fix=True)
        runner.assert_not_called()
    finally:outside.unlink()


def test_missing_optional_dependency(project, monkeypatch):
    monkeypatch.setattr('pyweb.quality.find_spec', lambda name: None)
    with pytest.raises(ValueError, match='mss-pyweb'):
        run_quality('check', root=project)


def test_cli_propagates_status(project, runner, monkeypatch):
    monkeypatch.chdir(project)
    runner.return_value=subprocess.CompletedProcess([], 1)
    assert main(['format','--check','sample.py']) == 1
    assert main(['lint','--fix','sample.py']) == 1
    assert main(['quality:check','sample.py']) == 1


def test_generated_project_configuration(tmp_path, monkeypatch):
    import tomllib
    monkeypatch.chdir(tmp_path)
    root=new_project('demo','api')
    data=tomllib.loads((root/'pyproject.toml').read_text())
    assert data['tool']['ruff']['target-version']=='py311'
    assert 'storage' in data['tool']['ruff']['extend-exclude']
    assert any(dep.startswith('ruff') for dep in data['dependency-groups']['dev'])


@pytest.mark.skipif(importlib.util.find_spec('ruff') is None, reason='Optional Ruff engine unavailable')
def test_real_ruff_workflow(project):
    source=project/'sample.py'
    original=source.read_bytes()
    assert run_quality('check', root=project, paths=['sample.py']) == 1
    assert source.read_bytes()==original
    assert run_quality('lint', root=project, paths=['sample.py'], fix=True)==0
    assert run_quality('format', root=project, paths=['sample.py'])==0
    assert source.read_text()=='x = 1\n'
    assert run_quality('check', root=project, paths=['sample.py'])==0
