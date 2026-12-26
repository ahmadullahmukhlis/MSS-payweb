from importlib.resources import files
import shutil,subprocess
import pytest

def test_conditional_active_team_client(tmp_path):
    node=shutil.which("node")
    if node is None:pytest.skip("Node unavailable")
    root=files("pyweb").joinpath("templates","frontends","shared-ui")
    (tmp_path/"package.json").write_text('{"type":"module"}')
    for name in ("pages/auth/team-context-panel.js","core/dom.js","core/interceptors/http-interceptors.js"):
        target=tmp_path/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(root.joinpath(name+".tmpl").read_bytes())
    (tmp_path/"pages/auth/invitation-retention-panel.js").write_text("export function invitationRetentionPanel(){}")
    script=tmp_path/"test.mjs"
    script.write_text("""
import assert from 'node:assert/strict';
import {validateActiveTeam} from './pages/auth/team-context-panel.js';
const team={id:1,name:'Team',role:'admin'};
for(const state of [{team,selected_id:1,stale:false},{team:null,selected_id:1,stale:true},{team:null,selected_id:null,stale:false}])assert.equal(validateActiveTeam(state,true),state);
for(const state of [{team,selected_id:2,stale:false},{team,selected_id:1,stale:true},{team:null,selected_id:null,stale:true},{team:null,selected_id:true,stale:false}])assert.throws(()=>validateActiveTeam(state,true));
assert.equal(validateActiveTeam({team},false).team,team);
""")
    subprocess.run([node,str(script)],check=True,capture_output=True)
