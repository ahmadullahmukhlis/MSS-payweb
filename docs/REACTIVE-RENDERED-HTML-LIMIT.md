# Reactive component rendered HTML budget

Opt-in rendered output budget. Rendering still allocates memory before checking the limit; actions may already have committed before rejection.

Run `pytest tests/test_reactive_rendered_html_limit.py`.
