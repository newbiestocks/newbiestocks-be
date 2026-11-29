"""CLI wrapper for shared RSS ingestion."""
import argparse
import sys
import httpx
from defusedxml import ElementTree
from sqlalchemy.exc import SQLAlchemyError
from app.modules.news.rss import (parse_feed, parse_date, provider_for_feed, fetch_feed, store, sync_feed)

def main():
    parser = argparse.ArgumentParser(description="Sinkronisasi headline dari RSS/Atom HTTPS publik.")
    parser.add_argument("--feed", action="append", required=True, help="URL RSS/Atom HTTPS; dapat diulang")
    parser.add_argument("--provider", help="Label sumber opsional; default dibuat stabil per host feed")
    args = parser.parse_args()
    if args.provider is not None and (len(args.provider.strip()) > 40 or not args.provider.strip()):
        parser.error("--provider harus 1–40 karakter sesuai skema database")
    total_valid = total_inserted = 0
    failures = []
    for url in args.feed:
        try:
            inserted, valid, provider = sync_feed(url, args.provider)
            total_valid += valid
            total_inserted += inserted
            print(f"{url} [{provider}]: {inserted} artikel baru; {valid} valid.")
        except (httpx.HTTPError, ValueError, OSError, ElementTree.ParseError, SQLAlchemyError) as exc:
            failures.append(url)
            print(f"{url}: gagal ({type(exc).__name__}).", file=sys.stderr)
    print(f"Selesai: {total_inserted} artikel baru dari {total_valid} headline valid; feed gagal={len(failures)}.")
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
