"""Simülatör parametreleri.

Canlıda bu değerler gerçek tesisten alınan *toplulaştırılmış* istatistiklerle doldurulur
(duruş sıklığı, süre dağılımı, duruş kodu oranları). Ham kayıt kullanılmaz.
"""

from dataclasses import dataclass, field

HOURS_PER_MONTH = 30 * 24


@dataclass(frozen=True)
class MachineType:
    key: str
    label: str
    planned_cycle_s: float
    temp_base_c: float
    vib_base_mm_s: float
    current_base_a: float
    pm_interval_days: int


MACHINE_TYPES: tuple[MachineType, ...] = (
    MachineType("cnc", "CNC Torna", 42.0, 48.0, 2.2, 31.0, 28),
    MachineType("pres", "Hidrolik Pres", 12.0, 54.0, 3.1, 58.0, 21),
    MachineType("enjeksiyon", "Plastik Enjeksiyon", 28.0, 62.0, 1.6, 44.0, 30),
    MachineType("kaynak", "Kaynak Robotu", 55.0, 41.0, 1.2, 26.0, 35),
    MachineType("paketleme", "Paketleme", 6.0, 37.0, 1.9, 12.0, 25),
)

LINES = ("Hat 1", "Hat 2", "Hat 3", "Hat 4")


@dataclass(frozen=True)
class Cause:
    key: str
    label: str
    weight: float  # bozulma epizotları arasındaki payı (bakım gecikmesi ayrı modellenir)
    lead_h: tuple[float, float]  # bozulmanın duruştan kaç saat önce başladığı
    duration_median_min: float
    # Tam şiddette sinyal kaymaları
    cycle_pct: float = 0.0
    micro_add: float = 0.0
    vib_add: float = 0.0
    temp_add: float = 0.0
    current_pct: float = 0.0


CAUSES: dict[str, Cause] = {
    c.key: c
    for c in (
        Cause("rulman_asinmasi", "Rulman aşınması", 0.24, (6, 40), 95, vib_add=1.45, temp_add=2.5, current_pct=0.03),
        Cause("cevrim_kaymasi", "Takım aşınması / çevrim süresi kayması", 0.27, (5, 36), 40, cycle_pct=0.075, micro_add=0.8),
        Cause("mikro_durus", "Besleme / sensör arızası", 0.22, (4, 30), 30, micro_add=3.4, cycle_pct=0.02),
        Cause("asiri_isinma", "Soğutma yetersizliği / aşırı ısınma", 0.27, (5, 30), 55, temp_add=6.5, current_pct=0.04, vib_add=0.3),
        Cause("bakim_gecikmesi", "Geciken periyodik bakım", 0.0, (6, 30), 70, current_pct=0.09, micro_add=1.0, vib_add=0.4, temp_add=1.2),
        Cause("ani_ariza", "Ani elektrik arızası (öncü belirti yok)", 0.0, (0, 0), 35),
    )
}

# MES'te operatörün seçtiği duruş kodları. Kodlar her zaman doğru seçilmez (bkz. wrong_code_rate).
STOP_CODES: dict[str, tuple[str, ...]] = {
    "rulman_asinmasi": ("M-210 Mekanik arıza · rulman", "M-200 Mekanik arıza"),
    "cevrim_kaymasi": ("T-110 Takım değişimi (plansız)", "K-300 Kalite / ölçü sapması"),
    "mikro_durus": ("E-410 Besleme arızası", "S-420 Sensör arızası"),
    "asiri_isinma": ("H-510 Soğutma arızası", "H-500 Aşırı sıcaklık alarmı"),
    "bakim_gecikmesi": ("M-200 Mekanik arıza", "Y-600 Yağlama eksikliği"),
    "ani_ariza": ("E-700 Elektrik arızası", "E-710 Sürücü hatası"),
}
OTHER_CODE = "D-999 Diğer / tanımsız"


@dataclass(frozen=True)
class SimConfig:
    seed: int = 42
    start: str = "2025-12-01 00:00"
    hours: int = 365 * 24
    machines_per_line: int = 5
    # Olay oranları (makine başına, ay başına)
    episodes_per_month: float = 1.15
    sudden_per_month: float = 0.22
    benign_share: float = 0.3  # duruşla bitmeyen, benzer görünen bozulmalar (zor örnekler)
    self_heal_share: float = 0.12  # gerçek bozulma ama duruş olmadan söner
    # Planlı bakım
    pm_duration_h: int = 4
    pm_delay_prob: float = 0.3
    pm_delay_days: tuple[int, int] = (4, 16)
    overdue_hazard_per_day: float = 0.0011
    # MES kodu doğruluğu
    wrong_code_rate: float = 0.2
    causes: dict = field(default_factory=lambda: CAUSES)
