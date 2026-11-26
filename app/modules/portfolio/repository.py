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
        from app.modules.market.position_trailing import reset_for_new_position
        reset_for_new_position(connection, 'portfolio', portfolio_id, payload.symbol, quantity, new_qty)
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
        cash = account['cash'] + amount if payload.direction in ('DEPOSIT', 'DIVIDEND') else account['cash'] - amount
        if cash < 0: raise HTTPException(422, "Saldo kas tidak cukup")
        if cash >= LIMIT: raise HTTPException(422, "Saldo melebihi kapasitas")
        connection.execute(text("UPDATE portfolio SET cash=:cash WHERE id=:pid"), {"cash": cash, "pid": portfolio_id})
        row = connection.execute(text("INSERT INTO portfolio_cash_entry(portfolio_id, request_id, direction, amount, note) VALUES (:pid,:rid,:direction,:amount,:note) RETURNING id"), {"pid": portfolio_id, "rid": str(payload.request_id), "direction": payload.direction, "amount": amount, "note": payload.note}).mappings().one()
        label = {'DEPOSIT': 'Setoran', 'WITHDRAW': 'Penarikan', 'DIVIDEND': 'Dividen'}[payload.direction]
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
        from app.modules.market.position_trailing import reset_for_new_position
        reset_for_new_position(connection, 'portfolio', portfolio_id, target['symbol'], qty, new_qty)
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
        new_cash = cash - target['amount'] if target['direction'] in ('DEPOSIT', 'DIVIDEND') else cash + target['amount']
        if new_cash < 0: raise HTTPException(422, "Kas tidak cukup untuk membatalkan setoran ini (sudah terpakai)")
        if new_cash >= LIMIT: raise HTTPException(422, "Saldo melebihi kapasitas")
        reverse_direction = 'WITHDRAW' if target['direction'] in ('DEPOSIT', 'DIVIDEND') else 'DEPOSIT'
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


