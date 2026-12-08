# Bounded per-channel broadcast retention

Run from a trusted maintenance scheduler with an approved per-channel retention policy. Preview before deletion. Slow consumers can lose events beyond retention; use durable acknowledgments where loss is unacceptable.

Run `pytest tests/test_broadcast_bounded_channel_retention.py`.
