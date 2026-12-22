import pytest
from pyweb.api_resource_includes import include_loader_registry, include_expanded_paths


def test_nested_include_registry_requires_every_ancestor():
    loader = lambda row: row
    with pytest.raises(ValueError, match="Missing ancestor loader"):
        include_loader_registry({"author.profile": loader})
    registry = {"author": loader, "author.profile": loader}
    assert include_loader_registry(registry) == registry
    assert include_expanded_paths("author.profile", registry) == ("author", "author.profile")
