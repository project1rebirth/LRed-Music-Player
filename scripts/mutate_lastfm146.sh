#!/bin/bash
# Мутационная проверка v1.4.6 Last.fm (протокол «честных тестов»):
#   m1: правило скроббла выкошено (недослушанное скробблится)  -> D1/D6 красный
#   m2: clean_title перестал чистить                          -> D2 красный
#   m3: в подпись просочился format/sk вне алфавита           -> D3/D5 красный
#   m4: превью-диалог показывается на каждом треке            -> E1 красный
set -u
cd "$(dirname "$0")/.."
if [ -z "${DISPLAY:-}" ]; then
    export DISPLAY=:98
    if ! xdpyinfo -display "$DISPLAY" >/dev/null 2>&1; then
        setsid nohup Xvfb :98 -screen 0 1280x800x24 >/tmp/xvfb_mut.log 2>&1 < /dev/null &
        sleep 1.5
    fi
fi
BAK_LFM=/tmp/lfm_backup.py
BAK_MAIN=/tmp/main_backup_lfm146.py
cp music_player/lastfm.py "$BAK_LFM"
cp music_player/main.py "$BAK_MAIN"
trap 'cp "$BAK_LFM" music_player/lastfm.py; cp "$BAK_MAIN" music_player/main.py' EXIT

run_lastfm() {
    if timeout 200 python3 scripts/test_lastfm.py >/tmp/mut_lfm.log 2>&1; then
        echo "    -> GREEN (стенд пропустил мутанта!) ПЛОХО"
        return 1
    fi
    local n
    n=$(grep -c "^FAIL" /tmp/mut_lfm.log || true)
    echo "    -> RED, FAIL=$n:"
    grep "^FAIL" /tmp/mut_lfm.log | sed 's/^/       /' | head -3
    return 0
}

run_features() {
    if timeout 200 python3 scripts/test_features146.py >/tmp/mut_f146.log 2>&1; then
        echo "    -> GREEN (стенд пропустил мутанта!) ПЛОХО"
        return 1
    fi
    local n
    n=$(grep -c "^FAIL" /tmp/mut_f146.log || true)
    echo "    -> RED, FAIL=$n:"
    grep "^FAIL" /tmp/mut_f146.log | sed 's/^/       /' | head -3
    return 0
}

apply() {  # apply <цель> <мутант>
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

echo "=== БАЗА: test_lastfm ==="
if timeout 200 python3 scripts/test_lastfm.py >/tmp/mut_lfm_base.log 2>&1; then
    echo "    -> GREEN"
else
    echo "    -> RED НА БАЗЕ! недействительно"; exit 1
fi
echo "=== БАЗА: test_features146 ==="
if timeout 200 python3 scripts/test_features146.py >/tmp/mut_f146_base.log 2>&1; then
    echo "    -> GREEN"
else
    echo "    -> RED НА БАЗЕ! недействительно"; exit 1
fi

fail=0

cat > /tmp/muts146/lm1.py <<'EOF'
    if played < SCROBBLE_MIN_S:
        return False
==>>    if False:
        return False
EOF
echo "=== Мутант lm1: правило скроббла снято ==="
apply music_player/lastfm.py /tmp/muts146/lm1.py
run_lastfm || fail=1

cat > /tmp/muts146/lm2.py <<'EOF'
                   " feat. ", " feat ", " ft. ", " ft "):
==>>                   "_no_marker_", "_no_marker2_", " ft. ", " ft "):
EOF
echo "=== Мутант lm2: feat-маркеры выкошены ==="
apply music_player/lastfm.py /tmp/muts146/lm2.py
run_lastfm || fail=1

cat > /tmp/muts146/lm3.py <<'EOF'
        concat = "".join(f"{k}{params[k]}" for k in sorted(params) if k != "format")
        return hashlib.md5((concat + secret).encode("utf-8")).hexdigest()
==>>        concat = "".join(f"{k}{params[k]}" for k in params)
        return hashlib.md5((concat + secret).encode("utf-8")).hexdigest()
EOF
echo "=== Мутант lm3: подпись без сортировки ключей ==="
apply music_player/lastfm.py /tmp/muts146/lm3.py
run_lastfm || fail=1

cat > /tmp/muts146/lm4.py <<'EOF'
        if getattr(self, "_preview_warned", False):
            return
        self._preview_warned = True
==>>        if False:
            return
        self._preview_warned = True
EOF
echo "=== Мутант lm4: диалог превью на каждом треке ==="
apply music_player/main.py /tmp/muts146/lm4.py
run_features || fail=1

exit $fail
