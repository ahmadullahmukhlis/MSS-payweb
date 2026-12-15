# Add atomic timeout transition for stale running agent jobs

Trusted workers may mark a running job stale using an exclusive cutoff; the conditional transition prevents overwriting fresh or terminal runs. This does not interrupt an already-running external operation or retry it.
