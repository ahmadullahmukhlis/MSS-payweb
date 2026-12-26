from importlib.resources import files
import shutil,subprocess
import pytest

def test_notification_preference_panel_contract(tmp_path):
    root=files("pyweb").joinpath("templates","frontends","shared-ui")
    assert "notificationPreferencesPanel(getToken)" in root.joinpath("mss-workspace.js.tmpl").read_text()
    assert "notificationPreferences: false" in root.joinpath("mss-config.js.tmpl").read_text()
    node=shutil.which("node")
    if node is None:pytest.skip("Node unavailable")
    (tmp_path/"package.json").write_text('{"type":"module"}')
    for name in ("pages/auth/notification-preferences-panel.js","core/dom.js","core/interceptors/http-interceptors.js"):
        target=tmp_path/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(root.joinpath(name+".tmpl").read_bytes())
    (tmp_path/"test.mjs").write_text("""
import assert from 'node:assert/strict';
import {validatePreferenceSnapshot,preferenceChanges,validatePreferencePreview} from './pages/auth/notification-preferences-panel.js';
const preferences={enabled:['mail'],muted_topics:[]},effective={enabled:[],muted_topics:['mandatory']};
const snapshot=validatePreferenceSnapshot({version:'a'.repeat(64),preferences,effective,channels:['mail','database'],topics:['news']});
const patch=preferenceChanges(snapshot,{mail:false,database:true},{news:true});
assert.deepEqual({...patch.channels},{mail:false,database:true});
assert.deepEqual({...patch.topics},{news:true});
assert.throws(()=>preferenceChanges(snapshot,{unknown:true},{}));
assert.throws(()=>validatePreferenceSnapshot({...snapshot,effective:{enabled:['database'],muted_topics:[]}}));
assert.throws(()=>validatePreferenceSnapshot({...snapshot,channels:['mail','mail']}));
const preview={before:snapshot.version,after:'b'.repeat(64),changes:{enabled:['database'],disabled:['mail'],muted:['news'],unmuted:[]},effective:{enabled:['database'],muted_topics:['news','mandatory']}};
assert.equal(validatePreferencePreview(preview,snapshot).after,preview.after);
assert.throws(()=>validatePreferencePreview({...preview,before:'c'.repeat(64)},snapshot));
""")
    subprocess.run([node,str(tmp_path/"test.mjs")],check=True,capture_output=True)
