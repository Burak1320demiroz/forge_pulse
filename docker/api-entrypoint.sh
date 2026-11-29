#!/bin/sh
# İlk açılışta sentetik veriyi ve modeli üretir (~30 sn); sonraki açılışlarda volume'dan okur.
set -e
if [ ! -f /app/models/model.txt ]; then
  echo "İlk açılış: sentetik veri ve model üretiliyor…"
  python -m simulator.generate
  python -m ml.train
fi
exec uvicorn backend.main:app --host 0.0.0.0 --port 8000
