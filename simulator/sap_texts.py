"""Sentetik SAP PM bildirim metinleri.

Doküman bu metinlerin dil modeliyle üretilmesini öngörüyor; prototipte tekrarlanabilirlik için
şablon + rastgele varyasyon kullanılır. Gerçek kayıt veya kişi adı içermez.
"""

from __future__ import annotations

import numpy as np

_TEXTS: dict[str, list[tuple[str, str]]] = {
    "rulman_asinmasi": [
        ("Ana mil rulmanı değişti", "Titreşim artışı ve uğultu bildirildi. Ana mil ön rulmanında aşınma tespit edildi, rulman değiştirildi, yağlama yapıldı."),
        ("Rulman sesi - rulman yenilendi", "Mil yatağından anormal ses. Rulman bilyelerinde pitting; rulman seti yenilendi, hizalama kontrol edildi."),
        ("Motor rulmanı arızası", "Motor tarafı rulmanı ısınmış ve titreşim yüksek. Rulman değiştirildi, kaplin kontrol edildi."),
    ],
    "cevrim_kaymasi": [
        ("Takım aşınması - takım değişti", "Çevrim süresi uzadı, ölçü sapması başladı. Kesici takım aşınmış, takım değiştirildi, ofset ayarlandı."),
        ("Ölçü dışı parça / takım kırığı", "Son partide ölçü dışı parçalar. Takım ucu kırık bulundu; takım ve tutucu yenilendi."),
        ("Kalıp aşınması", "Çevrim süresi kademeli arttı, çapak oluştu. Kalıp yüzeyi temizlendi ve parlatıldı."),
    ],
    "mikro_durus": [
        ("Besleyici sıkışma", "Sık kısa duruşlar; besleme ünitesinde parça sıkışması. Kılavuz ray ayarlandı, sensör temizlendi."),
        ("Yaklaşım sensörü arızalı", "Sensör sinyali kesik kesik; mikro duruşlar arttı. Endüktif sensör değiştirildi, kablo bağlantısı yenilendi."),
        ("Pnömatik besleme arızası", "Silindir geç tepki veriyor, hat sürekli bekliyor. Valf temizlendi, hava hazırlayıcı filtresi değişti."),
    ],
    "asiri_isinma": [
        ("Soğutma suyu devresi tıkalı", "Yüksek sıcaklık alarmı ile duruş. Eşanjör tıkalı, devre temizlendi, soğutma suyu tamamlandı."),
        ("Fan arızası - aşırı ısınma", "Pano/motor sıcaklığı yükseldi. Soğutma fanı arızalı, fan değiştirildi."),
        ("Hidrolik yağ sıcaklığı yüksek", "Yağ sıcaklığı limit üstü. Yağ soğutucu temizlendi, yağ seviyesi tamamlandı."),
    ],
    "bakim_gecikmesi": [
        ("Yağlama eksikliği", "Periyodik bakım gecikmişti. Kızaklarda yağsızlık, sürtünme ve akım artışı. Genel yağlama ve filtre değişimi yapıldı."),
        ("Periyodik bakım sonrası kontrol", "Planlı bakım ertelenmişti; kayış gerginliği düşük, filtreler kirli. Bakım listesi tamamlandı."),
    ],
    "ani_ariza": [
        ("Sürücü hata verdi", "Servo sürücü aşırı akım hatası. Sürücü resetlendi, bağlantılar kontrol edildi."),
        ("Sigorta attı", "Ani enerji kesintisi; kontaktör yanmış. Kontaktör değiştirildi."),
    ],
}


def notification_text(cause: str, machine_label: str, rng: np.random.Generator) -> tuple[str, str]:
    options = _TEXTS[cause]
    short, long = options[int(rng.integers(len(options)))]
    return f"{machine_label}: {short}", long
