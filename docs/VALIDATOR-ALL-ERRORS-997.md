# Support opt-in accumulation of multiple field validation errors

Validator defaults to its existing first-error-per-field behavior. Trusted schema authors may set stop_on_first=False to collect all failed ordinary rules for a field; presence errors still short-circuit. Custom rules should tolerate incompatible input when this mode is enabled.
