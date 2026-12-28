import json, os, sys, subprocess, shutil
from pathlib import Path
import pytest
from pyweb.scaffold import new_project, frontend

KITS = [('angular','angular.json','src/app.html','src/api.ts','ng build'),('next','next.config.mjs','app/page.tsx','lib/api.ts','next build'),('nuxt','nuxt.config.ts','app/app.vue','lib/api.ts','nuxt build')]

@pytest.mark.parametrize('kind,config,page,api,build',KITS)
def test_builtin_starter(tmp_path,monkeypatch,kind,config,page,api,build):
    monkeypatch.chdir(tmp_path)
    calls=[]
    monkeypatch.setattr(subprocess,'run',lambda *a,**kw:calls.append((a,kw)))
    root=new_project('demo',kind)
    f=root/'frontend'; manifest=json.loads((f/'package.json').read_text())
    assert manifest['scripts']['build']==build
    assert (f/config).exists() and (f/page).exists()
    public=f/'public'
    workspace=(public/'mss-workspace.js').read_text()
    assert 'createAuthForm(mode)' in workspace and 'createAccountTable' in workspace
    assert 'register' in (public/'pages/auth/auth-form.js').read_text()
    assert 'dashboard' in workspace
    if kind=='angular':
        entry=(f/'src/app.ts').read_text()
        assert 'ngAfterViewInit' in entry and "document.createElement('mss-workspace')" in entry
        assert 'attachNativeRouter' in entry
    elif kind=='next':
        assert '<RoutedWorkspace/>' in (f/'app/layout.tsx').read_text()
        entry=(f/'app/routed-workspace.tsx').read_text()
        assert 'useEffect(' in entry and 'mountRoutedWorkspace' in entry
    else:
        entry=(f/page).read_text()
        assert 'onMounted(' in entry and 'mountRoutedWorkspace' in entry
    assert '/auth/logout' in (f/api).read_text() and '/auth/me' in (f/api).read_text()
    assert not calls
    another=new_project('installed','api'); frontend(another,kind,True)
    assert calls==[((['npm','install','--progress'],),{'cwd':another/'frontend','check':True})]
    with pytest.raises(ValueError,match='already exists'):frontend(another,kind)

@pytest.mark.parametrize('kind,config,page,api,build',KITS)
def test_cli_starter(tmp_path,kind,config,page,api,build):
    env={**os.environ,'PYTHONPATH':str(Path(__file__).resolve().parents[1]/'src')}
    def cli(*args,cwd=tmp_path):
        return subprocess.run([sys.executable,'-m','pyweb.cli',*args],cwd=cwd,env=env,check=True,capture_output=True,text=True)
    assert f'{kind} - built-in starter' in cli('frontend:list').stdout
    cli('new','demo','--frontend',kind)
    assert (tmp_path/'demo/frontend'/page).exists()
    cli('new','existing','--frontend','api')
    cli('frontend',kind,cwd=tmp_path/'existing')
    assert (tmp_path/'existing/frontend'/config).exists()

@pytest.mark.skipif(not shutil.which('node'),reason='Node unavailable')
def test_api_client_contract(tmp_path,monkeypatch):
    major=int(subprocess.check_output(['node','-p','process.versions.node.split(".")[0]'],text=True))
    if major < 22: pytest.skip('Node 22+ required for native TypeScript stripping')
    monkeypatch.chdir(tmp_path)
    root=new_project('demo','angular')
    script=tmp_path/'contract.mjs'
    script.write_text('''import assert from 'node:assert/strict';
import {api} from './demo/frontend/src/api.ts';
const calls=[]; globalThis.fetch=async (path,opts)=>{calls.push([path,opts]); if(path.endsWith('/logout'))return new Response(null,{status:204});if(path.endsWith('/login'))return Response.json({access_token:'test',token_type:'bearer',expires_in:86400});if(path.endsWith('/register'))return Response.json({detail:'Account already exists'},{status:409});return Response.json({id:1,email:'demo@example.org',status:'ok'});};
assert.equal((await api.health()).status,'ok');const token=(await api.authenticate('login','demo@example.org','test-password')).access_token;assert.equal(token,'test');assert.equal((await api.me(token)).email,'demo@example.org');await api.logout(token);assert.equal(calls[2][1].headers.get('Authorization'),'Bearer test');assert.equal(calls[1][1].headers.get('Content-Type'),'application/json');assert.equal(calls[3][1].method,'POST');await assert.rejects(()=>api.authenticate('register','demo@example.org','test-password'),/Account already exists/);
''')
    subprocess.run(['node','--experimental-strip-types',str(script)],check=True,capture_output=True,text=True)
