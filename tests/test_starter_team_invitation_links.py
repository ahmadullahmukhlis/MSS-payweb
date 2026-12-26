from importlib.resources import files
import shutil
import subprocess
import pytest

def test_workspace_invitation_link():
    root=files("pyweb").joinpath("templates","frontends","shared-ui")
    workspace=root.joinpath("mss-workspace.js.tmpl").read_text()
    for term in ("parseInvitationFragment(location.hash)","this.#invitationToken&&this.#user","invitationView(token,this.#user","uiConfig.teams===true","Discard invitation","this.#token!==credential","this.route('teams',true)"):
        assert term in workspace

def test_invitation_fragment_validation(tmp_path):
    node=shutil.which("node")
    if node is None:pytest.skip("Node unavailable")
    root=files("pyweb").joinpath("templates","frontends","shared-ui")
    (tmp_path/"package.json").write_text('{"type":"module"}')
    for name in ("pages/auth/team-invitation-link.js","core/dom.js"):
        target=tmp_path/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(root.joinpath(name+".tmpl").read_bytes())
    target=tmp_path/"core/services/http.js";target.parent.mkdir(parents=True,exist_ok=True);target.write_text("export async function request(){throw Error('not called');}")
    script=tmp_path/"test.mjs"
    script.write_text("""
import assert from 'node:assert/strict';
import {parseInvitationFragment as parse,validateAcceptedTeam} from './pages/auth/team-invitation-link.js';
const token='a'.repeat(43);
assert.deepEqual(parse('#invitation='+token),{present:true,token});
for(const fragment of ['#/teams','#token='+token,''])assert.deepEqual(parse(fragment),{present:false});
for(const fragment of ['#invitation=bad','#invitation='+token+'&invitation='+token,'#invitation='+token+'&token='+token])assert.deepEqual(parse(fragment),{present:true});
assert.deepEqual(validateAcceptedTeam({id:1,owner_id:2,name:'Team'}),{id:1,owner_id:2,name:'Team'});
for(const row of [null,{id:0,owner_id:2,name:'Team'},{id:1,owner_id:2,name:''}])assert.throws(()=>validateAcceptedTeam(row));
""")
    subprocess.run([node,str(script)],check=True,capture_output=True)
