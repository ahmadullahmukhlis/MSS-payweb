# Implement transactional reload of multiple translation catalogs

Reload up to 64 distinct normalized locales under one lock, restoring all cached snapshots if any selected catalog fails. Disk files themselves are not modified.
