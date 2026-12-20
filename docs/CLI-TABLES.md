# Console tables

`pyweb route:list` shows aligned route methods, URI and names. Filter with `--method GET` and `--path products`. `pyweb migrate:status` shows applied and pending migrations; add `--pending` to filter. Both support `--json` for automation. Existing `route:export` remains unchanged. Human-readable output wraps long cells, removes terminal control characters and prints a total. Scripts relying on the old plain-text route or migration listing should migrate to JSON.
