"""Install password recovery into the known generated application entrypoint."""
import ast
from pathlib import Path
from tempfile import mkdtemp
from shutil import copy2

ANCHOR = "app.include_router(auth.router,prefix='/api')"
INSTALL = (
    "from pyweb.password_recovery import password_recovery_router, smtp_delivery_from_env\n"
    "app.include_router(password_recovery_router(auth, smtp_delivery_from_env()), prefix='/api')"
)


def update_backend(root, *, apply=False):
    root = Path(root).resolve(strict=True)
    main = root / "main.py"
    if main.is_symlink() or not main.is_file():
        raise ValueError("Expected generated main.py")
    original = main.read_text(encoding="utf-8")
    tree = ast.parse(original)
    if any(isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
           and node.func.id == "password_recovery_router" for node in ast.walk(tree)):
        return {"changed": [], "backup": None}
    if original.count(ANCHOR) != 1 or ANCHOR not in original.splitlines():
        raise ValueError("Custom application entrypoint: mount password_recovery_router manually")
    updated = original.replace(ANCHOR, ANCHOR + "\n" + INSTALL, 1)
    ast.parse(updated)
    result = {"changed": ["main.py"], "backup": None}
    if apply:
        backup = Path(mkdtemp(prefix="backend-backup-", dir=root))
        copy2(main, backup / "main.py")
        try:
            main.write_text(updated, encoding="utf-8")
        except BaseException:
            copy2(backup / "main.py", main)
            raise
        result["backup"] = str(backup)
    return result
