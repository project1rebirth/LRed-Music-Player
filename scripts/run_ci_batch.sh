#!/usr/bin/env bash
# Локальный прогон CI-набора: ./run_ci_batch.sh test1.py test2.py ...
# Окружение как в ci.yml: SDL dummy, MP_SETUP=0, xvfb-run для UI.
cd "$(dirname "$0")/.."
export SDL_AUDIODRIVER=dummy
export MP_SETUP=0
# xvfb-run требует xauth (в песочнице нет) — Xvfb поднимаем напрямую
if ! pgrep -f "Xvfb :99" >/dev/null; then
  (Xvfb :99 -screen 0 1280x900x24 >/tmp/xvfb.log 2>&1 &)
  sleep 1
fi
export DISPLAY=:99
fail=0
for t in "$@"; do
  echo "=== $t ==="
  if ! python3 "scripts/$t" > "/tmp/test_${t%.py}.log" 2>&1; then
    echo "FAILED: $t (хвост лога:)"
    tail -15 "/tmp/test_${t%.py}.log"
    fail=1
  else
    grep -E "ИТОГ|Итог|PASS=|PASS [0-9]+ /|ALL GREEN|ALL OK|ВСЕ|GREEN" "/tmp/test_${t%.py}.log" | tail -3 | sed 's/^/    /' || true
  fi
done
exit $fail
