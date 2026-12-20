# Add mail envelope controls and attachment inspection

Ten implemented behaviors:

- Clear envelope recipients
- Inspect sender and envelope recipients
- Inspect attachment filenames
- Measure decoded attachment bytes
- Enforce total attachment budget
- Inspect plain text alternative
- Inspect HTML alternative
- Set HTTPS list-unsubscribe header
- Set one-click unsubscribe metadata
- Validate reply threading identifier

Run `python -m pytest -q tests/test_mail_envelope_controls_20261217.py`.
