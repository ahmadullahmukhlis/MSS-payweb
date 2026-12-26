from importlib.resources import files
import shutil
import subprocess
import pytest

def test_retention_panel_integration():
    root=files("pyweb").joinpath("templates","frontends","shared-ui")
    source=root.joinpath("pages","auth","team-context-panel.js.tmpl").read_text()
    assert "invitationRetentionPanel(getToken,team.id)" in source
    panel=root.joinpath("pages","auth","invitation-retention-panel.js.tmpl").read_text()
    for term in ("/expired","/counts","/prune","recentConfirmation","confirmed:true","More expired invitations remain","AbortController"):
        assert term in panel

def test_retention_validation(tmp_path):
    node=shutil.which("node")
    if node is None:pytest.skip("Node unavailable")
    root=files("pyweb").joinpath("templates","frontends","shared-ui")
    (tmp_path/"package.json").write_text('{"type":"module"}')
    for name in ("pages/auth/invitation-retention-panel.js","core/dom.js","core/interceptors/http-interceptors.js","core/services/recent-confirmation.js"):
        target=tmp_path/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(root.joinpath(name+".tmpl").read_bytes())
    script=tmp_path/"test.mjs"
    script.write_text("""
import assert from 'node:assert/strict';
import {validateRetentionPreview} from './pages/auth/invitation-retention-panel.js';
const result={selected:2,roles:{member:1,admin:1},removed:0,more:true,cutoff:2000000000};
assert.deepEqual(validateRetentionPreview(result,25),result);
for(const row of [{...result,selected:26},{...result,removed:3},{...result,roles:{member:1,admin:0}},{...result,more:'yes'}])assert.throws(()=>validateRetentionPreview(row,25));
""")
    subprocess.run([node,str(script)],check=True,capture_output=True)
