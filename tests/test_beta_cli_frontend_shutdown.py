import signal
import subprocess
from unittest.mock import Mock
from pyweb.cli import _stop_frontend


def test_frontend_shutdown_escalates_after_timeout(monkeypatch):
    process=Mock(pid=123)
    process.poll.return_value=None
    process.wait.side_effect=[subprocess.TimeoutExpired("npm",10),0]
    send=Mock()
    monkeypatch.setattr("pyweb.cli.os.killpg",send)
    _stop_frontend(process)
    assert [call.args for call in send.call_args_list]==[(123,signal.SIGTERM),(123,signal.SIGKILL)]
    assert process.wait.call_count==2


def test_frontend_shutdown_handles_exit_race(monkeypatch):
    process=Mock(pid=123)
    process.poll.return_value=None
    process.wait.return_value=0
    monkeypatch.setattr("pyweb.cli.os.killpg",Mock(side_effect=ProcessLookupError))
    _stop_frontend(process)
    process.wait.assert_called_once_with(timeout=10)
