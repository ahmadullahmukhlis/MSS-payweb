"""Fluent synchronous browser testing with isolated Playwright contexts."""
from contextlib import contextmanager
from urllib.parse import urlsplit
from .http_client import _origin, _path

class Browser:
    def __init__(self, page, base_url, *, expect=None):
        self.page, self.base_url = page, _origin(base_url)
        if expect is None:
            from playwright.sync_api import expect
        self.expect = expect

    def visit(self, path):
        self.page.goto(self.base_url + _path(path), wait_until="domcontentloaded")
        return self

    def click(self, selector):
        self.page.locator(selector).click()
        return self

    def type(self, selector, text):
        self.page.locator(selector).fill(text)
        return self

    def select(self, selector, value):
        self.page.locator(selector).select_option(value=value)
        return self

    def assert_visible(self, selector):
        self.expect(self.page.locator(selector)).to_be_visible()
        return self

    def assert_text(self, selector, text):
        self.expect(self.page.locator(selector)).to_have_text(text)
        return self

    def assert_value(self, selector, value):
        self.expect(self.page.locator(selector)).to_have_value(value)
        return self

    def assert_path(self, path):
        self.expect(self.page).to_have_url(self.base_url + _path(path))
        return self

    def back(self):
        self.page.go_back(wait_until='domcontentloaded');return self

    def forward(self):
        self.page.go_forward(wait_until='domcontentloaded');return self

    def refresh(self):
        self.page.reload(wait_until='domcontentloaded');return self

    def assert_title(self,title):
        if not isinstance(title,str):raise TypeError('Expected title')
        self.expect(self.page).to_have_title(title);return self

    def assert_text_contains(self,selector,text):
        if not isinstance(text,str):raise TypeError('Expected text')
        self.expect(self.page.locator(selector)).to_contain_text(text);return self
 
    def check(self, selector):
        self.page.locator(selector).check()
        return self

    def uncheck(self, selector):
        self.page.locator(selector).uncheck()
        return self

    def press(self, selector, key):
        self.page.locator(selector).press(key)
        return self

    def hover(self, selector):
        self.page.locator(selector).hover()
        return self

    def assert_hidden(self, selector):
        self.expect(self.page.locator(selector)).to_be_hidden()
        return self

@contextmanager
def browser_session(base_url, *, headless=True, timeout_ms=10000):
    if type(headless) is not bool or type(timeout_ms) is not int or not 100 <= timeout_ms <= 120000:
        raise ValueError("Invalid browser configuration")
    base = _origin(base_url)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as playwright:
        engine = playwright.chromium.launch(headless=headless)
        try:
            context = engine.new_context()
            try:
                context.set_default_timeout(timeout_ms)
                yield Browser(context.new_page(), base)
            finally:
                context.close()
        finally:
            engine.close()
