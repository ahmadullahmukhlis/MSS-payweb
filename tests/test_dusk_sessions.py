import pytest
from pyweb.dusk_sessions import sessions
def test_validation_before_launch():
    for options in ({"engine":"unknown"},{"users":0},{"users":True},{"timeout_ms":1}):
        with pytest.raises(ValueError):
            with sessions("https://example.test",**options):pass
def test_two_browser_contexts_are_isolated():
    pytest.importorskip("playwright.sync_api")
    from playwright.sync_api import sync_playwright
    from pathlib import Path
    with sync_playwright() as p:
        if not Path(p.chromium.executable_path).exists():pytest.skip("Chromium not installed")
    with sessions("http://127.0.0.1:8000") as (first,second):
        assert first.page.context is not second.page.context
        first.page.context.add_cookies([{"name":"session","value":"a","url":"http://127.0.0.1:8000"}])
        assert second.page.context.cookies()==[]
