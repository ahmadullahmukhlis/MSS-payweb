# Add explicit all-standard-method route registration

Router.any registers all seven supported standard methods via match. Use explicit route-level authorization and CSRF controls when exposing a multi-method handler.
