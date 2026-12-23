from trend import Scout,TERMS
import pandas as pd
from types import SimpleNamespace as NS
def test_no_future_topics():
    t=pd.Timestamp('2026-03-01',tz='UTC')
    g=[NS(t=t-pd.Timedelta(days=i),title=' '.join(TERMS[:12]),views=10+i%4) for i in range(450,-1,-1)]
    a=Scout({'a':g},None).fit(t)
    old=a.predict(t)
    b=Scout({'a':g+[NS(t=t+pd.Timedelta(days=2),title='gaming',views=100000)]},None)
    b.models=a.models
    assert old==b.predict(t) and len(old)==12
