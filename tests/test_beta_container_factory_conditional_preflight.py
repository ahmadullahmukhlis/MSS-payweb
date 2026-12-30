import pytest
from pyweb.container import Container


def test_conditional_binding_preflights_configuration_even_when_bound():
    container=Container()
    container.instance("service",7)
    with pytest.raises(TypeError,match="Factory must be callable"):
        container.bind_if("service",None)
    with pytest.raises(ValueError,match="Expected boolean lifetime flags"):
        container.bind_if("service",lambda c:8,singleton=1)
    with pytest.raises(ValueError,match="both singleton and scoped"):
        container.bind_if("service",lambda c:8,singleton=True,scoped=True)
    assert container.bind_if("service",lambda c:8) is False
    assert container.resolve("service")==7
    assert container.bind_if("other",lambda c:9)
    assert container.resolve("other")==9
