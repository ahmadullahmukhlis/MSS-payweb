# Expose typed resource filters through authenticated Nova API

Mount filter_router with a server-defined per-resource type catalog. The body selects equality filters only, never raw SQL or hidden fields. Although POST is used to carry typed filters, it is read-only. Resource policy, scope and soft-deletion rules remain enforced.
