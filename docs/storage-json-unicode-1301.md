# Reject invalid Unicode scalars when reading local JSON documents

Reject JSON-escaped unpaired surrogate characters before returning decoded local storage content.
