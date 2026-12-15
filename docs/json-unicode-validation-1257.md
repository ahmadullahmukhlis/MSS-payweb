# Reject escaped unpaired surrogates in strict JSON validation

Validate decoded JSON strings and keys as Unicode scalar text, including escaped surrogate pairs. Reject isolated surrogates while accepting valid supplementary characters.
