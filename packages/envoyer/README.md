# MSS PyWeb Envoyer

Local POSIX deployment primitives inspired by Laravel Envoyer. Exports atomic release activation, explicit prepare/restart/health callbacks with rollback, and bounded read-only inventory. Create a trusted deployment root containing releases/ and a current symlink. Existing release must be healthy before calling deploy. This does not provision servers, synchronize workers or guarantee zero downtime. Build with python -m build packages/envoyer; install matching core wheel. Not published to PyPI.
