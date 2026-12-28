from importlib.resources import files
import shutil
import subprocess
import pytest

def test_team_context_integration():
    root=files("pyweb").joinpath("templates","frontends","shared-ui")
    assert "teamContextPanel(getToken,team,user)" in root.joinpath("pages","auth","team-manager.js.tmpl").read_text()
    source=root.joinpath("pages","auth","team-context-panel.js.tmpl").read_text()
    for contract in ("/account/active-team","/members/report","/by-role","/invitations/counts","Next member page","Next invitation page","AbortController"):
        assert contract in source

def test_team_page_validation(tmp_path):
    node=shutil.which("node")
    if node is None:pytest.skip("Node unavailable")
    root=files("pyweb").joinpath("templates","frontends","shared-ui")
    (tmp_path/"package.json").write_text('{"type":"module"}')
    for name in ("pages/auth/team-context-panel.js","pages/auth/invitation-retention-panel.js","core/dom.js","core/interceptors/http-interceptors.js","core/services/recent-confirmation.js"):
        path=tmp_path/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(root.joinpath(name+".tmpl").read_bytes())
    script=tmp_path/"test.mjs"
    script.write_text("""
import assert from 'node:assert/strict';
import {validateRoster,validateInvitePage} from './pages/auth/team-context-panel.js';
const member={user_id:2,role:'member'},invite={email:'a@example.test',role:'admin',expires:2000000000};
assert.deepEqual(validateRoster({members:[member],next_after:2}),{members:[member],next_after:2});
assert.throws(()=>validateRoster({members:[member,member],next_after:null}));
assert.throws(()=>validateRoster({members:[member],next_after:null},2));
assert.throws(()=>validateRoster({members:[{...member,role:'other'}],next_after:null}));
assert.deepEqual(validateInvitePage({invitations:[invite],next_after:null}),{invitations:[invite],next_after:null});
assert.throws(()=>validateInvitePage({invitations:[invite],next_after:'other@example.test'}));
""")
    result=subprocess.run([node,str(script)],capture_output=True,text=True,timeout=15)
    assert result.returncode==0,result.stdout+result.stderr
