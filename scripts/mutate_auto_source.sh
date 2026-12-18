#!/bin/bash
# Мутационная проверка опции «Авто-источник» v1.4.5 (протокол «честных тестов»):
# ломаем подмену пятью способами — каждый мутант ОБЯЗАН дать КРАСНЫЙ
# test_auto_source.py, после восстановления — ЗЕЛЁНЫЙ.
#   m1: дефолт опции False               -> подмены нет      -> T0.1/T1 красный
#   m2: хук в _request_fallback убран    -> подмены нет      -> T1 красный
#   m3: отклоняющий guard длительности снят -> чужая песня = «та же» -> T4b красный
#   m4: exclude=tried убран              -> цепочка по кругу -> T5.2 красный
#   m5: допуск длительности сломан (500мс)-> та же песня отвергается -> T4 красный
set -u
cd "$(dirname "$0")/.."
# Стенд поднимает настоящий Tk: без DISPLAY идём через Xvfb
if [ -z "${DISPLAY:-}" ]; then
    export DISPLAY=:98
    if ! xdpyinfo -display "$DISPLAY" >/dev/null 2>&1; then
        setsid nohup Xvfb :98 -screen 0 1280x800x24 >/tmp/xvfb_mut.log 2>&1 < /dev/null &
        sleep 1.5
    fi
fi
MAIN=music_player/main.py
BAK=/tmp/main_backup_as.py
cp "$MAIN" "$BAK"
trap 'cp "$BAK" "$MAIN"' EXIT

run() {
    if timeout 300 python3 scripts/test_auto_source.py >/tmp/mut_as.log 2>&1; then
        echo "    -> GREEN (стенд пропустил мутанта!) ПЛОХО"
        return 1
    fi
    local n
    n=$(grep -c "^FAIL" /tmp/mut_as.log || true)
    echo "    -> RED, FAIL=$n:"
    grep "^FAIL" /tmp/mut_as.log | sed 's/^/       /' | head -4
    return 0
}

apply() {  # apply <файл-мутанта>
    python3 - "$1" <<'EOF'
import sys
mut = open(sys.argv[1], encoding="utf-8").read()
old, new = mut.split("==>>")
p = "music_player/main.py"
s = open(p, encoding="utf-8").read()
assert old in s, "цель мутации не найдена в main.py"
open(p, "w", encoding="utf-8").write(s.replace(old, new, 1))
EOF
}

mkdir -p /tmp/muts

cat > /tmp/muts/m1.py <<'EOF'
        self.auto_source = bool(qcfg.get("auto_source", True))
==>>        self.auto_source = bool(qcfg.get("auto_source", False))
EOF

cat > /tmp/muts/m2.py <<'EOF'
        if self.auto_source and depth < self.fallback_limit \
                and self._auto_source_swap(track, depth, reason):
            return
==>>        if False and self.auto_source and depth < self.fallback_limit \
                and self._auto_source_swap(track, depth, reason):
            return
EOF

cat > /tmp/muts/m3.py <<'EOF'
            if abs(cdur - dur_ms) > tol:
                return None  # чужой трек с похожим названием (урок NetEase guard)
==>>            if False:
                return None  # чужой трек с похожим названием (урок NetEase guard)
EOF

cat > /tmp/muts/m4.py <<'EOF'
        tried = self._as_tried.setdefault(song, set())
        tried.add(track.get("source"))
        alt = self._find_on_other_sources(track, exclude=tried)
==>>        tried = self._as_tried.setdefault(song, set())
        tried.add(track.get("source"))
        alt = self._find_on_other_sources(track, exclude=())
EOF

cat > /tmp/muts/m5.py <<'EOF'
            tol = max(15000, int(dur_ms * 0.12))
==>>            tol = 500
EOF

echo "=== БАЗА (без мутаций) ==="
if timeout 300 python3 scripts/test_auto_source.py >/tmp/mut_as_base.log 2>&1; then
    echo "    -> GREEN (база зелёная, как положено)"
else
    echo "    -> RED НА БАЗЕ! Стенд сломан без мутаций, протокол недействителен"
    tail -20 /tmp/mut_as_base.log
    exit 1
fi

rc=0
for m in m1 m2 m3 m4 m5; do
    echo "=== МУТАЦИЯ $m ==="
    cp "$BAK" "$MAIN"
    apply /tmp/muts/$m.py || exit 1
    run || rc=1
done
cp "$BAK" "$MAIN"

if [ "$rc" -eq 0 ]; then
    echo "=== ВСЕ 5 МУТАНТОВ ПОЙМАНЫ, БАЗА ЗЕЛЁНАЯ — протокол честный ==="
else
    echo "=== ЕСТЬ ПРОПУЩЕННЫЕ МУТАНТЫ — стенд не ловит ==="
fi
exit $rc
