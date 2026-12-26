from importlib.resources import files
import shutil,subprocess
import pytest

def test_passkey_confirmation_selection(tmp_path):
    node=shutil.which("node")
    if node is None:pytest.skip("Node unavailable")
    root=files("pyweb").joinpath("templates","frontends","shared-ui")
    (tmp_path/"package.json").write_text('{"type":"module"}')
    for name in ("pages/auth/passkey-panel.js","core/dom.js","core/interceptors/http-interceptors.js","core/services/recent-confirmation.js"):
        target=tmp_path/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(root.joinpath(name+".tmpl").read_bytes())
    script=tmp_path/"test.mjs"
    script.write_text("""
import assert from 'node:assert/strict';
import {validatePasskeyCredentials as validate} from './pages/auth/passkey-panel.js';
const password='example-password',recovery_code='a'.repeat(32);
assert.deepEqual(validate({password},false),{password});
assert.deepEqual(validate({password,recovery_code},true),{password,recovery_code});
assert.deepEqual(validate({password,otp:'123456'},true),{password,otp:'123456'});
for(const item of [{password},{password,otp:'123456',recovery_code},{password,otp:'bad'},{password,recovery_code:'bad'}])assert.throws(()=>validate(item,true));
assert.throws(()=>validate({password:'short'},false));
""")
    subprocess.run([node,str(script)],check=True,capture_output=True)
