"""Baseline for the first Pulse domain migrations."""

revision = "0001_baseline"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Establish the revision on a clean PostgreSQL schema."""


def downgrade() -> None:
    """Return to the state before any Pulse domain migrations."""
