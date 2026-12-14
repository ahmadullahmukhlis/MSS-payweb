# Composite identity lookup and keyword query scopes

Query.find_many accepts tuples or lists of composite primary-key values in SQLAlchemy mapper primary-key order. Existing single-column identity lookups retain their behavior. Composite input is limited to 500 bound key values and rejects incorrect arity and null keys. Queries retain existing filters, global scopes, soft-delete rules and ordering. Results are not implicitly ordered by the submitted identities.

Local scopes now correctly forward keyword arguments, including keyword-only parameters, through the synchronous callback guard. Database server compatibility beyond the SQLite regression tests requires the existing external integration matrix.
