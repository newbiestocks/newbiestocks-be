"""Fondasi akun dan sesi; tidak membuat akun otomatis."""
from alembic import op
import sqlalchemy as sa

revision = "001_identity"
down_revision = None
branch_labels = None
depends_on = None

def upgrade():
    # Identitas dan hash password hanya tersimpan di backend.
    op.create_table("mst_user", sa.Column("id", sa.BigInteger(), sa.Identity(), primary_key=True), sa.Column("email", sa.String(254), nullable=False, unique=True), sa.Column("password_hash", sa.String(255), nullable=False), sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()))
    # Token sesi disimpan sebagai hash agar token asli tidak tersimpan.
    op.create_table("trx_user_session", sa.Column("token_hash", sa.String(64), primary_key=True), sa.Column("user_id", sa.BigInteger(), sa.ForeignKey("mst_user.id", ondelete="CASCADE"), nullable=False, index=True), sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()))
    # Batas percobaan berdasarkan hash alamat klien, berlaku lintas worker.
    op.create_table("auth_attempt", sa.Column("client_hash", sa.String(64), primary_key=True), sa.Column("attempts", sa.Integer(), nullable=False), sa.Column("window_start", sa.DateTime(timezone=True), nullable=False))

def downgrade():
    op.drop_table("auth_attempt")
    op.drop_table("trx_user_session")
    op.drop_table("mst_user")
