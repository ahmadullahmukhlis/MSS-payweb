# Server startup display

`pyweb serve` and `pyweb dev` display the intended address, bind host, reload and frontend options before Uvicorn starts. Wildcard bind addresses produce a local browser URL and a warning. IPv6 addresses are bracketed. Port zero is described as dynamically assigned. The banner is not a readiness check; Uvicorn remains responsible for startup, logs and errors. Add `--no-banner` to suppress it. Existing frontend process cleanup is retained.
