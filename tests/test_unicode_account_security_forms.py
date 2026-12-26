from importlib.resources import files
import shutil,subprocess
import pytest

def test_unicode_account_security_forms(tmp_path):
    root=files("pyweb").joinpath("templates","frontends","shared-ui","pages","auth")
    for name in ("account-settings","passkey-panel","browser-session-panel"):
        source=root.joinpath(name+".js.tmpl").read_text()
        assert "codePointLength:true" in source
        (tmp_path/(name+".mjs")).write_text("\n".join(line for line in source.splitlines() if not line.startswith("import ")))
    node=shutil.which("node")
    if node is None:pytest.skip("Node unavailable")
    (tmp_path/"test.mjs").write_text("""
import assert from 'node:assert/strict';
import {normalizeAccountCredentials} from './account-settings.mjs';
import {validatePasskeyCredentials} from './passkey-panel.mjs';
for(const validate of [normalizeAccountCredentials,validatePasskeyCredentials]){
 const password='😀'.repeat(256);
 assert.equal(validate({password},false).password,password);
 assert.throws(()=>validate({password:'😀'.repeat(11)},false));
 assert.throws(()=>validate({password:'😀'.repeat(257)},false));
 assert.throws(()=>validate({password:'a'.repeat(12)+String.fromCharCode(0xd800)},false));
 assert.throws(()=>validate({password,otp:'123456',recovery_code:'a'.repeat(32)},true));
 assert.equal(validate({password,recovery_code:'a'.repeat(32)},true).recovery_code,'a'.repeat(32));
}
""")
    subprocess.run([node,str(tmp_path/"test.mjs")],check=True,capture_output=True)
