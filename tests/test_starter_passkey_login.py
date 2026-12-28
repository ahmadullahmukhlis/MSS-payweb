from importlib.resources import files
import shutil
import subprocess
import pytest

def test_passkey_login_is_opt_in():
    root=files("pyweb").joinpath("templates","frontends","shared-ui")
    assert "passkeyLogin: false" in root.joinpath("mss-config.js.tmpl").read_text()
    workspace=root.joinpath("mss-workspace.js.tmpl").read_text()
    assert "uiConfig.authMode==='cookie'&&uiConfig.passkeyLogin===true" in workspace
    assert "this.#passkeyAbort?.abort()" in workspace

def test_passkey_login_browser_contract(tmp_path):
    node=shutil.which("node")
    if node is None:pytest.skip("Node unavailable")
    root=files("pyweb").joinpath("templates","frontends","shared-ui")
    (tmp_path/"package.json").write_text('{"type":"module"}')
    for name in ("core/services/passkey-login.js","core/interceptors/http-interceptors.js"):
        target=tmp_path/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(root.joinpath(name+".tmpl").read_bytes())
    (tmp_path/"core/services/session.js").write_text("export async function restoreCookieSession(csrf){return {token:'csrf:'+csrf,user:{id:1,email:'owner@example.test'}};}")
    script=tmp_path/"test.mjs"
    script.write_text("""
import assert from 'node:assert/strict';
import {signInPasskey,passkeyLoginSupported} from './core/services/passkey-login.js';
globalThis.isSecureContext=true;
globalThis.PublicKeyCredential={parseRequestOptionsFromJSON:options=>options};
Object.defineProperty(globalThis,'navigator',{configurable:true,value:{credentials:{get:async()=>({type:'public-key',toJSON:()=>({id:'key',response:{authenticatorData:'mock',clientDataJSON:'mock',signature:'mock'}})})}}});
const calls=[];
const csrf='b'.repeat(43),ceremony='a'.repeat(43);
globalThis.fetch=async(path,options)=>{calls.push({path,options});return {ok:true,status:200,text:async()=>JSON.stringify(path.endsWith('/start')?{ceremony,options:{challenge:'test'}}:{csrf_token:csrf})};};
assert.equal(passkeyLoginSupported(),true);
const result=await signInPasskey('owner@example.test');
assert.equal(result.token,'csrf:'+csrf);
assert.deepEqual(JSON.parse(calls[1].options.body),{email:'owner@example.test',ceremony,credential:{id:'key',response:{authenticatorData:'mock',clientDataJSON:'mock',signature:'mock'}}});
assert.equal(calls[0].options.credentials,'same-origin');
await assert.rejects(signInPasskey('invalid'));
const aborted=new AbortController();aborted.abort();
await assert.rejects(signInPasskey('owner@example.test',{signal:aborted.signal}));
assert.equal(calls.length,2);
globalThis.isSecureContext=false;
await assert.rejects(signInPasskey('owner@example.test'));
""")
    result=subprocess.run([node,str(script)],capture_output=True,text=True)
    assert result.returncode==0,result.stdout+result.stderr
