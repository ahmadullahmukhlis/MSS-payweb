# Add validated query transform chains with optional step observers

Observers receive zero-based step indexes and validated queries; observer exceptions propagate.

Ten regression cases cover normal and invalid inputs.

Run `pytest tests/test_orm_query_tap.py tests/test_orm_query_tap_b57.py`.
