# Add all-or-any authenticated feature requirements for routes

Use Depends(require_features(flags, ['reports','export'], authenticated_context, mode='all')) or mode='any'. Feature assignments are read together through the existing snapshot service. Unknown and empty requirements fail at configuration time. Disabled requirements return 404; resource-level authorization remains mandatory.
