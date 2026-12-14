# Bounded CLI subprocess execution adapter

Use for trusted installer or release commands with explicit argv, working directory and timeout. Does not accept shell strings or capture output. Never construct executable names or arguments from untrusted input. Descendant processes may require separate supervision.

Run `pytest tests/test_cli_safe_subprocess_execution.py`.
