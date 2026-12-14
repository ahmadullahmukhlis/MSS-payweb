# MSS PyWeb Precognition

Shared flat and nested validation previews.

Build with `python -m build packages/precognition` and install the resulting wheel alongside the matching core wheel. Import `LiveForm`, `NestedLiveForm` from `mss_pyweb_precognition`.

Create a LiveForm or NestedLiveForm from shared server-side schemas and trusted authorization policies. Mount its router in the application; use the packaged browser client for debounced previews. Always revalidate final submissions.

This is an independent alpha implementation, not a claim of full Laravel parity or a published PyPI package. CI and live integration verification are required.
