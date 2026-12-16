# Reject malformed Unicode job payloads before enqueueing

Validate UTF-8 scalar values in individual job payloads before enqueueing, retaining the existing size ceiling.
