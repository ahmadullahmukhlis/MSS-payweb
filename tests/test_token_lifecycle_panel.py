from importlib.resources import files
import shutil
import subprocess
import pytest

def test_lifecycle_panel_contract():
    root=files("pyweb").joinpath("templates","frontends","shared-ui")
    assert "tokenLifecyclePanel(getToken)" in root.joinpath("pages","auth","token-manager.js.tmpl").read_text()
    panel=root.joinpath("pages","auth","token-lifecycle-panel.js.tmpl").read_text()
    for route in ("/counts","/inventory?","/revoke-selection","/revoke-expired","/name","/abilities","/rotate"):
        assert route in panel
    for feature in ("recentConfirmation","Next page","Token usage","Copy token","AbortController"):
        assert feature in panel

def test_token_inventory_validation(tmp_path):
    node=shutil.which("node")
    if node is None:pytest.skip("Node unavailable")
    root=files("pyweb").joinpath("templates","frontends","shared-ui")
    (tmp_path/"package.json").write_text('{"type":"module"}')
    for name in ("pages/auth/token-lifecycle-panel.js","core/dom.js","core/interceptors/http-interceptors.js","core/services/recent-confirmation.js"):
        target=tmp_path/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(root.joinpath(name+".tmpl").read_bytes())
    script=tmp_path/"test.mjs"
    script.write_text("""
import assert from 'node:assert/strict';
import {validateTokenPage} from './pages/auth/token-lifecycle-panel.js';
const row={id:'a'.repeat(32),name:'CLI',abilities:['read'],active:true,expires:2000000000,last_used:null};
const page={data:[row],next_after:null};
assert.deepEqual(validateTokenPage(page),page);
assert.throws(()=>validateTokenPage({data:[row,row],next_after:null}));
assert.throws(()=>validateTokenPage({data:[{...row,abilities:['!']}],next_after:null}));
assert.throws(()=>validateTokenPage({data:[row],next_after:'b'.repeat(32)}));
""")
    subprocess.run([node,str(script)],check=True,capture_output=True)
