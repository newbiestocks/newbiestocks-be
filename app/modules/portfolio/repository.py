"""Transaksi manual dilakukan atomik dan dibatasi pemilik portofolio."""
import json
from decimal import Decimal, ROUND_HALF_UP, localcontext
from fastapi import HTTPException
from sqlalchemy import text
from app.db.connection import get_engine

CENT = Decimal("0.01")
LIMIT = Decimal("10000000000000000000000")  # Kapasitas NUMERIC(24,2).

def money(value):
    return value.quantize(CENT, rounding=ROUND_HALF_UP)

def serialize(row):
    return {key: str(value) if isinstance(value, Decimal) else value for key, value in dict(row).items()}

def list_portfolios(user_id, limit, offset):
    with get_engine().connect() as connection:
        rows = connection.execute(text("SELECT id, name, opening_cash, cash, created_at FROM portfolio WHERE user_id=:uid ORDER BY id DESC LIMIT :lim OFFSET :off"), {"uid": user_id, "lim": limit, "off": offset}).mappings().all()
        return [serialize(row) for row in rows]

def create_portfolio(user_id, payload):
    with get_engine().begin() as connection:
        row = connection.execute(text("INSERT INTO portfolio(user_id, name, opening_cash, cash) VALUES (:uid, :name, :cash, :cash) RETURNING id, name, opening_cash, cash, created_at"), {"uid": user_id, "name": payload.name, "cash": payload.opening_cash}).mappings().one()
        return serialize(row)

def owned(connection, user_id, portfolio_id, lock=False):
    sql = "SELECT id, cash FROM portfolio WHERE id=:pid AND user_id=:uid" + (" FOR UPDATE" if lock else "")
    row = connection.execute(text(sql), {"pid": portfolio_id, "uid": user_id}).mappings().first()
    if row is None: raise HTTPException(404, "Portofolio tidak ditemukan")
    return row

def details(user_id, portfolio_id):
    with get_engine().connect() as connection:
        account = owned(connection, user_id, portfolio_id)
        rows = connection.execute(text("SELECT symbol, quantity, cost_basis FROM portfolio_position WHERE portfolio_id=:pid AND quantity > 0 ORDER BY symbol"), {"pid": portfolio_id}).mappings().all()
        return {"id": account["id"], "cash": str(account["cash"]), "positions": [serialize(row) for row in rows]}

def transactions(user_id, portfolio_id, limit, offset):
    with get_engine().connect() as connection:
        owned(connection, user_id, portfolio_id)
        # reversed_by: id baris pembalik (jika ada). reversible: tombol batal boleh aktif; aturan akhir tetap diperiksa saat aksi.
        rows = connection.execute(text("""SELECT t.id, t.request_id, t.symbol, t.side, t.quantity, t.price, t.fee, t.gross, t.realized_pnl, t.created_at, t.reversal_of, t.reversal_reason, r.id AS reversed_by,
            (t.reversal_of IS NULL AND r.id IS NULL AND NOT EXISTS (SELECT 1 FROM portfolio_transaction l WHERE l.portfolio_id=t.portfolio_id AND l.symbol=t.symbol AND l.id>t.id AND l.reversal_of IS NULL AND NOT EXISTS (SELECT 1 FROM portfolio_transaction lr WHERE lr.reversal_of=l.id))) AS reversible
            FROM portfolio_transaction t LEFT JOIN portfolio_transaction r ON r.reversal_of=t.id WHERE t.portfolio_id=:pid ORDER BY t.id DESC LIMIT :lim OFFSET :off"""), {"pid": portfolio_id, "lim": limit, "off": offset}).mappings().all()
        return [serialize(row) for row in rows]

