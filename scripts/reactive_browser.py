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
from pyweb.live_components import Transition, Upload
from pyweb.live_advanced import AdvancedLive
class LiveState(BaseModel):
    count: int = 0
    label: str = ''
class FileInput(BaseModel):
    file: Upload
class TemporaryInput(BaseModel):
    token: str
live=AdvancedLive(db,lambda user,name,action:name=='counter',lambda user:user['id'])
def live_increment(user,state,data,session):
    return Transition(LiveState(count=state.count+1,label=state.label),('updated',))
def live_upload(user,state,data,session):
    return Transition(LiveState(count=len(data.file.bytes()),label=state.label))
def live_consume(user,state,data,session):
    return Transition(LiveState(count=len(live.consume_upload(session,user,data.token)),label=state.label))
live.register('counter',LiveState,
    '<p id="live-count" data-pyweb-key="count" data-pyweb-optimistic="count">{{ count }}</p><p id="live-label">{{ label }}</p><p id="live-double">{{ double }}</p><label>Live label<input data-pyweb-bind="label" data-pyweb-live value="{{ label }}"></label><div data-pyweb-preserve="island">Local island</div><button type="button" data-pyweb-action="increment">Live increment</button><form data-pyweb-action="upload"><label>Small file<input type="file" name="file"></label><button type="submit">Upload small file</button></form>',
    lambda user:LiveState(),lambda user,s:{**s.model_dump(),'double':s.count*2},
    bindings=('label',),actions={'increment':(Empty,live_increment),'upload':(FileInput,live_upload),'consume':(TemporaryInput,live_consume)},events=('updated',),url_fields=('label',),stream=lambda user,state:iter(['first',state.label]))
app.include_router(live.router(auth.current_user),prefix='/api')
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
                page.evaluate("""async token=>{
                    const {mountLive}=await import('/pyweb/live.mjs');
                    const root=document.createElement('div');root.id='live-test';document.body.append(root);
                    window.liveEvents=0;root.addEventListener('pyweb:updated',()=>window.liveEvents++);
                    window.live=mountLive(root,'counter',()=>token,{debounceMs:50,morph:true,urlPrefix:'counter'});
                    await live.mount();
                    window.oldCount=root.querySelector('#live-count');
                    window.oldIsland=root.querySelector('[data-pyweb-preserve]');
                    window.oldIsland.textContent='Preserved local content';
                }""",token)
                expect(page.locator('#live-count')).to_have_text('0')
                page.get_by_role('button',name='Live increment').click()
                expect(page.locator('#live-count')).to_have_text('1')
                expect(page.locator('#live-double')).to_have_text('2')
                assert page.evaluate('window.liveEvents')==1
                assert page.evaluate("window.oldCount===document.querySelector('#live-count')")
                assert page.evaluate("window.oldIsland===document.querySelector('[data-pyweb-preserve]')")
                page.get_by_label('Live label').fill('<script>private</script>')
                expect(page.locator('#live-label')).to_have_text('<script>private</script>')
                assert page.locator('#live-label script').count()==0
                page.get_by_label('Small file').set_input_files({'name':'demo.txt','mimeType':'text/plain','buffer':b'abc'})
                page.get_by_role('button',name='Upload small file').click()
                expect(page.locator('#live-count')).to_have_text('3')
                expect(page.locator('#live-double')).to_have_text('6')
                page.evaluate('window.live.refresh()')
                expect(page.locator('#live-count')).to_have_text('3')
                assert page.evaluate("JSON.parse(new URL(location.href).searchParams.get('counter.label'))")=='<script>private</script>'
                page.evaluate("""async()=>{const address=new URL(location.href);address.searchParams.set('counter.label',JSON.stringify('restored'));await live.restoreUrl(address);}""")
                expect(page.locator('#live-label')).to_have_text('restored')
                assert page.evaluate("""async()=>{const received=[];await live.stream(text=>received.push(text));return received;}""")==['first','restored']
                page.evaluate("""async()=>{const token=await live.upload(new Blob([new Uint8Array(270000)]));await live.action('consume',{token});}""")
                expect(page.locator('#live-count')).to_have_text('270000')
                assert page.evaluate("""async()=>{try{await live.previewAction('unknown',{},'count','optimistic');return false;}catch{return document.querySelector('#live-count').textContent==='270000';}}""")
                page.evaluate('window.live.destroy()')
                assert page.locator('#live-test').get_attribute('data-pyweb-live-root') is None
                browser.close()
            print('PASS: real browser reactive button, form, escaping and origin checks')
        finally:
            server.terminate()
            try:server.wait(timeout=5)
            except subprocess.TimeoutExpired:server.kill();server.wait()


if __name__=='__main__':main()
