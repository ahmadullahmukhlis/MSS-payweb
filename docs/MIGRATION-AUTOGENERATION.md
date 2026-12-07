# Migration autogeneration
Use explicit SQLAlchemy application metadata and the existing Migrator. Example:
```python
from pyweb.migrations import Migrator
from pyweb.migration_generator import MigrationGenerator
from pyweb.database import Model
generator = MigrationGenerator(Migrator(db), Model.metadata)
print(generator.changes())
path = generator.generate("add_products")
```
The generator compares managed tables and column types, reports drift, previews changes, refuses pending migrations, produces upgrade and downgrade Python, uses SQLite batch rendering, validates source syntax, refuses potentially destructive changes by default, creates unique timestamped files without overwriting, excludes unmanaged tables, and exports SQL DDL for tables and indexes. Server-default comparison is disabled. Table renames, custom types, data transformations and dependency cycles require manual review. SQL export is not a database backup or schema squash. Generated revisions must be reviewed before running migrate. Metadata must match the application imports; importing models is the caller's responsibility. Tests target SQLite; PostgreSQL/MySQL generation is not yet verified. Run python -m pytest -q tests/test_migration_generator.py.
