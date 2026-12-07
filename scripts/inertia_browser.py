"""Run the built React starter against a real HTTP server and Chromium."""
import socket
import sys
import threading
import time
from pathlib import Path

import uvicorn
from fastapi import FastAPI
from playwright.sync_api import expect, sync_playwright
from pyweb.inertia_starter import mount_inertia


def main(root):
    root=Path(root).resolve()
    app=FastAPI()
    if not mount_inertia(app,root):
        raise RuntimeError('Build the Inertia starter first')
    sock=socket.socket()
    sock.bind(('127.0.0.1',0))
    port=sock.getsockname()[1]
    url=f'http://127.0.0.1:{port}'
    server=uvicorn.Server(uvicorn.Config(app,log_level='error'))
    thread=threading.Thread(target=server.run,kwargs={'sockets':[sock]},daemon=True)
    thread.start()
    try:
        for _ in range(100):
            if server.started:break
            time.sleep(.05)
        else:raise RuntimeError('Server did not start')
        with sync_playwright() as p:
            browser=p.chromium.launch(headless=True)
            page=browser.new_page()
            errors=[]
            page.on('pageerror',lambda error:errors.append(str(error)))
            page.goto(url+'/inertia')
            expect(page.get_by_role('heading',name='Welcome to PyWeb Inertia')).to_be_visible()
            expect(page.locator('#details')).to_have_text('Deferred details loaded')
            expect(page.locator('#items li')).to_have_count(2)
            expect(page.locator('#extra')).to_have_count(0)
            page.evaluate('window.pywebNavigationMarker = 1')
            page.get_by_role('button',name='Load optional data').click()
            expect(page.locator('#extra')).to_have_text('Optional data loaded')
            page.get_by_role('button',name='Load more').click()
            expect(page.locator('#items li')).to_have_text(['Item 1','Item 2','Item 3','Item 4'])
            expect(page.locator('#details')).to_have_text('Deferred details loaded')
            page.get_by_role('button',name='Reset list').click()
            expect(page.locator('#items li')).to_have_text(['Item 1','Item 2'])
            page.get_by_role('link',name='About').click()
            expect(page.get_by_role('heading',name='About PyWeb')).to_be_visible()
            assert page.evaluate('window.pywebNavigationMarker')==1
            page.get_by_role('link',name='Home').click()
            expect(page.locator('#details')).to_have_text('Deferred details loaded')
            assert page.evaluate('window.pywebNavigationMarker')==1
            assert not errors,errors
            browser.close()
        print('PASS: React Inertia HTML boot, deferred/optional props, merge/reset and SPA navigation')
    finally:
        server.should_exit=True
        thread.join(timeout=10)
        sock.close()
        if thread.is_alive():raise RuntimeError('Server did not stop')


if __name__=='__main__':
    main(sys.argv[1])
