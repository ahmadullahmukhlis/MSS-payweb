# Bound locale identifier length before filesystem access

Reject excessively long locale identifiers before regex and filesystem operations. Locale names up to 128 characters retain existing normalization.
