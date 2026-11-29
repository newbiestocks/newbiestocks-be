# Kalender ekonomi otomatis

## Sumber aktif

Adapter bi.calendar.rdg membaca tabel RDG tahunan pada halaman publik resmi:
https://www.bi.go.id/id/publikasi/kalender/default.aspx

Pemeriksaan29November2026: halaman200, robotsAllow/; path yang dilarang seperti
/Lists dan/_layouts tidak dipakai. Request memakai identitas aplikasi yang jelas,
timeout/kontrol ukuran4MB, tanpa browserbypass atau scraping halamanartikel.
Metadata jadwal dan tautan sumber disimpan; sumber dapat dinonaktifkan melalui
config/calendar_sources.json. Tidak ada APIkey berbayar atau dependency baru.

BPS belum terhubung: halaman ARC bersifat client-rendered dan belum ditemukan
kontrak pengambilan yang stabil untuk integrasi ini. BPS WebAPI memerlukan
peninjauan endpoint/kredensial terpisah; jangan menebak URLinternal atau mengambil
key dari aplikasi lain. bps_enabled harusfalse hingga adapter direview.

## Pemakaian

Pengelola dengan market.view dan role.manage menekan **Ambil jadwal terbaru**.
POST /api/v1/calendar/sync memeriksa Origin dan permission di backend; client
tidak dapat memilih URL/sumber. Default global cooldown3600detik dicatat atomik
di provider_sync (calendar.bi.rdg); request terlalu cepat menghasilkan429.
Tidak ada requestprovider dari GET atau setiap kunjungan halaman.

Parser hanya menerima satu tabel No/Bulan/Waktu,12bulan lengkap dalam1tahun,
dengan rentang hari yang valid. Setiap hari RDG menjadi satu peristiwa, dengan
judul bulanan/hari yang stabil. Tanggal berubah di sumber memperbarui row yang
sama melalui uniqueparsial(source_url,title) untukdate-only; pengambilan ulang
memperbarui fetched_at, tidak menggandakan jadwal. Format tidak cocok atau
provider gagal menghasilkan503 dan tidak menghapus histori yang sudah ada.

Tingkat kepentinganhigh untuk RDG adalah kebijakanaplikasi yang dikonfigurasi,
bukan label yang dinyatakanBI. Data hanya menunjukkan jadwal resmi yang tersedia;
tidak mengklaim mencakup semua peristiwa ekonomi. Tidak menyalakan scheduler.

## Representasi tanggal dan kompatibilitas

Migration043 menambah scheduled_date pada calendar_event yang sudah ada.
scheduled_at dapatnull untuk jadwal tanpa jam; checkconstraint mensyaratkan
minimal satu nilai tanggal/waktu. Tidak memakai00:00 sebagai jamacara palsu.
Index tanggal dan kunci parsial menjaga query/upsert. ImportCSVlama berjam tetap
bekerja; constraintunik lamanya tetap tersedia.

GET /api/v1/calendar mempertahankan nama parameter dan kolom lama, menambah
scheduled_date, time_precision(date/datetime) dan importance_basis(import/app_policy).
Perubahan kontrak: scheduled_at dapatnull pada peristiwa date-only. Consumer
baru wajib memakai scheduled_date dan menampilkan Jam belum diumumkan;
consumerlama untuk jadwalberjam tetap kompatibel. Deploy frontend/API/schema
bersama. Frontend aplikasi sudah disesuaikan. Waktu yang benar-benar tersedia
tetap ditampilkan WIB; fetched_at adalah timestamp teknis pengambilan.

Formula calendar.events tersimpan di tabel formula dengan kontrak tetap/binds.
Datetime memakai rentangtimestamp; date-only memakai tanggalWIB, termasuk hari
awal yang jamnya belum diketahui dan mengecualikan tanggal akhir apabila batas
akhir tepat00:00. Pagination diterapkan setelah filter oleh executor bersama.

Downgrade043 menolak ketika date-only masih tersimpan atau formula sudah diubah.
Ekspor/review dahulu; jangan memalsukan jam atau menghapus row untuk memaksa
rollback produksi. Backup penuh sebelum penerapan tercatat pada
CALENDAR_AUTOMATIC_2026-11-29.json dan hanya disimpan lokal.

## Validasi

28testunitbackend,1integrasiPostgreSQLdisposable dan71testfrontend lulus;
build berhasil. Integrasi memakai schema-only/fixture sintetis: upsert/rerun,
cooldown, revisijadwal, rangeWIB/campuran presisi, penolakan downgrade berisiko,
serta roundtrip setelah fixturedate-only dikeluarkan. DBsementara dihapus.
Database aplikasi tidak dipakai untuk testmutasi atau downgrade.

Data nyata setelah migrasi:24harijadwalRDG2026, tanpa jam. Default90harike depan
menghasilkan15 dan16Desember2026. Bukti pengambilan dan backup ada diJSONlog.
Klik browserlogin belum diuji end-to-end. Jadwal dapat direvisi oleh sumber.


Pagination: GETcalendar mendukung include_total=true(opt-in), menambah meta.total terfilter dari formula yang sama; tanpaopsi ini responslama tetap. Frontend meminta total dan limitpilihan10/20/25/50/100, default20. Validasi datanyata2026 menghasilkan24jadwal (20+4). Penggantianpagesize tidakmengubah filteryangtelahditerapkan. UI jadwal memisahkan tanggalbulanpanjang/pemisah/jam agar sejajar antarbulan.
