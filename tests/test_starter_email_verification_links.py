from importlib.resources import files
import shutil
import subprocess
import pytest

def test_typed_email_action_links():
    root=files("pyweb")
    shared=root.joinpath("templates","frontends","shared-ui")
    workspace=shared.joinpath("mss-workspace.js.tmpl").read_text()
    assert "parseAccountActionFragment(location.hash)" in workspace
    assert "fragment.kind==='verify-email'" in workspace
    assert "history.replaceState(null,'',location.pathname+location.search)" in workspace
    breeze=root.joinpath("templates","breeze_recovery","form.js.tmpl").read_text()
    assert "field.value=token" in breeze
    assert "kind===expected" in breeze

def test_action_fragment_parser(tmp_path):
    node=shutil.which("node")
    if node is None:pytest.skip("Node unavailable")
    shared=files("pyweb").joinpath("templates","frontends","shared-ui")
    (tmp_path/"package.json").write_text('{"type":"module"}')
    for name in ("pages/auth/email-verification-link.js","core/dom.js"):
        target=tmp_path/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(shared.joinpath(name+".tmpl").read_bytes())
    target=tmp_path/"core/services/http.js";target.parent.mkdir(parents=True,exist_ok=True);target.write_text("export async function request(){throw Error('not called');}")
    script=tmp_path/"test.mjs"
    script.write_text("""
import assert from 'node:assert/strict';
import {parseAccountActionFragment as parse} from './pages/auth/email-verification-link.js';
const token='a'.repeat(43);
assert.deepEqual(parse('#token='+token),{present:true,kind:'reset-password',token});
assert.deepEqual(parse('#token='+token+'&action=verify-email'),{present:true,kind:'verify-email',token});
assert.deepEqual(parse('#/settings'),{present:false});
assert.deepEqual(parse('#invitation='+token),{present:false});
for(const hash of ['#token=bad','#action=verify-email','#token='+token+'&action=unknown','#token='+token+'&token='+token,'#token='+token+'&action=verify-email&action=reset-password','#token='+token+'&extra=x'])assert.deepEqual(parse(hash),{present:true});
""")
    subprocess.run([node,str(script)],check=True,capture_output=True)