def trade(user_id, portfolio_id, payload):
    # Kunci portofolio sebelum membaca saldo/posisi dan sebelum memeriksa idempotensi.
    with get_engine().begin() as connection:
        account = owned(connection, user_id, portfolio_id, lock=True)
        prior = connection.execute(text("SELECT id, symbol, side, quantity, price, fee FROM portfolio_transaction WHERE portfolio_id=:pid AND request_id=:rid"), {"pid": portfolio_id, "rid": str(payload.request_id)}).mappings().first()
        if prior:
            if any((prior['symbol'] != payload.symbol, prior['side'] != payload.side, prior['quantity'] != payload.quantity, prior['price'] != payload.price, prior['fee'] != payload.fee)):
                raise HTTPException(409, "ID permintaan sudah dipakai untuk transaksi berbeda")
            return {"id": prior['id'], "replayed": True}
        position = connection.execute(text("SELECT quantity, cost_basis FROM portfolio_position WHERE portfolio_id=:pid AND symbol=:symbol"), {"pid": portfolio_id, "symbol": payload.symbol}).mappings().first()
        quantity = position['quantity'] if position else 0
        cost = position['cost_basis'] if position else Decimal('0')
        with localcontext() as context:
            context.prec = 50  # Cukup untuk perkalian sebelum memeriksa kapasitas database.
            gross_raw = payload.price * payload.quantity
        if gross_raw >= LIMIT or payload.fee >= LIMIT: raise HTTPException(422, "Nilai transaksi terlalu besar")
        gross = money(gross_raw)
        fee = money(payload.fee)
        pnl = Decimal('0.00')
        if payload.side == 'BUY':
            total = gross + fee
            if total > account['cash']: raise HTTPException(422, "Saldo kas tidak cukup")
            new_cash, new_qty, new_cost = account['cash'] - total, quantity + payload.quantity, cost + total
        else:
            if payload.quantity > quantity: raise HTTPException(422, "Jumlah saham tidak cukup")
            if fee > gross: raise HTTPException(422, "Fee tidak boleh melebihi nilai penjualan")
            with localcontext() as context:
                context.prec = 50  # Pertahankan presisi saat membagi biaya rata-rata.
                allocated = cost if payload.quantity == quantity else money(cost * payload.quantity / quantity)
            new_cash, new_qty, new_cost = account['cash'] + gross - fee, quantity - payload.quantity, cost - allocated
            pnl = gross - fee - allocated
        if new_cash >= LIMIT or new_cost >= LIMIT: raise HTTPException(422, "Saldo melebihi kapasitas")
        connection.execute(text("UPDATE portfolio SET cash=:cash WHERE id=:pid"), {"cash": new_cash, "pid": portfolio_id})
        connection.execute(text("INSERT INTO portfolio_position(portfolio_id, symbol, quantity, cost_basis) VALUES (:pid,:symbol,:qty,:cost) ON CONFLICT (portfolio_id,symbol) DO UPDATE SET quantity=EXCLUDED.quantity, cost_basis=EXCLUDED.cost_basis"), {"pid": portfolio_id, "symbol": payload.symbol, "qty": new_qty, "cost": new_cost})
        row = connection.execute(text("INSERT INTO portfolio_transaction(portfolio_id, request_id, symbol, side, quantity, price, fee, gross, realized_pnl) VALUES (:pid,:rid,:symbol,:side,:qty,:price,:fee,:gross,:pnl) RETURNING id"), {"pid": portfolio_id, "rid": str(payload.request_id), "symbol": payload.symbol, "side": payload.side, "qty": payload.quantity, "price": payload.price, "fee": fee, "gross": gross, "pnl": pnl}).mappings().one()
        # Notifikasi dicatat dalam transaksi database yang sama dengan pencatatan.
        message = f"Transaksi {payload.side} {payload.quantity} saham {payload.symbol} berhasil dicatat."
        connection.execute(text("INSERT INTO notification(user_id, kind, message) SELECT :uid, 'portfolio_transaction', :message WHERE EXISTS (SELECT 1 FROM notification_setting WHERE user_id=:uid AND in_app_enabled)"), {"uid": user_id, "message": message})
        return {"id": row['id'], "replayed": False}


def cash_entries(user_id, portfolio_id, limit, offset):
    with get_engine().connect() as connection:
        owned(connection, user_id, portfolio_id)
        rows = connection.execute(text("""SELECT c.id, c.request_id, c.direction, c.amount, c.note, c.created_at, c.reversal_of, c.reversal_reason, r.id AS reversed_by,
            (c.reversal_of IS NULL AND r.id IS NULL) AS reversible
            FROM portfolio_cash_entry c LEFT JOIN portfolio_cash_entry r ON r.reversal_of=c.id WHERE c.portfolio_id=:pid ORDER BY c.id DESC LIMIT :lim OFFSET :off"""), {"pid": portfolio_id, "lim": limit, "off": offset}).mappings().all()
        return [serialize(row) for row in rows]

