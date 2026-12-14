import runpy
from pathlib import Path
def test_verifier_exposes_callable():
    path=Path(__file__).resolve().parents[1]/"scripts/check_companion_wheels.py"
    assert callable(runpy.run_path(str(path))["verify"])
