from importlib.resources import files
import subprocess,shutil
import pytest

def test_http_validation_contract(tmp_path):
    node=shutil.which("node")
    if node is None:pytest.skip("Node unavailable")
    root=files("pyweb").joinpath("templates","frontends","shared-ui","core","interceptors")
    (tmp_path/"http.mjs").write_bytes(root.joinpath("http-interceptors.js.tmpl").read_bytes())
    script=tmp_path/"test.mjs"
    script.write_text("""
import assert from 'node:assert/strict';
import {validationFields,unwrapResponse,requestHeaders} from './http.mjs';
const fields=validationFields([{loc:['body','email'],type:'missing',input:'private'},{loc:['body','rows',0,'name'],type:'string_too_short'},{loc:['body','__proto__'],type:'missing'},{loc:['query','q'],type:'missing'},{loc:['body','email'],type:'missing'}]);
assert.deepEqual({...fields},{email:['This field is required.'],'rows.0.name':['Value is too short.']});
assert.ok(!JSON.stringify(fields).includes('private'));
assert.equal(Object.getPrototypeOf(fields),null);
const response=new Response(JSON.stringify({detail:[{loc:['body','password'],type:'string_too_short',input:'secret'}]}),{status:422,headers:{'Retry-After':'12','Content-Type':'application/json'}});
await assert.rejects(unwrapResponse(response),error=>error.status===422&&error.retryAfter===12&&error.fieldErrors.password[0]==='Value is too short.'&&!JSON.stringify(error).includes('secret'));
assert.equal(requestHeaders({},'csrf:'+'a'.repeat(43)).get('X-CSRF-Token'),'a'.repeat(43));
assert.equal(await unwrapResponse(new Response(null,{status:204})),undefined);
""")
    subprocess.run([node,str(script)],check=True,capture_output=True)
