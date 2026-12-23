import pytest
@pytest.fixture(autouse=True)
def sandbox(monkeypatch,tmp_path):
    monkeypatch.setenv('USAGE_DB',str(tmp_path/'test.db'))
    for k in ['GEMINI_API_KEY','OPENAI_API_KEY','KAELIX_LOCAL','LOG_PLAN_USAGE','INPUT_USD_M','OUTPUT_USD_M','CACHED_USD_M','USD_INR']:monkeypatch.delenv(k,raising=False)
    import api.server as s
    monkeypatch.setattr(s,'LOCAL',False)
