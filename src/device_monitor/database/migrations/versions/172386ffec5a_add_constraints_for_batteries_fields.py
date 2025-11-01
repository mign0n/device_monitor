"""Add constraint for fields whose values cannot be negative.

Revision ID: 172386ffec5a
Revises: 07581030b12f
Create Date: 2025-11-01 22:08:45.975561

"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "172386ffec5a"
down_revision: str | Sequence[str] | None = "07581030b12f"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_check_constraint(
        "voltage_gte_0",
        "batteries",
        "voltage >= 0",
    )
    op.create_check_constraint(
        "residual_capacity_gte_0",
        "batteries",
        "residual_capacity >= 0",
    )
    op.create_check_constraint(
        "lifespan_gte_0",
        "batteries",
        "lifespan >= 0",
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint("lifespan_gte_0", "batteries", type_="check")
    op.drop_constraint("residual_capacity_gte_0", "batteries", type_="check")
    op.drop_constraint("voltage_gte_0", "batteries", type_="check")
