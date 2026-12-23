import os
import sys
from pathlib import Path
import pytest
from pyweb.process_bounded_capture import capture_command, ProcessBudgetExceeded

pytestmark = pytest.mark.skipif(os.name != "posix", reason="POSIX capture")


def execute(tmp_path, code, **options):
    executable = str(Path(sys.executable).resolve())
    return capture_command([executable, "-c", code], cwd=tmp_path, root=tmp_path,
                           allowed=[executable], **options)


def test_separate_binary_streams_and_private_report(tmp_path):
    result = execute(tmp_path, "import os; os.write(1,b'private\\xff'); os.write(2,b'error')")
    assert result.stdout == b"private\xff" and result.stderr == b"error"
    assert result.report()["stdout_bytes"] == 8
    assert "private" not in repr(result) and "private" not in repr(result.report())
    assert result.require_success() is result


def test_nonzero_and_timeout(tmp_path):
    result = execute(tmp_path, "raise SystemExit(7)")
    assert result.returncode == 7 and not result.success
    with pytest.raises(RuntimeError, match="Command failed"):
        result.require_success()
    with pytest.raises(TimeoutError):
        execute(tmp_path, "import time; time.sleep(5)", timeout=0.1)


def test_exact_and_combined_budget(tmp_path):
    assert execute(tmp_path, "import os; os.write(1,b'1234')", max_output_bytes=4).stdout == b"1234"
    with pytest.raises(ProcessBudgetExceeded):
        execute(tmp_path, "import os; os.write(1,b'12345')", max_output_bytes=4)
    with pytest.raises(ProcessBudgetExceeded):
        execute(tmp_path, "import os; os.write(1,b'123'); os.write(2,b'456')", max_output_bytes=5)
    with pytest.raises(ProcessBudgetExceeded):
        execute(tmp_path, "import os; os.write(2,b'123')", max_output_bytes=10, max_stream_bytes=2)


def test_explicit_environment(tmp_path, monkeypatch):
    monkeypatch.setenv("PYWEB_SECRET", "should-not-inherit")
    result = execute(tmp_path, "import os; print(os.getenv('PYWEB_SECRET'),os.getenv('ALLOWED'))",
                     environment={"ALLOWED":"yes", "IGNORED":"no"}, environment_names=["ALLOWED"])
    assert result.stdout.strip() == b"None yes"


def test_allowlist_and_root(tmp_path):
    executable = str(Path(sys.executable).resolve())
    with pytest.raises(PermissionError):
        capture_command([executable,"-c","pass"], cwd=tmp_path,root=tmp_path,allowed=["/bin/false"])
    child = tmp_path / "child"
    child.mkdir()
    with pytest.raises(ValueError):
        capture_command([executable,"-c","pass"],cwd=tmp_path,root=child,allowed=[executable])
