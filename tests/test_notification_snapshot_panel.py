from importlib.resources import files
import shutil,subprocess
import pytest

def test_notification_snapshot_ui(tmp_path):
    node=shutil.which("node")
    if node is None:pytest.skip("Node unavailable")
    root=files("pyweb").joinpath("templates","frontends","shared-ui")
    (tmp_path/"package.json").write_text('{"type":"module"}')
    for name in ("pages/auth/notification-inbox-panel.js","core/dom.js","core/interceptors/http-interceptors.js"):
        target=tmp_path/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(root.joinpath(name+".tmpl").read_bytes())
    script=tmp_path/"test.mjs"
    script.write_text("""
import assert from 'node:assert/strict';
import {validateInboxSnapshot} from './pages/auth/notification-inbox-panel.js';
const row={notification_id:'a',created:100,read_at:101},counts={total:2,read:1,unread:1};
const result={data:[row],next:null,counts};
assert.equal(validateInboxSnapshot(result,'read'),result);
assert.throws(()=>validateInboxSnapshot({...result,counts:{total:2,read:0,unread:2}},'read'));
assert.throws(()=>validateInboxSnapshot(result,'unread'));
assert.deepEqual(validateInboxSnapshot({data:[],next:null,counts},'read').data,[]);
""")
    subprocess.run([node,str(script)],check=True,capture_output=True)
