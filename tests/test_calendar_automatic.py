import importlib
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from app.main import app
from app.modules.calendar import provider, ingestion
from app.modules.auth import service as auth_service, repository as auth_repository
from app.db.formula import validate_sql


def html_fixture():
    rows=['<tr><th>No</th><th>Bulan</th><th>Waktu</th></tr>']
    for name,month in provider.MONTHS.items():
        rows.append(f'<tr><td>{month}</td><td>{name.title()}*</td><td>Selasa-Rabu, 15-16 {name.title()} 2026</td></tr>')
    return '<table>'+''.join(rows)+'</table>'


def test_official_table_dates_are_parsed_without_inventing_hours():
    rows=provider.parse_bi_calendar(html_fixture())
    assert len(rows)==24
    assert all(row['scheduled_at'] is None for row in rows)
    assert str(rows[-1]['scheduled_date'])=='2026-12-16'
    assert len({row['title'] for row in rows})==24


@pytest.mark.parametrize('kind',['incomplete','malformed','ambiguous'])
def test_changed_or_partial_calendar_fails_closed(kind):
    html=html_fixture()
    if kind=='incomplete':html=html.replace('<td>Desember*</td>','<td>Unknown</td>')
    elif kind=='malformed':html=html.replace('15-16 Februari 2026','30-31 Februari 2026')
    else:html+=html
    with pytest.raises(ValueError):provider.parse_bi_calendar(html)


def test_calendar_formula_preserves_date_and_datetime_filters():
    sql=importlib.import_module('migrations.versions.043_calendar_automatic').CALENDAR_SQL
    validate_sql(sql,'calendar.events')
    assert 'scheduled_at IS NULL' in sql
    assert "INTERVAL '1 microsecond'" in sql


def test_sync_endpoint_requires_origin_market_and_admin_permission(monkeypatch):
    calls=[]
    monkeypatch.setattr(ingestion,'sync_calendar',lambda actor:calls.append(actor) or {})
    monkeypatch.setattr(auth_service,'current_user',lambda token:None)
    client=TestClient(app);headers={'Origin':'http://localhost:5173'}
    assert client.post('/api/v1/calendar/sync').status_code==403
    assert client.post('/api/v1/calendar/sync',headers=headers).status_code==401
    monkeypatch.setattr(auth_service,'current_user',lambda token:{'id':8})
    for permissions in [['market.view'],['role.manage']]:
        monkeypatch.setattr(auth_repository,'account_permissions',lambda uid:([],permissions))
        assert client.post('/api/v1/calendar/sync',headers=headers).status_code==403
    assert calls==[]
    monkeypatch.setattr(auth_repository,'account_permissions',lambda uid:([],['market.view','role.manage']))
    assert client.post('/api/v1/calendar/sync',headers=headers,json={'url':'https://untrusted.invalid'}).status_code==200
    assert calls==[8]


@pytest.mark.parametrize('claimed,failure',[(False,False),(True,True),(True,False)])
def test_sync_cooldown_and_provider_failures_preserve_existing_data(monkeypatch,claimed,failure):
    calls=[]; fetched=[]
    class Connection:
        def __enter__(self):return self
        def __exit__(self,*args):pass
        def execute(self,sql,params=None):calls.append(str(sql));return self
        def first(self):return ('calendar.bi.rdg',) if claimed else None
        def scalar_one(self):return True
    class Engine:
        def begin(self):return Connection()
    monkeypatch.setattr(ingestion,'get_engine',lambda:Engine())
    def fetch():
        fetched.append(True)
        if failure:raise ValueError('private upstream body')
        return provider.parse_bi_calendar(html_fixture())
    monkeypatch.setattr(ingestion,'fetch_bi_calendar',fetch)
    if not claimed or failure:
        with pytest.raises(HTTPException) as error:ingestion.sync_calendar(8)
        assert error.value.status_code==(429 if not claimed else 503)
        assert 'private' not in error.value.detail
        assert not any('INSERT INTO calendar_event' in sql for sql in calls)
    else:
        result=ingestion.sync_calendar(8)
        assert result['processed']==24 and result['inserted']==24
    assert len(fetched)==int(claimed)
    assert 'make_interval' in calls[0]


@pytest.mark.parametrize('include_total',[False,True])
def test_calendar_total_is_opt_in_filtered_and_backward_compatible(monkeypatch,include_total):
    from app.modules.calendar import route,repository
    calls=[]
    monkeypatch.setattr(route,'authorize',lambda token:None)
    monkeypatch.setattr(repository,'list_events',lambda start,end,limit,offset:calls.append(('list',start,end,limit,offset)) or [{'id':21}])
    monkeypatch.setattr(repository,'count_events',lambda start,end:calls.append(('count',start,end)) or 24)
    params={'start':'2026-01-01T00:00:00+07:00','end':'2027-01-01T00:00:00+07:00','limit':20,'offset':20}
    if include_total:params['include_total']='true'
    response=TestClient(app).get('/api/v1/calendar',params=params)
    assert response.status_code==200
    assert response.json()['data']==[{'id':21}]
    if include_total:
        assert response.json()['meta']['total']==24
        assert calls[0][1:3]==calls[1][1:3]
    else:
        assert 'total' not in response.json()['meta']
        assert len(calls)==1