def analytics(user_id, portfolio_id, source):
    """Snapshot analytics dari ledger aktif dan satu sumber harga historis."""
    with get_engine().connect().execution_options(isolation_level="REPEATABLE READ") as connection, localcontext() as context:
        context.prec = 60
        account = connection.execute(
            text("SELECT id, opening_cash, cash FROM portfolio WHERE id=:pid AND user_id=:uid"),
            {"pid": portfolio_id, "uid": user_id},
        ).mappings().first()
        if account is None:
            raise HTTPException(404, "Portofolio tidak ditemukan")

        rows = connection.execute(text("""
            SELECT p.symbol, p.quantity, p.cost_basis,
                   m.close_price, m.market_date, m.source_timestamp, m.fetched_at
            FROM portfolio_position p
            LEFT JOIN LATERAL (
                SELECT close_price, market_date, source_timestamp, fetched_at
                FROM market_close
                WHERE symbol=p.symbol AND source=:source
                ORDER BY market_date DESC, id DESC LIMIT 1
            ) m ON true
            WHERE p.portfolio_id=:pid AND p.quantity > 0
            ORDER BY p.symbol
        """), {"pid": portfolio_id, "source": source}).mappings().all()

        realized = connection.execute(text("""
            SELECT COALESCE(SUM(t.realized_pnl), 0)
            FROM portfolio_transaction t
            WHERE t.portfolio_id=:pid
              AND t.reversal_of IS NULL
              AND NOT EXISTS (
                  SELECT 1 FROM portfolio_transaction r WHERE r.reversal_of=t.id
              )
        """), {"pid": portfolio_id}).scalar_one()
        fees = connection.execute(text("""
            SELECT COALESCE(SUM(t.fee), 0)
            FROM portfolio_transaction t
            WHERE t.portfolio_id=:pid
              AND t.reversal_of IS NULL
              AND NOT EXISTS (
                  SELECT 1 FROM portfolio_transaction r WHERE r.reversal_of=t.id
              )
        """), {"pid": portfolio_id}).scalar_one()
        cash_flows = connection.execute(text("""
            SELECT
                COALESCE(SUM(CASE WHEN c.direction='DEPOSIT' THEN c.amount ELSE 0 END), 0) AS deposits,
                COALESCE(SUM(CASE WHEN c.direction='WITHDRAW' THEN c.amount ELSE 0 END), 0) AS withdrawals,
                COALESCE(SUM(CASE WHEN c.direction='DIVIDEND' THEN c.amount ELSE 0 END), 0) AS dividends
            FROM portfolio_cash_entry c
            WHERE c.portfolio_id=:pid
              AND c.reversal_of IS NULL
              AND NOT EXISTS (
                  SELECT 1 FROM portfolio_cash_entry r WHERE r.reversal_of=c.id
              )
        """), {"pid": portfolio_id}).mappings().one()

        positions = []
        market_value = Decimal("0")
        cost_basis = Decimal("0")
        unrealized = Decimal("0")
        complete = True
        latest_market_date = None
        for row in rows:
            basis = row["cost_basis"]
            cost_basis += basis
            item = serialize(row)
            if row["close_price"] is None:
                complete = False
                item.update({"market_value": None, "unrealized_pnl": None, "return_pct": None})
            else:
                value = money(row["close_price"] * row["quantity"])
                pnl = value - basis
                market_value += value
                unrealized += pnl
                if row["market_date"] and (latest_market_date is None or row["market_date"] > latest_market_date):
                    latest_market_date = row["market_date"]
                item.update({
                    "market_value": str(value),
                    "unrealized_pnl": str(pnl),
                    "return_pct": str((pnl / basis * 100).quantize(Decimal("0.0001"))) if basis > 0 else None,
                })
            positions.append(item)

        cash = account["cash"]
        deposits = cash_flows["deposits"]
        withdrawals = cash_flows["withdrawals"]
        net_contributions = account["opening_cash"] + deposits - withdrawals
        equity = cash + market_value if complete else None
        total_pnl = equity - net_contributions if complete else None
        return_pct = (
            (total_pnl / net_contributions * 100).quantize(Decimal("0.0001"))
            if total_pnl is not None and net_contributions > 0 else None
        )

        if complete and equity is not None and equity > 0:
            for item in positions:
                item["weight_pct"] = str(
                    (Decimal(item["market_value"]) / equity * 100).quantize(Decimal("0.0001"))
                )
            cash_weight = (cash / equity * 100).quantize(Decimal("0.0001"))
            weights = [Decimal(item["market_value"]) / equity for item in positions]
            hhi = sum((weight * weight for weight in weights), Decimal("0"))
            top_five = sum(sorted(weights, reverse=True)[:5], Decimal("0"))
            effective_positions = (Decimal("1") / hhi) if hhi > 0 else None
            concentration = {
                "cash_weight_pct": str(cash_weight),
                "top_5_positions_weight_pct": str((top_five * 100).quantize(Decimal("0.0001"))),
                "position_hhi": str(hhi.quantize(Decimal("0.000001"))),
                "effective_number_of_positions": str(effective_positions.quantize(Decimal("0.0001"))) if effective_positions is not None else None,
            }
        else:
            for item in positions:
                item["weight_pct"] = None
            concentration = {
                "cash_weight_pct": None,
                "top_5_positions_weight_pct": None,
                "position_hhi": None,
                "effective_number_of_positions": None,
            }

        sector_allocation = {
            "available": False,
            "status": "unavailable",
            "classification_system": "IDX-IC",
            "as_of_market_date": str(latest_market_date) if latest_market_date else None,
            "classified_market_value": "0",
            "unclassified_market_value": None,
            "unclassified_symbols": [item["symbol"] for item in positions],
            "conflicting_symbols": [],
            "sectors": [],
            "note": "Tidak ada klasifikasi sektor IDX-IC approved yang efektif pada tanggal valuasi.",
        }
        if positions and latest_market_date is not None:
            sector_params = {}
            position_values = []
            for i, item in enumerate(positions):
                sector_params[f"sector_symbol_{i}"] = item["symbol"]
                sector_params[f"sector_market_date_{i}"] = item["market_date"]
                position_values.append(f"(:sector_symbol_{i}, :sector_market_date_{i})")
            position_values_sql = ", ".join(position_values)
            classifications = connection.execute(text(f"""
                WITH portfolio_positions(symbol, market_date) AS (
                    VALUES {position_values_sql}
                ),
                eligible AS (
                    SELECT c.*, p.market_date AS position_market_date,
                           MAX(c.effective_from) OVER (PARTITION BY c.symbol) AS latest_effective_from
                    FROM issuer_classification c
                    JOIN portfolio_positions p ON p.symbol=c.symbol
                    WHERE c.classification_system='IDX-IC'
                      AND c.review_status='approved'
                      AND c.available_at <= ((p.market_date + 1)::timestamp AT TIME ZONE 'Asia/Jakarta')
                      AND c.reviewed_at <= ((p.market_date + 1)::timestamp AT TIME ZONE 'Asia/Jakarta')
                      AND c.effective_from <= p.market_date
                      AND (c.effective_to IS NULL OR c.effective_to >= p.market_date)
                ),
                latest AS (
                    SELECT * FROM eligible WHERE effective_from=latest_effective_from
                ),
                conflict_counts AS (
                    SELECT symbol, COUNT(DISTINCT sector_code || '|' || sector_name) AS sector_conflicts
                    FROM latest GROUP BY symbol
                )
                SELECT latest.symbol, latest.sector_code, latest.sector_name,
                       latest.source_url, latest.evidence_ref, latest.available_at,
                       latest.reviewed_at, latest.position_market_date,
                       conflict_counts.sector_conflicts
                FROM latest
                JOIN conflict_counts USING (symbol)
                ORDER BY latest.symbol, latest.available_at DESC, latest.reviewed_at DESC, latest.id DESC
            """), sector_params).mappings().all()
            sector_by_symbol = {}
            conflict_symbols = set()
            for classification in classifications:
                if classification["sector_conflicts"] > 1:
                    conflict_symbols.add(classification["symbol"])
                elif classification["symbol"] not in sector_by_symbol:
                    sector_by_symbol[classification["symbol"]] = classification

            from collections import defaultdict
            sector_values = defaultdict(lambda: Decimal("0"))
            unclassified_symbols = []
            classified_value = Decimal("0")
            unclassified_value = Decimal("0")
            unknown_value_symbols = []
            for item in positions:
                symbol = item["symbol"]
                classification = sector_by_symbol.get(symbol)
                if symbol in conflict_symbols:
                    item["sector_status"] = "classification_conflict"
                    item["sector_code"] = None
                    item["sector_name"] = None
                    unclassified_symbols.append(symbol)
                elif classification is None:
                    item["sector_status"] = "unclassified"
                    item["sector_code"] = None
                    item["sector_name"] = None
                    unclassified_symbols.append(symbol)
                else:
                    item["sector_status"] = "approved"
                    item["sector_code"] = classification["sector_code"]
                    item["sector_name"] = classification["sector_name"]
                    item["sector_evidence"] = {
                        "source_url": classification["source_url"],
                        "evidence_ref": classification["evidence_ref"],
                        "available_at": classification["available_at"],
                        "reviewed_at": classification["reviewed_at"],
                    }
                if item["market_value"] is None:
                    unknown_value_symbols.append(symbol)
                    continue
                value = Decimal(item["market_value"])
                if classification is not None and symbol not in conflict_symbols:
                    sector_values[(classification["sector_code"], classification["sector_name"])] += value
                    classified_value += value
                else:
                    unclassified_value += value

            denominator = market_value if complete else None
            sector_allocation = {
                "available": bool(sector_values),
                "status": (
                    "complete" if not unclassified_symbols and not unknown_value_symbols and complete
                    else "partial" if sector_values
                    else "unavailable"
                ),
                "classification_system": "IDX-IC",
                "as_of_market_date": str(latest_market_date),
                "classified_market_value": str(classified_value),
                "unclassified_market_value": str(unclassified_value) if not unknown_value_symbols else None,
                "unclassified_symbols": unclassified_symbols,
                "conflicting_symbols": sorted(conflict_symbols),
                "unknown_value_symbols": unknown_value_symbols,
                "denominator_market_value": str(denominator) if denominator is not None else None,
                "sectors": [
                    {
                        "sector_code": code,
                        "sector_name": name,
                        "market_value": str(value),
                        "weight_pct": str((value / denominator * 100).quantize(Decimal("0.0001")))
                        if denominator is not None and denominator > 0 else None,
                    }
                    for (code, name), value in sorted(sector_values.items())
                ],
                "note": "Bobot sektor memakai total market value saham, tidak termasuk kas. Klasifikasi harus IDX-IC, approved, dan efektif pada tanggal valuasi.",
            }

        return {
            "portfolio_id": portfolio_id,
            "source": source,
            "latest_market_date": str(latest_market_date) if latest_market_date else None,
            "market_data_complete": complete,
            "cash": str(cash),
            "opening_cash": str(account["opening_cash"]),
            "deposits": str(deposits),
            "withdrawals": str(withdrawals),
            "net_contributions": str(net_contributions),
            "positions": positions,
            "position_count": len(positions),
            "total_cost_basis": str(cost_basis),
            "total_market_value": str(market_value) if complete else None,
            "realized_pnl": str(realized),
            "unrealized_pnl": str(unrealized) if complete else None,
            "total_pnl": str(total_pnl) if total_pnl is not None else None,
            "return_pct": str(return_pct) if return_pct is not None else None,
            "fees_paid": str(fees),
            "equity": str(equity) if equity is not None else None,
            "concentration": concentration,
            "performance_history": {
                "available": False,
                "reason": "Belum ada snapshot valuasi portofolio historis; drawdown dan time-weighted return tidak dihitung.",
            },
            "dividends": {
                "available": True,
                "cash_received": str(cash_flows["dividends"]),
                "note": "Dividen dicatat manual sebagai arus kas DIVIDEND; bukti pembayaran harus disimpan oleh pengguna di note/evidence workflow.",
            },
            "sector_allocation": sector_allocation,
            "status": "historical_snapshot",
            "calculation_note": "Return dihitung terhadap modal bersih (opening cash + deposit - withdrawal), bukan time-weighted return. Dividen yang dicatat sebagai DIVIDEND masuk ke P/L, bukan modal eksternal.",
        }


