# MSS PyWeb http

HTTP client and strict bounded JSON response contracts. Illuminate-inspired companion using the matching core.

require_json checks status, JSON content type, buffered byte length, duplicate keys and nonfinite numbers. For transport-level memory limits use ServiceHttp's bounded streaming methods. Configure a trusted service origin.

Build with `python -m build packages/http` and install alongside the matching core wheel. Not yet published to PyPI. Full Laravel parity is not claimed.
