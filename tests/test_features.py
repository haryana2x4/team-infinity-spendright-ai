from semantic import drift
import numpy as np
def test_semantics():
    v=np.tile([1.,0],(10,1))
    assert drift(v)==0
    v[-5:]=[0,1]
    assert drift(v)==1