def performance_history(user_id, portfolio_id, source, limit=250):
    """Rekonstruksi equity historis dari ledger dan candle sumber terpilih."""
    from collections import defaultdict
    from zoneinfo import ZoneInfo

    jakarta = ZoneInfo("Asia/Jakarta")
    with get_engine().connect().execution_options(isolation_level="REPEATABLE READ") as connection, localcontext() as context:
        context.prec = 60
        account = connection.execute(
            text("SELECT id, opening_cash, created_at FROM portfolio WHERE id=:pid AND user_id=:uid"),
            {"pid": portfolio_id, "uid": user_id},
        ).mappings().first()
        if account is None:
            raise HTTPException(404, "Portofolio tidak ditemukan")

        transaction_rows = connection.execute(text("""
            SELECT id, created_at, symbol, side, quantity, fee, gross, realized_pnl, reversal_of
            FROM portfolio_transaction
            WHERE portfolio_id=:pid ORDER BY created_at, id
        """), {"pid": portfolio_id}).mappings().all()
        cash_rows = connection.execute(text("""
            SELECT id, created_at, direction, amount, reversal_of
            FROM portfolio_cash_entry
            WHERE portfolio_id=:pid ORDER BY created_at, id
        """), {"pid": portfolio_id}).mappings().all()
        if len(transaction_rows) + len(cash_rows) > 100_000:
            raise HTTPException(422, "Ledger terlalu besar untuk rekonstruksi satu permintaan")

        symbols = sorted({row["symbol"] for row in transaction_rows})
        if len(symbols) > 100:
            raise HTTPException(422, "Maksimum 100 simbol perhitungan histori portofolio")
        if not symbols:
            return {
                "portfolio_id": portfolio_id, "source": source, "points": [],
                "coverage": {"sessions": 0, "complete_sessions": 0, "incomplete_sessions": 0},
                "time_weighted_return_pct": None, "annualized_volatility_pct": None,
                "maximum_drawdown_pct": None, "status": "no_transaction_history",
            }

        symbol_params = {f"symbol_{i}": symbol for i, symbol in enumerate(symbols)}
        symbol_placeholders = ", ".join(f":symbol_{i}" for i in range(len(symbols)))
        price_rows = connection.execute(text(f"""
            WITH ranked AS (
                SELECT symbol, market_date, close_price,
                       ROW_NUMBER() OVER (PARTITION BY symbol ORDER BY market_date DESC, id DESC) AS rn
                FROM market_close
                WHERE source=:source AND symbol IN ({symbol_placeholders})
            )
            SELECT symbol, market_date, close_price
            FROM ranked WHERE rn <= 500
            ORDER BY market_date, symbol
        """), {"source": source, **symbol_params}).mappings().all()

        prices = defaultdict(dict)
        market_dates = set()
        for row in price_rows:
            prices[row["market_date"]][row["symbol"]] = row["close_price"]
            market_dates.add(row["market_date"])
        created_local_date = account["created_at"].astimezone(jakarta).date()
        dates = sorted(d for d in market_dates if d >= created_local_date)
        if not dates:
            return {
                "portfolio_id": portfolio_id, "source": source, "points": [],
                "coverage": {"sessions": 0, "complete_sessions": 0, "incomplete_sessions": 0},
                "time_weighted_return_pct": None, "annualized_volatility_pct": None,
                "maximum_drawdown_pct": None, "status": "no_matching_price_history",
            }

        transactions_by_id = {row["id"]: row for row in transaction_rows}
        events = []
        for row in transaction_rows:
            events.append((row["created_at"], row["id"], "trade", row))
        for row in cash_rows:
            events.append((row["created_at"], row["id"], "cash", row))
        events.sort(key=lambda item: (item[0], item[1], item[2]))

        def local_date(timestamp):
            return timestamp.astimezone(jakarta).date()

        cash_by_id = {row["id"]: row for row in cash_rows}
        cash_flow_by_date = defaultdict(lambda: Decimal("0"))
        for row in cash_rows:
            flow = row["amount"]
            if row["reversal_of"] is not None:
                original = cash_by_id.get(row["reversal_of"])
                if original is None:
                    raise HTTPException(409, "Ledger reversal kas tidak memiliki transaksi asal")
                flow = (-flow if original["direction"] == "DEPOSIT" else flow) if original["direction"] in ("DEPOSIT", "WITHDRAW") else Decimal("0")
            else:
                flow = flow if row["direction"] == "DEPOSIT" else (-flow if row["direction"] == "WITHDRAW" else Decimal("0"))
            cash_flow_by_date[local_date(row["created_at"])] += flow

        cash = account["opening_cash"]
        positions = {}
        realized_pnl = Decimal("0")
        event_index = 0
        points = []
        all_complete = True
        previous_equity = None
        daily_returns = []

        for market_date in dates:
            while event_index < len(events) and local_date(events[event_index][0]) <= market_date:
                _, _, kind, row = events[event_index]
                if kind == "cash":
                    if row["reversal_of"] is None:
                        cash += row["amount"] if row["direction"] in ("DEPOSIT", "DIVIDEND") else -row["amount"]
                    else:
                        original = cash_by_id.get(row["reversal_of"])
                        if original is None:
                            raise HTTPException(409, "Ledger reversal kas tidak memiliki transaksi asal")
                        cash += -row["amount"] if original["direction"] in ("DEPOSIT", "DIVIDEND") else row["amount"]
                else:
                    qty, basis = positions.get(row["symbol"], (0, Decimal("0")))
                    if row["reversal_of"] is None:
                        if row["side"] == "BUY":
                            total = row["gross"] + row["fee"]
                            cash -= total
                            positions[row["symbol"]] = (qty + row["quantity"], basis + total)
                        else:
                            removed_cost = row["gross"] - row["fee"] - row["realized_pnl"]
                            cash += row["gross"] - row["fee"]
                            positions[row["symbol"]] = (qty - row["quantity"], basis - removed_cost)
                            realized_pnl += row["realized_pnl"]
                    else:
                        original = transactions_by_id.get(row["reversal_of"])
                        if original is None:
                            raise HTTPException(409, "Ledger reversal saham tidak memiliki transaksi asal")
                        original_total = original["gross"] + original["fee"]
                        if original["side"] == "BUY":
                            cash += original_total
                            positions[row["symbol"]] = (qty - original["quantity"], basis - original_total)
                        else:
                            proceeds = original["gross"] - original["fee"]
                            restored_cost = proceeds - original["realized_pnl"]
                            cash -= proceeds
                            positions[row["symbol"]] = (qty + original["quantity"], basis + restored_cost)
                            realized_pnl -= original["realized_pnl"]
                event_index += 1

            market_value = Decimal("0")
            missing_symbols = []
            held_count = 0
            for symbol, (quantity, _) in positions.items():
                if quantity <= 0:
                    continue
                held_count += 1
                close = prices[market_date].get(symbol)
                if close is None:
                    missing_symbols.append(symbol)
                else:
                    market_value += money(close * quantity)

            complete = not missing_symbols
            equity = cash + market_value if complete else None
            flow = cash_flow_by_date[market_date]
            daily_return = None
            if complete and previous_equity is not None:
                if previous_equity > 0:
                    candidate_return = (equity - flow) / previous_equity - 1
                    if candidate_return > -1:
                        daily_return = candidate_return
                        daily_returns.append(daily_return)
                    else:
                        all_complete = False
                else:
                    all_complete = False
            elif not complete:
                all_complete = False
            previous_equity = equity if complete else None

            points.append({
                "market_date": market_date.isoformat(),
                "cash": str(cash),
                "market_value": str(market_value) if complete else None,
                "equity": str(equity) if equity is not None else None,
                "external_cash_flow": str(flow),
                "daily_return_pct": str((daily_return * 100).quantize(Decimal("0.0001"))) if daily_return is not None else None,
                "held_positions": held_count,
                "missing_price_symbols": missing_symbols,
                "complete": complete,
            })

        if len(points) > 1 and any(not point["complete"] for point in points):
            all_complete = False
        twr = annualized_volatility = max_drawdown = None
        if all_complete and len(daily_returns) >= 1:
            index_value = Decimal("1")
            peak = Decimal("1")
            worst_drawdown = Decimal("0")
            for value in daily_returns:
                index_value *= (Decimal("1") + value)
                peak = max(peak, index_value)
                drawdown = index_value / peak - 1
                worst_drawdown = min(worst_drawdown, drawdown)
            twr = (index_value - 1) * 100
            max_drawdown = worst_drawdown * 100
            if len(daily_returns) >= 2:
                returns_float = [float(value) for value in daily_returns]
                from statistics import pstdev
                annualized_volatility = Decimal(str(pstdev(returns_float) * (252 ** 0.5) * 100))

        complete_count = sum(1 for point in points if point["complete"])
        return {
            "portfolio_id": portfolio_id,
            "source": source,
            "timezone": "Asia/Jakarta",
            "history_limit_per_symbol": 500,
            "coverage": {
                "sessions": len(points),
                "complete_sessions": complete_count,
                "incomplete_sessions": len(points) - complete_count,
                "complete": all_complete,
            },
            "time_weighted_return_pct": str(twr.quantize(Decimal("0.0001"))) if twr is not None else None,
            "annualized_volatility_pct": str(annualized_volatility.quantize(Decimal("0.0001"))) if annualized_volatility is not None else None,
            "maximum_drawdown_pct": str(max_drawdown.quantize(Decimal("0.0001"))) if max_drawdown is not None else None,
            "realized_pnl_through_latest_market_date": str(realized_pnl),
            "points": points[-limit:],
            "status": "historical_reconstruction_review",
            "limitations": [
                "Ledger events are assigned to the IDX session using Asia/Jakarta calendar date; intraday execution time versus market close is not reconstructed.",
                "A session is incomplete when any held symbol lacks a same-session close; no forward-fill or zero-price substitution is used.",
                "Corporate actions, unrecorded dividends, ticker changes, and delistings are not reconstructed; manually recorded DIVIDEND cash entries are included.",
                "Historical prices are limited to the latest 500 rows per symbol for the selected source.",
                "TWR and drawdown are withheld if any session in the reconstructed range is incomplete."
            ],
        }


