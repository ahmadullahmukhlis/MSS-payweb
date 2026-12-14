# Capability API

Import `capabilities_router` from `mss_pyweb_spark` and mount with an authenticated, server-derived BillingContext and an explicit capability allowlist. Use live provider checks for sensitive operations; cached capability snapshots may remain stale until expiry. Enforce server-side entitlement checks independently of this read-only browser inventory.
