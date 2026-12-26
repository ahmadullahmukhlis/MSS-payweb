from importlib.resources import files
import shutil,subprocess
import pytest

def test_notification_batch_ui_contract(tmp_path):
    node=shutil.which("node")
    if node is None:pytest.skip("Node unavailable")
    root=files("pyweb").joinpath("templates","frontends","shared-ui")
    (tmp_path/"package.json").write_text('{"type":"module"}')
    for name in ("pages/auth/notification-content-panel.js","core/dom.js","core/interceptors/http-interceptors.js"):
        target=tmp_path/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(root.joinpath(name+".tmpl").read_bytes())
    (tmp_path/"test.mjs").write_text("""
import assert from 'node:assert/strict';
import {validateContentCounts,validateContentBatch} from './pages/auth/notification-content-panel.js';
const a={notification_id:'a',topic:'orders',created:10,read_at:null,payload:{text:'<b>safe</b>'}},b={...a,notification_id:'b'};
assert.deepEqual(validateContentCounts({total:3,read:2,unread:1}),{total:3,read:2,unread:1});
assert.throws(()=>validateContentCounts({total:3,read:2,unread:2}));
assert.throws(()=>validateContentCounts({total:0,read:-1,unread:1}));
assert.deepEqual(validateContentBatch({data:[a,b]},['a','b']).map(v=>v.notification_id),['a','b']);
assert.throws(()=>validateContentBatch({data:[b,a]},['a','b']));
assert.throws(()=>validateContentBatch({data:[a]},['a','b']));
assert.throws(()=>validateContentBatch({data:[a,a]},['a','a']));
assert.throws(()=>validateContentBatch({data:[]},[]));
""")
    subprocess.run([node,str(tmp_path/"test.mjs")],check=True,capture_output=True)
