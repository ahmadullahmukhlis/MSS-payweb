import sys,pytest
from pyweb.cli_safe_subprocess_execution import run_command
def test_command(tmp_path):
    assert run_command([sys.executable,"-c","raise SystemExit(7)"],cwd=tmp_path)==7
    with pytest.raises(ValueError):run_command("echo unsafe",cwd=tmp_path)
