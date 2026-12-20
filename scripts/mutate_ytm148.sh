#!/bin/bash
# Мутационный протокол v1.4.8: YouTube Music как основной поиск + JS-рантайм.
# База GREEN, затем 7 мутантов в youtube_api.py / yt_worker.py / main.py —
# каждый обязан дать FAIL в test_ytmusic.py.
# Запуск: bash scripts/mutate_ytm148.sh
set -u
cd "$(dirname "$0")/.."
T=scripts/test_ytmusic.py

run_green() {
    echo "=== БАЗА (до мутантов) ==="
    DISPLAY=:98 SDL_AUDIODRIVER=dummy MP_SETUP=0 python3 "$T" >/tmp/mut_ytm_base.log 2>&1
    rc=$?
    grep -c "^PASS" /tmp/mut_ytm_base.log | xargs echo "PASS:"
    if [ $rc -eq 0 ]; then echo "БАЗА GREEN"; else echo "БАЗА RED — мутационный протокол отменён"; exit 1; fi
}

mutate() {  # $1 имя, $2 файл, $3 sed-выражение
    cp music_player/"$2" /tmp/mut_ytm_backup.py
    sed -i "$3" music_player/"$2"
    DISPLAY=:98 SDL_AUDIODRIVER=dummy MP_SETUP=0 python3 "$T" >/tmp/mut_ytm_$1.log 2>&1
    rc=$?
    n_fail=$(grep -c "^FAIL" /tmp/mut_ytm_$1.log)
    cp /tmp/mut_ytm_backup.py music_player/"$2"
    if [ $rc -ne 0 ] && [ "$n_fail" -gt 0 ]; then
        echo "МУТАНТ $1 ПОЙМАН (FAIL=$n_fail)"
    else
        echo "МУТАНТ $1 ПРОПУЩЕН (rc=$rc, FAIL=$n_fail) — тест слаб!"
        FAILED=1
    fi
}

FAILED=0
run_green

# m1: фильтр не-видео снят — в треки утекают каналы/плейлисты/альбомы
mutate m1 youtube_api.py "s/if len(vid) != 11 or vid.startswith(_YTM_NOT_VIDEO):/if False:/"

# m2: канал артиста не распознаётся — artist_id пуст (профиль артиста умирает)
mutate m2 youtube_api.py "s/if not artist and bid.startswith(\"UC\") and txt:/if not artist and bid.startswith(\"XX\") and txt:/"

# m3: длительность не собирается — все строки «0:00»
mutate m3 youtube_api.py "s/dur_ms = _ytm_hms_to_ms(txt)/dur_ms = 0/"

# m4: YTM-выдача игнорируется — поиск всегда уходит в воркер (цепочка сломана)
mutate m4 youtube_api.py "s/tracks = _ytmusic_search(query, limit)/tracks = []/"

# m5: бот-стена не распознаётся — UI показывает безликую ошибку
mutate m5 youtube_api.py "s/if \"not a bot\" in low or \"sign in to confirm\" in low:/if False:/"

# m6: воркер не подмешивает JS-рантайм — yt-dlp живёт на урезанном клиенте
mutate m6 yt_worker.py "s/    opts = js_runtime_opts(opts)/    pass  # mut/"

# m7: источник переименован обратно в «YouTube» — метка UI откатилась
mutate m7 main.py "s/(\"YouTube Music\", \"youtube\", \"YTM\")/(\"YouTube\", \"youtube\", \"YT\")/"

if [ $FAILED -eq 0 ]; then
    echo "МУТАЦИОННЫЙ ПРОТОКОЛ: 7/7 ПОЙМАНЫ, база GREEN"
else
    echo "МУТАЦИОННЫЙ ПРОТОКОЛ: ЕСТЬ ПРОПУЩЕННЫЕ МУТАНТЫ"
    exit 1
fi
