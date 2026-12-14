# Inertia page head

HeadInertia extends the existing Inertia adapter. Supply a request-scoped head callback returning PageHead with title, description and same-origin module preload paths. Full HTML includes escaped metadata; Inertia JSON visits retain their normal protocol and do not invoke the callback. SSR output remains handled by the original adapter. For client navigation, update the title in your frontend using the normal Inertia Head component. This is not a replacement for frontend title management.
