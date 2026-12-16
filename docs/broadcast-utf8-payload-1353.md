# Reject malformed Unicode broadcast payloads before persistence

Enforce the UTF-8 byte budget on actual Unicode broadcast content and reject unpaired surrogates before database access.
