"""Eventing settings — env prefix ``EVENTING_``."""

from __future__ import annotations

from enum import StrEnum

from pydantic_settings import BaseSettings, SettingsConfigDict


class WorkerMode(StrEnum):
    #: The API process runs the task worker too: one container, nothing else to deploy.
    IN_PROCESS = "in_process"
    #: No worker in the API process; run ``just worker`` (``python -m api.entrypoints.worker``).
    OFF = "off"


class EventingSettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="EVENTING_")

    worker: WorkerMode = WorkerMode.IN_PROCESS
    #: Retries after a handler's first failure, before it is dead-lettered.
    max_retries: int = 10
    #: Outbox rows the relay claims per transaction.
    relay_batch_size: int = 500
