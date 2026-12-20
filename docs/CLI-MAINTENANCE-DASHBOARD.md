# Maintenance dashboard

Use `pyweb down --retry 60 --duration 300 --table` to enable maintenance for five minutes and display the effective local status. Duration is optional and uses the existing bounded expiry support. Inspect with `pyweb maintenance:status --table` and resume with `pyweb up --table`. Default JSON output and existing middleware behavior remain unchanged. The report reflects a project-local marker, not a live server or cluster health check. Tests cover expiry and CLI output.
