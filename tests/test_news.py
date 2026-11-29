"""Uji adapter GDELT dan akses berita tanpa jaringan eksternal."""
import os
import secrets
from datetime import datetime, timedelta, timezone
import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text


def test_gdelt_adapter_validates_provider_response():
    from app.modules.news import gdelt
    def handle(request):
        assert request.url.host == 'api.gdeltproject.org'
        assert request.url.params['mode'] == 'ArtList'
        return httpx.Response(200, json={'articles': [
            {'url':'https://example.invalid/news', 'title':'  Judul   contoh ', 'seendate':'20250102T090000Z', 'language':'Indonesian', 'sourcecountry':'Indonesia'},
            {'url':'javascript:alert(1)', 'title':'Tidak aman', 'seendate':'20250102T090000Z'},
            {'url':'https://example.invalid/bad', 'title':'Tanggal salah', 'seendate':'invalid'}]})
    items = gdelt.fetch_articles('Indonesia saham', transport=httpx.MockTransport(handle))
    assert len(items) == 1
    assert items[0]['title'] == 'Judul contoh' and items[0]['publisher'] == 'example.invalid'
    assert items[0]['source_seen_at'].tzinfo is not None
    with pytest.raises(ValueError): gdelt.parse_articles({'error': 'provider tidak tersedia'})

@pytest.mark.skipif(os.environ.get('APP_ENV') != 'test', reason='Memerlukan database test khusus')
def test_news_requires_permission_and_reads_cache(monkeypatch):
    from app.core.security import hash_token
    from app.db.connection import get_engine
    from app.main import app
    from app.modules.auth import repository
    from app.modules.news import gdelt
    engine = get_engine()
    suffix = secrets.token_hex(8)
    email = f'news-{suffix}@example.invalid'
    url = f'https://example.invalid/{suffix}'
    token = secrets.token_urlsafe(32)
    try:
        repository.create_user(email, 'test-only')
        user = repository.find_user(email)
        repository.create_session(hash_token(token), user['id'], datetime.now(timezone.utc) + timedelta(hours=1))
        with engine.begin() as connection:
            connection.execute(text("INSERT INTO news_article(url,title,publisher,language,source_country,provider,source_seen_at) VALUES (:url,'Contoh','example.invalid','','','gdelt',now())"), {'url': url})
        monkeypatch.setattr(gdelt, 'fetch_articles', lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError('request provider tidak boleh dipanggil')))
        with TestClient(app) as client:
            assert client.get('/api/v1/news').status_code == 401
            client.cookies.set('newbiestock_session', token)
            response = client.get('/api/v1/news?limit=100')
            assert response.status_code == 200 and any(row['url'] == url for row in response.json()['data'])
            with engine.begin() as connection:
                connection.execute(text('DELETE FROM cfg_user_role WHERE user_id=:id'), {'id': user['id']})
            assert client.get('/api/v1/news').status_code == 403
    finally:
        with engine.begin() as connection:
            connection.execute(text('DELETE FROM news_article WHERE url=:url'), {'url': url})
            connection.execute(text('DELETE FROM mst_user WHERE email=:email'), {'email': email})

def test_sync_failure_does_not_store_or_clear_existing_data(monkeypatch):
    from scripts.news import sync_news
    called = []
    monkeypatch.setattr(sync_news.repository, 'claim_sync', lambda: True)
    monkeypatch.setattr(sync_news.repository, 'store_articles', lambda rows: called.append('store'))
    monkeypatch.setattr(sync_news.repository, 'mark_failure', lambda: called.append('failure'))
    monkeypatch.setattr(sync_news.gdelt, 'fetch_articles', lambda query: (_ for _ in ()).throw(httpx.ConnectError('offline')))
    with pytest.raises(sync_news.SyncError): sync_news.sync_once('Indonesia saham')
    assert called == ['failure']
    monkeypatch.setattr(sync_news.repository, 'claim_sync', lambda: False)
    with pytest.raises(sync_news.SyncError): sync_news.sync_once('Indonesia saham')
    assert called == ['failure']


