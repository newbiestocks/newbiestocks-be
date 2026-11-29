"""Current analysis may use imported history; historical snapshots must not look ahead."""
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from app.modules.market import intelligence


def test_current_analysis_uses_full_import_but_historical_cutoff_stays_protected(monkeypatch):
    now = datetime.now(intelligence.WIB)
    today = now.date()
    latest_date = today - timedelta(days=2)
    imported = datetime.combine(today - timedelta(days=1), datetime.min.time(), tzinfo=intelligence.WIB)
    rows = [{"symbol": "TEST", "source": "bei.public.eod", "market_date": latest_date - timedelta(days=i),
             "close_price": Decimal(500-i), "high_price": Decimal(505-i), "low_price": Decimal(495-i),
             "volume": Decimal(1000+i), "source_timestamp": None, "fetched_at": imported} for i in range(218)]
    def read(symbol, source, **kwargs):
        return rows if kwargs['available_by'] >= imported.astimezone(timezone.utc) else []
    monkeypatch.setattr(intelligence, '_signal_closes', read)
    monkeypatch.setattr(intelligence.repository, 'available_sources', lambda _: [])
    monkeypatch.setattr(intelligence.service, 'fundamental_score', lambda *args: {'scores': []})
    current = intelligence.evaluate_symbol('TEST', 'bei.public.eod', today)
    historical = intelligence.evaluate_symbol('TEST', 'bei.public.eod', latest_date)
    assert current['signal'] in ('BUY', 'HOLD', 'SELL')
    assert current['signal_date'] == today
    assert current['market_date'] == latest_date
    assert historical['signal'] == 'NO SIGNAL'


def test_publisher_cli_defaults_to_bei_without_changing_explicit_source(monkeypatch):
    from scripts.market import publish_market_intelligence as cli
    calls = []
    monkeypatch.setattr(cli, 'publish_daily', lambda **kwargs: calls.append(kwargs) or [])
    cli.run_once()
    assert calls[-1]['sources'] == ['bei.public.eod']
    cli.run_once(sources=['explicit-source'])
    assert calls[-1]['sources'] == ['explicit-source']
