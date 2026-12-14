# Fail closed on malformed persisted entitlement snapshots

Malformed JSON, non-list values and non-string capability entries now grant no cached capabilities. Authorization is still checked before reading. A subsequent provider refresh can repair the snapshot.
