# MSS PyWeb Pint

Python formatting, linting, presets and changed-file quality checks.

Build with `python -m build packages/pint` and install the resulting wheel alongside the matching core wheel. Import `run_quality`, `changed`, `quality_changed`, `render_preset`, `install_preset` from `mss_pyweb_pint`.

Run quality checks against a trusted project root. Use install_preset to create an explicit Ruff configuration without overriding an existing configuration. Pass fix=True only when intentional; review the changes. Changed-file checks depend on an available local Git executable.

This is an independent alpha implementation, not a claim of full Laravel parity or a published PyPI package. CI and live integration verification are required.
