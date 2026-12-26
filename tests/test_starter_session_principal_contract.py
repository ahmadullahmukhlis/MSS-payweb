from importlib.resources import files
import shutil,subprocess
import pytest

def test_starter_session_contract(tmp_path):
    node=shutil.which("node")
    if node is None:pytest.skip("Node unavailable")
    root=files("pyweb").joinpath("templates","frontends","shared-ui")
    (tmp_path/"package.json").write_text('{"type":"module"}')
    for name in ("core/services/session.js","core/controllers/auth-controller.js"):
        target=tmp_path/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(root.joinpath(name+".tmpl").read_bytes())
    (tmp_path/"mss-config.js").write_text("export const uiConfig={authMode:'bearer'};")
    (tmp_path/"core/services/http.js").write_text("export const request=(...args)=>globalThis.mockRequest(...args);")
    (tmp_path/"test.mjs").write_text("""
import assert from 'node:assert/strict';
import {readSession,saveSession,clearSession,restoreSession,validateSessionUser,validateSessionSnapshot} from './core/services/session.js';
import {authenticate} from './core/controllers/auth-controller.js';
let storage=null;
globalThis.sessionStorage={getItem:()=>storage,setItem:(k,v)=>storage=v,removeItem:()=>storage=null};
const a='a'.repeat(43),b='b'.repeat(43),user={id:1,email:'user@example.test'};
assert.equal(validateSessionUser(user),user);
for(const bad of [{...user,id:true},{...user,id:0},{...user,email:'bad'}])assert.throws(()=>validateSessionUser(bad));
assert.throws(()=>saveSession('short'));
saveSession(a);assert.equal(readSession(),a);
assert.equal(clearSession(b),false);assert.equal(readSession(),a);
let resolve,reject;
globalThis.mockRequest=()=>new Promise((r,j)=>{resolve=r;reject=j;});
const stale=restoreSession();saveSession(b);resolve(user);assert.equal(await stale,null);assert.equal(readSession(),b);
const failed=restoreSession();saveSession(a);reject(Object.assign(Error('expired'),{status:401}));assert.equal(await failed,null);assert.equal(readSession(),a);
assert.deepEqual(validateSessionSnapshot({user,csrf_token:a}),{user,token:'csrf:'+a});
globalThis.mockRequest=async path=>path==='/auth/login'?{access_token:b,token_type:'bearer',expires_in:60}:user;
assert.deepEqual(await authenticate('login',{email:user.email,password:'example-password'}),{token:b,user});
globalThis.mockRequest=async()=>({access_token:'bad'});
await assert.rejects(authenticate('login',{}));
""")
    subprocess.run([node,str(tmp_path/"test.mjs")],check=True,capture_output=True)
