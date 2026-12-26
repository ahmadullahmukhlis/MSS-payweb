from importlib.resources import files
import shutil
import subprocess
import pytest

def test_shared_workspace_policy_integration():
    base=files("pyweb").joinpath("templates","frontends","shared-ui")
    workspace=base.joinpath("mss-workspace.js.tmpl").read_text()
    assert "fetchPasswordRequirements" in workspace
    assert "validateNewPassword(e.detail.password,policy)" in workspace
    assert "validateResetToken(e.detail.token)" in workspace
    assert "['register','reset'].includes(mode)" in workspace
    assert "requirementsTask=null" in workspace

def test_password_requirements_client(tmp_path):
    node=shutil.which("node")
    if node is None:pytest.skip("Node unavailable")
    base=files("pyweb").joinpath("templates","frontends","shared-ui","core","services")
    (tmp_path/"package.json").write_text('{"type":"module"}')
    (tmp_path/"password-requirements.js").write_bytes(base.joinpath("password-requirements.js.tmpl").read_bytes())
    (tmp_path/"http.js").write_text("export const request=async ()=>globalThis.result();")
    script=tmp_path/"test.mjs"
    script.write_text("""
import assert from 'node:assert/strict';
import * as p from './password-requirements.js';
const policy={minimum_characters:18,maximum_characters:256,maximum_utf8_bytes:512};
globalThis.result=()=>policy;
assert.deepEqual(await p.fetchPasswordRequirements(),policy);
assert.equal(p.validateNewPassword('a'.repeat(18),policy),'a'.repeat(18));
assert.equal(p.validateNewPassword('😀'.repeat(18),policy),'😀'.repeat(18));
assert.throws(()=>p.validateNewPassword('😀'.repeat(10),policy));
assert.throws(()=>p.validateNewPassword('😀'.repeat(129),policy));
assert.throws(()=>p.validateNewPassword('a'.repeat(257),policy));
assert.throws(()=>p.validateNewPassword('a'.repeat(20)+String.fromCharCode(0xd800),policy));
assert.throws(()=>p.normalizePasswordRequirements({...policy,minimum_characters:1}));
assert.throws(()=>p.normalizePasswordRequirements({...policy,maximum_utf8_bytes:1}));
assert.equal(p.validateResetToken('a'.repeat(43)),'a'.repeat(43));
assert.throws(()=>p.validateResetToken('!'.repeat(43)));
assert.match(p.passwordRequirementText(policy),/18 characters/);
globalThis.result=()=>{throw Object.assign(Error('missing'),{status:404});};
assert.deepEqual(await p.fetchPasswordRequirements(),p.baseline);
globalThis.result=()=>{throw Object.assign(Error('unavailable'),{status:503});};
await assert.rejects(p.fetchPasswordRequirements());
""")
    subprocess.run([node,str(script)],check=True,capture_output=True)
