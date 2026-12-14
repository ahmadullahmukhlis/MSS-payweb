# Add authorized Scout index settings for explicit searchable and filterable fields

Configure a trusted index with configure_index(engine, operator, authorize, searchable=['name'], filterable=['price'], sortable=['price']). All configured attributes must be present in the engine's explicit field allowlist. Empty filterable/sortable lists clear those settings. Await the provider task using wait_task before assuming settings are active. Apply only to indexes dedicated to their security boundary.
