"""MES ve SAP PM'e erişimin tek kapısı.

Çekirdek (risk, açıklama, onay) yalnızca bu arayüzleri tanır. Yeni tesis = yeni adapter:
  MVP    → SimMES (simülatör parquet), MockSAP (yerel tablo)
  Canlı  → MES veritabanı adapter'ı, SAP PM OData/BAPI adapter'ı
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

import pandas as pd


class MESAdapter(Protocol):
    def machines(self) -> pd.DataFrame:
        """machine_id, name, line, type_key, type_label + makine normalleri."""
        ...

    def hourly(self) -> pd.DataFrame:
        """Saatlik çevrim süresi, sayaç, mikro duruş, sensör ve duruş dakikaları."""
        ...

    def downtime_events(self) -> pd.DataFrame:
        """Plansız duruş olayları (başlangıç saati, süre, MES duruş kodu)."""
        ...


@dataclass(frozen=True)
class NewNotification:
    notif_no: str
    machine_id: str
    short_text: str
    priority: str
    created_ts: str


class SAPAdapter(Protocol):
    def pm_orders(self) -> pd.DataFrame:
        """Planlı bakım iş emirleri (planlanan ve gerçekleşen tarih)."""
        ...

    def notifications(self) -> pd.DataFrame:
        """Geçmiş arıza bildirimleri (M2): kısa ve uzun metin."""
        ...

    def create_notification(self, machine_id: str, short_text: str, long_text: str, priority: str) -> NewNotification:
        """Bakım bildirimi açar. YALNIZCA insan onayından sonra çağrılır."""
        ...
