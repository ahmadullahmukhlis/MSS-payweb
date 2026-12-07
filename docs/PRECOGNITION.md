# Live validation (Precognition-inspired)

LiveForm shares declarative rules between an explicit preview endpoint and final submission. A preview checks only the named fields, uses the provided sibling data for cross-field rules, returns 204 with Precognition-Success: true or 422 with an errors object, and never calls the submission handler. Duplicate/unknown selections, malformed JSON, oversized bodies and unknown input fields are rejected. Preview endpoints require explicit authentication and authorization callbacks. For cookie authentication, enforce CSRF in the authentication dependency (for example, the existing Sessions.current). All registered validation rules and authorization callbacks must be read-only; the framework cannot prevent side effects in trusted application code. Rate-limit previews and avoid leaking private resource existence through rules. Always authenticate, authorize, validate again and transact on the final submission endpoint.

    from pyweb.precognition import LiveForm

    form = LiveForm({'email': 'required|email', 'name': 'required|string|min:2'})
    app.include_router(form.router(auth.current_user, can_edit_profile,
        path='/profile/validate'), prefix='/api')
    # The separate final action uses form.validate_http(payload).

New projects include public/pyweb-precognition.mjs, served at /pyweb/precognition.mjs. Existing projects can copy that packaged template and mount a trusted static route. Import liveValidator from the module into your frontend. Use one instance per form; call validate(data, ['email']) on user input, consume valid/errors only when stale is not true, and call cancel() when unmounting. Pass tokenProvider or csrfProvider when the chosen authentication requires them. The helper debounces, aborts earlier requests, ignores late responses, restricts endpoints to the same origin and never stores credentials. Render returned error messages as text, not HTML.

    import {liveValidator} from '/pyweb/precognition.mjs';
    const preview = liveValidator('/api/profile/validate', {
        tokenProvider: () => accessToken
    });
    const result = await preview.validate({email: emailInput.value}, ['email']);

This provides an explicit endpoint implementation, not Laravel's same-action middleware interception protocol. Flat selected fields and shared rule callbacks are supported; nested field selection, file upload validation and framework-specific Vue/React/Angular adapters are not included. Python HTTP tests and Node tests with simulated Fetch responses cover the bounded implementation. Full browser and production security review remain separate release checks.
