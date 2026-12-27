from unittest.mock import Mock
import json,stat
import pytest
from pyweb.dusk_artifacts import capture_failure
def test_private_artifacts(tmp_path):
    browser=Mock()
    browser.page.screenshot.return_value=b"png"
    with pytest.raises(RuntimeError):
        with capture_failure(browser,tmp_path,screenshot=True):
            browser.page.on.call_args.args[1](Mock(type="error"))
            raise RuntimeError("original")
    files=list(tmp_path.iterdir())
    assert len(files)==2
    for path in files:assert stat.S_IMODE(path.stat().st_mode)==0o600
    assert json.loads(next(tmp_path.glob("*.json")).read_text())=={"console_types":["error"]}
    assert next(tmp_path.glob("*.png")).read_bytes()==b"png"
def test_oversized_capture(tmp_path):
    browser=Mock()
    browser.page.screenshot.return_value=b"x"*(8388609)
    with pytest.raises(ValueError,match="original"):
        with capture_failure(browser,tmp_path,screenshot=True):raise ValueError("original")
    assert len(list(tmp_path.glob("*.json")))==1
    assert not list(tmp_path.glob("*.png"))
