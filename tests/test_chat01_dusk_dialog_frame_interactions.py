from unittest.mock import Mock
import pytest
from pyweb.dusk_interactions import InteractiveBrowser
def test_dialog():
    page=Mock()
    browser=InteractiveBrowser(page,"http://localhost:8000",expect=Mock())
    dialog=Mock(message="Confirm")
    def trigger(b):
        page.on.call_args.args[1](dialog)
    assert browser.accept_dialog(trigger,message="Confirm") is browser
    dialog.accept.assert_called_once_with()
    page.remove_listener.assert_called_once_with("dialog",page.on.call_args.args[1])
    with pytest.raises(AssertionError):browser.dismiss_dialog(trigger,message="Other")
    dialog.dismiss.assert_called_once()
def test_frame_and_drag():
    page=Mock()
    browser=InteractiveBrowser(page,"http://localhost:8000",expect=Mock())
    assert browser.within_frame("iframe",lambda scope:scope.fill("#field","text")) is browser
    page.frame_locator.return_value.locator.return_value.fill.assert_called_once_with("text")
    assert browser.drag("#a","#b") is browser
    page.locator.return_value.drag_to.assert_called_once()
    assert browser.select_multiple("#select",["a","b"]).assert_selected_multiple("#select",["a","b"]) is browser
    with pytest.raises(ValueError):browser.select_multiple("#select",["a","a"])
