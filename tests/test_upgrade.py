import sys,json,math
from unittest.mock import Mock
from types import SimpleNamespace as NS
import numpy as np,pandas as pd,pytest
from fastapi.testclient import TestClient
import api.server as server
import api.snapshot as snapshot
from src.llm.provenance_guard import grounded,offending
from src.llm.provider import baseline
from trend import Scout,D

def test_exact_windows():
    t=pd.Timestamp('2026-06-01',tz='UTC')
    s=Scout.__new__(Scout)
    days=np.array([-56,-29,-28,-27,-26,-25,-24,-23,-22,-7,-6,0,1,28,29])
    dates=t.value+days*D.value
    s.db={'x':(dates,days,np.where(days>-7,1e10,2.))}
    f,m,y=s.panel(t,True)['x']
    assert f[6]==2 and math.isclose(math.exp(f[0]),14)
    assert math.isclose(math.exp(y),7/14) and m==14/7
    assert s.panel(t)['x'][2] is None

def test_numbers():
    assert grounded('One of the best. Two percent words.')
    assert grounded('₹6L, 600k, 0.6M, ₹6,00,000, 600000 and 35%',{'plan':[600000,.35]})
    assert grounded('606000',[600000]) and not grounded('606001',[600000])
    assert offending('₹99,99,999 or 6L',[600000])==['₹99,99,999']
    assert not grounded('99%',[.35])

@pytest.mark.parametrize('provider,model',[('openai','gpt-4o-mini'),('gemini','gemini-2.5-flash')])
def test_cloud(provider,model):
    client=Mock()
    def response(text):
        a={'intent':'advice','reply':text};f=NS(name='handle_manager_turn',args=a,arguments=json.dumps(a))
        return NS(usage_metadata=NS(prompt_token_count=17,candidates_token_count=5),function_calls=[f],usage=NS(prompt_tokens=17,completion_tokens=5),choices=[NS(message=NS(tool_calls=[NS(function=f)]))])
    method=client.models.generate_content if provider=='gemini' else client.chat.completions.create
    method.side_effect=[response('₹99,99,999'),response('₹6L'),NS(text='{}',choices=[NS(message=NS(content='{}'))])]
    answer=server.generate(server.Turn(message='₹99,99,999',brief='',plan='',figures={'budget':600000}),client,provider,model)
    assert answer['reply']=='₹6L' and '₹99,99,999' in str(method.call_args.kwargs.get('config',{}).get('system_instruction') or method.call_args.kwargs['messages'][-1])
    if provider=='gemini':
        from google.genai.types import GenerateContentConfig
        GenerateContentConfig(**method.call_args.kwargs['config'])
    a=answer['telemetry']
    assert a['input_tokens']==34 and a['cost_inr']==a['cost_usd']*86>0
    assert baseline(client,provider,model,'system','user')=='{}'

def test_public_and_cap(monkeypatch):
    monkeypatch.setattr(server,'settings',lambda:('openai','gpt-4o-mini','mock'))
    monkeypatch.setattr(server,'connect',Mock())
    monkeypatch.setattr(server,'generate',Mock(return_value={'telemetry':{'cost_usd':.001}}))
    monkeypatch.setenv('RPM','1');monkeypatch.setenv('DAILY_USD_CAP','1')
    payload=dict(message='hi',brief='',plan='')
    c=TestClient(server.app)
    assert 'data-hosted=1' in c.get('/').text
    assert c.post('/assistant',json=payload).status_code==200
    assert c.post('/assistant',json=payload).status_code==429
    monkeypatch.setenv('DAILY_USD_CAP','0')
    assert 'Daily' in TestClient(server.app,client=('other',1)).post('/assistant',json=payload).text

def test_cpu_retry(monkeypatch):
    import src.llm.local as local
    monkeypatch.setattr(server,'LOCAL',True)
    fn=Mock(side_effect=[('999%',5,4),('One of the best',5,4)])
    monkeypatch.setattr(local,'complete',fn)
    r=TestClient(server.app).post('/assistant',json=dict(message='hi',brief='',plan=''))
    assert r.json()['reply']=='One of the best' and '999%' in fn.call_args.args[0]

