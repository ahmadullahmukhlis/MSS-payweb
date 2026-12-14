# Credential-safe form fallback
All browser login and recovery forms explicitly POST to local endpoints. If JavaScript is unavailable the JSON-only endpoints may reject native form submissions, but passwords and action tokens are not appended to a GET URL. Do not log request bodies. Enable JavaScript for the interactive starter workflow.
