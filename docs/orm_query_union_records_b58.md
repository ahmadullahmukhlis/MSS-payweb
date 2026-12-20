# Preserve ordered limited union operands and reject duplicate projections

Result ordering is unspecified; ordered limits are retained inside each operand.

Ten regression cases.

Run `pytest tests/test_orm_query_union_records.py tests/test_orm_query_union_records_b58.py`.
