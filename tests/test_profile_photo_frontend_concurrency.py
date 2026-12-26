import shutil
import subprocess
from importlib.resources import files
import pytest

def test_photo_concurrency_contract():
    source=files("pyweb").joinpath("templates","frontends","shared-ui","pages","auth","profile-photo.js.tmpl").read_text()
    for term in ("If-Match","If-None-Match","error.status===412","AbortController","URL.revokeObjectURL","max_bytes","cropper.inert","credentials:'same-origin'"):
        assert term in source

def test_profile_photo_module_syntax(tmp_path):
    node=shutil.which("node")
    if node is None:pytest.skip("Node unavailable")
    source=files("pyweb").joinpath("templates","frontends","shared-ui","pages","auth","profile-photo.js.tmpl")
    script=tmp_path/"photo.mjs";script.write_bytes(source.read_bytes())
    subprocess.run([node,"--check",str(script)],check=True,capture_output=True)
