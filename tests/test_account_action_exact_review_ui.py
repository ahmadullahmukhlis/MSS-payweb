from importlib.resources import files
import shutil,subprocess
import pytest

def test_exact_review_validation(tmp_path):
    node=shutil.which("node")
    if node is None:pytest.skip("Node unavailable")
    root=files("pyweb").joinpath("templates","frontends","shared-ui")
    (tmp_path/"package.json").write_text('{"type":"module"}')
    for name in ("pages/auth/account-action-panel.js","core/dom.js","core/interceptors/http-interceptors.js","core/services/recent-confirmation.js"):
        target=tmp_path/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(root.joinpath(name+".tmpl").read_bytes())
    script=tmp_path/"test.mjs"
    script.write_text("""
import assert from 'node:assert/strict';
import {validateExactActionReview} from './pages/auth/account-action-panel.js';
const token='a'.repeat(40)+'.'+'b'.repeat(64),keys=['verify-email'],value={review:token,expires_in:120,total:1,counts:{'verify-email':1}};
assert.equal(validateExactActionReview(value,keys),value);
for(const invalid of [{...value,review:'bad'},{...value,expires_in:121},{...value,total:2},{...value,counts:{'reset-password':1}},{...value,counts:{'verify-email':1,'reset-password':0}},{...value,total:501,counts:{'verify-email':501}}])assert.throws(()=>validateExactActionReview(invalid,keys));
""")
    subprocess.run([node,str(script)],check=True,capture_output=True)
