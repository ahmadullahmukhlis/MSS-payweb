from importlib.resources import files
import shutil,subprocess
import pytest

def test_code_point_length_helper(tmp_path):
    root=files("pyweb").joinpath("templates","frontends","shared-ui")
    ui=root.joinpath("mss-ui.js.tmpl").read_text()
    assert "codePointLengthError(input.value,f)" in ui
    assert "codePointLength:true" in root.joinpath("pages/auth/auth-form.js.tmpl").read_text()
    node=shutil.which("node")
    if node is None:pytest.skip("Node unavailable")
    (tmp_path/"length.mjs").write_bytes(root.joinpath("core/services/code-point-length.js.tmpl").read_bytes())
    (tmp_path/"test.mjs").write_text("""
import assert from 'node:assert/strict';
import {codePointLengthError as check} from './length.mjs';
const field={required:true,minLength:12,maxLength:256};
assert.equal(check('😀'.repeat(256),field),'');
assert.match(check('😀'.repeat(257),field),/too long|no more/);
assert.match(check('😀'.repeat(6),field),/at least/);
assert.match(check('a'.repeat(12)+String.fromCharCode(0xd800),field),/encoding/);
assert.equal(check('',{required:false,minLength:12}),'');
assert.match(check('abc',{minLength:5,maxLength:1}),/configuration/);
""")
    subprocess.run([node,str(tmp_path/"test.mjs")],check=True,capture_output=True)
