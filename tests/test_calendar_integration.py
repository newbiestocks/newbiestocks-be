"""Opt-in date-only calendar migration/ingestion check on disposable PostgreSQL."""
import os
import sys
import subprocess
from datetime import date, datetime
import pytest
from sqlalchemy import create_engine,text
from sqlalchemy.engine import make_url


def test_calendar_dates_upsert_cooldown_range_and_safe_downgrade(monkeypatch):
    value=os.environ.get('CALENDAR_INTEGRATION_DATABASE_URL')
    if not value:pytest.skip('Disposable calendar database not provided')
    url=make_url(value)
    assert url.database.startswith('codex_calendar_') and url.database.endswith('_test')
    engine=create_engine(url)
    def migrate(direction,revision):
        subprocess.run([sys.executable,'-m','alembic',direction,revision],check=True,capture_output=True)
    try:
        with engine.begin() as c:
            c.execute(text("INSERT INTO calendar_event(title,region,scheduled_at,importance,source,source_url) VALUES ('Known hour','Indonesia','2026-12-15T10:00:00+07:00','medium','test','https://example.invalid/timed')"))
        migrate('upgrade','043_calendar_automatic')
        from app.modules.calendar import ingestion,repository
        monkeypatch.setattr(ingestion,'get_engine',lambda:engine)
        monkeypatch.setattr(repository,'get_engine',lambda:engine)
        events=[{'title':f'RDG Test (hari {i+1})','region':'Indonesia','scheduled_at':None,'scheduled_date':date(2026,12,15+i),'source':'bi.calendar.rdg','source_url':ingestion.URL} for i in range(2)]
        monkeypatch.setattr(ingestion,'fetch_bi_calendar',lambda:events)
        result=ingestion.sync_calendar('test')
        assert result['inserted']==2 and result['updated']==0
        with pytest.raises(Exception) as error:ingestion.sync_calendar('test')
        assert error.value.status_code==429
        rows=repository.list_events(datetime.fromisoformat('2026-12-15T00:00:00+07:00'),datetime.fromisoformat('2026-12-16T00:00:00+07:00'),100,0)
        assert len(rows)==2
        assert {r['time_precision'] for r in rows}=={'date','datetime'}
        assert [r for r in rows if r['time_precision']=='date'][0]['scheduled_at'] is None
        with engine.begin() as c:c.execute(text("UPDATE provider_sync SET last_attempt=now()-interval '2 hours' WHERE provider='calendar.bi.rdg'"))
        result=ingestion.sync_calendar('test')
        assert result['inserted']==0 and result['updated']==2
        events[0]['scheduled_date']=date(2026,12,14)
        with engine.begin() as c:c.execute(text("UPDATE provider_sync SET last_attempt=now()-interval '2 hours' WHERE provider='calendar.bi.rdg'"))
        ingestion.sync_calendar('test')
        with engine.connect() as c:
            assert c.execute(text('SELECT count(*) FROM calendar_event')).scalar_one()==3
            assert c.execute(text("SELECT scheduled_date FROM calendar_event WHERE title='RDG Test (hari 1)'")).scalar_one()==date(2026,12,14)
        with pytest.raises(subprocess.CalledProcessError):migrate('downgrade','042_news_relevance')
        with engine.connect() as c:assert c.execute(text('SELECT count(*) FROM calendar_event')).scalar_one()==3
        # Only synthetic date-only fixtures are removed to permit a lossless rollback.
        with engine.begin() as c:c.execute(text('DELETE FROM calendar_event WHERE scheduled_at IS NULL'))
        migrate('downgrade','042_news_relevance')
        migrate('upgrade','043_calendar_automatic')
        with engine.connect() as c:
            assert c.execute(text('SELECT count(*) FROM calendar_event')).scalar_one()==1
            assert c.execute(text("SELECT scheduled_at AT TIME ZONE 'Asia/Jakarta' FROM calendar_event")).scalar_one().hour==10
    finally:engine.dispose()
