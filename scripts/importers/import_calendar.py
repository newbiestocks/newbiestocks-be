"""Impor kalender lokal dari sumber yang pengguna berhak gunakan."""
import argparse
import csv
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit

from sqlalchemy import text


REQUIRED_COLUMNS = {"title", "region", "scheduled_at", "importance", "source", "source_url"}
MAX_ROWS = 10000


def parse_calendar_csv(path):
    """Validasi seluruh CSV sebelum membuka transaksi database."""
    rows = []
    seen = set()
    with path.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        headers = set(reader.fieldnames or [])
        missing = REQUIRED_COLUMNS - headers
        if missing:
            raise ValueError("Kolom wajib tidak ada: " + ", ".join(sorted(missing)))
        unknown = headers - REQUIRED_COLUMNS
        if unknown:
            raise ValueError("Kolom tidak dikenal: " + ", ".join(sorted(unknown)))

        for number, row in enumerate(reader, start=2):
            try:
                title = (row.get("title") or "").strip()
                region = (row.get("region") or "").strip()
                source = (row.get("source") or "").strip()
                url = (row.get("source_url") or "").strip()
                importance = (row.get("importance") or "").strip().lower()
                scheduled = datetime.fromisoformat(
                    (row.get("scheduled_at") or "").strip().replace("Z", "+00:00")
                )
                parsed = urlsplit(url)

                if not title or len(title) > 200:
                    raise ValueError("judul wajib diisi dan maksimal 200 karakter")
                if not region or len(region) > 80:
                    raise ValueError("wilayah wajib diisi dan maksimal 80 karakter")
                if not source or len(source) > 100:
                    raise ValueError("sumber wajib diisi dan maksimal 100 karakter")
                if importance not in ("low", "medium", "high"):
                    raise ValueError("importance harus low, medium, atau high")
                if scheduled.utcoffset() is None or not 1900 <= scheduled.year <= 9998:
                    raise ValueError("scheduled_at wajib ISO-8601 berzona waktu dengan tahun valid")
                if (
                    any(char.isspace() or ord(char) < 32 for char in url)
                    or parsed.scheme not in ("http", "https")
                    or not parsed.hostname
                    or parsed.username is not None
                    or parsed.password is not None
                    or len(url) > 2048
                ):
                    raise ValueError("URL sumber wajib berupa URL HTTP(S) valid")

                key = (url, scheduled, title)
                if key in seen:
                    continue
                seen.add(key)
                rows.append({
                    "title": title,
                    "region": region,
                    "scheduled_at": scheduled,
                    "importance": importance,
                    "source": source,
                    "source_url": url,
                })
                if len(rows) > MAX_ROWS:
                    raise ValueError(f"maksimal {MAX_ROWS} peristiwa unik per impor")
            except (KeyError, ValueError, TypeError, AttributeError) as exc:
                raise ValueError(f"Baris {number} tidak valid: {exc}") from None

    if not rows:
        raise ValueError("CSV kosong atau tidak memiliki peristiwa unik")
    return rows


def insert_calendar_rows(rows):
    """Simpan semua peristiwa dalam satu transaksi; duplikat database dilewati."""
    from app.db.connection import get_engine

    statement = text("""
        INSERT INTO calendar_event
            (title,region,scheduled_at,importance,source,source_url)
        VALUES
            (:title,:region,:scheduled_at,:importance,:source,:source_url)
        ON CONFLICT (source_url,scheduled_at,title) DO NOTHING
    """)
    with get_engine().begin() as connection:
        inserted = sum(connection.execute(statement, row).rowcount for row in rows)
    return inserted


def main(argv=None):
    parser = argparse.ArgumentParser(description="Impor kalender peristiwa dari CSV.")
    parser.add_argument("file", type=Path, help="CSV: title,region,scheduled_at,importance,source,source_url")
    parser.add_argument("--dry-run", action="store_true", help="Validasi dan ringkas tanpa koneksi atau perubahan database")
    args = parser.parse_args(argv)

    try:
        rows = parse_calendar_csv(args.file)
    except (OSError, ValueError) as exc:
        raise SystemExit(str(exc)) from None

    print(f"Validasi berhasil: {len(rows)} peristiwa unik.")
    if args.dry_run:
        print("DRY RUN: tidak ada koneksi atau perubahan database.")
        return 0

    inserted = insert_calendar_rows(rows)
    print(f"{inserted} peristiwa ditambahkan; {len(rows) - inserted} duplikat dilewati.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
