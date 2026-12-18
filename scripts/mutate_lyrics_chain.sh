#!/bin/bash
# Мутационная проверка фоллбэк-цепочки текстов v1.4.4 (протокол «честных тестов»):
# ломаем chain тремя способами — каждый мутант ОБЯЗАН дать КРАСНЫЙ
# test_lyrics_sources.py, после восстановления — ЗЕЛЁНЫЙ.
set -u
cd "$(dirname "$0")/.."
LY=music_player/lyrics.py
BAK=/tmp/lyrics_backup_chain.py
cp "$LY" "$BAK"
trap 'cp "$BAK" "$LY"' EXIT

run() {
    if timeout 120 python3 scripts/test_lyrics_sources.py >/tmp/mut_chain.log 2>&1; then
        echo "    -> GREEN (стенд пропустил мутанта!) ПЛОХО"
        return 1
    fi
    local n
    n=$(grep -c "^FAIL" /tmp/mut_chain.log || true)
    echo "    -> RED, FAIL=$n:"
    grep "^FAIL" /tmp/mut_chain.log | sed 's/^/       /' | head -5
    return 0
}

apply() {  # apply <файл-мутанта>
    python3 - "$1" <<'EOF'
import sys
mut = open(sys.argv[1], encoding="utf-8").read()
old, new = mut.split("==>>")
p = "music_player/lyrics.py"
s = open(p, encoding="utf-8").read()
assert old in s, "цель мутации не найдена в lyrics.py"
open(p, "w", encoding="utf-8").write(s.replace(old, new, 1))
EOF
}

mkdir -p /tmp/muts

cat > /tmp/muts/m1.py <<'EOF'
            if res.get("kind") in (K_SYNCED, K_INSTRUMENTAL):
                return res, saw_not_found, had_error
            if best is None:         # первый plain — кандидат, идём дальше за синхроном
                best = res
==>>            return res, saw_not_found, had_error
            if best is None:
                best = res
EOF

cat > /tmp/muts/m2.py <<'EOF'
            except Exception as e:   # источник не роняет фетч целиком
                log_error("Lyrics source", e)
                had_error = True
==>>            except Exception as e:
                log_error("Lyrics source", e)
                saw_not_found = True
EOF

cat > /tmp/muts/m3.py <<'EOF'
        for fn in (self._search_lrclib, self._search_netease, self._search_lyricsovh):
==>>        for fn in (self._search_lrclib,):
EOF

echo "=== БАЗА (фикс на месте) — обязан быть GREEN ==="
if timeout 120 python3 scripts/test_lyrics_sources.py >/tmp/mut_chain.log 2>&1; then
    echo "    -> GREEN"
else
    echo "    -> RED (база красная — сначала чини фикс!)"; grep "^FAIL" /tmp/mut_chain.log; exit 1
fi

rc=0
for m in m1 m2 m3; do
    echo "=== Мутант $m ==="
    apply "/tmp/muts/$m.py" || { echo "    мутация не применилась"; rc=1; continue; }
    run || rc=1
    cp "$BAK" "$LY"
done

if [ $rc -eq 0 ]; then echo "=== ИТОГ: все 3 мутанта красные, база зелёная ==="; else echo "=== ИТОГ: ЕСТЬ ПРОМАХИ — см. выше ==="; fi
exit $rc
