"""Playwright browser matrices and isolated concurrent user contexts."""
from contextlib import contextmanager,ExitStack
from .dusk import Browser
from .http_client import _origin
@contextmanager
def sessions(base_url,*,engine="chromium",users=2,headless=True,timeout_ms=10000):
    base=_origin(base_url)
    if engine not in ("chromium","firefox","webkit") or type(users) is not int or not 1<=users<=8 or type(headless) is not bool or type(timeout_ms) is not int or not 100<=timeout_ms<=120000:raise ValueError("Invalid browser settings")
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p,ExitStack() as stack:
        browser=getattr(p,engine).launch(headless=headless)
        stack.callback(browser.close)
        result=[]
        for _ in range(users):
            context=browser.new_context()
            stack.callback(context.close)
            context.set_default_timeout(timeout_ms)
            result.append(Browser(context.new_page(),base))
        yield tuple(result)
