"""Buat akun lokal secara interaktif tanpa menampilkan password."""
from getpass import getpass
from sqlalchemy.exc import IntegrityError
from app.core.security import hash_password
from app.modules.auth import repository

email = input("Email akun: ").strip().lower()
if "@" not in email or len(email) > 254:
    raise SystemExit("Email tidak valid.")
password = getpass("Password (minimal 8 karakter): ")
if len(password) < 8 or len(password) > 1024:
    raise SystemExit("Password harus 8?1024 karakter.")
if password != getpass("Ulangi password: "):
    raise SystemExit("Password tidak cocok.")
try:
    repository.create_user(email, hash_password(password))
except IntegrityError:
    raise SystemExit("Email sudah terdaftar.")
print("Akun berhasil dibuat.")
