from importlib.resources import files
import shutil
import subprocess
import pytest

def test_access_panel_contract():
    base=files("pyweb").joinpath("templates","frontends","shared-ui","pages","auth")
    settings=base.joinpath("account-settings.js.tmpl").read_text()
    source=base.joinpath("access-panel.js.tmpl").read_text()
    assert "accessPanel(getToken)" in settings
    for route in ("/account/capabilities","/account/access/roles","/account/access/permissions","/account/direct-access/direct","/account/direct-access/sources/","/account/access/check"):
        assert route in source
    for feature in ("First page","Next page","AbortController","All granted:","Any granted:","Direct grant:","host.hidden=true"):
        assert feature in source

def test_access_client_validation(tmp_path):
    node=shutil.which("node")
    if node is None:pytest.skip("Node unavailable")
    base=files("pyweb").joinpath("templates","frontends","shared-ui")
    (tmp_path/"package.json").write_text('{"type":"module"}')
    for relative in ("pages/auth/access-panel.js","core/dom.js","core/interceptors/http-interceptors.js"):
        target=tmp_path/relative;target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(base.joinpath(relative+".tmpl").read_bytes())
    script=tmp_path/"test.mjs"
    script.write_text("""
import assert from 'node:assert/strict';
import {parsePermissionSelection,validateAccessPage} from './pages/auth/access-panel.js';
assert.deepEqual(parsePermissionSelection('read, export write'),['read','export','write']);
for(const text of ['', 'read,read', 'bad!', 'UPPER',Array.from({length:101},(_,i)=>'a'+i).join(',')])
 assert.throws(()=>parsePermissionSelection(text));
const page={data:['read','write'],next_after:'write'};
assert.deepEqual(validateAccessPage(page,'export'),page);
assert.throws(()=>validateAccessPage({data:['read','read'],next_after:null}));
assert.throws(()=>validateAccessPage({data:['read'],next_after:'write'}));
assert.throws(()=>validateAccessPage({data:['read'],next_after:null},'write'));
""")
    subprocess.run([node,str(script)],check=True,capture_output=True)
