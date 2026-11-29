"""Named shared-market SQL; never accept query names or SQL from HTTP clients."""
import re

from fastapi import HTTPException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError


from .formula_contracts import CONTRACTS


def validate_sql(sql, name):
    sql = sql.strip().removesuffix(';').rstrip()
    if not sql or len(sql) > 100000 or ';' in sql or not re.match(r'^(SELECT|WITH)\b', sql, re.I):
        raise ValueError('Formula harus satu SELECT/WITH tanpa statement tambahan')
    if set(text(sql).compile().params) != CONTRACTS[name]['params']:
        raise ValueError('Parameter formula tidak sesuai kontrak')
    return sql


def execute_formula(connection, name, params, *, count=False, limit=50, offset=0):
    if name not in CONTRACTS or set(params) != CONTRACTS[name]['params']:
        raise ValueError('Nama atau parameter formula tidak terdaftar')
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= CONTRACTS[name].get('max_limit', 201):
        raise ValueError('Limit formula tidak valid')
    if isinstance(offset, bool) or not isinstance(offset, int) or offset < 0:
        raise ValueError('Offset formula tidak valid')
    try:
        # Must precede SELECT; PostgreSQL also blocks writes hidden in WITH/functions.
        connection.execute(text('SET TRANSACTION READ ONLY'))
        connection.execute(text("SET LOCAL statement_timeout='8000ms'"))
        definition = connection.execute(text('SELECT sql_text,scope,enabled FROM formula WHERE name=:name'), {'name': name}).mappings().first()
        if not definition or not definition['enabled'] or definition['scope'] != 'shared_market':
            raise ValueError('Formula belum tersedia')
        sql = validate_sql(definition['sql_text'], name)
        if count:
            return connection.execute(text(f'SELECT count(*) FROM ({sql}) AS formula_rows'), params).scalar_one()
        result = connection.execute(text(f'{sql}\nLIMIT :_formula_limit OFFSET :_formula_offset'),
                                    {**params, '_formula_limit': limit, '_formula_offset': offset})
        if CONTRACTS[name]['columns'] != set(result.keys()):
            raise ValueError('Kolom hasil formula tidak sesuai kontrak')
        rows = [dict(row) for row in result.mappings().all()]
        if CONTRACTS[name].get('one_row') and len(rows) != 1:
            raise ValueError('Formula agregat harus menghasilkan satu baris')
        return rows
    except (ValueError, SQLAlchemyError):
        # Do not return SQL text, database errors or bound parameters to the client.
        raise HTTPException(503, 'Formula data belum dapat dijalankan. Periksa konfigurasi formula di backend.') from None
