# MSS PyWeb Folio

File-based HTML routing and per-page dependencies.

Build with `python -m build packages/folio` and install the resulting wheel alongside the matching core wheel. Import `Page`, `discover_pages`, `page_router`, `policy_page_router` from `mss_pyweb_folio`.

Mount policy_page_router on a trusted application-owned HTML directory with explicit authorization and optional per-page dependency mappings. Page names are discovered at startup; unknown policies fail startup. Do not point it at user-writable uploads.

This is an independent alpha implementation, not a claim of full Laravel parity or a published PyPI package. CI and live integration verification are required.
