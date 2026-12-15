# Prevent translation placeholder lookup races during cache invalidation

Hold the existing reentrant catalog lock across source-locale resolution and placeholder extraction so concurrent reload or invalidation cannot replace the selected message between reads.
