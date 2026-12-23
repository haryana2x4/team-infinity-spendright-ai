from types import SimpleNamespace as NS
from unittest.mock import Mock
import pytest
from fastapi.testclient import TestClient
import api.server as server
from src.evaluation.llm_baseline import parse_answer, call_with_retry
import scripts.generate_day3_note as day3


def test_parse_answer_variants():
    parsed, val = parse_answer('```json\n{"predicted_views": 45000.0, "predicted_log_ratio": 0.25}\n```')
    assert parsed['predicted_views'] == 45000 and type(parsed['predicted_views']) is int
    assert val == 0.25
    for bad in [
        '{"predicted_views": 45000.5, "predicted_log_ratio": 0.1}',
        '{"predicted_views": -5, "predicted_log_ratio": 0.1}',
        '{"predicted_views": true, "predicted_log_ratio": 0.1}',
        '{"predicted_views": 100, "predicted_log_ratio": "nan"}',
        '[]',
    ]:
        with pytest.raises(ValueError):
            parse_answer(bad)


def test_call_with_retry_recovers_from_transient_error():
    client = Mock()
    client.chat.completions.create.side_effect = [
        RuntimeError('transient timeout'),
        NS(choices=[NS(message=NS(content='{"predicted_views": 12000, "predicted_log_ratio": 0.1}'))]),
    ]
    raw, parsed, val = call_with_retry(client, 'openai', 'gpt-4o-mini', 'sys', 'usr', attempts=3, backoff=0)
    assert parsed['predicted_views'] == 12000 and val == 0.1 and client.chat.completions.create.call_count == 2


def test_day3_min_creators_gate(monkeypatch, tmp_path):
    priv = tmp_path / 'private'
    priv.mkdir()
    (priv / 'collection.txt').write_text('2026-12-23', encoding='utf8')
    (priv / 'development.csv').write_text('video_id,channel_id,published_at_utc,title,duration_sec,views,subscriber_count\n', encoding='utf8')
    fake_groups = {f'U{i}': [NS(subscriber_count=[5000, 20000, 80000][i % 3])] for i in range(300)}
    monkeypatch.setattr(day3, 'ROOT', tmp_path)
    monkeypatch.setattr(day3, 'prepare', lambda df, end: fake_groups)
    monkeypatch.setattr(day3.pd, 'read_csv', lambda *a, **k: None)
    with pytest.raises(SystemExit):
        day3.main([])
    day3.main(['--min-creators', '300', '--min-bands', '3'])
    assert (tmp_path / 'config/locked_split.yaml').is_file()
    assert (tmp_path / 'artifacts/day3_data_note.md').is_file()


def test_localhost_alt_port_origin(monkeypatch):
    monkeypatch.setattr(server, 'LOCAL', True)
    monkeypatch.setattr(server, 'admit', lambda ip: None)
    import src.llm.local as local
    monkeypatch.setattr(local, 'complete', lambda q, b: ('Use silent captions.', 5, 4))
    c = TestClient(server.app, base_url='http://127.0.0.1:8000')
    ok = c.post('/assistant', headers={'origin': 'http://127.0.0.1:8000'}, json=dict(message='hi', brief='headset', plan='test'))
    assert ok.status_code == 200
    bad = c.post('/assistant', headers={'origin': 'https://evil.example'}, json=dict(message='hi', brief='headset', plan='test'))
    assert bad.status_code == 403


def test_hydrate_skips_404_playlist(monkeypatch, tmp_path):
    import sys
    import scripts.hydrate_youtube_data as h
    monkeypatch.setattr(h, 'ROOT', tmp_path)
    (tmp_path / 'data').mkdir()
    monkeypatch.setattr(h, 'seeds', lambda *a: ['UC1'])
    monkeypatch.setenv('YOUTUBE_API_KEY', 'mock')
    monkeypatch.setenv('DERIVED_ANALYTICS_AUTHORIZED', 'yes')
    monkeypatch.setattr(sys, 'argv', ['test', '--collect-authorized', '--min-channels', '350'])
    ch = dict(id='UC1', statistics=dict(subscriberCount=12), contentDetails=dict(relatedPlaylists=dict(uploads='UU1')), snippet=dict(title='Demo'))
    resp_ch = Mock(status_code=200, json=lambda: dict(items=[ch]))
    resp_404 = Mock(status_code=404)
    monkeypatch.setattr(h.httpx, 'get', Mock(side_effect=[resp_ch, resp_404]))
    h.main()
    assert (tmp_path / 'private/collection.txt').is_file()


def test_build_report_pdf_gates_and_draft(tmp_path):
    from scripts.export_report_tables import export
    from scripts.build_report_pdf import build_pdf
    a = dict(n=100, mae=.2, usual_mae=.3, ci=[.01, .2], coverage=.8, width=2, baseline_width=3)
    days = {f'2026-11-0{i+1}': {'full': dict(views=40, spend=10, solve_ms=1.2)} for i in range(5)}
    t = {f'2026-11-0{i+1}': dict(active=60, forecast=[], hits=3, momentum_hits=2) for i in range(5)}
    partial = dict(seen=a, dates=days, topics=t)
    export(partial, tmp_path)
    # Final mode must refuse incomplete metrics or missing SHA
    with pytest.raises(ValueError):
        build_pdf(tmp_path / 'metrics.json', tmp_path / 'Final.pdf', draft=False)
    # Draft mode succeeds and writes a valid PDF
    draft_pdf = build_pdf(tmp_path / 'metrics.json', tmp_path / 'Draft.pdf', draft=True)
    assert draft_pdf.is_file() and draft_pdf.read_bytes()[:5] == b'%PDF-'
    # Complete frozen metrics + 40-char SHA passes final mode
    complete = dict(
        seen=a, unseen=a, cold3=a,
        llm={'model': 'gemini-2.5-flash', 'seen': dict(n=100, model_mae=.2, llm_mae=.4, ci=[.1, .3]), 'unseen': dict(n=100, model_mae=.25, llm_mae=.45, ci=[.1, .3])},
        audit_draws=dict(auditor=[7, 2, 2, 3], jump=[2, 1, 1, 0], draws=[0]*20),
        topics=t, dates=days, poison=days,
        telemetry=[dict(latency_ms=90, cost_usd=.001, cost_inr=.086)],
    )
    export(complete, tmp_path)
    final_pdf = build_pdf(tmp_path / 'metrics.json', tmp_path / 'Report.pdf', draft=False, commit='a'*40, team='Demo Team')
    assert final_pdf.is_file() and final_pdf.read_bytes()[:5] == b'%PDF-'


