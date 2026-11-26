"""Uji impor historis dan perlindungan endpoint pada database test."""
import os
import secrets
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

@pytest.mark.skipif(os.environ.get('APP_ENV') != 'test', reason='Memerlukan database test khusus')
def test_import_and_market_permissions(tmp_path):
    from app.core.security import hash_token
    from app.db.connection import get_engine
    from app.main import app
    from app.modules.auth import repository
    suffix = secrets.token_hex(5)
    email = f'market-{suffix}@example.invalid'
    source = f'test-{suffix}'
    token = secrets.token_urlsafe(32)
    csv_path = tmp_path / 'market.csv'
    csv_path.write_text('symbol,market_date,close_price,source,source_timestamp\nBBCA,2025-01-02,9125.50,' + source + ',2025-01-02T16:00:00+07:00\n', encoding='utf-8')
    env = {**os.environ, 'APP_ENV': 'test'}
    engine = get_engine()
    try:
        command = [sys.executable, '-m', 'scripts.market.import_market', str(csv_path)]
        first = subprocess.run(command, cwd=Path(__file__).resolve().parents[1], env=env, capture_output=True, text=True, check=True)
        assert '1 baris ditambahkan' in first.stdout
        second = subprocess.run(command, cwd=Path(__file__).resolve().parents[1], env=env, capture_output=True, text=True, check=True)
        assert '1 duplikat dilewati' in second.stdout
        more_rows = ''.join(f'BBCA,2025-01-0{day},9125.50,{source},2025-01-0{day}T16:00:00+07:00\n' for day in range(3, 7))
        csv_path.write_text('symbol,market_date,close_price,source,source_timestamp\n' + more_rows, encoding='utf-8')
        subprocess.run(command, cwd=Path(__file__).resolve().parents[1], env=env, capture_output=True, text=True, check=True)
        repository.create_user(email, 'test-only')
        user = repository.find_user(email)
        repository.create_session(hash_token(token), user['id'], datetime.now(timezone.utc) + timedelta(hours=1))
        with TestClient(app) as client:
            assert client.get('/api/v1/market/overview').status_code == 401
            client.cookies.set('newbiestock_session', token)
            response = client.get('/api/v1/market/overview?limit=100')
            assert response.status_code == 200
            row = next(item for item in response.json()['data'] if item['source'] == source)
            assert row['close_price'] == '9125.500000'
            assert row['data_status'] == 'historical'
            assert 'BBCA' in client.get('/api/v1/stocks?limit=100').json()['data']
            history = client.get('/api/v1/stocks/BBCA/prices', params={'start': '2025-01-01', 'end': '2025-01-03', 'source': source})
            assert history.status_code == 200 and len(history.json()['data']) == 2
            indicator = client.get('/api/v1/stocks/BBCA/indicators', params={'source': source})
            assert indicator.status_code == 200
            assert indicator.json()['data']['averages'] == {'sma_5': '9125.500000', 'sma_20': None, 'sma_50': None, 'sma_200': None}
            market_regime = client.get('/api/v1/market-intelligence/market-regime')
            assert market_regime.status_code == 200
            assert {'regime', 'advancers', 'decliners', 'sectors'} <= market_regime.json()['data'].keys()
            quota = client.get('/api/v1/market/provider-quota')
            assert quota.status_code == 200
            assert {'used', 'limit', 'remaining', 'provider_reported_usage'} <= quota.json()['data'].keys()
            assert quota.json()['data']['provider_reported_usage'] is False
            coverage = client.get('/api/v1/market-intelligence/coverage')
            assert coverage.status_code == 200
            assert {'universe_total', 'price_covered_symbols', 'fresh_price_symbols', 'sources'} <= coverage.json()['data'].keys()
            data_status = client.get('/api/v1/system/data-status')
            assert data_status.status_code == 200
            assert 'providers' in data_status.json()['data']
            assert client.get('/api/v1/stocks/BBCA/prices', params={'start': '2025-01-04', 'end': '2025-01-03'}).status_code == 422
            assert client.get('/api/v1/stocks/BBCA/prices', params={'source': source, 'end': '2025-01-01'}).json()['data'] == []
            with engine.begin() as connection:
                connection.execute(text('DELETE FROM cfg_user_role WHERE user_id=:id'), {'id': user['id']})
            assert client.get('/api/v1/market/overview').status_code == 403
            assert client.get('/api/v1/stocks/BBCA/prices').status_code == 403
            assert client.get('/api/v1/market/provider-quota').status_code == 403
            assert client.get('/api/v1/market-intelligence/coverage').status_code == 403
            assert client.get('/api/v1/market-intelligence/market-regime').status_code == 403
            assert client.get('/api/v1/system/data-status').status_code == 403
    finally:
        with engine.begin() as connection:
            connection.execute(text('DELETE FROM market_close WHERE source=:source'), {'source': source})
            connection.execute(text('DELETE FROM mst_user WHERE email=:email'), {'email': email})


