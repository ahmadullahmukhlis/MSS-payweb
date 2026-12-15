# Bound batch and chain payload memory and serialization

Batch and chain submissions enforce the same 1 MiB per-job limit as standalone dispatch and a 16 MiB aggregate limit. Invalid payloads fail before persistence. Use smaller batches for larger workloads.
