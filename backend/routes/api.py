from __future__ import annotations

from statistics import median
from typing import Annotated

from fastapi import APIRouter, HTTPException, Path
from sqlmodel import Session, select

from backend.config import get_settings
from backend.db import Alert, Decision, SapNotification, SessionDep, Vote, utcnow
from backend.schemas import (
    REJECT_LABELS,
    Action,
    AlertResult,
    Band,
    Clock,
    ClockStep,
    DecisionIn,
    DecisionOut,
    FactorOut,
    MachineDetail,
    MachineRisk,
    SapOut,
    SimilarNotification,
    TrendPoint,
    VoteIn,
)
from backend.services.narrate import FactorItem, FactorSummary, active_models, llm_enabled, model_label, narrate, template_text
from backend.services.risk import band_for
from backend.state import AppState, StateDep

router = APIRouter(prefix="/api", tags=["forgepulse"])

MachineId = Annotated[str, Path(pattern=r"^M\d{2}$")]
ALERT_SCORE = 50


def _clock(st: AppState) -> Clock:
    e = st.engine
    return Clock(h=st.h, ts=e.ts(st.h).to_pydatetime(), shift=st.shift_label(),
                 horizon_h=get_settings().horizon_h, min_h=24 * 7, max_h=e.max_h)


def _decision_out(d: Decision | None) -> DecisionOut | None:
    if d is None:
        return None
    return DecisionOut(action=d.action, reject_reason=d.reject_reason,
                       reject_label=REJECT_LABELS.get(d.reject_reason or ""),
                       sap_notif_no=d.sap_notif_no, decided_at=d.decided_at, latency_s=d.latency_s)


def _alert_for(session: Session, machine_id: str, h: int) -> Alert | None:
    return session.exec(select(Alert).where(Alert.machine_id == machine_id, Alert.sim_h == h)).first()


# ── Saat ────────────────────────────────────────────────────
@router.get("/health")
def health(st: StateDep) -> dict:
    return {"status": "ok", "data": "SENTETİK", "model": "LightGBM + TreeSHAP",
            "llm": {"enabled": llm_enabled(), "models": [model_label(m) for m in active_models()] or ["şablon (anahtar yok)"]},
            "threshold": st.engine.threshold}


@router.get("/clock")
def get_clock(st: StateDep) -> Clock:
    return _clock(st)


@router.post("/clock/advance")
def advance_clock(st: StateDep, step: ClockStep) -> Clock:
    st.h = st.clamp(st.h + step.hours)
    return _clock(st)


@router.post("/clock/reset")
def reset_clock(st: StateDep) -> Clock:
    st.h = st.demo_start_h
    return _clock(st)


# ── Filo ve makine ──────────────────────────────────────────
@router.get("/fleet")
def fleet(st: StateDep, session: SessionDep) -> list[MachineRisk]:
    e, h = st.engine, st.h
    alerts = {a.machine_id: a for a in session.exec(select(Alert).where(Alert.sim_h == h)).all()}
    decided = {d.alert_id: d.action for d in session.exec(select(Decision)).all()}
    out = []
    for mid, r in e.fleet(h).iterrows():
        top = e.factors(mid, h, k=1) if r.score >= 30 else []
        a = alerts.get(mid)
        out.append(MachineRisk(
            machine_id=mid, name=r["name"], line=r.line, type_label=r.type_label, score=int(r.score),
            band=Band(**band_for(int(r.score))), delta_4h=int(r.delta_4h), status=e.status(mid, h),
            top_factor=top[0].label if top else None,
            alert_id=a.id if a else None, decision=decided.get(a.id) if a else None,
        ))
    return out