def test_indicators_flat_and_insufficient(monkeypatch):
    from datetime import datetime, timezone, date
    from decimal import Decimal
    from app.modules.market import repository, service
    now = datetime.now(timezone.utc)
    row = {'market_date': date(2025, 1, 1), 'close_price': Decimal('100.00'), 'source_timestamp': now, 'fetched_at': now}
    monkeypatch.setattr(repository, 'recent_closes', lambda symbol, source: [row] * 250)
    data = service.technical_indicators('BBCA', 'test')
    assert data['averages']['sma_200'] == '100.000000'
    assert data['ema']['ema_50'] == '100.000000'
    assert data['rsi_14'] == '50.000000'
    assert data['macd'] == {'line': '0.000000', 'signal': '0.000000', 'histogram': '0.000000'}
    monkeypatch.setattr(repository, 'recent_closes', lambda symbol, source: [row] * 5)
    data = service.technical_indicators('BBCA', 'test')
    assert data['rsi_14'] is None and data['macd']['line'] is None

@pytest.mark.skipif(os.environ.get('APP_ENV') != 'test', reason='Memerlukan database test khusus')
def test_screener_filters_without_fabricating_missing_indicators():
    from datetime import date, datetime, timedelta, timezone
    from app.core.security import hash_token
    from app.db.connection import get_engine
    from app.main import app
    from app.modules.auth import repository
    engine = get_engine()
    suffix = secrets.token_hex(8)
    email, source, token = f'screen-{suffix}@example.invalid', f'screen-{suffix}', secrets.token_urlsafe(32)
    headers = {'Origin':'http://localhost:5173'}
    try:
        repository.create_user(email, 'test-only')
        user = repository.find_user(email)
        repository.create_session(hash_token(token), user['id'], datetime.now(timezone.utc) + timedelta(hours=1))
        with engine.begin() as conn:
            for index in range(21):
                day = date(2025,1,1) + timedelta(days=index)
                conn.execute(text("INSERT INTO market_close(symbol,market_date,close_price,source,source_timestamp) VALUES ('BBCA',:day,:price,:source,now())"), {'day':day,'price':100+index,'source':source})
                if index < 5:
                    conn.execute(text("INSERT INTO market_close(symbol,market_date,close_price,source,source_timestamp) VALUES ('BBRI',:day,:price,:source,now())"), {'day':day,'price':100+index,'source':source})
        from app.modules.market.repository import refresh_indicator_snapshot
        with engine.begin() as conn:
            refresh_indicator_snapshot(conn, 'BBCA', source)
            refresh_indicator_snapshot(conn, 'BBRI', source)
        payload = {'source':source,'strategy':'custom','custom':{'min_rsi':'90','max_rsi':'100'}}
        with TestClient(app) as client:
            assert client.post('/api/v1/screener/run', headers=headers, json=payload).status_code == 401
            client.cookies.set('newbiestock_session', token)
            assert client.post('/api/v1/screener/run', json=payload).status_code == 403
            response = client.post('/api/v1/screener/run', headers=headers, json=payload)
            assert response.status_code == 200
            data = response.json()
            assert [item['symbol'] for item in data['data']] == ['BBCA']
            assert data['meta']['processed'] == 2 and data['data'][0]['rsi_14'] == '100.000000'
            assert client.post('/api/v1/screener/run', headers=headers, json={**payload,'custom':{'min_rsi':'99','max_rsi':'10'}}).status_code == 422
            with engine.begin() as conn:
                conn.execute(text('DELETE FROM cfg_user_role WHERE user_id=:id'), {'id':user['id']})
            assert client.post('/api/v1/screener/run', headers=headers, json=payload).status_code == 403
    finally:
        with engine.begin() as conn:
            conn.execute(text('DELETE FROM market_indicator WHERE source=:source'), {'source':source})
            conn.execute(text('DELETE FROM market_close WHERE source=:source'), {'source':source})
            conn.execute(text('DELETE FROM mst_user WHERE email=:email'), {'email':email})

