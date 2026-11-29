"""Uygulama kayıtları: uyarılar, kararlar, oylar ve mock SAP bildirimleri.

Prototipte SQLite; DATABASE_URL değişince aynı kod PostgreSQL'de çalışır.
Kişisel alan (operatör adı, sicil no) tutulmaz.
"""

from __future__ import annotations

from collections.abc import Iterator
from datetime import datetime, timezone
from typing import Annotated

from fastapi import Depends
from sqlalchemy import JSON, Column
from sqlmodel import Field, Session, SQLModel, create_engine

from backend.config import get_settings


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Alert(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    machine_id: str = Field(index=True)
    sim_h: int = Field(index=True)  # simülasyon saati (tahminin yapıldığı an)
    score: int
    factors: list = Field(sa_column=Column(JSON))
    narrative: str
    narrative_source: str  # llm | onbellek | sablon
    narrative_model: str | None = None
    recommended_action: str
    shown_at: datetime = Field(default_factory=utcnow)


class Decision(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    alert_id: int = Field(foreign_key="alert.id", index=True, unique=True)
    action: str  # onay | ret
    reject_reason: str | None = None
    sap_notif_no: str | None = None
    decided_at: datetime = Field(default_factory=utcnow)
    latency_s: float


class Vote(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    alert_id: int = Field(foreign_key="alert.id", index=True, unique=True)
    sensible: bool
    voted_at: datetime = Field(default_factory=utcnow)


class SapNotification(SQLModel, table=True):
    """Mock SAP'ye onay sonrası yazılan bildirimler (gerçek SAP'ye yazma kapsam dışı)."""

    notif_no: str = Field(primary_key=True)
    machine_id: str
    short_text: str
    long_text: str
    priority: str
    created_ts: datetime = Field(default_factory=utcnow)


class NarrativeCache(SQLModel, table=True):
    key: str = Field(primary_key=True)  # machine_id:sim_h
    text: str
    source: str
    model: str | None = None


_settings = get_settings()
engine = create_engine(
    _settings.database_url,
    connect_args={"check_same_thread": False} if _settings.database_url.startswith("sqlite") else {},
)


def init_db() -> None:
    SQLModel.metadata.create_all(engine)


def get_session() -> Iterator[Session]:
    with Session(engine) as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]
