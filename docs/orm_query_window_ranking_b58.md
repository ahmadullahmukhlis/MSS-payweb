# Add dense ranking and bounded window field inventories

Rank ties do not guarantee row ordering. Dense mode removes gaps in rank values.

Ten regression cases.

Run `pytest tests/test_orm_query_window_ranking.py tests/test_orm_query_window_ranking_b58.py`.
