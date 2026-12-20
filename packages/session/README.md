# MSS PyWeb session

Browser session service and flash message namespaces. Illuminate-inspired companion using the matching core.

FlashNamespace organizes keys within the existing server-side SessionFlash service. It delegates session authentication and CSRF enforcement to the core. It is not a user authorization boundary. Apply session and flash migrations first.

Build with `python -m build packages/session` and install alongside the matching core wheel. Not yet published to PyPI. Full Laravel parity is not claimed.
