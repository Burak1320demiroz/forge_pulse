"""Sunumda iddia ettiğimiz değişmez kuralların testleri.

Çalıştırma: uv run pytest -q   (önce: simulator.generate + ml.train)
"""

from __future__ import annotations

import json
import os
import tempfile

import pytest

os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.mkdtemp()}/test.db"
os.environ["DEMO_START_H"] = "7860"
os.environ["GROQ_API_KEY"] = ""  # .env doluysa bile testler dış servise gitmez (dotenv mevcut değeri ezmez)

from fastapi.testclient import TestClient  # noqa: E402

from backend.main import app  # noqa: E402


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def first_alert(client) -> dict:
    fleet = client.get("/api/fleet").json()
    m = next(m for m in fleet if m["score"] >= 50 and m["decision"] is None)
    return client.get(f"/api/machines/{m['machine_id']}").json()


def test_fleet_sorted_and_complete(client):
    fleet = client.get("/api/fleet").json()
    assert len(fleet) == 20
    scores = [m["score"] for m in fleet]
    assert scores == sorted(scores, reverse=True)
    assert all(0 <= s <= 100 for s in scores)
    # Risk asla yalnız renkle verilmez: her bandın etiketi ve ikonu var
    assert all(m["band"]["label"] and m["band"]["icon"] for m in fleet)


def test_llm_payload_is_anonymous(client):
    d = first_alert(client)
    payload = json.dumps(d["llm_payload"], ensure_ascii=False)
    for secret in (d["machine_id"], d["line"], d["name"]):
        assert secret not in payload, f"dil modeline kimlik bilgisi sızıyor: {secret}"
    assert set(d["llm_payload"]) == {"makine_tipi", "risk_skoru", "ufuk_saat", "faktorler", "onerilen_is", "benzer_gecmis_isler"}
    assert len(d["factors"]) <= 3


def test_template_fallback_without_key(client):
    d = first_alert(client)
    assert d["narrative_source"] == "sablon"
    assert d["narrative"]


def test_reject_requires_preset_reason_and_writes_nothing_to_sap(client):
    d = first_alert(client)
    r = client.post(f"/api/alerts/{d['alert_id']}/decision", json={"action": "ret"})
    assert r.status_code == 422
    r = client.post(f"/api/alerts/{d['alert_id']}/decision", json={"action": "ret", "reject_reason": "serbest metin"})
    assert r.status_code == 422
    r = client.post(f"/api/alerts/{d['alert_id']}/decision", json={"action": "ret", "reject_reason": "sorun_yok"})
    assert r.status_code == 200
    body = r.json()
    assert body["sap"] is None and body["decision"]["sap_notif_no"] is None


def test_approve_opens_exactly_one_sap_notification(client):
    d = first_alert(client)
    r = client.post(f"/api/alerts/{d['alert_id']}/decision", json={"action": "onay"})
    assert r.status_code == 200
    sap = r.json()["sap"]
    assert sap["notif_no"].startswith("10")
    assert len(sap["short_text"]) <= 40  # SAP kısa metin sınırı
    again = client.post(f"/api/alerts/{d['alert_id']}/decision", json={"action": "onay"})
    assert again.status_code == 409  # aynı uyarıya ikinci kayıt açılmaz


def test_below_threshold_creates_no_alert(client):
    fleet = client.get("/api/fleet").json()
    low = next(m for m in fleet if m["score"] < 50)
    d = client.get(f"/api/machines/{low['machine_id']}").json()
    assert d["alert_id"] is None and d["narrative_source"] == "sablon"


def test_backtest_meets_targets(client):
    k = client.get("/api/kpi").json()["backtest"]
    assert k["model"]["capture_rate"] >= 0.70
    assert k["model"]["false_alarm_per_machine_week"] <= 1.0
    eq = k["capture_at_fa"]["0.25"]
    assert eq["model"] > eq["baseline"]
