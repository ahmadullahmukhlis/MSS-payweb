# Implement scoped Nova resource detail endpoint

GET /admin/resources/{name}/{identity} returns a single projected record only when list and view permissions and the row scope allow access; soft-deleted records remain hidden.
