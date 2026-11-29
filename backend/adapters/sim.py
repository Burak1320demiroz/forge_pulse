"""MVP adapter'ları: simülatör çıktısını MES gibi, yerel tabloyu SAP PM gibi sunar."""

from __future__ import annotations

from functools import cached_property
from pathlib import Path

import pandas as pd
from sqlmodel import Session, func, select

from backend.adapters.base import NewNotification
from backend.db import SapNotification, engine

NOTIF_START = 5_000_000  # mock SAP bildirim numaraları 1005000000'dan başlar


class SimMES:
    def __init__(self, sim_dir: Path):
        self._dir = sim_dir

    @cached_property
    def _machines(self) -> pd.DataFrame:
        return pd.read_parquet(self._dir / "machines.parquet")

    @cached_property
    def _hourly(self) -> pd.DataFrame:
        return pd.read_parquet(self._dir / "mes_hourly.parquet")

    @cached_property
    def _events(self) -> pd.DataFrame:
        return pd.read_parquet(self._dir / "downtime_events.parquet")

    def machines(self) -> pd.DataFrame:
        return self._machines

    def hourly(self) -> pd.DataFrame:
        return self._hourly

    def downtime_events(self) -> pd.DataFrame:
        # Simülatörün "doğru neden" etiketi MES'te yoktur; çekirdeğe sızmasın diye çıkarılır.
        return self._events.drop(columns=["cause", "lead_h"])


class MockSAP:
    def __init__(self, sim_dir: Path):
        self._dir = sim_dir

    @cached_property
    def _pm(self) -> pd.DataFrame:
        return pd.read_parquet(self._dir / "pm_orders.parquet")

    @cached_property
    def _notifs(self) -> pd.DataFrame:
        return pd.read_parquet(self._dir / "sap_notifications.parquet")

    def pm_orders(self) -> pd.DataFrame:
        return self._pm

    def notifications(self) -> pd.DataFrame:
        return self._notifs.drop(columns=["event_id"])

    def create_notification(self, machine_id: str, short_text: str, long_text: str, priority: str) -> NewNotification:
        with Session(engine) as s:
            n = s.exec(select(func.count()).select_from(SapNotification)).one()
            row = SapNotification(notif_no=f"10{NOTIF_START + n + 1:08d}", machine_id=machine_id,
                                  short_text=short_text[:40], long_text=long_text, priority=priority)
            s.add(row)
            s.commit()
            s.refresh(row)
            return NewNotification(row.notif_no, row.machine_id, row.short_text, row.priority, row.created_ts.isoformat())
