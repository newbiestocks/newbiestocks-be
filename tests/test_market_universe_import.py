from datetime import date
from pathlib import Path

from openpyxl import Workbook

from scripts.market.sync_free_universe import read_issuers


def test_read_issuers_from_idx_xlsx(tmp_path: Path):
    path = tmp_path / "Ringkasan Saham.xlsx"
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Ringkasan Saham"
    sheet.append(["Ringkasan Saham BEI"])
    sheet.append(["No", "Kode Saham", "Nama Perusahaan", "Papan Pencatatan", "Tanggal Pencatatan", "Jumlah Saham"])
    sheet.append([1, "BBCA", "Bank Central Asia Tbk", "Utama", date(2000, 5, 31), 123456789])
    sheet.append([2, "TLKM.JK", "Telkom Indonesia Tbk", "Utama", date(1995, 11, 14), 987654321])
    sheet.append([3, "BBCA", "Bank Central Asia Tbk", "Utama", date(2000, 5, 31), 123456789])
    workbook.save(path)

    issuers = read_issuers(path)

    assert [item["symbol"] for item in issuers] == ["BBCA", "TLKM"]
    assert issuers[0]["issuer_name"] == "Bank Central Asia Tbk"
    assert issuers[0]["listing_board"] == "Utama"
    assert issuers[0]["listing_date"] == date(2000, 5, 31)
    assert issuers[0]["listed_shares"] == 123456789


def test_read_issuers_from_idx_csv(tmp_path: Path):
    path = tmp_path / "issuers.csv"
    path.write_text(
        "Kode Saham,Nama Perusahaan,Papan Pencatatan\n"
        "BBCA,Bank Central Asia Tbk,Utama\n"
        "TLKM,Telkom Indonesia Tbk,Utama\n",
        encoding="utf-8",
    )

    issuers = read_issuers(path)

    assert [item["symbol"] for item in issuers] == ["BBCA", "TLKM"]
