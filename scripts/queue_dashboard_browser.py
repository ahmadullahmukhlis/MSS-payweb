"""Exercise the real operator UI with an isolated SQLite database and Chromium."""
import os
import socket
import tempfile
import threading
import time
from pathlib import Path

import httpx
import uvicorn
from fastapi import FastAPI
from playwright.sync_api import sync_playwright, expect
from pyweb import Database, Model
from pyweb.auth import Auth
from pyweb.advanced import Metrics
from pyweb.queue import Queue
from pyweb.operations import operator_router
from pyweb.queue_history import QueueAttempt
from pyweb.queue_supervision import WorkerRegistry
from pyweb.request_diagnostics import Diagnostics,RequestDiagnosticsMiddleware
from pyweb.watchers import Watchers


def main():
    with tempfile.TemporaryDirectory() as temp:
        db=Database('sqlite:///'+str(Path(temp)/'dashboard.db'))
        auth=Auth(db,secure_cookies=False)
        Model.metadata.create_all(db.engine)
        queue=Queue(db,max_attempts=1,history=True,supervision=True)
        registry=WorkerRegistry(db);registry.start(queue.worker_id)
        def broken(_):raise RuntimeError('secret-error')
        queue.register('broken',broken);queue.register('item',lambda _:None);queue.register('notify',lambda _:None)
        failed=queue.dispatch('broken',{'secret':'hidden-payload'});assert queue.once()
        group=queue.batch([('item',1),('item',2)],on_finally='notify')
        # Exercise text-only DOM rendering of a deliberately hostile job name.
        queue.register('<img src=x onerror=alert(1)>',lambda _:None)
        queue.dispatch('<img src=x onerror=alert(1)>')
        watchers=Watchers(db);diagnostics=Diagnostics(db,watchers=watchers)
        app=FastAPI();app.add_middleware(RequestDiagnosticsMiddleware,diagnostics=diagnostics);app.include_router(auth.router);app.include_router(operator_router(auth,queue,Metrics(),[1],diagnostics=diagnostics),prefix='/api')
        sock=socket.socket();sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
        url=f'http://127.0.0.1:{port}'
        server=uvicorn.Server(uvicorn.Config(app,log_level='error'))
        thread=threading.Thread(target=server.run,kwargs={'sockets':[sock]},daemon=True);thread.start()
        try:
            for _ in range(100):
                if server.started:break
                time.sleep(.05)
            else:raise RuntimeError('Server failed to start')
            response=httpx.post(url+'/auth/register',json={'email':'operator@example.org','password':'browser-test-password'})
            response.raise_for_status();token=response.json()['access_token']
            with sync_playwright() as p:
                options={'headless':True}
                if os.getenv('PYWEB_TEST_CHROMIUM'):options['executable_path']=os.environ['PYWEB_TEST_CHROMIUM']
                browser=p.chromium.launch(**options)
                page=browser.new_page();errors=[]
                page.on('pageerror',lambda error:errors.append(str(error)))
                page.goto(url+'/api/operations')
                expect(page.locator('#jobs tr')).to_have_count(0)
                page.get_by_label('Operator token').fill(token)
                page.get_by_role('button',name='Refresh',exact=True).click()
                expect(page.locator('#jobs tr')).to_have_count(5)
                expect(page.locator('#jobs')).to_contain_text('<img src=x onerror=alert(1)>')
                assert page.locator('#jobs img').count()==0
                page.get_by_role('button',name='Load history').click()
                expect(page.locator('#history-summary')).to_contain_text('1 recorded attempts')
                expect(page.locator('#history-rows tr')).to_have_count(1)
                expect(page.locator('#history-workers')).to_contain_text(queue.worker_id)
                page.get_by_role('button',name='Refresh workers').click()
                expect(page.locator('#worker-rows tr')).to_have_count(1)
                page.once('dialog',lambda dialog:dialog.accept())
                page.get_by_role('button',name='Pause',exact=True).click()
                expect(page.get_by_role('button',name='Resume',exact=True)).to_be_visible()
                assert registry.listing()[0]['pause_requested']
                page.once('dialog',lambda dialog:dialog.accept())
                page.get_by_role('button',name='Resume',exact=True).click()
                expect(page.get_by_role('button',name='Pause',exact=True)).to_be_visible()
                assert not registry.listing()[0]['pause_requested']
                page.get_by_role('button',name='Inspect requests',exact=True).click()
                expect(page.locator('#request-rows')).to_contain_text('/auth/register')
                expect(page.locator('#request-rows tr')).to_have_count(1)
                page.get_by_role('button',name='Inspect events',exact=True).click()
                expect(page.locator('#watch-rows')).to_contain_text('query')
                page.get_by_label('Watcher',exact=True).select_option('model')
                page.get_by_role('button',name='Inspect events',exact=True).click()
                expect(page.locator('#watch-rows')).to_contain_text('model')
                page.get_by_label('State',exact=True).select_option('failed')
                page.get_by_role('button',name='Apply filters').click()
                expect(page.locator('#jobs tr')).to_have_count(1)
                page.once('dialog',lambda dialog:dialog.accept())
                page.get_by_role('button',name='Retry',exact=True).click()
                expect(page.locator('#jobs tr')).to_have_count(0)
                assert queue.stats()['pending']==4
                page.locator('#group').fill(group)
                page.get_by_role('button',name='Inspect group').click()
                expect(page.locator('#details')).to_contain_text('callback_waiting')
                page.once('dialog',lambda dialog:dialog.dismiss())
                page.get_by_role('button',name='Cancel unfinished jobs').click()
                assert queue.group_status(group)['cancelled']==0
                page.once('dialog',lambda dialog:dialog.accept())
                page.get_by_role('button',name='Cancel unfinished jobs').click()
                expect(page.locator('#details')).to_contain_text('"cancelled": 2')
                assert queue.group_status(group)['cancelled']==2
                page.get_by_role('button',name='Clear session').click()
                expect(page.get_by_label('Operator token')).to_have_value('')
                expect(page.locator('#details')).to_have_text('')
                expect(page.locator('#history-summary')).to_have_text('')
                expect(page.locator('#history-rows tr')).to_have_count(0)
                expect(page.locator('#worker-rows tr')).to_have_count(0)
                expect(page.locator('#request-rows tr')).to_have_count(0)
                expect(page.locator('#watch-rows tr')).to_have_count(0)
                expect(page.locator('#jobs tr')).to_have_count(0)
                assert page.evaluate('localStorage.length + sessionStorage.length')==0
                assert not errors, errors
                browser.close()
            print('PASS: real Chromium operator dashboard authentication, filters, retry, cancellation, XSS-safe rendering and session clearing')
        finally:
            server.should_exit=True;thread.join(timeout=10);sock.close();diagnostics.close();watchers.close();db.engine.dispose()
            if thread.is_alive():raise RuntimeError('Test server did not stop')


if __name__=='__main__':main()