def test_discovery():
    from scripts.discover_channels import discover
    calls=[]
    def get(url,**params):
        if url=='search':
            calls.append(params['q'])
            return {'items':[dict(snippet=dict(channelId=f'UC{i:022}')) for i in range(len(calls)*50,len(calls)*50+50)]}
        ids=params['id'].split(',')
        assert len(ids)<=50
        return {'items':[dict(id=k,statistics=dict(subscriberCount=[999,10000,50000,250000,1000000][i%5],videoCount=100),contentDetails=dict(relatedPlaylists=dict(uploads='UU'))) for i,k in enumerate(ids)]}
    rows=discover(get)
    assert len(set(calls))==30 and len(set(rows))==600 and sum(n=='adjacent' for _,n,_ in rows)==150

def test_resume(monkeypatch,tmp_path):
    import scripts.hydrate_youtube_data as h
    monkeypatch.setattr(h,'ROOT',tmp_path);(tmp_path/'data').mkdir()
    monkeypatch.setattr(h,'seeds',lambda *a:['UC1'])
    monkeypatch.setenv('YOUTUBE_API_KEY','mock');monkeypatch.setenv('DERIVED_ANALYTICS_AUTHORIZED','yes')
    monkeypatch.setattr(sys,'argv',['test','--collect-authorized','--min-channels','350'])
    ch=dict(statistics=dict(subscriberCount=12),contentDetails=dict(relatedPlaylists=dict(uploads='UU1')))
    get=Mock(side_effect=[Mock(json=lambda:dict(items=[ch])),h.httpx.ReadError('test'),Mock(json=lambda:dict(items=[]))])
    monkeypatch.setattr(h.httpx,'get',get)
    with pytest.raises(SystemExit):h.main()
    sys.argv.append('--resume');h.main()
    assert get.call_count==3 and not (tmp_path/'private/requests').exists()

def test_snapshot(monkeypatch):
    from scripts.export_studio import derive
    row=dict(subs=12345,trend=1,active=5,trust=.9,veto=False,semantic=.1,unsafe=0,fill=[1,1,1],lo=4,v=5,hi=6)
    data=derive(dict(pool=[dict(row,id='realA',titles=['pottery glaze']),dict(row,id='realB',titles=['chess strategy'])],metrics={'dates':{}},date='2026-12-01',backtest='development'))
    monkeypatch.setattr(snapshot,'snapshot',data)
    c=TestClient(server.app)
    text=c.get('/api/studio').text
    assert all(s not in text for s in ['pottery','realA','12345','titles','index'])
    res=c.post('/api/brief-scores',json=dict(brief='ceramic pottery',avoid='glaze')).json()
    assert res['semantic']['K001']>res['semantic']['K002'] and res['unsafe']==['K001']

def test_report(tmp_path):
    from scripts.export_report_tables import export
    a=dict(n=100,mae=.2,usual_mae=.3,ci=[.01,.2],coverage=.8,width=2,baseline_width=3)
    days={str(i):{'full':dict(views=40,spend=10,solve_ms=i)} for i in range(5)}
    t={str(i):dict(active=60,forecast=[],hits=3,momentum_hits=2) for i in range(5)}
    export(dict(seen=a,llm={'seen':dict(n=100,model_mae=.2,llm_mae=.4,ci=[.1,.3]),'model':'test'},audit_draws=dict(auditor=[7,2,2,3],jump=[2,1,1,0],draws=[0]*20),topics=t,dates=days,poison=days,telemetry=[dict(latency_ms=90,cost_usd=.001,cost_inr=.086)]),tmp_path)
    text=(tmp_path/'report.md').read_text()
    assert all(x in text for x in ['Influencer Intel','200-Post Prompted LLM Baseline','Trend Scout','Campaign Auditor','Spending Plan','Latency & LLM Cost','llm_baseline_200.json','20%-poisoned','Topic swap /4','|Full|200|50|250|'])
    assert len(list(tmp_path.glob('*.png')))==7
    export({},tmp_path)
    assert not list(tmp_path.glob('*.png'))
