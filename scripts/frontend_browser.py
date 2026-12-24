"""Exercise each npm starter in a real browser, against a disposable generated app."""
import os, signal, subprocess, sys, time
from pathlib import Path
import httpx
from playwright.sync_api import sync_playwright, expect

def wait(url,seconds=90):
    until=time.monotonic()+seconds
    while time.monotonic()<until:
        try:
            if httpx.get(url,timeout=2).status_code==200:return
        except httpx.RequestError:pass
        time.sleep(.5)
    raise RuntimeError('Service did not become ready: '+url)

def main(root,kit):
    root=Path(root).resolve(); port={'angular':4200,'next':3000,'nuxt':3000}.get(kit,5173)
    env={**os.environ,'APP_ENV':'local','DATABASE_URL':'sqlite:///database/app.sqlite3','PYWEB_API_URL':'http://127.0.0.1:8000'}
    subprocess.run([sys.executable,'-m','pyweb.cli','migrate'],cwd=root,env=env,check=True)
    processes=[]
    try:
        processes.append(subprocess.Popen([sys.executable,'-m','pyweb.cli','serve'],cwd=root,env=env,start_new_session=True))
        wait('http://127.0.0.1:8000/api/health')
        processes.append(subprocess.Popen(['npm','run','dev'],cwd=root/'frontend',env=env,start_new_session=True))
        url=f'http://127.0.0.1:{port}';wait(url,120)
        with sync_playwright() as p:
            browser=p.chromium.launch(headless=True);page=browser.new_page();page.goto(url,wait_until='domcontentloaded')
            page.get_by_role('button',name='Check API connection').click();expect(page.locator('.mss-status')).to_have_text('API: ok')
            field=page.get_by_label('Email address',exact=True)
            expect(field).to_be_visible()
            assert 23 <= field.bounding_box()["height"] <= 29, "Desktop input is not compact"
            assert 23 <= page.get_by_role('button',name='Sign in',exact=True).bounding_box()["height"] <= 29
            page.get_by_role('button',name='Create an account').click()
            page.get_by_label('Email address',exact=True).fill('browser@example.org');page.get_by_label('Password',exact=True).fill('browser-test-password-123')
            page.get_by_role('button',name='Create account',exact=True).click();page.get_by_role('heading',name='Dashboard').wait_for();page.get_by_text('Signed in as browser@example.org').wait_for()
            expect(page.locator('mss-table')).to_be_visible();expect(page.locator('mss-workspace select').filter(has=page.locator('option[value="fa"]'))).to_have_count(0);page.get_by_role('button',name='Sign out',exact=True).click();expect(page.locator('.mss-status')).to_have_text('Signed out')
            # The kit may retain registration mode following logout.
            switch=page.get_by_role('button',name='Back to sign in')
            if switch.is_visible():switch.click()
            page.get_by_label('Email address',exact=True).fill('browser@example.org');page.get_by_label('Password',exact=True).fill('browser-test-password-123')
            page.get_by_role('button',name='Sign in',exact=True).click();page.get_by_role('heading',name='Dashboard').wait_for()
            page.get_by_role('button',name='Sign out',exact=True).click();expect(page.locator('.mss-status')).to_have_text('Signed out');browser.close()
        print('PASS:',kit,'health, registration, dashboard, logout, login')
    finally:
        for process in reversed(processes):
            if process.poll() is None:os.killpg(process.pid,signal.SIGTERM)
            try:process.wait(timeout=10)
            except subprocess.TimeoutExpired:os.killpg(process.pid,signal.SIGKILL);process.wait()
if __name__=='__main__':main(sys.argv[1],sys.argv[2])
