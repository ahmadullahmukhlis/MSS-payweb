# Source distribution content and archive safety contract

Inspect a built source distribution without extracting it. Reject unsafe paths, duplicate entries, nonregular members and excessive declared sizes. This does not prove source reproducibility or successful package installation.

Run `pytest tests/test_release_sdist_content_contract.py`.
