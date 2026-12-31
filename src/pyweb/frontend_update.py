"""Refresh framework-owned browser assets without replacing application files."""
import base64
import json
from .shared_ui import angular_public_assets
from pathlib import Path
from .upgrade_lock import serialize_apply
from .upgrade_space import check_upgrade_space
from .upgrade_atomic import atomic_write
import hashlib

def _managed_non_angular(target):
    """Identify generated Next/Nuxt apps using their package and workspace entrypoint."""
    package=target/"package.json"
    if package.is_symlink():raise ValueError("Refusing symlinked frontend package")
    if not package.is_file():return False
    data=json.loads(package.read_text(encoding="utf-8"))
    if not isinstance(data,dict):raise ValueError("Invalid frontend package")
    for name,dependency,relative in (
        ("pyweb-next","next","app/layout.tsx"),
        ("pyweb-nuxt","nuxt","app/app.vue"),
    ):
        if data.get("name")!=name:continue
        dependencies=data.get("dependencies")
        if not isinstance(dependencies,dict) or dependency not in dependencies:return False
        entry=target/relative
        if entry.is_symlink() or entry.parent.is_symlink():
            raise ValueError("Refusing symlinked frontend source")
        return entry.is_file() and "/mss-workspace.js" in entry.read_text(encoding="utf-8")
    return False

from .upgrade_backups import create_backup, complete_backup, retention_policy, apply_upgrade_retention, record_upgrade_changes
from shutil import copy2
from .template_loader import template_files


