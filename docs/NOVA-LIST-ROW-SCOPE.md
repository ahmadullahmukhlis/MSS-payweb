# Require explicit SQL row scopes in Nova resource listing

Nova list authorization now rejects accidental Python boolean and missing scopes consistently with resource detail operations. Explicit SQL true()/false() predicates remain available to trusted policies.