def test_read_official_issuer_csv_imports_all_available_master_fields(tmp_path):
    from datetime import date
    from scripts.market.sync_free_universe import read_issuers

    csv_path = tmp_path / "idx-universe.csv"
    csv_path.write_text(
        "Kode,Nama Perusahaan,Tanggal Pencatatan,Saham,Papan Pencatatan\n"
        "BBCA,Bank Central Asia Tbk,31 Mei 2000,24.655.010.000,Utama\n"
        "BBRI,Bank Rakyat Indonesia Tbk,10 Nov 2003,151.559.999.999,Utama\n"
        "BBCA,,,,\n",
        encoding="utf-8",
    )
    issuers = read_issuers(csv_path)
    assert issuers == [
        {"symbol": "BBCA", "issuer_name": "Bank Central Asia Tbk", "listing_board": "Utama", "listing_date": date(2000, 5, 31), "listed_shares": 24655010000},
        {"symbol": "BBRI", "issuer_name": "Bank Rakyat Indonesia Tbk", "listing_board": "Utama", "listing_date": date(2003, 11, 10), "listed_shares": 151559999999},
    ]


def test_technical_heuristic_does_not_publish_uncalibrated_confidence(monkeypatch):
    from datetime import date, datetime, timezone
    from decimal import Decimal
    from zoneinfo import ZoneInfo
    from app.modules.market import intelligence, repository, service

    market_date = datetime.now(ZoneInfo("Asia/Jakarta")).date()
    rows = [{
        "symbol": "BBCA",
        "source": "test-source",
        "market_date": market_date,
        "close_price": Decimal("120"),
        "source_timestamp": datetime.now(timezone.utc),
    } for _ in range(60)]
    snapshot = {
        "close_price": Decimal("120"),
        "sma_20": Decimal("110"),
        "sma_50": Decimal("100"),
        "rsi_14": Decimal("60"),
        "macd_histogram": Decimal("1"),
        "volume_ratio_20": Decimal("1.3"),
        "previous_20_high": Decimal("115"),
    }
    requested_price_dates = []
    requested_price_cutoffs = []
    requested_fundamental_dates = []
    def fake_recent_closes(symbol, source, limit=250, as_of=None, available_by=None):
        requested_price_dates.append(as_of)
        requested_price_cutoffs.append(available_by)
        return rows
    monkeypatch.setattr(repository, "recent_closes", fake_recent_closes)
    monkeypatch.setattr(repository, "available_sources", lambda category: [])
    monkeypatch.setattr(service, "calculate_indicator_snapshot", lambda data: snapshot)
    monkeypatch.setattr(service, "fundamental_score", lambda symbol, source, as_of: requested_fundamental_dates.append(as_of) or {"scores": []})

    result = intelligence.evaluate_symbol("BBCA", "test-source", market_date)
    assert result["signal"] == "BUY"
    assert result["score"] == Decimal("100.00")
    assert result["confidence"] is None
    assert requested_price_dates == [market_date]
    assert requested_price_cutoffs[0].astimezone(ZoneInfo("Asia/Jakarta")).date() == market_date
    assert requested_fundamental_dates[0] == requested_price_cutoffs[0]
    assert any("bukan probabilitas" in note for note in result["risk_notes"])

