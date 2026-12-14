# Multi-user browser testing

Use sessions(base_url, engine='chromium', users=2) to obtain independent Playwright contexts. Supports Chromium, Firefox and WebKit when their browser binaries are installed. All contexts and the browser are closed even if a test raises. Run only against a dedicated test environment. No shared cookies or production credentials should be used. The browser-dependent test skips when Chromium is unavailable.
