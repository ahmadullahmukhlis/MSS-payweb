# MSS PyWeb Cashier Paddle

Provider-specific package with checkout, subscription management, signed webhook verification, durable projections, transaction history, item-change previews and customer-authorized portals. The existing combined Cashier package remains unchanged.

```python
from mss_pyweb_cashier_paddle import PaddleSubscriptions, Payments, billing_router
# db and webhook secrets are configured by the application.
app.include_router(billing_router(
    subscriptions=PaddleSubscriptions(db, subscription_secret),
    payments=Payments(db, payment_secret),
))
```

Apply the core Paddle subscription, payment and inbox migrations before mounting. Configure the two webhook destinations at Paddle and use their individual secrets. Never pass a client-supplied customer ID without checking ownership. Provider calls require sandbox integration testing before production. No live credentials or provider calls are used in package tests.

Build: `python -m build packages/cashier-paddle`. Install with matching core wheel. Not yet published to PyPI.
