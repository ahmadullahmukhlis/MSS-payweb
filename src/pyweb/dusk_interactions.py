"""Fluent browser interaction and assertion extensions."""
from .dusk import Browser
class InteractiveBrowser(Browser):
    def check(self,selector):self.page.locator(selector).check();return self
    def uncheck(self,selector):self.page.locator(selector).uncheck();return self
    def press(self,selector,key):self.page.locator(selector).press(key);return self
    def hover(self,selector):self.page.locator(selector).hover();return self
    def assert_checked(self,selector):self.expect(self.page.locator(selector)).to_be_checked();return self
    def assert_hidden(self,selector):self.expect(self.page.locator(selector)).to_be_hidden();return self
    def assert_count(self,selector,count):
        if type(count) is not int or count<0:raise ValueError("Invalid count")
        self.expect(self.page.locator(selector)).to_have_count(count);return self
    def assert_attribute(self,selector,name,value):self.expect(self.page.locator(selector)).to_have_attribute(name,value);return self
    def wait_for(self,selector,*,state="visible",timeout=10000):
        if state not in ("attached","detached","visible","hidden") or type(timeout) is not int or not 100<=timeout<=120000:raise ValueError("Invalid wait")
        self.page.locator(selector).wait_for(state=state,timeout=timeout);return self
    def within(self,selector,callback):
        if not callable(callback):raise TypeError("Callback required")
        from .orm_tools import sync_call
        sync_call(callback,Scope(self.page.locator(selector),self.expect));return self

    def double_click(self,selector):
        self.page.locator(selector).dblclick();return self

    def focus(self,selector):
        self.page.locator(selector).focus();return self

    def blur(self,selector):
        self.page.locator(selector).blur();return self

    def scroll_into_view(self,selector):
        self.page.locator(selector).scroll_into_view_if_needed();return self

    def assert_enabled(self,selector):
        self.expect(self.page.locator(selector)).to_be_enabled();return self

    def assert_disabled(self,selector):
        self.expect(self.page.locator(selector)).to_be_disabled();return self

    def assert_focused(self,selector):
        self.expect(self.page.locator(selector)).to_be_focused();return self

    def assert_editable(self,selector):
        self.expect(self.page.locator(selector)).to_be_editable();return self

    def assert_accessible_name(self,selector,name):
        if not isinstance(name,str):raise TypeError("Expected accessible name")
        self.expect(self.page.locator(selector)).to_have_accessible_name(name);return self

    def assert_accessible_description(self,selector,description):
        if not isinstance(description,str):raise TypeError("Expected accessible description")
        self.expect(self.page.locator(selector)).to_have_accessible_description(description);return self

class Scope:
    def __init__(self,root,expect):self.root,self.expect=root,expect
    def click(self,selector):self.root.locator(selector).click();return self
    def fill(self,selector,text):self.root.locator(selector).fill(text);return self
    def assert_text(self,selector,text):self.expect(self.root.locator(selector)).to_have_text(text);return self

    def check(self,selector):
        self.root.locator(selector).check();return self

    def uncheck(self,selector):
        self.root.locator(selector).uncheck();return self

    def press(self,selector,key):
        self.root.locator(selector).press(key);return self

    def select(self,selector,value):
        self.root.locator(selector).select_option(value=value);return self

    def hover(self,selector):
        self.root.locator(selector).hover();return self

    def assert_visible(self,selector):
        self.expect(self.root.locator(selector)).to_be_visible();return self

    def assert_hidden(self,selector):
        self.expect(self.root.locator(selector)).to_be_hidden();return self

    def assert_value(self,selector,value):
        self.expect(self.root.locator(selector)).to_have_value(value);return self

    def assert_count(self,selector,count):
        if type(count) is not int or count<0:raise ValueError('Invalid count')
        self.expect(self.root.locator(selector)).to_have_count(count);return self

    def within(self,selector,callback):
        from .orm_tools import sync_call
        sync_call(callback,Scope(self.root.locator(selector),self.expect));return self

    def double_click(self,selector):
        self.root.locator(selector).dblclick();return self

    def focus(self,selector):
        self.root.locator(selector).focus();return self

    def assert_enabled(self,selector):
        self.expect(self.root.locator(selector)).to_be_enabled();return self

    def assert_disabled(self,selector):
        self.expect(self.root.locator(selector)).to_be_disabled();return self

    def assert_checked(self,selector):
        self.expect(self.root.locator(selector)).to_be_checked();return self
