# MSS PyWeb Homestead

Local Vagrant development VM configuration and lifecycle.

Build with `python -m build packages/homestead` and install the resulting wheel alongside the matching core wheel. Import `VM`, `run` from `mss_pyweb_homestead`.

Use a reviewed Vagrant box pinned to an exact version, generate its configuration in a dedicated development directory, and run Vagrant using explicit lifecycle commands. Vagrant and VirtualBox must be installed separately. Host directory sharing is disabled by default.

This is an independent alpha implementation, not a claim of full Laravel parity or a published PyPI package. CI and live integration verification are required.
