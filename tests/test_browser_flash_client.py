from importlib.resources import files
import shutil,subprocess
import pytest

def test_browser_flash_client(tmp_path):
    node=shutil.which("node")
    if node is None:pytest.skip("Node unavailable")
    root=files("pyweb").joinpath("templates","frontends","shared-ui")
    (tmp_path/"package.json").write_text('{"type":"module"}')
    for name in ("core/services/flash-client.js","core/interceptors/http-interceptors.js"):
        target=tmp_path/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(root.joinpath(name+".tmpl").read_bytes())
    (tmp_path/"test.mjs").write_text("""
import assert from 'node:assert/strict';
import {flashClient,validateFlashData} from './core/services/flash-client.js';
let token='csrf:'+'a'.repeat(43),requests=[];
globalThis.fetch=(url,options)=>new Promise(resolve=>requests.push({url,options,resolve}));
const response=data=>Response.json(data);
const client=flashClient(()=>token);
assert.throws(()=>client.forget(['notice'],false));
await assert.rejects(client.peek(['notice','notice']));
await assert.rejects(client.peek(['__proto__']));
assert.equal(requests.length,0);
const pending=client.consume(['notice']);
assert.equal(requests[0].url,'/api/account/flash/consume');
assert.equal(requests[0].options.headers.get('X-CSRF-Token'),'a'.repeat(43));
await assert.rejects(client.peek(['notice']),/pending/);
requests[0].resolve(response({data:{notice:null}}));
const result=await pending;assert.equal(Object.getPrototypeOf(result),null);assert.equal(result.notice,null);
assert.throws(()=>validateFlashData({data:{private:1}},['notice']));
const presence=client.presence(['notice','errors']);
requests[1].resolve(response({present:['notice'],missing:['errors']}));
assert.deepEqual(await presence,{present:['notice'],missing:['errors']});
const stale=client.peek(['notice']);client.clear();assert.equal(requests[2].options.signal.aborted,true);
requests[2].resolve(response({data:{notice:'stale'}}));await assert.rejects(stale);
const removal=client.forget(['notice'],true);token='csrf:'+'b'.repeat(43);
requests[3].resolve(response({removed:1}));await assert.rejects(removal);
token='a'.repeat(43);await assert.rejects(client.consume(['notice']));
""")
    result=subprocess.run([node,str(tmp_path/"test.mjs")],capture_output=True,text=True,timeout=30)
    assert result.returncode==0,result.stdout+result.stderr
