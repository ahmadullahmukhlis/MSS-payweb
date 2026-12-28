from importlib.resources import files
import shutil,subprocess
import pytest

def test_confirmation_deadlines(tmp_path):
    node=shutil.which("node")
    if node is None:pytest.skip("Node unavailable")
    root=files("pyweb").joinpath("templates","frontends","shared-ui")
    (tmp_path/"package.json").write_text('{"type":"module"}')
    for name in ("core/services/recent-confirmation.js","core/interceptors/http-interceptors.js"):
        target=tmp_path/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(root.joinpath(name+".tmpl").read_bytes())
    (tmp_path/"test.mjs").write_text("""
import assert from 'node:assert/strict';
import {recentConfirmation} from './core/services/recent-confirmation.js';
let time=1000;Date.now=()=>time;
const recent=recentConfirmation(()=> 'csrf:'+'a'.repeat(43)),requests=[];
globalThis.fetch=(path,options)=>new Promise(resolve=>requests.push({options,resolve}));
const response=data=>Response.json(data);
await assert.rejects(recent.confirm({password:'password',otp:'bad'}));
await assert.rejects(recent.confirm({password:'password',recovery_code:'bad'}));
assert.equal(requests.length,0);
const first=recent.confirm({password:'password'});
assert.equal(recent.remaining(),0);
assert.equal(requests[0].options.signal.aborted,false);
time=4000;requests[0].resolve(response({confirmation_token:'proof',expires_in:10}));await first;
assert.equal(recent.remaining(),7);
const check1=recent.status(),check2=recent.status();
assert.equal(requests[1].options.signal.aborted,true);
time=6000;requests[2].resolve(response({confirmed:true,expires_in:5}));
assert.equal((await check2).expires_in,3);
requests[1].resolve(response({confirmed:false}));assert.equal((await check1).confirmed,false);
assert.equal(recent.remaining(),3);
const delayed=recent.confirm({password:'password'});
time=9000;requests[3].resolve(response({confirmation_token:'expired',expires_in:1}));
await assert.rejects(delayed);assert.equal(recent.remaining(),0);
""")
    result=subprocess.run([node,str(tmp_path/"test.mjs")],capture_output=True,text=True,timeout=30)
    assert result.returncode==0,result.stdout+result.stderr
