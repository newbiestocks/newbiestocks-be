"""Ledger simulasi paper trading; hanya harga manual, tanpa koneksi broker."""
from decimal import Decimal, ROUND_HALF_UP, localcontext
from fastapi import HTTPException
from sqlalchemy import text
from app.db.connection import get_engine
from app.modules.risk.engine import RiskError, validate_paper_buy, validate_paper_order

CENT = Decimal('0.01')
LIMIT = Decimal('10000000000000000000000')

def money(value): return value.quantize(CENT, rounding=ROUND_HALF_UP)
def serialize(row): return {key: str(value) if isinstance(value, Decimal) else value for key, value in dict(row).items()}

def owned(connection, uid, account_id, lock=False):
    query = "SELECT * FROM paper_account WHERE id=:id AND user_id=:uid" + (" FOR UPDATE" if lock else "")
    row = connection.execute(text(query), {'id': account_id, 'uid': uid}).mappings().first()
    if not row: raise HTTPException(404, 'Akun simulasi tidak ditemukan')
    return row

def create_account(uid, payload):
    values = payload.model_dump(); values['uid'] = uid
    with get_engine().begin() as connection:
        row = connection.execute(text("""INSERT INTO paper_account(user_id,name,initial_cash,cash,buy_fee,sell_fee,slippage,risk_fraction,max_portfolio_risk,max_allocation,lot_size,max_positions) VALUES (:uid,:name,:initial_cash,:initial_cash,:buy_fee,:sell_fee,:slippage,:risk_fraction,:max_portfolio_risk,:max_allocation,:lot_size,:max_positions) RETURNING *"""), values).mappings().one()
        data = serialize(row); data.pop('user_id', None); return data

def list_accounts(uid, limit, offset):
    with get_engine().connect() as connection:
        rows = connection.execute(text("SELECT id, name, initial_cash, cash, buy_fee, sell_fee, slippage, risk_fraction, max_portfolio_risk, max_allocation, lot_size, max_positions, created_at FROM paper_account WHERE user_id=:uid ORDER BY id DESC LIMIT :limit OFFSET :offset"), {'uid': uid, 'limit': limit, 'offset': offset}).mappings().all()
        return [serialize(row) for row in rows]

def account_details(uid, account_id):
    with get_engine().connect() as connection:
        account = serialize(owned(connection, uid, account_id)); account.pop('user_id', None)
        rows = connection.execute(text("SELECT symbol, quantity, cost_basis, stop_price, risk_at_stop FROM paper_position WHERE account_id=:id AND quantity > 0 ORDER BY symbol"), {'id': account_id}).mappings().all()
        account['positions'] = [serialize(row) for row in rows]
        return account

def orders(uid, account_id, limit, offset):
    with get_engine().connect() as connection:
        owned(connection, uid, account_id)
        rows = connection.execute(text("SELECT id, symbol, side, quantity, reference_price, stop_price, liquid_shares, fill_price, fee, realized_pnl, created_at FROM paper_order WHERE account_id=:id ORDER BY id DESC LIMIT :limit OFFSET :offset"), {'id': account_id, 'limit': limit, 'offset': offset}).mappings().all()
        return [serialize(row) for row in rows]

