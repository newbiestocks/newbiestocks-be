# Audit Trail

Menu **Audit Trail** (`/audit`) memerlukan permission `system.audit`. Endpoint
`GET /api/v1/system/audit` tetap memakai permission tersebut; menyembunyikan
menu tidak menggantikan otorisasi backend.

## Aktivitas yang dicatat

Middleware server mencatat request HTTP `/api/v1/` sejak perubahan ini aktif:
GET/HEAD data, tambah/ubah/hapus, impor/sinkronisasi/perhitungan, akses akun,
dan respons gagal termasuk penolakan izin. Sesi diverifikasi di server.
Login berhasil memakai identitas hasil autentikasi, logout mempertahankan
identitas sebelum sesi dicabut. Aktivitas tanpa sesi tidak menebak identitas.

Catatan memakai tabel `role_audit` yang sudah ada dengan action
`request_activity`. Rincian mencakup kategori, metode, template endpoint,
kode HTTP, hasil dan durasi. ID sumber daya numerik yang diizinkan dapat
disertakan; cookie, token, password, body, query string dan respons tidak
disalin. Template endpoint mencegah nilai parameter URL menjadi data sensitif
di log. Penghapusan hanya mengikuti retensi 90 hari yang disetujui pengguna.

Audit bisnis yang sudah ada tetap berjalan: misalnya perubahan role menyimpan
before/after secara atomik bersama perubahan. Catatan request merupakan
catatan akses terpisah dari catatan perubahan bisnis tersebut.

GET halaman audit sendiri, probe health/readiness, dan OPTIONS tidak dicatat.
Pembacaan dari cache browser tidak mengirim request baru ke server, sehingga
tidak dianggap pengambilan data baru. WebSocket, script CLI, pekerjaan latar
yang tidak melalui API, serta perubahan SQL langsung bukan request HTTP dan
tidak dicakup oleh middleware ini. Aktivitas lama tidak direkonstruksi.

Jika penyimpanan audit gagal, server menulis kesalahan ke logger tanpa
mencetak credential atau mengubah hasil operasi bisnis yang sudah selesai.
Karena itu pencatatan request ini bukan jaminan audit tanpa celah ketika
database/logging sedang bermasalah.

## Retensi 90 hari

Atas persetujuan pengguna, semua catatan pada `role_audit` yang berumur lebih
dari 90 hari dihapus otomatis. Termasuk catatan akses dan audit perubahan role.
Waktu batas memakai UTC/database, dengan perbandingan ketat `<`: catatan yang
tepat berumur 90 hari belum dihapus. Ledger dan data transaksi tidak disentuh.

Pembersihan berjalan saat server aktif: pemeriksaan awal ketika startup dan
setiap satu jam melalui lifecycle aplikasi. Environment test tidak menjalankan
loop otomatis. Setiap putaran maksimal 10 batch masing-masing 1.000 catatan;
backlog sisanya dilanjutkan putaran berikutnya. Advisory lock PostgreSQL mencegah
worker menghapus batch yang sama. Lock timeout 1 detik dan statement timeout
5 detik membatasi gangguan ke request. Kegagalan dicatat dan dicoba kembali
pada putaran berikutnya. Jika server berhenti, cleanup dilanjutkan saat startup.

Penghapusan yang berhasil menyimpan ringkasan jumlah/batas retensi pada audit
dalam transaksi yang sama. Tidak ada ringkasan baru jika tidak ada yang dihapus.
Migration045 menambah indeks `(created_at,id)` untuk pemilihan catatan kedaluwarsa.
Downgrade hanya menghapus indeks dan tidak mengembalikan catatan yang sudah
terhapus. Backup perlu dibuat sebelum penerapan/cleanup awal.

## Pembacaan dan filter

Kontrak lama `data` dan `meta.limit/offset` tetap tersedia. Parameter opsional:

- `category`: `read`, `create`, `update`, `delete`, `process`, `access`.
- `outcome`: `success` atau `failure`.
- `search`: substring literal maksimal 100 karakter.
- `include_total=true`: menambah `meta.total` terfilter.
- `limit`: 1–100, default backend 20; `offset`: minimal 0.
- `method`: `GET`, `POST`, `PUT`, `UPDATE`, `DELETE`. Pilihan `UPDATE`
  mencakup catatan metode `PATCH` dan `UPDATE`; metode asli tetap disimpan.

Catatan admin lama dipetakan ke kategori update/hasil berhasil untuk filter.
Filter frontend hanya menampilkan metode request tersebut beserta Semua metode.
Filter kategori/hasil/pencarian API tetap tersedia untuk kompatibilitas caller.
Frontend meminta 10 baris secara awal dan menggunakan BasePagination untuk
pergantian halaman/ukuran. Pilihan filter diterapkan saat Tampilkan; pagination
mempertahankan filter terapan. Pembacaan audit melewati cache API agar tombol
Perbarui dan kunjungan ulang menampilkan catatan terbaru. Waktu disimpan UTC
dan ditampilkan sebagai WIB. Klik baris aktivitas untuk membuka/menutup rincian
selebar tabel di bawah baris tersebut. Enter/Spasi juga dapat digunakan pada
baris yang difokuskan. Rincian ditampilkan dalam grid label/nilai, tanpa kolom
atau tombol Rincian terpisah.

## Validasi

Build frontend dan pemeriksaan sintaks/diff dijalankan terpisah dari test.
Pengujian otomatis harus menunggu persetujuan pengguna sesuai aturan proyek.
Test untuk middleware mencakup identitas, metadata tanpa secret, hasil gagal,
pengecualian rekursi audit dan filter; lihat `tests/test_activity_audit.py`.
