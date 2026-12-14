# Expose authenticated Telescope route budgets and trace summaries

Mount reports_router(db, authenticated_dependency, authorize) alongside the existing Telescope router. Authorize each operation and exact route or trace independently. SLOs describe samples, not full production availability. Request and watcher migrations must already exist. Reports never return raw request bodies or SQL.
