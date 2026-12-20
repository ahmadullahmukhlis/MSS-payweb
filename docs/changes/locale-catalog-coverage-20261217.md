# Add locale catalog coverage and fallback operations

Ten implemented behaviors:

- Normalize locale identifiers
- Normalize catalog maps
- Merge effective fallback catalog
- Find missing translation keys
- Find extra translation keys
- Measure translation coverage
- Extract interpolation keys
- Detect placeholder drift
- Require all interpolation values
- Convert Arabic and Persian digits to ASCII

Run `python -m pytest -q tests/test_locale_catalog_coverage_20261217.py`.
