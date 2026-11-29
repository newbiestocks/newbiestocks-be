"""Read-only smoke check of the stored Market Intelligence formula."""
import argparse
import json
from datetime import datetime, timedelta, timezone

from app.modules.market.intelligence import count_signals, list_signals


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--signal', choices=['BUY', 'HOLD', 'SELL', 'NO SIGNAL'])
    parser.add_argument('--limit', type=int, choices=range(1, 201), default=10)
    parser.add_argument('--offset', type=int, default=0)
    args = parser.parse_args()
    if args.offset < 0: parser.error('offset harus >=0')
    today = datetime.now(timezone(timedelta(hours=7))).date()
    filters = dict(signal_date=today, signal=args.signal, source='bei.public.eod', latest=True)
    total = count_signals(**filters)
    rows = list_signals(**filters, limit=args.limit, offset=args.offset)
    print(json.dumps({'formula': 'market.signals', 'total': total, 'returned': len(rows),
                      'offset': args.offset, 'rows': rows}, default=str, ensure_ascii=False))


if __name__ == '__main__':
    main()
