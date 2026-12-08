# Queue payload admission and size policy

Wrap the existing Queue at application entry points. Supply a server-side authorization policy and pass the domain session for transactional enqueue. This does not replace worker-side authorization or queue storage limits.

Run `pytest tests/test_queue_dispatch_admission.py`.
