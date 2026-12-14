# Add explicit per-page dependency middleware to Folio routing

policy_page_router wraps the existing file router and adds explicitly named FastAPI dependencies for individual page routes. Policies are validated at startup; unknown routes fail rather than silently becoming public. Keep the mandatory authorize callback for row-level policy; route-specific dependencies can provide authentication, rate limits or feature gates. No filesystem convention executes arbitrary Python middleware automatically.
