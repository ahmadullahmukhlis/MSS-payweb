from dataclasses import dataclass

@dataclass(frozen=True)
class CacheControlPolicy:
    max_age: int | None = None
    private: bool = True
    no_store: bool = False
    must_revalidate: bool = False

    def __post_init__(self):
        if self.max_age is not None and (type(self.max_age) is not int or not 0 <= self.max_age <= 31536000):
            raise ValueError("Invalid max_age")

    def header(self) -> str:
        if self.no_store:
            return "no-store"
        directives = ["private" if self.private else "public"]
        if self.max_age is not None:
            directives.append(f"max-age={self.max_age}")
        if self.must_revalidate:
            directives.append("must-revalidate")
        return ", ".join(directives)
