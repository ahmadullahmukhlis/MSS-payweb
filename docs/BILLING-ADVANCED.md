# Advanced Stripe billing operations

The optional StripeBilling service complements the existing StripeCheckout, StripeSubscriptions and StripeWebhooks modules. It adds twelve customer-scoped operations without changing those public APIs or requiring a new migration. Import the service from pyweb.billing_advanced. The default request API version is pinned to 2024-06-20 for compatibility with the existing billing models; changing api_version requires integration testing. This is a direct Stripe API adapter, not a Stripe SDK or a full Cashier replacement.

## Configuration

    from pyweb.billing_advanced import StripeBilling

    billing = StripeBilling(
        secret=trusted_secret_from_environment,
        authorize=application_billing_policy,
        success_url='https://app.example/billing/success',
        cancel_url='https://app.example/billing/cancel',
    )

The trusted application must authenticate the principal and implement a synchronous policy (principal, customer, action) returning exactly True. Use per-action permissions, especially for payment, quantity changes and refunds. Resolve customer IDs and provisioning account_key from authorized server-side account records. The account_key must be a stable unique identifier for the intended principal/account in your Stripe account. The service does not persist account/customer mappings or automatically expose HTTP routes. Do not pass arbitrary browser-supplied account keys, Stripe credentials, success URLs or secret keys. HTTP routes must additionally enforce CSRF where applicable, request validation, limits, and audit requirements. Use one service per configured Stripe account/environment; close its owned HTTP client at shutdown. Injected clients must be trusted and caller-owned.

## Twelve operations

All methods take an authenticated principal; except create_customer, each takes the corresponding customer ID. Mutating operations require a stable request_id allocated by the application to one approved operation, reused only when retrying that exact operation.

1. create_customer(principal, account_key=..., request_id=...): creates a bare Stripe customer and returns its ID. Persist the mapping yourself. Prevent duplicate provisioning with a durable application record; Stripe idempotency alone is not a permanent uniqueness guarantee.
2. setup_checkout(principal, customer, request_id=...): creates a hosted card setup session with the configured HTTPS return URLs. Redirect only to the returned validated checkout.stripe.com URL. A returned session is not proof that the customer completed setup.
3. payment_methods(principal, customer, limit=20, after=None): lists attached card payment method IDs and types, not card details, with bounded pagination.
4. default_payment_method(principal, customer, method, request_id=...): retrieves and checks payment method ownership before changing invoice_settings.default_payment_method.
5. quantity(principal, customer, subscription, quantity, proration=..., request_id=...): changes a single-item subscription's quantity, between 1 and 10000. Proration must explicitly be none, create_prorations or always_invoice. Uses error_if_incomplete rather than treating an incomplete immediate payment as successful. Multi-item and metered subscriptions require separate handling and application plan policy.
6. invoices(principal, customer, limit=20, after=None): paginated invoice summaries, with ownership checks on every result.
7. invoice(principal, customer, invoice): retrieves an owned invoice summary.
8. pay_invoice(principal, customer, invoice, request_id=...): attempts collection for an open invoice using the provider's configured payment behavior. An already paid invoice is returned without another collection request. A payment attempt is not necessarily a completed payment; inspect status and reconcile. Authentication-required payment recovery should use the provider's hosted flows.
9. payment(principal, customer, payment): retrieves an owned PaymentIntent summary. Never returns its client_secret.
10. refund(principal, customer, payment, request_id=..., amount=None): requests a refund of a successful owned PaymentIntent. Omit amount for the remaining refundable amount; specify a positive integer in currency minor units for partial refunds. Stripe enforces remaining balance and eligibility. The local amount check only compares against amount_received, not outstanding refundable balance. A pending refund is not a settled refund.
11. refunds(principal, customer, payment, limit=20, after=None): verifies PaymentIntent ownership then lists refunds filtered to that payment, rejecting mismatched results.
12. reconcile(principal, customer, db, max_pages=10): compares the provider's paginated subscription IDs and statuses against the existing local Subscription table for that customer. Returns missing_local, missing_provider, status_mismatches and counts. No automatic repairs or provider mutations occur.

The reconciliation scan is bounded to 100 pages of 100 rows at most, default 10 pages. It fails rather than report a partial scan as complete. It is a live observational comparison, not an atomic cross-system snapshot, settlement reconciliation or financial ledger reconciliation. Investigate discrepancies and concurrent webhook changes before repairing any records. Customer and subscription identifiers are private application data. Use a restricted operator workflow.

## Payment integrity

The provider URL is fixed and redirects are disabled for API calls. Returned summaries omit raw provider payloads and payment credentials. Policy decisions and provider ownership checks fail closed. Idempotency keys are hashed from customer/account scope, action and a stable request ID. Never reuse that request ID for different parameters within the same scope/action. Keep durable local operation IDs and outcomes to avoid duplicate mutations after Stripe's idempotency retention expires. There are no automatic POST retries. If an HTTP or provider response error leaves an uncertain outcome, reconcile with Stripe and reuse the same operation ID only when appropriate; do not blindly create a new request ID. Provider failures are sanitized. Money amounts must be validated as minor units using the correct currency. Authorize any off-session collection, preserve consent and handle provider-required authentication.

The existing StripeWebhooks remains responsible for signed subscription events. This addition does not add invoice/refund webhook event persistence, accounting journals, invoice PDF generation, automatic tax calculations, payment recovery, multi-account/Connect onboarding or durable refund approval orchestration. All customer routes and production integration must be explicitly configured by the application.

## Verification

Eight focused tests passed locally with httpx.MockTransport and SQLite using the committed advanced billing source and a mirrored Database/Subscription implementation. The tests cover all twelve operations, foreign-customer denial, policy rejection, safe hosted URLs, idempotency, sanitized errors, partial and full refund requests, pagination and read-only subscription reconciliation. No live Stripe account was accessed, no real funds moved, and no Stripe sandbox integration has been verified. Full repository CI remains an acceptance gate.

Provider API references:
- https://docs.stripe.com/api/checkout/sessions/create
- https://docs.stripe.com/api/payment_methods/list
- https://docs.stripe.com/api/invoices/pay
- https://docs.stripe.com/api/refunds/create
- https://docs.stripe.com/api/refunds/list
