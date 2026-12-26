from importlib.resources import files
import shutil
import subprocess
import pytest

def test_passkey_settings_integration():
    base=files("pyweb").joinpath("templates","frontends","shared-ui")
    assert "passkeyPanel(getToken,security)" in base.joinpath("pages","auth","account-settings.js.tmpl").read_text()
    panel=base.joinpath("pages","auth","passkey-panel.js.tmpl").read_text()
    for term in ("navigator.credentials.create","/enroll/start","/enroll/finish","/revoke-selection","/ceremonies/","recentConfirmation","secure context","Next page","AbortController"):
        assert term in panel

def test_passkey_inventory_validation(tmp_path):
    node=shutil.which("node")
    if node is None:pytest.skip("Node unavailable")
    base=files("pyweb").joinpath("templates","frontends","shared-ui")
    (tmp_path/"package.json").write_text('{"type":"module"}')
    for name in ("pages/auth/passkey-panel.js","core/dom.js","core/interceptors/http-interceptors.js","core/services/recent-confirmation.js"):
        target=tmp_path/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(base.joinpath(name+".tmpl").read_bytes())
    script=tmp_path/"test.mjs"
    script.write_text("""
import assert from 'node:assert/strict';
import {validatePasskeyPage,supportsEnrollment} from './pages/auth/passkey-panel.js';
const page={data:[{id:'abc'}],next_after:'abc'};
assert.deepEqual(validatePasskeyPage(page),page);
assert.equal(supportsEnrollment(),false);
assert.throws(()=>validatePasskeyPage({data:[{id:'!'}],next_after:null}));
assert.throws(()=>validatePasskeyPage({data:[{id:'a'},{id:'a'}],next_after:null}));
assert.throws(()=>validatePasskeyPage({data:[{id:'a'}],next_after:'b'}));
""")
    subprocess.run([node,str(script)],check=True,capture_output=True)
