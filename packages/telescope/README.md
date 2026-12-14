# MSS PyWeb telescope

Apply diagnostics and watcher migrations, then instantiate Watchers and Diagnostics and mount telescope_router with a trusted operator policy. Diagnostic records are metadata-only; disable access for ordinary users. This does not claim full Telescope parity.

Build with `python -m build packages/telescope` and install alongside the matching core wheel. Not yet published to PyPI. Existing companion-wheel CI discovers this package automatically.

## Integrated runtime APIs

Import `request_slo`, `prune_batch`, `trace_summary`, `request_detail` directly from this companion. Existing authentication, data scope and policy requirements apply; consult the corresponding core service docs.
