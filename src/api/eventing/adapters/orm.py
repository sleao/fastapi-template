"""Eventing's tables: the outbox, each consumer's processed events, and their failures."""

from __future__ import annotations

from sqlalchemy import (
    JSON,
    Column,
    Enum,
    DateTime,
    Index,
    Integer,
    String,
    Table,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.dialects.postgresql import JSONB

from api.eventing.domain.models import EventFailure, FailureStatus
from api.shared.infrastructure.database import mapper_registry, utcnow

metadata = mapper_registry.metadata

_JSON = JSON().with_variant(JSONB(), "postgresql")

#: Events committed with their change and not yet handed to the transport.
eventing_outbox = Table(
    "eventing_outbox",
    metadata,
    Column("event_id", Uuid, primary_key=True),
    Column("name", String, nullable=False),
    Column("schema_version", Integer, nullable=False),
    Column("source", String, nullable=False),
    Column("payload", _JSON, nullable=False),
    Column("correlation_id", Uuid, nullable=True),
    Column("causation_id", Uuid, nullable=True),
    Column("occurred_at", DateTime(timezone=True), nullable=False),
    Index("ix_eventing_outbox_occurred_at", "occurred_at"),
)

#: That a consumer handled an event; an inline handler's row commits with its work.
eventing_processed = Table(
    "eventing_processed",
    metadata,
    Column("event_id", Uuid, primary_key=True),
    Column("consumer", String, primary_key=True),
    Column("processed_at", DateTime(timezone=True), nullable=False, default=utcnow),
)

eventing_failures = Table(
    "eventing_failures",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("event_id", Uuid, nullable=False),
    Column("consumer", String, nullable=False),
    Column("event_name", String, nullable=False),
    Column("message", _JSON, nullable=False),
    Column(
        "status",
        Enum(
            FailureStatus,
            native_enum=False,
            length=32,
            values_callable=lambda statuses: [status.value for status in statuses],
        ),
        nullable=False,
    ),
    Column("attempts", Integer, nullable=False),
    Column("error_type", String, nullable=False),
    Column("last_error", Text, nullable=False),
    Column("discard_reason", Text, nullable=True),
    Column("created_at", DateTime(timezone=True), nullable=False, default=utcnow),
    Column("updated_at", DateTime(timezone=True), nullable=False, default=utcnow),
    UniqueConstraint("event_id", "consumer", name="uq_eventing_failures_event_consumer"),
    Index("ix_eventing_failures_status", "status"),
)


mapper_registry.map_imperatively(EventFailure, eventing_failures)
