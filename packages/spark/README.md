# MSS PyWeb spark

Configure the existing StripeBilling ownership policy and explicit provider price-to-capability catalog. Apply the snapshot migration before using CachedPlans. Cached decisions have bounded expiry; verify sensitive actions directly with the provider and invalidate on trusted subscription events.

Build with `python -m build packages/spark` and install the matching core wheel together with this companion. The existing wheel validation workflow discovers this manifest. No publication or full Laravel package parity is claimed.

## Integrated runtime APIs

Import `BillingContext`, `require_capabilities` directly from this companion. Existing authentication, data scope and policy requirements apply; consult the corresponding core service docs.
