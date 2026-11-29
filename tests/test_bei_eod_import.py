"""Unit tests for public BEI EOD summary file parsing (no database required)."""
import csv
from datetime import date
from pathlib import Path

import pytest

from scripts.market.import_bei_eod_summary import parse_file, parse_decimal


def test_parse_indonesian_number_formats():
    assert parse_decimal("1.234.567", "volume") == 1234567
    assert parse_decimal("1.234,50", "close_price") == 1234.50
    assert parse_decimal("1234.50", "close_price") == 1234.50
    assert parse_decimal("-125", "change_value") == -125
    with pytest.raises(ValueError, match="tidak negatif"):
        parse_decimal("-125", "close_price")


def test_parse_csv_summary_without_open_price(tmp_path):
    path = tmp_path / "bei.csv"
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["Kode Saham", "Tanggal", "Tertinggi", "Terendah", "Penutupan", "Volume", "Frekuensi"])
        writer.writerow(["BBCA", "2026-11-25", "5200", "5000", "5100", "1.234.567", "12345"])
    rows, rejected = parse_file(path, None)
    assert rejected == []
    assert len(rows) == 1
    assert rows[0]["symbol"] == "BBCA"
    assert rows[0]["market_date"] == date(2026, 11, 25)
    assert rows[0]["close_price"] == 5100
    assert rows[0]["volume"] == 1234567
    assert rows[0]["open_price"] is None


def test_open_price_is_read_and_zero_is_missing(tmp_path):
    path = tmp_path / 'bei.csv'
    path.write_text('Kode Saham,Tanggal,Open Price,Penutupan\nAADI,2026-11-26,10450,10450\nABDA,2026-11-26,0,4780\n', encoding='utf-8')
    rows, rejected = parse_file(path, None)
    assert rejected == []
    assert rows[0]['open_price'] == 10450
    assert rows[1]['open_price'] is None


def test_missing_date_requires_explicit_date(tmp_path):
    path = tmp_path / "bei.csv"
    path.write_text("Kode Saham,Penutupan\nBBCA,5100\n", encoding="utf-8")
    with pytest.raises(ValueError, match="--date"):
        parse_file(path, None)


def test_invalid_price_range_is_rejected(tmp_path):
    path = tmp_path / "bei.csv"
    path.write_text("Kode Saham,Tanggal,Tertinggi,Terendah,Penutupan\nBBCA,2026-11-25,4900,5000,5100\n", encoding="utf-8")
    rows, rejected = parse_file(path, None)
    assert rows == []
    assert rejected and "lebih kecil" in rejected[0][1]


def test_parse_semicolon_csv_and_negative_change(tmp_path):
    path = tmp_path / "bei.csv"
    path.write_text("Kode Saham;Tanggal;Tertinggi;Terendah;Penutupan;Perubahan\nBBCA;25/11/2026;5200;5000;5100;-125\n", encoding="utf-8")
    rows, rejected = parse_file(path, None)
    assert rejected == []
    assert len(rows) == 1
    assert rows[0]["change_value"] == -125


def test_close_price_is_required(tmp_path):
    path = tmp_path / "bei.csv"
    path.write_text("Kode Saham,Tanggal,Tertinggi,Terendah\nBBCA,2026-11-25,5200,5000\n", encoding="utf-8")
    rows, rejected = parse_file(path, None)
    assert rows == []
    assert rejected and "penutupan wajib" in rejected[0][1]


def test_xlsx_skips_cover_sheet_and_reads_market_sheet(tmp_path):
    openpyxl = pytest.importorskip("openpyxl")
    path = tmp_path / "bei.xlsx"
    workbook = openpyxl.Workbook()
    cover = workbook.active
    cover.title = "Cover"
    cover.append(["Ringkasan Saham BEI"])
    data = workbook.create_sheet("Ringkasan")
    data.append(["Kode Saham", "Tanggal", "Tertinggi", "Terendah", "Penutupan"])
    data.append(["BBCA", date(2026, 11, 25), 5200, 5000, 5100])
    workbook.save(path)
    rows, rejected = parse_file(path, None)
    assert rejected == []
    assert len(rows) == 1
    assert rows[0]["symbol"] == "BBCA"
    assert rows[0]["close_price"] == 5100


def test_non_traded_issuer_zero_high_low_are_null_not_rejected(tmp_path):
    path = tmp_path / "bei.csv"
    path.write_text("Kode Saham,Tanggal,Tertinggi,Terendah,Penutupan,Volume,Nilai,Frekuensi\nABBA,2026-11-25,0,0,30,0,0,0\nABCD,2026-11-25,0,0,0,0,0,0\n", encoding="utf-8")
    rows, rejected = parse_file(path, None)
    assert rejected == []
    assert len(rows) == 2
    assert rows[0]["close_price"] == 30
    assert rows[0]["high_price"] is None and rows[0]["low_price"] is None
    assert rows[1]["close_price"] is None
