from importlib.resources import files
import shutil,subprocess
import pytest

def test_download_browser_admission(tmp_path):
    node=shutil.which("node")
    if node is None:pytest.skip("Node unavailable")
    root=files("pyweb").joinpath("templates","frontends","shared-ui")
    (tmp_path/"package.json").write_text('{"type":"module"}')
    for name in ("core/services/signed-download-client.js","core/interceptors/http-interceptors.js"):
        target=tmp_path/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(root.joinpath(name+".tmpl").read_bytes())
    (tmp_path/"test.mjs").write_text("""
import assert from 'node:assert/strict';
import {signedDownloadClient,validateDownloadLink} from './core/services/signed-download-client.js';
const client=signedDownloadClient(()=>'a'.repeat(43));
globalThis.fetch=()=>{throw Error('Unexpected request');};
for(const object of ['bad space','foo/%2F','foo/../bar','é.txt','foo//bar'])await assert.rejects(client.issue({object}),/Invalid download object/);
await assert.rejects(client.issue({object:'safe',filename:'😀'.repeat(64)}),/Invalid filename/);
const path='/downloads/temporary',url=path+'?'+new URLSearchParams({object:'safe',subject:'a'.repeat(64),sha256:'b'.repeat(64),size:'1',filename:'safe',signature:'sig'});
const link=validateDownloadLink(url,path,'safe');
assert.throws(()=>validateDownloadLink(url.replace('signature=sig','signature=%ZZ'),path,'safe'));
assert.throws(()=>validateDownloadLink(url.replace('signature=sig','signature=%FF'),path,'safe'));
await assert.rejects(client.fetch({...link,bytes:2,expires:Date.now()+10000}),/metadata changed/);
""")
    subprocess.run([node,str(tmp_path/"test.mjs")],check=True,capture_output=True)
