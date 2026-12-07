"""Real browser exercise of declarative component actions on an isolated app."""
import os, socket, subprocess, sys, tempfile, time
from pathlib import Path
import httpx
from playwright.sync_api import sync_playwright, expect


def main():
    with tempfile.TemporaryDirectory() as tmp:
        env={**os.environ,'APP_ENV':'local','DATABASE_URL':'sqlite:///database/app.sqlite3'}
        subprocess.run([sys.executable,'-m','pyweb.cli','new','demo','--frontend','html'],cwd=tmp,env=env,check=True)
        root=Path(tmp)/'demo'
        subprocess.run([sys.executable,'-m','pyweb.cli','migrate'],cwd=root,env=env,check=True)
        with (root/'main.py').open('a') as f:
            f.write("""
from pydantic import BaseModel, ConfigDict
from pyweb.reactive import Components
class Empty(BaseModel):
    model_config=ConfigDict(extra='forbid')
class SetValue(BaseModel):
    value: str
state={}
components=Components(lambda user,name:name=='counter')
def load_counter(user):
    return {'value':state.get(user['id'],'0')}
def increment(user,data):
    state[user['id']]=str(int(state.get(user['id'],'0'))+1)
def set_value(user,data):
    state[user['id']]=data.value
components.register('counter', '<p id="value">{{ value }}</p><button type="button" data-pyweb-action="increment">Increment</button><form data-pyweb-action="set_value"><label>Value<input name="value"></label><button type="submit">Save</button></form>',load_counter,{'increment':(Empty,increment),'set_value':(SetValue,set_value)})
app.include_router(components.router(auth.current_user),prefix='/api')
""")
        with socket.socket() as sock:
            sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
        url=f'http://127.0.0.1:{port}'
        server=subprocess.Popen([sys.executable,'-m','pyweb.cli','serve','--port',str(port)],cwd=root,env=env)
        try:
            for _ in range(100):
                try:
                    if httpx.get(url+'/api/health',timeout=.5).status_code==200:break
                except httpx.RequestError:pass
                time.sleep(.2)
            else:raise RuntimeError('Server not ready')
            response=httpx.post(url+'/api/auth/register',json={'email':'component@example.org','password':'test-password-123'})
            response.raise_for_status();token=response.json()['access_token']
            with sync_playwright() as p:
                browser=p.chromium.launch(headless=True)
                page=browser.new_page();page.goto(url)
                page.evaluate("""async token=>{
                    const {mountComponent}=await import('/pyweb/components.js');
                    const root=document.createElement('div');root.id='component-test';document.body.append(root);
                    window.component=mountComponent(root,'counter',()=>token);
                    await window.component.refresh();
                }""",token)
                expect(page.locator('#value')).to_have_text('0')
                page.get_by_role('button',name='Increment').click()
                expect(page.locator('#value')).to_have_text('1')
                page.get_by_label('Value').fill('<script>untrusted</script>')
                page.get_by_role('button',name='Save').click()
                expect(page.locator('#value')).to_have_text('<script>untrusted</script>')
                assert page.locator('#value script').count()==0
                page.evaluate("window.component.destroy()")
                assert page.evaluate("""async()=>{
                    const {mountComponent}=await import('/pyweb/components.js');
                    try{mountComponent(document.body,'counter',()=>'', 'https://example.invalid/api');return false;}
                    catch{return true;}
                }""")
                browser.close()
            print('PASS: real browser reactive button, form, escaping and origin checks')
        finally:
            server.terminate()
            try:server.wait(timeout=5)
            except subprocess.TimeoutExpired:server.kill();server.wait()


if __name__=='__main__':main()
