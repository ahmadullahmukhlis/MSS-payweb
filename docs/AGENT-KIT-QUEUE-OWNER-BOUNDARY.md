# Align agent job owner and question validation at enqueue and execution

The queued run contract uses positive signed-64-bit account IDs and nonblank question text at both submission and worker boundaries. The trusted resolver must return the exact integer owner ID; string-equivalent or boolean principals cannot run work.
