# Command discovery

Use `pyweb list --search database` to search names and descriptions, `pyweb list --namespace make` to filter a namespace, or combine both. `pyweb commands:list --search database` returns JSON. Unknown commands and help targets provide close matches when available; suggestions are never executed automatically. Existing exit code 2 remains unchanged.
