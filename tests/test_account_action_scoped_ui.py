from importlib.resources import files
import shutil,subprocess
import pytest

def test_scoped_action_ui_contract(tmp_path):
    node=shutil.which("node")
    if node is None:pytest.skip("Node unavailable")
    root=files("pyweb").joinpath("templates","frontends","shared-ui")
    (tmp_path/"package.json").write_text('{"type":"module"}')
    for name in ("pages/auth/account-action-panel.js","core/dom.js","core/interceptors/http-interceptors.js","core/services/recent-confirmation.js"):
        target=tmp_path/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(root.joinpath(name+".tmpl").read_bytes())
    script=tmp_path/"test.mjs"
    script.write_text("""
import assert from 'node:assert/strict';
import {validatePrunePreview,expectedActionCounts} from './pages/auth/account-action-panel.js';
const result={purpose:'verify-email',total:2,selected:1,more:true};
assert.equal(validatePrunePreview(result,'verify-email',1),result);
for(const row of [{...result,selected:2},{...result,more:false},{...result,total:-1}])assert.throws(()=>validatePrunePreview(row,'verify-email',1));
const counts={'verify-email':{pending:2,expired:1},'reset-password':{pending:1,expired:0},'mfa-enroll':{pending:0,expired:0}};
assert.deepEqual(expectedActionCounts(counts,['verify-email']),{'verify-email':2});
assert.throws(()=>expectedActionCounts(counts,['verify-email','verify-email']));
assert.throws(()=>expectedActionCounts(counts,['unknown']));
""")
    subprocess.run([node,str(script)],check=True,capture_output=True)
