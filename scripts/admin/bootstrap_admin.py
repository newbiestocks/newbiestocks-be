"""Bootstrap Super Admin pertama secara lokal setelah verifikasi sandi."""
from getpass import getpass
from sqlalchemy.exc import SQLAlchemyError
from pydantic import ValidationError
from app.modules.admin.repository import BootstrapError, bootstrap_first_admin

def main():
    email = input('Email akun yang akan menjadi Super Admin: ').strip().lower()
    password = getpass('Sandi akun tersebut: ')
    try:
        bootstrap_first_admin(email, password)
    except BootstrapError as exc:
        raise SystemExit(str(exc)) from None
    except (SQLAlchemyError, ValidationError):
        raise SystemExit('Database tidak siap untuk bootstrap.') from None
    print('Super Admin pertama berhasil ditetapkan.')

if __name__ == '__main__':
    main()
