# Implement bounded owner-scoped terminal agent run deletion

delete_terminal_runs deletes up to 100 explicitly selected completed or failed runs using a single SQL statement constrained by owner. Pending, running, foreign and missing runs are not removed.
