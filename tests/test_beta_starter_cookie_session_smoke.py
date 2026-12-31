import ast
from pathlib import Path


def test_starter_smoke_checks_cookie_and_csrf_lifecycle():
    source = Path(__file__).resolve().parents[1] / "scripts/beta_starter_smoke.py"
    tree = ast.parse(source.read_text())
    smoke = next(node.value.value for node in tree.body
                 if isinstance(node, ast.Assign)
                 and any(isinstance(target, ast.Name) and target.id == "HEALTH_CHECK"
                         for target in node.targets))
    paths = {node.value for node in ast.walk(ast.parse(smoke))
             if isinstance(node, ast.Constant) and isinstance(node.value, str)}
    assert {"/api/auth/session/login", "/api/auth/session/me",
            "/api/auth/session/restore", "/api/auth/session/logout",
            "X-CSRF-Token", "httponly", "samesite=strict"} <= paths
