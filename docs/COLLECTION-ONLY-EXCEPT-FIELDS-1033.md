# Implement collection field projection and exclusion

Collection.only_fields and except_fields project each mapping without modifying the input. Missing keys are omitted and explicit nulls are preserved.