def test_direct_yahoo_sync_requires_explicit_research_opt_in(monkeypatch):
    from scripts.market.sync_market import main

    monkeypatch.setattr(sys, "argv", ["sync_market.py", "BBCA", "--source", "yahoo.finance"])
    with pytest.raises(SystemExit) as exc:
        main()
    assert exc.value.code == 2


def test_incremental_sync_start_rechecks_recent_days_without_restarting_full_history():
    from datetime import date
    from scripts.market.sync_market import incremental_start

    latest = date(2026, 11, 25)
    assert incremental_start(None, 3) is None
    assert incremental_start(latest, 3) == date(2026, 11, 23)
    assert incremental_start(latest, 1) == latest
    assert incremental_start(latest, 0) == date(2026, 11, 26)


def test_api_co_id_daily_payload_rejects_malformed_envelopes_and_rows():
    from app.modules.market.providers.api_co_id import ApiCoIdError, parse_daily_payload

    rows, cursor, as_of = parse_daily_payload({
        "is_success": True,
        "data": {"data": [{"date": "2026-11-25", "close": 100}], "meta": {"cursor": "next", "as_of": "2026-11-25T17:00:00+07:00"}},
    })
    assert len(rows) == 1 and cursor == "next" and as_of.startswith("2026-11-25")
    for payload in (
        {"is_success": True, "data": []},
        {"is_success": True, "data": {"data": ["not-an-object"]}},
        {"is_success": True, "data": {"data": [], "meta": []}},
    ):
        with pytest.raises(ApiCoIdError):
            parse_daily_payload(payload)


def test_nightly_collector_wires_selected_api_symbols_incrementally(monkeypatch):
    from types import SimpleNamespace
    from scripts.market import run_market_intelligence_nightly as nightly

    commands = []
    monkeypatch.setattr(nightly, "run_command", lambda command, label: commands.append((command, label)) or True)
    args = SimpleNamespace(
        universe_csv=__import__("pathlib").Path("universe.csv"), source_url=None,
        allow_unofficial_yahoo=False, api_symbol=["BBCA", "BBRI"], api_max_pages=1,
        gdelt_query="", feed=[],
    )
    assert nightly.collect_sources(args) is True
    api_command = next(command for command, label in commands if "Api.co.id Daily" in label)
    assert api_command[api_command.index("scripts.market.sync_market") + 1:][:2] == ["BBCA", "BBRI"]
    assert "--incremental" in api_command and "--max-pages" in api_command

def test_market_regime_uses_breadth_and_reports_insufficient_coverage():
    from datetime import date
    from decimal import Decimal
    from app.modules.market.intelligence import summarize_market_regime

    rows = []
    for index in range(40):
        rows.append({
            "symbol": f"STK{index:02d}",
            "close_price": Decimal("110") if index < 30 else Decimal("90"),
            "previous_close": Decimal("100") if index < 30 else Decimal("100"),
            "sma_20": Decimal("100"),
            "sma_50": Decimal("95"),
            "sector_code": "F" if index < 20 else "I",
            "sector_name": "Financials" if index < 20 else "Industrials",
        })
    result = summarize_market_regime(rows, 100, date(2026, 11, 26), "api.co.id")
    assert result["regime"] == "BULLISH"
    assert result["price_covered_symbols"] == 40
    assert result["coverage_pct"] == "40.00"
    assert result["advancers"] == 30 and result["decliners"] == 10
    assert result["above_sma20_pct"] == "75.00"
    assert len(result["sectors"]) == 2

    insufficient = summarize_market_regime(rows[:20], 100, date(2026, 11, 26), "api.co.id")
    assert insufficient["regime"] == "INSUFFICIENT_DATA"
    sparse_sma = [dict(row, sma_20=None) for row in rows[:30]] + rows[30:]
    assert summarize_market_regime(sparse_sma, 100, date(2026, 11, 26), "api.co.id")["regime"] == "INSUFFICIENT_DATA"


