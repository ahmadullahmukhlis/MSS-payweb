# Implement non-consuming shared rate-limit permit inspection

Expose remaining shared fixed-window permits without mutating counters. Inspection is a snapshot, not an atomic reservation; reuse the existing key derivation.
