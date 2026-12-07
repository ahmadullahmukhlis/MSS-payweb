# Financial billing and commerce

This extension implements the twelve scoped Cashier capabilities following BILLING-ADVANCED.md. It is an opt-in Stripe integration, not a general accounting system, tax service or card-processing system. No real financial operations are run by the tests.

## Installation and webhook configuration

New projects contain migration 0014. Existing projects must copy docs/upgrade/0014_billing_financial.py into database/migrations and apply pyweb migrate before changing the webhook handler. Back up the database. Downgrading deletes financial projections and journal movements; do not downgrade an operational financial database without a reviewed archival and recovery procedure.

    from pyweb.billing import webhook_router
    from pyweb.billing_financial import FinancialWebhooks
    from pyweb.billing_commerce import StripeCommerce

    webhooks = FinancialWebhooks(db, webhook_signing_secret, livemode=False)
    app.include_router(webhook_router(webhooks), prefix='/api')
    commerce = StripeCommerce(
        secret=stripe_api_secret,
        authorize=application_billing_policy,
        success_url='https://app.example/billing/success',
        cancel_url='https://app.example/billing/cancel',
        prices={'basic': 'price_basic', 'pro': 'price_pro'},
        coupons={'welcome': 'welcome_coupon'},
    )

Use separate databases and secrets for each Stripe account and test/live environment. The handler expects the pinned Stripe event API version (default 2024-06-20), matching livemode, and direct-account events; Connect is not supported. Configure the endpoint in Stripe accordingly. Replace the legacy webhook handler; do not mount both at the same route or allow both to write the same deduplication table. Keep a single delivery/projection pipeline. Existing subscription events continue to be projected using the previous timestamp behavior. Historical events already deduplicated by the old handler will not be backfilled automatically. Plan a reviewed migration/reconciliation of historical payments before using the journal for any financial reporting. Never delete deduplication rows to force a replay. The existing event table uses a signed integer timestamp, so this implementation rejects times beyond its 2038 boundary until the schema is migrated.

Configure Stripe to deliver the supported event types listed in billing_financial.EVENTS plus customer.subscription.created, updated and deleted. The endpoint verifies the signature of the raw body and the five-minute timestamp tolerance. It rejects mismatched mode/version and oversized payloads. Events, projections and journal entries are committed together. Duplicate event IDs are ignored. Out-of-order financial snapshots are ignored; differing same-second snapshots set needs_review and require reconciliation rather than guessing their order. The review marker is sticky. An identity/currency mismatch aborts the transaction. On database failures use the provider retry workflow; no event is marked complete until the transaction commits. Server database row-lock and concurrent initial-insert behavior require integration testing. Restrict write access to the financial tables and do not mutate financial records directly.

FinancialRecord stores the minimal typed invoice, PaymentIntent and refund snapshot, not the full payload, payment secrets or card details. Refunds are linked to the provider PaymentIntent ID when present, allowing refund-before-payment delivery. Some provider refunds have no PaymentIntent; those remain unassociated with a PaymentIntent reconciliation. Invoice snapshots are not immutable tax documents. The application must authorize any local financial record read. The new methods authorize through the same explicit customer/action policy as StripeBilling; no new public financial routes are installed.

## Invoice documents and recovery

    pdf_url = commerce.invoice_pdf(user, customer_id, invoice_id)
    recovery_url = commerce.recover_invoice(user, customer_id, invoice_id)

The first returns the provider-generated PDF URL for a non-draft owned invoice. The second returns an open invoice's hosted payment URL. Only the expected Stripe HTTPS hosts are accepted. Custom invoice domains are not supported. These links can contain private access tokens: return only to the authorized customer, prevent caching, avoid logging, and do not expose links publicly. The framework does not render PDFs locally, fetch PDF bytes, or automatically finalize drafts. The provider generates the actual tax invoice. Recovery is customer-initiated through Stripe's hosted page, not an automatic dunning/retry engine. Configure Stripe's own retry policies and authentication flows separately.

## Balanced gross-movement journal

