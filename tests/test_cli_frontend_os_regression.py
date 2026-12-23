from unittest.mock import Mock

from pyweb.cli import main


def test_dev_with_frontend_uses_module_os(monkeypatch, tmp_path):
    import os
    import subprocess
    import uvicorn

    monkeypatch.chdir(tmp_path)
    (tmp_path / "main.py").touch()
    frontend = tmp_path / "frontend"
    frontend.mkdir()
    (frontend / "package.json").write_text("{}")
    (frontend / "node_modules").mkdir()
    process = Mock()
    process.poll.return_value = 0
    popen = Mock(return_value=process)
    run = Mock()
    monkeypatch.setattr(subprocess, "Popen", popen)
    monkeypatch.setattr(uvicorn, "run", run)
    monkeypatch.setenv("PYWEB_TEST_ENV", "preserved")
    assert main(["dev", "--with-frontend"]) == 0
    assert popen.call_args.kwargs["env"]["PYWEB_TEST_ENV"] == "preserved"
    assert "PYWEB_API_URL" in popen.call_args.kwargs["env"]
    run.assert_called_once()
    process.wait.assert_called_once()
