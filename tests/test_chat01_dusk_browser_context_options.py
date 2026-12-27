from unittest.mock import patch
import pytest
from pyweb.dusk import browser_context_options,browser_session

def test_context_options():
    assert browser_context_options()=={}
    assert browser_context_options(viewport=(390,844),locale="en-US",timezone_id="UTC",
        color_scheme="dark",reduced_motion="reduce",device_scale_factor=2,is_mobile=True,has_touch=True)=={
        "viewport":{"width":390,"height":844},"locale":"en-US","timezone_id":"UTC","color_scheme":"dark",
        "reduced_motion":"reduce","device_scale_factor":2,"is_mobile":True,"has_touch":True}
@pytest.mark.parametrize("options",[
    {"viewport":(True,400)},{"viewport":(100,400)},{"locale":"invalid_locale"},
    {"timezone_id":"../etc/passwd"},{"color_scheme":"blue"},{"reduced_motion":"fast"},
    {"device_scale_factor":float("nan")},{"device_scale_factor":True},{"is_mobile":1},{"has_touch":"yes"}])
def test_invalid_options(options):
    with pytest.raises(ValueError):browser_context_options(**options)

def test_session_options():
    pytest.importorskip("playwright.sync_api")
    with patch("playwright.sync_api.sync_playwright") as start:
        engine=start.return_value.__enter__.return_value.chromium.launch.return_value
        with browser_session("http://localhost:8000",viewport=(400,800),color_scheme="dark"):
            engine.new_context.assert_called_once_with(viewport={"width":400,"height":800},color_scheme="dark")
        engine.new_context.return_value.close.assert_called_once()
        engine.close.assert_called_once()
