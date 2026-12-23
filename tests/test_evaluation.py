from src.evaluation.llm_baseline import prompt,paired
from types import SimpleNamespace as NS
from datetime import datetime
def test_prompt():
    x=NS(t=datetime(2025,1,1),title='MyChannel @secret 100K subscribers review',channel_title='MyChannel',channel_id='UCtest')
    p=prompt(x,[NS(views=i) for i in range(12)])
    assert 'MyChannel' not in p and '@secret' not in p and '100K' not in p and '[2, 3, 4, 5, 6, 7, 8, 9, 10, 11]' in p
def test_pair():
    assert paired([dict(group='x',model=1,llm=2,delta=1)])['ci']==[1,1]
