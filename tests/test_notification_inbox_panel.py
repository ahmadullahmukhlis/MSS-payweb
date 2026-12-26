from importlib.resources import files
import shutil,subprocess
import pytest

def test_notification_panel_validation(tmp_path):
    node=shutil.which("node")
    if node is None:pytest.skip("Node unavailable")
    root=files("pyweb").joinpath("templates","frontends","shared-ui")
    (tmp_path/"package.json").write_text('{"type":"module"}')
    for name in ("pages/auth/notification-inbox-panel.js","core/dom.js","core/interceptors/http-interceptors.js"):
        target=tmp_path/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(root.joinpath(name+".tmpl").read_bytes())
    script=tmp_path/"test.mjs"
    script.write_text("""
import assert from 'node:assert/strict';
import {validateInboxPage,validateInboxCounts} from './pages/auth/notification-inbox-panel.js';
const row={notification_id:'a',created:100,read_at:null};
assert.deepEqual(validateInboxPage({data:[row],next:'a'},'unread'),{data:[row],next:'a'});
assert.throws(()=>validateInboxPage({data:[row],next:'b'},'all'));
assert.throws(()=>validateInboxPage({data:[row],next:null},'read'));
assert.throws(()=>validateInboxPage({data:[row,row],next:null},'all'));
assert.throws(()=>validateInboxPage({data:[{...row,read_at:99}],next:null},'all'));
assert.deepEqual(validateInboxCounts({total:2,read:1,unread:1}),{total:2,read:1,unread:1});
assert.throws(()=>validateInboxCounts({total:2,read:1,unread:2}));
""")
    subprocess.run([node,str(script)],check=True,capture_output=True)
