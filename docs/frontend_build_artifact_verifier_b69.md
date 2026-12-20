# Add aggregate build artifact budgets and canonical inventory validation

- Exact aggregate byte budget
- Aggregate overflow detection
- Generator inventory
- Artifact count budget
- Individual file budget
- Missing artifact detection
- Reject duplicate names
- Reject noncanonical aliases
- Reject traversal paths
- Reject scalar inventory

Run `python -m pytest tests/test_b69_frontend_build_artifact_verifier.py -q`. Tests added; execution pending CI.
