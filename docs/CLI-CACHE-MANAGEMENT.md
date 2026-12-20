# Database cache management

Use `pyweb cache:status --namespace default` for active and expired counts, `pyweb cache:prune --namespace default --limit 100` to remove expired entries in a bounded batch, and `pyweb cache:clear --namespace default --yes` to delete all entries in the selected namespace. All support `--json`. Clear requires explicit confirmation. These commands operate on DatabaseCache only, not Redis or local memory caches. No keys or payloads are listed. Requires the existing cache schema. Regression tests use SQLite.
