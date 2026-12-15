# Expose authenticated bounded CSV downloads for Nova resources

Mount csv_router with AdminResources and trusted authentication. The existing list and export policies and row scope apply. Downloads are bounded CSV attachments, with X-Next-After when more rows exist. Formula escaping remains in the underlying exporter. If a browser frontend is cross-origin, configure exposed headers explicitly.
