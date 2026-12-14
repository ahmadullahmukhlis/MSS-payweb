# Expose authorized Scout settings and document deletion operations

Mount only for trusted index operators. The settings policy sees the full normalized settings; deletion policy sees each document identifier. A 202 response indicates a submitted task, not completion. Use the scoped task status route to reconcile. Cookie-authenticated mutations require CSRF protection.
