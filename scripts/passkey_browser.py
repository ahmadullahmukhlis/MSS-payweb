"""Real WebAuthn ceremony using Chromium's virtual authenticator, not mocked signatures."""
import os, sys, subprocess, tempfile, time
from pathlib import Path
import httpx
from playwright.sync_api import sync_playwright

def main():
    with tempfile.TemporaryDirectory() as tmp:
        env={**os.environ,'APP_ENV':'local','DATABASE_URL':'sqlite:///database/app.sqlite3','PYWEB_PASSKEY_RP_ID':'localhost','PYWEB_PASSKEY_ORIGIN':'http://localhost:8000'}
        subprocess.run([sys.executable,'-m','pyweb.cli','new','demo','--frontend','html'],cwd=tmp,env=env,check=True)
        root=Path(tmp)/'demo';subprocess.run([sys.executable,'-m','pyweb.cli','migrate'],cwd=root,env=env,check=True)
        server=subprocess.Popen([sys.executable,'-m','pyweb.cli','serve'],cwd=root,env=env)
        url='http://localhost:8000'
        try:
            for _ in range(100):
                try:
                    if httpx.get(url+'/api/health',timeout=.5).status_code==200:break
                except httpx.RequestError:pass
                time.sleep(.2)
            else:raise RuntimeError('Application did not start')
            with sync_playwright() as p:
                browser=p.chromium.launch(headless=True);ctx=browser.new_context();page=ctx.new_page();page.goto(url)
                cdp=ctx.new_cdp_session(page);cdp.send('WebAuthn.enable');cdp.send('WebAuthn.addVirtualAuthenticator',{'options':{'protocol':'ctap2','transport':'internal','hasResidentKey':True,'hasUserVerification':True,'isUserVerified':True,'automaticPresenceSimulation':True}})
                result=page.evaluate('''async()=>{
                  const email='passkey@example.org',password='browser-test-password-123';
                  async function post(path,data,token){const r=await fetch('/api/auth'+path,{method:'POST',headers:{'Content-Type':'application/json',...(token?{Authorization:'Bearer '+token}:{})},body:JSON.stringify(data)});if(!r.ok)throw Error(path+' '+r.status+' '+await r.text());return r.json()}
                  const access=(await post('/register',{email,password})).access_token;
                  const enrollment=await post('/passkeys/enroll/start',{password},access);
                  const credential=await navigator.credentials.create({publicKey:PublicKeyCredential.parseCreationOptionsFromJSON(enrollment.options)});
                  await post('/passkeys/enroll/finish',{ceremony:enrollment.ceremony,credential:credential.toJSON()},access);
                  const login=await post('/passkeys/login/start',{email});
                  const assertion=await navigator.credentials.get({publicKey:PublicKeyCredential.parseRequestOptionsFromJSON(login.options)});
                  await post('/passkeys/login/finish',{email,ceremony:login.ceremony,credential:assertion.toJSON()});
                  const me=await fetch('/api/auth/session/me');return {status:me.status,user:await me.json()};
                }''')
                assert result['status']==200 and result['user']['email']=='passkey@example.org';browser.close()
            print('PASS: real virtual-authenticator enrollment, signature verification and browser session')
        finally:
            server.terminate()
            try:server.wait(timeout=5)
            except subprocess.TimeoutExpired:server.kill();server.wait()
if __name__=='__main__':main()
