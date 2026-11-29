"""Uygulama durumu: risk motoru ve demo saati (simülasyon zamanı)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Request

from backend.services.risk import RiskEngine

SHIFTS = ("Gece vardiyası (00–08)", "Gündüz vardiyası (08–16)", "Akşam vardiyası (16–24)")


@dataclass
class AppState:
    engine: RiskEngine
    demo_start_h: int
    h: int

    def clamp(self, h: int) -> int:
        return max(24 * 7, min(h, self.engine.max_h))

    def shift_label(self) -> str:
        return SHIFTS[(self.h % 24) // 8]


def get_state(request: Request) -> AppState:
    return request.app.state.fp


StateDep = Annotated[AppState, Depends(get_state)]
