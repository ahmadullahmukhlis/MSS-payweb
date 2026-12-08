# Reactive component explicit action permission matrix

Pass ActionPolicy as Components authorize_action with a trusted role loader. Unregistered actions deny access. Keep component-level access checks and object ownership checks in place.

Run `pytest tests/test_reactive_action_policy_matrix.py`.
