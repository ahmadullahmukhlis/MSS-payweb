# Add normalized locale fallback and bounded localized notification rendering

Existing API enhancement; stricter validation may reject previously accepted inputs. Templates must be trusted application code.

```python
renderer.render('fr-CA','hi',{'name':'Ada'},max_output=1000)
```

## Regression contracts
1. exact
2. normalize
3. parent
4. fallback
5. escape
6. plain
7. undefined
8. budget
9. duplicate locale
10. unknown template

Run `pytest tests/test_notification_template_localization_b48.py`.
