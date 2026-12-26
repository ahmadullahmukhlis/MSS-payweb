from importlib.resources import files
import shutil
import subprocess
import pytest

def test_account_activity_integration():
    root=files("pyweb").joinpath("templates","frontends","shared-ui")
    assert "accountActionPanel(getToken)" in root.joinpath("mss-auth.js.tmpl").read_text()
    panel=root.joinpath("pages","auth","account-action-panel.js.tmpl").read_text()
    for route in ("/overview","/actions/cancel","/actions/prune","/actions/"):
        assert route in panel
    for contract in ("recentConfirmation","confirmed:true","recovery_codes_remaining","Bearer tokens","Browser sessions","result.truncated","AbortController"):
        assert contract in panel

def test_action_counts_validation(tmp_path):
    node=shutil.which("node")
    if node is None:pytest.skip("Node unavailable")
    root=files("pyweb").joinpath("templates","frontends","shared-ui")
    (tmp_path/"package.json").write_text('{"type":"module"}')
    for name in ("pages/auth/account-action-panel.js","core/dom.js","core/interceptors/http-interceptors.js","core/services/recent-confirmation.js"):
        path=tmp_path/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(root.joinpath(name+".tmpl").read_bytes())
    script=tmp_path/"test.mjs"
    script.write_text("""
import assert from 'node:assert/strict';
import {validateActionCounts} from './pages/auth/account-action-panel.js';
const good={'reset-password':{pending:1,expired:0},'verify-email':{pending:0,expired:2},'mfa-enroll':{pending:0,expired:0}};
assert.deepEqual(validateActionCounts(good),good);
assert.throws(()=>validateActionCounts({}));
assert.throws(()=>validateActionCounts({...good,'reset-password':{pending:-1,expired:0}}));
assert.throws(()=>validateActionCounts({...good,'reset-password':{pending:true,expired:0}}));
""")
    subprocess.run([node,str(script)],check=True,capture_output=True)
