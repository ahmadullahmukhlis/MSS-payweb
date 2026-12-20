# Queue dashboards

Use `pyweb queue:stats --table` for a readable metrics table and `pyweb queue:workers --table` for worker states, pause requests and UTC heartbeat timestamps. `pyweb queue:workers --limit 20 --table` limits the listing. Existing default JSON output remains unchanged for automation. Empty results are handled explicitly.
