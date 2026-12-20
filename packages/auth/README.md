# MSS PyWeb auth

Authentication guards and explicit principal selection. Illuminate-inspired companion using the matching core.

Configure existing token/session guards and use require_guards(manager, ['api', 'web']) as a FastAPI dependency. Invalid credentials do not fall through to another guard. Auth and session migrations must be applied separately.

Build with `python -m build packages/auth` and install with the matching core wheel. Not yet published to PyPI. Full Laravel parity is not claimed.
