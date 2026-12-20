# MSS PyWeb contracts

Structural interfaces for PyWeb application services. Illuminate-inspired companion using the matching core.

The package supplies runtime-checkable typing Protocols for cache, queue, storage and events, plus check_contract to detect absent callable members without invoking them. It does not guarantee signature, authorization or behavioral compatibility.

Build with `python -m build packages/contracts` and install alongside the matching core wheel. Not yet published to PyPI. Full Laravel parity is not claimed.
