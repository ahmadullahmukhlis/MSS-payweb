# Enforce signed keyset cursor bounds on Nova resource pages

Both HTTP and service pagination reject out-of-range signed database cursors before executing SQL.