@router.get("/machines/{machine_id}")
def machine_detail(machine_id: MachineId, st: StateDep, session: SessionDep) -> MachineDetail:
    e, h = st.engine, st.h
    if machine_id not in e.machines.index:
        raise HTTPException(404, "Makine bulunamadı")
    m = e.machines.loc[machine_id]
    row = e.feat.loc[(machine_id, h)]
    score = int(row["score"])
    factors = e.factors(machine_id, h)
    action = e.recommended_action(factors)
    similar = e.similar_notifications(machine_id, h, action["group"])
    summary = FactorSummary(
        makine_tipi=str(m.type_label), risk_skoru=score, ufuk_saat=get_settings().horizon_h,
        faktorler=[FactorItem(ad=f.label, deger=f.value_text, normal=f.normal_text) for f in factors],
        onerilen_is=action["task"], benzer_gecmis_isler=[s["short_text"] for s in similar],
    )

    alert = _alert_for(session, machine_id, h)
    if alert is None and score >= ALERT_SCORE:
        text, source, model = narrate(f"{machine_id}:{h}", summary)
        alert = Alert(machine_id=machine_id, sim_h=h, score=score, factors=[f.__dict__ for f in factors],
                      narrative=text, narrative_source=source, narrative_model=model, recommended_action=action["task"])
        session.add(alert)
        session.commit()
        session.refresh(alert)
    if alert is not None:
        text, source, model = alert.narrative, alert.narrative_source, alert.narrative_model
    else:
        text, source, model = template_text(summary), "sablon", None  # uyarı yoksa dış modele hiç gidilmez

    decision = vote = None
    if alert is not None:
        decision = session.exec(select(Decision).where(Decision.alert_id == alert.id)).first()
        v = session.exec(select(Vote).where(Vote.alert_id == alert.id)).first()
        vote = v.sensible if v else None

    return MachineDetail(
        machine_id=machine_id, name=str(m["name"]), line=str(m.line), type_label=str(m.type_label),
        clock=_clock(st), score=score, probability=float(row["p"]), band=Band(**band_for(score)),
        status=e.status(machine_id, h), factors=[FactorOut(**f.__dict__) for f in factors],
        narrative=text, narrative_source=source, narrative_model=model, action=Action(**action),
        similar=[SimilarNotification(**s) for s in similar],
        alert_id=alert.id if alert else None, decision=_decision_out(decision), vote=vote,
        llm_payload=summary.model_dump(),
    )


@router.get("/machines/{machine_id}/trend")
def machine_trend(machine_id: MachineId, st: StateDep) -> list[TrendPoint]:
    if machine_id not in st.engine.machines.index:
        raise HTTPException(404, "Makine bulunamadı")
    return [TrendPoint(**p) for p in st.engine.trend(machine_id, st.h)]


# ── İnsan onayı ─────────────────────────────────────────────
@router.post("/alerts/{alert_id}/decision")
def decide(alert_id: int, body: DecisionIn, st: StateDep, session: SessionDep) -> AlertResult:
    alert = session.get(Alert, alert_id)
    if alert is None:
        raise HTTPException(404, "Uyarı bulunamadı")
    if session.exec(select(Decision).where(Decision.alert_id == alert_id)).first():
        raise HTTPException(409, "Bu uyarı için karar zaten verildi")
    if body.action == "ret" and body.reject_reason is None:
        raise HTTPException(422, "Ret için hazır nedenlerden biri seçilmeli")

    now = utcnow()
    shown = alert.shown_at if alert.shown_at.tzinfo else alert.shown_at.replace(tzinfo=now.tzinfo)
    notif_no = None
    if body.action == "onay":  # SAP'ye yazma YALNIZCA burada, açık insan onayından sonra
        m = st.engine.machines.loc[alert.machine_id]
        factors = "; ".join(f"{f['label']}: {f['value_text']}" for f in alert.factors)
        n = st.engine.sap.create_notification(
            machine_id=alert.machine_id,
            short_text=st.engine.recommended_action_for_group(alert.factors[0]["group"] if alert.factors else "baglam")["sap_short"],
            long_text=f"{m['name']} · risk {alert.score}/100 (8 sa).\nNedenler: {factors}\n"
                      f"Öneri: {alert.narrative}\nKaynak: ForgePulse önerisi, bakım mühendisi onayıyla açıldı.",
            priority="1 - Çok yüksek" if alert.score >= 75 else "2 - Yüksek",
        )
        notif_no = n.notif_no
    d = Decision(alert_id=alert_id, action=body.action, reject_reason=body.reject_reason,
                 sap_notif_no=notif_no, decided_at=now, latency_s=(now - shown).total_seconds())
    session.add(d)
    session.commit()
    return alert_result(alert_id, st, session)


