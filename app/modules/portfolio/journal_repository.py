"""Persisted, owner-scoped notes for portfolio transactions."""
import json

from fastapi import HTTPException
from sqlalchemy import text

from app.db.connection import get_engine
from .repository import owned, serialize


def journal_entries(user_id, portfolio_id, limit, offset):
    with get_engine().connect() as connection:
        owned(connection, user_id, portfolio_id)
        rows = connection.execute(text("""
            SELECT t.id, t.symbol, t.side, t.quantity, t.price, t.fee, t.gross,
                   t.realized_pnl, t.created_at,
                   j.id AS journal_id, j.thesis, j.setup, j.execution_notes,
                   j.emotion, j.lesson, COALESCE(j.tags, '[]'::jsonb) AS tags,
                   j.created_at AS journal_created_at,
                   j.updated_at AS journal_updated_at
            FROM portfolio_transaction t
            LEFT JOIN portfolio_trade_journal j
              ON j.portfolio_id=t.portfolio_id AND j.transaction_id=t.id
             AND j.user_id=:uid
            WHERE t.portfolio_id=:pid
            ORDER BY t.created_at DESC, t.id DESC
            LIMIT :lim OFFSET :off
        """), {"uid": user_id, "pid": portfolio_id, "lim": limit, "off": offset}).mappings().all()
        return [serialize(row) for row in rows]


def save_journal_entry(user_id, portfolio_id, transaction_id, payload):
    with get_engine().begin() as connection:
        owned(connection, user_id, portfolio_id, lock=True)
        exists = connection.execute(text("""
            SELECT id FROM portfolio_transaction
            WHERE id=:tid AND portfolio_id=:pid
        """), {"tid": transaction_id, "pid": portfolio_id}).scalar_one_or_none()
        if exists is None:
            raise HTTPException(404, "Transaksi tidak ditemukan")
        row = connection.execute(text("""
            INSERT INTO portfolio_trade_journal
                (portfolio_id, transaction_id, user_id, thesis, setup,
                 execution_notes, emotion, lesson, tags)
            VALUES
                (:pid, :tid, :uid, :thesis, :setup,
                 :execution_notes, :emotion, :lesson, CAST(:tags AS jsonb))
            ON CONFLICT (portfolio_id, transaction_id)
            DO UPDATE SET
                thesis=EXCLUDED.thesis,
                setup=EXCLUDED.setup,
                execution_notes=EXCLUDED.execution_notes,
                emotion=EXCLUDED.emotion,
                lesson=EXCLUDED.lesson,
                tags=EXCLUDED.tags,
                updated_at=now()
            RETURNING id, transaction_id, thesis, setup, execution_notes,
                      emotion, lesson, tags, created_at, updated_at
        """), {
            "pid": portfolio_id, "tid": transaction_id, "uid": user_id,
            "thesis": payload.thesis, "setup": payload.setup,
            "execution_notes": payload.execution_notes, "emotion": payload.emotion,
            "lesson": payload.lesson, "tags": json.dumps(payload.tags),
        }).mappings().one()
        return serialize(row)


def delete_journal_entry(user_id, portfolio_id, transaction_id):
    with get_engine().begin() as connection:
        owned(connection, user_id, portfolio_id, lock=True)
        result = connection.execute(text("""
            DELETE FROM portfolio_trade_journal
            WHERE portfolio_id=:pid AND transaction_id=:tid AND user_id=:uid
        """), {"pid": portfolio_id, "tid": transaction_id, "uid": user_id})
        if result.rowcount == 0:
            raise HTTPException(404, "Catatan jurnal tidak ditemukan")
        return {"deleted": True, "transaction_id": transaction_id}