def move_cash(user_id, portfolio_id, payload):
    # Kunci yang sama dengan transaksi saham mencegah saldo terpakai bersamaan.
    with get_engine().begin() as connection:
        account = owned(connection, user_id, portfolio_id, lock=True)
        prior = connection.execute(text("SELECT id, direction, amount, note FROM portfolio_cash_entry WHERE portfolio_id=:pid AND request_id=:rid"), {"pid": portfolio_id, "rid": str(payload.request_id)}).mappings().first()
        if prior:
            if prior['direction'] != payload.direction or prior['amount'] != payload.amount or prior['note'] != payload.note:
                raise HTTPException(409, "ID permintaan sudah dipakai untuk mutasi berbeda")
            return {"id": prior['id'], "replayed": True}
        amount = money(payload.amount)
        cash = account['cash'] + amount if payload.direction == 'DEPOSIT' else account['cash'] - amount
        if cash < 0: raise HTTPException(422, "Saldo kas tidak cukup")
        if cash >= LIMIT: raise HTTPException(422, "Saldo melebihi kapasitas")
        connection.execute(text("UPDATE portfolio SET cash=:cash WHERE id=:pid"), {"cash": cash, "pid": portfolio_id})
        row = connection.execute(text("INSERT INTO portfolio_cash_entry(portfolio_id, request_id, direction, amount, note) VALUES (:pid,:rid,:direction,:amount,:note) RETURNING id"), {"pid": portfolio_id, "rid": str(payload.request_id), "direction": payload.direction, "amount": amount, "note": payload.note}).mappings().one()
        label = 'Setoran' if payload.direction == 'DEPOSIT' else 'Penarikan'
        connection.execute(text("INSERT INTO notification(user_id, kind, message) SELECT :uid,'portfolio_cash',:message WHERE EXISTS (SELECT 1 FROM notification_setting WHERE user_id=:uid AND in_app_enabled)"), {"uid": user_id, "message": f"{label} kas Rp {amount} berhasil dicatat."})
        return {"id": row['id'], "replayed": False}


def audit_log(user_id, portfolio_id, limit, offset):
    with get_engine().connect() as connection:
        owned(connection, user_id, portfolio_id)
        rows = connection.execute(text("SELECT id, action, details, created_at FROM portfolio_audit WHERE portfolio_id=:pid ORDER BY id DESC LIMIT :lim OFFSET :off"), {"pid": portfolio_id, "lim": limit, "off": offset}).mappings().all()
        return [serialize(row) for row in rows]

def _audit(connection, portfolio_id, actor_id, action, details):
    # Dicatat di transaksi database yang sama dengan perubahan saldo: keduanya berhasil atau keduanya batal.
    connection.execute(text("INSERT INTO portfolio_audit(portfolio_id, actor_id, action, details) VALUES (:pid,:actor,:action,CAST(:details AS jsonb))"), {"pid": portfolio_id, "actor": actor_id, "action": action, "details": json.dumps(details, default=str)})

def _notify(connection, user_id, kind, message):
    connection.execute(text("INSERT INTO notification(user_id, kind, message) SELECT :uid, :kind, :message WHERE EXISTS (SELECT 1 FROM notification_setting WHERE user_id=:uid AND in_app_enabled)"), {"uid": user_id, "kind": kind, "message": message})

