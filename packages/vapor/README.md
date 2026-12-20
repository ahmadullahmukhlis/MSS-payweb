# MSS PyWeb Vapor

AWS Lambda adapter and reviewable SAM manifests inspired by Laravel Vapor. Uses Mangum through the core serverless extra. Exports HTTP and scheduled Lambda handlers; schedules are disabled by default. Generate with `write_manifest(LambdaConfig("Shop"), "template.json")`. Supply the appropriate handler source, IAM policy, network, database and secrets independently; no deployment or AWS resource creation occurs. Build with python -m build packages/vapor. Not a hosted Vapor replacement and not yet published to PyPI.
