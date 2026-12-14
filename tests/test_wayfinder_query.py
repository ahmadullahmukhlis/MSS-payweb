import shutil,subprocess
from pathlib import Path
import pytest
from fastapi import FastAPI
from pyweb.wayfinder_query import generate

def test_generated_typescript_and_runtime(tmp_path):
    app=FastAPI()
    @app.get("/orders/{order_id}",name="orders.show")
    def show(order_id:int):return {}
    source=generate(app,names=["orders.show"])
    assert "export function withQuery" in source
    tsc=shutil.which("tsc")
    node=shutil.which("node")
    if not tsc or not node:pytest.skip("TypeScript compiler and Node required")
    path=tmp_path/"routes.ts";path.write_text(source)
    subprocess.run([tsc,str(path),"--strict","--target","ES2020","--module","commonjs"],check=True,timeout=30)
    script=tmp_path/"test.cjs"
    script.write_text("""const assert=require('node:assert/strict');
const {routes,withQuery,form}=require('./routes.js');
const route=routes['orders.show']({order_id:42});
assert.equal(withQuery(route,{q:'hello world',tag:['x','y'],empty:null}).url,'/orders/42?q=hello+world&tag=x&tag=y');
assert.deepEqual(form(route),{action:'/orders/42',method:'get'});
assert.throws(()=>form({url:'/orders',method:'DELETE'}));
assert.throws(()=>withQuery({url:'//evil.example',method:'GET'}));
""")
    subprocess.run([node,str(script)],check=True,timeout=15)
