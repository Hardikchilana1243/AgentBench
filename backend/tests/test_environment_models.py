from datetime import datetime

import pytest
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Environment, EnvironmentVersion


def test_database_connectivity(db_session: Session) -> None:
    result = db_session.execute(text("SELECT 1")).scalar_one()
    assert result == 1


def test_environment_persistence_and_defaults(db_session: Session) -> None:
    env = Environment(
        slug="ecommerce-sandbox",
        name="E-Commerce Sandbox",
        description="Simulated enterprise retail order & inventory system.",
    )
    db_session.add(env)
    db_session.flush()
    db_session.refresh(env)

    assert env.id is not None
    assert env.slug == "ecommerce-sandbox"
    assert env.name == "E-Commerce Sandbox"
    assert env.is_active is True
    assert isinstance(env.created_at, datetime)
    assert env.created_at.tzinfo is not None
    assert isinstance(env.updated_at, datetime)
    assert env.updated_at.tzinfo is not None


def test_environment_unique_slug_and_non_unique_name(db_session: Session) -> None:
    first = Environment(slug="crm-sandbox", name="Enterprise CRM")
    db_session.add(first)
    db_session.flush()

    duplicate_slug = Environment(slug="crm-sandbox", name="Enterprise CRM Copy")
    db_session.add(duplicate_slug)
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()

    same_name_different_slug = Environment(
        slug="crm-sandbox-v2",
        name="Enterprise CRM",
    )
    db_session.add(same_name_different_slug)
    db_session.flush()
    assert same_name_different_slug.id != first.id


@pytest.mark.parametrize(
    ("slug", "name"),
    [
        (None, "Valid Name"),
        ("   ", "Valid Name"),
        ("valid-slug", None),
        ("valid-slug", "   "),
    ],
)
def test_environment_required_and_check_constraints(
    db_session: Session,
    slug: str | None,
    name: str | None,
) -> None:
    env = Environment(slug=slug, name=name)  # type: ignore[arg-type]
    db_session.add(env)
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()


def test_environment_version_relationship_and_jsonb_config(
    db_session: Session,
) -> None:
    env = Environment(slug="support-desk", name="Customer Support Desk")
    db_session.add(env)
    db_session.flush()

    v2 = EnvironmentVersion(
        environment_id=env.id,
        version_number=2,
        config={"max_tickets": 500, "sla_minutes": 30, "features": ["refunds"]},
        schema_version="1.1",
    )
    v1 = EnvironmentVersion(
        environment_id=env.id,
        version_number=1,
        config={"max_tickets": 100, "sla_minutes": 60},
        schema_version="1.0",
    )
    db_session.add_all([v2, v1])
    db_session.flush()
    db_session.refresh(env)

    assert [v.version_number for v in env.versions] == [1, 2]
    assert v1.environment is env
    assert v2.config["features"] == ["refunds"]
    assert v1.created_at.tzinfo is not None


def test_duplicate_environment_version_prevented(db_session: Session) -> None:
    env1 = Environment(slug="warehouse-a", name="Warehouse A")
    env2 = Environment(slug="warehouse-b", name="Warehouse B")
    db_session.add_all([env1, env2])
    db_session.flush()

    db_session.add(
        EnvironmentVersion(
            environment_id=env1.id,
            version_number=1,
            config={"warehouses": 1},
        )
    )
    db_session.flush()

    # Duplicate (environment_id, version_number) must fail
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.add(
                EnvironmentVersion(
                    environment_id=env1.id,
                    version_number=1,
                    config={"warehouses": 2},
                )
            )
            db_session.flush()

    # Same version_number on a different environment is allowed
    other_env_v1 = EnvironmentVersion(
        environment_id=env2.id,
        version_number=1,
        config={"warehouses": 3},
    )
    db_session.add(other_env_v1)
    db_session.flush()
    assert other_env_v1.id is not None


@pytest.mark.parametrize(
    ("version_number", "config", "schema_version"),
    [
        (1, None, "1.0"),
        (1, ["not", "an", "object"], "1.0"),
        (0, {"valid": True}, "1.0"),
        (-1, {"valid": True}, "1.0"),
        (1, {"valid": True}, "   "),
    ],
)
def test_environment_version_required_and_check_constraints(
    db_session: Session,
    version_number: int,
    config: object,
    schema_version: str | None,
) -> None:
    env = Environment(slug="constraint-env", name="Constraint Env")
    db_session.add(env)
    db_session.flush()

    version = EnvironmentVersion(
        environment_id=env.id,
        version_number=version_number,
        config=config,  # type: ignore[arg-type]
        schema_version=schema_version,
    )
    db_session.add(version)
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()


def test_environment_deletion_restricted_when_versions_exist(
    db_session: Session,
) -> None:
    env = Environment(slug="immutable-env", name="Immutable Env")
    db_session.add(env)
    db_session.flush()

    version = EnvironmentVersion(
        environment_id=env.id,
        version_number=1,
        config={"seed": 42},
    )
    db_session.add(version)
    db_session.flush()

    # Raw SQL DELETE avoids ORM relationship state interference and verifies DB FK RESTRICT
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.execute(
                text("DELETE FROM environments WHERE id = :id"),
                {"id": env.id},
            )

    persisted = db_session.scalar(
        select(Environment).where(Environment.slug == "immutable-env")
    )
    assert persisted is not None