def test_news_headline_sentiment_and_issuer_tagging_are_explainable():
    from app.modules.news.intelligence import enrich_headlines
    issuers = [
        {"symbol": "BBCA", "issuer_name": "Bank Central Asia Tbk", "sector_code": "F", "sector_name": "Financials"},
        {"symbol": "BBRI", "issuer_name": "Bank Rakyat Indonesia Tbk", "sector_code": "F", "sector_name": "Financials"},
    ]
    result = enrich_headlines([
        {"title": "BBCA mencatat laba dan dividen, saham menguat"},
        {"title": "BBRI terkena denda dan merugi"},
        {"title": "IHSG bergerak dalam perdagangan hari ini"},
    ], issuers)
    assert result[0]["sentiment"] == "positive"
    assert result[0]["issuer_tags"][0]["symbol"] == "BBCA"
    assert result[0]["issuer_tags"][0]["sector"] == "Financials"
    assert result[1]["sentiment"] == "negative"
    assert result[1]["issuer_tags"][0]["symbol"] == "BBRI"
    assert result[2]["sentiment"] == "neutral" and result[2]["issuer_tags"] == []


def test_news_issuer_ticker_matching_uses_token_boundaries():
    from app.modules.news.intelligence import tag_issuers
    issuers = [{"symbol": "A", "issuer_name": "Alpha Example Corporation"}]
    assert tag_issuers("AA shares rise", issuers) == []

def test_market_news_context_respects_publication_and_fetch_cutoff(monkeypatch):
    from datetime import date, datetime, timezone
    from app.modules.news import repository as news_repository

    cutoff = datetime(2026, 11, 26, 13, 45, tzinfo=timezone.utc)
    calls = []

    class FakeResult:
        def mappings(self):
            return self
        def all(self):
            return []

    class FakeConnection:
        def __enter__(self):
            return self
        def __exit__(self, *args):
            return False
        def execute(self, statement, params):
            calls.append((str(statement), dict(params)))
            return FakeResult()

    class FakeEngine:
        def connect(self):
            return FakeConnection()

    monkeypatch.setattr(news_repository, "get_engine", lambda: FakeEngine())
    def execute_named(connection, name, params, **kwargs):
        import importlib
        sql = importlib.import_module('migrations.versions.042_news_relevance').FORMULAS[name]
        calls.append((sql, params))
        return []
    monkeypatch.setattr(news_repository, 'execute_formula', execute_named)
    result = news_repository.load_market_news_contexts(
        ["BBCA"], date(2026, 11, 26), available_by=cutoff
    )

    assert result == {}
    assert len(calls) == 2
    article_sql, article_params = calls[0]
    assert "source_seen_at <= :cutoff" in article_sql
    assert "fetched_at <= :cutoff" in article_sql
    assert article_params["cutoff"] == cutoff
    issuer_sql, issuer_params = calls[1]
    assert "c.available_at <= :cutoff" in issuer_sql
    assert issuer_params["cutoff"] == cutoff


def test_news_context_aggregates_unique_headlines_per_issuer_and_preserves_missing():
    from app.modules.news.intelligence import aggregate_issuer_sentiment

    articles = [
        {"title": "BBCA laba meningkat", "sentiment": "positive", "sentiment_score": 0.5,
         "issuer_tags": [{"symbol": "BBCA"}]},
        {"title": "  bbca   LABA meningkat ", "sentiment": "positive", "sentiment_score": 0.5,
         "issuer_tags": [{"symbol": "BBCA"}]},
        {"title": "BBCA saham anjlok", "sentiment": "negative", "sentiment_score": -0.5,
         "issuer_tags": [{"symbol": "BBCA"}]},
    ]
    result = aggregate_issuer_sentiment(articles, {"BBCA", "BBRI"})
    assert result["BBCA"]["article_count"] == 2
    assert result["BBCA"]["positive_count"] == 1
    assert result["BBCA"]["negative_count"] == 1
    assert result["BBCA"]["sentiment_score"] == 0
    assert "BBRI" not in result


def test_rss_feed_skips_headlines_without_trustworthy_publication_time():
    from scripts.news.sync_rss import parse_feed, provider_for_feed

    payload = b"""<rss><channel>
      <item><title>Headline with date</title><link>https://news.example.com/story/1</link><pubDate>Wed, 02 Oct 2002 13:00:00 GMT</pubDate></item>
      <item><title>Headline without date</title><link>https://news.example.com/story/2</link></item>
      <item><title>Headline with invalid date</title><link>https://news.example.com/story/3</link><pubDate>not-a-date</pubDate></item>
    </channel></rss>"""
    articles = parse_feed(payload, "rss.test")

    assert len(articles) == 1
    assert articles[0]["title"] == "Headline with date"
    assert articles[0]["source_seen_at"] == datetime(2002, 10, 2, 13, 0, tzinfo=timezone.utc)
    assert parse_feed(b"<rss><channel><item><title>Undated</title><link>https://news.example.com/x</link></item></channel></rss>", "rss.test") == []
    first = provider_for_feed("https://news.example.com/feed.xml")
    second = provider_for_feed("https://market.example.org/rss")
    assert first != second and len(first) <= 40 and len(second) <= 40


