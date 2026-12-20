#!/bin/bash
# Мутационный протокол v1.4.7: профиль артиста (агрегация каналов).
# База GREEN, затем 5 мутантов в artist_profile.py / youtube_api.py /
# utils.py / yt_worker.py — каждый должен дать FAIL в test_artist_profile.py.
# Запуск: bash scripts/mutate_artist147.sh
set -u
cd "$(dirname "$0")/.."
T=scripts/test_artist_profile.py

run_green() {
    echo "=== БАЗА (до мутантов) ==="
    python3 "$T" >/tmp/mut_artist_base.log 2>&1
    rc=$?
    grep -c "^PASS" /tmp/mut_artist_base.log | xargs echo "PASS:"
    if [ $rc -eq 0 ]; then echo "БАЗА GREEN"; else echo "БАЗА RED — мутационный протокол отменён"; exit 1; fi
}

mutate() {  # $1 имя, $2 sed-выражение
    cp music_player/"$3" /tmp/mut_artist_backup.py
    sed -i "$2" music_player/"$3"
    python3 "$T" >/tmp/mut_artist_$1.log 2>&1
    rc=$?
    n_fail=$(grep -c "^FAIL" /tmp/mut_artist_$1.log)
    cp /tmp/mut_artist_backup.py music_player/"$3"
    if [ $rc -ne 0 ] && [ "$n_fail" -gt 0 ]; then
        echo "МУТАНТ $1 ПОЙМАН (FAIL=$n_fail)"
    else
        echo "МУТАНТ $1 ПРОПУЩЕН (rc=$rc, FAIL=$n_fail) — тест слаб!"
        FAILED=1
    fi
}

FAILED=0
run_green

# m1: агрегация отключена — профиль всегда строится из канала трека
mutate m1 "s/if channels:$/if False:/" artist_profile.py

# m2: имя артиста не переписывается — треки остаются с чужим artist
mutate m2 "s/t\[\"artist\"\] = matched_artist/pass  # t[\"artist\"]/" artist_profile.py

# m3: score-сверка снята — берутся любые каналы (мусор Lyrics/TV)
mutate m3 "s/def channel_name_score(ch_name, artist):/def channel_name_score(ch_name, artist):\n    return 3/" utils.py

# m4: фолбэк-цепочка без youtube — старое избранное не спасается
mutate m4 "s/FALLBACK_CHAIN = (\"audius\", \"hearthis\", \"ccmixter\", \"youtube\", \"itunes\")/FALLBACK_CHAIN = (\"audius\", \"hearthis\", \"ccmixter\", \"itunes\")/" artist_profile.py

# m5: подмена имени канала в воркере снята — artist='YouTube' в листинге
mutate m5 "s/if t.get(\"artist\") in (\"\", \"YouTube\") and ch_name:/if False:/" yt_worker.py

echo "---"
if [ $FAILED -eq 0 ]; then echo "ИТОГ: все мутанты пойманы, база GREEN"; else echo "ИТОГ: ЕСТЬ ПРОПУЩЕННЫЕ МУТАНТЫ"; exit 1; fi
