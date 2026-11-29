"""Authenticated read-only API for public BEI EOD summaries."""
import re
import tempfile
import traceback
import zipfile
from defusedxml import ElementTree as ET
from defusedxml.common import DefusedXmlException
from datetime import date, datetime
from pathlib import Path
from fastapi import APIRouter, Cookie, HTTPException, Query, Request
from starlette.concurrency import run_in_threadpool
from app.modules.admin import service as admin_service
from app.modules.auth.route import check_origin
from scripts.market.import_bei_eod_summary import ALIASES, normalize_header, parse_file, read_rows
from . import service
from .bei_eod_repository import insert_import_rows, list_dates, list_summaries

router = APIRouter(prefix="/api/v1/market/bei-eod", tags=["market-bei-eod"])

SOURCE_URL = 'https://www.idx.co.id/id/data-pasar/ringkasan-perdagangan/ringkasan-saham'
MAX_UPLOAD = 5 * 1024 * 1024


def parse_last_trade_date(value):
    if value is None or str(value).strip() in ('', '-'):
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    raw = str(value).strip()
    for pattern in ('%Y-%m-%d', '%d/%m/%Y', '%d-%m-%Y', '%d.%m.%Y'):
        try:
            return datetime.strptime(raw, pattern).date()
        except ValueError:
            pass
    match = re.fullmatch(r'(\d{1,2})\s+([A-Za-z]+)\s+(\d{4})', raw)
    months = {'jan': 1, 'feb': 2, 'mar': 3, 'apr': 4, 'mei': 5, 'may': 5,
              'jun': 6, 'jul': 7, 'agu': 8, 'agt': 8, 'aug': 8, 'sep': 9, 'okt': 10,
              'oct': 10, 'nov': 11, 'des': 12, 'dec': 12}
    if match and match.group(2).lower()[:3] in months:
        return date(int(match.group(3)), months[match.group(2).lower()[:3]], int(match.group(1)))
    raise ValueError('Format tanggal perdagangan terakhir tidak dikenali')


def parse_upload(content, extension, fallback_date):
    if fallback_date is None:
        raise ValueError('Pilih tanggal perdagangan sebelum import')
    if fallback_date.weekday() >= 5:
        raise ValueError('Sabtu dan Minggu adalah hari libur bursa; import untuk tanggal ini tidak diperbolehkan')
    if extension == 'xlsx':
        import io
        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            entries = archive.infolist()
            if len(entries) > 1000 or sum(item.file_size for item in entries) > 40 * 1024 * 1024:
                raise ValueError('Ukuran isi workbook terlalu besar')
            for entry in entries:
                name = entry.filename.lower()
                if any(part in name for part in ('vbaproject', 'externallinks/', 'embeddings/', 'activex/', 'connections.xml')):
                    raise ValueError('Workbook berisi makro, objek, atau tautan eksternal')
                if name.startswith('xl/worksheets/') and name.endswith('.xml'):
                    with archive.open(entry) as sheet:
                        count = 0
                        for _, element in ET.iterparse(sheet, events=('end',)):
                            local = element.tag.rsplit('}', 1)[-1]
                            if local == 'f':
                                raise ValueError('Workbook berisi rumus; gunakan file ekspor BEI asli')
                            if local == 'c':
                                count += 1
                                if count > 200000:
                                    raise ValueError('Isi worksheet terlalu besar')
                            element.clear()
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / ('upload.' + extension)
        path.write_bytes(content)
        raw_rows = read_rows(path)
        header_index = next((index for index, row in enumerate(raw_rows[:30])
                             if {normalize_header(value) for value in row} & ALIASES['symbol']), None)
        header_row = [normalize_header(value) for value in raw_rows[header_index]] if header_index is not None else []
        headers = set(header_row)
        if any(not headers.intersection(ALIASES[field]) for field in ('symbol', 'close_price', 'volume', 'frequency')):
            raise ValueError('Kolom ringkasan saham BEI tidak lengkap (kode, penutupan, volume, frekuensi)')
        if 'tanggal perdagangan terakhir' not in header_row:
            raise ValueError('Kolom Tanggal Perdagangan Terakhir tidak ditemukan; tanggal file tidak dapat dipastikan')
        last_trade_index = header_row.index('tanggal perdagangan terakhir')
        symbol_index = next(index for index, value in enumerate(header_row) if value in ALIASES['symbol'])
        last_trade_dates = []
        for row in raw_rows[header_index + 1:]:
            if symbol_index < len(row) and row[symbol_index] and last_trade_index < len(row):
                value = parse_last_trade_date(row[last_trade_index])
                if value:
                    last_trade_dates.append(value)
        if not last_trade_dates:
            raise ValueError('Tanggal perdagangan terakhir tidak tersedia; tanggal file tidak dapat dipastikan')
        latest_trade_date = max(last_trade_dates)
        if latest_trade_date != fallback_date:
            raise ValueError(f'Tanggal terbaru dalam file {latest_trade_date.isoformat()} tidak sesuai tanggal pilihan {fallback_date.isoformat()}')
        if extension == 'csv' and any(str(cell or '').lstrip().startswith(('=', '@')) for row in raw_rows for cell in row):
            raise ValueError('CSV berisi rumus atau perintah; gunakan file ekspor BEI asli')
        rows, rejected = parse_file(path, fallback_date)
    if len(rows) + len(rejected) > 10000:
        raise ValueError('Maksimal 10.000 baris per file')
    if not rows:
        raise ValueError('Tidak ada baris BEI EOD yang valid')
    dates = {row['market_date'] for row in rows}
    if len(dates) != 1 or (fallback_date and dates != {fallback_date}):
        raise ValueError('File harus berisi satu tanggal perdagangan yang sesuai pilihan')
    if len({row['symbol'] for row in rows}) != len(rows):
        raise ValueError('Terdapat kode saham duplikat dalam file')
    return rows, rejected


