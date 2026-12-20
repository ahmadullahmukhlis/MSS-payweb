# Add explicit validated Click command aliases

Opt-in API; existing defaults unchanged.

```python
from pyweb.cli_explicit_command_aliases import install_aliases
install_aliases(group, {'hi':'greet'})
```

## Behavior contracts
1. alias invocation
2. options forwarded
3. original preserved
4. multiple aliases
5. collision
6. missing target
7. no alias chain
8. invalid name
9. atomic validation
10. empty policy

Run `python -m pytest tests/test_cli_explicit_command_aliases.py`.
