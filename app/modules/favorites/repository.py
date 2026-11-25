"""Query favorites selalu dibatasi oleh identitas sesi."""
from sqlalchemy import text
from app.db.connection import get_engine

def list_favorites(user_id, limit, offset):
    with get_engine().connect() as connection:
        rows = connection.execute(text("SELECT symbol, created_at FROM trx_user_favorite WHERE user_id=:user_id ORDER BY created_at DESC, symbol LIMIT :limit OFFSET :offset"), {"user_id": user_id, "limit": limit, "offset": offset}).mappings().all()
        return [dict(row) for row in rows]

def add_favorite(user_id, symbol):
    with get_engine().begin() as connection:
        row = connection.execute(text("INSERT INTO trx_user_favorite(user_id, symbol) VALUES (:user_id, :symbol) ON CONFLICT DO NOTHING RETURNING symbol"), {"user_id": user_id, "symbol": symbol}).first()
        return row is not None

def remove_favorite(user_id, symbol):
    with get_engine().begin() as connection:
        return connection.execute(text("DELETE FROM trx_user_favorite WHERE user_id=:user_id AND symbol=:symbol"), {"user_id": user_id, "symbol": symbol}).rowcount > 0
