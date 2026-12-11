from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.environment_version import EnvironmentVersion


class Environment(Base):
    """Logical simulated enterprise environment definition (e.g., e-commerce, CRM).

    Deletion behavior:
        Child EnvironmentVersion rows enforce ON DELETE RESTRICT so historical
        snapshots referenced by benchmarks cannot be silently cascade-deleted.
        Deactivation in production should set `is_active = False` rather than
        hard-deleting environments that have version history.
    """

    __tablename__ = "environments"
    __table_args__ = (
        UniqueConstraint("slug"),
        CheckConstraint("length(btrim(slug)) > 0", name="slug_not_empty"),
        CheckConstraint("length(btrim(name)) > 0", name="name_not_empty"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    slug: Mapped[str] = mapped_column(String(100), nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default=text("true"),
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    versions: Mapped[list["EnvironmentVersion"]] = relationship(
        "EnvironmentVersion",
        back_populates="environment",
        passive_deletes=True,
        order_by="EnvironmentVersion.version_number",
    )

    def __repr__(self) -> str:
        return f"<Environment id={self.id} slug={self.slug!r} is_active={self.is_active}>"

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    versions: Mapped[list["EnvironmentVersion"]] = relationship(
        "EnvironmentVersion",
        back_populates="environment",
        passive_deletes=True,
        order_by="EnvironmentVersion.version_number",
    )

    def __repr__(self) -> str:
        return f"<Environment id={self.id} slug={self.slug!r} is_active={self.is_active}>"