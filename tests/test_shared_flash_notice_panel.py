from importlib.resources import files
import shutil,subprocess
import pytest

def test_notice_normalization(tmp_path):
    root=files("pyweb").joinpath("templates","frontends","shared-ui")
    assert "flashNoticePanel(getToken,uiConfig.flashNoticeKeys," in root.joinpath("mss-workspace.js.tmpl").read_text()
    node=shutil.which("node")
    if node is None:pytest.skip("Node unavailable")
    (tmp_path/"package.json").write_text('{"type":"module"}')
    for name in ("core/services/flash-notices.js","core/services/flash-client.js","core/dom.js","core/interceptors/http-interceptors.js"):
        target=tmp_path/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(root.joinpath(name+".tmpl").read_bytes())
    (tmp_path/"test.mjs").write_text("""
import assert from 'node:assert/strict';
import {normalizeFlashNotices} from './core/services/flash-notices.js';
const value={notice:'Saved',warning:{text:'<script>alert(1)</script>',level:'warning'},empty:null};
assert.deepEqual(normalizeFlashNotices(value,['notice','warning','empty']),[{key:'notice',text:'Saved',level:'info'},{key:'warning',text:value.warning.text,level:'warning'}]);
assert.throws(()=>normalizeFlashNotices({notice:{text:'x',level:'unknown'}},['notice']));
assert.throws(()=>normalizeFlashNotices({notice:'x'.repeat(8193)},['notice']));
assert.deepEqual(normalizeFlashNotices({private:'x'},['notice']),[]);
""")
    subprocess.run([node,str(tmp_path/"test.mjs")],check=True,capture_output=True)