def test_rss_sync_feed_updates_per_host_status(monkeypatch):
    from app.modules.news import rss as sync_rss

    recorded = []
    monkeypatch.setattr(sync_rss, "fetch_feed", lambda url: b"<rss/>")
    monkeypatch.setattr(sync_rss, "parse_feed", lambda payload, provider: [{"title": "Headline"}])
    monkeypatch.setattr(sync_rss, "store", lambda provider, articles, success: recorded.append((provider, len(articles), success)) or 1)

    inserted, valid, provider = sync_rss.sync_feed("https://market.example.com/rss")

    assert (inserted, valid) == (1, 1)
    assert provider.startswith("rss.market-example-com.")
    assert recorded == [(provider, 1, True)]


@pytest.mark.parametrize('title,expected', [
    ('Bank Mandiri mencatat laba meningkat', ['BMRI']),
    ('BANK MANDIRI (Persero) Tbk. membagikan dividen', ['BMRI']),
    ('BMRI dan Bank Mandiri masuk indeks', ['BMRI']),
    ('Bank Central Asia dan Bank Rakyat Indonesia membagikan dividen', ['BBCA','BBRI']),
    ('Mandiri Utama Finance memperluas layanan', []),
    ('Warga mandiri mengelola usaha', []),
    ('Bank Mandirian meraih penghargaan', []),
    ('Bank Syariah Mandiri menyalurkan kredit', []),
])
def test_issuer_names_match_without_legal_suffix_but_not_ambiguous_brands(title,expected):
    from app.modules.news.intelligence import enrich_headlines
    issuers=[{'symbol':'BMRI','issuer_name':'Bank Mandiri (Persero) Tbk.'},
             {'symbol':'BBCA','issuer_name':'PT Bank Central Asia Tbk.'},
             {'symbol':'BBRI','issuer_name':'Bank Rakyat Indonesia (Persero) Tbk.'}]
    result=enrich_headlines([{'title':title}],issuers)[0]
    assert [tag['symbol'] for tag in result['issuer_tags']] == expected
    assert result['tagging_method'] == 'issuer_master_explicit_ticker_v3'


@pytest.mark.parametrize('title,expected', [
    ('Video: Harga Minyak Naik Lagi - Harga Batu Bara Tembus USD 150 Per Ton', []),
    ('Harga minyak NAIK lagi', []),
    ('HARGA MINYAK NAIK LAGI', []),
    ('Saham naik lagi setelah inflasi turun', []),
    ('saham NAIK mencatat laba meningkat', ['NAIK']),
    ('Saham (NAIK) mencatat laba meningkat', ['NAIK']),
    ('IDX:NAIK mencatat laba meningkat', ['NAIK']),
    ('$NAIK mencatat laba meningkat', ['NAIK']),
    ('Adiwarna Anugerah Abadi membagikan dividen', ['NAIK']),
    ('Perusahaan memastikan data aman di sini', []),
    ('JAYA meraih penghargaan', []),
    ('BMRI membagikan dividen', ['BMRI']),
    ('bmri membagikan dividen', []),
    ('BMRI DAN NAIK KEMBALI MENGUAT', []),
])
def test_ticker_words_need_explicit_evidence_and_preserve_case(title,expected):
    from app.modules.news.intelligence import tag_issuers
    issuers=[{'symbol':'NAIK','issuer_name':'Adiwarna Anugerah Abadi Tbk.'},
             {'symbol':'BMRI','issuer_name':'Bank Mandiri (Persero) Tbk.'},
             {'symbol':'AMAN','issuer_name':'Makmur Berkah Amanda Tbk.'},
             {'symbol':'SINI','issuer_name':'Singaraja Putra Tbk.'},
             {'symbol':'JAYA','issuer_name':'Armada Berjaya Trans Tbk.'}]
    assert [tag['symbol'] for tag in tag_issuers(title,issuers)] == expected
