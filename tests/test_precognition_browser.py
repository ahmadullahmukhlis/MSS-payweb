import shutil,subprocess
import pytest
from pyweb.precognition_browser import install
def test_preview_cancellation(tmp_path):
    install(tmp_path)
    node=shutil.which("node")
    if not node:pytest.skip("Node required")
    script=tmp_path/"test.mjs"
    script.write_text("""import assert from 'node:assert/strict';
import {Preview} from './precognition.mjs';
let calls=0;const p=new Preview('/validate',{delay:5,request:async (url,options)=>{
calls++;assert.equal(options.headers.get('Precognition'),'true');
assert.equal(options.headers.get('Precognition-Validate-Only'),'email');
assert.equal(options.cache,'no-store');assert.equal(options.redirect,'error');
return new Response(JSON.stringify({errors:{email:['Invalid'],extra:['Hidden']}}),{status:422,headers:{'Content-Type':'application/json'}});
}});
const a=p.validate({email:'a'},['email']);const b=p.validate({email:'b'},['email']);
assert.equal(await a,null);const result=await b;
assert.deepEqual(result.errors.email,['Invalid']);assert.equal(result.errors.extra,undefined);assert.equal(calls,1);
""")
    result=subprocess.run([node,str(script)],capture_output=True,text=True,timeout=15)
    assert result.returncode==0,result.stdout+result.stderr