def order(uid, account_id, p):
    # Kunci akun untuk serialisasi posisi, kas, risiko dan idempotensi.
    with get_engine().begin() as connection, localcontext() as context:
        context.prec = 60
        account = owned(connection, uid, account_id, lock=True)
        old = connection.execute(text("SELECT id, symbol, side, quantity, reference_price, stop_price, liquid_shares FROM paper_order WHERE account_id=:id AND request_id=:rid"), {'id': account_id, 'rid': str(p.request_id)}).mappings().first()
        if old:
            if any((old['symbol'] != p.symbol, old['side'] != p.side, old['quantity'] != p.quantity, old['reference_price'] != p.reference_price, old['stop_price'] != p.stop_price, old['liquid_shares'] != p.liquid_shares)):
                raise HTTPException(409, 'ID permintaan sudah dipakai untuk order berbeda')
            return {'id': old['id'], 'replayed': True}
        try:
            validate_paper_order(account, p)
        except RiskError as exc:
            raise HTTPException(422, str(exc)) from None
        pos = connection.execute(text("SELECT * FROM paper_position WHERE account_id=:id AND symbol=:symbol"), {'id': account_id, 'symbol': p.symbol}).mappings().first()
        qty = pos['quantity'] if pos else 0
        cost = pos['cost_basis'] if pos else Decimal('0')
        risk = pos['risk_at_stop'] if pos else Decimal('0')
        sign = Decimal(1) if p.side == 'BUY' else Decimal(-1)
        fill = money(p.reference_price * (Decimal(1) + sign * account['slippage']))
        if fill <= 0: raise HTTPException(422, 'Harga simulasi setelah slippage tidak valid')
        gross_raw = fill * p.quantity
        if gross_raw >= LIMIT: raise HTTPException(422, 'Nilai simulasi terlalu besar')
        gross = money(gross_raw)
        fee = money(gross * (account['buy_fee'] if p.side == 'BUY' else account['sell_fee']))
        pnl = Decimal('0.00')
        if p.side == 'BUY':
            positions = connection.execute(text("SELECT count(*) AS count, COALESCE(sum(cost_basis),0) AS total_cost, COALESCE(sum(risk_at_stop),0) AS total_risk FROM paper_position WHERE account_id=:id AND quantity>0"), {'id': account_id}).mappings().one()
            total_cost = gross + fee
            try:
                new_risk = validate_paper_buy(account, p, qty, positions, total_cost)
            except RiskError as exc:
                raise HTTPException(422, str(exc)) from None
            new_cash, new_qty, new_cost, new_stop = account['cash'] - total_cost, p.quantity, total_cost, p.stop_price
        else:
            if p.quantity > qty: raise HTTPException(422, 'Jumlah saham simulasi tidak cukup')
            if fee > gross: raise HTTPException(422, 'Fee melebihi hasil penjualan')
            allocated = cost if p.quantity == qty else money(cost * p.quantity / qty)
            released_risk = risk if p.quantity == qty else money(risk * p.quantity / qty)
            new_cash, new_qty, new_cost, new_risk, new_stop = account['cash'] + gross - fee, qty - p.quantity, cost - allocated, risk - released_risk, pos['stop_price']
            pnl = gross - fee - allocated
        if new_cash >= LIMIT or new_cost >= LIMIT or new_risk >= LIMIT: raise HTTPException(422, 'Saldo atau risiko melebihi kapasitas')
        connection.execute(text("UPDATE paper_account SET cash=:cash WHERE id=:id"), {'cash': new_cash, 'id': account_id})
        connection.execute(text("INSERT INTO paper_position(account_id,symbol,quantity,cost_basis,stop_price,risk_at_stop) VALUES (:id,:symbol,:qty,:cost,:stop,:risk) ON CONFLICT(account_id,symbol) DO UPDATE SET quantity=EXCLUDED.quantity,cost_basis=EXCLUDED.cost_basis,stop_price=EXCLUDED.stop_price,risk_at_stop=EXCLUDED.risk_at_stop"), {'id': account_id, 'symbol': p.symbol, 'qty': new_qty, 'cost': new_cost, 'stop': new_stop, 'risk': new_risk})
        from app.modules.market.position_trailing import reset_for_new_position
        reset_for_new_position(connection, 'paper', account_id, p.symbol, qty, new_qty)
        row = connection.execute(text("INSERT INTO paper_order(account_id,request_id,symbol,side,quantity,reference_price,stop_price,liquid_shares,fill_price,fee,realized_pnl) VALUES (:id,:rid,:symbol,:side,:qty,:ref,:stop,:liquid,:fill,:fee,:pnl) RETURNING id"), {'id': account_id, 'rid': str(p.request_id), 'symbol': p.symbol, 'side': p.side, 'qty': p.quantity, 'ref': p.reference_price, 'stop': p.stop_price, 'liquid': p.liquid_shares, 'fill': fill, 'fee': fee, 'pnl': pnl}).mappings().one()
        connection.execute(text("INSERT INTO notification(user_id,kind,message) SELECT :uid,'paper_order',:message WHERE EXISTS (SELECT 1 FROM notification_setting WHERE user_id=:uid AND in_app_enabled)"), {'uid': uid, 'message': f"Simulasi {p.side} {p.quantity} saham {p.symbol} berhasil dicatat."})
        return {'id': row['id'], 'replayed': False}
