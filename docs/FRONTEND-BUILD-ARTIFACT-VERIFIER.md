# Frontend build artifact completeness check

Run against a trusted immutable frontend build directory before packaging or deployment. Checks explicitly required files and size budgets; does not execute JavaScript or prove browser compatibility.

Run `pytest tests/test_frontend_build_artifact_verifier.py`.
