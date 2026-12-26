from importlib.resources import files
import shutil
import subprocess
import pytest

def test_browser_session_panel_integration():
    base=files("pyweb").joinpath("templates","frontends","shared-ui","pages","auth")
    settings=base.joinpath("account-settings.js.tmpl").read_text()
    panel=base.joinpath("browser-session-panel.js.tmpl").read_text()
    assert "browserSessionPanel(getToken,security)" in settings
    assert "String(token).startsWith('csrf:')" in settings
    for route in ("/counts","/sessions?","/revoke-selection","/revoke-others","/prune-expired?limit=100"):
        assert route in panel
    for contract in ("check.disabled=row.current","recentConfirmation","confirmation.clear()","AbortController","error.status===409","Next page","host.hidden=true"):
        assert contract in panel

def test_browser_session_modules_parse(tmp_path):
    node=shutil.which("node")
    if node is None:pytest.skip("Node unavailable")
    base=files("pyweb").joinpath("templates","frontends","shared-ui","pages","auth")
    for name in ("account-settings.js","browser-session-panel.js"):
        path=tmp_path/(name+".mjs");path.write_bytes(base.joinpath(name+".tmpl").read_bytes())
        subprocess.run([node,"--check",str(path)],check=True,capture_output=True)
