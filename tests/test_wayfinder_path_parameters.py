import shutil,subprocess
import pytest
from fastapi import FastAPI
from pyweb.wayfinder import generate_typescript
def test_runtime_path_parameter_validation(tmp_path):
    app=FastAPI()
    @app.get("/orders/{id}",name="orders.show")
    def show(id:str):return {}
    code=generate_typescript(app,names=["orders.show"])
    assert "pathParameter(params" in code
    tsc,node=shutil.which("tsc"),shutil.which("node")
    if not tsc or not node:pytest.skip("Node and TypeScript required")
    source=tmp_path/"routes.ts";source.write_text(code)
    subprocess.run([tsc,str(source),"--strict","--target","ES2020","--module","commonjs"],check=True,timeout=30)
    script=tmp_path/"test.cjs"
    script.write_text("""const assert=require('node:assert/strict');
const build=require('./routes.js').routes['orders.show'];
assert.equal(build({id:'a b'}).url,'/orders/a%20b');
assert.equal(build({id:42}).url,'/orders/42');
for(const id of ['.','..','','a/b',String.fromCharCode(92),'a'+String.fromCharCode(0),Infinity,NaN,null,{}])assert.throws(()=>build({id}));
""")
    subprocess.run([node,str(script)],check=True,timeout=15)