JournalMovement records one balanced pair per financial event with a nonzero change in the observed successful-payment or successful-refund amount. For a successful payment, debit stripe_clearing and credit customer_receipts. Refunds move in the opposite direction. A later failed refund reverses its prior observed success. The amount is a positive integer in the record currency's minor units, with no floating point math. Invoice status events do not create money movements, avoiding duplicate recognition of the same payment. Event IDs and foreign keys bind the journal to the projection. Use a chart-of-accounts mapping reviewed by your accountant before exporting anything to a general ledger. These are gross observed movement pairs, not revenue recognition, full double-entry general ledger, charge-level settlement or bank reconciliation. Fees, disputes, credits, payouts, FX, partial captures before successful PaymentIntent completion, adjustments and out-of-band invoice payments are not represented. A latest-state projection cannot reconstruct complete historical accounting events; verify against provider financial reports. Journal rows are append-only by this service, not database-enforced immutable or tamper-evident.

    report = commerce.reconcile_payment(user, customer_id, payment_id, db)

This compares one authorized PaymentIntent and its paginated refunds against local financial records, then checks each local record's gross movement total. Returns missing_local, missing_provider, mismatched, needs_review, journal_mismatches, currency and provider_net_minor (successful received amount less successful refunds, not Stripe net settlement). It checks every remote refund's payment association and rejects incomplete pagination, duplicate refunds and inconsistent currencies. No local or provider repair is performed. The provider and local observations are not an atomic cross-system snapshot; investigate live changes and use restricted operator access. Limits: 100 pages maximum, default 10, up to 100 refunds per page, 10000 local records and 100000 journal movements. No automatic clearing of review flags or historical backfill.

## Subscription commerce

    commerce.automatic_tax(user, customer_id, sub_id,
                           enabled=True, request_id=operation_id)
    commerce.discount(user, customer_id, sub_id,
                      coupon='welcome', request_id=operation_id)
    commerce.trial(user, customer_id, sub_id,
                   end=trusted_unix_timestamp, request_id=operation_id)
    commerce.replace_items(user, customer_id, sub_id,
        [('si_existing', 'basic', 2), (None, 'pro', 1)],
        proration='none', request_id=operation_id)

Use a distinct durable operation ID for every separately approved mutation. Tax delegates calculation to Stripe Tax; the merchant must configure registrations, tax behavior, customer addresses and tax compliance. Discount applies one preconfigured coupon as the subscription discount list; it can replace existing discounts. It does not create arbitrary coupons, implement stacking rules or administer a promotion-code catalog. Trial accepts a future timestamp within one year or 'now' to end immediately; ending or moving the trial can change billing and trigger payment, so obtain explicit authorization and preview provider billing effects where appropriate. Provider eligibility and tax/coupon/trial settings govern actual results.

replace_items treats the supplied set as the complete desired licensed-item configuration. Existing item IDs must belong to the owned subscription, omitted items are deleted, and None adds an item. Existing metered subscriptions and incomplete item pagination are rejected. Configure only verified licensed recurring prices in the trusted allowlist; new price attributes are not independently retrieved by the service. Up to 20 combined add/update/delete entries, quantities 1–10000, distinct prices. Do not invoke with a partially authorized subset. Explicit proration and error_if_incomplete are supplied to Stripe; provider billing can still have side effects. Serialize subscription changes in the application. If a response is uncertain, reconcile before retrying: the current item set can change, causing a recomputed replacement request to differ from the original. Do not invent a new operation ID to bypass an idempotency conflict. Durable operation storage and approval remain application responsibilities. The inherited billing client pins API version and disables redirects; the application owns credentials and routes.

## Verification

15 local tests passed (7 new financial tests plus 8 previous advanced billing tests) using signed synthetic webhook bodies, SQLite and httpx.MockTransport. The exact committed implementation and test file blob hashes match the locally tested files. The standalone 0014 upgrade/downgrade was exercised with real Alembic and SQLite on top of the existing billing event table. The full repository test suite, external PostgreSQL/MySQL migration execution, concurrent webhook delivery, live provider API behavior, hosted PDF downloads and Stripe Tax remain unverified. No real payments, refunds, customer or subscription changes were made. Full Cashier feature parity and production financial readiness are not claimed.

Provider references:
- https://docs.stripe.com/api/subscriptions/update
- https://docs.stripe.com/api/invoices/object
- https://docs.stripe.com/api/events/types
- https://docs.stripe.com/api/refunds/object
