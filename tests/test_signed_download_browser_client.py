from importlib.resources import files
import shutil,subprocess
import pytest

def test_signed_download_client(tmp_path):
    node=shutil.which("node")
    if node is None:pytest.skip("Node unavailable")
    root=files("pyweb").joinpath("templates","frontends","shared-ui")
    (tmp_path/"package.json").write_text('{"type":"module"}')
    for name in ("core/services/signed-download-client.js","core/interceptors/http-interceptors.js"):
        target=tmp_path/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(root.joinpath(name+".tmpl").read_bytes())
    (tmp_path/"test.mjs").write_text("""
import assert from 'node:assert/strict';
import {createHash,webcrypto} from 'node:crypto';
import {signedDownloadClient,validateDownloadLink} from './core/services/signed-download-client.js';
if(!globalThis.crypto)globalThis.crypto=webcrypto;
const object='orders/report.txt',path='/downloads/temporary',sha256=createHash('sha256').update('abc').digest('hex');
const url=path+'?'+new URLSearchParams({object,subject:'a'.repeat(64),sha256,size:'3',filename:'report.txt',signature:'signature'});
const link=validateDownloadLink(url,path,object);assert.equal(link.bytes,3);
for(const invalid of ['https://example.test'+url,url+'&size=3',url+'#x'])assert.throws(()=>validateDownloadLink(invalid,path,object));
const token='a'.repeat(43),client=signedDownloadClient(()=>token);
globalThis.fetch=async (endpoint,options)=>{
 assert.equal(options.headers.get('Authorization'),'Bearer '+token);
 if(endpoint===path+'/issue')return Response.json({url,expires_in:30});
 if(endpoint===path+'/issue/batch')return Response.json({data:[{object,url,bytes:3}],total_bytes:3,expires_in:30});
 assert.equal(endpoint,url);return new Response('abc',{headers:{'Content-Type':'application/octet-stream'}});
};
const issued=await client.issue({object},30);
assert.equal(await (await client.fetch(issued)).blob.text(),'abc');
assert.equal((await client.issueMany([{object}],30))[0].bytes,3);
await assert.rejects(client.issueMany([{object},{object}]));
globalThis.fetch=async()=>new Response('bad',{headers:{'Content-Type':'application/octet-stream'}});
await assert.rejects(client.fetch(issued),/integrity/);
await assert.rejects(client.fetch({...issued,expires:0}),/expired/);
""")
    subprocess.run([node,str(tmp_path/"test.mjs")],check=True,capture_output=True)
