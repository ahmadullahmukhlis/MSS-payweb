from importlib.resources import files
import shutil
import subprocess
import pytest

def test_recent_confirmation_race_contract(tmp_path):
    node=shutil.which("node")
    if node is None:pytest.skip("Node unavailable")
    base=files("pyweb").joinpath("templates","frontends","shared-ui")
    (tmp_path/"package.json").write_text('{"type":"module"}')
    for name in ("core/services/recent-confirmation.js","core/interceptors/http-interceptors.js"):
        path=tmp_path/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(base.joinpath(name+".tmpl").read_bytes())
    script=tmp_path/"test.mjs"
    script.write_text("""
import assert from 'node:assert/strict';
import {recentConfirmation} from './core/services/recent-confirmation.js';
let token='csrf:'+'a'.repeat(43);
const recent=recentConfirmation(()=>token),requests=[];
globalThis.fetch=(path,options)=>new Promise(resolve=>requests.push({path,options,resolve}));
const response=(data)=>Response.json(data);
const first=recent.confirm({password:'password'});
const second=recent.confirm({password:'password'});
assert.equal(requests[0].options.signal.aborted,true);
requests[1].resolve(response({confirmation_token:'second',expires_in:300}));
await second;
requests[0].resolve(response({confirmation_token:'first',expires_in:300}));
await assert.rejects(first);
assert.equal(recent.headers({}).get('X-Recent-Auth'),'second');
assert.equal(recent.headers({}).get('X-CSRF-Token'),'a'.repeat(43));
const status=recent.status();
requests[2].resolve(response({confirmed:true,expires_in:5}));
assert.equal((await status).expires_in,5);
const pending=recent.confirm({password:'password'});
recent.clear();
requests[3].resolve(response({confirmation_token:'stale',expires_in:300}));
await assert.rejects(pending);
assert.equal(recent.headers({}).has('X-Recent-Auth'),false);
const switched=recent.confirm({password:'password'});
token='csrf:'+'b'.repeat(43);
requests[4].resolve(response({confirmation_token:'stale',expires_in:300}));
await assert.rejects(switched);
assert.equal(recent.remaining(),0);
await assert.rejects(recent.confirm({password:'p',otp:'123456',recovery_code:'code'}));
assert.equal(requests.length,5);
const invalid=recent.confirm({password:'password'});
requests[5].resolve(response({confirmation_token:'bad proof',expires_in:300}));
await assert.rejects(invalid);
assert.equal(recent.remaining(),0);
""")
    result=subprocess.run([node,str(script)],capture_output=True,text=True,timeout=30)
    assert result.returncode==0,result.stdout+result.stderr
