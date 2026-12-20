# Add validated notification template catalogs and bounded streamed rendering

Existing module enhancement; review stricter input validation when upgrading. Notification templates must be trusted application code.

```python
catalog.render('receipt','ps',{'name':'Ada'},max_output=10000)
```

## Regression contracts
1. exact locale
2. fallback
3. escape
4. undefined
5. unknown
6. output limit
7. exact limit
8. invalid template key
9. invalid fallback
10. invalid context

Run `python -m pytest tests/test_notification_template_catalog.py tests/test_notification_template_catalog_b44.py`.
