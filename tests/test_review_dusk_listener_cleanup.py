from unittest.mock import Mock
import pytest
from pyweb.dusk_artifacts import capture_failure

def test_original_failure_preserved(tmp_path):
    browser=Mock()
    browser.page.remove_listener.side_effect=RuntimeError("cleanup")
    with pytest.raises(ValueError,match="original"):
        with capture_failure(browser,tmp_path):raise ValueError("original")

def test_cleanup_failure_propagates_on_success(tmp_path):
    browser=Mock()
    browser.page.remove_listener.side_effect=RuntimeError("cleanup")
    with pytest.raises(RuntimeError,match="cleanup"):
        with capture_failure(browser,tmp_path):pass
