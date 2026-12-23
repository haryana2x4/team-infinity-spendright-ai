from scripts.hydrate_youtube_data import seeds,duration
from scripts.generate_day3_note import lock
from types import SimpleNamespace
import pandas as pd,pytest
def test_seed(tmp_path):
    assert duration('PT1H2M3S')==3723 and duration('P1DT1S')==86401
    p=tmp_path/'seeds'
    p.write_text('channel_id,niche,language\n'+''.join(f'UC{i:022},{("gaming" if i%4 else "adjacent")},Hinglish\n' for i in range(600)))
    assert len(seeds(p))==600
    p.write_text(p.read_text()+'UC0000000000000000000000,tech,English\n')
    with pytest.raises(ValueError):seeds(p)
def test_lock():
    g={str(i):[SimpleNamespace(subscriber_count=[100,10000,50000,250000,1000000][i%5])] for i in range(400)}
    day=pd.Timestamp('2026-12-23',tz='UTC')
    a=lock(g,day)
    assert a==lock(g,day) and a['bands']==[80]*5 and len(a['unseen'])==40
    assert pd.Timestamp(a['plan_dates'][-1])+pd.Timedelta(days=28)==pd.Timestamp(a['end_exclusive'])
