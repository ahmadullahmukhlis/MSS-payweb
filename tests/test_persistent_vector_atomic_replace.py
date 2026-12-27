import pytest
from pyweb.agents import PersistentVectorIndex

def test_replace_validation():
    index=PersistentVectorIndex(None,"docs",2)
    for key,old,v,new in [(" ","old",[1,0],"new"),("k",None,[1,0],"new"),("k","old",[0,0],"new"),("k","old",[1,0],"é"*50001)]:
        with pytest.raises(ValueError):index.replace_if_text(key,old,v,new)
