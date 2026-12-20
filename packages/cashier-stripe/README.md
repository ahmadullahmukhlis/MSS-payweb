# MSS PyWeb Cashier Stripe

Provider-specific standalone package exposing existing Stripe billing adapters, with an explicit lazy service lifecycle. Existing combined Cashier remains compatible. A caller-provided authorization policy is required; all ownership and request checks remain in the underlying adapters. No live Stripe calls occur at import time.

```python
from mss_pyweb_cashier_stripe import StripeServices
with StripeServices(secret, authorize, success_url=success_url, cancel_url=cancel_url) as services:
    billing = services.service("billing")
    intents = services.service("intents", currencies=("usd",))
```
Use a short-lived scope and do not share it across concurrent threads. Configure API version, webhook handling and database migrations separately. Test provider operations in the Stripe sandbox before production. This is not a complete Laravel Cashier port. Build with python -m build packages/cashier-stripe; install with matching core wheel. Not yet published to PyPI.
