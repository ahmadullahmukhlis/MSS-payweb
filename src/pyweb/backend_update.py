"""Upgrade recognized generated applications without replacing custom migrations."""
import ast
from pathlib import Path
from tempfile import mkdtemp
from shutil import copy2

ANCHOR = "app.include_router(auth.router,prefix='/api')"
INSTALL = (
    "from pyweb.password_recovery import password_recovery_router, smtp_delivery_from_env\n"
    "app.include_router(password_recovery_router(auth, smtp_delivery_from_env()), prefix='/api')"
)


FORTIFY_INSTALL = (
    "from pyweb.fortify_install import install_fortify, delivery_from_env\n"
    "install_fortify(app,auth,deliver=delivery_from_env())"
)

TEAM_MIGRATION = "0014a_team_schema.py"
ECOSYSTEM_MIGRATION = "0015_ecosystem_services.py"


def _team_migration_plan(root):
    from importlib.resources import files
    database = root / "database"
    migrations = database / "migrations"
    if database.is_symlink() or migrations.is_symlink():
        raise ValueError("Refusing symlinked migration directory")
    dependency = migrations / ECOSYSTEM_MIGRATION
    destination = migrations / TEAM_MIGRATION
    if dependency.is_symlink() or destination.is_symlink():
        raise ValueError("Refusing symlinked migration file")
    if not dependency.exists():
        return None
    if not dependency.is_file():
        raise ValueError("Invalid ecosystem migration file")
    templates = files("pyweb").joinpath("templates","application","database","migrations")
    expected = templates.joinpath(ECOSYSTEM_MIGRATION+".tmpl").read_text(encoding="utf-8")
    if dependency.read_text(encoding="utf-8") != expected:
        raise ValueError("Custom ecosystem migration: review team schema dependency manually")
    content = templates.joinpath(TEAM_MIGRATION+".tmpl").read_bytes()
    ast.parse(content)
    if destination.exists():
        if not destination.is_file() or destination.read_bytes() != content:
            raise ValueError("Custom team migration: review manually")
        return None
    return destination,content


def update_backend(root, *, apply=False):
    if type(apply) is not bool:
        raise ValueError("Invalid upgrade policy")
    root = Path(root).resolve(strict=True)
    main = root / "main.py"
    if main.is_symlink() or not main.is_file():
        raise ValueError("Expected generated main.py")
    original = main.read_text(encoding="utf-8")
    tree = ast.parse(original)
    updated = None
    if not any(isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
               and node.func.id == "password_recovery_router" for node in ast.walk(tree)):
        if original.count(ANCHOR) != 1 or ANCHOR not in original.splitlines():
            raise ValueError("Custom application entrypoint: mount password_recovery_router manually")
        updated = original.replace(ANCHOR, ANCHOR + "\n" + INSTALL, 1)
        ast.parse(updated)
    candidate = original if updated is None else updated
    if not any(isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
               and node.func.id == "install_fortify" for node in ast.walk(ast.parse(candidate))):
        if candidate.count(ANCHOR) != 1 or ANCHOR not in candidate.splitlines():
            raise ValueError("Custom application entrypoint: mount install_fortify manually")
        updated = candidate.replace(ANCHOR, ANCHOR + "\n" + FORTIFY_INSTALL, 1)
        ast.parse(updated)
    migration = _team_migration_plan(root)
    changed = []
    if updated is not None:
        changed.append("main.py")
    if migration is not None:
        changed.append(migration[0].relative_to(root).as_posix())
    result = {"changed": changed, "backup": None}
    if not apply or not changed:
        return result
    backup = Path(mkdtemp(prefix="backend-backup-", dir=root))
    copy2(main, backup / "main.py")
    created = False
    try:
        if migration is not None:
            # Exclusive creation protects a concurrently added custom migration.
            with migration[0].open("xb") as stream:
                created = True
                stream.write(migration[1])
        if updated is not None:
            main.write_text(updated, encoding="utf-8")
    except BaseException:
        if updated is not None:
            copy2(backup / "main.py", main)
        if created:
            migration[0].unlink(missing_ok=True)
        raise
    result["backup"] = str(backup)
    return result
