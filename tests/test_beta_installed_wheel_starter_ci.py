from pathlib import Path


def test_installed_wheel_ci_runs_starter_acceptance_in_clean_interpreter():
    workflow=(Path(__file__).resolve().parents[1]/".github/workflows/installed-project.yml").read_text()
    assert "/tmp/pyweb-installed-project/bin/python -I scripts/beta_starter_smoke.py" in workflow
    assert workflow.index("pip install dist/*.whl")<workflow.index("scripts/beta_starter_smoke.py")
