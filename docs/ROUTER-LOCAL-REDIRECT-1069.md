# Implement explicit local redirect routes with safe destination validation

Router.redirect registers a fixed local GET redirect, with explicit supported status codes and validation against protocol-relative targets, backslashes and control characters. External redirects are deliberately unsupported.
