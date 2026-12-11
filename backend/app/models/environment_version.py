from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.environment import Environment


class EnvironmentVersion(Base):
    """Immutable point-in-time configuration snapshot of an Environment.

    Immutability invariant:
        EnvironmentVersion rows are append-only snapshots once persisted so
        benchmark runs and RL trajectories remain strictly reproducible.
        Notice there is intentionally no `updated_at` column.

        Future service-layer enforcement:
        1. Expose only create/read operations (no update/patch endpoints or
           repository update methods).
        2. Allocate the next `version_number` inside a database transaction by
           locking the parent `Environment` row (`SELECT ... FOR UPDATE`) and
           computing `MAX(version_number) + 1`, backed by the composite unique
           constraint `uq_environment_versions_env_version`.
        3. Optionally attach a SQLAlchemy `before_update` listener (or DB
           trigger) to reject in-place configuration mutations.

    Indexing note:
        The composite unique constraint on `(environment_id, version_number)`
        creates a B-tree index whose leftmost column is `environment_id`, so a
        separate index on `environment_id` alone would be redundant.
    """

    __tablename__ = "environment_versions"
    __table_args__ = (
        UniqueConstraint(
            "environment_id",
            "version_number",
            name="uq_environment_versions_env_version",
        ),
        CheckConstraint("version_number > 0", name="version_number_positive"),
        CheckConstraint("jsonb_typeof(config) = 'object'", name="config_is_object"),
        CheckConstraint(
            "schema_version IS NULL OR length(btrim(schema_version)) > 0",
            name="schema_version_not_empty",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    environment_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("environments.id", ondelete="RESTRICT"),
        nullable=False,
    )
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    config: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    schema_version: Mapped[str | None] = mapped_column(String(50), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    environment: Mapped["Environment"] = relationship(
        "Environment",
        back_populates="versions",
    )

    def __repr__(self) -> str:
        return (
            f"<EnvironmentVersion id={self.id} "
            f"environment_id={self.environment_id} "
            f"version_number={self.version_number}>"
        )
