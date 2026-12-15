# Implement integrity-checked atomic local file copies

Verify streamed bytes before publishing a local copy atomically. Checksum mismatches and size-limit failures leave the destination unchanged.
