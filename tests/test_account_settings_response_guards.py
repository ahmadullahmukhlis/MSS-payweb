from importlib.resources import files
import shutil,subprocess
import pytest

def test_account_settings_response_and_mfa_validation(tmp_path):
    node=shutil.which("node")
    if node is None:pytest.skip("Node unavailable")
    root=files("pyweb").joinpath("templates","frontends","shared-ui")
    (tmp_path/"package.json").write_text('{"type":"module"}')
    target=tmp_path/"pages/auth/account-settings.js";target.parent.mkdir(parents=True)
    # Helpers are pure; remove imports so no browser custom elements are initialized.
    source=root.joinpath("pages/auth/account-settings.js.tmpl").read_text()
    target.write_text("\n".join(line for line in source.splitlines() if not line.startswith("import ")))
    script=tmp_path/"test.mjs"
    script.write_text("""
import assert from 'node:assert/strict';
import {validateAccountSettings as validate,normalizeAccountCredentials as credentials} from './pages/auth/account-settings.js';
const user={id:1,email:'a@example.test'},security={verified:true,mfa_enabled:false,recovery_codes:0},sessions={active:1,expirations:[100]};
assert.equal(validate(user,security,sessions).user,user);
assert.throws(()=>validate({...user,id:true},security,sessions));
assert.throws(()=>validate(user,{...security,verified:'yes'},sessions));
assert.throws(()=>validate(user,security,{...sessions,expirations:[-1]}));
const password='example-password',recovery_code='a'.repeat(32);
assert.deepEqual(credentials({password,email:'b@example.test',otp:'',recovery_code},true),{password,email:'b@example.test',recovery_code});
assert.throws(()=>credentials({password},true));
assert.throws(()=>credentials({password,otp:'123456',recovery_code},true));
assert.throws(()=>credentials({password:'short'},false));
""")
    subprocess.run([node,str(script)],check=True,capture_output=True)
