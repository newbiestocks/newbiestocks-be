"""Integration checks run only against the separately configured test database."""
import os
import json
import subprocess
import sys
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from uuid import uuid4

import pytest
from fastapi import HTTPException
from sqlalchemy import text


@pytest.mark.skipif(os.environ.get('APP_ENV') != 'test', reason='Requires isolated test database')
@pytest.mark.parametrize('kind', ['paper', 'portfolio'])
def test_trailing_lifecycle_isolated_and_monotonic(kind):
    from app.db.connection import get_engine
    from app.modules.auth import repository as auth
    from app.modules.market.position_trailing import update

    engine = get_engine()
    suffix = uuid4().hex[:12]
    email = f'trailing-{suffix}@example.invalid'
    source = f'trailing-{suffix}'
    auth.create_user(email, 'test-only')
    uid = auth.find_user(email)['id']
    with engine.begin() as c:
        if kind == 'portfolio':
            account = c.execute(text("INSERT INTO portfolio(user_id,name,opening_cash,cash) VALUES (:u,'test',100000,100000) RETURNING id"), {'u': uid}).scalar_one()
            c.execute(text("INSERT INTO portfolio_position(portfolio_id,symbol,quantity,cost_basis) VALUES (:a,'BBCA',100,10000)"), {'a': account})
            c.execute(text("INSERT INTO portfolio_position(portfolio_id,symbol,quantity,cost_basis) VALUES (:a,'BBRI',100,10000)"), {'a': account})
        else:
            account = c.execute(text("""INSERT INTO paper_account(user_id,name,initial_cash,cash,buy_fee,sell_fee,slippage,risk_fraction,max_portfolio_risk,max_allocation,lot_size,max_positions)
                VALUES (:u,'test',100000,100000,0,0,0,0.1,0.2,0.5,100,5) RETURNING id"""), {'u': uid}).scalar_one()
            c.execute(text("INSERT INTO paper_position(account_id,symbol,quantity,cost_basis,stop_price,risk_at_stop) VALUES (:a,'BBCA',100,10000,80,2000)"), {'a': account})
            c.execute(text("INSERT INTO paper_position(account_id,symbol,quantity,cost_basis,stop_price,risk_at_stop) VALUES (:a,'BBRI',100,10000,80,2000)"), {'a': account})
        for i in range(15):
            c.execute(text("""INSERT INTO market_close(symbol,market_date,open_price,high_price,low_price,close_price,volume,source,source_timestamp)
                VALUES ('BBCA',:day,100,105,95,100,100,:source,now())"""), {'day': date(2025, 1, 1) + timedelta(days=i), 'source': source})
            c.execute(text("""INSERT INTO market_close(symbol,market_date,open_price,high_price,low_price,close_price,volume,source,source_timestamp)
                VALUES ('BBRI',:day,100,105,95,100,100,:source,now())"""), {'day': date(2025, 1, 1) + timedelta(days=i), 'source': source})
    first = update(uid, kind, account, 'BBCA', source, Decimal(125))
    other_symbol = update(uid, kind, account, 'BBRI', source, Decimal(140))
    assert other_symbol['cycle_id'] != first['cycle_id']
    from fastapi.testclient import TestClient
    from app.core.security import hash_token
    from app.main import app
    token = uuid4().hex
    auth.create_session(hash_token(token), uid, datetime.now(timezone.utc) + timedelta(hours=1))
    prefix = f'/api/v1/paper/accounts/{account}' if kind == 'paper' else f'/api/v1/portfolios/{account}'
    path = prefix + '/positions/BBCA/trailing'
    with TestClient(app) as client:
        assert client.get(path).status_code == 401
        client.cookies.set('newbiestock_session', token)
        response = client.get(path)
        assert response.status_code == 200 and response.json()['data']['state']['cycle_id'] == first['cycle_id']
        assert client.post(path, json={'source':source,'peak_price':'125'}).status_code == 403
        assert client.post(path, headers={'Origin':'http://localhost:5173'}, json={'source':source,'peak_price':'125'}).status_code == 200
    with engine.begin() as c:
        c.execute(text("UPDATE market_close SET high_price=120, low_price=80 WHERE source=:source"), {'source': source})
    code = ('import json,sys; from decimal import Decimal; '
            'from app.modules.market.position_trailing import update; '
            'print(json.dumps(update(int(sys.argv[1]),sys.argv[2],int(sys.argv[3]),'
            '"BBCA",sys.argv[4],Decimal("100")),default=str))')
    process = subprocess.run([sys.executable, '-c', code, str(uid), kind, str(account), source],
                             capture_output=True, text=True, check=True, env=os.environ.copy())
    second = json.loads(process.stdout)
    assert second['cycle_id'] == first['cycle_id']
    assert Decimal(second['peak_price']) == 125
    assert Decimal(second['trailing_stop']) >= Decimal(first['trailing_stop'])
    assert Decimal(second['atr']) > Decimal(first['atr'])
    with pytest.raises(HTTPException) as exc:
        update(uid + 999999, kind, account, 'BBCA', source, Decimal(125))
    assert exc.value.status_code == 404
    if kind == 'paper':
        from app.modules.paper.repository import order
        from app.modules.paper.schema import PaperOrderInput
        order(uid, account, PaperOrderInput(request_id=uuid4(), symbol='BBCA', side='SELL', quantity=100,
                                            reference_price='110', liquid_shares=1000))
    else:
        from app.modules.portfolio.repository import trade
        from app.modules.portfolio.schema import TradeInput
        trade(uid, account, TradeInput(request_id=uuid4(), symbol='BBCA', side='SELL', quantity=100,
                                       price='110', fee='0'))
    with pytest.raises(HTTPException):
        update(uid, kind, account, 'BBCA', source, Decimal(125))
    if kind == 'paper':
        order(uid, account, PaperOrderInput(request_id=uuid4(), symbol='BBCA', side='BUY', quantity=100,
                                            reference_price='100', stop_price='80', liquid_shares=1000))
    else:
        trade(uid, account, TradeInput(request_id=uuid4(), symbol='BBCA', side='BUY', quantity=100,
                                       price='100', fee='0'))
    third = update(uid, kind, account, 'BBCA', source, Decimal(100))
    assert third['cycle_id'] != first['cycle_id']
    with engine.connect() as c:
        assert c.execute(text("SELECT count(DISTINCT cycle_id) FROM position_trailing_history WHERE kind=:k AND account_id=:a AND symbol='BBCA'"), {'k':kind,'a':account}).scalar() == 2
