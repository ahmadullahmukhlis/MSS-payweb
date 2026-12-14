# Optional integrations

Install from a built wheel or a checked-out source tree: `pip install '.[images,mongodb,mcp,serverless]'`. For ecosystem regression tests use `pip install '.[ecosystem-test]'` and `python -m pytest`. Node and Chromium still require separate installation for browser tests. Optional integrations are not imported by default. These are extras on the existing mss-pyweb distribution, not separately published packages. Resolve and audit the dependency set for your supported Python versions before release.
