#!/bin/bash
# Мутационная проверка v1.4.6 Gapless (протокол «честных тестов»):
# каждый мутант ОБЯЗАН дать КРАСНЫЙ test_gapless.py, после восстановления — ЗЕЛЁНЫЙ.
#   m1: детект сброса позиции снят  -> граница не ловится     -> A3 красный
#   m2: гейт speed_enabled() в queue_next снят -> A7 красный
#   m3: гейт gapless_enabled в prepare снят    -> очередь при выкл опции -> B4 красный
#   m4: дефолт gapless=True                    -> «аудио молча поменяли» -> B1 красный
set -u
cd "$(dirname "$0")/.."
if [ -z "${DISPLAY:-}" ]; then
    export DISPLAY=:98
    if ! xdpyinfo -display "$DISPLAY" >/dev/null 2>&1; then
        setsid nohup Xvfb :98 -screen 0 1280x800x24 >/tmp/xvfb_mut.log 2>&1 < /dev/null &
        sleep 1.5
    fi
fi
BAK=/tmp/main_backup_g146.py
BAKU=/tmp/utils_backup_g146.py
cp music_player/main.py "$BAK"
cp music_player/audio_player.py /tmp/ap_backup_g146.py
cp music_player/utils.py "$BAKU"
trap 'cp "$BAK" music_player/main.py; cp /tmp/ap_backup_g146.py music_player/audio_player.py; cp "$BAKU" music_player/utils.py' EXIT

run() {
    if timeout 200 python3 scripts/test_gapless.py >/tmp/mut_g146.log 2>&1; then
        echo "    -> GREEN (стенд пропустил мутанта!) ПЛОХО"
        return 1
    fi
    local n
    n=$(grep -c "^FAIL" /tmp/mut_g146.log || true)
    echo "    -> RED, FAIL=$n:"
    grep "^FAIL" /tmp/mut_g146.log | sed 's/^/       /' | head -3
    return 0
}

apply() {  # apply <цель-файла> <файл-мутанта>
    python3 - "$1" "$2" <<'EOF'
import sys
target, mut = sys.argv[1], sys.argv[2]
old, new = open(mut, encoding="utf-8").read().split("==>>")
s = open(target, encoding="utf-8").read()
assert old in s, "цель мутации не найдена в " + target
open(target, "w", encoding="utf-8").write(s.replace(old, new, 1))
EOF
}

mkdir -p /tmp/muts146

cat > /tmp/muts146/m1.py <<'EOF'
                    if (self._queued_next is not None and prev_raw is not None
                            and raw < prev_raw - 500
                            and time.time() >= self._seek_guard_until):
==>>                    if (False and self._queued_next is not None and prev_raw is not None
                            and raw < prev_raw - 500
                            and time.time() >= self._seek_guard_until):
EOF

cat > /tmp/muts146/m2.py <<'EOF'
            if self.speed_enabled():
                log_info("[GAPLESS] выключен: активны Speed/Pitch/EQ")
                return False
==>>            if False:
                log_info("[GAPLESS] выключен: активны Speed/Pitch/EQ")
                return False
EOF

cat > /tmp/muts146/m3.py <<'EOF'
        try:
            if not self.gapless_enabled:
                return
            idx = self._gapless_next_index()
==>>        try:
            if False:
                return
            idx = self._gapless_next_index()
EOF

cat > /tmp/muts146/m4.py <<'EOF'
            "gapless": False
==>>            "gapless": True
EOF

echo "=== БАЗА (без мутаций) ==="
if timeout 200 python3 scripts/test_gapless.py >/tmp/mut_g146_base.log 2>&1; then
    echo "    -> GREEN (база зелёная, как положено)"
else
    echo "    -> RED НА БАЗЕ! Стенд сломан без мутаций, протокол недействителен"
    exit 1
fi

fail=0
for m in m1 m2 m3 m4; do
    echo "=== Мутант $m ==="
    case $m in
        m1|m2) apply music_player/audio_player.py /tmp/muts146/$m.py ;;
        m3) apply music_player/main.py /tmp/muts146/$m.py ;;
        m4) apply music_player/utils.py /tmp/muts146/$m.py ;;
    esac
    run || fail=1
done

exit $fail
