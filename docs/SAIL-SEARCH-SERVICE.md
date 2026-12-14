# Add isolated Meilisearch development Compose overlay

Generate compose.search.json with write_overlay(root, 'getmeili/meilisearch:v1.12.0') using a reviewed supported image version. Set a strong PYWEB_MEILI_MASTER_KEY in an untracked local environment; combine with the generated base Compose file using docker compose -f compose.yml -f compose.search.json up. Confirm your actual base filename first. No host port by default; optional publication binds loopback. Development use only, not a production secret-management design.
