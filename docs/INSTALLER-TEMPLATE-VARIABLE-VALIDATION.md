# Strict installer template variable validation

Render trusted installer templates with explicitly matched string variables. No context-specific escaping is performed: validate project identifiers and escape values for the destination file format before rendering. Requires Python 3.11 or later.

Run `pytest tests/test_installer_template_variable_validation.py`.
