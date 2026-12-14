import shutil,subprocess
import pytest
from pyweb.livewire_browser import install as transport
from pyweb.livewire_dom import install
def test_typed_binding_contract(tmp_path):
    transport(tmp_path);install(tmp_path)
    node=shutil.which("node")
    if not node:pytest.skip("Node required")
    script=tmp_path/"test.mjs"
    script.write_text("""import assert from 'node:assert/strict';
import {bindings} from './livewire-dom.mjs';
const fields=[{dataset:{liveModel:'qty',liveType:'integer'},value:'2'},{dataset:{liveModel:'active'},type:'checkbox',checked:true}];
const form={querySelectorAll:()=>fields};
assert.deepEqual({...bindings(form,new Set(['qty','active']))},{qty:2,active:true});
assert.throws(()=>bindings(form,new Set(['qty'])));
fields[0].value='2.5';assert.throws(()=>bindings(form,new Set(['qty','active'])));
""")
    subprocess.run([node,str(script)],check=True,timeout=15)
