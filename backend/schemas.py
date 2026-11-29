from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

RejectReason = Literal["sorun_yok", "neden_mantiksiz", "bakim_planli"]
REJECT_LABELS: dict[str, str] = {
    "sorun_yok": "Makine kontrol edildi, sorun yok",
    "neden_mantiksiz": "Gösterilen neden mantıksız / veri hatası",
    "bakim_planli": "Planlı bakım zaten yakın",
}


class Band(BaseModel):
    key: str
    label: str
    icon: str


class Clock(BaseModel):
    h: int
    ts: datetime
    shift: str
    horizon_h: int
    min_h: int
    max_h: int


class FactorOut(BaseModel):
    feature: str
    group: str
    label: str
    value_text: str
    normal_text: str
    shap: float
    share: float


class MachineRisk(BaseModel):
    machine_id: str
    name: str
    line: str
    type_label: str
    score: int
    band: Band
    delta_4h: int
    status: str
    top_factor: str | None
    alert_id: int | None = None
    decision: str | None = None


class Action(BaseModel):
    group: str
    task: str
    duration: str
    sap_short: str


class SimilarNotification(BaseModel):
    notif_no: str
    date: str
    short_text: str
    downtime_min: int
    same_machine: bool


class DecisionOut(BaseModel):
    action: str
    reject_reason: str | None
    reject_label: str | None
    sap_notif_no: str | None
    decided_at: datetime
    latency_s: float


class MachineDetail(BaseModel):
    machine_id: str
    name: str
    line: str
    type_label: str
    clock: Clock
    score: int
    probability: float
    band: Band
    status: str
    factors: list[FactorOut]
    narrative: str
    narrative_source: Literal["llm", "onbellek", "sablon"]
    narrative_model: str | None
    action: Action
    similar: list[SimilarNotification]
    alert_id: int | None
    decision: DecisionOut | None
    vote: bool | None
    llm_payload: dict = Field(description="Dil modeline giden verinin birebir kopyası (şeffaflık için)")


class TrendPoint(BaseModel):
    h: int
    ts: datetime
    score: int
    stop: bool


class DecisionIn(BaseModel):
    action: Literal["onay", "ret"]
    reject_reason: RejectReason | None = None


class VoteIn(BaseModel):
    sensible: bool


class SapOut(BaseModel):
    notif_no: str
    short_text: str
    priority: str
    created_ts: datetime


class AlertResult(BaseModel):
    alert_id: int
    machine_id: str
    name: str
    score: int
    band: Band
    action: Action
    decision: DecisionOut | None
    sap: SapOut | None
    notified: list[str]


class ClockStep(BaseModel):
    hours: int = Field(default=1, ge=-48, le=48)
