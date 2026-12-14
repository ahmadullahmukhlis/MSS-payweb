# Add authorization-scoped administrative resource counts

Use resource_counts with a trusted authenticated operator and an explicit list of resource names. The existing list permission and row scope are applied, excluding soft-deleted rows. Counts can be expensive on large tables; index scope fields and use bounded resource selections.
