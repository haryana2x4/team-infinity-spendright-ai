from fastapi.testclient import TestClient
from api.server import app,Turn,generate,validated
from types import SimpleNamespace as NS
from unittest.mock import Mock
import pytest
def test_api(monkeypatch):
    monkeypatch.delenv('OPENAI_API_KEY',raising=False)
    c=TestClient(app)
    assert c.get('/api/health').json()['ready']
    assert c.get('/').status_code==200
    assert c.get('/.env').status_code==404
    assert c.post('/assistant',json=dict(message='hello',plan='x',brief='y')).status_code==503
def test_retry():
    client=Mock()
    def response(text):
        f=NS(name='handle_manager_turn',arguments='{"intent":"advice","reply":"'+text+'"}')
        return NS(usage=NS(prompt_tokens=5,completion_tokens=3),choices=[NS(message=NS(tool_calls=[NS(function=f)]))])
    client.chat.completions.create.side_effect=[response('999%'),response('Check the forecast.')]
    d=generate(Turn(message='x',brief='',plan=''),client,'openai','gpt-4o-mini')
    assert d['reply']=='Check the forecast.' and d['telemetry']['input_tokens']==10
def test_guard():
    t=Turn(message='x',brief='',plan='',evidence=['audit'])
    with pytest.raises(ValueError):validated('handle_manager_turn','{"intent":"advice","patch":{"max":6}}',t)
    assert validated('parse_brief','{"product":"headset","budget_inr":600000}',t)['patch']['budget']==600000
    assert validated('arbitrate_conflicts','{"evidence_index":0}',t)['index']==0
def test_local_audio_fallback(monkeypatch):
    import api.server as s
    monkeypatch.setattr(s,'LOCAL',True)
    monkeypatch.delenv('PUBLIC_ORIGIN',raising=False)
    monkeypatch.delenv('RENDER',raising=False)
    c=TestClient(app,base_url='http://127.0.0.1:8765',client=('127.0.0.1',32000))
    r=c.post('/assistant',json=dict(message='Create a sound challenge',brief='gaming',plan='fixture'))
    assert r.status_code==200 and 'silent' in r.json()['reply'] and r.json()['telemetry']['input_tokens']==0