def test_market_signal_cutoff_uses_publication_time_and_never_future_data():
    from datetime import date, datetime
    from zoneinfo import ZoneInfo
    from app.modules.market.intelligence import signal_point_in_time_cutoff

    wib = ZoneInfo("Asia/Jakarta")
    prior_day = signal_point_in_time_cutoff(
        date(2026, 11, 25), datetime(2026, 11, 26, 10, 0, tzinfo=wib)
    )
    assert prior_day.astimezone(wib).strftime("%Y-%m-%d %H:%M") == "2026-11-25 20:45"

    same_day_before_publish = signal_point_in_time_cutoff(
        date(2026, 11, 26), datetime(2026, 11, 26, 20, 30, tzinfo=wib)
    )
    assert same_day_before_publish.astimezone(wib).strftime("%Y-%m-%d %H:%M") == "2026-11-26 20:30"

    same_day_after_publish = signal_point_in_time_cutoff(
        date(2026, 11, 26), datetime(2026, 11, 26, 21, 0, tzinfo=wib)
    )
    assert same_day_after_publish.astimezone(wib).strftime("%Y-%m-%d %H:%M") == "2026-11-26 20:45"


def test_market_news_score_blend_uses_ten_percent_and_does_not_impute_missing_news():
    from decimal import Decimal
    from app.modules.market.intelligence import blend_news_score

    unchanged, component = blend_news_score(Decimal("80"), None)
    assert unchanged == Decimal("80") and component is None

    positive, positive_component = blend_news_score(
        Decimal("80"), {"article_count": 2, "sentiment_score": 1.0}
    )
    assert positive == Decimal("82.00") and positive_component == Decimal("100.0")

    negative, negative_component = blend_news_score(
        Decimal("80"), {"article_count": 2, "sentiment_score": -1.0}
    )
    assert negative == Decimal("72.00") and negative_component == Decimal("0.0")

    neutral, _ = blend_news_score(
        Decimal("80"), {"article_count": 1, "sentiment_score": 0.0}
    )
    assert neutral == Decimal("77.00")


def test_atr_trading_plan_returns_consistent_risk_and_reward_levels():
    from datetime import date
    from decimal import Decimal
    from app.modules.market.risk_management import calculate_atr, calculate_trading_plan

    rows = []
    for index in range(15):
        rows.append({
            "market_date": date(2026, 11, 26 - index),
            "high_price": Decimal("105"),
            "low_price": Decimal("95"),
            "close_price": Decimal("100"),
        })
    atr = calculate_atr(rows)
    assert atr == Decimal("10")
    plan = calculate_trading_plan(rows, "100", "125")
    assert plan["stop_loss"] == Decimal("80.00")
    assert plan["take_profit"]["tp_1"] == Decimal("130.00")
    assert plan["take_profit"]["tp_2"] == Decimal("140.00")
    assert plan["take_profit"]["tp_3"] == Decimal("160.00")
    assert plan["trailing_stop"]["current"] == Decimal("105.00")
    assert plan["trailing_stop"]["activation_price"] == Decimal("120.00")
    before_activation = calculate_trading_plan(rows, "100", "115")
    assert before_activation["trailing_stop"]["current"] == Decimal("80.00")
    assert "until activation" in before_activation["trailing_stop"]["formula"]


def test_atr_trading_plan_rejects_invalid_entry_and_insufficient_history():
    from app.modules.market.risk_management import calculate_trading_plan

    assert calculate_trading_plan([], "100") is None
    with pytest.raises(ValueError):
        calculate_trading_plan([], "0")

def test_atr_rejects_inconsistent_ohlc_and_peak_below_entry():
    from decimal import Decimal
    from app.modules.market.risk_management import calculate_trading_plan

    rows = [
        {"high_price": Decimal("105"), "low_price": Decimal("95"), "close_price": Decimal("100")}
        for _ in range(15)
    ]
    invalid_rows = [dict(row) for row in rows]
    invalid_rows[0]["high_price"] = Decimal("90")
    with pytest.raises(ValueError):
        calculate_trading_plan(invalid_rows, "100")
    # The oldest candle is also validated (it supplies the first previous close).
    invalid_oldest = [dict(row) for row in rows]
    invalid_oldest[-1]["low_price"] = Decimal("110")
    with pytest.raises(ValueError):
        calculate_trading_plan(invalid_oldest, "100")
    missing_low = [dict(row) for row in rows]
    del missing_low[-1]["low_price"]
    with pytest.raises(ValueError):
        calculate_trading_plan(missing_low, "100")
    with pytest.raises(ValueError):
        calculate_trading_plan(rows, "100", "99")



