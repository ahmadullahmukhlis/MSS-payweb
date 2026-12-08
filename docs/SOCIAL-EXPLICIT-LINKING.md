# Explicit verified social account linking

Call link_verified only after a dedicated authenticated OAuth linking ceremony, server-side recent reauthentication and verified provider identity. Never derive subject or reauthenticated from client-supplied fields. Existing unique constraints prevent duplicate ownership. This is a service operation, not the complete OAuth linking UI or ceremony.

Run `pytest tests/test_social_explicit_linking.py`.
