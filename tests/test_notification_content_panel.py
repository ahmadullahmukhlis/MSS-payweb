from importlib.resources import files
import shutil,subprocess
import pytest

def test_content_panel_contract(tmp_path):
    root=files("pyweb").joinpath("templates","frontends","shared-ui")
    assert "notificationContentPanel(getToken)" in root.joinpath("mss-workspace.js.tmpl").read_text()
    node=shutil.which("node")
    if node is None:pytest.skip("Node unavailable")
    (tmp_path/"package.json").write_text('{"type":"module"}')
    for name in ("pages/auth/notification-content-panel.js","core/dom.js","core/interceptors/http-interceptors.js"):
        target=tmp_path/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(root.joinpath(name+".tmpl").read_bytes())
    (tmp_path/"test.mjs").write_text("""
import assert from 'node:assert/strict';
import {validateContentPage,validateContentDetail} from './pages/auth/notification-content-panel.js';
const row={notification_id:'a',topic:'orders',created:10,read_at:null};
assert.deepEqual(validateContentPage({data:[row],next:null},'unread').data,[row]);
assert.throws(()=>validateContentPage({data:[row,row],next:null},'all'));
assert.throws(()=>validateContentPage({data:[row],next:'b'},'all'));
assert.throws(()=>validateContentPage({data:[row],next:null},'read'));
const payload={title:'<script>alert(1)</script>'};
assert.equal(JSON.parse(validateContentDetail({...row,payload},'a').text).title,payload.title);
assert.throws(()=>validateContentDetail({...row,payload},'b'));
assert.throws(()=>validateContentDetail({...row,payload:{x:'a'.repeat(17000)}},'a'));
""")
    subprocess.run([node,str(tmp_path/"test.mjs")],check=True,capture_output=True)
