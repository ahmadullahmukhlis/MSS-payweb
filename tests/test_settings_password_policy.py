from importlib.resources import files
import shutil
import subprocess
import pytest

def test_settings_password_policy_contract():
    root=files("pyweb").joinpath("templates","frontends","shared-ui")
    source=root.joinpath("pages","auth","account-settings.js.tmpl").read_text()
    for term in ("fetchPasswordRequirements","passwordRequirementText","validateNewPassword(data.new_password,policy)","data.new_password!==data.password_confirmation","data.password===data.new_password","getToken()!==token","policyTask=null","section('Password',policyNotice,change)"):
        assert term in source

def test_settings_policy_module_syntax(tmp_path):
    node=shutil.which("node")
    if node is None:pytest.skip("Node unavailable")
    root=files("pyweb").joinpath("templates","frontends","shared-ui")
    for name in ("pages/auth/account-settings.js","core/services/password-requirements.js"):
        path=tmp_path/(name.split("/")[-1]+".mjs")
        path.write_bytes(root.joinpath(name+".tmpl").read_bytes())
        subprocess.run([node,"--check",str(path)],check=True,capture_output=True)
