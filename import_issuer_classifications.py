"""Import registry klasifikasi issuer IDX-IC sebagai pending; tidak mengaktifkan mapping."""
import argparse
import csv
import re
from datetime import date, datetime, timezone
from pathlib import Path

REQUIRED = {
    "symbol", "classification_system", "sector_code", "sector_name",
    "effective_from", "source_url", "available_at", "evidence_ref",
}
OPTIONAL = {"effective_to", "source_published_at"}


def parse_timestamp(value, field, line):
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        raise ValueError(f"Baris {line}: {field} harus ISO 8601") from None
    if parsed.utcoffset() is None:
        raise ValueError(f"Baris {line}: {field} wajib memiliki zona waktu")
    return parsed


def load_csv(path):
    records = []
    identities = set()
    with Path(path).open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        headers = set(reader.fieldnames or [])
        missing = REQUIRED - headers
        unknown = headers - REQUIRED - OPTIONAL
        if missing or unknown:
            raise ValueError(f"Header hilang={sorted(missing)}; header tidak dikenal={sorted(unknown)}")
        for line, raw in enumerate(reader, start=2):
            if len(records) >= 5000:
                raise ValueError("Maksimum 5000 baris per impor")
            symbol = (raw.get("symbol") or "").strip().upper()
            system = (raw.get("classification_system") or "").strip()
            code = (raw.get("sector_code") or "").strip()
            name = (raw.get("sector_name") or "").strip()
            source_url = (raw.get("source_url") or "").strip()
            evidence = (raw.get("evidence_ref") or "").strip()
            if not re.fullmatch(r"[A-Z0-9.^-]{1,16}", symbol):
                raise ValueError(f"Baris {line}: symbol tidak valid")
            if system != "IDX-IC":
                raise ValueError(f"Baris {line}: classification_system harus IDX-IC")
            if not code or len(code) > 30 or not name or len(name) > 120:
                raise ValueError(f"Baris {line}: sector_code/sector_name wajib valid")
            if not source_url.startswith("https://") or len(source_url) > 2048:
                raise ValueError(f"Baris {line}: source_url wajib HTTPS")
            if not evidence or len(evidence) > 255:
                raise ValueError(f"Baris {line}: evidence_ref wajib diisi")
            try:
                effective_from = date.fromisoformat(raw["effective_from"].strip())
                effective_to = date.fromisoformat(raw["effective_to"].strip()) if raw.get("effective_to", "").strip() else None
            except ValueError:
                raise ValueError(f"Baris {line}: effective date harus YYYY-MM-DD") from None
            if effective_to and effective_to < effective_from:
                raise ValueError(f"Baris {line}: effective_to sebelum effective_from")
            available_at = parse_timestamp(raw["available_at"].strip(), "available_at", line)
            if available_at is None:
                raise ValueError(f"Baris {line}: available_at wajib diisi")
            published_at = parse_timestamp(raw.get("source_published_at", "").strip(), "source_published_at", line)
            now = datetime.now(timezone.utc)
            if available_at > now:
                raise ValueError(f"Baris {line}: available_at tidak boleh di masa depan")
            if published_at and published_at > available_at:
                raise ValueError(f"Baris {line}: source_published_at setelah available_at")
            identity = (symbol, system, effective_from, source_url)
            if identity in identities:
                raise ValueError(f"Baris {line}: duplicate evidence identity")
            identities.add(identity)
            records.append({
                "symbol": symbol, "classification_system": system,
                "sector_code": code, "sector_name": name,
                "effective_from": effective_from, "effective_to": effective_to,
                "source_url": source_url, "source_published_at": published_at,
                "available_at": available_at, "evidence_ref": evidence,
            })
    return records


def main():
    parser = argparse.ArgumentParser(description="Import evidence klasifikasi IDX-IC sebagai pending review.")
    parser.add_argument("csv_file")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    try:
        records = load_csv(args.csv_file)
        if args.dry_run:
            print(f"Valid: {len(records)} baris. Tidak ada koneksi database atau perubahan data.")
            return
        from sqlalchemy import text
        from app.db.connection import get_engine
        inserted = 0
        with get_engine().begin() as connection:
            for row in records:
                result = connection.execute(text("""
                    INSERT INTO issuer_classification(
                        symbol, classification_system, sector_code, sector_name,
                        effective_from, effective_to, source_url, source_published_at,
                        available_at, evidence_ref, review_status
                    ) VALUES (
                        :symbol, :classification_system, :sector_code, :sector_name,
                        :effective_from, :effective_to, :source_url, :source_published_at,
                        :available_at, :evidence_ref, 'pending'
                    )
                    ON CONFLICT (symbol, classification_system, effective_from, source_url)
                    DO NOTHING
                """), row)
                inserted += max(result.rowcount, 0)
        print(f"Selesai: {inserted} klasifikasi pending ditambahkan; {len(records)-inserted} sudah ada.")
    except (OSError, ValueError) as exc:
        raise SystemExit(f"Import ditolak: {exc}") from None


if __name__ == "__main__":
    main()
