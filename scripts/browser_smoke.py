"""Real Chromium smoke test for the generated HTML app and operator UI.
Use an isolated temporary app, never a real user database. Optional playwright dependency.
"""
import os, sys, subprocess, tempfile, time, socket, shutil
from pathlib import Path
import httpx
from playwright.sync_api import sync_playwright

def main():
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp); env={**os.environ,'APP_ENV':'local','DATABASE_URL':'sqlite:///database/app.sqlite3','PYWEB_OPERATOR_IDS':'1'}
        subprocess.run([sys.executable,'-m','pyweb.cli','new','demo','--frontend','html'],cwd=root,env=env,check=True)
        root=root/'demo'
        subprocess.run([sys.executable,'-m','pyweb.cli','migrate'],cwd=root,env=env,check=True)
        with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
        url=f'http://127.0.0.1:{port}'
        server=subprocess.Popen([sys.executable,'-m','pyweb.cli','serve','--port',str(port)],cwd=root,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        try:
            for _ in range(80):
                try:
                    if httpx.get(url+'/api/health',timeout=.5).status_code==200:break
                except httpx.RequestError:pass
                time.sleep(.15)
            else:raise RuntimeError('Application did not become ready')
            r=httpx.post(url+'/api/auth/register',json={'email':'operator@example.org','password':'isolated-demo-password-123'});r.raise_for_status();token=r.json()['access_token']
            with sync_playwright() as p:
                executable=os.getenv('PYWEB_CHROMIUM') or shutil.which('chromium')
                browser=p.chromium.launch(headless=True,executable_path=executable or None,args=['--no-sandbox'] if os.geteuid()==0 else [])
                page=browser.new_page();page.goto(url);assert 'Welcome to PyWeb' in page.locator('h1').inner_text()
                page.get_by_role('link',name='API documentation').click();page.wait_for_url('**/docs');assert page.locator('title').count()==1
                page.goto(url+'/api/operations');page.locator('#token').fill('invalid');page.locator('#load').click();page.wait_for_function("document.querySelector('#error').textContent.includes('401')")
                page.locator('#token').fill(token);page.locator('#load').click();page.wait_for_function("document.querySelector('#queue').textContent.includes('counts')");page.wait_for_function("document.querySelector('#metrics').textContent.includes('route')");assert page.locator('#error').inner_text()==''
                browser.close()
            print('PASS: Chromium welcome page, docs navigation, operator authorization and dashboard rendering')
        finally:
            server.terminate()
            try:server.wait(timeout=5)
            except subprocess.TimeoutExpired:server.kill();server.wait()
if __name__=='__main__':main()
