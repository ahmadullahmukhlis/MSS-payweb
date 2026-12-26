import shutil
import subprocess
from importlib.resources import files
import pytest

def test_browser_client_management(tmp_path):
    node=shutil.which("node")
    if node is None:pytest.skip("Node unavailable")
    source=files("pyweb").joinpath("templates","application","public","pyweb-passkeys.js.tmpl")
    (tmp_path/"client.mjs").write_bytes(source.read_bytes())
    script=tmp_path/"test.mjs"
    script.write_text("""
import assert from 'node:assert/strict';
import * as client from './client.mjs';
const requests=[];
globalThis.fetch=async (path,options)=>{requests.push({path,options});return {ok:true,status:200,json:async()=>({ok:true})};};
const csrf='a'.repeat(43),token='b'.repeat(43);
await client.passkeyPage({csrf,limit:5,after:'abc'});
assert.equal(requests.at(-1).path,'/api/account/passkeys?after=abc&limit=5');
await client.passkeyStatus({token});
assert.equal(requests.at(-1).options.headers.Authorization,'Bearer '+token);
await client.pendingPasskeyCeremonies({csrf});
await client.passkeyDetails('abc',{csrf});
await client.revokePasskeys({keys:['abc'],confirmed:true,csrf,recent:'proof'});
assert.equal(requests.at(-1).options.headers['X-CSRF-Token'],csrf);
assert.equal(requests.at(-1).options.headers['X-Recent-Auth'],'proof');
assert.deepEqual(JSON.parse(requests.at(-1).options.body),{keys:['abc'],confirmed:true});
await client.cancelPasskeyCeremonies({purpose:'login',confirmed:true,token,recent:'proof'});
assert.equal(requests.at(-1).path,'/api/account/passkeys/ceremonies/login/cancel');
await client.removePasskey({id:'abc',csrf,password:'long-password'});
assert.equal(requests.at(-1).options.method,'DELETE');
const before=requests.length;
await assert.rejects(client.revokePasskeys({keys:['abc','abc'],confirmed:true,csrf,recent:'proof'}));
await assert.rejects(client.passkeyPage({limit:101}));
await assert.rejects(client.passkeyStatus({token,csrf}));
await assert.rejects(client.cancelPasskeyCeremonies({purpose:'other',confirmed:true,token,recent:'proof'}));
assert.equal(requests.length,before);
""")
    subprocess.run([node,str(script)],check=True,capture_output=True)
