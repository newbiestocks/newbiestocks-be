"""User-wide cash using existing portfolio and cash ledgers; no new tables."""
from decimal import Decimal
from uuid import uuid4
from fastapi import HTTPException
from sqlalchemy import text
from app.db.connection import get_engine


def lock(connection, user_id):
    # All cash writers lock the user before individual portfolios.
    connection.execute(text("SELECT pg_advisory_xact_lock(hashtextextended('portfolio-wallet:' || CAST(:uid AS text), 0))"), {'uid': user_id})


def summary(user_id):
    with get_engine().connect() as connection:
        row = connection.execute(text("""SELECT coalesce(sum(p.cash),0) AS cash,
            coalesce(sum(p.opening_cash),0) + coalesce((SELECT sum(CASE
              WHEN original.direction='DIVIDEND' THEN 0 WHEN c.direction='DEPOSIT' THEN c.amount WHEN c.direction='WITHDRAW' THEN -c.amount ELSE 0 END)
              FROM portfolio_cash_entry c JOIN portfolio q ON q.id=c.portfolio_id LEFT JOIN portfolio_cash_entry original ON original.id=c.reversal_of WHERE q.user_id=:uid AND NOT EXISTS (SELECT 1 FROM portfolio_audit a WHERE a.portfolio_id=q.id AND a.action='reset_portfolio')),0) AS capital
            FROM portfolio p WHERE p.user_id=:uid AND NOT EXISTS (SELECT 1 FROM portfolio_audit a WHERE a.portfolio_id=p.id AND a.action='reset_portfolio')"""), {'uid': user_id}).mappings().one()
        return {key: str(value) for key, value in row.items()}


def fund(connection, user_id, portfolio_id, required):
    """Move attributed cash atomically; paired ledger entries net to zero globally."""
    rows = connection.execute(text("SELECT id,cash FROM portfolio p WHERE user_id=:uid AND NOT EXISTS (SELECT 1 FROM portfolio_audit a WHERE a.portfolio_id=p.id AND a.action='reset_portfolio') ORDER BY id FOR UPDATE"), {'uid': user_id}).mappings().all()
    available = sum((row['cash'] for row in rows), Decimal('0'))
    if required > available:
        raise HTTPException(422, 'Saldo akun tidak cukup. Tambahkan saldo melalui Atur saldo.')
    current = next(row['cash'] for row in rows if row['id'] == portfolio_id)
    missing = required - current
    for row in rows:
        if missing <= 0:
            break
        if row['id'] == portfolio_id or row['cash'] <= 0:
            continue
        amount = min(missing, row['cash'])
        for pid, direction, delta in ((row['id'], 'WITHDRAW', -amount), (portfolio_id, 'DEPOSIT', amount)):
            connection.execute(text('UPDATE portfolio SET cash=cash+:delta WHERE id=:pid AND user_id=:uid'), {'delta': delta, 'pid': pid, 'uid': user_id})
            connection.execute(text("""INSERT INTO portfolio_cash_entry(portfolio_id,request_id,direction,amount,note)
                VALUES (:pid,:rid,:direction,:amount,'[internal-wallet-transfer]')"""), {'pid': pid, 'rid': str(uuid4()), 'direction': direction, 'amount': amount})
        missing -= amount
    return max(current, required)


def move(user_id, payload):
    from . import repository
    with get_engine().begin() as connection:
        lock(connection, user_id)
        row = connection.execute(text("SELECT id FROM portfolio p WHERE user_id=:uid AND NOT EXISTS (SELECT 1 FROM portfolio_audit a WHERE a.portfolio_id=p.id AND a.action='archive_portfolio') ORDER BY id LIMIT 1 FOR UPDATE"), {'uid': user_id}).first()
        if row is None:
            pid = connection.execute(text("INSERT INTO portfolio(user_id,name,opening_cash,cash) VALUES (:uid,'Kas akun',0,0) RETURNING id"), {'uid': user_id}).scalar_one()
            repository._audit(connection, pid, user_id, 'user_cash_account', {'purpose': 'User-wide cash ledger'})
        else:
            pid = row.id
        return repository.move_cash(user_id, pid, payload, connection=connection)
