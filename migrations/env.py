"""Hubungkan Alembic ke database environment aktif."""
from alembic import context  # Konteks migrasi Alembic.
from app.db.connection import get_engine  # Engine memakai konfigurasi yang sama dengan API.

config = context.config  # Pengaturan Alembic.
target_metadata = None  # Model akan ditambahkan bersama fitur terkait.

def run_migrations_offline():
    context.configure(url=get_engine().url.render_as_string(hide_password=False), target_metadata=target_metadata, literal_binds=True)  # Hasilkan SQL tanpa koneksi.
    with context.begin_transaction():
        context.run_migrations()  # Jalankan revisi dalam transaksi.

def run_migrations_online():
    with get_engine().connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)  # Gunakan koneksi aktual.
        with context.begin_transaction():
            context.run_migrations()  # Jalankan revisi yang belum diterapkan.

if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()