def test_api_co_id_quota_reservation_blocks_outbound_request_when_budget_unavailable(monkeypatch):
    from types import SimpleNamespace
    from app.modules.market import quota
    from app.modules.market.providers import api_co_id

    class FakeClient:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def get(self, *args, **kwargs):
            raise AssertionError("HTTP request must not be sent when quota reservation fails")

    monkeypatch.setattr(api_co_id, "get_settings", lambda: SimpleNamespace(
        idx_api_key="test-key", idx_api_base_url="https://example.invalid"
    ))
    monkeypatch.setattr(api_co_id.httpx, "Client", lambda **kwargs: FakeClient())

    def reject_reservation():
        raise quota.ApiCoIdQuotaExceeded("quota exhausted")

    monkeypatch.setattr(api_co_id, "reserve_api_co_id_hit", reject_reservation)
    with pytest.raises(api_co_id.ApiCoIdError, match="Kuota Api.co.id tidak tersedia"):
        api_co_id.fetch_daily("BBCA", max_pages=1)


def test_api_co_id_quota_month_uses_calendar_month_boundary():
    from datetime import date
    from app.modules.market.quota import current_usage_month

    assert current_usage_month(date(2026, 11, 26)) == date(2026, 11, 1)
    assert current_usage_month(date(2026, 12, 1)) == date(2026, 12, 1)


def test_market_sync_checkpoint_matches_all_resume_options():
    from datetime import date
    from scripts.market.sync_market import checkpoint_matches

    explicit = {
        "incremental_mode": False,
        "request_start": date(2026, 11, 1),
        "request_end": date(2026, 11, 25),
        "explicit_start_mode": True,
        "recheck_days": None,
    }
    assert checkpoint_matches(explicit, False, date(2026, 11, 1), date(2026, 11, 25), 3)
    assert not checkpoint_matches(explicit, False, None, date(2026, 11, 25), 3)
    assert not checkpoint_matches(explicit, False, date(2026, 11, 2), date(2026, 11, 25), 3)
    assert not checkpoint_matches(explicit, False, date(2026, 11, 1), date(2026, 11, 24), 3)

    incremental = {
        "incremental_mode": True,
        "request_start": date(2026, 11, 23),
        "request_end": date(2026, 11, 25),
        "explicit_start_mode": False,
        "recheck_days": 3,
    }
    assert checkpoint_matches(incremental, True, None, date(2026, 11, 25), 3)
    assert not checkpoint_matches(incremental, True, None, date(2026, 11, 25), 5)
    assert not checkpoint_matches(incremental, True, None, date(2026, 11, 26), 3)
    assert not checkpoint_matches(incremental, False, None, date(2026, 11, 25), 3)


def test_api_co_id_daily_pagination_resumes_from_saved_cursor(monkeypatch):
    from types import SimpleNamespace
    from app.modules.market.providers import api_co_id

    requested = []

    class FakeResponse:
        status_code = 200

        def raise_for_status(self):
            return None

        def json(self):
            return {
                "is_success": True,
                "data": {"data": [], "meta": {"cursor": "cursor-page-3"}},
            }

    class FakeClient:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def get(self, url, headers=None, params=None):
            requested.append(dict(params))
            return FakeResponse()

    monkeypatch.setattr(api_co_id, "get_settings", lambda: SimpleNamespace(
        idx_api_key="test-key", idx_api_base_url="https://example.invalid"
    ))
    monkeypatch.setattr(api_co_id.httpx, "Client", lambda **kwargs: FakeClient())
    rows, pages, next_cursor, source_as_of = api_co_id.fetch_daily(
        "BBCA", max_pages=1, cursor="cursor-page-2", before_request=lambda: None
    )

    assert rows == []
    assert pages == 1
    assert next_cursor == "cursor-page-3"
    assert source_as_of is None
    assert requested[0]["cursor"] == "cursor-page-2"
