# Distribution metadata release contract

Check static pyproject metadata against the intended release identity before packaging. Dynamic versions require a separate build metadata check.

Run `pytest tests/test_release_package_metadata_contract.py`.