async def process_bei_eod_import(
    request: Request,
    extension: str,
    market_date: date | None,
    preview: bool,
    newbiestock_session: str | None,
):
    check_origin(request)
    admin_service.authorize(newbiestock_session, 'role.manage')
    content = bytearray()
    async for chunk in request.stream():
        content.extend(chunk)
        if len(content) > MAX_UPLOAD:
            raise HTTPException(413, 'Ukuran file maksimal 5 MB')
    try:
        rows, rejected = await run_in_threadpool(parse_upload, bytes(content), extension, market_date)
    except (ValueError, OSError, UnicodeError, zipfile.BadZipFile, KeyError, ET.ParseError, DefusedXmlException) as exc:
        raise HTTPException(422, f'File tidak dapat diproses: {exc}') from None
    result = {'valid': len(rows), 'rejected': len(rejected),
              'dates': sorted({row['market_date'] for row in rows}),
              'errors': [{'line': line, 'reason': reason} for line, reason in rejected[:20]]}
    if not preview:
        if rejected:
            raise HTTPException(422, 'Perbaiki baris yang ditolak sebelum mengimpor')
        inserted = await run_in_threadpool(insert_import_rows, rows, SOURCE_URL)
        result.update({'inserted': inserted, 'skipped': len(rows) - inserted})
    return {'data': result}


@router.post('/import')
async def import_bei_eod(
    request: Request,
    extension: str = Query(pattern='^(csv|xlsx)$'),
    market_date: date | None = None,
    preview: bool = True,
    newbiestock_session: str | None = Cookie(default=None),
):
    try:
        return await process_bei_eod_import(request, extension, market_date, preview, newbiestock_session)
    except HTTPException:
        raise
    except Exception as exc:
        # Simpan jenis dan lokasi error tanpa file, isi request, cookie, atau kredensial.
        import logging
        frames = traceback.extract_tb(exc.__traceback__)
        description = f"{type(exc).__name__}: " + ' > '.join(f'{Path(f.filename).name}:{f.lineno} {f.name}' for f in frames)
        logging.getLogger('uvicorn.error').error('Import BEI gagal: %s', description)
        try:
            log_dir = Path(__file__).resolve().parents[3] / 'logs'
            log_dir.mkdir(exist_ok=True)
            with (log_dir / 'bei-import-errors.log').open('a', encoding='utf-8') as log:
                log.write(description + '\n')
        except OSError:
            pass
        raise HTTPException(500, 'Impor gagal di server. Periksa log backend.') from None


@router.get("/dates")
def get_bei_eod_dates(
    limit: int = Query(500, ge=1, le=500),
    offset: int = Query(0, ge=0),
    newbiestock_session: str | None = Cookie(default=None),
):
    service.authorize(newbiestock_session)
    return {"data": list_dates(limit, offset), "meta": {"limit": limit, "offset": offset}}


@router.get("")
def get_bei_eod_summaries(
    symbol: str | None = Query(None, max_length=16),
    start: date | None = None,
    end: date | None = None,
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    newbiestock_session: str | None = Cookie(default=None),
):
    """Return imported BEI EOD summary rows; this is not intraday/OHLC data."""
    service.authorize(newbiestock_session)
    normalized = symbol.strip().upper() if symbol else None
    if normalized and not re.fullmatch(r"[A-Z0-9.^-]{1,16}", normalized):
        raise HTTPException(422, "Simbol tidak valid")
    if start and end and start > end:
        raise HTTPException(422, "Tanggal awal melebihi tanggal akhir")
    rows = list_summaries(normalized, start, end, limit, offset)
    return {
        "data": rows,
        "meta": {
            "source": "bei.public.eod",
            "data_status": "historical",
            "market_data_type": "eod_summary",
            "symbol": normalized,
            "limit": limit,
            "offset": offset,
        },
    }
