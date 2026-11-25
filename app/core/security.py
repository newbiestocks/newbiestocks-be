"""Hash password dan token menggunakan pustaka standar Python."""
import base64
import hashlib
import hmac
import secrets

ITERATIONS = 600_000  # Biaya PBKDF2 disimpan dalam hash untuk migrasi mendatang.

def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)  # Salt acak dan unik untuk setiap password.
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, ITERATIONS)
    return f"pbkdf2_sha256${ITERATIONS}${base64.b64encode(salt).decode()}${base64.b64encode(digest).decode()}"

def verify_password(password: str, encoded: str) -> bool:
    try:
        algorithm, rounds, salt, expected = encoded.split("$")
        if algorithm != "pbkdf2_sha256":
            return False
        digest = hashlib.pbkdf2_hmac("sha256", password.encode(), base64.b64decode(salt), int(rounds))
        return hmac.compare_digest(base64.b64encode(digest).decode(), expected)  # Perbandingan tahan timing.
    except (ValueError, TypeError):
        return False

def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()  # Token acak tidak disimpan mentah.
