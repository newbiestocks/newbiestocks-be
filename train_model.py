"""Pelatihan baseline riset di luar proses web; tidak menghasilkan sinyal."""
import argparse
import hashlib
import json
import re
from datetime import datetime, timezone
from pydantic import ValidationError
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from app.modules.models import repository, training

parser = argparse.ArgumentParser(description='Latih baseline riset dengan data point-in-time dan holdout waktu.')
parser.add_argument('--symbol', required=True)
parser.add_argument('--source', required=True)
parser.add_argument('--version', required=True)
parser.add_argument('--cutoff', help='Timestamp ISO 8601 dengan zona waktu; default sekarang UTC')
args = parser.parse_args()
symbol = args.symbol.strip().upper(); source = args.source.strip(); version = args.version.strip()
if not re.fullmatch(r'[A-Z0-9.^-]{1,16}', symbol) or not source or len(source) > 100 or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,63}',version):
    parser.error('Simbol, sumber atau versi tidak valid')
try:
    cutoff = datetime.fromisoformat(args.cutoff.replace('Z','+00:00')) if args.cutoff else datetime.now(timezone.utc)
    if cutoff.utcoffset() is None or cutoff > datetime.now(timezone.utc) or cutoff.year < 1900:
        raise ValueError('Cutoff harus memiliki zona waktu dan tidak di masa depan')
    rows = repository.load_prices(symbol, source, cutoff)
    artifact, evaluation = training.fit(rows, cutoff)
    manifest = [{'market_date':str(row['market_date']),'close_price':str(row['close_price']),'source_timestamp':row['source_timestamp'].isoformat(),'fetched_at':row['fetched_at'].isoformat()} for row in rows]
    canonical = lambda value: json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False)
    model = {'version':version,'model_type':'logistic_baseline','symbol':symbol,'source':source,'feature_version':training.FEATURE_VERSION,'cutoff':cutoff,'dataset_hash':hashlib.sha256(canonical(manifest).encode()).hexdigest(),'artifact_hash':hashlib.sha256(canonical(artifact).encode()).hexdigest(),'artifact':artifact,'evaluation':evaluation}
    repository.save_model(model)
except IntegrityError:
    raise SystemExit('Versi model sudah ada; tidak ditimpa.') from None
except (SQLAlchemyError, ValidationError):
    raise SystemExit('Database atau konfigurasi tidak siap.') from None
except (ValueError, OverflowError) as exc:
    raise SystemExit(f'Training tidak dijalankan: {exc}') from None
print('Model riset disimpan. Belum dikalibrasi atau diaktifkan sebagai prediksi.')
