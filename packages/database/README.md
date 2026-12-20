# MSS PyWeb database

ORM, migrations and schema readiness checks. Laravel Illuminate-inspired companion distribution using the matching core.

Use readiness(db, {'products': ['id', 'name']}) to check a database without creating tables or running migrations. The package exposes the existing ORM and migration engine. Database credentials and driver setup remain the application's responsibility.

Build with `python -m build packages/database`. Install with the matching core wheel. Not yet published to PyPI. Full Laravel parity is not claimed.
