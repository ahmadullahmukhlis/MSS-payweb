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

    def assert_enabled(self, selector):
        self.expect(self.page.locator(selector)).to_be_enabled()
        return self

    def assert_disabled(self, selector):
        self.expect(self.page.locator(selector)).to_be_disabled()
        return self

    def assert_checked(self, selector):
        self.expect(self.page.locator(selector)).to_be_checked()
        return self

    def assert_unchecked(self, selector):
        self.expect(self.page.locator(selector)).not_to_be_checked()
        return self

    def assert_focused(self, selector):
        self.expect(self.page.locator(selector)).to_be_focused()
        return self

    def assert_editable(self, selector):
        self.expect(self.page.locator(selector)).to_be_editable()
        return self

    def assert_count(self, selector, count):
        if type(count) is not int or not 0<=count<=100000:
            raise ValueError("Invalid expected count")
        self.expect(self.page.locator(selector)).to_have_count(count)
        return self

    def assert_attribute(self, selector, name, value):
        self.expect(self.page.locator(selector)).to_have_attribute(name,value)
        return self

    def focus(self, selector):
        self.page.locator(selector).focus()
        return self

    def double_click(self, selector):
        self.page.locator(selector).dblclick()
        return self

    def wait_for_path(self,path,*,timeout=10000):
        if type(timeout) is not int or not 100<=timeout<=120000:
            raise ValueError("Invalid navigation timeout")
        self.page.wait_for_url(self.base_url+_path(path),timeout=timeout)
        return self

    def assert_css(self,selector,name,value):
        self.expect(self.page.locator(selector)).to_have_css(name,value)
        return self

    def assert_class(self,selector,name):
        import re
        if not isinstance(name,str) or not name or len(name)>200 or any(c.isspace() for c in name):
            raise ValueError("Expected one class token")
        self.expect(self.page.locator(selector)).to_have_class(re.compile(r"(?:^|\s)"+re.escape(name)+r"(?:\s|$)"))
        return self

    def clear(self,selector):
        self.page.locator(selector).fill("")
        return self

    def append(self,selector,text):
        if not isinstance(text,str):raise TypeError("Expected text")
        self.page.locator(selector).press("End")
        self.page.locator(selector).press_sequentially(text)
        return self

    def assert_empty(self,selector):
        self.expect(self.page.locator(selector)).to_be_empty()
        return self

    def assert_not_visible(self,selector):
        self.expect(self.page.locator(selector)).not_to_be_visible()
        return self

def browser_context_options(*,viewport=None,locale=None,timezone_id=None,color_scheme=None,
                            reduced_motion=None,device_scale_factor=None,is_mobile=None,has_touch=None):
    """Build explicit Playwright context settings for reproducible browser tests."""
    import re
    from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
    result={}
    if viewport is not None:
        if not isinstance(viewport,(tuple,list)) or len(viewport)!=2 or any(type(v) is not int or not 200<=v<=7680 for v in viewport):
            raise ValueError("Invalid viewport")
        result["viewport"]={"width":viewport[0],"height":viewport[1]}
    if locale is not None:
        if not isinstance(locale,str) or not re.fullmatch(r"[A-Za-z]{2,8}(?:-[A-Za-z0-9]{1,8}){0,4}",locale):
            raise ValueError("Invalid locale")
        result["locale"]=locale
    if timezone_id is not None:
        if not isinstance(timezone_id,str) or not 1<=len(timezone_id)<=100:
            raise ValueError("Invalid timezone")
        try:ZoneInfo(timezone_id)
        except (ZoneInfoNotFoundError,ValueError):raise ValueError("Invalid timezone") from None
        result["timezone_id"]=timezone_id
    for key,value,allowed in (("color_scheme",color_scheme,("light","dark","no-preference")),
                              ("reduced_motion",reduced_motion,("reduce","no-preference"))):
        if value is not None:
            if value not in allowed:raise ValueError("Invalid media preference")
            result[key]=value
    if device_scale_factor is not None:
        if type(device_scale_factor) not in (int,float) or not 0.5<=device_scale_factor<=4:
            raise ValueError("Invalid device scale factor")
        result["device_scale_factor"]=device_scale_factor
    for key,value in (("is_mobile",is_mobile),("has_touch",has_touch)):
        if value is not None:
            if type(value) is not bool:raise ValueError("Invalid device flag")
            result[key]=value
    return result

@contextmanager
def browser_session(base_url, *, headless=True, timeout_ms=10000,viewport=None,locale=None,
                    timezone_id=None,color_scheme=None,reduced_motion=None,device_scale_factor=None,
                    is_mobile=None,has_touch=None):
    if type(headless) is not bool or type(timeout_ms) is not int or not 100 <= timeout_ms <= 120000:
        raise ValueError("Invalid browser configuration")
    options=browser_context_options(viewport=viewport,locale=locale,timezone_id=timezone_id,
                                    color_scheme=color_scheme,reduced_motion=reduced_motion,
                                    device_scale_factor=device_scale_factor,is_mobile=is_mobile,has_touch=has_touch)
    base = _origin(base_url)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as playwright:
        engine = playwright.chromium.launch(headless=headless)
        try:
            context = engine.new_context(**options)
            try:
                context.set_default_timeout(timeout_ms)
                from .dusk_interactions import InteractiveBrowser
                yield InteractiveBrowser(context.new_page(), base)
            finally:
                context.close()
        finally:
            engine.close()
