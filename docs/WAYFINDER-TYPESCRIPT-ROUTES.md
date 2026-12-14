# Generate typed TypeScript functions for named frontend routes

Call generate_typescript(app, names=['orders.show', 'orders.store']) at build time and write the returned source into the frontend. It exports deterministic named route functions with typed path parameters, method unions and encoded path values. Only explicitly allowed route names are exported. This first Wayfinder-style implementation does not infer controller return schemas, query types or model bindings; path parameters are string or number. Compile generated output in the consuming TypeScript project.
