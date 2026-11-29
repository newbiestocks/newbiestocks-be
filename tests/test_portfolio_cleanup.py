"""Regression cases for wrong-input deletion versus actual realized trading."""
import os
import secrets
from decimal import Decimal
from uuid import uuid4

import pytest
from fastapi import HTTPException
from sqlalchemy import text

pytestmark = pytest.mark.skipif(os.environ.get('APP_ENV') != 'test', reason='Memerlukan database test khusus')


@pytest.fixture
def accounts():
    from app.db.connection import get_engine
    from app.modules.auth import repository as auth
    from app.modules.portfolio import repository, wallet
    from app.modules.portfolio.schema import PortfolioInput

    engine = get_engine()
    emails, users = [], []
    try:
        for _ in range(2):
            email = f'cleanup-{secrets.token_hex(8)}@example.invalid'
            emails.append(email)
            auth.create_user(email, 'test-only')
            users.append(auth.find_user(email)['id'])
        account = repository.create_portfolio(users[0], PortfolioInput(name='ANTM', opening_cash=Decimal('100000')))
        yield repository, wallet, engine, users, account['id']
    finally:
        with engine.begin() as connection:
            for uid in users:
                ids = connection.execute(text('SELECT id FROM portfolio WHERE user_id=:uid'), {'uid': uid}).scalars().all()
                for pid in ids:
                    for table in ('position_trailing_history', 'position_trailing_state'):
                        connection.execute(text(f"DELETE FROM {table} WHERE kind='portfolio' AND account_id=:pid"), {'pid': pid})
                    for table in ('portfolio_transaction', 'portfolio_cash_entry'):
                        connection.execute(text(f'DELETE FROM {table} WHERE portfolio_id=:pid AND reversal_of IS NOT NULL'), {'pid': pid})
                        connection.execute(text(f'DELETE FROM {table} WHERE portfolio_id=:pid'), {'pid': pid})
                    for table in ('portfolio_audit', 'portfolio_position'):
                        connection.execute(text(f'DELETE FROM {table} WHERE portfolio_id=:pid'), {'pid': pid})
                    connection.execute(text('DELETE FROM portfolio WHERE id=:pid'), {'pid': pid})
            for email in emails:
                connection.execute(text('DELETE FROM mst_user WHERE email=:email'), {'email': email})


def trade(repository, uid, pid, side, quantity=100, price='100', fee='10'):
    from app.modules.portfolio.schema import TradeInput
    return repository.trade(uid, pid, TradeInput(request_id=uuid4(), symbol='ANTM', side=side, quantity=quantity, price=Decimal(price), fee=Decimal(fee)))


@pytest.mark.parametrize('sold_quantity', [40, 100])
def test_sale_retains_history_but_deletion_restores_funding(accounts, sold_quantity):
    repository, wallet, engine, users, pid = accounts
    uid, other = users
    trade(repository, uid, pid, 'BUY')
    trade(repository, uid, pid, 'SELL', quantity=sold_quantity, price='120', fee='12')
    active = repository.list_portfolios(uid, 20, 0, 'active')
    history = repository.list_history_portfolios(uid, 20, 0)
    if sold_quantity == 100:
        assert active == []
        assert len(history) == 1
        assert history[0]['realized_pnl'] == '1978.00'
        assert Decimal(history[0]['bought_quantity']) == 100
        assert Decimal(history[0]['sold_quantity']) == 100
        assert Decimal(history[0]['remaining_quantity']) == 0
        assert history[0]['total_sale_proceeds'] == '11988.00'
    else:
        assert len(active) == 1
        assert history == []
        assert Decimal(active[0]['bought_quantity']) == 100
        assert Decimal(active[0]['sold_quantity']) == sold_quantity
        assert Decimal(active[0]['remaining_quantity']) == 100 - sold_quantity
    assert repository.list_history_portfolios(other, 20, 0) == []
    with pytest.raises(HTTPException) as denied:
        repository.delete_portfolio(other, pid)
    assert denied.value.status_code == 404
    assert len(repository.transactions(uid, pid, 20, 0)) == 2
    assert repository.delete_portfolio(uid, pid)['deleted'] is True
    assert repository.delete_portfolio(uid, pid)['replayed'] is True
    assert wallet.summary(uid) == {'cash': '100000.00', 'capital': '100000.00'}
    assert repository.list_history_portfolios(uid, 20, 0) == []
    assert repository.list_portfolios(uid, 20, 0, 'active') == []
    with engine.connect() as connection:
        assert connection.execute(text('SELECT count(*) FROM portfolio_transaction WHERE portfolio_id=:pid'), {'pid': pid}).scalar_one() == 0
        assert connection.execute(text('SELECT count(*) FROM portfolio_position WHERE portfolio_id=:pid'), {'pid': pid}).scalar_one() == 0


def test_already_reversed_trade_is_not_refunded_twice(accounts):
    from app.modules.portfolio.schema import ReversalInput
    repository, wallet, _, users, pid = accounts
    result = trade(repository, users[0], pid, 'BUY')
    repository.reverse_transaction(users[0], pid, result['id'], ReversalInput(request_id=uuid4(), reason='Salah input'))
    repository.delete_portfolio(users[0], pid)
    assert wallet.summary(users[0])['cash'] == '100000.00'


