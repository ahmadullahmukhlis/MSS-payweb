# Isolated installed package import smoke check

Run with a fresh virtual environment interpreter after installing the distribution. Python isolated mode excludes the current directory and user site. Only import trusted package modules, because imports execute code. This is not a full package functionality test.

Run `pytest tests/test_release_installed_import_smoke.py`.
