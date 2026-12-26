"""Upgrade recognized generated applications without replacing custom migrations."""
import ast
from pathlib import Path
from .upgrade_lock import serialize_apply
from .upgrade_space import check_upgrade_space
from .upgrade_atomic import atomic_write
from .upgrade_backups import create_backup, complete_backup, retention_policy, apply_upgrade_retention, record_upgrade_changes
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

ACCOUNT_SERVICES = (
    ("install_authorization", "from pyweb.authorization_install import install_authorization\ninstall_authorization(app,auth)"),
    ("install_account_security", "from pyweb.account_security_api import install_account_security\ninstall_account_security(app,auth)"),
)
TEAM_SERVICE = ("install_jetstream_from_env","from pyweb.jetstream_install import install_jetstream_from_env\ninstall_jetstream_from_env(app,auth)")

def _top_level_call(tree,names):
    return [node for node in tree.body if isinstance(node,(ast.Expr,ast.Assign)) and isinstance(node.value,ast.Call)
            and isinstance(node.value.func,ast.Name) and node.value.func.id in names]

def _append_service(candidate,name,block,*,aliases=()):
    tree=ast.parse(candidate)
    if _top_level_call(tree,{name,*aliases}):return candidate
    if name=="install_profile_photos_from_env":
        # Recognize the shipped conditional profile-photo installation.
        for node in tree.body:
            if isinstance(node,ast.If) and ast.unparse(node.test)=="os.getenv('PYWEB_PROFILE_PHOTOS', 'false').lower() == 'true'":
                if any(isinstance(stmt,ast.Expr) and isinstance(stmt.value,ast.Call)
                       and isinstance(stmt.value.func,ast.Name) and stmt.value.func.id=="install_profile_photos"
                       for stmt in node.body):
                    return candidate
    anchors=_top_level_call(tree,{"install_fortify","install_shared_admission"})
    if len(anchors)!=1:
        raise ValueError("Custom application entrypoint: mount "+name+" manually after Fortify")
    lines=candidate.splitlines(keepends=True)
    index=anchors[0].end_lineno
    if not lines[index-1].endswith("\n"):lines[index-1]+="\n"
    lines[index:index]=[block+"\n"]
    result="".join(lines)
    ast.parse(result)
    return result

PHOTO_SERVICE=("install_profile_photos_from_env","from pyweb.profile_photos import install_profile_photos_from_env\ninstall_profile_photos_from_env(app,auth)")
TOKEN_SERVICE=("install_personal_tokens_from_env","from pyweb.personal_token_install import install_personal_tokens_from_env\npersonal_tokens=install_personal_tokens_from_env(app,auth)\nif personal_tokens is not None:\n    from pyweb.personal_tokens import PersonalTokens\n    app.container.instance(PersonalTokens,personal_tokens)")

def _profile_migration_plan(root):
    from importlib.resources import files
    directory=root/"database"/"migrations"
    if (root/"database").is_symlink() or directory.is_symlink() or not directory.is_dir():
        raise ValueError("Expected non-symlinked migration directory")
    name="0017_profile_photos.py"
    destination=directory/name
    if destination.is_symlink():raise ValueError("Refusing symlinked profile migration")
    from .backend_optional_migrations import validate_migration_siblings
    templates=files("pyweb").joinpath("templates","application","database","migrations")
    validate_migration_siblings(directory,name,templates)
    content=templates.joinpath(name+".tmpl").read_bytes()
    ast.parse(content)
    if destination.exists():
        if not destination.is_file() or destination.read_bytes()!=content:
            raise ValueError("Custom profile migration: review manually")
        return None
    return destination,content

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


