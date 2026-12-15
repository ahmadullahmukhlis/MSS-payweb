# Reject boolean authorization scope shortcuts in Scout hydration

Require an explicit SQLAlchemy row predicate instead of accepting Python booleans or missing scopes. A trusted explicit SQL true() predicate remains available for authorized unrestricted use.