def test_cannot_remove_realized_profit_that_is_already_spent(accounts):
    from app.modules.portfolio.schema import PortfolioInput
    repository, wallet, _, users, pid = accounts
    uid = users[0]
    trade(repository, uid, pid, 'BUY', quantity=1000, fee='0')
    trade(repository, uid, pid, 'SELL', quantity=1000, price='120', fee='0')
    second = repository.create_portfolio(uid, PortfolioInput(name='ANTM kedua', opening_cash=Decimal('0')))
    trade(repository, uid, second['id'], 'BUY', quantity=1200, fee='0')
    assert wallet.summary(uid)['cash'] == '0.00'
    with pytest.raises(HTTPException) as rejected:
        repository.delete_portfolio(uid, pid)
    assert rejected.value.status_code == 422
    assert len(repository.transactions(uid, pid, 20, 0)) == 2
    assert repository.details(uid, second['id'])['positions'][0]['quantity'] == 1200
    assert wallet.summary(uid)['cash'] == '0.00'


def test_repeat_purchases_share_a_position_and_keep_individual_fills(accounts):
    from app.modules.portfolio.schema import PortfolioInput, TradeInput
    repository, wallet, _, users, pid = accounts
    first = TradeInput(request_id=uuid4(), symbol='ANTM', side='BUY', quantity=100, price=Decimal('100'), fee=Decimal('10'))
    second = TradeInput(request_id=uuid4(), symbol='ANTM', side='BUY', quantity=100, price=Decimal('200'), fee=Decimal('20'))
    assert repository.purchase_stock(users[0], first)['portfolio_id'] == pid
    saved = repository.purchase_stock(users[0], second)
    assert saved['portfolio_id'] == pid and saved['created'] is False
    assert repository.purchase_stock(users[0], second)['replayed'] is True
    assert len(repository.transactions(users[0], pid, 20, 0)) == 2
    position = repository.details(users[0], pid)['positions'][0]
    assert position['quantity'] == 200 and position['cost_basis'] == '30030.00'
    assert repository.list_market_portfolios(users[0], 20, 0, 'active')[0]['average_buy_price'] == '150.15'
    assert wallet.summary(users[0])['cash'] == '69970.00'
    other = repository.create_portfolio(users[1], PortfolioInput(name='ANTM', opening_cash=Decimal('100000')))
    assert repository.purchase_stock(users[1], first)['portfolio_id'] == other['id']
    assert repository.details(users[0], pid)['positions'][0]['quantity'] == 200


@pytest.mark.parametrize('same_request', [False, True])
def test_concurrent_symbol_purchases_do_not_duplicate_holdings(accounts, same_request):
    from concurrent.futures import ThreadPoolExecutor
    from app.modules.portfolio.schema import TradeInput
    repository, _, _, users, pid = accounts
    first = TradeInput(request_id=uuid4(), symbol='ANTM', side='BUY', quantity=100, price=Decimal('100'), fee=Decimal('0'))
    second = first if same_request else first.model_copy(update={'request_id': uuid4()})
    with ThreadPoolExecutor(max_workers=2) as executor:
        futures = [executor.submit(repository.purchase_stock, users[0], payload) for payload in (first, second)]
        results = [future.result(timeout=15) for future in futures]
    assert {result['portfolio_id'] for result in results} == {pid}
    assert repository.details(users[0], pid)['positions'][0]['quantity'] == (100 if same_request else 200)
    assert sum(result['replayed'] for result in results) == (1 if same_request else 0)


def test_buying_again_after_full_sale_starts_a_new_holding(accounts):
    from app.modules.portfolio.schema import TradeInput
    repository, _, _, users, pid = accounts
    first = TradeInput(request_id=uuid4(), symbol='ANTM', side='BUY', quantity=100, price=Decimal('100'), fee=Decimal('10'))
    repository.purchase_stock(users[0], first)
    trade(repository, users[0], pid, 'SELL', price='120', fee='12')
    second = first.model_copy(update={'request_id': uuid4()})
    result = repository.purchase_stock(users[0], second)
    assert result['portfolio_id'] != pid and result['created'] is True
    assert len(repository.list_history_portfolios(users[0], 20, 0)) == 1
    assert len(repository.list_portfolios(users[0], 20, 0, 'active')) == 1


def test_insufficient_purchase_does_not_leave_an_empty_holding(accounts):
    from app.modules.portfolio.schema import TradeInput
    repository, _, _, users, _ = accounts
    payload = TradeInput(request_id=uuid4(), symbol='BBCA', side='BUY', quantity=1000, price=Decimal('1000'), fee=Decimal('0'))
    before = repository.list_portfolios(users[0], 20, 0)
    with pytest.raises(HTTPException) as rejected:
        repository.purchase_stock(users[0], payload)
    assert rejected.value.status_code == 422
    assert repository.list_portfolios(users[0], 20, 0) == before