@router.post("/alerts/{alert_id}/vote")
def vote(alert_id: int, body: VoteIn, session: SessionDep) -> dict:
    if session.get(Alert, alert_id) is None:
        raise HTTPException(404, "Uyarı bulunamadı")
    v = session.exec(select(Vote).where(Vote.alert_id == alert_id)).first() or Vote(alert_id=alert_id, sensible=body.sensible)
    v.sensible, v.voted_at = body.sensible, utcnow()
    session.add(v)
    session.commit()
    return {"alert_id": alert_id, "sensible": body.sensible}


@router.get("/alerts/{alert_id}")
def alert_result(alert_id: int, st: StateDep, session: SessionDep) -> AlertResult:
    alert = session.get(Alert, alert_id)
    if alert is None:
        raise HTTPException(404, "Uyarı bulunamadı")
    d = session.exec(select(Decision).where(Decision.alert_id == alert_id)).first()
    sap = session.get(SapNotification, d.sap_notif_no) if d and d.sap_notif_no else None
    m = st.engine.machines.loc[alert.machine_id]
    group = alert.factors[0]["group"] if alert.factors else "baglam"
    return AlertResult(
        alert_id=alert_id, machine_id=alert.machine_id, name=str(m["name"]), score=alert.score,
        band=Band(**band_for(alert.score)),
        action=Action(**st.engine.recommended_action_for_group(group)),
        decision=_decision_out(d),
        sap=SapOut(notif_no=sap.notif_no, short_text=sap.short_text, priority=sap.priority, created_ts=sap.created_ts) if sap else None,
        notified=["Vardiya amiri"] if d and d.action == "onay" else [],
    )


# ── KPI ─────────────────────────────────────────────────────
@router.get("/kpi")
def kpi(st: StateDep, session: SessionDep) -> dict:
    r = st.engine.report
    decisions = session.exec(select(Decision)).all()
    votes = session.exec(select(Vote)).all()
    alerts = session.exec(select(Alert)).all()
    rejects: dict[str, int] = {}
    for d in decisions:
        if d.action == "ret":
            rejects[REJECT_LABELS[d.reject_reason]] = rejects.get(REJECT_LABELS[d.reject_reason], 0) + 1
    return {
        "data_label": r["data"],
        "backtest": {
            "period": f"{r['split']['test_start']} → 2026-11-30",
            "model": r["model_test"], "baseline": r["baseline_test"],
            "capture_at_fa": r["tradeoff_test"]["capture_at_fa"],
            "tradeoff": r["tradeoff_test"], "shap_cause": r["shap_cause"],
            "row_metrics": r["row_metrics_test"], "global_importance": r["global_importance"][:8],
        },
        "live": {
            "alerts": len(alerts),
            "decisions": len(decisions),
            "approved": sum(d.action == "onay" for d in decisions),
            "rejected": sum(d.action == "ret" for d in decisions),
            "reject_reasons": rejects,
            "median_decision_s": median(d.latency_s for d in decisions) if decisions else None,
            "sensible_rate": sum(v.sensible for v in votes) / len(votes) if votes else None,
            "votes": len(votes),
            "llm_share": (sum(a.narrative_source != "sablon" for a in alerts) / len(alerts)) if alerts else None,
        },
        "targets": {
            "capture_rate": 0.70, "false_alarm_per_machine_week": 1.0,
            "median_decision_s": 120, "sensible_rate": 0.80, "downtime_reduction": "−%25 ile −%30 (pilot hedefi)",
        },
    }
