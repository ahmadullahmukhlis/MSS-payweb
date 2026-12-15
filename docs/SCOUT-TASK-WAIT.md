# Implement bounded polling for Scout indexing task completion

wait_task polls through the existing index-scoped task method, returning terminal status and raising TimeoutError when its polling deadline expires. Individual HTTP requests retain their own transport timeout.
