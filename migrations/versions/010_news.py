"""Artikel berita dan status sinkronisasi provider."""
from alembic import op
import sqlalchemy as sa

revision = "010_news"
down_revision = "009_paper"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("news_article", sa.Column("id", sa.BigInteger(), sa.Identity(), primary_key=True), sa.Column("url", sa.String(2048), nullable=False, unique=True), sa.Column("title", sa.String(300), nullable=False), sa.Column("publisher", sa.String(255), nullable=False), sa.Column("language", sa.String(50), nullable=False), sa.Column("source_country", sa.String(100), nullable=False), sa.Column("provider", sa.String(40), nullable=False), sa.Column("source_seen_at", sa.DateTime(timezone=True), nullable=False), sa.Column("fetched_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()))
    op.create_index("ix_news_seen", "news_article", ["source_seen_at", "id"])
    op.create_table("provider_sync", sa.Column("provider", sa.String(40), primary_key=True), sa.Column("last_attempt", sa.DateTime(timezone=True), nullable=False), sa.Column("last_success", sa.DateTime(timezone=True), nullable=True), sa.Column("status", sa.String(20), nullable=False))
    op.execute("INSERT INTO mst_permission(code, description) VALUES ('news.view', 'Lihat berita terindeks')")
    op.execute("INSERT INTO cfg_role_permission(role_id, permission_id) SELECT r.id, p.id FROM mst_role r CROSS JOIN mst_permission p WHERE p.code='news.view'")

def downgrade():
    op.execute("DELETE FROM mst_permission WHERE code='news.view'")
    op.drop_table("provider_sync")
    op.drop_table("news_article")