def risk_exposure(user_id, portfolio_id, source, lookback=250):
    """Historical risk exposure berbasis bobot posisi saat ini dan return harian tersinkron."""
    from collections import defaultdict
    from statistics import pstdev

    with get_engine().connect().execution_options(isolation_level="REPEATABLE READ") as connection, localcontext() as context:
        context.prec = 60
        account = connection.execute(
            text("SELECT id, cash FROM portfolio WHERE id=:pid AND user_id=:uid"),
            {"pid": portfolio_id, "uid": user_id},
        ).mappings().first()
        if account is None:
            raise HTTPException(404, "Portofolio tidak ditemukan")
        positions = connection.execute(text("""
            SELECT symbol, quantity, cost_basis
            FROM portfolio_position
            WHERE portfolio_id=:pid AND quantity > 0
            ORDER BY symbol
        """), {"pid": portfolio_id}).mappings().all()
        if not positions:
            return {
                "portfolio_id": portfolio_id, "source": source, "lookback_sessions": 0,
                "coverage": {"common_return_sessions": 0, "required_return_sessions": 60},
                "market_value": "0", "cash": str(account["cash"]),
                "stock_weights": [], "correlation": [],
                "historical_var_95_pct": None, "historical_var_99_pct": None,
                "expected_shortfall_95_pct": None, "annualized_volatility_pct": None,
                "status": "no_open_positions",
            }
        if len(positions) > 100:
            raise HTTPException(422, "Maksimum 100 posisi untuk analisis risiko")
        params = {f"symbol_{i}": row["symbol"] for i, row in enumerate(positions)}
        placeholders = ", ".join(f":symbol_{i}" for i in range(len(positions)))
        rows = connection.execute(text(f"""
            WITH ranked AS (
                SELECT symbol, market_date, close_price,
                       ROW_NUMBER() OVER (PARTITION BY symbol ORDER BY market_date DESC, id DESC) AS rn
                FROM market_close
                WHERE source=:source AND symbol IN ({placeholders})
            )
            SELECT symbol, market_date, close_price
            FROM ranked WHERE rn <= :lookback
            ORDER BY market_date, symbol
        """), {"source": source, "lookback": lookback + 1, **params}).mappings().all()

        prices = defaultdict(dict)
        for row in rows:
            prices[row["market_date"]][row["symbol"]] = row["close_price"]
        symbols = [row["symbol"] for row in positions]
        latest_prices = {}
        for symbol in symbols:
            available = [(day, values[symbol]) for day, values in prices.items() if symbol in values]
            if available:
                latest_prices[symbol] = max(available, key=lambda item: item[0])[1]

        missing_latest = [symbol for symbol in symbols if symbol not in latest_prices]
        if missing_latest:
            return {
                "portfolio_id": portfolio_id, "source": source,
                "lookback_sessions": lookback,
                "coverage": {"common_return_sessions": 0, "required_return_sessions": 60},
                "missing_latest_price_symbols": missing_latest,
                "market_value": None, "cash": str(account["cash"]),
                "stock_weights": [], "correlation": [],
                "historical_var_95_pct": None, "historical_var_99_pct": None,
                "expected_shortfall_95_pct": None, "annualized_volatility_pct": None,
                "status": "incomplete_latest_prices",
            }

        values = {}
        total_market_value = Decimal("0")
        for row in positions:
            value = money(latest_prices[row["symbol"]] * row["quantity"])
            values[row["symbol"]] = value
            total_market_value += value
        if total_market_value <= 0:
            raise HTTPException(422, "Nilai pasar posisi harus positif")

        weights = {symbol: value / total_market_value for symbol, value in values.items()}
        price_dates = sorted(prices)
        returns_by_symbol = {symbol: {} for symbol in symbols}
        for symbol in symbols:
            previous = None
            for day in price_dates:
                current = prices[day].get(symbol)
                if current is None:
                    previous = None
                    continue
                if previous is not None and previous > 0:
                    returns_by_symbol[symbol][day] = current / previous - 1
                previous = current

        common_dates = sorted(set.intersection(*[
            set(returns_by_symbol[symbol]) for symbol in symbols
        ])) if symbols else []
        portfolio_returns = []
        for day in common_dates:
            portfolio_returns.append(sum(
                (weights[symbol] * returns_by_symbol[symbol][day] for symbol in symbols),
                Decimal("0"),
            ))

        def quantile(values_list, probability):
            ordered = sorted(values_list)
            if not ordered:
                return None
            index = max(0, min(len(ordered) - 1, int((len(ordered) - 1) * probability)))
            return ordered[index]

        risk_ready = len(portfolio_returns) >= 60
        var95 = var99 = es95 = annual_vol = None
        if risk_ready:
            loss_returns = sorted(portfolio_returns)
            var95 = -quantile(loss_returns, Decimal("0.05")) * 100
            var99 = -quantile(loss_returns, Decimal("0.01")) * 100
            tail_count = max(1, int(len(loss_returns) * 0.05))
            es95 = -(sum(loss_returns[:tail_count], Decimal("0")) / tail_count) * 100
            annual_vol = Decimal(str(pstdev([float(value) for value in portfolio_returns]) * (252 ** 0.5) * 100))

        correlation_rows = []
        for i, symbol_a in enumerate(symbols):
            for symbol_b in symbols[i + 1:]:
                paired = [
                    (returns_by_symbol[symbol_a][day], returns_by_symbol[symbol_b][day])
                    for day in common_dates
                ]
                correlation = None
                if len(paired) >= 60:
                    xs = [float(pair[0]) for pair in paired]
                    ys = [float(pair[1]) for pair in paired]
                    mean_x = sum(xs) / len(xs)
                    mean_y = sum(ys) / len(ys)
                    cov = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys))
                    denom = (sum((x - mean_x) ** 2 for x in xs) * sum((y - mean_y) ** 2 for y in ys)) ** 0.5
                    correlation = cov / denom if denom else None
                correlation_rows.append({
                    "symbol_a": symbol_a, "symbol_b": symbol_b,
                    "observations": len(paired), "correlation": round(correlation, 6) if correlation is not None else None,
                })

        return {
            "portfolio_id": portfolio_id,
            "source": source,
            "lookback_sessions": lookback,
            "market_value": str(total_market_value),
            "cash": str(account["cash"]),
            "stock_weights": [
                {"symbol": symbol, "market_value": str(values[symbol]),
                 "weight_pct": str((weights[symbol] * 100).quantize(Decimal("0.0001")))}
                for symbol in symbols
            ],
            "coverage": {
                "common_return_sessions": len(common_dates),
                "required_return_sessions": 60,
                "ready": risk_ready,
            },
            "historical_var_95_pct": str(var95.quantize(Decimal("0.0001"))) if var95 is not None else None,
            "historical_var_99_pct": str(var99.quantize(Decimal("0.0001"))) if var99 is not None else None,
            "expected_shortfall_95_pct": str(es95.quantize(Decimal("0.0001"))) if es95 is not None else None,
            "annualized_volatility_pct": str(annual_vol.quantize(Decimal("0.0001"))) if annual_vol is not None else None,
            "correlation": correlation_rows,
            "status": "historical_risk_review" if risk_ready else "insufficient_common_history",
            "methodology": {
                "portfolio_weights": "Current stock market values, normalized to 100% of invested stocks; cash excluded from risky-asset weights.",
                "return_model": "Static current weights applied to same-date historical daily close-to-close returns.",
                "var": "Historical empirical quantile; no parametric distribution assumption.",
                "expected_shortfall": "Mean of worst 5% observed portfolio daily returns.",
                "limitations": [
                    "This is a current-weight historical shock analysis, not a backtested time-varying portfolio risk series.",
                    "Requires at least 60 common daily return observations; no forward-fill or synthetic returns.",
                    "Uses unadjusted provider close prices; corporate actions and dividends are not normalized.",
                    "No sector or factor classification is inferred.",
                    "Cash is excluded from stock-risk weights; total portfolio risk contribution from cash is not modeled."
                ],
            },
        }
