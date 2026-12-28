import shutil,subprocess
import pytest
from pyweb.livewire_browser import install
def test_install_and_versioned_transport(tmp_path):
    asset=install(tmp_path)
    original=asset.read_bytes()
    assert install(tmp_path)==asset
    assert asset.read_bytes()==original
    asset.write_bytes(b"locally modified transport")
    with pytest.raises(FileExistsError):install(tmp_path)
    assert asset.read_bytes()==b"locally modified transport"
    asset.write_bytes(original)
    node=shutil.which("node")
    if not node:pytest.skip("Node required")
    script=tmp_path/"test.mjs"
    script.write_text("""import assert from 'node:assert/strict';
import {Component} from './livewire.mjs';
const calls=[];let version=0;
const c=new Component('Counter',{request:async (url,opts)=>{
calls.push([url,JSON.parse(opts.body)]);
return {ok:true,status:url.endsWith('/unmount')?204:200,json:async()=>({instance:'a'.repeat(32),version:version++,html:'<p>ok</p>',events:[]})};
}});
await c.mount();await c.action('sync',{count:1});
assert.equal(calls[1][1].version,0);assert.equal(c.state.version,1);
await c.unmount();assert.equal(c.state,null);
""")
    subprocess.run([node,str(script)],check=True,timeout=15)
