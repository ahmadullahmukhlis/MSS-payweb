import ast
import importlib.util
from pathlib import Path


def test_smoke_includes_real_authentication_lifecycle():
    spec=importlib.util.spec_from_file_location("smoke",Path(__file__).resolve().parents[1]/"scripts/beta_starter_smoke.py")
    smoke=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(smoke)
    tree=ast.parse(smoke.HEALTH_CHECK)
    paths={node.value for node in ast.walk(tree) if isinstance(node,ast.Constant) and isinstance(node.value,str) and node.value.startswith("/api/")}
    assert {"/api/health","/api/auth/register","/api/auth/login","/api/auth/me","/api/auth/logout"}<=paths
    assert "password_hash" in smoke.HEALTH_CHECK