def reverse_transaction(user_id, portfolio_id, transaction_id, payload):
    """Batalkan transaksi saham dengan transaksi pembalik. Baris asli tidak diubah.

    Aturan: hanya transaksi efektif TERBARU untuk simbol tersebut yang boleh dibatalkan (urutan LIFO per simbol).
    Dengan begitu posisi, biaya perolehan rata-rata, dan kas kembali persis ke kondisi sebelum transaksi asli.
    """
    with get_engine().begin() as connection:
        account = owned(connection, user_id, portfolio_id, lock=True)
        # Idempotensi dicek lebih dulu: pengulangan permintaan yang sama tidak boleh gagal karena "sudah dibatalkan".
        prior = connection.execute(text("SELECT id, reversal_of, reversal_reason FROM portfolio_transaction WHERE portfolio_id=:pid AND request_id=:rid"), {"pid": portfolio_id, "rid": str(payload.request_id)}).mappings().first()
        if prior:
            if prior['reversal_of'] != transaction_id or prior['reversal_reason'] != payload.reason: raise HTTPException(409, "ID permintaan sudah dipakai untuk operasi berbeda")
            return {"id": prior['id'], "reversal_of": transaction_id, "replayed": True}
        # Filter portfolio_id memastikan transaksi milik portofolio pengguna ini (isolasi data).
        target = connection.execute(text("SELECT id, symbol, side, quantity, price, fee, gross, realized_pnl, reversal_of FROM portfolio_transaction WHERE id=:tid AND portfolio_id=:pid"), {"tid": transaction_id, "pid": portfolio_id}).mappings().first()
        if target is None: raise HTTPException(404, "Transaksi tidak ditemukan")
        if target['reversal_of'] is not None: raise HTTPException(422, "Transaksi pembalik tidak dapat dibatalkan lagi; catat transaksi baru bila perlu")
        if connection.execute(text("SELECT 1 FROM portfolio_transaction WHERE reversal_of=:tid"), {"tid": transaction_id}).first(): raise HTTPException(409, "Transaksi sudah dibatalkan")
        later = connection.execute(text("SELECT l.id FROM portfolio_transaction l WHERE l.portfolio_id=:pid AND l.symbol=:symbol AND l.id>:tid AND l.reversal_of IS NULL AND NOT EXISTS (SELECT 1 FROM portfolio_transaction lr WHERE lr.reversal_of=l.id) ORDER BY l.id LIMIT 1"), {"pid": portfolio_id, "symbol": target['symbol'], "tid": transaction_id}).mappings().first()
        if later: raise HTTPException(409, f"Batalkan dulu transaksi {target['symbol']} yang lebih baru (ID {later['id']}); pembatalan harus berurutan dari yang terbaru")
        position = connection.execute(text("SELECT quantity, cost_basis FROM portfolio_position WHERE portfolio_id=:pid AND symbol=:symbol"), {"pid": portfolio_id, "symbol": target['symbol']}).mappings().first()
        if position is None: raise HTTPException(409, "Posisi tidak ditemukan; ledger perlu diperiksa")
        qty, cost, cash = position['quantity'], position['cost_basis'], account['cash']
        gross, fee = target['gross'], target['fee']
        if target['side'] == 'BUY':
            total = gross + fee  # Biaya perolehan yang dulu ditambahkan ke posisi.
            if qty < target['quantity'] or cost < total: raise HTTPException(409, "Posisi tidak konsisten dengan transaksi asli; ledger perlu diperiksa")
            new_cash, new_qty, new_cost, reverse_side, pnl = cash + total, qty - target['quantity'], cost - total, 'SELL', Decimal('0.00')
        else:
            removed_cost = gross - fee - target['realized_pnl']  # Biaya yang dulu dikeluarkan dari posisi saat dijual.
            proceeds = gross - fee
            new_cash = cash - proceeds
            if new_cash < 0: raise HTTPException(422, "Kas tidak cukup untuk membatalkan penjualan ini (hasil penjualan sudah terpakai atau ditarik)")
            new_qty, new_cost, reverse_side, pnl = qty + target['quantity'], cost + removed_cost, 'BUY', -target['realized_pnl']
        if new_cash >= LIMIT or new_cost >= LIMIT: raise HTTPException(422, "Saldo melebihi kapasitas")
        connection.execute(text("UPDATE portfolio SET cash=:cash WHERE id=:pid"), {"cash": new_cash, "pid": portfolio_id})
        connection.execute(text("UPDATE portfolio_position SET quantity=:qty, cost_basis=:cost WHERE portfolio_id=:pid AND symbol=:symbol"), {"qty": new_qty, "cost": new_cost, "pid": portfolio_id, "symbol": target['symbol']})
        row = connection.execute(text("INSERT INTO portfolio_transaction(portfolio_id, request_id, symbol, side, quantity, price, fee, gross, realized_pnl, reversal_of, reversal_reason) VALUES (:pid,:rid,:symbol,:side,:qty,:price,:fee,:gross,:pnl,:tid,:reason) RETURNING id"), {"pid": portfolio_id, "rid": str(payload.request_id), "symbol": target['symbol'], "side": reverse_side, "qty": target['quantity'], "price": target['price'], "fee": fee, "gross": gross, "pnl": pnl, "tid": transaction_id, "reason": payload.reason}).mappings().one()
        _audit(connection, portfolio_id, user_id, 'reverse_transaction', {"transaction_id": transaction_id, "reversal_id": row['id'], "symbol": target['symbol'], "side": target['side'], "quantity": target['quantity'], "reason": payload.reason, "before": {"cash": cash, "quantity": qty, "cost_basis": cost}, "after": {"cash": new_cash, "quantity": new_qty, "cost_basis": new_cost}})
        _notify(connection, user_id, 'portfolio_reversal', f"Transaksi {target['side']} {target['quantity']} saham {target['symbol']} dibatalkan.")
        return {"id": row['id'], "reversal_of": transaction_id, "replayed": False}

