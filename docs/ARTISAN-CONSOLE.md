# Application console

The existing pyweb command-line interface now supports project-specific commands, without changing existing built-ins.

Run `pyweb make:command SendReport` inside a project. Edit the generated app/commands/SendReport.py class. The command has a name, description, optional aliases, configure(parser) for argparse arguments/options, and handle(args) for synchronous execution. Return None or an integer exit code from 0 to 255. The generated example runs as `pyweb send-report --name Ali`.

Command discovery loads trusted Python modules directly under app/commands. Names and aliases must be unique and cannot override built-ins. Command imports and constructors must be free of operational side effects. Discovery is not a sandbox.

## Console workflows

- `pyweb commands:list` prints a structured command inventory.
- `pyweb commands:list --namespace queue` filters by namespace.
- `pyweb help send-report` prints argument and option help.
- `pyweb route:export --method GET --path /api` exports filtered route metadata as JSON.
- `pyweb db:check` reports connection health and returns nonzero on a failed probe.
- `pyweb config:get app.name` prints a configuration value only when explicitly allowlisted in config/console.json, for example {"public_keys":["app.name"]}. Never allowlist secrets.
- `pyweb test:run -- -q tests` forwards arguments and propagates pytest's exit code.
- `pyweb shell` starts a trusted local interactive Python console with application and database objects.

Programmatically instantiate Console, register Command instances, and use call(name, arguments) or capture(name, arguments). Capture redirects process-global streams and is intended for sequential CLI tests, not concurrent request handlers.

Run `python -m pytest -q tests/test_console.py`. The tests cover registration, argument parsing, aliases, exit codes, command generation, actual CLI discovery, namespace listing, configuration allowlists and built-in name conflicts.

## Scope and remaining parity

This is an integrated command subsystem, not an exact Laravel Artisan clone. Shell completions, persistent maintenance mode, automatic provider-driven command registration, distributed command isolation, route caching, and additional domain-specific migration/queue commands remain separate work. Existing migration commands are not replaced. Do not run trusted administrative commands from untrusted web requests.
