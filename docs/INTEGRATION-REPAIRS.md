# Integration compatibility repairs

CI identified a MySQL utf8mb4 primary-key length failure on the 1024-character base64url credential ID. For MySQL, new schema creation uses ASCII with binary collation, preserving the ID length and case sensitivity. The ORM and migration 0004 agree. Other database dialects retain their existing type. This corrects an alpha migration for fresh installations; already-applied migrations are not rerun. For existing MySQL deployments, inspect the existing column and plan an explicit schema migration if necessary. MySQL DDL may auto-commit: a failed previous migration may leave partially created tables. Do not rerun blindly or delete production tables; use a disposable empty database for CI.

The service test rolls back every migration rather than assuming five. The four Vite starters bind explicitly to IPv4 loopback with a fixed development port; use an explicit host override for trusted remote development. Nuxt disables form controls until client hydration to prevent losing interactions before event handlers are attached.

Seven regression cases are included. The real database and browser workflows remain the acceptance gate.