@serialize_apply
def update_backend(root, *, apply=False, account_services=False, teams=False, profile_photos=False, personal_tokens=False, estimate_space=False):
    if any(type(value) is not bool for value in (apply,account_services,teams,profile_photos,personal_tokens,estimate_space)):
        raise ValueError("Invalid upgrade policy")
    root = Path(root).resolve(strict=True)
    main = root / "main.py"
    if main.is_symlink() or not main.is_file():
        raise ValueError("Expected generated main.py")
    original_bytes = main.read_bytes()
    original = original_bytes.decode("utf-8").replace("\r\n","\n").replace("\r","\n")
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
               and node.func.id in {"install_fortify","install_shared_admission"} for node in ast.walk(ast.parse(candidate))):
        if candidate.count(ANCHOR) != 1 or ANCHOR not in candidate.splitlines():
            raise ValueError("Custom application entrypoint: mount install_fortify manually")
        updated = candidate.replace(ANCHOR, ANCHOR + "\n" + FORTIFY_INSTALL, 1)
        ast.parse(updated)
    candidate = original if updated is None else updated
    if account_services and not _top_level_call(ast.parse(candidate),{'install_starter_account_services'}):
        for name,block in ACCOUNT_SERVICES:
            candidate=_append_service(candidate,name,block)
    if teams:
        candidate=_append_service(candidate,*TEAM_SERVICE,aliases=("install_teams_from_env",))
    if profile_photos:
        candidate=_append_service(candidate,*PHOTO_SERVICE,aliases=('install_profile_photos',))
    if personal_tokens:
        candidate=_append_service(candidate,*TOKEN_SERVICE,aliases=('install_personal_tokens','install_personal_access',))
    updated=None if candidate==original else candidate
    migrations = [item for item in (_team_migration_plan(root),_profile_migration_plan(root) if profile_photos else None) if item is not None]
    changed = []
    if updated is not None:
        changed.append("main.py")
    for migration in migrations:
        changed.append(migration[0].relative_to(root).as_posix())
    result = {"changed": changed, "backup": None}
    if not changed:return result
    planned=dict(migrations)
    if updated is not None:planned[main]=updated.encode("utf-8")
    if apply or estimate_space:result["disk_space"]=check_upgrade_space(root,"backend",planned,extra_backups=(main,))
    if not apply:return result
    keep = retention_policy()
    backup = create_backup(root,"backend")
    if main.read_bytes()!=original_bytes:raise ValueError("main.py changed during upgrade planning")
    copy2(main, backup / "main.py")
    if (backup / "main.py").read_bytes()!=original_bytes:raise ValueError("main.py changed during snapshot creation")
    created = {}
    main_written = False
    try:
        record_upgrade_changes(backup,root,planned)
        for migration in migrations:
            # Exclusive creation protects a concurrently added custom migration.
            path,content=migration
            if any(part.is_symlink() for part in (path,*path.parents) if part!=root and part.is_relative_to(root)):
                raise ValueError("Symlinked migration path")
            with path.open("xb") as stream:
                created[path]=None
                stream.write(content)
            created[path]=content
        if updated is not None:
            if main.read_bytes()!=(backup / "main.py").read_bytes():
                raise ValueError("main.py changed during upgrade")
            atomic_write(main,updated.encode("utf-8"))
            main_written = True
        complete_backup(backup)
    except BaseException as error:
        failures=[]
        if main_written:
            try:
                if main.is_symlink() or not main.is_file() or main.read_bytes()!=planned[main]:
                    raise ValueError("main.py changed after upgrade write")
                atomic_write(main,(backup / "main.py").read_bytes())
            except (OSError,ValueError) as rollback_error:
                failures.append("main.py: "+str(rollback_error))
        for path,content in reversed(list(created.items())):
            try:
                if any(part.is_symlink() for part in (path,*path.parents) if part!=root and part.is_relative_to(root)):
                    raise ValueError("Symlinked migration rollback path")
                if not path.exists():continue
                if content is None or not path.is_file() or path.read_bytes()!=content:
                    raise ValueError("Migration changed or write incomplete; review manually")
                path.unlink()
            except (OSError,ValueError) as rollback_error:
                failures.append(str(path.relative_to(root))+": "+str(rollback_error))
        if failures:
            raise ValueError("Backend rollback requires manual recovery; snapshot "+str(backup)+"; "+"; ".join(failures)) from error
        raise
    result["backup"] = str(backup)
    result.update(apply_upgrade_retention(root,"backend",backup,keep))
    return result
