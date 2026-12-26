"""Real Chromium smoke test for the generated HTML app and operator UI.
Use an isolated temporary app, never a real user database. Optional playwright dependency.
"""
import os, sys, subprocess, tempfile, time, socket, shutil
from pathlib import Path
import httpx
from playwright.sync_api import sync_playwright, expect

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
                page.goto(url+'/api/operations')
                token_input=page.locator('#token')
                notice=page.locator('#notice')
                counts=page.locator('#counts')
                metrics=page.locator('#metrics')
                def queue_response(response):
                    return response.url.startswith(url+'/api/operations/queues?') and response.request.method=='GET'
                storage_before=page.evaluate('JSON.stringify([Object.entries(localStorage), Object.entries(sessionStorage)])')
                token_input.fill('invalid')
                with page.expect_response(queue_response) as denied:
                    page.locator('#load').click()
                assert denied.value.status==401
                expect(notice).to_have_text('HTTP 401')
                expect(counts).to_be_empty()
                expect(metrics).to_be_empty()

                token_input.fill(token)
                with page.expect_response(queue_response) as accepted:
                    with page.expect_response(url+'/api/operations/metrics') as measured:
                        page.locator('#load').click()
                assert accepted.value.status==200 and measured.value.status==200
                expect(notice).to_have_text('Updated.')
                expect(counts).to_contain_text('ready:')
                expect(counts).to_contain_text('expired_leases:')
                expect(metrics).to_contain_text('"route"')
                page.locator('#lock').click()
                expect(token_input).to_have_value('')
                expect(notice).to_have_text('Session cleared.')
                expect(counts).to_be_empty()
                expect(metrics).to_be_empty()
                assert page.evaluate('JSON.stringify([Object.entries(localStorage), Object.entries(sessionStorage)])')==storage_before
                browser.close()
            print('PASS: Chromium welcome page, docs navigation, operator authorization and dashboard rendering')
        finally:
            server.terminate()
            try:server.wait(timeout=5)
            except subprocess.TimeoutExpired:server.kill();server.wait()
if __name__=='__main__':main()
