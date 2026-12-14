class InertiaVary:
    headers=(b"x-inertia",b"x-inertia-version",b"x-inertia-partial-component",b"x-inertia-partial-data",b"x-inertia-partial-except",b"x-inertia-reset",b"x-inertia-except-once-props",b"x-inertia-infinite-scroll-merge-intent")
    def __init__(self,app):self.app=app
    async def __call__(self,scope,receive,send):
        async def wrapped(message):
            if message["type"]=="http.response.start":
                headers=list(message.get("headers",[]))
                names={x.strip().lower() for k,v in headers if k.lower()==b"vary" for x in v.split(b",")}
                if b"x-inertia" in names and b"*" not in names:
                    names.update(self.headers)
                    headers=[(k,v) for k,v in headers if k.lower()!=b"vary"]
                    message={**message,"headers":headers+[(b"vary",b", ".join(sorted(names)))]}
            await send(message)
        await self.app(scope,receive,wrapped if scope["type"]=="http" else send)
