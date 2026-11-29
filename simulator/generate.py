"""Sentetik MES + SAP PM verisi üretir: 20 makine × 12 ay, saatlik.

Her plansız duruşun önüne bilinen bir bozulma deseni eklenir ve "doğru neden" etiketi
saklanır. Böylece SHAP'ın doğru nedeni bulup bulmadığı ölçülebilir.

Çalıştırma:  uv run python -m simulator.generate
Çıktı:       data/sim/{machines,mes_hourly,downtime_events,sap_notifications,pm_orders}.parquet
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from simulator.config import (
    CAUSES,
    HOURS_PER_MONTH,
    LINES,
    MACHINE_TYPES,
    OTHER_CODE,
    STOP_CODES,
    MachineType,
    SimConfig,
)
from simulator.sap_texts import notification_text

OUT_DIR = Path(__file__).resolve().parents[1] / "data" / "sim"


@dataclass
class Episode:
    cause: str
    t0: int
    lead: int
    amp: float
    fails: bool

    @property
    def end(self) -> int:
        return self.t0 + self.lead


def _ramp(h: int, ep: Episode) -> float:
    """0 → 1 arasında hızlanan bozulma eğrisi; duruşa yaklaştıkça dikleşir."""
    x = (h - ep.t0) / max(ep.lead, 1)
    return float(np.clip(x, 0.0, 1.0) ** 1.6) * ep.amp


def simulate_machine(mid: str, line: str, mt: MachineType, cfg: SimConfig, rng: np.random.Generator):
    T = cfg.hours
    causes = cfg.causes
    ep_causes = [k for k, c in causes.items() if c.weight > 0]
    ep_weights = np.array([causes[k].weight for k in ep_causes])
    ep_weights = ep_weights / ep_weights.sum()

    # Makineye özgü küçük farklar (aynı tip makineler birebir aynı değildir)
    temp_base = mt.temp_base_c + rng.normal(0, 1.5)
    vib_base = mt.vib_base_mm_s * rng.uniform(0.9, 1.1)
    cur_base = mt.current_base_a * rng.uniform(0.95, 1.05)
    cyc_base = mt.planned_cycle_s * rng.uniform(0.98, 1.02)
    pm_interval_h = mt.pm_interval_days * 24

    cols = {k: np.zeros(T) for k in ("cycle_time_s", "micro_stops", "vibration_mm_s", "temp_c", "current_a",
                                      "run_min", "planned_stop_min", "unplanned_stop_min", "parts")}
    events: list[dict] = []
    pm_orders: list[dict] = []

    h_ep = cfg.episodes_per_month / HOURS_PER_MONTH
    h_sudden = cfg.sudden_per_month / HOURS_PER_MONTH

    # Planlı bakım takvimi
    last_pm = -int(rng.integers(0, pm_interval_h))
    next_pm_planned = last_pm + pm_interval_h
    next_pm_actual = next_pm_planned

    def schedule_next_pm(now: int):
        nonlocal next_pm_planned, next_pm_actual
        next_pm_planned = now + pm_interval_h
        delay = 0
        if rng.random() < cfg.pm_delay_prob:
            delay = int(rng.integers(cfg.pm_delay_days[0], cfg.pm_delay_days[1] + 1)) * 24
        next_pm_actual = next_pm_planned + delay

    if next_pm_planned <= 0:
        schedule_next_pm(0)

    episode: Episode | None = None
    benign: Episode | None = None
    down_min_left = 0.0
    pm_h_left = 0
    unplanned_offset = 0.0
    t = 0
    while t < T:
        hour_of_day = t % 24
        night = hour_of_day < 8
        planned_min = 0.0
        unplanned_min = 0.0

        # ── Planlı bakım ────────────────────────────────────
        if pm_h_left == 0 and down_min_left <= 0 and t >= next_pm_actual:
            pm_h_left = cfg.pm_duration_h
            pm_orders.append({
                "machine_id": mid, "planned_h": next_pm_planned, "actual_h": t,
                "delay_days": round((t - next_pm_planned) / 24, 1),
            })
            episode = None  # bakım, başlamış bozulmayı da giderir
            benign = None
            last_pm = t
            schedule_next_pm(t)
        if pm_h_left > 0:
            planned_min = 60.0
            pm_h_left -= 1

        # ── Yeni bozulma / ani arıza ────────────────────────
        overdue_days = max(0.0, (t - next_pm_planned) / 24)
        if episode is None and down_min_left <= 0 and pm_h_left == 0:
            if overdue_days > 0 and rng.random() < cfg.overdue_hazard_per_day * overdue_days:
                c = causes["bakim_gecikmesi"]
                episode = Episode("bakim_gecikmesi", t, int(rng.uniform(*c.lead_h)), rng.uniform(0.8, 1.15), True)
            elif rng.random() < h_ep:
                key = str(rng.choice(ep_causes, p=ep_weights))
                c = causes[key]
                fails = rng.random() > cfg.self_heal_share
                episode = Episode(key, t, int(rng.uniform(*c.lead_h)), rng.uniform(0.65, 1.25), fails)
            elif rng.random() < h_sudden:
                episode = Episode("ani_ariza", t, 0, 0.0, True)
        if benign is None and episode is None and rng.random() < h_ep * cfg.benign_share / (1 - cfg.benign_share):
            key = str(rng.choice(ep_causes, p=ep_weights))
            c = causes[key]
            benign = Episode(key, t, int(rng.uniform(*c.lead_h)), rng.uniform(0.4, 0.85), False)

        # ── Sinyal kaymaları ────────────────────────────────
        drift = {"cycle_pct": 0.0, "micro_add": 0.0, "vib_add": 0.0, "temp_add": 0.0, "current_pct": 0.0}
        for ep in (episode, benign):
            if ep is None or ep.cause == "ani_ariza":
                continue
            r = _ramp(t, ep)
            c = causes[ep.cause]
            for k in drift:
                drift[k] += r * getattr(c, k)
        # Geciken bakım her durumda hafif yük bindirir
        wear = min(overdue_days / 20, 0.6)
        drift["current_pct"] += 0.03 * wear
        drift["micro_add"] += 0.6 * wear

        # ── Duruş başlıyor mu? ──────────────────────────────
        if episode is not None and down_min_left <= 0 and t >= episode.end:
            if episode.fails:
                c = causes[episode.cause]
                dur = float(np.clip(rng.lognormal(math.log(c.duration_median_min), 0.55), 8, 480))
                start_min = float(rng.uniform(0, 59))
                code = rng.choice(STOP_CODES[episode.cause])
                if rng.random() < cfg.wrong_code_rate:
                    code = OTHER_CODE
                events.append({
                    "machine_id": mid, "start_h": t, "start_min": round(start_min, 1),
                    "duration_min": round(dur, 1), "cause": episode.cause, "mes_stop_code": str(code),
                    "lead_h": episode.lead,
                })
                down_min_left = dur + start_min  # bu saatin başından itibaren sayılır
                unplanned_offset = start_min
            episode = None
            benign = None
        if benign is not None and t >= benign.end + 6:
            benign = None

        if down_min_left > 0:
            offset = unplanned_offset
            avail = 60.0 - planned_min - offset
            unplanned_min = float(min(max(avail, 0.0), down_min_left - offset))
            down_min_left -= 60.0
            unplanned_offset = 0.0
            if down_min_left <= 0:
                down_min_left = 0.0

        # ── Saatlik ölçümler ────────────────────────────────
        run_min = max(0.0, 60.0 - planned_min - unplanned_min)
        cyc = cyc_base * (1 + rng.normal(0, 0.022) + drift["cycle_pct"])
        micro_lambda = (1.3 if night else 0.9) + drift["micro_add"]
        micro = rng.poisson(micro_lambda * run_min / 60) if run_min > 0 else 0
        micro_loss_min = micro * rng.uniform(0.4, 1.2)
        effective = max(0.0, run_min - micro_loss_min)
        load = run_min / 60
        cols["cycle_time_s"][t] = cyc if run_min > 0 else np.nan
        cols["micro_stops"][t] = micro
        cols["vibration_mm_s"][t] = (vib_base + drift["vib_add"]) * (0.6 + 0.4 * load) + rng.normal(0, 0.24)
        cols["temp_c"][t] = (temp_base + 2.2 * math.sin(2 * math.pi * (hour_of_day - 9) / 24)
                             + drift["temp_add"] * load + rng.normal(0, 1.0) - (8 * (1 - load)))
        cols["current_a"][t] = cur_base * (1 + drift["current_pct"] + rng.normal(0, 0.02)) * load
        cols["run_min"][t] = run_min
        cols["planned_stop_min"][t] = planned_min
        cols["unplanned_stop_min"][t] = unplanned_min
        cols["parts"][t] = math.floor(effective * 60 / cyc) if run_min > 0 else 0
        t += 1

    hourly = pd.DataFrame(cols)
    for c in ("vibration_mm_s", "temp_c", "current_a"):
        hourly.loc[rng.random(T) < 0.01, c] = np.nan  # sensör/PLC okuma kesintisi
    hourly.insert(0, "h", np.arange(T))
    hourly.insert(0, "machine_id", mid)
    return hourly, events, pm_orders, {
        "machine_id": mid, "line": line, "type_key": mt.key, "type_label": mt.label,
        "planned_cycle_s": round(cyc_base, 2), "temp_base_c": round(temp_base, 2),
        "vib_base_mm_s": round(vib_base, 3), "current_base_a": round(cur_base, 2),
        "pm_interval_days": mt.pm_interval_days,
    }


def generate(cfg: SimConfig = SimConfig(), out_dir: Path = OUT_DIR) -> dict[str, pd.DataFrame]:
    rng = np.random.default_rng(cfg.seed)
    start = pd.Timestamp(cfg.start)
    hourly_all, events_all, pm_all, machines = [], [], [], []
    n = 0
    for li, line in enumerate(LINES):
        for mt in MACHINE_TYPES[: cfg.machines_per_line]:
            n += 1
            mid = f"M{n:02d}"
            h, ev, pm, meta = simulate_machine(mid, line, mt, cfg, rng)
            hourly_all.append(h)
            events_all += ev
            pm_all += pm
            machines.append(meta | {"name": f"{line} · {mt.label}"})

    hourly = pd.concat(hourly_all, ignore_index=True)
    hourly["ts"] = start + pd.to_timedelta(hourly["h"], unit="h")
    events = pd.DataFrame(events_all).sort_values(["start_h", "machine_id"]).reset_index(drop=True)
    events.insert(0, "event_id", [f"D{i + 1:05d}" for i in range(len(events))])
    events["start_ts"] = start + pd.to_timedelta(events["start_h"], unit="h") + pd.to_timedelta(events["start_min"], unit="m")
    pm = pd.DataFrame(pm_all)
    pm["planned_ts"] = start + pd.to_timedelta(pm["planned_h"], unit="h")
    pm["actual_ts"] = start + pd.to_timedelta(pm["actual_h"], unit="h")
    machines_df = pd.DataFrame(machines)

    # SAP PM arıza bildirimleri (M2): her duruş sonrası bakımcının yazdığı kısa metin
    notif_rng = np.random.default_rng(cfg.seed + 1)
    notifs = []
    for i, ev in enumerate(events.itertuples()):
        mt = machines_df.set_index("machine_id").loc[ev.machine_id]
        short, long = notification_text(ev.cause, mt.type_label, notif_rng)
        notifs.append({
            "notif_no": f"1000{4520 + i:06d}", "notif_type": "M2", "machine_id": ev.machine_id,
            "event_id": ev.event_id, "created_ts": ev.start_ts + pd.Timedelta(minutes=float(ev.duration_min) + 15),
            "short_text": short, "long_text": long, "downtime_min": ev.duration_min,
        })
    sap = pd.DataFrame(notifs)

    out_dir.mkdir(parents=True, exist_ok=True)
    frames = {"machines": machines_df, "mes_hourly": hourly, "downtime_events": events,
              "sap_notifications": sap, "pm_orders": pm}
    for name, df in frames.items():
        df.to_parquet(out_dir / f"{name}.parquet", index=False)
    return frames


def summarize(frames: dict[str, pd.DataFrame]) -> str:
    ev = frames["downtime_events"]
    months = frames["mes_hourly"]["h"].max() / HOURS_PER_MONTH
    lines = [
        f"Makine: {len(frames['machines'])} · saatlik satır: {len(frames['mes_hourly']):,}",
        f"Plansız duruş: {len(ev)} (makine başına ayda {len(ev) / len(frames['machines']) / months:.2f})",
        f"Ortalama duruş: {ev['duration_min'].mean():.0f} dk · medyan {ev['duration_min'].median():.0f} dk",
        "Neden dağılımı: " + ", ".join(f"{k}={v}" for k, v in ev["cause"].value_counts().items()),
        f"MES kodu 'Diğer' oranı: {(ev['mes_stop_code'] == OTHER_CODE).mean():.0%}",
        f"Planlı bakım: {len(frames['pm_orders'])} · gecikmeli: {(frames['pm_orders']['delay_days'] > 0).mean():.0%}",
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    print(summarize(generate()))
