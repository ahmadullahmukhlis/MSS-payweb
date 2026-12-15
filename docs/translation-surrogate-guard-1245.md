# Reject unpaired Unicode surrogates in translation catalogs

Reject JSON-escaped unpaired surrogate code points in keys and messages before caching translation catalogs; preserve the previous catalog on reload failure.
