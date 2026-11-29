"""Backfill only missing BEI opening prices from verified local workbooks."""
import argparse
import re
from datetime import datetime
from pathlib import Path

from sqlalchemy import text
from app.db.connection import get_engine
from .import_bei_eod_summary import parse_file


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    parser.add_argument('--apply', action='store_true', help='Isi hanya open_price yang masih kosong.')
    args = parser.parse_args()
    files = sorted(args.folder.glob('Ringkasan Saham-*.xlsx'))
    rows = []
    for path in files:
        match = re.fullmatch(r'Ringkasan Saham-(\d{8})\.xlsx', path.name)
        if not match:
            continue
        market_date = datetime.strptime(match.group(1), '%Y%m%d').date()
        parsed, rejected = parse_file(path, market_date)
        if rejected or not parsed:
            raise ValueError(f'{path.name}: file kosong atau ada baris ditolak; tidak ada perubahan.')
        rows.extend(parsed)
    if not rows:
        raise ValueError('Tidak ada workbook yang cocok.')
    keys = [(row['market_date'], row['symbol']) for row in rows]
    if len(keys) != len(set(keys)):
        raise ValueError('Data tanggal dan kode bursa duplikat dalam workbook.')
    compare = ('high_price', 'low_price', 'close_price', 'change_value', 'volume', 'transaction_value', 'frequency')
    engine = get_engine()
    with engine.begin() as connection:
        if not args.apply:
            connection.execute(text('SET TRANSACTION READ ONLY'))
        dates = sorted({row['market_date'] for row in rows})
        stored = connection.execute(text("""SELECT symbol, market_date, high_price, low_price, close_price,
            change_value, volume, transaction_value, frequency FROM bei_eod_summary
            WHERE source='bei.public.eod' AND market_date = ANY(:dates)"""), {'dates': dates}).mappings()
        existing = {(item['market_date'], item['symbol']): item for item in stored}
        mismatches = sum(1 for row in rows if (row['market_date'], row['symbol']) not in existing or any(
            row[key] != existing[(row['market_date'], row['symbol'])][key] for key in compare))
        extras = set(existing) - set(keys)
        if mismatches or extras:
            raise ValueError(f'Data berbeda atau hilang: {mismatches}; baris database tanpa pasangan: {len(extras)}. Tidak ada perubahan.')
        priced = [row for row in rows if row['open_price'] is not None]
        print(f'Workbook: {len(dates)} tanggal, {len(rows)} baris cocok; {len(priced)} harga pembukaan tersedia.')
        if args.apply:
            result = connection.execute(text("""UPDATE bei_eod_summary SET open_price=:open_price
                WHERE market_date=:market_date AND symbol=:symbol AND source='bei.public.eod' AND open_price IS NULL"""), priced)
            print(f'Harga pembukaan diisi: {result.rowcount} baris.')
        else:
            print('DRY-RUN: tidak ada perubahan database.')


if __name__ == '__main__':
    main()
