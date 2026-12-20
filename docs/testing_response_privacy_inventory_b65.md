# Audit aggregate response bytes and encoded synthetic markers

Checks already-buffered test responses; not an HTTP transport memory limit. Encoded mode detects standard Base64 and percent encoding, not all transformations.

Ten regression cases.

Run `pytest tests/test_testing_response_privacy_inventory.py tests/test_testing_response_privacy_inventory_b65.py`.
