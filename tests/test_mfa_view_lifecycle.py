from importlib.resources import files
import subprocess,shutil
import pytest

def test_mfa_view_response_contract(tmp_path):
    node=shutil.which("node")
    if node is None:pytest.skip("Node unavailable")
    root=files("pyweb").joinpath("templates","frontends","shared-ui")
    (tmp_path/"package.json").write_text('{"type":"module"}')
    (tmp_path/"mss-auth.js").write_bytes(root.joinpath("mss-auth.js.tmpl").read_bytes())
    stub=tmp_path/"pages/auth/account-action-panel.js";stub.parent.mkdir(parents=True);stub.write_text("export function accountActionPanel(){}")
    script=tmp_path/"test.mjs"
    script.write_text("""
import assert from 'node:assert/strict';
import {validateEnrollment,validateRecoveryCodes} from './mss-auth.js';
const secret='A'.repeat(32);
const result={secret,otpauth_uri:'otpauth://totp/Example?secret='+secret,enrollment_token:'x'.repeat(100),expires_in:300};
assert.equal(validateEnrollment(result),result);
for(const item of [{...result,expires_in:301},{...result,otpauth_uri:'https://example.test'},{...result,secret:'bad'},{...result,enrollment_token:'x'}])assert.throws(()=>validateEnrollment(item));
const recovery_codes=['a'.repeat(32),'b'.repeat(32)];
assert.deepEqual(validateRecoveryCodes({recovery_codes,reauthenticate:true}),recovery_codes);
for(const item of [{recovery_codes,reauthenticate:false},{recovery_codes:[recovery_codes[0],recovery_codes[0]],reauthenticate:true},{recovery_codes:['bad'],reauthenticate:true}])assert.throws(()=>validateRecoveryCodes(item));
""")
    subprocess.run([node,str(script)],check=True,capture_output=True)
