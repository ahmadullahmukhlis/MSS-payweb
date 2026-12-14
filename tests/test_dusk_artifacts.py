from types import SimpleNamespace
from unittest.mock import MagicMock
import json,pytest
from pyweb.dusk_artifacts import capture_failure
def test_capture_preserves_original_failure(tmp_path):
    page=MagicMock();browser=SimpleNamespace(page=page)
    with pytest.raises(RuntimeError,match="original"):
        with capture_failure(browser,tmp_path):
            handler=page.on.call_args.args[1]
            handler(SimpleNamespace(type="error",text="secret"))
            raise RuntimeError("original")
    result=json.loads(next(tmp_path.glob("*.json")).read_text())
    assert result=={"console_types":["error"]}
    page.screenshot.assert_not_called()
    page.remove_listener.assert_called_once()
def test_reject_unsafe_label(tmp_path):
    with pytest.raises(ValueError):
        with capture_failure(None,tmp_path,label="../escape"):pass
