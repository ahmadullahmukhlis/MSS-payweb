# MSS PyWeb Dusk

Playwright browser test sessions and scoped interactions.

Build with `python -m build packages/dusk` and install the resulting wheel alongside the matching core wheel. Import `Browser`, `browser_session`, `InteractiveBrowser`, `Scope`, `capture_failure` from `mss_pyweb_dusk`.

Install the reviewed Playwright browser binaries using python -m playwright install chromium. Use browser_session with a trusted test origin; capture_failure writes private artifacts only when explicitly configured. Avoid screenshots of real customer or credential data.

This is an independent alpha implementation, not a claim of full Laravel parity or a published PyPI package. CI and live integration verification are required.
