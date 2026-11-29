from scripts.news import news_worker, sync_news
import httpx
import pytest


def test_primary_rss_survives_other_source_failures(monkeypatch):
    called = []
    def feed(url):
        called.append(url)
        if url == 'bad':
            raise ValueError('offline')
        return 2, 3, 'rss.test'
    monkeypatch.setattr(news_worker, 'sync_feed', feed)
    monkeypatch.setattr(news_worker, 'sync_once', lambda q: (_ for _ in ()).throw(sync_news.SyncError('limited')))
    succeeded, message = news_worker.collect(['bad','good'], 'Indonesia stocks')
    assert succeeded == 1 and called == ['bad','good']
    assert 'rss.test: 2 baru/3 valid' in message and 'limited' in message


def test_rss_only_does_not_call_gdelt(monkeypatch):
    monkeypatch.setattr(news_worker, 'sync_feed', lambda url: (0, 4, 'rss.test'))
    monkeypatch.setattr(news_worker, 'sync_once', lambda q: pytest.fail('GDELT must not be called'))
    assert news_worker.collect(['good'])[0] == 1
    assert news_worker.collect([])[0] == 0


def test_gdelt_429_marks_failure_without_storing(monkeypatch):
    called = []
    monkeypatch.setattr(sync_news.repository, 'claim_sync', lambda: True)
    monkeypatch.setattr(sync_news.repository, 'mark_failure', lambda: called.append('failed'))
    monkeypatch.setattr(sync_news.repository, 'store_articles', lambda rows: pytest.fail('must preserve existing rows'))
    def limited(query):
        response = httpx.Response(429, request=httpx.Request('GET','https://api.gdeltproject.org/'))
        response.raise_for_status()
    monkeypatch.setattr(sync_news.gdelt, 'fetch_articles', limited)
    with pytest.raises(sync_news.SyncError, match='HTTP 429'):
        sync_news.sync_once('Indonesia stocks')
    assert called == ['failed']
