from importlib.resources import files
import shutil,subprocess
import pytest

def test_reviewed_flash_browser_client(tmp_path):
    node=shutil.which("node")
    if node is None:pytest.skip("Node unavailable")
    root=files("pyweb").joinpath("templates","frontends","shared-ui")
    (tmp_path/"package.json").write_text('{"type":"module"}')
    for name in ("core/services/flash-client.js","core/interceptors/http-interceptors.js"):
        target=tmp_path/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(root.joinpath(name+".tmpl").read_bytes())
    (tmp_path/"test.mjs").write_text("""
import assert from 'node:assert/strict';
import {flashClient} from './core/services/flash-client.js';
let token='csrf:'+'a'.repeat(43),calls=[];
globalThis.fetch=async(url,options)=>{
 const body=JSON.parse(options.body);calls.push(body);
 assert.equal(options.headers.get('X-CSRF-Token'),token.slice(5));
 if(url.endsWith('/review'))return Response.json({data:{notice:null},missing:['other'],version:'f'.repeat(64)});
 assert.equal(body.confirmed,true);assert.equal(body.version,'f'.repeat(64));
 return Response.json({data:{notice:null},removed:1});
};
const client=flashClient(()=>token);
const review=await client.review(['notice','other']);
assert.deepEqual(review.missing,['other']);assert.equal(review.data.notice,null);
assert.throws(()=>client.consumeReviewed(review,false));
assert.throws(()=>client.consumeReviewed({...review},true));
assert.equal((await client.consumeReviewed(review,true)).removed,1);
assert.throws(()=>client.consumeReviewed(review,true));
const next=await client.review(['notice','other']);
token='csrf:'+'b'.repeat(43);
await assert.rejects(client.consumeReviewed(next,true),/another session/);
client.clear();assert.throws(()=>client.consumeReviewed(next,true));
assert.equal(calls.length,3);
globalThis.fetch=async()=>Response.json({data:{notice:null},missing:['notice'],version:'f'.repeat(64)});
await assert.rejects(client.review(['notice','other']));
""")
    subprocess.run([node,str(tmp_path/"test.mjs")],check=True,capture_output=True)
