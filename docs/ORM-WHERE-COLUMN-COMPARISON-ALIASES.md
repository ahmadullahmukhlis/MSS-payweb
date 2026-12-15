# Support SQL equality and inequality aliases in ORM column comparisons

where_column recognizes == and <> as aliases of = and !=, and rejects non-string operators before SQL construction.
