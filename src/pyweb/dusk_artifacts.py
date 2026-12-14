"""Explicit test-only failure capture with safe filenames and bounded console storage."""
from contextlib import contextmanager
from pathlib import Path
import json,re,secrets
@contextmanager
def capture_failure(browser,directory,*,label="browser",screenshot=False):
    if not isinstance(label,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}",label) or type(screenshot) is not bool:raise ValueError("Invalid capture options")
    root=Path(directory).resolve(strict=True)
    if not root.is_dir():raise ValueError("Expected artifact directory")
    page=browser.page;events=[]
    def collect(message):
        if len(events)<100:
            # Deliberately omit console contents, URLs, stack traces and credentials.
            kind=message.type
            events.append(kind if kind in ("error","warning","log","info","debug") else "other")
    page.on("console",collect)
    try:yield browser
    except Exception:
        name=label+"-"+secrets.token_hex(8)
        try:
            with (root/(name+".json")).open("x",encoding="utf-8") as f:json.dump({"console_types":events},f)
            if screenshot:page.screenshot(path=str(root/(name+".png")),full_page=False,timeout=5000)
        except Exception:pass
        raise
    finally:page.remove_listener("console",collect)
