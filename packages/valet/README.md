# MSS PyWeb Valet

Loopback-only local Caddy development proxy configuration.

Build with `python -m build packages/valet` and install the resulting wheel alongside the matching core wheel. Import `Site`, `configuration`, `hosts_entries`, `write_configuration` from `mss_pyweb_valet`.

Define trusted .test domains and write configuration in a dedicated directory. Install Caddy independently and validate the generated configuration before running it. Hosts entries require explicit local configuration; no privileged changes or CA trust installation are performed.

This is an independent alpha implementation, not a claim of full Laravel parity or a published PyPI package. CI and live integration verification are required.
