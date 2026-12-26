from importlib.resources import files
import shutil,subprocess
import pytest

def test_public_catalog_client(tmp_path):
    node=shutil.which("node")
    if node is None:pytest.skip("Node unavailable")
    root=files("pyweb").joinpath("templates","frontends","shared-ui")
    (tmp_path/"package.json").write_text('{"type":"module"}')
    (tmp_path/"mss-locale.js").write_bytes(root.joinpath("mss-locale.js.tmpl").read_bytes())
    (tmp_path/"mss-config.js").write_text("export const uiConfig={remoteLocales:true,multilingual:true,defaultLocale:'en'};")
    (tmp_path/"test.mjs").write_text("""
import assert from 'node:assert/strict';
import {loadRemoteLocale,translate,validateRemoteCatalog} from './mss-locale.js';
let calls=0;
globalThis.fetch=async (url,opts)=>{
 calls++;assert.equal(url,'/api/frontend/locales/ps');assert.equal(opts.credentials,'omit');
 return new Response(JSON.stringify({email:'Custom email'}),{headers:{'Content-Type':'application/json'}});
};
assert.equal(await loadRemoteLocale('ps'),true);
assert.equal(translate('email','ps'),'Custom email');
assert.equal(translate('login','ps'),'ښه راغلاست');
assert.equal(translate('constructor','ps'),'constructor');
assert.equal(await loadRemoteLocale('ps'),true);assert.equal(calls,1);
assert.throws(()=>validateRemoteCatalog(JSON.parse('{"__proto__":"x"}')));
assert.throws(()=>validateRemoteCatalog({x:1}));
await assert.rejects(loadRemoteLocale('../en'));
globalThis.fetch=async ()=>new Response('x'.repeat(262145),{headers:{'Content-Type':'application/json'}});
await assert.rejects(loadRemoteLocale('en'),/budget/);
globalThis.fetch=async ()=>new Response('',{status:404});
assert.equal(await loadRemoteLocale('ar'),false);
""")
    subprocess.run([node,str(tmp_path/"test.mjs")],check=True,capture_output=True)
