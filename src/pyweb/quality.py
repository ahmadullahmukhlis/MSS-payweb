"""Pint-inspired project formatting and linting using optional Ruff."""
from importlib.util import find_spec
from pathlib import Path
import subprocess
import sys


def run_quality(mode, *, root='.', paths=(), check=False, fix=False, timeout=None):
    if mode not in ('format', 'lint', 'check') or type(check) is not bool or type(fix) is not bool:
        raise ValueError('Invalid quality options')
    if (check and mode != 'format') or (fix and mode != 'lint'):
        raise ValueError('Invalid flags for quality mode')
    if timeout is not None and (type(timeout) is not int or not 1 <= timeout <= 3600):
        raise ValueError('Invalid quality timeout')
    root = Path(root).resolve()
    if not (root / 'pyproject.toml').is_file():
        raise ValueError('Run inside a Python project with pyproject.toml')
    targets = []
    for value in paths or ('.',):
        path = (root / value).resolve(strict=True)
        if not path.is_relative_to(root):
            raise ValueError('Quality paths must remain inside the project')
        targets.append(str(path))
    if find_spec('ruff') is None:
        raise ValueError('Install Ruff with: python -m pip install "mss-pyweb[quality]"')
    common = ['--force-exclude', '--no-cache']
    def run(command, options):
        kwargs = dict(cwd=root, check=False)
        if timeout is not None:
            kwargs["timeout"] = timeout
        return subprocess.run([sys.executable, '-m', 'ruff', command, *options, *common, *targets],
                              **kwargs).returncode
    def lint(apply):
        return run('check', ['--fix' if apply else '--no-fix', '--no-fix-only', '--no-unsafe-fixes'])
    if mode == 'format':
        return run('format', ['--check'] if check else [])
    if mode == 'lint':
        return lint(fix)
    lint_code = lint(False)
    format_code = run('format', ['--check'])
    return lint_code if lint_code else format_code
