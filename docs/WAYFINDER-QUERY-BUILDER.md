# Frontend query and form helpers

Use pyweb.wayfinder_query.generate to generate the existing typed route functions plus withQuery and form helpers. Query values support finite scalars, null/undefined omission, repeated keys and URLSearchParams encoding. Native form descriptors support GET and POST only; do not silently spoof unsupported HTTP methods. These helpers do not infer server query field schemas and do not implement Inertia-specific form submission. Compile and test generated TypeScript in your frontend toolchain.
