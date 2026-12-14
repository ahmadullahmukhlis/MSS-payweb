# Add provider-verified SaaS entitlement route dependencies

Mount Depends(require_capabilities(plans, authenticated_billing_context, 'reports:read')) on a protected route. The resolver must authenticate and derive billing IDs from server-owned account state. All listed capabilities are required. For sensitive actions prefer SaaSPlans live checks; CachedPlans is opt-in and can be stale until expiry. Provider failures must not grant access.
