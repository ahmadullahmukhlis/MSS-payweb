# Fluent document filters

Query(Documents(...)).where('price','gte',10).where('price','lt',100).page() builds immutable bounded conjunctions using an explicit field catalog. Supported scalar operators are equality, inequality, ranges and membership. Tenant scope is always included, and raw Mongo operators are not accepted from request data. Use matching indexes for frequently queried fields. Native null/missing-field matching follows MongoDB semantics. Aggregation, nested relationships and transactions remain separate work.