def reverse_cash_entry(user_id, portfolio_id, entry_id, payload):
    """Batalkan mutasi kas dengan entri pembalik (setoran dibalik jadi penarikan dan sebaliknya)."""
    with get_engine().begin() as connection:
        account = owned(connection, user_id, portfolio_id, lock=True)
        prior = connection.execute(text("SELECT id, reversal_of, reversal_reason FROM portfolio_cash_entry WHERE portfolio_id=:pid AND request_id=:rid"), {"pid": portfolio_id, "rid": str(payload.request_id)}).mappings().first()
        if prior:
            if prior['reversal_of'] != entry_id or prior['reversal_reason'] != payload.reason: raise HTTPException(409, "ID permintaan sudah dipakai untuk operasi berbeda")
            return {"id": prior['id'], "reversal_of": entry_id, "replayed": True}
        target = connection.execute(text("SELECT id, direction, amount, reversal_of FROM portfolio_cash_entry WHERE id=:eid AND portfolio_id=:pid"), {"eid": entry_id, "pid": portfolio_id}).mappings().first()
        if target is None: raise HTTPException(404, "Mutasi kas tidak ditemukan")
        if target['reversal_of'] is not None: raise HTTPException(422, "Mutasi pembalik tidak dapat dibatalkan lagi; catat mutasi baru bila perlu")
        if connection.execute(text("SELECT 1 FROM portfolio_cash_entry WHERE reversal_of=:eid"), {"eid": entry_id}).first(): raise HTTPException(409, "Mutasi kas sudah dibatalkan")
        cash = account['cash']
        # Membatalkan setoran mengurangi kas; kas tidak boleh menjadi negatif (mis. sudah dipakai membeli saham).
        new_cash = cash - target['amount'] if target['direction'] == 'DEPOSIT' else cash + target['amount']
        if new_cash < 0: raise HTTPException(422, "Kas tidak cukup untuk membatalkan setoran ini (sudah terpakai)")
        if new_cash >= LIMIT: raise HTTPException(422, "Saldo melebihi kapasitas")
        reverse_direction = 'WITHDRAW' if target['direction'] == 'DEPOSIT' else 'DEPOSIT'
        connection.execute(text("UPDATE portfolio SET cash=:cash WHERE id=:pid"), {"cash": new_cash, "pid": portfolio_id})
        row = connection.execute(text("INSERT INTO portfolio_cash_entry(portfolio_id, request_id, direction, amount, note, reversal_of, reversal_reason) VALUES (:pid,:rid,:direction,:amount,:note,:eid,:reason) RETURNING id"), {"pid": portfolio_id, "rid": str(payload.request_id), "direction": reverse_direction, "amount": target['amount'], "note": f"Pembatalan mutasi #{entry_id}", "eid": entry_id, "reason": payload.reason}).mappings().one()
        _audit(connection, portfolio_id, user_id, 'reverse_cash_entry', {"entry_id": entry_id, "reversal_id": row['id'], "direction": target['direction'], "amount": target['amount'], "reason": payload.reason, "before": {"cash": cash}, "after": {"cash": new_cash}})
        _notify(connection, user_id, 'portfolio_reversal', f"Mutasi kas Rp {target['amount']} dibatalkan.")
        return {"id": row['id'], "reversal_of": entry_id, "replayed": False}


def valuation(user_id, portfolio_id, source):
    """Valuasi memakai satu sumber historis terpilih dan snapshot database konsisten."""
    with get_engine().connect().execution_options(isolation_level='REPEATABLE READ') as connection, localcontext() as context:
        context.prec = 60
        account = owned(connection, user_id, portfolio_id)
        rows = connection.execute(text("""SELECT p.symbol, p.quantity, p.cost_basis, m.close_price, m.market_date, m.source_timestamp, m.fetched_at, m.data_status FROM portfolio_position p LEFT JOIN LATERAL (SELECT close_price, market_date, source_timestamp, fetched_at, data_status FROM market_close WHERE symbol=p.symbol AND source=:source ORDER BY market_date DESC, id DESC LIMIT 1) m ON true WHERE p.portfolio_id=:pid AND p.quantity > 0 ORDER BY p.symbol"""), {'source': source, 'pid': portfolio_id}).mappings().all()
        positions, total_value, total_unrealized = [], Decimal('0'), Decimal('0')
        complete = True
        for row in rows:
            item = serialize(row)
            if row['close_price'] is None:
                complete = False
                item.update({'market_value': None, 'unrealized_pnl': None})
            else:
                value = money(row['close_price'] * row['quantity'])
                pnl = value - row['cost_basis']  # Belum termasuk fee jual di masa depan.
                total_value += value
                total_unrealized += pnl
                item.update({'market_value': str(value), 'unrealized_pnl': str(pnl)})
            positions.append(item)
        return {'source': source, 'cash': str(account['cash']), 'positions': positions, 'complete': complete, 'total_market_value': str(total_value) if complete else None, 'total_unrealized_pnl': str(total_unrealized) if complete else None, 'estimated_equity': str(total_value + account['cash']) if complete else None}
