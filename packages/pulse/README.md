# MSS PyWeb Pulse

Historical sampled request metrics and protected time-series reports.

Build with `python -m build packages/pulse` and install the resulting wheel alongside the matching core wheel. Import `Pulse`, `series`, `pulse_router` from `mss_pyweb_pulse`.

Apply the request diagnostics migration and enable diagnostic collection. Mount pulse_router only with a trusted operator authentication dependency and explicit report policy. Aggregates describe retained sampled requests rather than guaranteed full traffic.

This is an independent alpha implementation, not a claim of full Laravel parity or a published PyPI package. CI and live integration verification are required.
