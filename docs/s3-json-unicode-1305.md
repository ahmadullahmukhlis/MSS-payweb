# Reject malformed Unicode in S3 JSON reads

Reject escaped unpaired surrogates in bounded decoded JSON while accepting valid supplementary Unicode characters.
