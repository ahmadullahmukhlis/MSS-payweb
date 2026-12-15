# Bound ORM offset values to portable signed integer range

Query offset rejects values exceeding the signed SQL integer range before constructing a statement.
