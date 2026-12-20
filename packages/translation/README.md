# MSS PyWeb Translation

An independently installable companion for JSON translation catalogs and localized validation, inspired by Illuminate Translation. Uses the matching core's Translator, including locale fallback and placeholder handling. The catalog audit checks missing/extra keys, placeholder mismatches and missing files without exposing translated values.

```python
from mss_pyweb_translation import Translator, audit_catalogs
translator = Translator("lang", fallback="en")
report = audit_catalogs(translator, ["ps", "fa"], reference="en")
```

Use trusted application-owned catalogs. Reload the translator after editing files. Build with python -m build packages/translation and install alongside the matching core wheel. Not yet published to PyPI.