@serialize_apply
def update_frontend(root, *, apply=False, missing_only=False, estimate_space=False):
    if any(type(value) is not bool for value in (apply,missing_only,estimate_space)):
        raise ValueError("Invalid repair policy")
    root = Path(root).resolve(strict=True)
    target = root / "frontend"
    public = target / "public"
    if target.is_symlink() or public.is_symlink() or not (target / "package.json").is_file() or (public.exists() and not public.is_dir()):
        raise ValueError("Expected an existing generated npm frontend")
    angular_path = target / "angular.json"
    index_path = target / "src/index.html"
    if angular_path.is_symlink() or index_path.is_symlink():
        raise ValueError("Refusing symlinked Angular files")
    angular_config = None
    angular_updates = {}
    app_path = target / "src/app.ts"
    if app_path.is_symlink() or (target / "src").is_symlink():
        raise ValueError("Refusing symlinked Angular source")
    managed_angular = angular_path.is_file() and index_path.is_file() and (
        "/mss-workspace.js" in index_path.read_text(encoding="utf-8") or
        (app_path.is_file() and "/mss-workspace.js" in app_path.read_text(encoding="utf-8"))
    )
    if managed_angular:
        data = json.loads(angular_path.read_text(encoding="utf-8"))
        if angular_public_assets(data):
            angular_config = (json.dumps(data, indent=2) + "\n").encode("utf-8")
    if managed_angular and app_path.is_file():
        html = index_path.read_text(encoding="utf-8")
        app = app_path.read_text(encoding="utf-8")
        legacy = '<script type="module" src="/mss-workspace.js"></script>'
        anchor = " const url='/routes/native-adapter.js';"
        if legacy in html:
            if "await import(/* @vite-ignore */ workspaceUrl);" not in app and anchor in app:
                updated = app.replace(anchor, " const workspaceUrl='/mss-workspace.js';\n await import(/* @vite-ignore */ workspaceUrl);\n if(!this.alive)return;\n" + anchor, 1)
                angular_updates["src/app.ts"] = (app_path, updated.encode("utf-8"))
                app = updated
            if "await import(/* @vite-ignore */ workspaceUrl);" in app and "const workspaceUrl='/mss-workspace.js';" in app:
                angular_updates["src/index.html"] = (index_path, html.replace(legacy, "", 1).encode("utf-8"))
    if not (public / "mss-workspace.js").is_file() and not managed_angular and not _managed_non_angular(target):
        raise ValueError("Legacy frontend: regenerate it once with the current starter")
    files = template_files("frontends", "shared-ui")
    logo = base64.b64decode(files.pop("mss-reference-logo.b64"), validate=False)
    # Configuration belongs to the application, including custom resources.
    default_config = files.pop("mss-config.js")
    config_path = public / "mss-config.js"
    if config_path.is_symlink():
        raise ValueError("Refusing symlinked frontend configuration")
    if not config_path.exists():
        files["mss-config.js"] = default_config
    elif not missing_only:
        config = config_path.read_text(encoding="utf-8")
        old = "register: 'register', dashboard: 'dashboard'"
        new = "register: 'register', forgot: 'forgot', reset: 'reset', verify: 'verify', recovery: 'recovery', dashboard: 'dashboard'"
        updated = config.replace(old, new, 1)
        if updated != config:
            updated = updated.replace("passwordRecovery: false", "passwordRecovery: true", 1)
            files["mss-config.js"] = updated
    assets = {name: content.encode("utf-8") for name, content in files.items()}
    assets["mss-logo.png"] = logo
    changed = {}
    for name, content in sorted(assets.items()):
        destination = public / name
        if not destination.resolve().is_relative_to(public.resolve()):
            raise ValueError("Asset escapes public directory")
        for component in (destination, *destination.parents):
            if component == public:
                break
            if component.is_symlink():
                raise ValueError("Refusing symlinked frontend asset")
        if destination.exists() and not destination.is_file():
            raise ValueError("Asset path is not a regular file")
        if not destination.exists() or (not missing_only and destination.read_bytes() != content):
            changed[name] = content
    destinations = {name: public / name for name in changed}
    if angular_config is not None:
        changed["angular.json"] = angular_config
        destinations["angular.json"] = angular_path
    for name, (destination, content) in angular_updates.items():
        changed[name] = content
        destinations[name] = destination
    result = {"changed": list(changed), "backup": None}
    if not changed:return result
    planned={destinations[name]:content for name,content in changed.items()}
    if apply or estimate_space:result["disk_space"]=check_upgrade_space(root,"frontend",planned)
    if not apply:return result
    keep = None if missing_only else retention_policy()
    backup = create_backup(root,"frontend")
    result["backup"] = str(backup)
    written = []
    try:
        inventory=record_upgrade_changes(backup,root,planned)
        expected={row['path']:row['before_sha256'] for row in inventory}
        for name, content in changed.items():
            destination = destinations[name]
            if destination.exists():
                saved = backup / name
                saved.parent.mkdir(parents=True, exist_ok=True)
                copy2(destination, saved)
        for name, content in changed.items():
            destination = destinations[name]
            destination.parent.mkdir(parents=True, exist_ok=True)
            for component in (destination,*destination.parents):
                if component==root:break
                if component.is_symlink():raise ValueError("Upgrade path became a symlink")
            live=destination.read_bytes() if destination.exists() else None
            digest=hashlib.sha256(live).hexdigest() if live is not None else None
            if digest!=expected[destination.relative_to(root).as_posix()]:
                raise ValueError("Frontend file changed during upgrade: "+name)
            saved=backup/name
            if live is not None and (not saved.is_file() or saved.read_bytes()!=live):
                raise ValueError("Frontend snapshot differs from live file: "+name)
            atomic_write(destination,content)
            written.append(name)
        complete_backup(backup)
    except BaseException as error:
        failures=[]
        for name in reversed(written):
            destination=destinations[name]
            saved=backup/name
            try:
                if any(part.is_symlink() for part in (destination,*destination.parents) if part!=root and part.is_relative_to(root)):
                    raise ValueError("Symlinked rollback path")
                if not destination.is_file() or destination.read_bytes()!=changed[name]:
                    raise ValueError("File changed after upgrade write")
                if saved.is_file():
                    atomic_write(destination,saved.read_bytes())
                else:
                    destination.unlink()
            except (OSError,ValueError) as rollback_error:
                failures.append(name+": "+str(rollback_error))
        if failures:
            raise ValueError("Frontend rollback requires manual recovery; snapshot "+str(backup)+"; "+"; ".join(failures)) from error
        raise
    result.update(apply_upgrade_retention(root,"frontend",backup,keep))
    return result


def prepare_frontend_start(root):
    """Repair missing packaged Angular assets before starting the dev server.

    Existing browser assets are never refreshed implicitly. Explicit
    frontend:update --apply remains the way to install a full new version.
    """
    root = Path(root).resolve(strict=True)
    target = root / "frontend"
    angular = target / "angular.json"
    index = target / "src/index.html"
    if target.is_symlink() or angular.is_symlink() or (target / "src").is_symlink() or index.is_symlink():
        raise ValueError("Refusing symlinked frontend startup paths")
    if not angular.is_file() or not index.is_file():
        if _managed_non_angular(target):
            try:return update_frontend(root,apply=True,missing_only=True)
            except (OSError,ValueError,KeyError,TypeError) as exc:
                raise ValueError("Frontend workspace repair failed; run pyweb frontend:update --apply") from exc
        return {"changed": [], "backup": None}
    app = target / "src/app.ts"
    if app.is_symlink():
        raise ValueError("Refusing symlinked Angular source")
    if "/mss-workspace.js" not in index.read_text(encoding="utf-8") and not (app.is_file() and "/mss-workspace.js" in app.read_text(encoding="utf-8")):
        return {"changed": [], "backup": None}
    try:
        return update_frontend(root, apply=True, missing_only=True)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise ValueError("Angular workspace repair failed; run pyweb frontend:update --apply and inspect the frontend configuration") from exc
