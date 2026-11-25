# DEPLOYMENT & OPERATIONS

## 1. Environments

Maintain separate: - local development; - test/staging; - production.

Use environment-specific configuration. Never commit `.env`, API keys,
database passwords, session secrets, Telegram tokens, or WhatsApp
credentials.

## 2. Environment variables

Separate templates are provided in `.env.development.example`,
`.env.test.example`, and `.env.production.example`. Copy a template to
the corresponding name without `.example` for local configuration, or
inject values securely in the deployment environment. Never commit the
populated files. Use a distinct PostgreSQL database and credentials for
each environment; tests must use a dedicated disposable database and
must never run against development or production data.

`APP_ENV` identifies the environment, `APP_SECRET_KEY` holds the
application secret, `DATABASE_URL` identifies the PostgreSQL connection,
`CORS_ORIGINS` specifies allowed frontend origins, and the session cookie
settings control cookie security. `LOG_LEVEL` sets logging verbosity and
`TZ` specifies the display timezone. Populate secrets and connection
details outside the repository. Production requires HTTPS and a secure
cookie; exact formats and additional validation will be defined when the
backend is implemented.

The templates are documentation only until the application implements
environment selection and startup validation. Suggested additional groups: -
`APP_ENV` - `APP_SECRET_KEY` - `DATABASE_URL` - `CORS_ORIGINS` -
`SESSION_COOKIE_SECURE` - `SESSION_COOKIE_SAMESITE` -
`MARKET_PROVIDER_*` - `NEWS_PROVIDER_*` - `TELEGRAM_BOT_TOKEN` -
`WHATSAPP_*` - `LOG_LEVEL` - `TZ`

Do not assume exact variable names until implementation. Validate
required configuration at startup.

## 3. Local development

Recommended sequence: 1. Install supported Node.js and Python versions,
documented in repository. 2. Install frontend dependencies. 3. Create
Python virtual environment and install backend dependencies. 4. Start
PostgreSQL. 5. Configure local `.env`. 6. Run Alembic migrations. 7.
Start FastAPI. 8. Start Vite dev server. 9. Verify health/readiness and
frontend-to-backend connectivity.

Document exact commands after package versions are selected.

## 4. Containers

Use multi-stage frontend build and a production ASGI server for FastAPI.
Pin base image versions. Do not use a Vite development server as the
production frontend server.

For offline/limited-network deployment: - pre-pull or transfer approved
images; - preserve dependency lockfiles; - build artifacts in a
compatible environment; - document image export/import; - avoid relying
on runtime internet downloads.

## 5. Database operations

-   Run migrations as a controlled deployment step.
-   Back up before schema changes.
-   Test restore procedures.
-   Use least-privilege database credentials.
-   Monitor disk, connections, query latency, and backups.
-   Define retention for high-volume market data and prediction logs.

## 6. Security

-   HTTPS in production.
-   Secure cookies and CSRF protections where applicable.
-   Strong secret management and rotation.
-   Restrict CORS.
-   Rate-limit authentication and expensive analysis endpoints.
-   Keep provider secrets backend-only.
-   Do not log passwords, tokens, or sensitive portfolio payloads.
-   Apply RBAC and user isolation in every protected service.

## 7. Monitoring

Monitor: - application health/readiness; - API latency/error rates; -
database health; - WebSocket connections; - provider
availability/quota; - ingestion lag and data freshness; - failed
scheduled jobs; - notification delivery; - ML inference latency and
drift.

Expose a data status page showing last successful sync, provider, data
age, and delayed/historical status.

## 8. Backups and recovery

Define automated database backups, retention, encryption, restore
testing, and recovery objectives before production. Keep model artifacts
and configuration versions backed up with appropriate access control.

## 9. Production checklist

-   [ ] Secrets configured securely.
-   [ ] HTTPS enabled.
-   [ ] Database migrations reviewed and applied.
-   [ ] Backup and restore tested.
-   [ ] RBAC and cross-user isolation tested.
-   [ ] Provider terms/quotas/licensing reviewed.
-   [ ] Data freshness labels verified.
-   [ ] Monitoring and alerting enabled.
-   [ ] WebSocket reconnect tested.
-   [ ] Notification retries/deduplication tested.
-   [ ] Paper trading clearly labeled as simulation.
-   [ ] No real-money broker integration.
-   [ ] ML evaluation and model version traceability available.

## Catatan implementasi fondasi

Backend sekarang membaca `.env.<APP_ENV>` dari root dan memvalidasi konfigurasi saat startup. Petunjuk perintah aktual dan batasan implementasi tersedia di `README.md`; uraian di atas mengenai template yang belum dibaca merupakan catatan spesifikasi awal. Database dan akun terpisah harus disiapkan administrator. Kerangka Alembic belum memiliki revisi tabel.

## Konfigurasi aktif saat ini

Backend menggunakan satu file `.env` di root. `APP_ENV` memilih kelompok `DEVELOPMENT_`, `TEST_`, atau `PRODUCTION_`; variabel proses dengan nama sama memiliki prioritas. File `.env.<environment>` lama tidak lagi dibaca. Gunakan `.env.example` sebagai acuan. Pengaturan dan kredensial database tetap dipisahkan antar-environment. Uraian di bagian awal mengenai file `.env.<environment>` adalah dokumentasi historis.

## Lokasi konfigurasi backend

Konfigurasi aktif sekarang ada di `newbiestocks-be/.env`, dengan contoh di `newbiestocks-be/.env.example`. Ini menggantikan lokasi root yang disebut pada catatan sebelumnya.

## Perubahan pilihan database

Pengguna memilih satu database aplikasi bernama `newbie_stocks` dan tidak menggunakan database test. Nilai `TEST_DATABASE_URL` dikosongkan agar test tidak menyentuh data aplikasi. Script `scripts.database.unify_database` memerlukan akun administrator dan semua koneksi ke `newbiestock_dev` harus ditutup; script hanya mengganti nama dan memperbarui konfigurasi, tanpa membuat schema test atau menghapus data. Database aktif sudah diganti menjadi `newbie_stocks`; backend menggunakan konfigurasi tersebut.
